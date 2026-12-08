"""Check that rendered route maps have matching Google Maps location links."""
from collections import Counter
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
import json
from urllib.parse import parse_qs, urlsplit


def location_point(href):
    url = urlsplit(href)
    if (url.scheme != 'https' or url.netloc not in {'www.google.com', 'google.com'}
            or url.path.rstrip('/') != '/maps/search'):
        return None
    params = parse_qs(url.query, keep_blank_values=True)
    queries = params.get('query', [])
    if params.get('api') != ['1'] or len(queries) != 1:
        return None
    try:
        lat, lon = map(Decimal, queries[0].split(','))
    except (InvalidOperation, ValueError):
        return None
    if not lat.is_finite() or not lon.is_finite():
        return None
    return lat, lon


class RouteLocations(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stops = []
        self.links = Counter()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'route-map__canvas' in (attrs.get('class') or '').split():
            stops = json.loads(attrs.get('data-stops') or 'null', parse_float=Decimal)
            if not isinstance(stops, list) or not stops:
                raise ValueError('map canvas has no station data')
            self.stops.extend(stops)
        if tag == 'a':
            point = location_point(attrs.get('href') or '')
            prefix = 'מיקום ב-Google Maps: '
            for annotation in (attrs.get('aria-label'), attrs.get('title')):
                if point is not None and annotation and annotation.startswith(prefix):
                    self.links[annotation.removeprefix(prefix), *point] += 1
                    break


def check_route_locations(output):
    """Check every map in the HTML that is eligible to be published."""
    checked = 0
    failures = []
    for path in sorted(output.rglob('*.html')):
        page = RouteLocations()
        try:
            page.feed(path.read_text(encoding='utf-8'))
            page.close()
            for stop in page.stops:
                label = stop['label']
                lat, lon = stop['lat'], stop['lon']
                if (type(lat) not in (int, Decimal) or type(lon) not in (int, Decimal)
                        or not -90 <= lat <= 90 or not -180 <= lon <= 180):
                    raise ValueError(f'{label}: invalid station coordinates')
                key = (label, lat, lon)
                if page.links[key] == 0:
                    failures.append(f'{path.relative_to(output)}: {label} ({lat}, {lon})')
                else:
                    page.links[key] -= 1
                checked += 1
        except (KeyError, TypeError, ValueError, InvalidOperation) as error:
            raise ValueError(f'{path.relative_to(output)}: {error}') from error
    if failures:
        raise ValueError('Missing matching Google Maps location links:\n' + '\n'.join(failures))
    print(f'Google Maps location links checked: {checked} stations')
    return checked
