import json
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET


SITE = Path(__file__).resolve().parents[1]
PRODUCT = SITE / "build-byline"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.elements = []
        self.schema = None
        self.in_schema = False
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.elements.append((tag, attrs))
        if tag == "script":
            self.in_schema = attrs.get("type") == "application/ld+json"

    def handle_data(self, data):
        if self.in_schema:
            self.schema = json.loads(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_schema = False

    def tags(self, name):
        return [attrs for tag, attrs in self.elements if tag == name]


class BuildBylinePageTests(unittest.TestCase):
    def setUp(self):
        self.page = Page(PRODUCT / "index.html")

    def test_portfolio_sitemap_and_metadata_agree(self):
        portfolio = Page(SITE / "index.html")
        self.assertIn("./build-byline/", [a.get("href") for a in portfolio.tags("a")])
        canonical, = [a["href"] for a in self.page.tags("link") if a.get("rel") == "canonical"]
        locations = ET.parse(SITE / "sitemap.xml").findall(".//{*}loc")
        self.assertIn(canonical, [loc.text for loc in locations])
        self.assertEqual(self.page.schema["url"], canonical)
        self.assertEqual(self.page.schema["name"], "Build Byline")
        self.assertNotIn("offers", self.page.schema)

    def test_embedded_assets_are_local_and_present(self):
        for tag, attrs in self.page.elements:
            for attr in ("src", "poster", "href"):
                if attr not in attrs:
                    continue
                url = urlsplit(attrs[attr])
                if url.scheme or url.netloc:
                    self.assertIn(tag, ("a", "link"))
                    if tag == "link":
                        self.assertEqual(attrs["rel"], "canonical")
                    continue
                if url.path:
                    self.assertTrue((PRODUCT / url.path).exists(), attrs[attr])
        for img in self.page.tags("img"):
            self.assertIn("alt", img)
        social, = [m["content"] for m in self.page.tags("meta") if m.get("property") == "og:image"]
        self.assertTrue((SITE / urlsplit(social).path.lstrip("/")).is_file())

    def test_capture_picker_and_opt_in_video(self):
        radios = [i for i in self.page.tags("input") if i["type"] == "radio"]
        self.assertEqual(sum("checked" in i for i in radios), 1)
        self.assertEqual({i["id"] for i in radios}, {l["for"] for l in self.page.tags("label")})
        self.assertEqual(len(radios), len([f for f in self.page.tags("figure") if "frame" in f.get("class", "").split()]))
        video, = self.page.tags("video")
        self.assertIn("controls", video)
        self.assertNotIn("autoplay", video)
        self.assertEqual(video["preload"], "none")


if __name__ == "__main__":
    unittest.main()
