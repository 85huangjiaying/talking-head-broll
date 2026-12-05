"""Refresh source facts while retaining editorial decisions, with explicit failure state."""
import copy
import hashlib
from pathlib import Path
from urllib.parse import urlsplit
from eligibility import identity


def merge_candidate(old, fresh):
    if not old: return copy.deepcopy(fresh)
    result = copy.deepcopy(fresh)
    for key in ('reason', 'caveat', 'trim'):
        if key in old: result[key] = copy.deepcopy(old[key])
    if identity(old) == identity(fresh):
        result['verification'] = copy.deepcopy(old['verification'])
    else:
        result['verification'] = {'level': 'metadata', 'note': 'Source file changed; inspect the new file and range'}
    return result


def refresh_project(project, cache):
    from sources import mixkit_detail, freenature_detail
    from dareful import dareful_detail
    hydrators = {'mixkit.co': mixkit_detail, 'freenaturestock.com': freenature_detail, 'dareful.com': dareful_detail}
    result = copy.deepcopy(project); memo = {}; report = []
    for beat in result['beats']:
        for i, c in enumerate(beat.get('candidates', [])):
            url = c['source_url']; fn = hydrators.get(urlsplit(url).hostname)
            if not fn:
                report.append({'id': c['id'], 'state': 'manual', 'message': 'Recheck original item license and file links manually'})
                continue
            try:
                if url not in memo:
                    cached = Path(cache) / (hashlib.sha256(url.encode()).hexdigest() + '.json')
                    cached.unlink(missing_ok=True)
                    memo[url] = fn(url, cache)
                beat['candidates'][i] = merge_candidate(c, memo[url])
                report.append({'id': c['id'], 'state': 'refreshed'})
            except (ValueError, OSError) as e:
                c['license']['recheck_error'] = str(e)
                report.append({'id': c['id'], 'state': 'failed', 'message': str(e)})
    result['refresh_report'] = report
    return result
