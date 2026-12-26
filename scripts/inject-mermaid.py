#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Post-build MermaidJS wiring for built HTML pages.

Converts fenced ```mermaid code blocks (<pre><code class="language-mermaid">)
into semantic <figure class="mermaid-figure"> elements containing
<pre class="mermaid"> plus a WCAG AAA <figcaption class="mermaid-caption">
with figure title, visual color/line legend swatches, and academic acronym &
unit glossary. Attaches /css/mermaid.css and /js/mermaid-init.js ONLY on pages
containing Mermaid blocks and widens page meta-CSP accordingly.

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

# Per-diagram academic figure metadata:
# (signature, title, swatches [(class, label)], line_legend [(class, label)], glossary)
DIAGRAM_SPECS: list[tuple[str, str, list[tuple[str, str]], list[tuple[str, str]], str]] = [
    (
        "Operator & Chat Ingress",
        "Layered Architecture — Five-tier ingress, control plane, fail-closed policy, LLM routing, and compliance persistence.",
        [
            ("sw-blue", "Ingress & Edge"),
            ("sw-amber", "Control Plane"),
            ("sw-green", "Fail-Closed Policy & Proofs"),
            ("sw-purple", "AI / LLM Layer"),
            ("sw-slate", "Persistence & Audit"),
        ],
        [("ml-solid", "Primary control/data flow"), ("ml-dashed", "Routed / verification link")],
        "CLI (Command-Line Interface) · TUI (Terminal User Interface) · E2EE (End-to-End Encryption) · TLS 1.3 (Transport Layer Security) · 10r/1m (10 requests per minute) · O(1) (constant-time lookup) · FTS5 (SQLite Full-Text Search 5) · OPA (Open Policy Agent) · RBAC (Role-Based Access Control) · fsync (durable disk flush per turn) · HMAC-SHA256 (keyed-hash audit chain) · DORA / HIPAA / SOC 2 / ISO 27001 (compliance packs).",
    ),
    (
        "Binary Entry & CLI Wiring",
        "Package Dependency Graph — Strict acyclic downward imports with consumer-owned Go interfaces.",
        [
            ("sw-blue", "Entry & Transports"),
            ("sw-amber", "CLI Wiring & Config"),
            ("sw-green", "Core Interfaces & Formal Proofs"),
            ("sw-purple", "LLM Provider Adapters"),
            ("sw-slate", "State Store & Engines"),
        ],
        [("ml-solid", "Direct Go import / wiring"), ("ml-dashed", "Interface implementation or formal verification")],
        "CLI (Command-Line Interface) · YAML (configuration format) · WAL (Write-Ahead Log) · FTS5 (Full-Text Search 5) · HMAC (Hash-Based Message Authentication Code) · MCP (Model Context Protocol) · A2A (Agent-to-Agent Protocol) · OPA (Open Policy Agent) · Lean 4.37.1 (formal theorem prover; 0 sorry = zero unproven obligations).",
    ),
    (
        "Authenticated Ingress & Context Recall",
        "Turn Dispatch Lifecycle — Sequence of message ingress, semantic model routing, fail-closed tool governance, and audit persistence.",
        [
            ("sw-blue", "Chat Transport & Router"),
            ("sw-green", "Governed Agent & OPA Gate"),
            ("sw-purple", "LLM Provider & Sandbox"),
        ],
        [("ml-solid", "Synchronous request / call"), ("ml-dashed", "Response / return payload")],
        "E2EE (End-to-End Encryption) · TLS (Transport Layer Security) · O(1) (constant-time lookup) · FTS5 (SQLite Full-Text Search 5) · OPA (Open Policy Agent) · nsjail / gVisor (OS process sandboxes) · 1 fsync (single durable write per turn) · HMAC-SHA256 (tamper-evident audit chain).",
    ),
    (
        "stateDiagram-v2",
        "Agent Turn State Machine — Guarded execution states, policy transitions, and fail-closed termination paths.",
        [
            ("sw-blue", "Turn Entry"),
            ("sw-amber", "Context & Request Prep"),
            ("sw-purple", "LLM Provider Call"),
            ("sw-green", "OPA Policy & Sandboxed Exec"),
            ("sw-slate", "Session & Audit Persistence"),
            ("sw-red", "Fail-Closed Error / Denial"),
        ],
        [("ml-solid", "Guarded state transition")],
        "ctx (Go context.Context cancellation deadline) · O(1) (constant-time lookup) · FTS5 (Full-Text Search 5) · OPA (Open Policy Agent) · nsjail / gVisor (isolated sandboxes) · HMAC (Hash-Based Message Authentication Code) · 1 fsync (single durable commit per turn).",
    ),
    (
        "Rootless Podman Boundary",
        "Security Threat Model & Trust Boundaries — Rootless container isolation, fail-closed policy gate, and controlled egress.",
        [
            ("sw-blue", "Untrusted Chat Ingress"),
            ("sw-amber", "Routing & Turn Supervisor"),
            ("sw-green", "Fail-Closed Policy & Sandbox"),
            ("sw-purple", "Outbound LLM Egress"),
            ("sw-slate", "Audit Ledger, Volumes & SIEM"),
        ],
        [("ml-solid", "Authenticated data / control flow"), ("ml-dashed", "Signed compliance evidence export")],
        "E2EE (End-to-End Encryption) · TLS 1.2/1.3 (Transport Layer Security) · UID 1000 (non-root user ID) · DropCap=all (all Linux capabilities dropped) · Seccomp (syscall filter) · HTTP (Hypertext Transfer Protocol) · USD (United States Dollars daily spend cap) · OPA (Open Policy Agent) · RW (Read/Write) · :Z (SELinux private mount label) · SIEM (Security Information and Event Management) · OTLP (OpenTelemetry Protocol).",
    ),
    (
        "Discord Gateway v10",
        "Discord Gateway v10 Protocol Sequence — TLS WebSocket handshake, heartbeat keepalive, governed turn, and session resume.",
        [
            ("sw-blue", "rousseau Discord Adapter"),
            ("sw-green", "Discord Gateway v10"),
            ("sw-purple", "Governed Agent & OPA"),
        ],
        [("ml-solid", "Client command / HTTPS POST"), ("ml-dashed", "Gateway event / governed reply")],
        "TLS 1.3 (Transport Layer Security) · HELLO / IDENTIFY / READY / RESUME (Discord Gateway v10 opcodes) · heartbeat_interval (ms keepalive cadence) · last_seq (last event sequence number) · OPA (Open Policy Agent) · HMAC (tamper-evident audit entry) · HTTPS POST (REST channel reply) · code 4009 (Discord session timeout).",
    ),
    (
        "Apple iMessage Network",
        "iMessage Bridge Network Topology — Zero-inbound-port polling bridge across Apple E2EE, macOS host, and rousseau daemon.",
        [
            ("sw-blue", "Apple Perimeter"),
            ("sw-amber", "Operator macOS Bridge Host"),
            ("sw-green", "iMessage Outbound Adapter"),
            ("sw-purple", "Governed Agent Loop"),
        ],
        [("ml-solid", "Bidirectional E2EE / local polling channel")],
        "E2EE (End-to-End Encryption) · TLS (Transport Layer Security) · HTTP (Hypertext Transfer Protocol) · macOS (Apple desktop operating system required by BlueBubbles) · OPA (Open Policy Agent).",
    ),
    (
        "Local Zero-Egress Voice Pipeline",
        "WhatsApp Voice-Note Processing Pipeline — Local whisper.cpp transcription with allowlist enforcement and governed reply.",
        [
            ("sw-blue", "Encrypted Voice Ingress"),
            ("sw-amber", "Media Download & Decision"),
            ("sw-purple", "Local Speech-to-Text"),
            ("sw-green", "Governed Supervisor"),
            ("sw-teal", "E2EE Audit & Reply"),
            ("sw-red", "Allowlist Rejection"),
        ],
        [("ml-solid", "Sequential pipeline / decision branch")],
        "E2EE (End-to-End Encryption) · whatsmeow (Go WhatsApp Web multi-device library) · whisper.cpp (local offline speech-to-text engine) · JID (Jabber / WhatsApp Jabber Identifier) · OPA (Open Policy Agent).",
    ),
    (
        "Active Session Window",
        "Context Window Compression — Folding older turns into a cache-pinned summary while retaining verbatim history on disk.",
        [
            ("sw-blue", "Older Session Turns"),
            ("sw-amber", "Recent Verbatim Tail"),
            ("sw-purple", "LLM Summariser"),
            ("sw-green", "Cache-Pinned Summary"),
            ("sw-slate", "Append-Only Audit Store"),
        ],
        [("ml-solid", "Active prompt window flow"), ("ml-dashed", "Append-only retention on disk")],
        "msg[0..59] (zero-indexed message slice; 68 total turns -> 9 active prompt messages) · LLM (Large Language Model) · CacheableMessages (provider prompt-caching prefix boundary).",
    ),
    (
        "Managed Cloud LLM APIs",
        "Model-Agnostic Provider & Semantic Routing Architecture — Resilient dispatch across four cloud APIs and two local backends.",
        [
            ("sw-amber", "Agent Turn Loop"),
            ("sw-green", "Semantic Router & Breaker"),
            ("sw-purple", "Managed Cloud LLM APIs"),
            ("sw-slate", "Local & Air-Gapped Inference"),
        ],
        [("ml-solid", "Cloud TLS 1.3 dispatch"), ("ml-dashed", "Local / zero-egress dispatch")],
        "LLM (Large Language Model) · TLS 1.3 (Transport Layer Security) · 53.3% savings (benchmark cost reduction via semantic tier routing) · AWS (Amazon Web Services) · IAM / STS (Identity and Access Management / Security Token Service) · VPC (Virtual Private Cloud) · GCP (Google Cloud Platform) · ADC (Application Default Credentials) · vLLM (local OpenAI-compatible inference engine).",
    ),
    (
        "MCP 2026-07-28 Server",
        "Bidirectional MCP 2026-07-28 Architecture — Inbound governed tool server and outbound OAuth 2.1 PKCE MCP client.",
        [
            ("sw-blue", "External MCP Hosts"),
            ("sw-amber", "MCP Server & Agent Loop"),
            ("sw-green", "OPA Governance & OAuth 2.1"),
            ("sw-purple", "External MCP Tool Servers"),
            ("sw-slate", "Built-In Workspace Tools"),
        ],
        [("ml-solid", "JSON-RPC 2.0 / authenticated HTTPS transport")],
        "MCP (Model Context Protocol, spec 2026-07-28 with 2024-11-05 fallback) · IDE (Integrated Development Environment) · CLI (Command-Line Interface) · JSON-RPC 2.0 (remote procedure call wire format) · stdio (standard input/output pipe) · HTTP/HTTPS (Hypertext Transfer Protocol Secure) · OPA (Open Policy Agent) · OAuth 2.1 PKCE (Proof Key for Code Exchange) · 0600 (owner-read/write-only UNIX file mode).",
    ),
    (
        "Podman Quadlet",
        "Rootless Podman Quadlet Runtime Topology — Non-root container hardening, tmpfs scratch, and SELinux-labelled mounts.",
        [
            ("sw-blue", "systemd Host Supervisor"),
            ("sw-amber", "Static rousseau Binary"),
            ("sw-green", "Kernel & Filesystem Hardening"),
            ("sw-teal", "Health & Ephemeral Scratch"),
            ("sw-slate", "Persistent SELinux Mounts"),
        ],
        [("ml-solid", "Supervision, runtime posture, and scoped RW mount")],
        "UID 1000 (non-root user ID) · keep-id (user-namespace UID mapping) · pasta (rootless user-mode network stack) · CGO_ENABLED=0 (pure static Go binary; 25.2 MB lite / 80 MB full) · DropCap=all (all Linux capabilities dropped) · Seccomp (syscall filter) · tmpfs (64 MB in-memory scratch filesystem) · /readyz (readiness probe endpoint) · RW (Read/Write) · :Z (private SELinux volume relabel).",
    ),
    (
        "Header Bar",
        "Bubble Tea Terminal UI Layout — Four stacked alt-screen regions for interactive governed sessions.",
        [
            ("sw-blue", "Session Header Bar"),
            ("sw-amber", "Scrollable History Viewport"),
            ("sw-green", "Multi-Line Input Composer"),
            ("sw-slate", "Live Status Footer"),
        ],
        [("ml-solid", "Top-to-bottom alt-screen pane stack")],
        "TUI (Terminal User Interface) · ID (session identifier) · PgUp / PgDn (Page Up / Page Down viewport navigation) · Ctrl+C (interrupt / exit and persist session).",
    ),
]


def match_spec(raw: str) -> tuple[str, list[tuple[str, str]], list[tuple[str, str]], str]:
    for sig, title, swatches, lines, glossary in DIAGRAM_SPECS:
        if sig in raw:
            return title, swatches, lines, glossary
    return (
        "Architecture Diagram — System flow and component boundaries.",
        [
            ("sw-blue", "Ingress"),
            ("sw-amber", "Control Plane"),
            ("sw-green", "Security & Policy"),
            ("sw-purple", "AI / LLM"),
            ("sw-slate", "Persistence"),
        ],
        [("ml-solid", "Primary flow"), ("ml-dashed", "Auxiliary / verification link")],
        "TLS (Transport Layer Security) · OPA (Open Policy Agent) · HMAC (Hash-Based Message Authentication Code).",
    )


def build_figcaption(idx: int, raw: str) -> str:
    title, swatches, lines, glossary = match_spec(raw)
    items: list[str] = []
    for cls, lbl in swatches:
        items.append(
            f'<li><span class="ml-swatch {cls}" aria-hidden="true"></span>{html_lib.escape(lbl)}</li>'
        )
    for cls, lbl in lines:
        items.append(
            f'<li><span class="ml-line {cls}" aria-hidden="true"></span>{html_lib.escape(lbl)}</li>'
        )
    legend_html = "".join(items)
    return (
        f'<figcaption class="mermaid-caption">'
        f'<div class="mermaid-cap-title"><strong>Figure {idx}.</strong> {html_lib.escape(title)}</div>'
        f'<ul class="mermaid-legend" aria-label="Diagram color and connector legend">{legend_html}</ul>'
        f'<p class="mermaid-glossary"><strong>Terms &amp; units:</strong> {html_lib.escape(glossary)}</p>'
        f"</figcaption>"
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
        caption = build_figcaption(count, raw)
        return f'<figure class="mermaid-figure"><pre class="mermaid">{safe}</pre>{caption}</figure>'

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
