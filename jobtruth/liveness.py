"""Is the posting actually still open?

The check is an HTTP request to the posting's own URL. A 200 means the page still
exists, a 404 or 410 means the employer pulled it. Recorded with a timestamp,
because a liveness answer is only true at the moment it was taken.
"""

import urllib.error
import urllib.request
from datetime import datetime, timezone

LIVE = "live"
DEAD = "dead"
UNKNOWN = "unknown"


def check(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "jobtruth/0.1"})
    checked_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"status": LIVE if resp.status < 400 else DEAD, "http": resp.status,
                    "checked_at": checked_at}
    except urllib.error.HTTPError as exc:
        return {"status": DEAD if exc.code in (404, 410) else UNKNOWN, "http": exc.code,
                "checked_at": checked_at}
    except Exception:
        return {"status": UNKNOWN, "http": None, "checked_at": checked_at}


def check_all(posts, limit=None):
    out = {}
    for p in posts[:limit] if limit else posts:
        out[p["url"]] = check(p["url"])
    return out
