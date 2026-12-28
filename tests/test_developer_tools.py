"""Baton and StrixLive are public; Flightdeck stays in development while it has no download."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DeveloperToolCards(unittest.TestCase):
    def setUp(self):
        self.html = (ROOT / "index.html").read_text()

    def card(self, slug, name):
        card, = re.findall(rf'<article class="card" id="{slug}">(.*?)</article>', self.html, re.S)
        self.assertEqual(self.html.count(f"<h3>{name}</h3>"), 1)
        self.assertIn(f"<h3>{name}</h3>", card)
        self.assertIn(f'href="https://{slug}.remnantsecurity.com/"', card)
        return card

    def test_public_projects(self):
        coming_soon = self.html.index("<h2>Coming soon")
        for slug, name, licence in (("baton", "Baton", "MIT"), ("strixlive", "StrixLive", "Apache 2.0")):
            card = self.card(slug, name)
            self.assertIn(licence, card)
            self.assertIn(f'href="https://github.com/itrimble/{slug}"', card)
            self.assertLess(self.html.index(card), coming_soon)
        self.assertIn("No installer", self.card("strixlive", "StrixLive"))
        self.assertTrue((ROOT / "icons/baton.png").is_file())

    def test_flightdeck_has_no_download(self):
        card = self.card("flightdeck", "Flightdeck")
        self.assertIn("In development", card)
        self.assertIn("No public download", card)
        self.assertEqual(len(re.findall("href=", card)), 1)
        position = self.html.index(card)
        self.assertLess(self.html.index("<h2>Coming soon"), position)
        self.assertLess(position, self.html.index("<h2>Web tools"))
        self.assertTrue((ROOT / "icons/flightdeck.png").is_file())


if __name__ == "__main__":
    unittest.main()
