"""Keep the game in the development section while it has no public download."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PlasticFrontCard(unittest.TestCase):
    def test_game_card(self):
        html = (ROOT / "index.html").read_text()
        title = "<h3>Plastic Front</h3>"
        self.assertEqual(html.count(title), 1)
        self.assertLess(html.index("<h2>Coming soon"), html.index(title))
        self.assertLess(html.index(title), html.index("<h2>Web tools"))
        card, = [s for s in re.findall(r"<article\b.*?</article>", html, re.S) if title in s]
        self.assertIn("In development · Mac &amp; Linux", card)
        self.assertIn("No public download", card)
        self.assertEqual(re.findall(r'href="([^"]+)"', card),
                         ["https://plasticfront.remnantsecurity.com/"])
        self.assertIn('src="/icons/plasticfront.png"', card)
        self.assertTrue((ROOT / "icons" / "plasticfront.png").is_file())
