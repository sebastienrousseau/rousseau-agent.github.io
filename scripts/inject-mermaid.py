#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Post-build MermaidJS wiring for built HTML pages.

Converts fenced ```mermaid code blocks (<pre><code class="language-mermaid">)
into <pre class="mermaid"> elements, attaches /css/mermaid.css and
/js/mermaid-init.js ONLY on pages containing Mermaid blocks, and widens
the page meta-CSP (script-src https://cdn.jsdelivr.net; style-src 'unsafe-inline')
so Mermaid v10 renders cleanly without blocking inline SVG styles.

Standard library only. Idempotent.
"""
from __future__ import annotations

import html as html_lib
import re
import sys
from pathlib import Path

MERMAID_BLOCK_RE = re.compile(
    r'<pre[^>]*>\s*<code[^>]*class="[^"]*\blanguage-mermaid\b[^"]*"[^>]*>([\s\S]*?)</code>\s*</pre>',
    re.IGNORECASE,
)
CSP_TAG_RE = re.compile(
    r'<meta\s+[^>]*http-equiv=["\']Content-Security-Policy["\'][^>]*>',
    re.IGNORECASE,
)
CONTENT_ATTR_RE = re.compile(
    r'(content=)(["\'])([\s\S]*?)(\2)',
    re.IGNORECASE,
)


def widen_csp(page_html: str) -> str:
    def patch_tag(tag_m: re.Match[str]) -> str:
        tag = tag_m.group(0)

        def patch_content(c: re.Match[str]) -> str:
            policy = c.group(3)
            new_policy = policy
            if "cdn.jsdelivr.net" not in new_policy:
                new_policy = re.sub(
                    r"(script-src)(\s+)",
                    r"\1 https://cdn.jsdelivr.net\2",
                    new_policy,
                    count=1,
                )
            if "'unsafe-inline'" not in new_policy:
                def widen_style(sm: re.Match[str]) -> str:
                    clause = sm.group(0)
                    clause = re.sub(r"\s*'sha(?:256|384|512)-[A-Za-z0-9+/=]+'", "", clause)
                    return re.sub(r"^(style-src)(\s+)", r"\1 'unsafe-inline'\2", clause, count=1)

                new_policy = re.sub(r"style-src[^;]*", widen_style, new_policy, count=1)
            return c.group(1) + c.group(2) + new_policy + c.group(4)

        return CONTENT_ATTR_RE.sub(patch_content, tag, count=1)

    return CSP_TAG_RE.sub(patch_tag, page_html, count=1)


def process_page(page_html: str) -> tuple[str, int]:
    count = 0

    def replace_block(m: re.Match[str]) -> str:
        nonlocal count
        count += 1
        inner = re.sub(r"<[^>]+>", "", m.group(1))
        raw = html_lib.unescape(inner).strip()
        # Keep raw '>' so Mermaid parses arrows (->>, -->); escape '&' and '<'.
        safe = raw.replace("&", "&amp;").replace("<", "&lt;")
        return f'<pre class="mermaid">{safe}</pre>'

    updated = MERMAID_BLOCK_RE.sub(replace_block, page_html)
    if count == 0:
        return page_html, 0

    if "/css/mermaid.css" not in updated:
        updated = updated.replace("</head>", '<link rel="stylesheet" href="/css/mermaid.css" /></head>', 1)
    if "/js/mermaid-init.js" not in updated:
        updated = updated.replace("</body>", '<script src="/js/mermaid-init.js" defer></script></body>', 1)
    updated = widen_csp(updated)
    return updated, count


def main(argv: list[str]) -> int:
    out = Path(argv[1] if len(argv) > 1 else "public")
    pages = 0
    diagrams = 0
    for f in sorted(out.rglob("*.html")):
        text = f.read_text(encoding="utf-8", errors="ignore")
        if "language-mermaid" not in text:
            continue
        new_text, n = process_page(text)
        if n > 0:
            f.write_text(new_text, encoding="utf-8")
            pages += 1
            diagrams += n
    print(f"    mermaid:  {diagrams} diagram(s) wired across {pages} page(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
