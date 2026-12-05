"""Prepare reviewed walking buttons in generated Quartz content, never in the source vault."""
import html
import json
import re
from urllib.parse import parse_qs, urlsplit

FIELD = 'route_reviewed_walking_links'
LINK = re.compile(r'^(\s*[-*]\s+)\[([^\]\n]+)\]\((https://www\.google\.com/maps/dir/\?[^)\s]+)\)\s*$')
HEADING = re.compile(r'^#{1,2}\s+(.+?)\s*$')
COORDINATE = re.compile(r'-?\d+(?:\.\d+)?,-?\d+(?:\.\d+)?')


def coordinate(value):
    if not COORDINATE.fullmatch(value):
        return False
    lat, lon = map(float, value.split(','))
    return abs(lat) <= 90 and abs(lon) <= 180


def is_walking_url(href):
    if not href.startswith('https://www.google.com/maps/dir/?'):
        return False
    try:
        url = urlsplit(href)
        params = parse_qs(url.query, keep_blank_values=True, strict_parsing=True)
        if (url.scheme != 'https' or url.netloc != 'www.google.com'
                or url.path != '/maps/dir/' or url.fragment
                or set(params) - {'api', 'origin', 'destination', 'travelmode', 'waypoints'}
                or any(len(v) != 1 for v in params.values())
                or params.get('api') != ['1'] or params.get('travelmode') != ['walking']
                or not coordinate(params.get('origin', [''])[0])
                or not coordinate(params.get('destination', [''])[0])):
            return False
        points = params.get('waypoints', [''])[0].split('|')
        return 'waypoints' not in params or (len(points) <= 3 and all(map(coordinate, points)))
    except ValueError:
        return False


def prepare_route_content(text, meta, body_start):
    """Derive presentation from reviewed source links; never generate a new direction."""
    if meta.get('type') != 'route':
        return None
    route_map = meta.get('route_map') or {}
    if not isinstance(route_map, dict):
        return None
    advisory = (meta.get('route_access_notice') or route_map.get('notice')
                or route_map.get('verified') is False
                or any(isinstance(s, dict) and s.get('advisory')
                       for s in (route_map.get('segments') or [])))
    if not advisory:
        return None
    if FIELD in meta:
        raise ValueError(f'{FIELD} is reserved for generated content')
    lines = text.splitlines(keepends=True)
    links, seen, edits = [], set(), {}
    in_navigation = False
    for i in range(body_start, len(lines)):
        line = lines[i].rstrip('\r\n')
        heading = HEADING.fullmatch(line)
        if heading:
            in_navigation = line.startswith('## ') and heading[1] == 'תוואי וניווט'
            continue
        match = LINK.fullmatch(line) if in_navigation else None
        if not match:
            continue
        prefix, label, href = match.groups()
        if not is_walking_url(href) or href in seen:
            continue
        seen.add(href)
        links.append({'label': label, 'url': href})
        edits[i] = (prefix + '<a class="route-map__button" href="'
                    + html.escape(href, quote=True)
                    + '" target="_blank" rel="noopener">'
                    + html.escape(label) + '</a>\n')
    if route_map.get('stops'):
        # Insert only generated metadata; preserve original route_map geometry and source URLs.
        if body_start < 2:
            raise ValueError('route map requires frontmatter')
        lines.insert(body_start - 1, FIELD + ': ' + json.dumps(links, ensure_ascii=False) + '\n')
    else:
        # Legacy maps are already embedded above their Markdown links. Style those links in place.
        for i, replacement in edits.items():
            lines[i] = replacement
    return ''.join(lines)
