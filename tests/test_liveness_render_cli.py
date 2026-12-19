import json
import os
import tempfile
import unittest
from unittest import mock

from jobtruth import liveness, render
from jobtruth.cli import main

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestLiveness(unittest.TestCase):
    def test_404_is_dead(self):
        import urllib.error
        err = urllib.error.HTTPError("https://x/1", 404, "gone", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=err):
            r = liveness.check("https://x/1")
        self.assertEqual(r["status"], "dead")
        self.assertEqual(r["http"], 404)

    def test_500_is_unknown_not_dead(self):
        import urllib.error
        err = urllib.error.HTTPError("https://x/1", 500, "boom", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=err):
            self.assertEqual(liveness.check("https://x/1")["status"], "unknown")

    def test_network_error_is_unknown(self):
        with mock.patch("urllib.request.urlopen", side_effect=OSError("dns")):
            self.assertEqual(liveness.check("https://x/1")["status"], "unknown")

    def test_live_page(self):
        resp = mock.MagicMock()
        resp.status = 200
        resp.__enter__ = lambda s: resp
        resp.__exit__ = lambda *a: False
        with mock.patch("urllib.request.urlopen", return_value=resp):
            self.assertEqual(liveness.check("https://x/1")["status"], "live")

    def test_check_stamps_a_time(self):
        with mock.patch("urllib.request.urlopen", side_effect=OSError("dns")):
            self.assertTrue(liveness.check("https://x/1")["checked_at"].endswith("Z"))


class TestRender(unittest.TestCase):
    def test_placeholder_replaced_and_escaping(self):
        data = json.load(open(os.path.join(ROOT, "docs", "data.json"), encoding="utf-8"))
        html = render.render(data)
        self.assertNotIn("__DATA_JSON__", html)
        self.assertNotRegex(html, r'<script[^>]+src="http')
        data["rows"][0]["title"] = "</script><script>alert(1)</script>"
        self.assertNotIn("</script><script>alert(1)", render.render(data))


class TestCli(unittest.TestCase):
    def test_build_then_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "data.json")
            page = os.path.join(tmp, "index.html")
            self.assertEqual(main(["build", "--raw", os.path.join(ROOT, "fixtures", "raw", "lever.json"),
                                   "--liveness", os.path.join(tmp, "missing.json"), "--out", out]), 0)
            self.assertEqual(main(["render", "--data", out, "--out", page]), 0)
            self.assertTrue(os.path.getsize(page) > 5000)


if __name__ == "__main__":
    unittest.main()
