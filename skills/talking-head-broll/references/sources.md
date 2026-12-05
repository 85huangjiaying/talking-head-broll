# Source retrieval and failure handling

Read [free-video-sources.md](free-video-sources.md) for the discovery map (44 sources plus 2 pending leads) with checked official entry points and eligibility rules, source selection and attribution policy.

New research-only entries and verification boundaries are in [additional-video-sources.md](additional-video-sources.md). Manual source-page import is now supported for reviewed patterns listed in `scripts/source_records.py`, including NHGRI, CDC, NIST and USDA. Sources without a pattern still need review before import. These are not automated search/download adapters; manual local-file import closes the delivery path without allowing arbitrary network hosts.

## Built-in and tested

- **Mixkit**: public `https://mixkit.co/free-stock-video/discover/{query}/` SearchAction is published in Mixkit's own JSON-LD. Parse observed detail-page links; fetch VideoObject for original title, duration, thumbnail, preview/content URL and per-item license. Restrict automatic commercial results to `https://mixkit.co/license/#videoFree`. Three network workers maximum, 25-second request timeout, 3 MB HTML cap, 24-hour project-local page cache, no hidden retries or bypass of access controls. Provider markup can change; return an actionable error and use agent-led search instead of fabricated results.
- **Free Nature Stock**: automated bounded search over observed `/videos/` catalog links, restricted to actual `/video/.../` detail pages. Require VideoObject, `isAccessibleForFree: true` and the item license URL before offering its observed MP4. CC0 official terms: https://freenaturestock.com/license/ . The site’s photo-search form is not used. Live search returned three free video items in this expansion; footage still needs visual review.
- **Pexels optional adapter**: `GET https://api.pexels.com/v1/videos/search` with Authorization from environment `PEXELS_API_KEY`; uses the current official endpoint, orientation and count. It is not live-tested without a key. Provider title is not an image-understanding result. Give visible source/creator credit and preserve the link. Official docs: https://www.pexels.com/api/documentation/ . Official license: https://www.pexels.com/license/ . No keys are stored in projects or browser files.

## Agent-led web fallback

Dareful now has an item-metadata adapter (`hydrate`) that reads the primary VideoObject microdata and CC BY license, excluding sponsor videos. The live tested page provides HLS, so its download_url remains null; use the source download workflow and `import-media`, never invent a MP4 address.

Use the available Codex web search/browser to discover specific video details when public search is weak/blocked, or when subject demands archival or product evidence. Search observable scenes in English; retain Chinese semantic intent. Good candidates can come from Pexels, Pixabay, Mixkit, Dareful, Vidsplay, Coverr, Free Nature Stock, or a verified primary source, but only Mixkit public search, Free Nature Stock catalog search and optional Pexels API automate discovery; Dareful automates detail hydration only. Do not claim all listed sources are integrated.

A link to a category, search page, paid sponsor or still photo is not a video match. A source may mix AI and real footage; inspect and record synthetic provenance if relevant. Do not download paid previews as final usable footage. If direct URLs cannot be safely verified, retain the specific source page with `preview_url: null`, `download_url: null`, and the correct verification state.

Official Mixkit current license: https://mixkit.co/license/ . Provider terms are external contracts; read the relevant current official page when the use case or license is uncertain. A stale cached license cannot justify a new usage claim indefinitely.

## Media

`download` materializes only selected candidates with current item-license evidence applicable to project purpose from allowlisted observed CDN URLs, at most 100 MB per item. The file is probed before atomic commit. It exports a per-item result ledger; one failure does not conceal others. Existing files are reused only when their source identity and SHA-256 match a sidecar and they pass technical probing. `frames` samples five points by default (configurable 3–20) of a proposed trim without claiming inspection. Source audio is never mixed into the speech track by this tool.

Keep alternate assets as remote previews until needed. Opening the HTML sends media requests to original providers. All transcript analysis happens in the existing Codex conversation; the search helper sends only chosen short queries to stock providers.
