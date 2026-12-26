#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Emit canonical llms.txt and agents.txt discovery files into public/.

Follows WEBSITE-STANDARD.md section 4 (llms.txt lists the main pages by
canonical URL) and 2027 AI answer-engine discovery conventions (agents.txt).
Standard library only. Idempotent.
"""
from __future__ import annotations

import sys
from pathlib import Path

BASE = "https://rousseau-agent.com"

LLMS_TXT = f"""# rousseau-agent

> Single-binary, self-hosted Go AI agent daemon (v0.0.24) for regulated environments. Nine chat transports, six LLM providers, fail-closed nsjail/gVisor sandboxing, OPA policy, HMAC-chained audit log, MCP 2026-07-28, A2A v1.0.1, 51 pure Lean 4.37.1 formal proofs, 96.55% zero-exemption test coverage, OpenSSF Best Practices Passing badge (18737), and OpenSSF Scorecard 8.8/10. Dual-licensed Apache-2.0 OR MIT with zero telemetry.

## Verified Facts (v0.0.24, 2026-12-26)

- Licence: Apache-2.0 OR MIT open core; offline Ed25519 Enterprise licence inside the same static binary (no licence server)
- Formal Verification: 51 pure Lean 4.37.1 theorems across 7 pillars (Functionalities, Speed, Performance, Resilience, Stability, Security, Efficiency), zero sorry, zero custom axioms, plus 18 Go runtime conformance tests
- Coverage & Gates: 96.55% statement coverage across 97+ packages (>= 95% enforced floor, zero core exemptions), 34 required status checks on main
- Security & Supply Chain: OpenSSF Best Practices Passing (https://www.bestpractices.dev/projects/18737), OpenSSF Scorecard 8.8/10, SLSA Level 3 provenance, Cosign keyless signatures, CycloneDX & SPDX SBOMs, reproducible builds, SHA-256-pinned container builds
- Performance & Evals: 25.2 MB :lite static binary (< 40 MB CI budget), 1.0 fsyncs/turn (47 KB WAL), 1.0 recalls/turn, 100.0% red-team escalation with 0.0% false positives, 53.3% semantic-routing cost savings (0pp quality drop)
- Compliance Evidence: `rousseau evidence` generates tamper-evident bundles mapped to EU AI Act, DORA, HIPAA, SOC 2, and ISO 27001

## Getting Started

- [Home]({BASE}/): Overview, install one-liner, deployment profiles, and downloads
- [Quickstart]({BASE}/quickstart/): Install, run `rousseau setup`, and complete a governed turn in five minutes
- [Installation]({BASE}/getting-started/installation/): `install.sh`, `mise`, Homebrew, AUR, Nix, `.deb`, `.rpm`, Go, and signed GHCR containers
- [Getting Started]({BASE}/getting-started/): Introduction, learning path, platform support, and first transport

## Core Architecture & Protocols

- [Concepts]({BASE}/concepts/): Agent loop, transport router, toolgate, OPA policies, append-only schema-v2 store, and cron leases
- [Agent Loop & Go Library]({BASE}/agent-loop/): Embedding `pkg/agent` and `pkg/llm` in Go applications
- [MCP Server & Client]({BASE}/mcp/): Model Context Protocol 2026-07-28 (stdio + Streamable HTTP + OAuth 2.1 PKCE) with backwards-compatible fallback
- [Configuration Reference]({BASE}/configuration/): Complete YAML schema, environment variables, and precedence rules
- [CLI Commands]({BASE}/reference/cli-commands/): Every subcommand including `setup`, `chat`, `doctor --security`, `evidence`, `reliability`, and `backup`

## Transports & Providers

- [All 9 Chat Transports]({BASE}/transports/): WhatsApp, Signal, Telegram, Matrix, Slack, Discord, iMessage, Email, and SMS
- [All 6 LLM Providers]({BASE}/providers/): claudecli, Anthropic API, AWS Bedrock, Google Vertex AI, OpenAI-compatible, and Ollama

## Security, Operations & Compliance

- [Security & Lean 4 Formal Proofs]({BASE}/security/): 51 Lean 4 theorems, trust model, Cosign + SLSA L3 verification, OpenSSF Passing badge 18737, and disclosure SLA
- [Production Deployment]({BASE}/deployment/): Rootless Podman Quadlets (`ReadOnly=true`, `DropCapability=all`), seccomp, Kubernetes Helm 0.0.11, and air-gapped deployments
- [Enterprise Onboarding]({BASE}/guides/enterprise-onboarding/): Offline Ed25519 licensing for SSO (OIDC/SAML), SIEM audit egress, and RBAC/multi-party approvals
- [Changelog]({BASE}/changelog/): Release history through v0.0.24
- [Developer & Contributing Guide]({BASE}/developer-guide/): Architecture, testing (>= 95% coverage, Lean 4 proofs), and SSH-signed DCO workflow
- [FAQ]({BASE}/faq/general/): General, security, provider, and transport questions

## Machine-Readable Artifacts

- [Sitemap]({BASE}/sitemap.xml)
- [Content Provenance (SHA-256)]({BASE}/provenance.json)
- [CycloneDX SBOM]({BASE}/sbom.cdx.json)
- [Security Policy (RFC 9116)]({BASE}/.well-known/security.txt)
- [RSS Feed]({BASE}/rss.xml) · [Atom Feed]({BASE}/atom.xml) · [JSON Feed]({BASE}/feed.json)
"""

AGENTS_TXT = f"""# agents.txt — AI agent discovery manifest for rousseau-agent.com
User-agent: *
Allow: /

Site: {BASE}/
Llms: {BASE}/llms.txt
Sitemap: {BASE}/sitemap.xml
Provenance: {BASE}/provenance.json
SBOM: {BASE}/sbom.cdx.json
Security: {BASE}/.well-known/security.txt
License: Apache-2.0 OR MIT
Repository: https://github.com/sebastienrousseau/rousseau-agent
Version: v0.0.24
"""


def main(argv: list[str]) -> int:
    out = Path(argv[1] if len(argv) > 1 else "public")
    (out / "llms.txt").write_text(LLMS_TXT, encoding="utf-8")
    (out / "agents.txt").write_text(AGENTS_TXT, encoding="utf-8")
    print(f"    llms.txt: emitted {len(LLMS_TXT):,} bytes + agents.txt ({len(AGENTS_TXT):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
