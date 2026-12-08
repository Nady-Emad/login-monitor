#!/usr/bin/env python3
"""Small measurement helper for Table 7 (standard library only).

  ready  URL            poll URL/ready until HTTP 200 and print the elapsed seconds
  down   URL            poll URL/health until it FAILS and print the seconds it took
  probe  URL [--n 20]   call URL/whoami N times; show which instance answered each time

Run it BEFORE you issue the start/stop command (it waits for the change),
or right after, and note exactly what you timed in the report.
Example:
  python3 measurements/measure.py ready http://localhost:8082 --timeout 180
"""
import argparse
import collections
import json
import sys
import time
import urllib.error
import urllib.request


def get(url, timeout=2):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as err:
        return err.code, ""
    except (urllib.error.URLError, OSError):
        return None, ""


def cmd_ready(args):
    start = time.perf_counter()
    while time.perf_counter() - start < args.timeout:
        status, _ = get(args.url.rstrip("/") + "/ready")
        if status == 200:
            print(f"READY after {time.perf_counter() - start:.2f} s")
            return 0
        time.sleep(0.25)
    print(f"TIMEOUT after {args.timeout} s")
    return 1


def cmd_down(args):
    start = time.perf_counter()
    while time.perf_counter() - start < args.timeout:
        status, _ = get(args.url.rstrip("/") + "/health")
        if status != 200:
            print(f"DOWN after {time.perf_counter() - start:.2f} s (status={status})")
            return 0
        time.sleep(0.25)
    print(f"STILL UP after {args.timeout} s")
    return 1


def cmd_probe(args):
    seen = collections.Counter()
    for _ in range(args.n):
        status, body = get(args.url.rstrip("/") + "/whoami")
        name = json.loads(body).get("host", "?") if status == 200 else f"HTTP {status}"
        seen[name] += 1
    for name, count in seen.most_common():
        print(f"{count:>4} x {name}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name, fn in (("ready", cmd_ready), ("down", cmd_down)):
        p = sub.add_parser(name)
        p.add_argument("url")
        p.add_argument("--timeout", type=float, default=120)
        p.set_defaults(fn=fn)
    p = sub.add_parser("probe")
    p.add_argument("url")
    p.add_argument("--n", type=int, default=20)
    p.set_defaults(fn=cmd_probe)
    args = parser.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
