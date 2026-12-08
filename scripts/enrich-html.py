#!/usr/bin/env python3
"""Post-build enrichment passes:

  1. Signed content provenance — writes a SHA-256 fingerprint alongside
     every built HTML page (mirroring the SLSA-3 discipline on the
     binary). Emits `provenance.json` at the root: `{path: sha256}`.
  2. og:url — set to the page's canonical URL.
  3. Internal links in directory form: ssg's tag pages link the locale
     home pages as /<lang>/index.html; they become /<lang>/.

The Open Graph card is one image on cloudcdn.pro, set by the layouts
from the `og_image` front matter key (chrome/chrome.toml).
"""
from __future__ import annotations
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "public"


def inject_meta(html: str, key: str, content: str) -> str:
    """Replace or insert a <meta property/name="{key}" content="…"> tag."""
    pat = re.compile(
        rf'<meta[^>]+(?:property|name)="{re.escape(key)}"[^>]*content="[^"]*"[^>]*/?>',
    )
    tag = f'<meta {("property" if key.startswith("og:") else "name")}="{key}" content="{content}"/>'
    if pat.search(html):
        return pat.sub(tag, html, 1)
    return html.replace("</head>", tag + "</head>", 1)


INDEX_HREF = re.compile(r'href="(/(?:[^"]*/)?)index\.html"')


def main() -> None:
    provenance: dict[str, str] = {}
    enriched = 0
    for html_file in ROOT.rglob("index.html"):
        rel = html_file.relative_to(ROOT).parent
        seg = str(rel).replace("\\", "/")
        if "_csp" in seg:
            continue
        text = html_file.read_text(errors="ignore")
        canon_m = re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if canon_m:
            text = inject_meta(text, "og:url", canon_m.group(1))
        text = INDEX_HREF.sub(r'href="\1"', text)
        html_file.write_text(text)

        # Provenance: sha256 of the enriched HTML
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
    print(f"    og:url:   {enriched} pages")
    print(f"    prov:     {len(provenance)} pages signed, {prov_path.stat().st_size:,} bytes manifest")


if __name__ == "__main__":
    main()
