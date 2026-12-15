"""The public catalog, product page, and installation guide describe one download."""

import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

from test_build_byline import Page

SITE = Path(__file__).resolve().parents[1]
PRODUCT = SITE / "voice-by-default"
GUIDE = PRODUCT / "guide"
ROOT_URL = "https://apps.remnantsecurity.com/voice-by-default/"
REPO = "https://github.com/itrimble/coding_voiceby_default"


class VoiceByDefaultPageTests(unittest.TestCase):
    def setUp(self):
        self.pages = {folder: Page(folder / "index.html") for folder in (PRODUCT, GUIDE)}

    def test_public_card_and_help_links(self):
        home = (SITE / "index.html").read_text()
        title = "<h3>Voice by Default</h3>"
        self.assertEqual(home.count(title), 1)
        self.assertLess(home.index(title), home.index("Portfolio-only"))
        self.assertIn('href="./voice-by-default/"', home)
        for name, section in (("support", "support"), ("privacy", "privacy")):
            self.assertIn(f'href="./voice-by-default/guide/#{section}"',
                          (SITE / f"{name}.html").read_text())

    def test_version_price_and_sitemaps(self):
        version = self.pages[PRODUCT].schema["softwareVersion"]
        url = f"{REPO}/releases/download/v{version}/Voice-by-Default-{version}-arm64.zip"
        for folder, page in self.pages.items():
            expected = ROOT_URL + ("guide/" if folder == GUIDE else "")
            canonical, = [a["href"] for a in page.tags("link") if a.get("rel") == "canonical"]
            self.assertEqual(canonical, expected)
            for root in (SITE, PRODUCT):
                links = ET.parse(root / "sitemap.xml").findall(".//{*}loc")
                self.assertEqual([node.text for node in links].count(canonical), 1)
            self.assertEqual(page.schema["url"], canonical)
            self.assertEqual(page.schema["downloadUrl"], url)
            self.assertEqual(page.schema["offers"]["price"], "0")
            self.assertEqual(page.schema["offers"]["priceCurrency"], "USD")
            self.assertEqual(page.schema["softwareVersion"], version)
            self.assertIn("Apple silicon", page.schema["operatingSystem"])
            self.assertIn(url, [a.get("href") for a in page.tags("a")])
            self.assertTrue((SITE / urlsplit(page.schema["image"]).path.lstrip("/")).is_file())
        self.assertRegex((GUIDE / "index.html").read_text(), r'id="checksum">[0-9a-f]{64}<')

    def test_same_pay_what_you_want_listing_across_pages(self):
        shop = "https://remnantsecurity.gumroad.com/l/voice-by-default"
        for page in (Page(SITE / "index.html"), *self.pages.values()):
            self.assertIn(shop, [link.get("href") for link in page.tags("a")])
        self.assertIn("../#tour", [a.get("href") for a in self.pages[GUIDE].tags("a")])
        self.assertIn("tour", [a.get("id") for _, a in self.pages[PRODUCT].elements])

    def test_local_media_navigation_and_captions(self):
        for folder, page in self.pages.items():
            ids = {attrs["id"] for _, attrs in page.elements if "id" in attrs}
            for tag, attrs in page.elements:
                for key in ("href", "src", "poster", "data-src", "srcset"):
                    if key not in attrs:
                        continue
                    url = urlsplit(attrs[key])
                    if url.scheme or url.netloc:
                        self.assertTrue(tag == "a" or attrs.get("rel") == "canonical", attrs[key])
                    elif url.path:
                        asset = (folder / url.path).resolve()
                        self.assertTrue(asset.is_relative_to(PRODUCT) and asset.exists(), attrs[key])
                    elif url.fragment:
                        self.assertIn(url.fragment, ids)
            for img in page.tags("img"):
                self.assertIn("alt", img)
            markup = (folder / "index.html").read_text()
            captions = re.findall(r"<figcaption[^>]*>(.*?)</figcaption>", markup, flags=re.S)
            self.assertEqual(len(captions), len(page.tags("figure")))
            self.assertGreater(len(captions), 0)
            for caption in captions:
                self.assertRegex(caption, r"\w+ \d{1,2}, 20\d{2}")

    def test_clips_have_a_local_fallback_poster_and_controls(self):
        page = self.pages[PRODUCT]
        self.assertEqual(len(page.tags("video")), 2)
        for video in page.tags("video"):
            self.assertIn("muted", video)
            self.assertNotIn("autoplay", video)
            self.assertEqual(video["preload"], "none")
            self.assertTrue(video["poster"].endswith(".webp"))
            self.assertIn("Play video: " + video["aria-label"],
                          [b.get("aria-label") for b in page.tags("button")])
        self.assertEqual({s["data-src"] for s in page.tags("source")},
                         {f"media/{clip}.{ext}" for clip in ("loop", "reel") for ext in ("webm", "mp4")})
