#!/usr/bin/env python3
"""Submit changed PresenceScanner pages to IndexNow (Bing and partners).

Reads changed repo paths as arguments, maps them to live URLs, checks each
one is actually serving, and submits only those. Google does not accept
IndexNow; this reaches Bing and the AI tools that read it.

Run with --dry-run to print the URL list and submit nothing.
"""
import json
import sys
import time
import urllib.error
import urllib.request

HOST = "www.presencescanner.ai"
KEY = "d8adaa0d39924640ba04bc206bf488fe"
KEY_LOCATION = "https://%s/%s.txt" % (HOST, KEY)
ENDPOINT = "https://api.indexnow.org/IndexNow"

# /venice 301s to /venice-fl. The file is deliberately left in place and
# unreachable so the redirect stays reversible. Never submit it.
SKIP = {"public/venice.html"}

MAX_URLS = 10000          # IndexNow's documented per-request ceiling
LIVE_CHECK_ATTEMPTS = 6   # Vercel usually finishes well inside this
LIVE_CHECK_WAIT = 20      # seconds between attempts


def to_url(path):
    """Map a repo path under public/ to its live address.

    vercel.json sets cleanUrls, so the .html comes off.
    """
    if not path.startswith("public/") or not path.endswith(".html"):
        return None
    if path in SKIP:
        return None
    slug = path[len("public/"):-len(".html")]
    if slug == "index":
        return "https://%s/" % HOST
    return "https://%s/%s" % (HOST, slug)


def is_live(url):
    req = urllib.request.Request(url, method="HEAD",
                                 headers={"User-Agent": "presencescanner-indexnow"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status == 200
    except urllib.error.HTTPError as e:
        return e.code == 200
    except Exception:
        return False


def submit(urls):
    body = json.dumps({
        "host": HOST,
        "key": KEY,
        "keyLocation": KEY_LOCATION,
        "urlList": urls,
    }).encode("utf-8")
    req = urllib.request.Request(
        ENDPOINT, data=body, method="POST",
        headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode("utf-8", "replace")[:400]


def main():
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    dry = "--dry-run" in sys.argv[1:]

    urls, skipped = [], []
    for path in args:
        u = to_url(path)
        if u:
            if u not in urls:
                urls.append(u)
        else:
            skipped.append(path)

    # Only mention an .html page that was deliberately held back. Images,
    # scripts and data files were never candidates and are not worth a line.
    for p in skipped:
        if p.endswith(".html"):
            print("held back  %s" % p)

    if not urls:
        print("Nothing to submit.")
        return 0

    if len(urls) > MAX_URLS:
        print("Too many URLs (%d). Submitting the first %d." % (len(urls), MAX_URLS))
        urls = urls[:MAX_URLS]

    print("%d page(s) changed:" % len(urls))
    for u in urls:
        print("  %s" % u)

    if dry:
        print("\nDry run. Nothing submitted.")
        return 0

    # Only submit what is actually serving. A page pinged before Vercel
    # finishes is a 404 to the crawler, which is worse than not pinging.
    live, dead = [], []
    for attempt in range(1, LIVE_CHECK_ATTEMPTS + 1):
        pending = [u for u in urls if u not in live]
        if not pending:
            break
        for u in pending:
            if is_live(u):
                live.append(u)
        remaining = [u for u in urls if u not in live]
        if not remaining:
            break
        if attempt < LIVE_CHECK_ATTEMPTS:
            print("waiting for %d page(s) to go live (attempt %d of %d)"
                  % (len(remaining), attempt, LIVE_CHECK_ATTEMPTS))
            time.sleep(LIVE_CHECK_WAIT)
        else:
            dead = remaining

    for u in dead:
        print("NOT LIVE, not submitted: %s" % u)

    if not live:
        print("Nothing was live. Submitted nothing.")
        return 0

    status, text = submit(live)
    print("\nIndexNow responded %s" % status)
    if text.strip():
        print(text)
    print("Submitted %d URL(s)." % len(live))
    # 200 and 202 both mean accepted.
    return 0 if status in (200, 202) else 1


if __name__ == "__main__":
    sys.exit(main())
