"""Keep the direct Mac download, catalog and setup instructions in sync."""

import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

from test_build_byline import Page

SITE = Path(__file__).resolve().parents[1]
PRODUCT = SITE / "tintchord"
GUIDE = PRODUCT / "guide"
ROOT = "https://apps.remnantsecurity.com/tintchord/"
REPO = "https://github.com/itrimble/tintchord"


class TintChordTests(unittest.TestCase):
    def test_public_listing_and_guide_destinations(self):
        home = (SITE / "index.html").read_text()
        self.assertEqual(home.count("<h3>TintChord</h3>"), 1)
        article = home.split('<article class="card" id="tintchord">')[1].split("</article>")[0]
        self.assertIn('href="./tintchord/"', article)
        self.assertIn('href="./tintchord/guide/"', article)
        self.assertNotIn("apps.apple.com", article)
        self.assertIn("Free", article)
        guide = Page(GUIDE / "index.html")
        sections = [node["id"] for node in guide.tags("h2") if "id" in node]
        for name in ("support", "privacy"):
            self.assertIn(name, sections)
            self.assertIn(f'href="./tintchord/guide/#{name}"', (SITE / f"{name}.html").read_text())

    def test_same_version_and_free_download(self):
        page = Page(PRODUCT / "index.html")
        version = page.schema["softwareVersion"]
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        download = f"{REPO}/releases/download/v{version}/TintChord-{version}.dmg"
        for folder in (SITE, PRODUCT, GUIDE):
            doc = Page(folder / "index.html")
            targets = {a["href"] for a in doc.tags("a") if "href" in a}
            self.assertIn(download, targets)
            self.assertIn(REPO, targets)
            if folder != SITE:
                self.assertEqual(doc.schema["softwareVersion"], version)
                self.assertEqual(doc.schema["downloadUrl"], download)
                self.assertEqual(float(doc.schema["offers"]["price"]), 0)
                self.assertEqual(doc.schema["offers"]["priceCurrency"], "USD")
                self.assertIn("Apple silicon", doc.schema["operatingSystem"])
                self.assertIn("Intel", doc.schema["operatingSystem"])
        guide = (GUIDE / "index.html").read_text()
        self.assertIn(download + ".sha256", guide)
        self.assertRegex(guide, r'<code id="checksum">[0-9a-f]{64}</code>')

    def test_static_content_metadata_and_anchors(self):
        for folder in (PRODUCT, GUIDE):
            doc = Page(folder / "index.html")
            url = ROOT + ("guide/" if folder == GUIDE else "")
            self.assertEqual(len(doc.tags("h1")), 1)
            self.assertEqual(doc.schema["url"], url)
            self.assertEqual([a["href"] for a in doc.tags("link") if a.get("rel") == "canonical"], [url])
            for sitemap in (SITE, PRODUCT):
                locations = ET.parse(sitemap / "sitemap.xml").findall(".//{*}loc")
                self.assertEqual([loc.text for loc in locations].count(url), 1)
            og = {m["property"]: m["content"] for m in doc.tags("meta") if "property" in m}
            self.assertEqual(og["og:url"], url)
            self.assertEqual(og["og:image"], ROOT + "og-image.png")
            self.assertEqual(og["og:image"], doc.schema["image"])
            self.assertEqual((og["og:image:width"], og["og:image:height"]), ("1200", "630"))
            ids = [a["id"] for _, a in doc.elements if "id" in a]
            self.assertEqual(len(ids), len(set(ids)))
            for link in doc.tags("a"):
                target = urlsplit(link["href"])
                if target.netloc or not target.fragment:
                    continue
                other = (folder / target.path).resolve()
                target_ids = [a.get("id") for _, a in Page(other / "index.html").elements]
                self.assertIn(target.fragment, target_ids)
        self.assertIn("original colors", (PRODUCT / "index.html").read_text().lower())

    def test_dated_captions_and_no_external_assets(self):
        for folder in (PRODUCT, GUIDE):
            doc = Page(folder / "index.html")
            for tag, attrs in doc.elements:
                for key in ("src", "href", "data-src", "poster", "srcset"):
                    if key not in attrs:
                        continue
                    target = urlsplit(attrs[key])
                    if target.scheme or target.netloc:
                        self.assertTrue(tag == "a" or attrs.get("rel") == "canonical", attrs[key])
                    elif target.path:
                        asset = (folder / target.path).resolve()
                        self.assertTrue(asset.is_relative_to(PRODUCT) and asset.exists(), attrs[key])
            for image in doc.tags("img"):
                self.assertIn("alt", image)
                self.assertTrue(int(image["width"]) > 0 and int(image["height"]) > 0)
            html = (folder / "index.html").read_text()
            captions = re.findall(r"<figcaption[^>]*>(.*?)</figcaption>", html, flags=re.S)
            self.assertGreater(len(captions), 0)
            self.assertEqual(len(captions), len(doc.tags("figure")))
            for caption in captions:
                self.assertRegex(caption, r"<em>.*\w+ \d{1,2}, 20\d{2}.*</em>")
        videos = Page(PRODUCT / "index.html").tags("video")
        self.assertEqual(len(videos), 2)
        for video in videos:
            self.assertIn("poster", video)
            self.assertIn("aria-label", video)
            self.assertNotIn("autoplay", video)
            self.assertIn("playsinline", video)
            self.assertEqual(video["preload"], "none")
        page = Page(PRODUCT / "index.html")
        self.assertEqual(len(page.tags("source")), 4)
        self.assertEqual(len(page.tags("track")), 2)
        for track in page.tags("track"):
            self.assertEqual(track["kind"], "captions")
            self.assertEqual(track["srclang"], "en")
            captions = (PRODUCT / track["src"]).read_text()
            self.assertTrue(captions.startswith("WEBVTT"))
            self.assertIn(" --> ", captions)
        self.assertIn("Read the tour", (PRODUCT / "index.html").read_text())
        for js in (PRODUCT / "assets").glob("*.js"):
            self.assertNotIn("posthog.com", js.read_text().lower())
            self.assertNotIn("example.com", js.read_text().lower())
        self.assertTrue((PRODUCT / "og-image.png").is_file())
        self.assertLess(sum(p.stat().st_size for p in PRODUCT.rglob("*") if p.is_file()), 15_000_000)
