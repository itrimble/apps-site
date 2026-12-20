"""Check the cross-platform release and its setup link separately from a store listing."""
import re
import unittest
from pathlib import Path


class ConductorCard(unittest.TestCase):
    def test_downloads_and_guide(self):
        root = Path(__file__).resolve().parents[1]
        html = (root / "index.html").read_text()
        self.assertEqual(html.count("<h3>Conductor</h3>"), 1)
        card, = re.findall(r'<article class="card" id="conductor">(.*?)</article>', html, re.S)
        self.assertIn("Free · macOS, Linux &amp; Windows", card)
        self.assertIn("MIT license", card)
        self.assertNotIn("apps.apple.com", card)
        self.assertIn('src="/icons/conductor.png"', card)
        self.assertTrue((root / "icons/conductor.png").is_file())
        base = "https://conductor.remnantsecurity.com/"
        self.assertCountEqual(re.findall(r'href="([^"]+)"', card), [
            base, base + "guide/", base + "#download", "https://github.com/itrimble/conductor-fleet",
        ])
