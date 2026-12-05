"""Provider boundary: bounded public HTTPS reads and normalized, traceable results."""
import concurrent.futures
import copy
import hashlib
import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from project import asset_url, safe_url, write_json

FETCH_HOSTS = {'mixkit.co', 'assets.mixkit.co', 'api.pexels.com', 'www.pexels.com', 'pexels.com',
               'images.pexels.com', 'videos.pexels.com', 'player.vimeo.com',
               'freenaturestock.com', 'cdn.freenaturestock.com', 'dareful.com', 'stream.mux.com'}
MEDIA_HOSTS = {'assets.mixkit.co', 'images.pexels.com', 'videos.pexels.com', 'cdn.freenaturestock.com', 'stream.mux.com'}


def checked_url(url, hosts=FETCH_HOSTS):
    safe_url(url)
    if urllib.parse.urlsplit(url).hostname not in hosts:
        raise ValueError('Network destination is not an allowed source/CDN')
    return url


class RedirectGuard(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        checked_url(newurl)
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if urllib.parse.urlsplit(req.full_url).hostname != urllib.parse.urlsplit(newurl).hostname:
            redirected.remove_header('Authorization')
        return redirected


def fetch(url, limit=3000000, headers=None):
    checked_url(url)
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; LocalBrollFinder/1.0)', **(headers or {})})
    try:
        with urllib.request.build_opener(RedirectGuard()).open(request, timeout=25) as response:
            if int(response.headers.get('Content-Length', '0')) > limit:
                raise ValueError('Source exceeds byte limit')
            data = response.read(limit + 1)
            if len(data) > limit: raise ValueError('Source exceeds byte limit')
            return data, response.headers.get('Content-Type', '')
    except urllib.error.HTTPError as e:
        # Do not propagate signed URLs, credentials, or arbitrary provider response bodies.
        raise ValueError('Source HTTP %s; retry later or use Codex web search' % e.code) from None
    except (urllib.error.URLError, TimeoutError) as e:
        raise ValueError('Source unavailable or timed out; retry later or use another provider') from None


def page(url, cache):
    checked_url(url)
    cache = Path(cache); cache.mkdir(parents=True, exist_ok=True)
    path = cache / (hashlib.sha256(url.encode()).hexdigest() + '.json')
    if path.exists() and time.time() - path.stat().st_mtime < 86400:
        return json.loads(path.read_text())['html']
    raw, content_type = fetch(url)
    if 'html' not in content_type: raise ValueError('Expected a source HTML page')
    text = raw.decode('utf-8', errors='replace')
    write_json(path, {'url': url, 'html': text})
    return text


class PageData(HTMLParser):
    def __init__(self):
        super().__init__(); self.links = []; self.blocks = []; self.in_json = False; self.buffer = ''
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a' and a.get('href'): self.links.append(a['href'])
        if tag == 'script' and a.get('type') == 'application/ld+json':
            self.in_json = True; self.buffer = ''
    def handle_data(self, data):
        if self.in_json: self.buffer += data
    def handle_endtag(self, tag):
        if tag == 'script' and self.in_json:
            self.blocks.append(self.buffer); self.in_json = False


def graph_nodes(value):
    if isinstance(value, list):
        for v in value: yield from graph_nodes(v)
    elif isinstance(value, dict):
        yield value
        if '@graph' in value: yield from graph_nodes(value['@graph'])


def mixkit_detail(url, cache):
    asset_url(url)
    if urllib.parse.urlsplit(url).hostname != 'mixkit.co': raise ValueError('Expected Mixkit asset')
    text = page(url, cache); parser = PageData(); parser.feed(text)
    videos = []
    for block in parser.blocks:
        try: videos += [x for x in graph_nodes(json.loads(block)) if x.get('@type') == 'VideoObject']
        except json.JSONDecodeError: continue
    if not videos: raise ValueError('Video metadata unavailable; open source page for manual verification')
    video = videos[0]
    match = re.search(r'-(\d+)/$', urllib.parse.urlsplit(url).path)
    raw_duration = re.fullmatch(r'PT(?:(\d+(?:\.\d+)?)H)?(?:(\d+(?:\.\d+)?)M)?(?:(\d+(?:\.\d+)?)S)?', video.get('duration', ''))
    duration = sum(float(x or 0) * w for x, w in zip(raw_duration.groups(), (3600, 60, 1))) if raw_duration else None
    license_url = video.get('license', '')
    # The actual item license is authoritative; the category says all videos are free even for restricted items.
    status = 'free-commercial' if license_url == 'https://mixkit.co/license/#videoFree' else 'restricted' if 'Restricted' in license_url or 'videoRestricted' in license_url else 'unknown'
    preview, download, thumb = video.get('embedUrl'), video.get('contentUrl'), video.get('thumbnailUrl')
    if isinstance(thumb, list): thumb = thumb[0] if thumb else None
    for value in (preview, download, thumb):
        if value: checked_url(value, MEDIA_HOSTS)
    return {'id': 'mixkit-' + match.group(1), 'provider': 'Mixkit', 'title': video.get('name', 'Untitled'),
            'description': video.get('description', ''), 'source_url': url, 'preview_url': preview,
            'download_url': download if status == 'free-commercial' else None, 'thumbnail_url': thumb,
            'duration': duration, 'license': {'status': status, 'url': license_url or None,
            'attribution_required': False, 'attribution': 'Mixkit — ' + url, 'checked_at': datetime.now(timezone.utc).isoformat()},
            'verification': {'level': 'metadata', 'note': 'Read source VideoObject metadata; footage not yet inspected'},
            'reason': 'Search candidate; inspect action and context before choosing', 'trim': None}


def search_mixkit(query, limit, cache):
    # SearchAction template is published by Mixkit in its own schema.org metadata.
    url = 'https://mixkit.co/free-stock-video/discover/' + urllib.parse.quote(query.strip(), safe='') + '/'
    text = page(url, cache); parser = PageData(); parser.feed(text)
    urls = []
    for href in parser.links:
        full = urllib.parse.urljoin('https://mixkit.co', html.unescape(href))
        if re.fullmatch(r'https://mixkit\.co/free-stock-video/[^/?#]+-\d+/', full) and full not in urls:
            urls.append(full)
    results, errors = [], []
    # Fetch a few extras: restricted entries are not eligible for commercial automatic selection.
    for detail_url in urls[:min(limit * 2, 10)]:
        try:
            item = mixkit_detail(detail_url, cache)
            if item['license']['status'] == 'free-commercial': results.append(item)
        except ValueError as e: errors.append(str(e))
        if len(results) >= limit: break
    return results, errors


def search_pexels(query, limit, orientation):
    key = os.environ.get('PEXELS_API_KEY')
    if not key: return [], ['Pexels API key not configured; Mixkit and Codex web discovery remain available']
    params = urllib.parse.urlencode({'query': query, 'per_page': limit, 'orientation': orientation})
    raw, _ = fetch('https://api.pexels.com/v1/videos/search?' + params, headers={'Authorization': key})
    data = json.loads(raw); results = []
    for video in data.get('videos', []):
        files = [f for f in video.get('video_files', []) if f.get('file_type') == 'video/mp4' and f.get('width') and f.get('height')]
        if not files: continue
        preview = min(files, key=lambda f: abs(f['width'] - 640))
        download = min(files, key=lambda f: abs(max(f['width'], f['height']) - 1920))
        for f in (preview, download): checked_url(f['link'], MEDIA_HOSTS)
        asset_url(video['url'])
        results.append({'id': 'pexels-' + str(video['id']), 'provider': 'Pexels',
            'title': video['url'].rstrip('/').split('/')[-1], 'description': '', 'source_url': video['url'],
            'preview_url': preview['link'], 'download_url': download['link'], 'thumbnail_url': video.get('image'),
            'duration': video.get('duration'), 'width': download['width'], 'height': download['height'],
            'author': video.get('user', {}).get('name'), 'license': {'status': 'free-commercial',
            'url': 'https://www.pexels.com/license/', 'attribution_required': False, 'attribution': video.get('user', {}).get('name', '') + ' / Pexels',
            'checked_at': datetime.now(timezone.utc).isoformat()},
            'verification': {'level': 'metadata', 'note': 'Official Pexels API metadata; visuals not inspected'},
            'reason': 'Search candidate; inspect action and context before choosing', 'trim': None})
    return results, []


def freenature_detail(url, cache):
    asset_url(url)
    if not re.fullmatch(r'https://freenaturestock\.com/video/[a-z0-9-]+/', url):
        raise ValueError('Expected a Free Nature Stock video detail page')
    parser = PageData(); parser.feed(page(url, cache))
    videos = []
    for block in parser.blocks:
        try: videos.extend(x for x in graph_nodes(json.loads(block)) if x.get('@type') == 'VideoObject')
        except json.JSONDecodeError: continue
    if not videos: raise ValueError('No video metadata; this may be a photo or category page')
    v = videos[0]; license_url = v.get('license')
    # Both item access and the item's license must agree; never infer free from a sponsor banner.
    free = v.get('isAccessibleForFree') is True and license_url == 'https://freenaturestock.com/license/'
    duration = re.fullmatch(r'PT(?:(\d+(?:\.\d+)?)M)?(?:(\d+(?:\.\d+)?)S)?', v.get('duration', ''))
    seconds = sum(float(x or 0) * w for x, w in zip(duration.groups(), (60, 1))) if duration else None
    media = v.get('contentUrl')
    if media: checked_url(media, {'cdn.freenaturestock.com'})
    thumb = v.get('thumbnailUrl'); thumb = thumb[0] if isinstance(thumb, list) and thumb else thumb
    if thumb: checked_url(thumb, {'freenaturestock.com', 'cdn.freenaturestock.com'})
    return {'id': 'fns-' + url.rstrip('/').split('/')[-1], 'provider': 'Free Nature Stock',
            'title': v.get('name', 'Untitled'), 'description': v.get('description', ''), 'source_url': url,
            'preview_url': media if free else None, 'download_url': media if free else None,
            'thumbnail_url': thumb, 'duration': seconds,
            'license': {'status': 'free-commercial' if free else 'unknown', 'url': license_url,
                        'attribution': 'Free Nature Stock — ' + url, 'attribution_required': False if free else None,
                        'checked_at': datetime.now(timezone.utc).isoformat()},
            'verification': {'level': 'metadata', 'note': 'VideoObject checked; footage not visually inspected'},
            'reason': 'Nature video candidate; inspect meaning and action before choosing', 'trim': None}


def search_freenature(query, limit, cache):
    # The site's search form searches photos. Search observed video-catalog titles instead.
    parser = PageData(); parser.feed(page('https://freenaturestock.com/videos/', cache))
    urls = set()
    for href in parser.links:
        full = urllib.parse.urljoin('https://freenaturestock.com', href)
        if re.fullmatch(r'https://freenaturestock\.com/video/[a-z0-9-]+/', full): urls.add(full)
    terms = [t for t in re.findall(r'[a-z0-9]+', query.lower())
             if t not in {'video', 'stock', 'footage', 'nature', 'shot', 'the', 'a', 'of'}]
    ranked = sorted(((sum(t in u.rsplit('/', 2)[-2] for t in terms), u) for u in urls), reverse=True)
    results, errors = [], []
    for score, url in ranked:
        if not score: continue
        try:
            item = freenature_detail(url, cache)
            if item['license']['status'] == 'free-commercial': results.append(item)
        except ValueError as e: errors.append(str(e))
        if len(results) >= limit: break
        if len(errors) >= 5: break
    return results, errors


def search_project(project, cache, limit=3, providers=('mixkit',)):
    if any(p not in ('mixkit', 'freenature', 'pexels') for p in providers):
        raise ValueError('Unsupported provider')
    jobs = {}
    for b in project['beats']:
        if b['route'] not in ('stock', 'metaphor'): continue
        for query in b.get('queries', []):
            for provider in providers: jobs[(provider, query)] = None
    project = copy.deepcopy(project)
    if len(jobs) > 900: raise ValueError('Too many searches')
    orientation = 'portrait' if project['aspect'] == '9:16' else 'square' if project['aspect'] == '1:1' else 'landscape'
    def run(job):
        provider, query = job
        try:
            if provider == 'mixkit': return search_mixkit(query, limit, cache)
            if provider == 'freenature': return search_freenature(query, limit, cache)
            return search_pexels(query, limit, orientation)
        except (ValueError, json.JSONDecodeError) as e: return [], [str(e)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        job_list = list(jobs)
        for start in range(0, len(job_list), 40):
            futures = {pool.submit(run, job): job for job in job_list[start:start + 40]}
            for future in concurrent.futures.as_completed(futures): jobs[futures[future]] = future.result()
    report = []
    for b in project['beats']:
        by_id = {c['id']: c for c in b.get('candidates', [])}
        for q in b.get('queries', []) if b['route'] in ('stock', 'metaphor') else []:
            for provider in providers:
                results, errors = jobs[(provider, q)]
                for item in results:
                    fresh = dict(item); fresh['matched_query'] = q
                    from source_refresh import merge_candidate
                    by_id[fresh['id']] = merge_candidate(by_id.get(fresh['id']), fresh)
                report.append({'beat_id': b['id'], 'provider': provider, 'query': q, 'found': len(results), 'warnings': errors})
        items = list(by_id.values())
        selected = b.get('selected')
        items.sort(key=lambda c: (c['id'] != selected, not bool(c.get('trim'))))
        b['candidates'] = items[:20]
    project['search_report'] = report
    return project
