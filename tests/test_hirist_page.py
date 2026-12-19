import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestHiristPage(unittest.TestCase):
    def setUp(self):
        self.html = open(os.path.join(ROOT, "docs", "hirist.html"), encoding="utf-8").read()

    def test_self_contained_and_no_key(self):
        self.assertNotRegex(self.html, r'<script[^>]+src="http')
        self.assertNotIn('type="password"', self.html)

    def test_states_provenance(self):
        self.assertIn("Real hirist MCP data", self.html)

    def test_data_is_real_and_complete(self):
        data = json.load(open(os.path.join(ROOT, "docs", "hirist.json"), encoding="utf-8"))
        self.assertEqual(data["disclosure"][0]["total"], 95715)
        self.assertTrue(data["top_skills"])
        self.assertIn("pulled_at", data)

    def test_index_links_to_it(self):
        index = open(os.path.join(ROOT, "docs", "index.html"), encoding="utf-8").read()
        self.assertIn("hirist.html", index)


if __name__ == "__main__":
    unittest.main()
