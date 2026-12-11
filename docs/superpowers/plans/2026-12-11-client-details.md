# Client details implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** Enrich deco_clients without guessing connection preferences.
**Architecture:** A clients module projects raw allowlisted reads and resolves current nodes. Separate name flag retains pseudonymized identifiers.
**Tech Stack:** Python 3.14, pinned SDK, unittest, Docker.
**Spec:** docs/superpowers/specs/2026-12-11-client-details-design.md

## Global Constraints
No router changes; no new write endpoints; preserve pin, alias key and password; six tools retained. Preferred fields unavailable unless an observed supported read exists. No push/merge.

## Review Focus
Missing/malformed client fields must be null/unknown, never guessed.
Partial per-node scans must not assert a unique node.
Duplicate membership must be ambiguous.
Names must remain untrusted, bounded and separate from identifier disclosure.
Offline clients must not claim a current node.

### Task 1: Enriched client projection and node resolution
Files: deco_mcp_local/clients.py, tools.py, tests/test_clients.py, test_core.py.
Interface: client_inventory(deco, privacy, args) returns existing pagination and enriched client rows.
- [x] Add failing cases for projection, band, boolean Mesh, unavailable preferences, numeric access_host unique/ambiguous/partial/offline resolution, names flag and secrecy.
- [x] Run tests RED. Implement minimum read-only projection and bounded scans. Run suite GREEN.

### Task 2: Config, protocol, documentation and deployment
Files: config.py, privacy.py, server.py, compose.yaml, __init__.py, README files and tests.
Interface: DECO_REVEAL_CLIENT_NAMES=0 default, enabled in target installation; version 0.3.0.
- [x] Test independent name disclosure and invalid flags RED, implement GREEN.
- [x] Build/test offline target image; fresh whole-change review; address important findings with tests.
- [x] Back up privately; install target source/image and flag; validate real MCP initialize/tools/list/deco_clients without router writes. Retain rollback image.
