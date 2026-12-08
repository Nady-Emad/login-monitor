"""Unit tests for Login Monitor (run with the SQLite backend - no database server needed).

    python3 -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest

_tmp = tempfile.mkdtemp()
os.environ.update(DB_BACKEND="sqlite", SQLITE_PATH=os.path.join(_tmp, "test.db"),
                  FAIL_THRESHOLD="5", WINDOW_MINUTES="10", TRUST_PROXY_HEADERS="0")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

import app as lm  # noqa: E402


class LoginMonitorTests(unittest.TestCase):
    def setUp(self):
        self.client = lm.app.test_client()

    def login(self, user, pwd):
        return self.client.post("/login", json={"username": user, "password": pwd})

    def test_health_and_ready(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertEqual(self.client.get("/ready").status_code, 200)

    def test_valid_login(self):
        resp = self.login("alice", lm.DEMO_PASSWORD)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.get_json()["success"])

    def test_wrong_password_and_unknown_user(self):
        self.assertEqual(self.login("alice", "nope").status_code, 401)
        self.assertEqual(self.login("ghost-user", "nope").status_code, 401)

    def test_user_is_flagged_on_fifth_failure(self):
        results = [self.login("mallory", f"guess{i}").get_json()["user_flagged"] for i in range(5)]
        self.assertEqual(results, [False, False, False, False, True])
        flagged_users = [f["name"] for f in self.client.get("/api/flagged").get_json()["users"]]
        self.assertIn("mallory", flagged_users)

    def test_password_is_never_stored(self):
        secret = "SuperSecret-123-xyz"
        self.login("bob", secret)
        rows = lm.run("SELECT * FROM login_attempts", fetch=True)
        self.assertNotIn(secret, str(rows))
        self.assertNotIn(secret, self.client.get("/api/attempts?limit=500").get_data(as_text=True))

    def test_dashboard_escapes_html(self):
        payload = "<script>alert(1)</script>"
        self.login(payload, "x")
        html = self.client.get("/dashboard").get_data(as_text=True)
        self.assertNotIn(payload, html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)

    def test_api_shapes_and_headers(self):
        self.assertIsInstance(self.client.get("/api/attempts").get_json(), list)
        self.assertIn("total", self.client.get("/api/stats").get_json())
        resp = self.client.get("/health")
        self.assertEqual(resp.headers["X-Frame-Options"], "DENY")
        self.assertIn("default-src", resp.headers["Content-Security-Policy"])

    def test_flag_query_rejects_unsafe_column(self):
        with self.assertRaises(ValueError):
            lm.flagged("username; DROP TABLE users")


if __name__ == "__main__":
    unittest.main()
