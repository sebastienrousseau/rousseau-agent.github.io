<!-- SPDX-License-Identifier: MIT -->

<p align="center">
  <img src="https://cloudcdn.pro/clients/sebastienrousseau/v1/logos/sebastienrousseau.svg" alt="rousseau-agent docs logo" width="128" />
</p>

<h1 align="center">rousseau-agent.github.io</h1>

<p align="center">
  Source for <a href="https://rousseau-agent.com">rousseau-agent.com</a> — the
  operator handbook for <a href="https://github.com/sebastienrousseau/rousseau-agent">rousseau-agent</a>.
  Rust SSG core, Python postbuild passes, Node-based accessibility audit,
  served from Cloudflare Workers static assets.
</p>

<p align="center">
  <a href="https://github.com/sebastienrousseau/rousseau-agent.github.io/actions"><img src="https://img.shields.io/github/actions/workflow/status/sebastienrousseau/rousseau-agent.github.io/deploy-cloudflare.yml?style=for-the-badge&logo=github" alt="Build" /></a>
  <a href="https://github.com/sebastienrousseau/rousseau-agent.github.io/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-66c2a5?style=for-the-badge" alt="License" /></a>
  <a href="https://rousseau-agent.com"><img src="https://img.shields.io/badge/live-rousseau--agent.com-blueviolet?style=for-the-badge" alt="Live docs" /></a>
</p>

---

## Contents

**Getting started**

- [Install](#install) — toolchain prerequisites
- [Quick Start](#quick-start) — clone, build, serve
- [Layout](#layout) — repository folder map

**Pipeline**

- [Pipeline overview](#pipeline-overview) — source → compile → postbuild → verify → deploy
- [Build stages](#build-stages) — the ssg render + Python postbuild passes
- [Verification monitors](#verification-monitors) — what gates the build
- [Internationalisation](#internationalisation) — locale content + hreflang injection

**Operational**

- [Development](#development) — local build + serve loop
- [CI gates](#ci-gates) — what blocks a merge
- [Deployment](#deployment) — Cloudflare Workers static assets
- [Reuse](#reuse) — adapting the pipeline for your own docs site
- [License](#license)

---

## Install

| Tool | Version | Purpose |
| :--- | :--- | :--- |
| mise | any recent | Installs the pinned `ssg` |
| `ssg` | 0.0.77 | Rust SSG binary, pinned in `mise.toml` (`mise install`) |
| Python | 3.12+ | Runs the postbuild passes + verification monitors |
| Node.js | 24 | Runs Pa11y (Chromium bundled) for the WCAG browser audit |
| ffmpeg | optional | Regenerates the demo WebM only when the committed copy is missing |
| bash, make | 5.x, any | Drive `make build`, `scripts/build.sh` and `scripts/verify.sh` |

## Quick Start

```bash
git clone https://github.com/sebastienrousseau/rousseau-agent.github.io.git
cd rousseau-agent.github.io

mise install     # installs the ssg pinned in mise.toml
make build       # emits public/, then runs ssg audit and check-seo.py
make serve       # → http://127.0.0.1:8000/
```

Ensure your commit-signing key is active before pushing.

<details>
<summary>Optional: run the full verification suite locally</summary>

```bash
# In a second shell, with the server above still running:
BASE_URL=http://127.0.0.1:8000 bash scripts/verify.sh
```

`verify.sh` runs the same five monitors CI runs — broken-link check,
WCAG 2.2 static audit, HTML content-truthiness, page-weight carbon
budget, and a Pa11y WCAG 2.2 AA browser sweep.

</details>

## Layout

| Path | Contents |
| :--- | :--- |
| `content/` | Source markdown per page + locale subdirs (`de/`, `es/`, `fr/`, `ja/`, `pt-BR/`, `zh-Hans/`) |
| `content.schema.toml` | Front-matter schema (title, description, category, order) |
| `_layouts/` | ssg layouts, from `themes/assistant` in ssg-themes.github.io (`make theme-sync`); they name no site |
| `chrome/` | `chrome.toml` and `sidebar.html`: the brand, links, menus, sidebar and every interface label per locale, written into each page's front matter by `scripts/sync-chrome.py` |
| `ssg.toml`, `mise.toml` | ssg configuration; the pinned ssg release |
| `local-assets/` | Fonts, service worker, PWA manifest, video sources |
| `scripts/` | Build + verification pipeline (bash + Python) |
| `wrangler.jsonc`, `worker/` | Workers static assets config; the `/404` status handler |
| `a11y-tooling/` | Pa11y wrapper + npm-only Chromium bundle |
| `.github/workflows/` | `quality-gate.yml` (build, audit, monitors, theme pin), `deploy-cloudflare.yml` |
| `docs/` | `WEBSITE-RUNBOOK.md`, `OPERATIONS.md` |
| `public/` | Build output (gitignored; deployed by wrangler) |

## Pipeline overview

`scripts/build.sh` is the one entry point. It runs `ssg` to render
markdown → HTML, then a chain of Python passes decorate, verify, and
harden every page before CI deploys it to Cloudflare Workers.

```mermaid
%%{init: {'theme':'neutral'} }%%
flowchart TB
 subgraph SRC["Source"]
 EN["content/*.md<br/><i>English pages</i>"]
 T["content/&lt;lang&gt;/*.md<br/><i>translations</i>"]
 L["_layouts/*.html<br/><i>ssg layouts</i>"]
 A["local-assets/<br/><i>fonts · sw.js · manifest</i>"]
 end

 subgraph SSG["SSG Compile (Rust)"]
 COMP["ssg build -f ssg.toml"]
 end

 subgraph POST["Postbuild (Python)"]
 PB1["build-search-index.py<br/><i>BM25 index</i>"]
 PB2["build-qa-pairs.py<br/><i>Ask-AI panel</i>"]
 PB3["enrich-html.py<br/><i>OG cards · SHA-256</i>"]
 PB4["inject-hreflang.py"]
 PB5["uniquify-ids.py<br/><i>WCAG F77</i>"]
 PB6["emit-sitemap.py"]
 PB7["prune-output.py<br/><i>404.html · security.txt</i>"]
 PB8["emit-carbon-txt.py"]
 end

 subgraph VERIFY["Verification"]
 V["scripts/verify.sh<br/><i>links · WCAG · truthiness · carbon · Pa11y</i>"]
 end

 subgraph OUT["Deploy"]
 P["public/"]
 GH["Cloudflare Workers<br/><i>rousseau-agent.com</i>"]
 end

 EN --> COMP
 T --> COMP
 L --> COMP
 A --> COMP
 COMP --> PB1
 PB1 --> PB2 --> PB3 --> PB4 --> PB5 --> PB6 --> PB8 --> PB7
 PB7 --> V
 V --> P --> GH
```

## Build stages

`scripts/build.sh` performs the render, then walks each page through
~12 postbuild passes.

1. **Render** — `ssg build -f ssg.toml` (content/, _layouts/, public/).
2. **Strip livereload** — remove ssg's dev-only reload script tags.
3. **Chrome check** — before the render, `sync-chrome.py --check`
   fails the build when a page's theme chrome is out of date with
   `chrome/chrome.toml`. The layouts need no inline script or style, so
   the CSP keeps `script-src 'self'` and `style-src 'self'`.
4. **Highlight alias** — rename the hashed `highlight.<hash>.css` to
   the stable filename referenced by templates.
5. **Copy fonts** — mirror `local-assets/fonts/` into `public/fonts/`.
6. **Install service worker + manifest** — PWA assets.
7. **Search index** — `build-search-index.py` emits a BM25 corpus for
   client-side search.
8. **Q&A index** — `build-qa-pairs.py` powers the Ask-AI panel.
9. **HTML enrichment** — `enrich-html.py` sets `og:url` and writes a
   SHA-256 provenance hash per page (the Open Graph card is one image on
   cloudcdn.pro, from `og_image` in `chrome/chrome.toml`).
10. **Hreflang injection** — `inject-hreflang.py` (ssg does not emit
    hreflang alternates).
11. **WCAG passes** — strip deprecated `align=` (H49); uniquify
    duplicate `id=` attributes (F77).
12. **Sitemap + video + carbon.txt** — the finishing passes;
    `slim-highlight.py` (earlier) keeps only the highlight scope names
    `highlight.css` styles, holding code pages under the weight budget.
13. **Prune** — `prune-output.py` drops nested copies, build caches
    and the CNAME, publishes the 404 page as `404.html` (noindex) and
    writes `security.txt`.

`make build` then runs `ssg audit` and `scripts/check-seo.py`
(canonical URLs, og:url, hreflang targets, sitemap, 404 noindex).

## Verification monitors

`scripts/verify.sh` runs five gates against a running HTTP server
that serves `public/` at the root, as production does.
Any failure blocks a merge.

| Monitor | Script | Gate |
| :--- | :--- | :--- |
| Broken internal links | `check-links.py` | HTTP 200 on every internal href |
| WCAG 2.2 static audit | `wcag-static-audit.py` | Pa11y-equivalent regex sweep |
| Content truthiness | `verify-content.py` | HTML text matches source markdown |
| Carbon budget | `check-perf-budget.py` | Per-page weight under budget |
| Pa11y WCAG 2.2 AA | `pa11y-audit.sh` | Sampled Chromium audit |

## Internationalisation

Content lives per locale under `content/<lang>/`. Currently active
translations: **de, es, fr, ja, pt-BR, zh-Hans** (plus the English
canonical). Locale chrome (nav, footer, dates) lives in
`_layouts/<lang>/` for 19 languages — those without content pages
still render a translated chrome shell for future rollout.

`inject-hreflang.py` walks the built tree and writes an hreflang
block into every rendered page that exists in more than one locale,
naming only the locales that were built, so search engines can pair
each URL with its real variants; `emit-sitemap.py` does the same in
`sitemap.xml`.

## Development

```bash
make build                                      # render, post-build, audit, SEO check
make serve                                      # build, then serve on 127.0.0.1:8000

# Verification monitors, against the server above:
BASE_URL=http://127.0.0.1:8000 bash scripts/verify.sh
```

Iterate: edit `content/<page>.md`, re-run `make build`, refresh the
browser. The site's own words in the layouts (brand, top links, version
and language menus, sidebar, footer, every interface label) live in
`chrome/chrome.toml` and `chrome/sidebar.html`: edit there, then run
`python3 scripts/sync-chrome.py` and commit the pages it rewrites
(`make build` fails while any page is out of date). A change to
`_layouts/` is made in `themes/assistant` in ssg-themes.github.io first,
then copied with `make theme-sync THEME_DIR=<ssg-themes>/themes/assistant`, and
`THEME_SHA` in `.github/workflows/quality-gate.yml` is bumped in the
same pull request.

## CI gates

`.github/workflows/quality-gate.yml` runs on every pull request into
`main`:

1. **Install ssg** — the 0.0.77 release archive, checked against its
   published SHA-256.
2. **Build and audit** — `make build` (`ssg audit` and `check-seo.py`
   included).
3. **Verify** — serve `public/` and run `scripts/verify.sh` (the five
   monitors above, Pa11y included).
4. **Layouts match the theme** — `_layouts/` must equal
   `themes/assistant` at the pinned `THEME_SHA`.

`.github/workflows/deploy-cloudflare.yml` dry-runs the wrangler config
on pull requests.

## Deployment

Served from Cloudflare Workers static assets (`wrangler.jsonc`):

| Push to | Worker | Host |
| :--- | :--- | :--- |
| `feat/**` | `rousseau-agent-site-preview` | `rousseau-agent-site-preview.team-rousseau-account.workers.dev` |
| `main` | `rousseau-agent` | `rousseau-agent.com/*` (route in the `rousseau-agent.com` zone) |

A missing path returns `404.html` with status 404, and
`worker/notFound.js` gives `/404` the same status. Zone settings
(redirects, headers, DNSSEC) and their checks are in
[`docs/WEBSITE-RUNBOOK.md`](docs/WEBSITE-RUNBOOK.md).

## Reuse

The pipeline is straightforward to fork for another docs site:

1. Replace `content/` with your markdown pages.
2. Rebrand `_layouts/` (`page.html`, `index.html`, `feature.html`, `post.html`).
3. Update `content.schema.toml` category enum and `ssg.toml`.
4. Rename the Workers and the route in `wrangler.jsonc`.

The postbuild passes are generic — search index, hreflang, WCAG
uniquify-id, carbon.txt — and work unchanged on any ssg-rendered
tree.

## Implementation Plan

This repository is part of the `rousseau-agent` product family. The
shared implementation plan lives in the lead repository at
[`rousseau-agent/docs/IMPLEMENTATION-PLAN.md`](https://github.com/sebastienrousseau/rousseau-agent/blob/main/docs/IMPLEMENTATION-PLAN.md).

## License

Documentation and site source are released under the
[MIT License](LICENSE). The [rousseau-agent](https://github.com/sebastienrousseau/rousseau-agent)
project it documents is dual-licensed under Apache-2.0 OR MIT from
`v0.0.18` (releases `v0.0.4` to `v0.0.17` remain under FSL-1.1-Apache-2.0).

<p align="right"><a href="#contents">Back to Top</a></p>
