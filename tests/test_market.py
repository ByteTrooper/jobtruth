import unittest

from jobtruth import engine, market


def post(id, family="ml", currency="INR", low=None, high=None, years=3, seniority=2, title="Senior AI Engineer"):
    return {"id": id, "company": "C", "title": title, "url": f"https://x/{id}", "created_at": None,
            "location": "Bengaluru", "city": "bengaluru", "family": family, "seniority": seniority,
            "years": years, "currency": currency,
            "band": {"min": low, "max": high, "currency": currency, "interval": "per-year-salary"}
            if low else None}


class TestInference(unittest.TestCase):
    def test_published_band_is_never_called_inferred(self):
        p = post("a", low=2000000, high=3000000)
        self.assertEqual(market.infer_band(p, [p])["kind"], "published")

    def test_two_comparables_allow_an_inference(self):
        target = post("t", low=None)
        pool = [target, post("a", low=2000000, high=4000000), post("b", low=3000000, high=6000000)]
        band = market.infer_band(target, pool)
        self.assertEqual(band["kind"], "inferred")
        self.assertEqual(band["low"], 2500000)
        self.assertEqual(band["high"], 5000000)
        self.assertEqual(band["n"], 2)

    def test_one_comparable_is_not_enough(self):
        target = post("t", low=None)
        band = market.infer_band(target, [target, post("a", low=2000000, high=4000000)])
        self.assertEqual(band["kind"], "unknown")

    def test_other_family_is_not_a_comparable(self):
        target = post("t", family="other", low=None)
        band = market.infer_band(target, [target, post("a"), post("b")])
        self.assertEqual(band["kind"], "unknown")

    def test_different_currency_is_not_a_comparable(self):
        target = post("t", currency="INR", low=None)
        band = market.infer_band(target, [target, post("a", currency="USD", low=100, high=200),
                                          post("b", currency="USD", low=150, high=250)])
        self.assertEqual(band["kind"], "unknown")

    def test_comparables_are_listed_with_links(self):
        target = post("t", low=None)
        band = market.infer_band(target, [target, post("a", low=2000000, high=4000000),
                                          post("b", low=3000000, high=6000000)])
        self.assertTrue(band["comparables"])
        self.assertTrue(band["comparables"][0]["url"].startswith("https://"))

    def test_title_vs_ask_fires_on_senior_with_junior_ask(self):
        self.assertIsNotNone(market.title_vs_ask(post("t", years=3, seniority=2)))

    def test_title_vs_ask_silent_when_years_match_the_title(self):
        self.assertIsNone(market.title_vs_ask(post("t", years=8, seniority=2)))

    def test_title_vs_ask_silent_without_years(self):
        self.assertIsNone(market.title_vs_ask(post("t", years=None, seniority=2)))


class TestEngine(unittest.TestCase):
    def test_summary_counts_add_up(self):
        raw = {"fetched_at": "2026-12-19T00:00:00Z", "companies": [{"name": "C", "postings": [
            {"id": "1", "company": "C", "title": "AI Engineer", "hosted_url": "https://x/1",
             "created_at": 1700000000000, "location": "Bengaluru", "text": "3+ years",
             "salary_range": {"min": 2000000, "max": 3000000, "currency": "INR"}},
            {"id": "2", "company": "C", "title": "AI Engineer II", "hosted_url": "https://x/2",
             "created_at": 1700000000000, "location": "Bengaluru", "text": "3+ years",
             "salary_range": None},
        ]}]}
        data = engine.build(raw, {"https://x/1": {"status": "live", "http": 200, "checked_at": "2026-12-19T00:00:00Z"}})
        s = data["summary"]
        self.assertEqual(s["postings"], 2)
        self.assertEqual(s["published_band"] + s["inferred_band"] + s["unknown_band"], 2)
        self.assertEqual(s["checked"], 1)

    def test_age_days_handles_epoch_milliseconds(self):
        days = engine.age_days(1700000000000, now=None)
        self.assertGreater(days, 300)

    def test_age_days_handles_iso_strings_and_none(self):
        self.assertIsNone(engine.age_days(None))
        self.assertGreater(engine.age_days("2020-01-01T00:00:00Z"), 1000)

    def test_real_fixture_builds(self):
        import json, os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        raw = json.load(open(os.path.join(root, "fixtures", "raw", "lever.json"), encoding="utf-8"))
        data = engine.build(raw)
        self.assertEqual(len(data["rows"]), data["summary"]["postings"])
        for r in data["rows"]:
            self.assertIn(r["band"]["kind"], ("published", "inferred", "unknown"))


if __name__ == "__main__":
    unittest.main()
