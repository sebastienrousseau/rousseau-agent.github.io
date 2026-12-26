#!/usr/bin/env python3
"""Inject <link rel="alternate" hreflang="…"> tags for the 7-language
scaffold into every built HTML page.

Strips any pre-existing <link rel="alternate" hreflang="…"> tags emitted by
the base theme first so pages never carry duplicate or conflicting hreflang
entries (e.g. en-GB twice or both fr and fr-FR), which Google Search Console,
Bing Webmaster Tools, and Ahrefs flag as errors.

Only emits alternates for locales whose target page actually exists in public/.
The 404 page and English-only pages (tags, recipes, command reference) receive
no alternates.
"""
from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "public"
BASE = "https://rousseau-agent.com"
LANGS = [
    ("en-GB", ""),
    ("fr", "/fr"),
    ("de", "/de"),
    ("es", "/es"),
    ("ja", "/ja"),
    ("pt-BR", "/pt-BR"),
    ("zh-Hans", "/zh-Hans"),
]
EXISTING_HREFLANG_RE = re.compile(
    r'<link\s+[^>]*rel=["\']alternate["\'][^>]*hreflang=["\'][^"\']+["\'][^>]*/?>\s*',
    re.IGNORECASE,
)


def canonical_path(url_path: str) -> str:
    """Strip a leading `/<lang>/` prefix so we compute the canonical URL."""
    for _, pfx in LANGS:
        if pfx and url_path.startswith(pfx + "/"):
            return url_path[len(pfx):]
    return url_path


def built_locales(canon: str) -> list[tuple[str, str]]:
    """The (lang, prefix) pairs whose page for `canon` exists in public/."""
    return [
        (lang, pfx)
        for lang, pfx in LANGS
        if (ROOT / f"{pfx}{canon}".lstrip("/") / "index.html").is_file()
    ]


def alternates(canon: str) -> str:
    """The hreflang block for `canon`, empty when only one locale exists."""
    found = built_locales(canon)
    if len(found) < 2:
        return ""
    alts = "".join(
        f'<link rel="alternate" hreflang="{lang}" href="{BASE}{pfx}{canon}"/>'
        for lang, pfx in found
    )
    return alts + f'<link rel="alternate" hreflang="x-default" href="{BASE}{canon}"/>'


def main() -> None:
    injected = 0
    for html_file in ROOT.rglob("index.html"):
        rel = html_file.relative_to(ROOT).parent
        seg = str(rel).replace("\\", "/")
        if "_csp" in seg:
            continue
        text = html_file.read_text(errors="ignore")
        cleaned = EXISTING_HREFLANG_RE.sub("", text)
        url_path = "/" if seg == "." else f"/{seg}/"
        canon = canonical_path(url_path)
        alts = "" if canon == "/404/" else alternates(canon)
        new = cleaned.replace("</head>", alts + "</head>", 1) if alts else cleaned
        if new != text:
            html_file.write_text(new)
            if alts:
                injected += 1

    print(f"    hreflang: {injected} pages received clean reciprocal alternates")


if __name__ == "__main__":
    main()
