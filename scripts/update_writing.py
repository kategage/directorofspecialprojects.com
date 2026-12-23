"""Pull the latest posts from Substack and Medium into index.html.

Rewrites everything between <!-- writing:start --> and <!-- writing:end -->.
Runs daily from .github/workflows/update-writing.yml; you can also run it by hand:
    python3 scripts/update_writing.py
"""

import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path

FEEDS = [
    ("substack", "Substack", "https://kategage.substack.com/feed"),
    ("medium", "Medium", "https://medium.com/feed/@kategage"),
]
INDEX = Path(__file__).resolve().parent.parent / "index.html"
START, END = "<!-- writing:start -->", "<!-- writing:end -->"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (personal site feed reader)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return ET.fromstring(r.read())


def listed(page):
    """Posts already on the page, keyed by link."""
    labels = {key: label for key, label, _ in FEEDS}
    rows = re.findall(
        r'<li><time datetime="([^"]+)">[^<]*</time><a href="([^"]+)">(.*?)</a><span class="src (\w+)">', page)
    return {html.unescape(link): {"key": key, "label": labels[key], "title": html.unescape(title),
                                  "link": html.unescape(link), "date": date.fromisoformat(day)}
            for day, link, title, key in rows}


def posts(page):
    # Start from what's listed, so nothing disappears when a feed is blocked
    # or when an old post drops off the end of a feed.
    out, worked = listed(page), 0
    for key, label, url in FEEDS:
        try:
            root = fetch(url)
        except Exception as e:
            print(f"::warning::{label} feed failed ({e}); keeping its listed posts")
            continue
        worked += 1
        for item in root.findall("./channel/item"):
            link = re.sub(r"\?source=.*$", "", (item.findtext("link") or "").strip())
            out[link] = {
                "key": key,
                "label": label,
                "title": (item.findtext("title") or "").strip(),
                "link": link,
                "date": parsedate_to_datetime(item.findtext("pubDate")).date(),
            }
    if not worked:
        sys.exit("every feed failed; leaving index.html alone")
    return sorted(out.values(), key=lambda p: p["date"], reverse=True)


def render(items):
    rows = []
    for p in items:
        rows.append(
            f'        <li><time datetime="{p["date"]:%Y-%m-%d}">{p["date"]:%b %Y}</time>'
            f'<a href="{html.escape(p["link"])}">{html.escape(p["title"])}</a>'
            f'<span class="src {p["key"]}">{p["label"]}</span></li>'
        )
    return f'{START}\n      <ul class="posts">\n' + "\n".join(rows) + f"\n      </ul>\n      {END}"


def main():
    page = INDEX.read_text()
    items = posts(page)
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: render(items), page, flags=re.S)
    if new != page:
        INDEX.write_text(new)
        print(f"updated writing list: {len(items)} posts")
    else:
        print("no change")


if __name__ == "__main__":
    main()
