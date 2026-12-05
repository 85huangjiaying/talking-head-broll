# Evidence and delivery contract

Read this when authoring/revising candidates, importing a manually sourced file, or handing off the final package.

## License evidence and project purpose

`purpose` is `commercial` by default; `editorial` or `educational` must reflect the user's actual intended use, not be switched just to pass a gate.

Every eligible candidate needs an HTTPS item/license URL, timezone-aware ISO `checked_at` within 30 days, explicit boolean `attribution_required`, and attribution text when required. This is a freshness check, not license expiration. A refresh failure makes eligibility false until resolved. For restricted items also record `allowed_uses`, nonempty `conditions`, and `conditions_confirmed: true` only after verifying that this particular project satisfies those conditions. Commercial projects never automatically accept restricted items.

## Inspection evidence

After actually viewing the final file's sampled frames/playback, record:

```json
"verification": {
  "level": "frames",
  "asset": {"source_url": "actual source page", "download_url": "observed URL or null"},
  "file_sha256": "64-character SHA-256 of the inspected file",
  "range": {"in": 3, "out": 7},
  "sampled_times": [3, 3.96, 4.93, 5.89, 6.85],
  "note": "What was actually seen, location/action/crop limitations"
}
```

Do not mark review from an ffprobe result or merely extracting frames. Inspect action continuity by playback when frames cannot establish it. Sampling defaults to five points; use `frames --samples 8` etc. for a more detailed pass. Range changes within the inspected span remain eligible; moves outside it, changed source/file or absent file evidence require another review. A preview's hash cannot certify the different final file.

`recommendation_ready` requires timing, applicable license evidence and inspected file/range. `ready_to_edit` additionally requires the current local file, sidecar identity, matching checksum and sufficient probed duration. Browser readiness is a snapshot when the review page was built; after browser edits, CLI export checks actual files again.

## Supported paths

- Mixkit / Free Nature Stock: automatic search, metadata and permitted direct media downloads. Default discovery uses Mixkit; add nature only for appropriate topics. Pexels API remains optional and untested live without a key.
- Dareful: observed detail-page metadata and license hydration; tested item exposes HLS, so do not claim automatic MP4 downloading.
- Reviewed manual sources: `source_records.py` contains exact accepted patterns, including Adobe, Pond5, Motion Array, CuteStockFootage, Rawpixel, Open Beelden, NHGRI, CDC, SAMHSA, NIST, USFA, USDA, NARA and ESA. Some institutional pages bundle several clips: identify the exact clip by its original title and file URL. Other sources still need an observed detail-path addition.
- Manual website downloads do not require adding arbitrary CDNs. Import a permitted local file for a validated candidate with the command below. Original provenance and licensing remain mandatory. Files are probed and source-bound; downloading/importing does not mark them visually inspected.

```sh
python3 scripts/broll.py refresh project.json --cache work/cache --output refreshed.json
python3 scripts/broll.py import-media project.json --beat B01 --candidate asset-id --file /absolute/path/video.mp4 --output-dir outputs/PROJECT/media
python3 scripts/broll.py build project.json --output-dir outputs/PROJECT
python3 scripts/broll.py export project.json --selections broll-selections.json --output-dir outputs/PROJECT
```

`refresh` bypasses page cache for Mixkit, Free Nature Stock and Dareful. It does not pretend to refresh unsupported sites. Keep editorial decisions, but update source facts; inspect the refresh report. An unavailable source does not silently keep its old ready state.

Exports/builds produce `credits.txt` from selected candidates; the browser has a matching export button. Respect each item's credit placement and add actual edits made downstream. Existing project v1 records still load, but unbound inspections/incomplete licenses no longer qualify as ready. Asset/license/inspection changes invalidate old selection fingerprints: re-export the selection file after rebuilding, instead of importing stale choices.

Automatic downloads remain bounded to 100 MB and reviewed CDN hosts. Use a permitted smaller version or local import for large originals (maximum 2 GB). Keep the exact inspected and delivered file consistent. Search jobs run in sequential batches of up to 40 with three workers; cached pages help retries, but this is not a resumable multi-user job service.
