"""Build the market view: one row per posting, plus the counts that make it a market."""

import statistics
from datetime import datetime

from . import market, postings

STALE_DAYS = 180


def age_days(created_at, now=None):
    """Days a posting has been open, or None when the board gives no date."""
    if created_at in (None, ""):
        return None
    if isinstance(created_at, (int, float)):
        # Lever returns milliseconds since the epoch.
        ts = created_at / 1000.0 if created_at > 1e11 else float(created_at)
        created = datetime.fromtimestamp(ts).astimezone()
    else:
        try:
            created = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
        except ValueError:
            return None
    now = now or datetime.now(created.tzinfo)
    return max(0, (now - created).days)


def build(raw, liveness=None):
    liveness = liveness or {}
    rows = []
    pool = []
    for company in raw["companies"]:
        for p in company["postings"]:
            n = postings.normalize(p)
            pool.append(n)

    inr = [p for p in pool if p["currency"] == "INR"]
    for p in pool:
        band = market.infer_band(p, inr if p["currency"] == "INR" else pool)
        live = liveness.get(p["url"], {})
        rows.append({
            **{k: p[k] for k in ("id", "company", "title", "url", "created_at", "location",
                                 "city", "family", "seniority", "years", "currency")},
            "age_days": age_days(p["created_at"]),
            "stale": (age_days(p["created_at"]) or 0) > STALE_DAYS,
            "band": band,
            "title_vs_ask": market.title_vs_ask(p),
            "liveness": live or {"status": "not checked", "http": None, "checked_at": None},
        })

    published = [r for r in rows if r["band"]["kind"] == "published"]
    inferred = [r for r in rows if r["band"]["kind"] == "inferred"]
    unknown = [r for r in rows if r["band"]["kind"] == "unknown"]
    mismatched = [r for r in rows if r["title_vs_ask"]]
    dead = [r for r in rows if r["liveness"]["status"] == "dead"]

    inr_published = [r for r in published if r["currency"] == "INR"]
    summary = {
        "postings": len(rows),
        "companies": len({r["company"] for r in rows}),
        "published_band": len(published),
        "inferred_band": len(inferred),
        "unknown_band": len(unknown),
        "title_vs_ask": len(mismatched),
        "checked": sum(1 for r in rows if r["liveness"]["status"] not in ("not checked",)),
        "dead": len(dead),
        "inr_published": len(inr_published),
        "inr_median_low": int(statistics.median([r["band"]["low"] for r in inr_published]))
        if inr_published else None,
        "inr_median_high": int(statistics.median([r["band"]["high"] for r in inr_published]))
        if inr_published else None,
        "stale": sum(1 for r in rows if r["stale"]),
        "oldest_days": max((r["age_days"] or 0) for r in rows) if rows else None,
        "checked_at": next((r["liveness"]["checked_at"] for r in rows
                            if r["liveness"]["checked_at"]), None),
    }
    rows.sort(key=lambda r: (r["band"]["kind"] != "published", r["company"], r["title"]))
    return {"summary": summary, "rows": rows, "fetched_at": raw.get("fetched_at")}
