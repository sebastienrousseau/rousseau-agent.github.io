#!/usr/bin/env bash
# rousseau-agent docs build pipeline. Produces a ready-to-serve `public/`.
# Idempotent — safe to re-run.
#
# Run `scripts/verify.sh` afterwards (against a running server) to gate
# on broken links + WCAG static/browser checks + carbon budget.

set -euo pipefail

DOCS_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$DOCS_ROOT"

echo "==> Cleaning public/"
rm -rf public

echo "==> Checking the theme chrome in the front matter is current"
python3 scripts/sync-chrome.py --check

echo "==> Running ssg build"
BUILD_LOG="${BUILD_LOG:-/tmp/rousseau-docs-build.log}"
ssg build -f ssg.toml > "$BUILD_LOG" 2>&1
grep -E "Site built|failed" "$BUILD_LOG" | tail -3

# --- Post-processing ---
echo "==> Stripping data-ssg-livereload injections"
find public -name "*.html" -exec perl -i -0pe 's|<script data-ssg-livereload>.*?</script>||gs' {} \;

echo "==> Aliasing highlight.<hash>.css -> highlight.css"
HL=$(ls public/highlight.*.css 2>/dev/null | head -1)
[ -n "$HL" ] && cp "$HL" public/highlight.css

echo "==> Slimming syntax-highlight spans to the styled scope names"
python3 scripts/slim-highlight.py public

echo "==> Copying local fonts, CSS and JS assets to public/"
mkdir -p public/fonts public/css public/js
cp -u local-assets/fonts/* public/fonts/
cp -u local-assets/css/* public/css/
cp -u local-assets/js/* public/js/

echo "==> Wiring MermaidJS diagrams on pages that contain fenced mermaid blocks"
python3 scripts/inject-mermaid.py public

echo "==> Installing service worker + manifest + IndexNow key"
cp local-assets/sw.js public/sw.js
cp local-assets/manifest.json public/manifest.json
cp local-assets/7e4a9c2f8b1d4e60a3f5c9b2d8e1f4a7.txt public/7e4a9c2f8b1d4e60a3f5c9b2d8e1f4a7.txt

echo "==> Building semantic search index (BM25)"
python3 scripts/build-search-index.py

echo "==> Building Q&A pairs index for Ask-AI panel"
python3 scripts/build-qa-pairs.py

echo "==> Enriching HTML: og:url + content provenance (SHA-256 per page)"
python3 scripts/enrich-html.py

echo "==> Injecting hreflang alternates (SSG doesn't emit them)"
python3 scripts/inject-hreflang.py

echo "==> Stripping deprecated align= (WCAG2AA H49)"
find public -name "*.html" -exec perl -i -pe 's/\s+align="[^"]*"//g' {} \;

echo "==> Uniquifying duplicate id= attributes (WCAG2AA F77)"
python3 scripts/uniquify-ids.py

echo "==> Rewriting sitemap.xml (SSG plugin produces empty)"
python3 scripts/emit-sitemap.py

echo "==> Encoding rousseau-chat.webm + captions"
bash scripts/build-video-assets.sh

echo "==> Emitting carbon.txt"
python3 scripts/emit-carbon-txt.py

echo "==> Emitting canonical llms.txt + agents.txt"
python3 scripts/emit-llms-txt.py public

echo "==> Pruning unpublished outputs; 404.html; security.txt"
python3 scripts/prune-output.py public

echo "==> Build complete"
find public -name "index.html" | wc -l | xargs -I{} echo "  pages: {}"
du -sh public | awk '{print "  size:  "$1}'
echo
echo "Run scripts/verify.sh against a running server to gate the build."
