"""Selected media materialization and technical probing. No arbitrary URL fetching."""
import json
import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from sources import checked_url, fetch, MEDIA_HOSTS
from project import write_json
from eligibility import identity, license_ok


def probe(path):
    if not shutil.which('ffprobe'): raise ValueError('ffprobe is required for media verification')
    result = subprocess.run(['ffprobe', '-protocol_whitelist', 'file,pipe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)],
                            capture_output=True, text=True, timeout=30)
    if result.returncode: raise ValueError('Downloaded file is not readable video')
    info = json.loads(result.stdout)
    stream = next((s for s in info['streams'] if s.get('codec_type') == 'video'), None)
    if not stream: raise ValueError('Downloaded file has no video stream')
    return {'duration': float(info['format']['duration']), 'width': stream['width'], 'height': stream['height'],
            'fps': stream.get('avg_frame_rate'), 'codec': stream.get('codec_name')}


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''): h.update(chunk)
    return h.hexdigest()


def verified_file(candidate, directory, preview=False):
    path = Path(directory) / (candidate['id'] + ('-preview' if preview else '') + '.mp4')
    record = path.with_suffix('.mp4.json')
    try:
        meta = json.loads(record.read_text())
        if meta['asset'] != identity(candidate) or meta['sha256'] != digest(path): return None
        info = probe(path)
        return {'path': str(path.resolve()), 'sha256': meta['sha256'], 'asset': meta['asset'], 'probe': info}
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired): return None


def commit_video(candidate, path, temp):
    info = probe(temp)
    if candidate.get('duration') and abs(info['duration'] - candidate['duration']) > .5:
        raise ValueError('File duration differs from source metadata; recheck the file and inspection')
    meta = {'asset': identity(candidate), 'sha256': digest(temp), 'probe': info}
    os.replace(temp, path)
    write_json(path.with_suffix('.mp4.json'), meta)
    return path, info


def import_media(candidate, filename, directory, purpose='commercial'):
    if not license_ok(candidate, purpose): raise ValueError('Complete current item license evidence before importing')
    source = Path(filename)
    if source.stat().st_size > 2_000_000_000: raise ValueError('Manual file exceeds 2 GB')
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix='.mp4', dir=directory); os.close(fd)
    try:
        shutil.copyfile(source, tmp)
        return commit_video(candidate, directory / (candidate['id'] + '.mp4'), Path(tmp))
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


def materialize(candidate, directory, preview=False, purpose='commercial'):
    key = 'preview_url' if preview else 'download_url'
    if not license_ok(candidate, purpose):
        raise ValueError('Automatic downloads require current item license evidence applicable to this project')
    url = candidate.get(key)
    if not url: raise ValueError('No verified media URL; visit source and use import-media for a permitted local file')
    checked_url(url, MEDIA_HOSTS)
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=True)
    name = candidate['id'] + ('-preview' if preview else '') + '.mp4'
    path = directory / name
    verified = verified_file(candidate, directory, preview)
    if verified: return path, verified['probe']
    data, content_type = fetch(url, limit=100000000)
    if 'video' not in content_type and 'octet-stream' not in content_type:
        raise ValueError('Source did not return video bytes')
    fd, temp = tempfile.mkstemp(suffix='.mp4', dir=str(directory))
    try:
        with os.fdopen(fd, 'wb') as f: f.write(data)
        return commit_video(candidate, path, Path(temp))
    finally:
        if os.path.exists(temp): os.unlink(temp)


def frames(path, outdir, start, end, samples=5):
    if not shutil.which('ffmpeg'): raise ValueError('ffmpeg is required to extract review frames')
    info = probe(path)
    if not 0 <= start < end <= info['duration'] + .01: raise ValueError('Frame sample range outside video')
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    outputs = []
    if not isinstance(samples, int) or not 3 <= samples <= 20: raise ValueError('Use 3–20 review samples')
    for i in range(samples):
        moment = start + (max(start, end - .15) - start) * i / (samples - 1)
        output = outdir / ('frame-%s.jpg' % i)
        result = subprocess.run(['ffmpeg', '-protocol_whitelist', 'file,pipe', '-v', 'error', '-y', '-ss', str(moment), '-i', str(path),
            '-frames:v', '1', '-vf', 'scale=640:-2', str(output)], capture_output=True, timeout=30)
        if result.returncode or not output.exists(): raise ValueError('Could not extract inspection frame')
        outputs.append(str(output))
    # Extracting frames does NOT mark a candidate visually verified. The agent must actually inspect them.
    return outputs
