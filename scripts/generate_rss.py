#!/usr/bin/env python3
"""Build RSS from published article cards and their existing page metadata."""

import argparse
import json
from datetime import datetime, timezone
from email.utils import format_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://www.medicallawturkey.com/"
ATOM = "http://www.w3.org/2005/Atom"
MEDIA = "http://search.yahoo.com/mrss/"
ET.register_namespace("atom", ATOM)
ET.register_namespace("media", MEDIA)


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.cards = []
        self.meta = {}
        self.canonical = None
        self.schemas = []
        self.buffer = None
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and "cs-card" in attrs.get("class", "").split():
            self.cards.append(urljoin(SITE, attrs.get("href", "")))
        if tag == "meta":
            self.meta[attrs.get("name", attrs.get("property", ""))] = attrs.get("content", "")
        if tag == "link" and "canonical" in attrs.get("rel", "").split():
            self.canonical = attrs.get("href")
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.buffer = ""

    def handle_data(self, data):
        if self.buffer is not None:
            self.buffer += data

    def handle_endtag(self, tag):
        if tag == "script" and self.buffer is not None:
            self.schemas.append(json.loads(self.buffer))
            self.buffer = None


def nodes(value):
    if isinstance(value, list):
        for item in value:
            yield from nodes(item)
    elif isinstance(value, dict):
        yield value
        yield from nodes(value.get("@graph", []))


def timestamp(value):
    if not isinstance(value, str) or "T" not in value:
        return None
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return result.astimezone(timezone.utc) if result.utcoffset() is not None else None
    except ValueError:
        return None


def build():
    archive = Page((ROOT / "articles.html").read_text(encoding="utf-8"))
    urls = list(dict.fromkeys(archive.cards))
    if not urls:
        raise ValueError("Article archive has no cards")
    entries = []
    for url in urls:
        parts = urlsplit(url)
        if parts.netloc != urlsplit(SITE).netloc or parts.query or parts.fragment:
            raise ValueError(f"Unexpected article URL: {url}")
        path = ROOT / parts.path.lstrip("/")
        if path.parent != ROOT or path.suffix != ".html":
            raise ValueError(f"Unexpected article path: {path}")
        page = Page(path.read_text(encoding="utf-8"))
        article = next((node for node in nodes(page.schemas)
                        if set([node.get("@type")] if isinstance(node.get("@type"), str)
                               else node.get("@type", [])) & {"Article", "BlogPosting"}), {})
        title = article.get("headline") or page.meta.get("og:title")
        description = page.meta.get("description") or article.get("description")
        if page.canonical != url or not title or not description:
            raise ValueError(f"Missing or mismatched metadata: {url}")
        published = timestamp(article.get("datePublished") or page.meta.get("article:published_time"))
        modified = timestamp(article.get("dateModified"))
        entries.append({"url": url, "title": title, "description": description,
                        "published": published, "modified": modified,
                        "image": page.meta.get("og:image"),
                        "category": article.get("articleSection")})
    entries.sort(key=lambda x: x["published"] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")
    for key, value in [("title", "Medical Law Türkiye — Articles"),
                       ("link", SITE + "articles.html"),
                       ("description", "Practical guides to medical records, patient rights and medical law in Türkiye."),
                       ("language", "en")]:
        ET.SubElement(channel, key).text = value
    ET.SubElement(channel, f"{{{ATOM}}}link", {
        "href": SITE + "rss.xml", "rel": "self", "type": "application/rss+xml"})
    dates = [date for e in entries for date in (e["published"], e["modified"]) if date]
    if dates:
        ET.SubElement(channel, "lastBuildDate").text = format_datetime(max(dates), usegmt=True)
    for entry in entries:
        item = ET.SubElement(channel, "item")
        for key in ("title", "link", "description"):
            ET.SubElement(item, key).text = entry["url"] if key == "link" else entry[key]
        ET.SubElement(item, "guid", {"isPermaLink": "true"}).text = entry["url"]
        if entry["published"]:
            ET.SubElement(item, "pubDate").text = format_datetime(entry["published"], usegmt=True)
        if entry["category"]:
            ET.SubElement(item, "category").text = str(entry["category"])
        if entry["image"]:
            ET.SubElement(item, f"{{{MEDIA}}}content", {"url": urljoin(SITE, entry["image"]), "medium": "image"})
    ET.indent(rss, space="  ")
    return ET.tostring(rss, encoding="utf-8", xml_declaration=True) + b"\n", entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate RSS metadata without writing")
    args = parser.parse_args()
    data, entries = build()
    if not args.check:
        (ROOT / "rss.xml").write_bytes(data)
    print(f"RSS {'validated' if args.check else 'generated'}: {len(entries)} unique articles; "
          f"{sum(e['published'] is not None for e in entries)} verified publication timestamps.")


if __name__ == "__main__":
    main()
