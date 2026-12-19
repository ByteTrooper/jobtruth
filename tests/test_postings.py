import unittest

from jobtruth import postings


def raw(**kw):
    p = {"id": "1", "company": "Acme", "title": "Senior AI Engineer", "hosted_url": "https://x/1",
         "created_at": 1700000000000, "location": "Bengaluru, Karnataka", "salary_range": None, "text": ""}
    p.update(kw)
    return p


class TestPostings(unittest.TestCase):
    def test_family_from_title(self):
        self.assertEqual(postings.family("Senior Machine Learning Engineer"), "ml")
        self.assertEqual(postings.family("Backend Engineer"), "backend")
        self.assertEqual(postings.family("Head of Partnerships"), "other")

    def test_seniority(self):
        self.assertEqual(postings.seniority("Senior AI Engineer"), 2)
        self.assertEqual(postings.seniority("AI Engineer"), 1)
        self.assertEqual(postings.seniority("Junior Engineer"), 0)

    def test_years_range_uses_low_end(self):
        self.assertEqual(postings.years_asked("- 2-5 years of experience"), 2)

    def test_years_ignores_salary_lines(self):
        self.assertIsNone(postings.years_asked("Salary 20,00,000 - 50,00,000 a year"))

    def test_years_decimal(self):
        self.assertEqual(postings.years_asked("2.8 years in production"), 2.8)

    def test_city_alias(self):
        self.assertEqual(postings.city("Bangalore, India", ""), "bengaluru")

    def test_published_band_is_read(self):
        p = postings.normalize(raw(salary_range={"min": 2000000, "max": 5000000,
                                                 "currency": "INR", "interval": "per-year-salary"}))
        self.assertEqual(p["band"]["min"], 2000000)
        self.assertEqual(p["currency"], "INR")

    def test_currency_inferred_from_location_when_no_band(self):
        self.assertEqual(postings.normalize(raw())["currency"], "INR")

    def test_no_band_and_no_place_gives_no_currency(self):
        self.assertEqual(postings.normalize(raw(location="Mars"))["currency"], None)


if __name__ == "__main__":
    unittest.main()
