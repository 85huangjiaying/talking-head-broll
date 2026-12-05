"""Domain validation and edit export; independent from provider/network/UI code."""
import csv
import copy
import hashlib
import io
import json
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from transcript import number, validate_transcript
from eligibility import identity, recommendation, license_ok
from source_records import supports

ROUTES = {'stock', 'metaphor', 'evidence', 'graphic', 'host'}
ASSET_HOSTS = {'mixkit.co', 'www.pexels.com', 'pexels.com', 'pixabay.com', 'www.pixabay.com',
               'dareful.com', 'www.vidsplay.com', 'freenaturestock.com', 'www.videezy.com',
               'www.magnific.com', 'coverr.co', 'www.nasa.gov', 'images.nasa.gov', 'commons.wikimedia.org',
               'www.nps.gov', 'home.nps.gov', 'npgallery.nps.gov', 'oceanexplorer.noaa.gov',
               'origin.oceanexplorer.noaa.gov', 'www.loc.gov', 'www.dvidshub.net',
               'archive.org', 'www.archive.org', 'www.europeana.eu',
               'www.focastock.com', 'isorepublic.com', 'motionwell.co',
               'www.motionelements.com', 'www.vecteezy.com', 'www.usgs.gov',
               'www.fws.gov', 'www.eso.org', 'eso.org', 'videos.cern.ch',
               'audiovisual.ec.europa.eu'}


def safe_url(value):
    if not isinstance(value, str):
        raise ValueError('URL must be a string')
    p = urlsplit(value)
    if p.scheme != 'https' or not p.hostname or p.username or p.password or p.port not in (None, 443):
        raise ValueError('Only public HTTPS URLs are supported')
    if any(x in value for x in ['\n', '\r', '\\']):
        raise ValueError('Invalid URL')
    return value


def asset_url(value):
    safe_url(value)
    p = urlsplit(value)
    if p.hostname not in ASSET_HOSTS and not supports(value):
        raise ValueError('Unsupported asset source host')
    patterns = {'mixkit.co': r'^/free-stock-video/[^/]+-\d+/$',
                'www.pexels.com': r'^/video/[^/]+-\d+/$', 'pexels.com': r'^/video/[^/]+-\d+/$',
                'pixabay.com': r'^/videos/[^/]+-\d+/$', 'www.pixabay.com': r'^/videos/[^/]+-\d+/$',
                'freenaturestock.com': r'^/video/[a-z0-9-]+/$',
                'commons.wikimedia.org': r'^/wiki/File:[^/]+\.(?:webm|ogv|mp4)$',
                'www.loc.gov': r'^/item/[^/]+/$',
                'www.dvidshub.net': r'^/video/\d+/[^/]+/?$',
                'npgallery.nps.gov': r'^/AssetDetail/[a-fA-F0-9-]+$',
                'www.europeana.eu': r'^/en/item/[^/]+/[^/]+/?$',
                'archive.org': r'^/details/(?!prelinger/?$)[^/]+/?$',
                'www.archive.org': r'^/details/(?!prelinger/?$)[^/]+/?$',
                'www.focastock.com': r'^/video/[^/]+/?$',
                'isorepublic.com': r'^/video/[^/]+/?$',
                'motionwell.co': r'^/video/[^/]+/?$',
                'www.vecteezy.com': r'^/video/\d+-[^/]+/?$',
                'www.usgs.gov': r'^/media/videos/[^/]+/?$',
                'www.fws.gov': r'^/remote-video/[^/]+/?$',
                'www.eso.org': r'^/public/videos/(?!archive/?$)[^/]+/?$',
                'eso.org': r'^/public/videos/(?!archive/?$)[^/]+/?$',
                'videos.cern.ch': r'^/record/\d+/?$',
                'audiovisual.ec.europa.eu': r'^/[a-z]{2}/media/video/[^/]+/?$'}
    if p.hostname in patterns and not re.match(patterns[p.hostname], p.path):
        raise ValueError('A specific video detail URL is required, not a search/category page')
    return value


def write_json(path, data):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.' + path.name, dir=str(path.parent))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write('\n')
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


def text_field(obj, key, limit=4000):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError('Invalid or missing text: ' + key)
    return value


def validate_project(p):
    if p.get('version') != 1: raise ValueError('Unsupported project version')
    text_field(p, 'id', 100); text_field(p, 'title', 200)
    t = validate_transcript(p.get('transcript'))
    if p.get('purpose', 'commercial') not in ('commercial', 'editorial', 'educational'):
        raise ValueError('Invalid project purpose')
    cue_map = {c['id']: c for c in t['cues']}
    if p.get('aspect') not in ('16:9', '9:16', '1:1'):
        raise ValueError('Invalid aspect ratio')
    beats = p.get('beats')
    if not isinstance(beats, list) or not 1 <= len(beats) <= 150:
        raise ValueError('Project requires 1–150 beats')
    ids, previous, assets = set(), -1.0, {}
    for b in beats:
        bid = text_field(b, 'id', 60)
        if not re.fullmatch(r'[A-Za-z0-9_-]+', bid) or bid in ids: raise ValueError('Invalid beat id')
        ids.add(bid)
        for field in ('intent', 'visual', 'reason'): text_field(b, field)
        if b.get('route') not in ROUTES: raise ValueError('Invalid editorial route')
        refs = b.get('cue_ids', [])
        if not refs or any(c not in cue_map for c in refs): raise ValueError('Unknown transcript cue reference')
        if t['timing'] == 'source':
            start, end = number(b.get('start'), 'beat start'), number(b.get('end'), 'beat end')
            lo, hi = min(cue_map[c]['start'] for c in refs), max(cue_map[c]['end'] for c in refs)
            if start < lo - .001 or end > hi + .001 or start < previous - .001 or end <= start:
                raise ValueError('Beat timing overlaps or lies outside referenced speech')
            previous = end
        elif b.get('start') is not None or b.get('end') is not None:
            raise ValueError('Do not fabricate timing for plain text')
        duration = number(b.get('suggested_duration'), 'suggested_duration')
        if not 1 <= duration <= 30: raise ValueError('Suggested duration must be 1–30 seconds')
        queries = b.get('queries', [])
        if not isinstance(queries, list) or len(queries) > 3 or any(not isinstance(q, str) or not 1 <= len(q) <= 100 for q in queries):
            raise ValueError('Use at most three short search queries per beat')
        candidates, cids = b.get('candidates', []), set()
        if not isinstance(candidates, list) or len(candidates) > 20: raise ValueError('Too many candidates')
        for c in candidates:
            cid = text_field(c, 'id', 100)
            if not re.fullmatch(r'[A-Za-z0-9_-]+', cid) or cid in cids: raise ValueError('Invalid candidate id')
            cids.add(cid)
            if cid in assets and assets[cid] != identity(c):
                raise ValueError('Candidate id maps to conflicting source/media URLs: ' + cid)
            assets[cid] = identity(c)
            text_field(c, 'title'); text_field(c, 'reason'); asset_url(c.get('source_url'))
            for key in ('preview_url', 'thumbnail_url', 'download_url'):
                if c.get(key): safe_url(c[key])
            lic = c.get('license', {})
            if lic.get('status') not in ('free-commercial', 'restricted', 'paid', 'unknown'):
                raise ValueError('License status required')
            if lic.get('url'): safe_url(lic['url'])
            verification = c.get('verification', {})
            if verification.get('level') not in ('discovered', 'metadata', 'frames', 'playback'):
                raise ValueError('Candidate verification level required')
            if verification.get('level') in ('frames', 'playback'):
                text_field(verification, 'note')
            span = verification.get('range')
            if span is not None:
                if not isinstance(span, dict) or number(span.get('in'), 'inspection in') < 0 or number(span.get('out'), 'inspection out') <= span['in']:
                    raise ValueError('Invalid inspection range')
            if c.get('duration') is not None and number(c['duration'], 'duration') <= 0:
                raise ValueError('Invalid source duration')
            trim = c.get('trim')
            if trim:
                s, e = number(trim.get('in'), 'trim in'), number(trim.get('out'), 'trim out')
                if s < 0 or e <= s or c.get('duration') is None or e > c['duration'] + .01:
                    raise ValueError('Trim lies outside verified source duration')
                if t['timing'] == 'source' and e - s > b['end'] - b['start'] + .01:
                    raise ValueError('Selected trim exceeds speech slot')
        selected = b.get('selected')
        if selected is not None and selected not in cids: raise ValueError('Selected candidate missing')
        if selected and b['route'] in ('host', 'graphic', 'evidence'):
            raise ValueError('This route cannot auto-select generic stock footage')
    return p


def fingerprint(p):
    stable = {'id': p['id'], 'transcript': p['transcript'], 'beats': [
        {**{k: b.get(k) for k in ('id', 'cue_ids', 'start', 'end', 'route')},
         'assets': [{**identity(c), 'id': c['id'], 'license': {k: v for k, v in c['license'].items() if k != 'checked_at'},
                     'verification': {k: v for k, v in c['verification'].items() if k != 'note'}}
                    for c in b.get('candidates', [])]} for b in p['beats']], 'purpose': p.get('purpose', 'commercial')}
    return hashlib.sha256(json.dumps(stable, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]


def selection_manifest(p, selections=None, media_dir=None):
    validate_project(p)
    selections = selections or {'project_id': p['id'], 'fingerprint': fingerprint(p), 'choices': {}}
    if selections.get('project_id') != p['id'] or selections.get('fingerprint') != fingerprint(p):
        raise ValueError('Selection belongs to a different project revision')
    choices = selections.get('choices', {})
    known = {b['id'] for b in p['beats']}
    if not isinstance(choices, dict) or set(choices) - known: raise ValueError('Unknown beat in selections')
    overrides = selections.get('trims', {})
    if not isinstance(overrides, dict) or set(overrides) - known: raise ValueError('Unknown beat in trim overrides')
    revised = copy.deepcopy(p)
    for b in revised['beats']:
        by_id = {c['id']: c for c in b.get('candidates', [])}
        changes = overrides.get(b['id'], {})
        if not isinstance(changes, dict) or set(changes) - set(by_id): raise ValueError('Unknown candidate trim override')
        for cid, trim in changes.items():
            if not isinstance(trim, dict) or set(trim) != {'in', 'out'}: raise ValueError('Invalid trim override')
            by_id[cid]['trim'] = trim
    validate_project(revised)
    rows = []
    for b in revised['beats']:
        cid = choices.get(b['id'], b.get('selected'))
        c = next((x for x in b.get('candidates', []) if x['id'] == cid), None)
        if cid is not None and c is None: raise ValueError('Unknown candidate selection')
        if c and b['route'] in ('evidence', 'graphic', 'host'): raise ValueError('Stock forbidden for this route')
        recommended = recommendation(c, p['transcript']['timing'], p.get('purpose', 'commercial'))
        from media import verified_file
        delivery = verified_file(c, media_dir) if c and media_dir else None
        ready = bool(recommended and delivery and c['verification'].get('file_sha256') == delivery['sha256']
                     and c['trim']['out'] <= delivery['probe']['duration'] + .01)
        rows.append({'beat_id': b['id'], 'cue_ids': b['cue_ids'], 'timeline_in': b['start'],
                     'timeline_out': b['end'], 'route': b['route'] if c else ('host' if b['route'] in ('stock', 'metaphor') else b['route']),
                     'recommendation_ready': recommended, 'ready_to_edit': ready, 'delivery': delivery, 'candidate': c, 'reason': b['reason']})
    return {'version': 1, 'project_id': p['id'], 'fingerprint': fingerprint(p), 'timing': p['transcript']['timing'],
            'aspect': p['aspect'], 'audio': 'preserve_original_speech; mute_stock_audio', 'decisions': rows}


def export_csv(manifest):
    out = io.StringIO(); w = csv.writer(out)
    w.writerow(['beat', 'timeline_in', 'timeline_out', 'route', 'source_in', 'source_out', 'title', 'source_url', 'license', 'ready_to_edit'])
    def cell(x):
        s = '' if x is None else str(x)
        return "'" + s if s.startswith(('=', '+', '-', '@', '\t', '\r')) else s
    for row in manifest['decisions']:
        c = row['candidate'] or {}; trim = c.get('trim') or {}
        w.writerow([cell(x) for x in [row['beat_id'], row['timeline_in'], row['timeline_out'], row['route'],
                                     trim.get('in'), trim.get('out'), c.get('title'), c.get('source_url'),
                                     c.get('license', {}).get('status'), row['ready_to_edit']]])
    return out.getvalue()
