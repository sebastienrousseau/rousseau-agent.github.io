#!/usr/bin/env python3
"""Inject <link rel="alternate" hreflang="…"> tags for the 7-language
scaffold into every built HTML page.

Runs after `ssg build` so crawlers that don't execute JS still see the
alternates. Language-prefixed URLs are computed from the page's path,
and an alternate is written only when that locale's page was built:
pages that exist in English only (tags, recipes, the command reference)
get no alternates, since an hreflang target that 404s is an error for
search engines and for `ssg audit`. The 404 page gets none either.
"""
from __future__ import annotations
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
        text = html_file.read_text(errors="ignore")
        if text.count("hreflang=") > 2:
            continue  # already injected on a prior run
        rel = html_file.relative_to(ROOT).parent
        seg = str(rel).replace("\\", "/")
        url_path = "/" if seg == "." else f"/{seg}/"
        canon = canonical_path(url_path)
        if canon == "/404/":
            continue
        alts = alternates(canon)
        new = text.replace("</head>", alts + "</head>", 1) if alts else text
        if new != text:
            html_file.write_text(new)
            injected += 1

    print(f"    hreflang: {injected} pages received their built alternates")


if __name__ == "__main__":
    main()
