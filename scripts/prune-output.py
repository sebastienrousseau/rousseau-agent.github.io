#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reduce the built site to what the host should serve.

- ssg writes sitemap.xml, rss.xml, news-sitemap.xml, robots.txt and
  manifest.json into every page directory as well as the root; pages
  link only the root copies, so the nested ones are removed. The news
  sitemap (this site has no news articles), the CNAME only GitHub Pages
  read, and ssg's build caches (.meta, .ssg-cache,
  .ssg-plugin-cache.json) are removed too.
- The English 404 page is published only as the root 404.html, marked
  noindex, so /404/ is not a 200 page that search engines report as a
  soft 404; the per-locale copies go, and so do the 404 items in the
  RSS, Atom and JSON feeds.
- security.txt (RFC 9116) is published at /.well-known/security.txt
  and at the root, from local-assets/security.txt.

Idempotent: a second run leaves the tree unchanged.

Usage: prune-output.py <output-dir>
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

NESTED_COPIES = ("sitemap.xml", "rss.xml", "news-sitemap.xml", "robots.txt", "manifest.json")
DROPPED_FILES = ("news-sitemap.xml", "CNAME", ".ssg-plugin-cache.json")
DROPPED_DIRS = (".meta", ".ssg-cache", "partials")
NOT_FOUND = "404"
LOCALES = ("fr", "de", "es", "ja", "pt-BR", "zh-Hans")
ROBOTS_META = re.compile(r'<meta name="robots" content="[^"]*"\s*/?>')
NOINDEX = '<meta name="robots" content="noindex, follow">'
SECURITY_TXT = Path(__file__).resolve().parents[1] / "local-assets" / "security.txt"


def drop_nested_copies(out: Path) -> int:
    removed = 0
    for page in out.rglob("index.html"):
        if page.parent == out:
            continue
        for name in NESTED_COPIES:
            copy = page.parent / name
            if copy.is_file():
                copy.unlink()
                removed += 1
    for name in DROPPED_FILES:
        (out / name).unlink(missing_ok=True)
    for name in DROPPED_DIRS:
        shutil.rmtree(out / name, ignore_errors=True)
    return removed


def publish_not_found(out: Path) -> None:
    page = out / NOT_FOUND / "index.html"
    if page.is_file():
        text = page.read_text(encoding="utf-8")
        text, count = ROBOTS_META.subn(NOINDEX, text)
        if count != 1:
            sys.exit(f"prune-output: expected one robots meta in {page}, found {count}")
        (out / "404.html").write_text(text, encoding="utf-8")
    elif not (out / "404.html").is_file():
        sys.exit("prune-output: no 404 page was built")
    for prefix in ("",) + LOCALES:
        shutil.rmtree(out / prefix / NOT_FOUND, ignore_errors=True)


def _is_not_found(url: str) -> bool:
    return url.rstrip("/").endswith("/" + NOT_FOUND)


def prune_feeds(out: Path) -> None:
    for name, tag, link in (("rss.xml", "item", r"<link>([^<]+)</link>"), ("atom.xml", "entry", r'<link href="([^"]+)"')):
        path = out / name
        if not path.is_file():
            continue

        def keep(match: re.Match[str], link: str = link) -> str:
            found = re.search(link, match.group(0))
            return "" if found and _is_not_found(found.group(1)) else match.group(0)

        text = re.sub(rf"\s*<{tag}>.*?</{tag}>", keep, path.read_text(encoding="utf-8"), flags=re.DOTALL)
        path.write_text(text, encoding="utf-8")
    feed_path = out / "feed.json"
    if feed_path.is_file():
        feed = json.loads(feed_path.read_text(encoding="utf-8"))
        feed["items"] = [i for i in feed.get("items", []) if not _is_not_found(i.get("url", ""))]
        feed_path.write_text(json.dumps(feed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def publish_security_txt(out: Path) -> None:
    text = SECURITY_TXT.read_text(encoding="utf-8")
    (out / ".well-known").mkdir(exist_ok=True)
    (out / ".well-known" / "security.txt").write_text(text, encoding="utf-8")
    (out / "security.txt").write_text(text, encoding="utf-8")


def main(argv: list[str]) -> None:
    if len(argv) != 2:
        sys.exit(__doc__.strip().splitlines()[-1])
    out = Path(argv[1])
    removed = drop_nested_copies(out)
    publish_not_found(out)
    prune_feeds(out)
    publish_security_txt(out)
    print(f"    prune:    removed {removed} nested copies; 404 published as 404.html only")


if __name__ == "__main__":
    main(sys.argv)
