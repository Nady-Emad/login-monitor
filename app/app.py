"""Login Monitor - a small Flask service for CET322 Track D (Cybersecurity).

Two components that communicate:
  1. this web application (login form, dashboard, JSON API)
  2. a data store (PostgreSQL in all four deployments; SQLite only for quick local tests)

The application records every login attempt made against ITSELF and flags a
source IP or a username that has too many failures inside a time window.

Safety notes (lab use only):
  * Only synthetic demo users exist. Passwords typed into the form are checked
    and then discarded - they are NEVER stored or logged.
  * Run it only on machines owned and operated by the team.
"""
import os
import socket
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone

from flask import Flask, jsonify, render_template, request
from werkzeug.security import check_password_hash, generate_password_hash

BACKEND = os.getenv("DB_BACKEND", "postgres").lower()  # "postgres" or "sqlite"
FAIL_THRESHOLD = int(os.getenv("FAIL_THRESHOLD", "5"))
WINDOW_MINUTES = int(os.getenv("WINDOW_MINUTES", "10"))
# Only set TRUST_PROXY_HEADERS=1 when a proxy YOU control (Nginx) overwrites
# X-Forwarded-For. Otherwise a client could forge its own source IP.
TRUST_PROXY_HEADERS = os.getenv("TRUST_PROXY_HEADERS", "0") == "1"
# Synthetic lab password for the demo users. Not a real credential.
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "demo-only-not-a-real-password")
DEMO_USERS = ["alice", "bob", "carol"]
HOSTNAME = socket.gethostname()  # inside Kubernetes this is the Pod name
LOCK_KEY = 727001  # PostgreSQL advisory-lock id, so replicas do not race on start-up

if BACKEND == "postgres":
    import psycopg2
    import psycopg2.extras

app = Flask(__name__)

SCHEMA = {
    "postgres": [
        "CREATE TABLE IF NOT EXISTS users ("
        " id SERIAL PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS login_attempts ("
        " id SERIAL PRIMARY KEY, username TEXT NOT NULL, source_ip TEXT NOT NULL,"
        " success BOOLEAN NOT NULL, user_agent TEXT, attempted_at TIMESTAMP NOT NULL)",
        "CREATE INDEX IF NOT EXISTS idx_attempts_time ON login_attempts (attempted_at)",
    ],
    "sqlite": [
        "CREATE TABLE IF NOT EXISTS users ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,"
        " password_hash TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS login_attempts ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, source_ip TEXT NOT NULL,"
        " success INTEGER NOT NULL, user_agent TEXT, attempted_at TEXT NOT NULL)",
        "CREATE INDEX IF NOT EXISTS idx_attempts_time ON login_attempts (attempted_at)",
    ],
}


# ----------------------------------------------------------------- database
def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def ts(dt):
    """Timestamp parameter in the form the active backend expects (UTC)."""
    return dt if BACKEND == "postgres" else dt.strftime("%Y-%m-%d %H:%M:%S.%f")


def P(sql):
    """Write SQL with %s placeholders; convert for SQLite."""
    return sql if BACKEND == "postgres" else sql.replace("%s", "?")


def get_conn():
    if BACKEND == "sqlite":
        conn = sqlite3.connect(os.getenv("SQLITE_PATH", "loginmonitor.db"), timeout=10)
        conn.row_factory = sqlite3.Row
        return conn
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME", "loginmonitor"),
        user=os.getenv("DB_USER", "lmuser"),
        password=os.getenv("DB_PASSWORD", ""),
        connect_timeout=3,
    )


def run(sql, params=(), fetch=False):
    conn = get_conn()
    try:
        if BACKEND == "postgres":
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        else:
            cur = conn.cursor()
        cur.execute(P(sql), params)
        rows = [dict(r) for r in cur.fetchall()] if fetch else None
        conn.commit()
        return rows
    finally:
        conn.close()


def clean(row):
    """Make a database row JSON/HTML friendly."""
    row = dict(row)
    for key, value in row.items():
        if isinstance(value, datetime):
            row[key] = value.strftime("%Y-%m-%d %H:%M:%S")
        elif key == "last_seen" and value is not None:
            row[key] = str(value)[:19]
        elif key == "attempted_at" and value is not None:
            row[key] = str(value)[:19]
    if "success" in row:
        row["success"] = bool(row["success"])
    return row


def init_db():
    conn = get_conn()
    try:
        cur = conn.cursor()
        if BACKEND == "postgres":
            cur.execute("SELECT pg_advisory_lock(%s)", (LOCK_KEY,))
        for stmt in SCHEMA[BACKEND]:
            cur.execute(stmt)
        cur.execute("SELECT username FROM users")
        existing = {r[0] for r in cur.fetchall()}
        for name in DEMO_USERS:
            if name not in existing:
                cur.execute(
                    P("INSERT INTO users (username, password_hash) VALUES (%s, %s)"
                      " ON CONFLICT (username) DO NOTHING"),
                    (name, generate_password_hash(DEMO_PASSWORD)),
                )
        conn.commit()
    finally:
        conn.close()  # closing the connection also releases the advisory lock


_db_ready = False
_db_lock = threading.Lock()


def ensure_db():
    """Initialise the schema lazily so the app starts even if the DB is not up yet."""
    global _db_ready
    if _db_ready:
        return True
    with _db_lock:
        if _db_ready:
            return True
        try:
            init_db()
            _db_ready = True
            app.logger.info("database ready (backend=%s)", BACKEND)
        except Exception as exc:  # noqa: BLE001 - we want to keep serving /health
            app.logger.warning("database not ready: %s", exc)
    return _db_ready


# -------------------------------------------------------------- monitoring
def client_ip():
    if TRUST_PROXY_HEADERS:
        forwarded = request.headers.get("X-Forwarded-For", "")
        if forwarded:
            return forwarded.split(",")[0].strip()[:45]
    return (request.remote_addr or "unknown")[:45]


def flagged(column):
    """Sources (IP or username) with >= FAIL_THRESHOLD failures in the window."""
    if column not in ("source_ip", "username"):  # never build SQL from user input
        raise ValueError("bad column")
    cutoff = ts(utcnow() - timedelta(minutes=WINDOW_MINUTES))
    sql = (
        f"SELECT {column} AS name, COUNT(*) AS failures, MAX(attempted_at) AS last_seen"
        " FROM login_attempts WHERE success = %s AND attempted_at >= %s"
        f" GROUP BY {column} HAVING COUNT(*) >= %s ORDER BY failures DESC, name"
    )
    return [clean(r) for r in run(sql, (False, cutoff, FAIL_THRESHOLD), fetch=True)]


def recent(limit=50):
    sql = ("SELECT id, username, source_ip, success, user_agent, attempted_at"
           " FROM login_attempts ORDER BY id DESC LIMIT %s")
    return [clean(r) for r in run(sql, (limit,), fetch=True)]


def stats():
    row = run(
        "SELECT COUNT(*) AS total,"
        " COALESCE(SUM(CASE WHEN success THEN 1 ELSE 0 END), 0) AS ok"
        " FROM login_attempts",
        fetch=True,
    )[0]
    total, ok = int(row["total"]), int(row["ok"])
    return {"total": total, "successful": ok, "failed": total - ok,
            "threshold": FAIL_THRESHOLD, "window_minutes": WINDOW_MINUTES}


# ------------------------------------------------------------------ routes
@app.before_request
def require_database():
    if request.endpoint in ("health", "ready", "whoami", "static"):
        return None
    if not ensure_db():
        return jsonify(error="database unavailable"), 503
    return None


@app.after_request
def security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'unsafe-inline'"
    return resp


@app.get("/health")
def health():
    """Liveness: the process is up (does not touch the database)."""
    return jsonify(status="ok", host=HOSTNAME)


@app.get("/ready")
def ready():
    """Readiness: the database answers. Used by Kubernetes and by measure.py."""
    if not ensure_db():
        return jsonify(status="not ready", host=HOSTNAME), 503
    try:
        run("SELECT 1", fetch=True)
    except Exception:  # noqa: BLE001
        return jsonify(status="not ready", host=HOSTNAME), 503
    return jsonify(status="ready", host=HOSTNAME)


@app.get("/whoami")
def whoami():
    """Shows which instance answered (Pod name in Kubernetes) and which DB it uses."""
    info = {"host": HOSTNAME, "backend": BACKEND}
    if BACKEND == "postgres":
        info["db_host"] = os.getenv("DB_HOST", "localhost")  # lab only
    return jsonify(info)


@app.get("/")
def index():
    return render_template("index.html", message=None, ok=None, host=HOSTNAME)


@app.post("/login")
def login():
    data = request.get_json(silent=True) or request.form
    username = (data.get("username") or "").strip()[:64] or "(empty)"
    password = data.get("password") or ""
    ip = client_ip()
    agent = (request.headers.get("User-Agent") or "")[:200]

    rows = run("SELECT password_hash FROM users WHERE username = %s", (username,), fetch=True)
    ok = bool(rows) and check_password_hash(rows[0]["password_hash"], password)
    run(
        "INSERT INTO login_attempts (username, source_ip, success, user_agent, attempted_at)"
        " VALUES (%s, %s, %s, %s, %s)",
        (username, ip, ok, agent, ts(utcnow())),
    )  # the password itself is never stored
    ip_flagged = any(f["name"] == ip for f in flagged("source_ip"))
    user_flagged = any(f["name"] == username for f in flagged("username"))
    app.logger.info("login user=%s ip=%s success=%s flagged_ip=%s flagged_user=%s",
                    username, ip, ok, ip_flagged, user_flagged)

    status = 200 if ok else 401
    if request.is_json or request.accept_mimetypes.best == "application/json":
        return jsonify(success=ok, source_ip=ip, ip_flagged=ip_flagged,
                       user_flagged=user_flagged, host=HOSTNAME), status
    message = "Login successful (demo)." if ok else "Invalid username or password."
    if ip_flagged or user_flagged:
        message += " WARNING: repeated failures detected - this source is flagged."
    return render_template("index.html", message=message, ok=ok, host=HOSTNAME), status


@app.get("/dashboard")
def dashboard():
    return render_template(
        "dashboard.html",
        attempts=recent(50),
        flagged_ips=flagged("source_ip"),
        flagged_users=flagged("username"),
        stats=stats(),
        host=HOSTNAME,
        now=utcnow().strftime("%Y-%m-%d %H:%M:%S"),
    )


@app.get("/api/attempts")
def api_attempts():
    limit = max(1, min(request.args.get("limit", 50, type=int), 500))
    return jsonify(recent(limit))


@app.get("/api/flagged")
def api_flagged():
    return jsonify(ips=flagged("source_ip"), users=flagged("username"))


@app.get("/api/stats")
def api_stats():
    return jsonify(stats())


if __name__ == "__main__":  # development server only; containers use gunicorn
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "8000")))
