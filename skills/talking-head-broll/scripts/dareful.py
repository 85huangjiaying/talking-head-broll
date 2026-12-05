"""Dareful item metadata: observed primary VideoObject microdata, excluding ads."""
import html
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from sources import page, checked_url


class PrimaryVideo(HTMLParser):
    def __init__(self):
        super().__init__(); self.started = False; self.finished = False; self.fields = {}; self.links = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('itemtype', '').endswith('/VideoObject'):
            if self.started: self.finished = True
            self.started = True
        if not self.started or self.finished: return
        if a.get('itemprop') and a.get('content'):
            self.fields.setdefault(a['itemprop'].lower(), a['content'])
        if tag == 'a' and a.get('href'): self.links.append(a['href'])


def dareful_detail(url, cache):
    if not re.fullmatch(r'https://dareful\.com/[a-z0-9-]+/', url): raise ValueError('Expected Dareful detail URL')
    parser = PrimaryVideo(); parser.feed(page(url, cache)); f = parser.fields
    if not f.get('name') or not f.get('contenturl'): raise ValueError('Primary video metadata missing')
    license_url = 'https://creativecommons.org/licenses/by/4.0/'
    free = license_url in parser.links
    media = checked_url(f['contenturl'], {'stream.mux.com'})
    duration = re.fullmatch(r'PT([0-9.]+)S', f.get('duration', ''))
    return {'id': 'dareful-' + url.rstrip('/').rsplit('/', 1)[-1], 'provider': 'Dareful',
            'title': html.unescape(f['name']), 'source_url': url, 'preview_url': media,
            'download_url': media if media.endswith('.mp4') and free else None,
            'thumbnail_url': f.get('thumbnailurl'), 'duration': float(duration[1]) if duration else None,
            'width': int(f['width']) if f.get('width') else None, 'height': int(f['height']) if f.get('height') else None,
            'license': {'status': 'free-commercial' if free else 'unknown', 'url': license_url if free else None,
                        'checked_at': datetime.now(timezone.utc).isoformat(), 'attribution_required': True,
                        'attribution': 'Video courtesy of Dareful — ' + url + ' — CC BY 4.0'},
            'verification': {'level': 'metadata', 'note': 'Primary item metadata; footage not inspected'},
            'reason': 'Inspect action, location and crop before choosing', 'trim': None,
            'caveat': 'If only HLS is provided, obtain the permitted file at the source and use import-media; no guessed MP4 URL.'}
