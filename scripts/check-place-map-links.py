"""Check every configured place and its Google Maps links in a built Quartz site."""

import argparse
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'quartz-overrides/quartz/components/placeMapLocations.json'


class MapGroups(HTMLParser):
    def __init__(self):
        super().__init__()
        self.groups = []
        self.depth = 0

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == 'div':
            if 'place-map-links' in attrs.get('class', '').split():
                self.groups.append([attrs, []])
                self.depth = 1
            elif self.depth:
                self.depth += 1
        elif tag == 'a' and self.depth:
            self.groups[-1][1].append(attrs.get('href', ''))

    def handle_endtag(self, tag):
        if tag == 'div' and self.depth:
            self.depth -= 1


def require(condition, problem):
    if not condition:
        raise SystemExit(problem)


def unique_keys(pairs):
    values = dict(pairs)
    require(len(values) == len(pairs), 'Duplicate JSON key in place map configuration')
    return values


def validate_point(point):
    lat, lon = point['lat'], point['lon']
    require(type(lat) in (int, float) and -90 <= lat <= 90,
            f'Invalid latitude in {point}')
    require(type(lon) in (int, float) and -180 <= lon <= 180,
            f'Invalid longitude in {point}')
    require(point.get('source'), f'Missing coordinate source in {point}')


def verify_url(href, action, expected, path):
    parsed = urlsplit(href)
    require((parsed.scheme, parsed.netloc, parsed.path, parsed.fragment)
            == ('https', 'www.google.com', f'/maps/{action}/', ''),
            f'{path}: unexpected destination URL {href}')
    params = parse_qs(parsed.query, strict_parsing=True)
    coordinate_param = 'query' if action == 'search' else 'destination'
    actual = params.pop(coordinate_param, [])
    point = expected.pop(coordinate_param)
    require(len(actual) == 1 and len(actual[0].split(',')) == 2
            and tuple(map(float, actual[0].split(','))) == (point['lat'], point['lon'])
            and params == {name: [value] for name, value in expected.items()},
            f'{path}: incorrect Google Maps URL parameters in {href}')


def check(public, expected_count):
    places = json.loads(CONFIG.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    require(places and (expected_count is None or len(places) == expected_count),
            f'Unexpected number of configured places: {len(places)}')
    require(public.is_dir(), f'Build Quartz first. Missing directory: {public}')

    expected = {}
    for path, place in places.items():
        note = PurePosixPath(path)
        require(note.parts[0] in {'01-Destination', '02-Day-Trips'}
                and note.suffix == '.md' and '..' not in note.parts
                and (ROOT / path).is_file(), f'Invalid source page: {path}')
        output_key = note.with_suffix('.html').as_posix().casefold()
        require(output_key not in expected, f'Duplicate output for {path}')
        validate_point(place['location'])
        if 'navigation' in place:
            validate_point(place['navigation'])
            require(place['navigation']['kind'] in {'entrance', 'approach'},
                    f'{path}: invalid walking point type')
        expected[output_key] = place

    found = Counter()
    for page in public.rglob('*.html'):
        html = page.read_text(encoding='utf-8')
        if 'class="place-map-links"' not in html:
            continue
        path = page.relative_to(public).as_posix()
        key = path.casefold()
        require(key in expected, f'Map links on unconfigured page {path}')
        found[key] += 1
        parser = MapGroups()
        parser.feed(html)
        require(len(parser.groups) == 1, f'{path}: expected a single map link group')
        attrs, links = parser.groups[0]
        require(attrs.get('dir') == 'rtl' and len(links) == 2,
                f'{path}: expected a right-to-left group with two links')
        place = expected[key]
        verify_url(links[0], 'search', {'api': '1', 'query': place['location']}, path)
        verify_url(links[1], 'dir', {'api': '1', 'destination': place.get('navigation', place['location']),
                                    'travelmode': 'walking', 'dir_action': 'navigate'}, path)

    missing = expected.keys() - found.keys()
    duplicates = sorted(path for path, count in found.items() if count != 1)
    require(not missing and not duplicates,
            f'Missing published map links: {sorted(missing)}\nDuplicate publications: {duplicates}')
    print(f'Checked {len(found)} published pages and {2 * len(found)} Google Maps links.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--public', type=Path, default=ROOT / '.quartz-runtime/public')
    cli.add_argument('--expected-count', type=int)
    args = cli.parse_args()
    check(args.public, args.expected_count)
