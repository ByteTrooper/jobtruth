"""Normalise a posting into the facts the market view needs."""

import re

FAMILIES = {
    "ml": ["machine learning", "ml engineer", "ai engineer", "llm", "data scientist", "nlp", "research"],
    "backend": ["backend", "back end", "software engineer", "sde", "platform", "infrastructure", "devops"],
    "frontend": ["frontend", "front end", "ui engineer", "react"],
    "data": ["data engineer", "analytics", "warehouse", "etl"],
    "product": ["product manager", "product engineer"],
    "sales": ["sales", "account executive", "revenue"],
    "design": ["designer", "ux"],
}

SENIOR_WORDS = ("senior", "staff", "principal", "lead", "sr.", "sr ")

CITY_WORDS = ("bengaluru", "bangalore", "hyderabad", "pune", "mumbai", "delhi", "noida",
              "gurugram", "gurgaon", "chennai", "kolkata", "ahmedabad", "remote")


def family(title):
    low = " " + (title or "").lower() + " "
    for name, words in FAMILIES.items():
        if any(w in low for w in words):
            return name
    return "other"


def seniority(title):
    low = " " + (title or "").lower() + " "
    for w in SENIOR_WORDS:
        if re.search(r"\b" + re.escape(w.strip()), low):
            return 2
    if "junior" in low or "associate" in low or "intern" in low:
        return 0
    return 1


def years_asked(text):
    """The lowest experience gate stated in the posting, or None.

    Ranges use their low end: "2-5 years" asks for two.
    """
    found = []
    pattern = (r"(\d{1,2}(?:\.\d)?)\s*(?:\+|plus)?\s*(?:[-\u2013\u2014]|to)?\s*"
               r"(\d{1,2}(?:\.\d)?)?\s*\+?\s*years?")
    for line in (text or "").lower().splitlines():
        if any(m in line for m in ("\u20b9", "$", "lpa", "per annum", "salary", "ctc", "a year")):
            continue
        for m in re.finditer(pattern, line):
            a = float(m.group(1))
            b = float(m.group(2)) if m.group(2) else a
            found.append(min(a, b))
    if not found:
        return None
    return max(found)


def city(location, text):
    low = " " + (location or "").lower() + " "
    for c in CITY_WORDS:
        if c in low:
            return "bengaluru" if c == "bangalore" else c
    return None


def salary(post):
    """Return the published band in whole currency units, or None."""
    rng = post.get("salary_range")
    if rng and rng.get("min") and rng.get("max"):
        return {
            "min": int(rng["min"]), "max": int(rng["max"]),
            "currency": rng.get("currency", ""),
            "interval": rng.get("interval", ""),
        }
    return None


CURRENCY_BY_PLACE = (("india", "INR"), ("bengaluru", "INR"), ("pune", "INR"), ("hyderabad", "INR"),
                     ("united states", "USD"), ("remote, us", "USD"), ("california", "USD"),
                     ("united kingdom", "GBP"), ("london", "GBP"))


def infer_currency(location):
    low = " " + (location or "").lower() + " "
    for place, cur in CURRENCY_BY_PLACE:
        if place in low:
            return cur
    return None


def normalize(post):
    text = post.get("text") or ""
    band = salary(post)
    return {
        "id": post["id"],
        "company": post["company"],
        "title": post.get("title") or "",
        "url": post.get("hosted_url") or "",
        "created_at": post.get("created_at"),
        "location": post.get("location"),
        "city": city(post.get("location"), text),
        "family": family(post.get("title")),
        "seniority": seniority(post.get("title")),
        "years": years_asked(text),
        "band": band,
        "currency": (band or {}).get("currency") or infer_currency(post.get("location")),
    }
