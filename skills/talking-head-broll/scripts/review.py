"""Build one portable HTML review document. No service or external JS dependencies."""
import json
import copy
from pathlib import Path
from eligibility import credits
from media import verified_file
from project import fingerprint, validate_project, selection_manifest, export_csv, write_json


def build(project, output):
    validate_project(project)
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parent.parent
    data = copy.deepcopy(project); data['fingerprint'] = fingerprint(project)
    for beat in data['beats']:
        for candidate in beat.get('candidates', []):
            for key in ('delivery', 'local_preview', 'local_thumbnail'): candidate.pop(key, None)
            candidate['delivery'] = verified_file(candidate, output / 'media')
            # Derive local paths only for files matched to a verified source identity.
            for extension, field in [('mp4', 'local_preview'), ('jpg', 'local_thumbnail')]:
                relative = 'media/' + candidate['id'] + '.' + extension
                if candidate['delivery'] and (output / relative).is_file(): candidate[field] = relative
    # A script type=application/json element still recognizes </script>; escape all '<'.
    serialized = json.dumps(data, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
    template = (root / 'assets/review.html').read_text()
    text = template.replace('/* EMBED_CSS */', (root / 'assets/review.css').read_text())
    text = text.replace('/* EMBED_JS */', (root / 'assets/eligibility.js').read_text() + '\n' + (root / 'assets/review.js').read_text())
    text = text.replace('"EMBED_PROJECT"', serialized)
    (output / 'review.html').write_text(text, encoding='utf-8')
    write_json(output / 'project.json', project)
    manifest = selection_manifest(project, media_dir=output / 'media')
    (output / 'credits.txt').write_text(credits(manifest), encoding='utf-8')
    write_json(output / 'edit-manifest.json', manifest)
    (output / 'edit-list.csv').write_text('\ufeff' + export_csv(manifest), encoding='utf-8')
    ledger = ['# 素材来源与授权记录', '', '授权状态来自查询时的单条素材页面。素材画面用于说明，不自动成为事实证据。', '']
    seen = set()
    for b in project['beats']:
        for c in b.get('candidates', []):
            if c['id'] in seen: continue
            seen.add(c['id']); lic = c['license']
            ledger += ['## ' + c['id'], c['title'], '', '- 原片：' + c['source_url'],
                       '- 许可：' + lic['status'] + ' · ' + str(lic.get('url') or '待核验'),
                       '- 来源署名：' + str(lic.get('attribution') or '查看原片'),
                       '- 核验时间：' + str(lic.get('checked_at') or '未核验'), '']
    (output / 'sources.md').write_text('\n'.join(ledger), encoding='utf-8')
    return output / 'review.html'
