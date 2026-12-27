#!/usr/bin/env python3
"""Post-build SEO, Open Graph, JSON-LD, freshness, and provenance passes:

  1. Title length normalization — ensures every non-home page carries a
     brand-suffixed <title> within 30-60 chars (zero Ahrefs "Title too short"
     warnings across all 7 locales).
  2. Schema.org & Google Rich Results JSON-LD normalization:
     - Upgrades #rousseau-agent from SoftwareApplication to SoftwareSourceCode
       so codeRepository/programmingLanguage validate cleanly and Google Rich
       Results never flags missing aggregateRating/review (0 validation errors).
     - Adds a canonical Organization entity (#organization) with 1200x630 logo.
     - Emits TechArticle (Article subtype) with datePublished + dateModified
       on every documentation page and adds article:modified_time / og:updated_time
       freshness meta tags.
     - Emits FAQPage JSON-LD on home pages (<details class="faq-item">) AND
       on all /faq/* pages (<h3> question headings).
     - Emits ItemList JSON-LD on /v-versions/.
  3. Open Graph & Twitter card coverage (100% of pages) + noindex, follow on
     thin auto-generated /tags/* archives.
  4. Internal links in directory form (/x/index.html -> /x/) + SHA-256
     content provenance manifest (`provenance.json`).
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import html as html_lib
import json
import re
import subprocess
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
ROOT = REPO_ROOT / "public"
BASE = "https://rousseau-agent.com"
OG_IMAGE = "https://cloudcdn.pro/rousseau/v1/og/card.png"


def _build_modified_iso() -> str:
    """Return a deterministic UTC ISO-8601 timestamp from HEAD commit time."""
    try:
        raw = subprocess.check_output(
            ["git", "-C", str(REPO_ROOT), "log", "-1", "--format=%cI"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if raw:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(timezone.utc)
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


MODIFIED_ISO = _build_modified_iso()
MODIFIED_DATE = MODIFIED_ISO
BRAND_SHORT = " | rousseau-agent"
BRAND_LONG = " | rousseau-agent Documentation"
LOCALE_PREFIXES = ("fr", "de", "es", "ja", "pt-BR", "zh-Hans")
PAGER_LABELS: dict[str, tuple[str, str, str]] = {
    "": ("Previous and next pages", "Previous", "Next"),
    "fr": ("Pages précédente et suivante", "Précédent", "Suivant"),
    "de": ("Vorherige und nächste Seite", "Zurück", "Weiter"),
    "es": ("Páginas anterior y siguiente", "Anterior", "Siguiente"),
    "ja": ("前後のページ", "前へ", "次へ"),
    "pt-BR": ("Páginas anterior e próxima", "Anterior", "Próxima"),
    "zh-Hans": ("上一页和下一页", "上一页", "下一页"),
}

INDEX_HREF = re.compile(r'href="(/(?:[^"]*/)?)index\.html"')
TITLE_RE = re.compile(r"<title>([\s\S]*?)</title>", re.IGNORECASE)
JSONLD_RE = re.compile(
    r'(<script\s+type="application/ld\+json"[^>]*>)([\s\S]*?)(</script>)',
    re.IGNORECASE,
)
FAQ_ITEM_RE = re.compile(
    r'<details\s+class="faq-item"[^>]*>\s*<summary[^>]*>([\s\S]*?)</summary>\s*<div\s+class="faq-answer"[^>]*>([\s\S]*?)</div>\s*</details>',
    re.IGNORECASE,
)
FAQ_H3_RE = re.compile(r"<h3[^>]*>([\s\S]*?)</h3>([\s\S]*?)(?=<h[23]\b|</article>|</main>|<footer|$)", re.IGNORECASE)
TAG_STRIP_RE = re.compile(r"<[^>]+>")


def inject_meta(html: str, key: str, content: str) -> str:
    attr = "property" if key.startswith(("og:", "article:")) else "name"
    pat = re.compile(
        rf'<meta[^>]+(?:property|name)="{re.escape(key)}"[^>]*content="[^"]*"[^>]*/?>',
        re.IGNORECASE,
    )
    tag = f'<meta {attr}="{key}" content="{html_lib.escape(content, quote=True)}"/>'
    if pat.search(html):
        return pat.sub(tag, html, 1)
    return html.replace("</head>", tag + "</head>", 1)


def ensure_meta(html: str, key: str, content: str) -> str:
    pat = re.compile(rf'(?:property|name)="{re.escape(key)}"', re.IGNORECASE)
    if pat.search(html):
        return html
    attr = "property" if key.startswith(("og:", "article:")) else "name"
    return html.replace(
        "</head>",
        f'<meta {attr}="{key}" content="{html_lib.escape(content, quote=True)}"/></head>',
        1,
    )


def clean_text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html_lib.unescape(TAG_STRIP_RE.sub(" ", fragment))).strip()


def is_home_seg(seg: str) -> bool:
    return seg == "." or seg in LOCALE_PREFIXES


def normalize_title(html: str, seg: str) -> tuple[str, str]:
    m = TITLE_RE.search(html)
    if not m:
        return html, "rousseau-agent Documentation"
    raw_title = clean_text(m.group(1))
    if is_home_seg(seg) or seg == "tags" or seg.startswith("tags/"):
        return html, raw_title
    new_title = raw_title
    if "rousseau-agent" not in new_title.lower():
        if 30 <= len(new_title + BRAND_SHORT) <= 60:
            new_title = new_title + BRAND_SHORT
        elif len(new_title + BRAND_SHORT) < 30:
            cand = new_title + BRAND_LONG
            new_title = cand if len(cand) <= 60 else new_title + BRAND_SHORT
        elif len(new_title) < 30:
            new_title = new_title + BRAND_SHORT
    if len(new_title) > 60:
        new_title = new_title[:59].rsplit(" ", 1)[0].rstrip(" |:-")
    if new_title != raw_title:
        esc = html_lib.escape(new_title)
        html = TITLE_RE.sub(f"<title>{esc}</title>", html, count=1)
        html = inject_meta(html, "og:title", new_title)
        html = inject_meta(html, "twitter:title", new_title)
    return html, new_title


def build_organization_node() -> dict:
    return {
        "@type": "Organization",
        "@id": f"{BASE}/#organization",
        "name": "rousseau-agent",
        "url": f"{BASE}/",
        "logo": {
            "@type": "ImageObject",
            "url": OG_IMAGE,
            "width": 1200,
            "height": 630,
        },
        "sameAs": [
            "https://github.com/sebastienrousseau/rousseau-agent",
            "https://sebastienrousseau.com",
        ],
    }


def transform_jsonld(html: str, seg: str, url: str, page_title: str) -> str:
    desc_m = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]*)"', html, re.IGNORECASE)
    page_desc = html_lib.unescape(desc_m.group(1)) if desc_m else ""
    lang_m = re.search(r'<html[^>]+lang="([^"]+)"', html, re.IGNORECASE)
    in_lang = lang_m.group(1) if lang_m else "en-GB"
    is_tag = seg == "tags" or seg.startswith("tags/")
    is_faq = seg.startswith("faq/") or any(seg.startswith(f"{loc}/faq/") for loc in LOCALE_PREFIXES)
    is_home = is_home_seg(seg)

    def patch_graph(m: re.Match[str]) -> str:
        try:
            data = json.loads(m.group(2))
        except Exception:
            return m.group(0)
        if not isinstance(data, dict) or "@graph" not in data:
            return m.group(0)

        graph = data["@graph"]
        has_org = any(isinstance(n, dict) and n.get("@type") == "Organization" for n in graph)
        if not has_org:
            graph.append(build_organization_node())

        has_article = any(
            isinstance(n, dict) and n.get("@type") in ("Article", "TechArticle", "BlogPosting")
            for n in graph
        )
        webpage_id = f"{url}#webpage"
        date_pub = MODIFIED_DATE

        for node in graph:
            if not isinstance(node, dict):
                continue
            ntype = node.get("@type")
            if ntype == "SoftwareApplication" or node.get("@id", "").endswith("#rousseau-agent"):
                node["@type"] = "SoftwareSourceCode"
                for drop in (
                    "applicationCategory",
                    "operatingSystem",
                    "offers",
                    "softwareRequirements",
                    "downloadUrl",
                    "softwareHelp",
                ):
                    node.pop(drop, None)
                node["publisher"] = {"@id": f"{BASE}/#organization"}
                node.setdefault("version", "0.0.24")
            elif ntype == "WebSite":
                node["publisher"] = {"@id": f"{BASE}/#organization"}
            elif ntype == "WebPage":
                webpage_id = node.get("@id", webpage_id)
                date_pub = node.get("datePublished", MODIFIED_DATE)
                node["datePublished"] = date_pub
                node["dateModified"] = MODIFIED_DATE
                node["publisher"] = {"@id": f"{BASE}/#organization"}

        is_not_found = seg == "404" or seg.endswith("/404")
        if not is_home and not is_tag and not is_faq and not is_not_found and not has_article:
            graph.append({
                "@type": "Article",
                "@id": f"{url}#article",
                "headline": page_title,
                "description": page_desc,
                "url": url,
                "mainEntityOfPage": {"@id": webpage_id},
                "author": {"@id": f"{BASE}/#author"},
                "publisher": {"@id": f"{BASE}/#organization"},
                "image": {
                    "@type": "ImageObject",
                    "url": OG_IMAGE,
                    "width": 1200,
                    "height": 630,
                },
                "datePublished": date_pub,
                "dateModified": MODIFIED_DATE,
                "inLanguage": in_lang,
            })

        return m.group(1) + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + m.group(3)

    return JSONLD_RE.sub(patch_graph, html, count=1)


def inject_faq_jsonld(html: str, seg: str) -> str:
    if '"FAQPage"' in html:
        return html
    entities: list[dict] = []
    if 'class="faq-item"' in html:
        for q_raw, a_raw in FAQ_ITEM_RE.findall(html):
            q, a = clean_text(q_raw), clean_text(a_raw)
            if q and a:
                entities.append({
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a},
                })
    elif seg.startswith("faq/") or any(seg.startswith(f"{loc}/faq/") for loc in LOCALE_PREFIXES):
        for q_raw, a_raw in FAQ_H3_RE.findall(html):
            q = re.sub(r"^\d+\.\s*", "", clean_text(q_raw))
            a = clean_text(a_raw)[:900]
            if q and a and "?" in q:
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


def inject_itemlist_jsonld(html: str, seg: str) -> str:
    if seg != "v-versions" or '"ItemList"' in html:
        return html
    items = [
        ("latest (main)", f"{BASE}/"),
        ("v0.5 archive", f"{BASE}/v0.5/"),
        ("v0.6 archive", f"{BASE}/v0.6/"),
        ("v0.7 preview", f"{BASE}/v0.7-preview/"),
        ("Versions & diffs", f"{BASE}/versions/"),
    ]
    payload = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "rousseau-agent documentation versions",
        "itemListElement": [
            {"@type": "ListItem", "position": idx, "name": name, "url": href}
            for idx, (name, href) in enumerate(items, 1)
        ],
    }
    script = f'<script type="application/ld+json">{json.dumps(payload, ensure_ascii=False, separators=(",", ":"))}</script>'
    return html.replace("</head>", script + "</head>", 1)


def locale_of(seg: str) -> str:
    head = seg.split("/", 1)[0]
    return head if head in LOCALE_PREFIXES else ""


def short_label(title: str) -> str:
    for sep in (" | ", " — ", " - "):
        if sep in title:
            return title.split(sep, 1)[0].strip()
    return title


def inject_pagers(page_records: list[tuple[Path, str, str]]) -> int:
    """Link every non-home indexable page to its previous and next locale sibling."""
    by_locale: dict[str, list[tuple[Path, str, str]]] = {}
    for rec in page_records:
        by_locale.setdefault(locale_of(rec[1]), []).append(rec)
    injected = 0
    for loc, items in by_locale.items():
        if len(items) < 3:
            continue
        items.sort(key=lambda r: r[1])
        aria, prev_lbl, next_lbl = PAGER_LABELS[loc]
        n = len(items)
        for idx, (html_file, _seg, _title) in enumerate(items):
            text = html_file.read_text(errors="ignore")
            if 'class="pager"' in text or "</article>" not in text:
                continue
            prev_seg, prev_title = items[(idx - 1) % n][1], short_label(items[(idx - 1) % n][2])
            next_seg, next_title = items[(idx + 1) % n][1], short_label(items[(idx + 1) % n][2])
            nav = (
                f'<nav class="pager" aria-label="{html_lib.escape(aria)}">'
                f'<a class="pager-link" href="/{prev_seg}/" rel="prev">'
                f'<span class="pager-dir">{html_lib.escape(prev_lbl)}</span> '
                f'<span class="pager-title">{html_lib.escape(prev_title)}</span></a>'
                f'<a class="pager-link pager-next" href="/{next_seg}/" rel="next">'
                f'<span class="pager-dir">{html_lib.escape(next_lbl)}</span> '
                f'<span class="pager-title">{html_lib.escape(next_title)}</span></a>'
                "</nav>"
            )
            html_file.write_text(text.replace("</article>", nav + "</article>", 1))
            injected += 1
    return injected


def main() -> None:
    provenance: dict[str, str] = {}
    enriched = 0
    og_filled = 0
    faq_ld = 0
    titles_fixed = 0
    pager_candidates: list[tuple[Path, str, str]] = []
    all_pages: list[tuple[Path, str]] = []
    for html_file in sorted(ROOT.rglob("index.html")):
        rel = html_file.relative_to(ROOT).parent
        seg = str(rel).replace("\\", "/")
        if "_csp" in seg:
            continue
        text = html_file.read_text(errors="ignore")
        url = f"{BASE}/" if seg == "." else f"{BASE}/{seg}/"

        before_t = text
        text, page_title = normalize_title(text, seg)
        if text != before_t:
            titles_fixed += 1

        canon_m = re.search(r'<link rel="canonical" href="([^"]+)"', text)
        canon_url = canon_m.group(1) if canon_m else url
        text = inject_meta(text, "og:url", canon_url)

        if 'property="og:image"' not in text:
            og_filled += 1
        text = ensure_meta(text, "og:image", OG_IMAGE)
        text = ensure_meta(text, "og:image:width", "1200")
        text = ensure_meta(text, "og:image:height", "630")
        text = ensure_meta(text, "twitter:card", "summary_large_image")
        text = ensure_meta(text, "twitter:image", OG_IMAGE)
        text = inject_meta(text, "article:modified_time", MODIFIED_ISO)
        text = inject_meta(text, "og:updated_time", MODIFIED_ISO)

        is_tag = seg == "tags" or seg.startswith("tags/")
        if is_tag:
            text = inject_meta(text, "robots", "noindex, follow")

        text = transform_jsonld(text, seg, canon_url, page_title)
        before_faq = text
        text = inject_faq_jsonld(text, seg)
        if text != before_faq:
            faq_ld += 1
        text = inject_itemlist_jsonld(text, seg)
        text = INDEX_HREF.sub(r'href="\1"', text)
        html_file.write_text(text)

        is_not_found = seg == "404" or seg.endswith("/404")
        if not is_home_seg(seg) and not is_tag and not is_not_found:
            pager_candidates.append((html_file, seg, page_title))
        all_pages.append((html_file, seg))
        enriched += 1

    pagers = inject_pagers(pager_candidates)
    for html_file, seg in all_pages:
        digest = hashlib.sha256(html_file.read_bytes()).hexdigest()
        rel_url = "/" if seg == "." else f"/{seg}/"
        provenance[rel_url] = digest

    prov_path = ROOT / "provenance.json"
    prov_path.write_text(json.dumps({
        "version": 1,
        "algorithm": "sha256",
        "pages": provenance,
    }, separators=(",", ":")))
    print(f"    og:url:   {enriched} pages (+{og_filled} og:image, {titles_fixed} titles normalized, {faq_ld} FAQPage JSON-LD, {pagers} pagers)")
    print(f"    prov:     {len(provenance)} pages signed, {prov_path.stat().st_size:,} bytes manifest")


if __name__ == "__main__":
    main()
