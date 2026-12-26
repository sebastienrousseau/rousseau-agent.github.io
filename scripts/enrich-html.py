#!/usr/bin/env python3
"""Post-build SEO, Open Graph, JSON-LD, and provenance enrichment passes:

  1. Signed content provenance — writes a SHA-256 fingerprint alongside
     every built HTML page (`provenance.json`).
  2. og:url — set to the page's canonical URL.
  3. og:image + twitter:image fallback — ensures every built page (including
     auto-generated tag archives) carries a valid 1200x630 Open Graph card
     (eliminates Ahrefs / ssg audit missing-og:image warnings).
  4. Tag archive index hygiene — marks thin auto-generated /tags/* pages
     noindex, follow so Google Search Console and Bing focus crawl budget
     on the 680 canonical pages in sitemap.xml.
  5. FAQPage JSON-LD — emits valid schema.org FAQPage structured data
     matching the visible <details class="faq-item"> accordion on any page
     that carries an FAQ section.
  6. Internal links in directory form (/x/index.html -> /x/).
"""
from __future__ import annotations

import hashlib
import html as html_lib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "public"
OG_IMAGE = "https://cloudcdn.pro/rousseau/v1/og/card.png"
INDEX_HREF = re.compile(r'href="(/(?:[^"]*/)?)index\.html"')
FAQ_ITEM_RE = re.compile(
    r'<details\s+class="faq-item"[^>]*>\s*<summary[^>]*>([\s\S]*?)</summary>\s*<div\s+class="faq-answer"[^>]*>([\s\S]*?)</div>\s*</details>',
    re.IGNORECASE,
)
TAG_STRIP_RE = re.compile(r"<[^>]+>")


def inject_meta(html: str, key: str, content: str) -> str:
    """Replace or insert a <meta property/name="{key}" content="…"> tag."""
    attr = "property" if key.startswith("og:") else "name"
    pat = re.compile(
        rf'<meta[^>]+(?:property|name)="{re.escape(key)}"[^>]*content="[^"]*"[^>]*/?>',
        re.IGNORECASE,
    )
    tag = f'<meta {attr}="{key}" content="{content}"/>'
    if pat.search(html):
        return pat.sub(tag, html, 1)
    return html.replace("</head>", tag + "</head>", 1)


def ensure_meta(html: str, key: str, content: str) -> str:
    """Insert a meta tag only if absent."""
    pat = re.compile(rf'(?:property|name)="{re.escape(key)}"', re.IGNORECASE)
    if pat.search(html):
        return html
    attr = "property" if key.startswith("og:") else "name"
    return html.replace("</head>", f'<meta {attr}="{key}" content="{content}"/></head>', 1)


def clean_text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html_lib.unescape(TAG_STRIP_RE.sub(" ", fragment))).strip()


def inject_faq_jsonld(html: str) -> str:
    if '"FAQPage"' in html or 'class="faq-item"' not in html:
        return html
    items = FAQ_ITEM_RE.findall(html)
    if not items:
        return html
    entities = []
    for q_raw, a_raw in items:
        q = clean_text(q_raw)
        a = clean_text(a_raw)
        if q and a:
            entities.append({
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            })
    if not entities:
        return html
    payload = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": entities,
    }
    script = f'<script type="application/ld+json">{json.dumps(payload, ensure_ascii=False, separators=(",", ":"))}</script>'
    return html.replace("</head>", script + "</head>", 1)


def main() -> None:
    provenance: dict[str, str] = {}
    enriched = 0
    og_filled = 0
    faq_ld = 0
    for html_file in ROOT.rglob("index.html"):
        rel = html_file.relative_to(ROOT).parent
        seg = str(rel).replace("\\", "/")
        if "_csp" in seg:
            continue
        text = html_file.read_text(errors="ignore")
        canon_m = re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if canon_m:
            text = inject_meta(text, "og:url", canon_m.group(1))
        if 'property="og:image"' not in text:
            og_filled += 1
        text = ensure_meta(text, "og:image", OG_IMAGE)
        text = ensure_meta(text, "og:image:width", "1200")
        text = ensure_meta(text, "og:image:height", "630")
        text = ensure_meta(text, "twitter:card", "summary_large_image")
        text = ensure_meta(text, "twitter:image", OG_IMAGE)
        if seg == "tags" or seg.startswith("tags/"):
            text = inject_meta(text, "robots", "noindex, follow")
        before_faq = text
        text = inject_faq_jsonld(text)
        if text != before_faq:
            faq_ld += 1
        text = INDEX_HREF.sub(r'href="\1"', text)
        html_file.write_text(text)

        digest = hashlib.sha256(text.encode()).hexdigest()
        url = "/" if seg == "." else f"/{seg}/"
        provenance[url] = digest
        enriched += 1

    prov_path = ROOT / "provenance.json"
    prov_path.write_text(json.dumps({
        "version": 1,
        "algorithm": "sha256",
        "pages": provenance,
    }, separators=(",", ":")))
    print(f"    og:url:   {enriched} pages (+{og_filled} og:image filled, {faq_ld} FAQPage JSON-LD)")
    print(f"    prov:     {len(provenance)} pages signed, {prov_path.stat().st_size:,} bytes manifest")


if __name__ == "__main__":
    main()
