"""Command line entry point.

    python -m jobtruth fetch   --out fixtures/raw/lever.json
    python -m jobtruth check   --raw fixtures/raw/lever.json --out fixtures/liveness.json
    python -m jobtruth build   --raw fixtures/raw/lever.json --liveness fixtures/liveness.json --out docs/data.json
    python -m jobtruth render  --data docs/data.json --out docs/index.html
    python -m jobtruth all
"""

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from . import engine, liveness as liveness_mod, render as render_mod

COMPANIES = [("100ms", "100ms"), ("Loop AI", "Loop%20AI"), ("acceldata", "acceldata"),
             ("levelai", "Level%20AI"), ("mindtickle", "mindtickle")]


def cmd_fetch(args):
    import urllib.request

    out = {"fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "companies": []}
    for name, slug in COMPANIES:
        url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "jobtruth/0.1"})
            with urllib.request.urlopen(req, timeout=25) as r:
                posts = json.load(r)
        except Exception as exc:
            print(f"skip {name}: {exc}", file=sys.stderr)
            continue
        keep = []
        for p in posts:
            cats = p.get("categories") or {}
            text = " ".join(filter(None, [p.get("descriptionPlain") or "", p.get("additionalPlain") or ""]))
            for lst in p.get("lists") or []:
                text += "\n" + (lst.get("text") or "") + "\n" + "\n".join(lst.get("content") or [])
            keep.append({
                "id": p["id"], "company": name, "title": p.get("text"),
                "hosted_url": p.get("hostedUrl"), "apply_url": p.get("applyUrl"),
                "created_at": p.get("createdAt"), "workplace_type": p.get("workplaceType"),
                "location": cats.get("location"), "team": cats.get("team"),
                "commitment": cats.get("commitment"), "salary_range": p.get("salaryRange"),
                "text": text[:20000],
            })
        out["companies"].append({"name": name, "slug": slug, "postings": keep})
        print(f"{name}: {len(keep)} postings")
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(f"wrote {args.out}")
    return 0


def cmd_check(args):
    raw = json.load(open(args.raw, encoding="utf-8"))
    posts = [p for c in raw["companies"] for p in c["postings"]]
    urls = [p["hosted_url"] for p in posts if p.get("hosted_url")]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(liveness_mod.check, urls))
    data = dict(zip(urls, results))
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    live = sum(1 for r in results if r["status"] == "live")
    dead = sum(1 for r in results if r["status"] == "dead")
    print(f"wrote {args.out}: {live} live, {dead} dead, {len(results) - live - dead} unknown")
    return 0


def cmd_build(args):
    raw = json.load(open(args.raw, encoding="utf-8"))
    live = json.load(open(args.liveness, encoding="utf-8")) if os.path.exists(args.liveness) else {}
    data = engine.build(raw, live)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    s = data["summary"]
    print(f"wrote {args.out}: {s['postings']} postings, {s['published_band']} published, "
          f"{s['inferred_band']} inferred, {s['unknown_band']} unknown, {s['title_vs_ask']} title-vs-ask")
    return 0


def cmd_render(args):
    print(f"wrote {render_mod.render_to_file(json.load(open(args.data, encoding='utf-8')), args.out)}")
    return 0


def cmd_all(args):
    args.raw = args.raw or "fixtures/raw/lever.json"
    args.liveness = args.liveness or "fixtures/liveness.json"
    args.out = args.data or "docs/data.json"
    if args.refetch:
        rc = cmd_fetch(args)
        if rc:
            return rc
    if args.recheck:
        rc = cmd_check(args)
        if rc:
            return rc
    rc = cmd_build(args)
    if rc:
        return rc
    args.data = args.out
    args.out = args.page or "docs/index.html"
    return cmd_render(args)


def build_parser():
    p = argparse.ArgumentParser(prog="jobtruth", description="The market behind the posting.")
    sub = p.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fetch", help="pull postings from employer job boards")
    f.add_argument("--out", required=True)
    f.set_defaults(func=cmd_fetch)

    c = sub.add_parser("check", help="check whether each posting is still live")
    c.add_argument("--raw", required=True)
    c.add_argument("--out", required=True)
    c.set_defaults(func=cmd_check)

    b = sub.add_parser("build", help="build the market view")
    b.add_argument("--raw", required=True)
    b.add_argument("--liveness", required=True)
    b.add_argument("--out", required=True)
    b.set_defaults(func=cmd_build)

    r = sub.add_parser("render", help="render the page")
    r.add_argument("--data", required=True)
    r.add_argument("--out", required=True)
    r.set_defaults(func=cmd_render)

    a = sub.add_parser("all", help="build and render, optionally refetching and rechecking")
    a.add_argument("--raw")
    a.add_argument("--liveness")
    a.add_argument("--data")
    a.add_argument("--page")
    a.add_argument("--refetch", action="store_true")
    a.add_argument("--recheck", action="store_true")
    a.set_defaults(func=cmd_all)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)
