"""Reviewed source-page patterns for manual video records; never a network allowlist."""
import re
from urllib.parse import urlsplit

PATTERNS = {
    'stock.adobe.com': r'^/(?:[a-z]{2}/)?video/[^/]+/\d+/?$',
    'www.pond5.com': r'^/(?:stock-footage|[a-z]{2}/stock-footage)/item/\d+[^/]*',
    'motionarray.com': r'^/stock-video/(?!free/?$)[^/]+-\d+/?$',
    'cutestockfootage.com': r'^/(?!all-videos|terms-and-conditions|category|tag|page|frequently-asked-questions)[a-z0-9-]+/?$',
    'www.rawpixel.com': r'^/video/\d+/[^/]+/?$',
    'openbeelden.nl': r'^/media/\d+/[^/]+/?$',
    'www.openbeelden.nl': r'^/media/\d+/[^/]+/?$',
    'www.genome.gov': r'^/27555967/laboratory-broll-from-nhgri/?$',
    'www.cdc.gov': r'^/media/media/b-roll/[^/]+\.html$',
    'www.samhsa.gov': r'^/mental-health/988/newsroom/b-roll-videos/?$',
    'www.nist.gov': r'^/video/[^/]+/?$',
    'www.usfa.fema.gov': r'^/gallery/[^/]+/b-roll/(?:[^/]+/)?$',
    'www.flickr.com': r'^/photos/usdagov/\d+/?$',
    'catalog.archives.gov': r'^/id/\d+/?$',
    'www.esa.int': r'^/ESA_Multimedia/Videos/\d{4}/\d{2}/[^/]+/?$',
}


def supports(url):
    p = urlsplit(url)
    return bool(p.hostname in PATTERNS and re.fullmatch(PATTERNS[p.hostname], p.path))
