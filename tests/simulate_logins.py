#!/usr/bin/env python3
"""Generate SYNTHETIC login attempts against the team's OWN Login Monitor.

Safety: this script refuses any target that is not a loopback or private
(RFC 1918) address, so it cannot be pointed at other people's systems.
Track D rule: work only on machines owned and operated by the team.

Examples
  python3 tests/simulate_logins.py http://localhost:8082 --mode normal --count 5
  python3 tests/simulate_logins.py http://localhost:8082 --mode bruteforce --user alice --count 8
"""
import argparse
import ipaddress
import json
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DEMO_USERS = ["alice", "bob", "carol"]
DEMO_PASSWORD = "demo-only-not-a-real-password"  # same synthetic value as app.py default
WRONG_GUESSES = ["wrong1", "wrong2", "letmein-demo", "qwerty-demo", "000000-demo", "guess-demo"]


def assert_private_target(url):
    host = urllib.parse.urlparse(url).hostname
    if not host:
        sys.exit("ERROR: could not read a host name from the URL")
    try:
        addresses = {ipaddress.ip_address(info[4][0]) for info in socket.getaddrinfo(host, None)}
    except socket.gaierror:
        sys.exit(f"ERROR: cannot resolve {host}")
    for addr in addresses:
        if not (addr.is_loopback or addr.is_private):
            sys.exit(f"REFUSED: {host} resolves to {addr}, which is not a loopback/private address. "
                     "Only test machines owned and operated by your team.")


def attempt(base, username, password):
    body = json.dumps({"username": username, "password": password}).encode()
    req = urllib.request.Request(base.rstrip("/") + "/login", data=body,
                                 headers={"Content-Type": "application/json",
                                          "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.load(resp)
    except urllib.error.HTTPError as err:  # 401 for a failed login is expected
        return err.code, json.load(err)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("url", help="base URL of YOUR Login Monitor, e.g. http://localhost:8082")
    parser.add_argument("--mode", choices=["normal", "bruteforce"], default="normal")
    parser.add_argument("--user", default="alice", help="target username for bruteforce mode")
    parser.add_argument("--count", type=int, default=6)
    parser.add_argument("--delay", type=float, default=0.2, help="seconds between attempts")
    args = parser.parse_args()
    assert_private_target(args.url)

    for i in range(args.count):
        if args.mode == "normal":
            user, pwd = DEMO_USERS[i % len(DEMO_USERS)], DEMO_PASSWORD
        else:
            user, pwd = args.user, WRONG_GUESSES[i % len(WRONG_GUESSES)]
        status, data = attempt(args.url, user, pwd)
        print(f"{i + 1:>3}. {user:<6} -> HTTP {status}  success={data.get('success')} "
              f"ip_flagged={data.get('ip_flagged')} user_flagged={data.get('user_flagged')} "
              f"served_by={data.get('host')}")
        time.sleep(args.delay)


if __name__ == "__main__":
    main()
