# MCM Writer Desktop Editions Implementation Plan

**Goal:** Deliver complete Codex, WorkBuddy and DeepSeek Harness desktop branches as one coordinated assistant with five internal modules.

**Architecture:** Keep a complete product in each branch. A single discoverable MCM Writer entry routes to five internal modules and shares the current workspace, source evidence and handoff contract. Codex retains native plugin packaging; the other desktop editions use a self-contained skill suite, not a custom runtime plugin.

**Tech Stack:** Python 3.9+, Markdown skills, JSON manifests, existing SVG/Draw.io and XeLaTeX tools.

**Spec:** User-approved design in this conversation, including desktop-only scope, three independent branches, complete resources and a unified agent workflow.

## Global Constraints

- Preserve the original competition workspace and the pending 0.1.0 release/tag.
- Keep five internal capability modules, all licensed gallery resources and one LaTeX template.
- Do not require a Codex, CodeBuddy or DSH CLI client for desktop use.
- Installation previews are read-only. Applying installation, changing project structure and installing dependencies require separate explicit choices.
- Preserve existing project instructions and refuse installation conflicts or symlink escapes.
- Mark desktop UI acceptance separately from automated source/package verification.

## Review Focus

- A narrowly scoped paper edit must not trigger modeling, project registration or whole-paper rewriting.
- WorkBuddy and DeepSeek environments must never invoke or require Codex.
- A cached/downloaded suite must resolve its resources without the original repository.
- Existing instructions and user-edited installed files must survive installation and updates.
- DeepSeek skill installation must use the actual repository root discovered by its provider.

## Tasks

- [x] Add regression tests for unified routing, desktop-only checks and safe suite installation.
- [x] Move five skill modules behind one discoverable entry and document evidence handoffs.
- [x] Add desktop edition metadata, read-only checks and a preview-first project installer.
- [x] Update packaging, release checks, README and desktop acceptance instructions.
- [x] Run regression, isolated suite installation, plot/composition and TeX checks.
- [ ] Create complete WorkBuddy and DeepSeek branches with their own configuration and docs.
- [ ] Verify asset hashes across branches, push the editions and check CI.

## Acceptance

Automated tests prove packaging, installation boundaries and script behavior. Actual desktop loading, conversation routing and client-managed MCP access are recorded as pending until exercised in each desktop application. No CLI smoke result is promoted to desktop acceptance.
