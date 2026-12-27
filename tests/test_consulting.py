"""The consulting service is linked from the page chrome, never listed as an app."""
import re
import unittest
from pathlib import Path


class ConsultingLink(unittest.TestCase):
    def test_nav_and_footer_only(self):
        html = (Path(__file__).resolve().parents[1] / "index.html").read_text()
        link = 'href="https://consulting.remnantsecurity.com/"'
        nav, = re.findall(r'<nav class="nav">(.*?)</nav>', html, re.S)
        footer, = re.findall(r'<footer class="footer">(.*?)</footer>', html, re.S)
        self.assertEqual((nav.count(link), footer.count(link), html.count(link)), (1, 1, 2))


if __name__ == "__main__":
    unittest.main()
