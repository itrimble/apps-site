"""Keep Loose Ends in the development section while it has no download."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class LooseEndsCard(unittest.TestCase):
    def test_app_card(self):
        html = (ROOT / "index.html").read_text()
        title = "<h3>Loose Ends</h3>"
        self.assertEqual(html.count(title), 1)
        self.assertLess(html.index("<h2>Coming soon"), html.index(title))
        self.assertLess(html.index(title), html.index("<h2>Web tools"))
        card, = [s for s in re.findall(r"<article\b.*?</article>", html, re.S) if title in s]
        self.assertIn("In development · Mac", card)
        self.assertIn("No app download", card)
        self.assertEqual(re.findall(r'href="([^"]+)"', card), ["https://loose-ends.remnantsecurity.com/"])
        self.assertTrue((ROOT / "icons" / "looseends.png").is_file())
