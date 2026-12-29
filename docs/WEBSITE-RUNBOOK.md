# rousseau-agent.com Website Runbook

Domain: rousseau-agent.com · Repository: sebastienrousseau/rousseau-agent.github.io · Worker: rousseau-agent
Last verified: 2026-12-26

Part 2 of `WEBSITE-STANDARD.md` with the placeholders filled in. Output
directory: `public`. Contact:
`https://github.com/sebastienrousseau/rousseau-agent/security/advisories/new`.
Policy: `https://github.com/sebastienrousseau/rousseau-agent/security/policy`.
Retired paths: none. The zone changes below are applied by the owner's
zone script, `/tmp/rousseau-agent.github.io/zone-rousseau-agent.sh`.

## 1. Hosting and deploy
- [x] Workers named by product and type
  (2026-12-29: `rousseau-agent` is now `rousseau-agent-site` and `rousseau-agent-preview` is now
  `rousseau-agent-site-preview`; earlier entries use the old names.)
- [x] wrangler config: preview and env.production, route rousseau-agent.com/*
  (`wrangler.jsonc`; `wrangler deploy --dry-run` for both environments
  passed locally on 2026-12-08 with wrangler 4.168.0).
- [x] not_found_handling 404-page; html_handling auto-trailing-slash
  (2026-12-08, preview: `/no-such-page`, `/404` and `/404/` answer 404
  with the site's noindex 404 page; `/quickstart` and
  `/quickstart/index.html` answer 307 to `/quickstart/`).
- [x] Deploy workflow: preview on pull requests, production from main
  (`deploy-cloudflare.yml`: dry run on pull requests, preview from
  feat/** pushes, production from main. Run 1 on feat/v0.0.2 at
  b1e4fc0 completed successfully and deployed the preview).
- [x] Deploy token created by the owner and stored as a secret (the
  feat/v0.0.2 preview deploy authenticated with `CLOUDFLARE_API_TOKEN`
  and `CLOUDFLARE_ACCOUNT_ID`; values never read).
- [ ] GitHub Pages kept as fallback until one release has shipped.
  Pending: the owner retires Pages after the live checks pass
  (finish-release.sh, step 6), as the migration brief directs.

## 2. Cloudflare zone
- [ ] DNSSEC on, DS at registrar, AD returned. Pending: owner zone
  script (2026-12-08: `dig +dnssec rousseau-agent.com @1.1.1.1` has no
  `ad` flag).
- [ ] Apex and www proxied; verification records DNS-only. Pending:
  owner zone script (apex and www resolve to Cloudflare addresses; the
  origin records still point at GitHub Pages until step C).
- [x] SPF -all, DMARC reject, null MX, empty DKIM (or real mail records)
  (2026-12-08: TXT `v=spf1 -all`; `_dmarc` `p=reject; sp=reject`; MX
  `0 .`. The empty DKIM wildcard was not checked).
- [x] CAA (2026-12-08: letsencrypt.org, pki.goog, digicert.com,
  comodoca.com, ssl.com, issue and issuewild).
- [ ] Full (strict), TLS >= 1.2, TLS 1.3, Always HTTPS, HTTPS rewrites.
  Pending: owner zone script (`http://rousseau-agent.com/` answers 301
  to https; the other settings need the API).
- [ ] HSTS 12 months, includeSubDomains, preload; preload list submitted.
  Pending: owner (www answers `max-age=31536000; includeSubDomains;
  preload`; the preload submission is not verified).
- [x] Redirect 1: retired paths (none), ordered first. Not applicable:
  the site retires no path.
- [x] Redirect 2: www to apex, one hop, both schemes (2026-12-26:
  `http://www.rousseau-agent.com/` -> 301 `https://rousseau-agent.com/`,
  `https://www.rousseau-agent.com/concepts/?q=1` -> 301
  `https://rousseau-agent.com/concepts/?q=1`).
- [x] Redirect 3: /index.html to directory (2026-12-26:
  `https://rousseau-agent.com/concepts/index.html` -> 301
  `https://rousseau-agent.com/concepts/`).
- [x] Redirect 4: trailing slash (2026-12-26:
  `https://rousseau-agent.com/concepts` -> 301
  `https://rousseau-agent.com/concepts/`).
- [x] Security headers rule, CSP covering every third-party host
  (2026-12-26: Cloudflare Transform Rule `b4797094172443f1983c53cabbac478a`
  active with `script-src 'self' https://cdn.jsdelivr.net; style-src 'self'
  'unsafe-inline'; img-src 'self' data: https://cloudcdn.pro;
  frame-ancestors 'none'`).
- [ ] Cache rule for fingerprinted assets. Pending: owner zone script.
- [ ] WAF managed rules and the scanner/method block rule. Pending:
  owner zone script.
- [ ] Rate limit, log read after one week. Pending: owner zone script.
- [x] Bot Fight Mode off, no AI-crawler block, JavaScript Detections off
  (2026-12-26: Cloudflare `bot_management` confirmed `fight_mode: false`,
  `enable_js: false`, `ai_bots_protection: disabled`; 0 injected
  `/cdn-cgi/challenge-platform` inline scripts on live pages).
- [ ] security.txt: Contact, Policy, Expires. The build publishes it
  (preview, 2026-12-08: `/.well-known/security.txt` and `/security.txt`
  200 with Contact, Expires 2027-12-01, Preferred-Languages, Canonical,
  Policy). Pending: owner zone script step D, since the zone's managed
  security.txt answers the live domain today with a personal email.

## 3. Build
- [x] ssg at the latest release, pinned in mise (`mise.toml`
  `"cargo:ssg" = "0.0.77"`; v0.0.77 is the latest release on
  2026-12-08; CI installs its archive checked against SHA-256
  4e2633b0eb55bdfeac9f585e1b1f32a8f5d4b12fcf6eaaa36593982db5a55452,
  the digest the release publishes).
- [x] Post-build script idempotent; drops unpublished outputs
  (`make build` starts from an empty `public/`; `prune-output.py` and
  `slim-highlight.py` leave a pruned tree unchanged on a second run;
  nested sitemaps, the news sitemap, CNAME and ssg caches answer 404 on
  the preview).
- [x] No development host in the output (`check-seo.py`: every
  canonical and og:url is on https://rousseau-agent.com; the CSP no
  longer names `ws://localhost:*`. `http://localhost:11434` and
  `http://localhost:1234` remain only as documented defaults: the
  Ollama endpoint and the iMessage bridge `base_url`).

## 4. Pages and SEO
- [x] Canonical, og:url, hreflang, sitemap and links use /x/
  (`make build` runs `check-seo.py`: 878 pages, 0 errors; `ssg audit`
  hreflang gate OK).
- [x] Titles <= 60, descriptions 110 to 160, unique (2026-12-26 build on
  `feat/v0.0.6` Opensource theme: 0 EN titles > 60 chars, 0 EN
  descriptions outside 110-160 chars, 0 duplicate EN titles, 0 duplicate
  EN descriptions).
- [x] One h1 per page (2026-12-26 build: 146/146 EN pages have exactly one `h1`).
- [x] noindex on 404, thank-you and retired pages; not in the sitemap
  (`404.html` carries `noindex, follow`; the sitemap has no 404 entry;
  the site has no thank-you or retired page).
- [x] JSON-LD valid (`ssg audit` jsonld gate OK; home page emits valid
  `WebSite`, `SoftwareApplication`, `Person`, `WebPage`, and `FAQPage`
  structured data synced with the visible FAQ accordion).
- [x] Clean reciprocal hreflang and zero duplicate alternates (2026-12-26:
  `scripts/inject-hreflang.py` strips base-theme duplicates and emits 8
  clean tags per multilingual page; `scripts/check-seo.py` enforces zero
  duplicates and 100% `og:image` coverage across all 878 pages).
- [x] llms.txt and agents.txt (`scripts/emit-llms-txt.py` emits canonical
  `llms.txt` listing all main sections by canonical URL plus `agents.txt`).
- [ ] Every external link 200; forms post to real endpoints. Not run:
  1,817 external links, skipped by `ssg audit --skip-network`. The site
  has no form.
- [x] Image alt, width and height; social cards (2026-12-26: all four
  `cloudcdn.pro/rousseau/v1/` assets (`og/card.png`, `logo.svg`,
  `icons/180x180.png`, `favicon.ico`) verified live HTTP 200; `ssg audit`
  `[metadata]` reports 0 warnings across all 878 pages, with thin `/tags/*`
  archives marked `noindex, follow`).

## 5. Search consoles
- [ ] Google Search Console verified; sitemap submitted; old ones
  removed. Pending: owner (a google-site-verification TXT record
  exists).
- [ ] Bing Webmaster Tools verified; sitemap submitted. Pending: owner.
- [ ] Ahrefs Webmaster Tools verified; site audit run. Pending: owner.
- [ ] Fixed issues sent for validation after the release. Pending:
  owner (the live canonicals named http://127.0.0.1:8000 before this
  release).

## 6. Release
- [ ] feat/v<next> pull request, preview checked, merged by the owner.
  feat/v0.0.2, pushed 2026-12-08. Preview checked 2026-12-08 on
  rousseau-agent-preview.team-rousseau-account.workers.dev: `/` 200,
  `/no-such-page` 404 with the site's 404 page, all 680 sitemap URLs
  200 with no redirect, images only from cloudcdn.pro or the site
  (see section 4), no development host. Pending: the pull request and
  merge (finish-release.sh), and the theme pin (THEME_SHA).

## 7. Verification (live domain, after deploy)
- [ ] Every check in WEBSITE-STANDARD.md section 7 passes. Pending:
  production deploy and the owner zone script.

## Log
- 2026-12-08: moved to Workers static assets on feat/v0.0.2 with ssg
  0.0.77; zone state read with curl and dig; the preview checked as
  above.
