# Architecture decision: transcript-to-footage workflow

## Context and decision

The existing MiniMax skill creates generation prompts. OpenChatCut offers keyword stock search coupled to its server and provider credentials. Neither supplies the full transcript interpretation and editorial review workflow required here.

Use Codex for semantic and visual judgment; use a small deterministic Python CLI for transcript parsing, provider retrieval, validation, downloads, and export. The browser is a portable review surface, not a separate LLM service. This reuses the user's existing agent environment and avoids a new model key, server, transcript upload endpoint, or dependency installation.

## Boundaries and ownership

Transcript adapters produce normalized cues. The agent writes an editorial plan over those cues. Provider adapters return domain candidates, not raw API objects. The validator owns timing, routes, IDs, item provenance, and allowed selection rules. Media functions own bounded downloads and technical probing. The review builder produces a separate view model, deriving local paths only from validated IDs. The browser exports choices and trim overrides; the CLI validates them against a transcript/beat fingerprint before writing an edit manifest.

Each project owns its input, cache, media, and outputs. Browser state is keyed by project and revision. No shared application database or shared-user service is introduced. A future hosted service must add authenticated project ownership before reusing these local-file assumptions.

## Sources and failure behavior

Mixkit's published public SearchAction and per-item VideoObject make it possible to retrieve real candidates without credentials. Pexels uses an optional environment key and its current official API. Public markup may change: surface provider errors, retain previous choices, and use agent-led discovery as fallback. Never treat empty results or metadata alone as an editorial pass.

Only allowlisted source/CDN hosts are fetched. Redirects are checked, cross-host authorization stripped, responses bounded, timeouts explicit, concurrency limited to three workers, JSON and downloaded video committed atomically. No downloaded page content is executable instruction. Credentials are never persisted in outputs.

## Contracts and practical limits

Version 1 project/selection schemas are the handoff contract. Timecodes must be finite and in source bounds; plain text stays untimed. Exact claims cannot be filled with generic stock. Source licenses, metadata checks, frame inspection and playback inspection remain separate facts. Browser choices never overwrite the canonical project silently; export/import is explicit and reversible.

The package exports a review board and edit decisions, not an NLE project or rendered talking-head video. Wider providers require real tested adapters rather than a nominal site list. No speculative storage/service abstractions were added.


## Reliability revision (2026-10-04, BR-01–BR-11)

Inspection evidence binds an asset URL identity, inspected file SHA-256 and range. Recommendation and file delivery are separate states. Import/export rechecks license evidence; build/export verify local sidecars, checksums and probe results. Same candidate IDs cannot name different sources. Fingerprints now include source identity, rights, inspection and purpose; old selection files need re-export, not silent reuse. Existing v1 projects remain readable but missing evidence blocks readiness.

Source refresh updates provider facts and retains editorial intent/trim; changed files invalidate inspection, failed refresh blocks license readiness. The 30-day freshness window is a recheck policy, not a claim that copyright licenses expire after 30 days. Manual checked source records and local-file import provide a bounded route for sites without download adapters. Browser policy mirrors Python with cross-language regression tests because the standalone HTML must work offline. Browser file readiness is a build-time snapshot; final CLI export remains authoritative.

Remaining BR-08/09/12: frame sampling does not establish all action continuity; domestic subject coverage needs real-script evaluation; transcription and NLE-native project output remain outside this skill. Remove these limitations only after corresponding behavior and acceptance evidence exist.
