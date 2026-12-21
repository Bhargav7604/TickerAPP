"""Instructions v1.0, C10: load test of the main pages' data.

Signs in once with a test account and has N simulated users load the data behind Dashboard, Indices, Scanner,
Options, Charts and My Trading for a set time. Reports the slowest answers per page (target: every page within
3 seconds) and any page whose prices came back missing.

    LOADTEST_URL=http://127.0.0.1:8008 LOADTEST_USER=<test user> LOADTEST_PASSWORD=<test password> \
        python3 deploy/loadtest/load_test.py --users 50 --seconds 60

Run it against a test server. Running it against the live site needs the owner's go-ahead, outside market hours.
"""
import argparse
import json
import os
import statistics
import threading
import time
import urllib.error
import urllib.request

# Page → the calls its screen makes when it opens.
PAGES = {
    "Dashboard": ["board/snapshot/", "data-status/"],
    "Indices": ["decision/", "market-data/"],
    "Scanner": ["board/scanner/?bars=3"],
    "Options": ["oi/live-chain/?index=nifty", "straddle/?index=nifty"],
    "Charts": ["dashboard/quotes/"],
    "My Trading": ["trader/"],
}
TARGET_SECONDS = 3.0


def call(base, path, token=None, body=None):
    request = urllib.request.Request(f"{base}/api/{path}", data=json.dumps(body).encode() if body else None,
                                     headers={"Content-Type": "application/json", **({"Authorization": f"jwt-token {token}"} if token else {})})
    with urllib.request.urlopen(request, timeout=30) as reply:
        return json.loads(reply.read() or b"{}")


def prices_missing(page, reply):
    """True when a page that shows prices answered without any."""
    if page == "Dashboard":
        return not (reply.get("idx") or reply.get("indices"))
    if page == "Options":
        return not (reply.get("rows") or reply.get("chain") or reply.get("strikes") or reply.get("points") or reply.get("series"))
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--users", type=int, default=20)
    parser.add_argument("--seconds", type=int, default=30)
    args = parser.parse_args()
    base = os.environ["LOADTEST_URL"].rstrip("/")
    token = call(base, "login/", body={"username": os.environ["LOADTEST_USER"], "password": os.environ["LOADTEST_PASSWORD"]}).get("jwtToken")
    if not token:
        raise SystemExit("Sign-in failed for the test account.")
    times = {page: [] for page in PAGES}
    errors, missing = {page: 0 for page in PAGES}, {page: 0 for page in PAGES}
    lock = threading.Lock()
    stop_at = time.monotonic() + args.seconds

    def user():
        while time.monotonic() < stop_at:
            for page, paths in PAGES.items():
                started = time.monotonic()
                failed = gap = False
                for path in paths:
                    try:
                        reply = call(base, path, token)
                        gap = gap or prices_missing(page, reply)
                    except (urllib.error.URLError, TimeoutError, ValueError):
                        failed = True
                with lock:
                    times[page].append(time.monotonic() - started)
                    errors[page] += failed
                    missing[page] += gap

    threads = [threading.Thread(target=user, daemon=True) for _ in range(args.users)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    worst = 0
    print(f"{args.users} users for {args.seconds} s against {base}")
    print(f"{'Page':12} {'loads':>6} {'median s':>9} {'95% s':>7} {'max s':>7} {'errors':>7} {'no prices':>10}")
    for page, values in times.items():
        values.sort()
        p95 = values[int(len(values) * 0.95) - 1] if values else 0
        worst = max(worst, p95)
        print(f"{page:12} {len(values):6} {statistics.median(values) if values else 0:9.2f} {p95:7.2f} {max(values or [0]):7.2f} {errors[page]:7} {missing[page]:10}")
    passed = worst <= TARGET_SECONDS and not any(errors.values())
    print("PASS" if passed else "FAIL", f"(95% of page loads within {worst:.2f} s; target {TARGET_SECONDS:.0f} s)")
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
