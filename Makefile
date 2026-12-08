# SPDX-License-Identifier: MIT
.PHONY: all build serve theme-sync clean help

all: build

help:
	@echo "make build  - build the site into public/ and run every check"
	@echo "make serve  - build, then serve public/ on http://127.0.0.1:8000"
	@echo "make theme-sync THEME_DIR=<ssg-themes>/themes/rousseau-agent - copy _layouts/ from the theme"
	@echo "make clean  - remove build output"

# scripts/build.sh renders with ssg (ssg.toml) and runs the post-build
# passes; `ssg audit` then checks the final files (WCAG, JSON-LD,
# hreflang, CSP/SRI, links, metadata, feeds...), and check-seo.py the
# canonical URLs, og:url, hreflang targets and the sitemap.
build:
	bash scripts/build.sh
	ssg audit -o public -f ssg.toml --skip-network
	python3 scripts/check-seo.py public https://rousseau-agent.com

serve: build
	python3 -m http.server 8000 --bind 127.0.0.1 --directory public

# The layouts come from themes/rousseau-agent in ssg-themes.github.io.
# Copy them over _layouts/ and show what changed; CI runs the same
# target against the commit pinned in quality-gate.yml.
theme-sync:
	@test -d "$(THEME_DIR)/_layouts" || { echo "theme not found at $(THEME_DIR) (set THEME_DIR)"; exit 1; }
	rm -rf _layouts
	cp -R "$(THEME_DIR)/_layouts" _layouts
	@git --no-pager diff --stat -- _layouts

clean:
	rm -rf public _serve
