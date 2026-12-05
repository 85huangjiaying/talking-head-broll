"""Input boundary: preserve words and real timing; never fabricate a speech clock."""
import json
import math
import re
from pathlib import Path


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(label + ' must be a finite number')
    return float(value)


def timecode(raw):
    parts = raw.strip().replace(',', '.').split(':')
    if len(parts) not in (2, 3):
        raise ValueError('Invalid subtitle timecode: ' + raw)
    nums = [float(p) for p in parts]
    if any(not math.isfinite(x) or x < 0 for x in nums) or nums[-1] >= 60 or nums[-2] >= 60:
        raise ValueError('Invalid subtitle timecode: ' + raw)
    return sum(v * 60 ** i for i, v in enumerate(reversed(nums)))


def validate_transcript(data):
    if not isinstance(data, dict) or data.get('timing') not in ('source', 'untimed'):
        raise ValueError('Transcript requires timing: source | untimed')
    cues = data.get('cues')
    if not isinstance(cues, list) or not 1 <= len(cues) <= 3000:
        raise ValueError('Transcript requires 1–3000 cues')
    ids, previous = set(), -1.0
    for cue in cues:
        if not isinstance(cue, dict) or not re.fullmatch(r'[A-Za-z0-9_-]{1,60}', str(cue.get('id', ''))):
            raise ValueError('Invalid cue id')
        if cue['id'] in ids:
            raise ValueError('Duplicate cue id')
        ids.add(cue['id'])
        if not isinstance(cue.get('text'), str) or not cue['text'].strip():
            raise ValueError('Cue text cannot be empty')
        if data['timing'] == 'source':
            start, end = number(cue.get('start'), 'cue start'), number(cue.get('end'), 'cue end')
            if start < 0 or end <= start or start < previous:
                raise ValueError('Cues must have ordered, positive time ranges')
            previous = start  # Overlapping speakers/subtitles are legitimate input.
        elif cue.get('start') is not None or cue.get('end') is not None:
            raise ValueError('Untimed cues must use null start/end')
    return data


def parse_text(text, name='transcript.txt'):
    text = text.lstrip('\ufeff').replace('\r\n', '\n').strip()
    if not text or len(text) > 200000:
        raise ValueError('Transcript must contain 1–200000 characters')
    if name.lower().endswith('.json'):
        raw = json.loads(text)
        if isinstance(raw, dict) and 'cues' in raw:
            return validate_transcript(raw)
        rows = raw.get('segments', raw.get('words')) if isinstance(raw, dict) else raw
        if not isinstance(rows, list):
            raise ValueError('JSON requires cues, segments, or words with start/end/text')
        cues = []
        for i, row in enumerate(rows):
            cues.append({'id': 'C%04d' % (i + 1), 'text': row.get('text', row.get('word', '')).strip(),
                         'start': row.get('start'), 'end': row.get('end')})
        return validate_transcript({'timing': 'source', 'cues': cues})
    clock = re.compile(r'(?m)^\s*((?:\d+:)?\d{2}:\d{2}[.,]\d{3})\s*-->\s*((?:\d+:)?\d{2}:\d{2}[.,]\d{3})[^\n]*\n')
    if name.lower().endswith(('.srt', '.vtt')) or '-->' in text:
        cues = []
        for block_no, block in enumerate(re.split(r'\n\s*\n', text), 1):
            block = block.strip()
            if not block: continue
            if block.startswith(('WEBVTT', 'NOTE', 'STYLE', 'REGION')) and '-->' not in block: continue
            lines = block.splitlines()
            offset = 0 if '-->' in lines[0] else 1
            match = clock.match('\n'.join(lines[offset:]) + '\n')
            if not match or len(lines) <= offset + 1:
                raise ValueError('Invalid subtitle block %s; no cues were imported' % block_no)
            body = re.sub(r'<[^>]+>', '', '\n'.join(lines[offset + 1:])).strip()
            if not body or '-->' in body:
                raise ValueError('Invalid subtitle block %s; missing text or separator' % block_no)
            cues.append({'id': 'C%04d' % (len(cues) + 1), 'text': body,
                         'start': timecode(match.group(1)), 'end': timecode(match.group(2))})
        return validate_transcript({'timing': 'source', 'cues': cues})
    # Text-only units help the agent navigate. These are not inferred shot boundaries.
    chunks = [p.strip() for p in re.split(r'(?<=[。！？!?])\s*|\n+', text) if p.strip()]
    return validate_transcript({'timing': 'untimed', 'cues': [
        {'id': 'C%04d' % (i + 1), 'text': t, 'start': None, 'end': None} for i, t in enumerate(chunks)]})


def load_transcript(path):
    path = Path(path)
    if path.stat().st_size > 1000000:
        raise ValueError('Transcript file exceeds 1 MB')
    return parse_text(path.read_text(encoding='utf-8-sig'), path.name)
