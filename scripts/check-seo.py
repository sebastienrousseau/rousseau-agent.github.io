#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check the built site for URL, hreflang, Open Graph, and indexability
defects reported by Google Search Console, Bing Webmaster Tools, and Ahrefs.

Usage: python3 scripts/check-seo.py [site_dir] [base_url]

Fails (exit 1) when a built page:
- has no canonical URL, or one that is not its own directory URL on base_url;
- has an og:url that differs from its canonical;
- has no og:image;
- links internally to /x/index.html instead of /x/;
- names an hreflang alternate that was not built;
- carries duplicate hreflang language codes;
or when a sitemap <loc> is not a built page, or the 404 page is not noindex.
Standard library only.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

CANONICAL = re.compile(r'<link rel="canonical" href="([^"]*)"')
OG_URL = re.compile(r'<meta property="og:url" content="([^"]*)"')
OG_IMAGE = re.compile(r'<meta property="og:image" content="([^"]+)"')
HREFLANG = re.compile(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]*)"')
INDEX_LINK = re.compile(r'href="(?:/|https://rousseau-agent\.com/)[^"]*index\.html"')
LOC = re.compile(r"<loc>([^<]+)</loc>")


def page_url(base: str, out: Path, page: Path) -> str:
    rel = page.parent.relative_to(out).as_posix()
    return f"{base}/" if rel == "." else f"{base}/{rel}/"


def built(base: str, out: Path, url: str) -> bool:
    if not url.startswith(base + "/"):
        return False
    return (out / url[len(base) + 1:] / "index.html").is_file()


def page_errors(base: str, out: Path, page: Path) -> list[str]:
    text = page.read_text(encoding="utf-8", errors="ignore")
    want = page_url(base, out, page)
    errors = []
    canon = CANONICAL.search(text)
    if not canon or canon.group(1) != want:
        errors.append(f"canonical {canon.group(1) if canon else None!r}, want {want!r}")
    og = OG_URL.search(text)
    if og and og.group(1) != want:
        errors.append(f"og:url {og.group(1)!r}, want {want!r}")
    if not OG_IMAGE.search(text):
        errors.append("missing og:image")
    if INDEX_LINK.search(text):
        errors.append("internal link to index.html")
    seen_langs: set[str] = set()
    for lang, target in HREFLANG.findall(text):
        if lang in seen_langs:
            errors.append(f"duplicate hreflang {lang!r}")
        seen_langs.add(lang)
        if not built(base, out, target):
            errors.append(f"hreflang target {target!r} not built")
    return errors


def site_errors(base: str, out: Path) -> list[str]:
    errors = []
    for page in sorted(out.rglob("index.html")):
        if page.parent.name == "_csp":
            continue
        rel = page.relative_to(out).as_posix()
        errors += [f"{rel}: {e}" for e in page_errors(base, out, page)]
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    errors += [f"sitemap.xml: {u} is not a built page" for u in LOC.findall(sitemap) if not built(base, out, u)]
    if 'content="noindex' not in (out / "404.html").read_text(encoding="utf-8"):
        errors.append("404.html: not noindex")
    return errors


def main(argv: list[str]) -> int:
    out = Path(argv[1] if len(argv) > 1 else "public")
    base = (argv[2] if len(argv) > 2 else "https://rousseau-agent.com").rstrip("/")
    errors = site_errors(base, out)
    for e in errors:
        print(e, file=sys.stderr)
    pages = sum(1 for _ in out.rglob("index.html"))
    print(f"check-seo: {pages} pages, {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
