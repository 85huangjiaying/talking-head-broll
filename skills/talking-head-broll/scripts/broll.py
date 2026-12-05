#!/usr/bin/env python3
"""CLI for Codex's transcript-to-footage skill. Python 3.9+, no pip packages."""
import argparse
import json
import os
import shutil
import sys
import subprocess
from pathlib import Path
from transcript import load_transcript
from project import validate_project, selection_manifest, export_csv, write_json
from sources import search_project, mixkit_detail, freenature_detail
from review import build
from media import materialize, frames, import_media
from eligibility import credits, license_ok
from source_refresh import refresh_project


def read(path):
    path = Path(path)
    if path.stat().st_size > 5000000: raise ValueError('Project exceeds 5 MB')
    return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    parser = argparse.ArgumentParser(description='Transcript → concrete B-roll candidates → review and edit manifest')
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('doctor')
    p = sub.add_parser('ingest'); p.add_argument('input'); p.add_argument('--output', required=True)
    p = sub.add_parser('validate'); p.add_argument('project')
    p = sub.add_parser('refresh'); p.add_argument('project'); p.add_argument('--output', required=True); p.add_argument('--cache', default='.broll-cache')
    p = sub.add_parser('import-media'); p.add_argument('project'); p.add_argument('--beat', required=True); p.add_argument('--candidate', required=True); p.add_argument('--file', required=True); p.add_argument('--output-dir', required=True)
    p = sub.add_parser('search'); p.add_argument('project'); p.add_argument('--output', required=True)
    p.add_argument('--cache', default='.broll-cache'); p.add_argument('--limit', type=int, choices=range(1, 6), default=3)
    p.add_argument('--providers', nargs='+', choices=['mixkit', 'freenature', 'pexels'], default=['mixkit'])
    p = sub.add_parser('hydrate'); p.add_argument('url'); p.add_argument('--cache', default='.broll-cache'); p.add_argument('--output', required=True)
    p = sub.add_parser('build'); p.add_argument('project'); p.add_argument('--output-dir', required=True)
    p = sub.add_parser('export'); p.add_argument('project'); p.add_argument('--selections'); p.add_argument('--output-dir', required=True)
    p = sub.add_parser('download'); p.add_argument('project'); p.add_argument('--selections'); p.add_argument('--output-dir', required=True)
    p.add_argument('--preview', action='store_true')
    p = sub.add_parser('frames'); p.add_argument('video'); p.add_argument('--start', type=float, required=True)
    p.add_argument('--end', type=float, required=True); p.add_argument('--output-dir', required=True); p.add_argument('--samples', type=int, default=5)
    args = parser.parse_args()
    if args.command == 'doctor':
        print(json.dumps({'python': sys.version.split()[0], 'mixkit': 'public search; no key required',
            'freenature': 'video catalog; no key required',
            'pexels': 'configured' if os.getenv('PEXELS_API_KEY') else 'optional key absent',
            'ffmpeg': bool(shutil.which('ffmpeg')), 'ffprobe': bool(shutil.which('ffprobe'))})); return
    if args.command == 'ingest':
        result = load_transcript(args.input); write_json(args.output, result)
        print(json.dumps({'cues': len(result['cues']), 'timing': result['timing'], 'output': args.output})); return
    if args.command == 'hydrate':
        from urllib.parse import urlsplit
        from dareful import dareful_detail
        hydrate = {'freenaturestock.com': freenature_detail, 'mixkit.co': mixkit_detail, 'dareful.com': dareful_detail}.get(urlsplit(args.url).hostname)
        if not hydrate: raise ValueError('No automated detail adapter; use a verified manual candidate record')
        write_json(args.output, hydrate(args.url, args.cache)); print('Source metadata saved'); return
    if args.command == 'frames':
        print(json.dumps(frames(args.video, args.output_dir, args.start, args.end, args.samples))); return
    project = validate_project(read(args.project))
    if args.command == 'import-media':
        beat = next((b for b in project['beats'] if b['id'] == args.beat), None)
        c = next((c for c in (beat or {}).get('candidates', []) if c['id'] == args.candidate), None)
        if not c: raise ValueError('Unknown beat/candidate')
        path, info = import_media(c, args.file, args.output_dir, project.get('purpose', 'commercial'))
        print(json.dumps({'path': str(path), 'probe': info})); return
    if args.command == 'refresh':
        result = refresh_project(project, args.cache); validate_project(result); write_json(args.output, result)
        print(json.dumps(result['refresh_report'], ensure_ascii=False)); return
    if args.command == 'validate': print('VALID: %s beats' % len(project['beats'])); return
    if args.command == 'search':
        result = search_project(project, args.cache, args.limit, args.providers)
        validate_project(result); write_json(args.output, result)
        print(json.dumps({'output': args.output, 'report': result['search_report']}, ensure_ascii=False)); return
    if args.command == 'build': print(build(project, args.output_dir)); return
    selections = read(args.selections) if args.selections else None
    manifest = selection_manifest(project, selections, Path(args.output_dir) / 'media' if args.command == 'export' else args.output_dir)
    out = Path(args.output_dir); out.mkdir(parents=True, exist_ok=True)
    if args.command == 'export':
        write_json(out / 'edit-manifest.json', manifest)
        (out / 'credits.txt').write_text(credits(manifest), encoding='utf-8')
        (out / 'edit-list.csv').write_text('\ufeff' + export_csv(manifest), encoding='utf-8')
        print('Exported edit-manifest.json and edit-list.csv'); return
    if args.command == 'download':
        rows = []; downloaded = {}
        for row in manifest['decisions']:
            c = row['candidate']
            if not c: continue
            try:
                if not license_ok(c, project.get('purpose', 'commercial')): raise ValueError('Selected item license needs verification')
                if c['id'] not in downloaded: downloaded[c['id']] = materialize(c, out, args.preview, project.get('purpose', 'commercial'))
                path, info = downloaded[c['id']]
                rows.append({'beat_id': row['beat_id'], 'candidate_id': c['id'], 'path': str(path.resolve()), 'probe': info})
            except (ValueError, OSError, subprocess.TimeoutExpired) as e: rows.append({'beat_id': row['beat_id'], 'error': str(e)})
        write_json(out / 'downloads.json', rows)
        print(json.dumps(rows, ensure_ascii=False))
        if any('error' in r for r in rows): return 2


if __name__ == '__main__':
    try: sys.exit(main() or 0)
    except (ValueError, OSError, KeyError, TypeError) as error:
        print('B-roll error: ' + str(error), file=sys.stderr); sys.exit(2)
