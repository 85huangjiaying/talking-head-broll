"""Evidence gates for editorial recommendation; no network or filesystem effects."""
import re
from datetime import datetime, timezone


def identity(candidate):
    return {k: candidate.get(k) for k in ('source_url', 'download_url')}


def license_ok(candidate, purpose='commercial'):
    lic = candidate.get('license', {})
    if lic.get('recheck_error'): return False
    try:
        checked = datetime.fromisoformat(lic.get('checked_at', '').replace('Z', '+00:00'))
        age = (datetime.now(timezone.utc) - checked).total_seconds()
        if not 0 <= age <= 30 * 86400: return False
    except (ValueError, TypeError): return False
    if not str(lic.get('url', '')).startswith('https://'): return False
    if not isinstance(lic.get('attribution_required'), bool): return False
    if lic['attribution_required'] and not str(lic.get('attribution', '')).strip(): return False
    if lic.get('status') == 'free-commercial': return True
    return (lic.get('status') == 'restricted' and purpose in ('editorial', 'educational')
            and purpose in lic.get('allowed_uses', []) and lic.get('conditions_confirmed') is True
            and bool(str(lic.get('conditions', '')).strip()))


def inspected(candidate, trim=None):
    v = candidate.get('verification', {}); trim = trim or candidate.get('trim'); span = v.get('range')
    if v.get('level') not in ('frames', 'playback') or not trim or not isinstance(span, dict): return False
    if v.get('asset') != identity(candidate) or not re.fullmatch(r'[0-9a-f]{64}', str(v.get('file_sha256', ''))): return False
    try:
        return 0 <= span['in'] <= trim['in'] < trim['out'] <= span['out'] <= candidate['duration'] + .01
    except (KeyError, TypeError): return False


def recommendation(candidate, timing, purpose='commercial'):
    return bool(candidate and timing == 'source'
                and license_ok(candidate, purpose) and inspected(candidate))


def credits(manifest):
    lines = ['素材署名（按最终选择生成）', '']; seen = set()
    for row in manifest['decisions']:
        c = row['candidate']
        if not c: continue
        key = (c['id'], c['source_url'], c.get('download_url'))
        if key in seen: continue
        seen.add(key); lic = c['license']
        lines += [c['title'], lic.get('attribution') or '署名信息待核验', c['source_url'],
                  '许可：' + str(lic.get('url') or '待核验'),
                  '改动：节选；其他裁切、调色或叠字请按实际成片补充。',
                  '署名位置：' + str(lic.get('credit_placement') or '依单条许可，在视频简介或片尾'), '']
    return '\n'.join(lines)
