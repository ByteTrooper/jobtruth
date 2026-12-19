import json, os, urllib.request, time

COMPANIES = [("100ms", "100ms"), ("Loop AI", "Loop%20AI"), ("acceldata", "acceldata"),
             ("levelai", "Level%20AI"), ("mindtickle", "mindtickle")]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "jobtruth/0.1"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)

out = {"fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "companies": []}
for name, slug in COMPANIES:
    try:
        posts = get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    except Exception as e:
        print("fail", name, e); continue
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
            "commitment": cats.get("commitment"),
            "salary_range": p.get("salaryRange"),
            "text": text[:20000],
        })
    out["companies"].append({"name": name, "slug": slug, "postings": keep})
    print(name, len(keep))
json.dump(out, open("fixtures/raw/lever.json", "w"), indent=1)
allp = [p for c in out["companies"] for p in c["postings"]]
print("total", len(allp))
print("with salaryRange", sum(1 for p in allp if p["salary_range"]))
print("india", sum(1 for p in allp if p["location"] and "india" in p["location"].lower()))
print("sample locations", sorted({p["location"] for p in allp if p["location"]})[:12])
print("sample salary", [p["salary_range"] for p in allp if p["salary_range"]][:3])
