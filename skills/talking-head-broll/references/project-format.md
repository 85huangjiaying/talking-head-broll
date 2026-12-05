# Project v1

The domain validator is `scripts/project.py`; CLI and UI exchange a versioned JSON file, not provider responses. The normalized transcript is produced by `ingest` and copied unchanged into the project.

```json
{
  "version": 1,
  "id": "unique-project-id",
  "title": "口播标题",
  "demo": false,
  "aspect": "16:9",
  "purpose": "commercial",
  "summary": "主题与编辑方针",
  "transcript": {
    "timing": "source",
    "cues": [{"id":"C0001", "text":"原始逐字稿", "start":0, "end":6}]
  },
  "beats": [{
    "id":"B01", "cue_ids":["C0001"], "start":1, "end":5,
    "suggested_duration":4, "route":"stock",
    "intent":"这一镜要让观众理解什么",
    "visual":"人物、可见动作、场景、景别",
    "reason":"为什么此处配画面以及怎么接前后镜头",
    "queries":["worker sealing cardboard box"],
    "selected":null, "candidates":[], "rejected":[]
  }]
}
```

For plain text use `timing: "untimed"`, all cue and beat `start/end: null`; `suggested_duration` is a creative duration, not claimed speech alignment. Source-timed beats must not overlap and must lie inside their referenced cue span. Untimed projects cannot be `ready_to_edit`.

Routes: stock, metaphor, evidence, graphic, host. `stock` includes contextual illustration, such as German streets accompanying narration about a German embassy. A named entity alone does not force `evidence`; use that route when actual identity or facts must be demonstrated visually. Evidence/graphic/host routes cannot auto-select stock. They remain explicit production tasks, not missing buttons. Long cue groups may contain several shots by using separate nonoverlapping beats referencing the same cues.

For a contextual substitute, use existing `reason` to state the original target, actual picture and narrative connection; use `caveat` beginning with `关联替代：` to identify the difference. Preserve the real source title. No invented semantic score or new schema field is needed: these fields already appear in the review UI and JSON export. If a specific fact still needs evidence, leave that requirement in an evidence beat rather than silently converting it to stock.

Candidate:

```json
{
  "id":"provider-stable-id",
  "provider":"Mixkit",
  "title":"Title from the actual detail page",
  "source_url":"https://mixkit.co/free-stock-video/VERIFIED-SLUG-ID/",
  "preview_url":null, "thumbnail_url":null, "download_url":null,
  "duration":null, "width":null, "height":null,
  "reason":"本镜头与口播语义的具体联系",
  "caveat":"取景或语境限制；无则省略",
  "license":{"status":"unknown", "url":null, "checked_at":null, "attribution_required":false, "attribution":"source credit"},
  "verification":{"level":"discovered", "note":"Found source page, not yet inspected"},
  "trim":null
}
```

No guessed URLs, IDs, durations, download locations, or scores. `source_url` must be an actual video detail page. The helper enforces Mixkit/Pexels/Pixabay/Free Nature Stock video detail-path structure and a source allowlist. Verified archival source pages from NPS, NOAA, LOC, DVIDS, Prelinger/Internet Archive and Europeana can also be recorded; their actual video type and reuse rights still require item-level inspection. These hosts are not automatic download adapters. Reviewed manual-source patterns are also in `scripts/source_records.py`; source-page acceptance does not grant network-download permission. Other sources need a reviewed adapter/domain addition; do not weaken validation to accept arbitrary websites.

License status: `free-commercial`, `restricted`, `paid`, `unknown`. These summarize an item license check, not clearance of logos, people, or claims. Mixkit listing-wide free claims are insufficient: use the individual VideoObject license link. The original URL/attribution/checked time travel with the candidate. Human/editorial rights may still affect use.

Verification: `discovered` (search lead), `metadata` (source details), `frames` (agent actually inspected multiple frames), `playback` (agent/user actually watched). Technical `ffprobe` does not prove semantic fit. Do not assign artificial match percentages. In/out source trim seconds must be finite, positive-range and within known source duration; no playback-speed assumptions.

Selections from the UI include `project_id`, stable transcript/beat `fingerprint`, `choices` mapping beat id to candidate id or null, and optional `trims` mapping beat id -> candidate id -> `{in,out}`. Import rejects wrong project revisions and unknown IDs. Exported manifests separate `recommendation_ready` (timed, evidenced license applicable to purpose, inspected exact file/range) from `ready_to_edit` (also a current local file whose SHA-256 matches the inspection). A URL alone is never delivery. Browser readiness is a snapshot at build time; CLI export rechecks files. See [reliability-and-delivery.md](reliability-and-delivery.md) for inspection evidence and new fields. CSV is for NLE handoff or a human editor; it is not a native Premiere/Resolve/Jianying project.
