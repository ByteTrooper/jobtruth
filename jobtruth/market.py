"""Two questions a posting answers badly: what does it pay, and is the title honest.

A band is never presented as fact unless the employer published one. Everything
else is an inference from comparables, with the comparables listed, because a
number with no visible source is worse than no number.
"""

import statistics

from .postings import seniority

MIN_COMPARABLES = 2


def comparables(target, pool):
    """Postings that publish a band and are close enough to stand as evidence."""
    out = []
    for p in pool:
        if p["id"] == target["id"] or not p["band"]:
            continue
        if p["currency"] != target["currency"]:
            continue
        if p["family"] != target["family"] or p["family"] == "other":
            continue
        if target["years"] is not None and p["years"] is not None:
            if abs(p["years"] - target["years"]) > 3:
                continue
        elif abs(p["seniority"] - target["seniority"]) > 1:
            # With no years on one side, the level has to be close instead, or the
            # comparable is a different job wearing the same family name.
            continue
        out.append(p)
    return sorted(out, key=lambda p: -p["band"]["max"])


def infer_band(target, pool):
    if target["band"]:
        return {
            "kind": "published",
            "low": target["band"]["min"],
            "high": target["band"]["max"],
            "currency": target["currency"],
            "comparables": [],
            "note": "Published by the employer in the posting.",
        }
    comps = comparables(target, pool)
    if len(comps) < MIN_COMPARABLES:
        return {
            "kind": "unknown",
            "currency": target["currency"],
            "comparables": comps,
            "note": f"Only {len(comps)} comparable posting(s) publish a band, which is not enough to infer one.",
        }
    lows = [c["band"]["min"] for c in comps]
    highs = [c["band"]["max"] for c in comps]
    return {
        "kind": "inferred",
        "low": int(statistics.median(lows)),
        "high": int(statistics.median(highs)),
        "range_low": min(lows),
        "range_high": max(highs),
        "currency": target["currency"],
        "n": len(comps),
        "comparables": [{"title": c["title"], "company": c["company"], "url": c["url"],
                         "low": c["band"]["min"], "high": c["band"]["max"]} for c in comps[:5]],
        "note": (f"Inferred from {len(comps)} comparable postings that publish a band: "
                 "same role family, same currency, within three years of experience. "
                 "This is not the employer's number."),
    }


def title_vs_ask(post):
    """Flag a senior title that asks for junior experience."""
    if post["seniority"] < 2 or post["years"] is None:
        return None
    if post["years"] > 4:
        return None
    return {
        "title": post["title"],
        "years": post["years"],
        "note": (f"The title asks for a {post['title']}, and the requirements ask for "
                 f"{post['years']:g}+ years. Both can be true, and a candidate reads the "
                 "title first and assumes the pay matches it."),
    }
