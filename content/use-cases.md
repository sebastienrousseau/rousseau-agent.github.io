---

# Front Matter (YAML)

author: "sebastienrousseau@users.noreply.github.com (Sebastien Rousseau)"
banner_alt: "rousseau-agent banner"
banner_height: "398"
banner_width: "1440"
banner: ""
cdn: "https://cloudcdn.pro"
charset: "utf-8"
cname: "rousseau-agent.com"
copyright: "Copyright © 2026 Sebastien Rousseau. Released under the MIT License."
date: "July 12, 2026"
download: ""
format-detection: "telephone=no"
hreflang: "en"
icon: ""
id: "https://rousseau-agent.com"
image_alt: "rousseau-agent logo"
image_height: "630"
image_width: "1200"
image: ""
language: "en-GB"
locale: "en_GB"
logo_alt: "rousseau-agent logo"
logo_height: "33"
logo_width: "100"
logo: ""
name: "rousseau-agent"
rating: "general"
referrer: "no-referrer"
revisit-after: "7 days"
robots: "index, follow"
short_name: "rousseau"
theme-color: "26, 58, 138"
url: "https://rousseau-agent.com"
viewport: "width=device-width, initial-scale=1, shrink-to-fit=no"
changefreq: "monthly"
description: "Concrete deployment narratives for rousseau-agent: on-call SRE, mobile PR review, regulated-industry Bedrock deployment."
keywords: "use cases, narratives, on-call, sre, mobile review, whatsapp, bedrock, regulated"
layout: "page"
permalink: "https://rousseau-agent.com/use-cases/"
subtitle: "Concrete narratives — who runs rousseau and why."
tags: "use-cases, narratives"
title: "Use Cases"

# News - The News SiteMap front matter (YAML).
news_genres: "Blog"
news_keywords: "use cases, narratives, on-call, sre, mobile review, whatsapp, bedrock, regulated"
news_language: "en"
news_image_loc: ""
news_loc: "https://rousseau-agent.com"
news_publication_date: "Sun, 12 Jul 2026 00:00:00 GMT"
news_publication_name: "rousseau-agent"
news_title: "Use Cases"

# RSS - The RSS feed front matter (YAML).
atom_link: https://rousseau-agent.com/rss.xml
category: "use-cases"
order: 70
schema: "doc"
docs: https://validator.w3.org/feed/docs/rss2.html
generator: "SSG (version 0.0.37)"
item_description: RSS feed for rousseau-agent
item_guid: "https://rousseau-agent.com/use-cases/index.html"
item_link: "https://rousseau-agent.com/use-cases/index.html"
item_pub_date: "Sun, 12 Jul 2026 00:00:00 GMT"
item_title: "Use Cases"
last_build_date: "Sun, 12 Jul 2026 00:00:00 GMT"
managing_editor: sebastienrousseau@users.noreply.github.com (Sebastien Rousseau)
pub_date: "Sun, 12 Jul 2026 00:00:00 GMT"
ttl: "60"
type: "website"
webmaster: sebastienrousseau@users.noreply.github.com (Sebastien Rousseau)

# Apple - The Apple front matter (YAML).
apple_mobile_web_app_orientations: "portrait"
apple_touch_icon_sizes: "192x192"
apple-mobile-web-app-capable: "yes"
apple-mobile-web-app-status-bar-inset: "black"
apple-mobile-web-app-status-bar-style: "black-translucent"
apple-mobile-web-app-title: "rousseau-agent"
apple-touch-fullscreen: "yes"

# MS Application - The MS Application front matter (YAML).
msapplication-navbutton-color: "rgb(26,58,138)"

# Twitter Card - The Twitter Card front matter (YAML).
twitter_card: "summary"
twitter_creator: "rousseauagent"
twitter_description: "Concrete deployment narratives for rousseau-agent: on-call SRE, mobile PR review, regulated-industry Bedrock deployment."
twitter_image: ""
twitter_image_alt: "rousseau-agent logo"
twitter_site: "rousseauagent"
twitter_title: "Use Cases"
twitter_url: "https://rousseau-agent.com"

# Humans.txt - The Humans.txt front matter (YAML).
author_website: "https://rousseau-agent.com"
author_twitter: "@rousseauagent"
author_location: "London, UK"
thanks: "Thanks to every operator running their own coding agent."
site_last_updated: "2026-07-12"
site_standards: "HTML5, CSS3, RSS, Atom, JSON, XML, YAML, Markdown, TOML"
site_components: "SSG, rousseau-agent documentation"
site_software: "SSG, Rust"

---

## Read these when you want a picture, not a manual

Use cases are short narratives. Each one describes a plausible operator, the problem they face, and the exact configuration they would use. Every use case is one page — read whichever matches your situation.

| Use case | Persona | Problem |
|---|---|---|
| [On-call buddy](/use-cases/oncall-buddy/) | Solo SRE, small company. | 3 a.m. Slack page, triage before you're fully awake. |
| [Mobile PR review](/use-cases/mobile-review/) | Individual developer on a commute. | Review pull requests from your phone. |
| [Regulated industry](/use-cases/regulated-industry/) | Financial services team. | Coding agent inside a Bedrock-hosted VPC with pattern-mode approval. |

These are illustrative, not exhaustive — rousseau's design generalises. If your situation resembles one of these, start there.

## What every use case has in common

- A single Go binary in a rootless container.
- One transport per instance (a Slack, or a WhatsApp, or a Signal — pick one).
- A `pattern`-mode approver with sensible deny rules.
- Session state in SQLite, so a restart doesn't lose the conversation.
- No SaaS control plane, no telemetry endpoint, no license server.

## What varies

- **Provider** — `claudecli` for individual laptops, `bedrock`/`vertex` for regulated environments, `openai`-compatible for self-hosted vLLM.
- **Transport** — pick the medium engineers already use.
- **Approval policy** — tighter in high-stakes environments; looser inside a locked-down container.
- **Deployment surface** — laptop, single-node Podman, Kubernetes.

## Next

- [On-call buddy](/use-cases/oncall-buddy/) — the most common story.
- [Mobile PR review](/use-cases/mobile-review/) — the reason WhatsApp is the reference transport.
- [Regulated industry](/use-cases/regulated-industry/) — the enterprise story.
