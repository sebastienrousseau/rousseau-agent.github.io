#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Slim the syntax-highlighting markup inside <pre class="highlight">.

ssg (0.0.77) marks every token with its full TextMate scope, for
example <span class="punctuation definition string begin json">, which
tripled the weight of the code-heavy pages (the config schema reference
went from 90 KB to 220 KB) and broke the page-weight budget that
scripts/check-perf-budget.py enforces. highlight.css styles only a few
scope names, so this pass keeps just those names in each class list and
unwraps a span left with none. The rendered colours do not change:
every selector in highlight.css is `pre.highlight .<name>[.<name>]`,
and each kept span keeps every name such a selector can match.

Idempotent: a second run leaves the tree unchanged.

Usage: slim-highlight.py <output-dir>
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

PRE = re.compile(r'(<pre class="highlight[^"]*">)(.*?)(</pre>)', re.DOTALL)
TAG = re.compile(r'<span class="([^"]*)">|</span>')
SELECTOR = re.compile(r"pre\.highlight\s+((?:\.[\w-]+)+)")


def styled_names(css: str) -> frozenset[str]:
    """Class names the highlight.css token selectors use."""
    names: set[str] = set()
    for match in SELECTOR.finditer(css):
        names.update(match.group(1).strip(".").split("."))
    return frozenset(names)


def slim_block(code: str, keep: frozenset[str]) -> str:
    out: list[str] = []
    stack: list[bool] = []
    pos = 0
    for match in TAG.finditer(code):
        out.append(code[pos:match.start()])
        pos = match.end()
        if match.group(1) is None:
            if stack and stack.pop():
                out.append("</span>")
            continue
        names = [n for n in match.group(1).split() if n in keep]
        stack.append(bool(names))
        if names:
            out.append(f'<span class="{" ".join(names)}">')
    out.append(code[pos:])
    return "".join(out)


def slim_page(text: str, keep: frozenset[str]) -> str:
    return PRE.sub(lambda m: m.group(1) + slim_block(m.group(2), keep) + m.group(3), text)


def main(argv: list[str]) -> None:
    if len(argv) != 2:
        sys.exit(__doc__.strip().splitlines()[-1])
    out = Path(argv[1])
    keep = styled_names((out / "highlight.css").read_text(encoding="utf-8"))
    if not keep:
        sys.exit("slim-highlight: no token selectors found in highlight.css")
    saved = 0
    for page in out.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        slim = slim_page(text, keep)
        if slim != text:
            page.write_text(slim, encoding="utf-8")
            saved += len(text) - len(slim)
    print(f"    highlight: kept {len(keep)} styled scope names; {saved:,} bytes saved")


if __name__ == "__main__":
    main(sys.argv)
