"""Derive publication state from the tracked catalog plus a reviewed public page manifest."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from travel_track_b.common import frontmatter, is_private, require, safe_path

from travel_track_b.release_exceptions import segmented_advisory

CATALOG = 'content-planning/04_CATALOG.json'
MANIFEST = 'content-planning/08_PUBLIC_RELEASES.json'


def check_squares_advisory(meta, body, lead):
    """Publish only the two routes that never link stations 4 and 5 together."""
    require('טרם אומת' in lead and 'בתחנה 4' in lead and 'לתחנה 5' in lead,
            'ROUTE-0021: missing warning or separate start and end')
    urls = re.findall(r'https://www\.google\.com/maps/dir/\?[^)\s]+', body)
    links = [parse_qs(urlsplit(url).query) for url in urls]
    segments = [
        ('41.9007623,12.4832284', '41.899469,12.4749724',
         '41.8999682,12.4791901|41.8990262,12.4771849'),
        ('41.9002877,12.4725037', '41.8932741,12.4732967',
         '41.8991124,12.47325|41.8953833,12.472213|41.8951577,12.4707785'),
    ]
    expected = [{'api': ['1'], 'travelmode': ['walking'], 'origin': [start],
                 'destination': [end], 'waypoints': [stops]} for start, end, stops in segments]
    require(links == expected and 'stroke-dasharray=' in body and 'access-notice' in meta.get('tags', []),
            'ROUTE-0021: unexpected navigation, map marking or access tag')


CITY_GUIDE_STOPS = (
    '01-Destination/west/Piazza-Santa-Maria-Trastevere',
    '01-Destination/west/Museo-di-Roma-Trastevere',
    '01-Destination/center/Piazza-Farnese',
    '01-Destination/center/Insula-San-Paolo-Regola',
    '01-Destination/jewish/Turtle-Fountain',
    '01-Destination/jewish/Portico-of-Octavia',
    '01-Destination/jewish/Jewish-Museum',
    '01-Destination/jewish/Theatre-of-Marcellus',
)


# Only these two coordinate-bounded walks are approved; neither spans an open access finding.
CITY_GUIDE_WALKING_URLS = (
    'https://www.google.com/maps/dir/?api=1&origin=41.8893961%2C12.4705225&destination=41.889965%2C12.46904&travelmode=walking',
    'https://www.google.com/maps/dir/?api=1&origin=41.8951577%2C12.4707785&destination=41.8920437%2C12.4783208&travelmode=walking&waypoints=41.8932741%2C12.4732967%7C41.8937885%2C12.4774487%7C41.8924874%2C12.4783429',
)

def check_city_guide(meta, body, lead):
    """Check the Vienna-style guide exception without implying route verification."""
    map_data = meta.get('route_map')
    require(isinstance(map_data, dict) and map_data.get('verified') is False
            and isinstance(map_data.get('stops'), list),
            'ROUTE-0010: city guide cannot enable automatic directions')
    segments = map_data.get('segments')
    require(isinstance(segments, list) and len(segments) == 8
            and all(isinstance(seg, dict) and isinstance(seg.get('points'), list)
                    and len(seg['points']) >= 2
                    and all(isinstance(pt, list) and len(pt) == 2
                            and type(pt[0]) in (int, float) and -90 <= pt[0] <= 90
                            and type(pt[1]) in (int, float) and -180 <= pt[1] <= 180
                            for pt in seg['points']) for seg in segments)
            and [i for i, seg in enumerate(segments) if seg.get('advisory') is True] == [0, 1, 2, 7],
            'ROUTE-0010: city guide trace must distinguish uncertain legs')
    require(segments[1]['points'][-1] == [41.891847, 12.470332]
            and segments[2]['points'][0] == [41.891953, 12.470319]
            and [41.891909, 12.470255] not in [point for seg in segments for point in seg['points']],
            'ROUTE-0010: city guide trace must leave a gap at the west crossing')
    stops = map_data['stops']
    require(all(isinstance(s, dict) and isinstance(s.get('label'), str) and s['label'].strip()
                and type(s.get('lat')) in (int, float) and -90 <= s['lat'] <= 90
                and type(s.get('lon')) in (int, float) and -180 <= s['lon'] <= 180 for s in stops)
            and tuple(s.get('page') for s in stops) == CITY_GUIDE_STOPS,
            'ROUTE-0010: city guide stop order or point metadata invalid')
    require('קו הליכה להמחשה' in lead and 'הרווח' in lead and 'פונטה סיסטו' in lead and 'אומדן לתכנון' in lead
            and 'access-notice' in meta.get('tags', []),
            'ROUTE-0010: city guide needs crossing warning and planning estimate')
    walking_links = re.findall(r'https://www\.google\.com/maps/dir/\?[^)\s]+', body)
    require(tuple(walking_links) == CITY_GUIDE_WALKING_URLS,
            'ROUTE-0010: city guide must use only the two approved walking links, not continuous directions')
    remaining_body = body
    for url in CITY_GUIDE_WALKING_URLS:
        remaining_body = remaining_body.replace(url, '', 1)
    require(not re.search(
        r'google\.[^/]+/maps/dir|google\.[^/]+/maps\?[^)\s]*dirflg|maps\.app\.goo\.gl'
        r'|<\s*(?:iframe|script)\b|data-segments', remaining_body, re.I),
        'ROUTE-0010: city guide cannot contain continuous directions or an embedded trace')



def check_vatican_city_guide(meta, body, lead):
    """ROUTE-0014 only: protect the reviewed advisory map and link allowlist."""
    map_data = meta.get('route_map')
    require(isinstance(map_data, dict) and map_data.get('verified') is False,
            'Vatican guide must not be verified navigation')
    digest = sha256(json.dumps(map_data, sort_keys=True, ensure_ascii=False,
                               separators=(',', ':')).encode()).hexdigest()
    require(digest == '9a5c300d72eac3e55bceb1e3afa26e8142dc84c5e1d46c86469e2ffeaa3b68c2', 'Vatican guide map changed; review advisory geometry')
    require(all(s in lead for s in ('קו הליכה להמחשה', 'הקו המקווקו', 'Piazza Pia', 'Viale Ceccarelli', 'לא הוראת ניווט'))
            and 'access-notice' in meta.get('tags', []), 'Vatican guide warning missing')
    require('אומדן לתכנון' in body, 'Vatican guide planning estimate missing')
    urls = re.findall(r'https://www\.google\.com/maps/dir/\?[^)\s]+', body)
    require(urls == ['https://www.google.com/maps/dir/?api=1&origin=41.9069852%2C12.4532292&destination=41.9021662%2C12.4570556&travelmode=walking&waypoints=41.9060949%2C12.4567652', 'https://www.google.com/maps/dir/?api=1&origin=41.9025126%2C12.4664098&destination=41.905182%2C12.4701636&travelmode=walking&waypoints=41.9028228%2C12.4681404'], 'Vatican guide navigation outside reviewed sections')
    remaining = body
    for url in urls:
        remaining = remaining.replace(url, '')
    require(not re.search(r'google\.[^\s/]+/maps|maps\.app\.goo\.gl|goo\.gl/maps|maps\.google\.|<iframe|<script|data-segments', remaining, re.I),
            'Vatican guide contains additional navigation')


def check_trevi_city_guide(meta, body, lead):
    """Protect the station-only visitor guide and its unresolved access findings."""
    data = meta.get('route_map')
    require(isinstance(data, dict) and data.get('verified') is False
            and data.get('segments') == [] and not meta.get('route_reviewed_walking_links'),
            'ROUTE-0022: station-only map required')
    expected = (
        ('01-Destination/center/Trevi-Fountain', 41.9007623, 12.4832284),
        ('01-Destination/ancient/Aqua-Virgo-Segment', 41.902655509, 12.483864534),
        ('01-Destination/north/Via-Vittorio-Veneto', 41.904238873, 12.488453115),
        ('01-Destination/center/Piazza-di-Spagna', 41.905864739, 12.482349550),
        ('01-Destination/center/Spanish-Steps', 41.9059366, 12.4823232),
        ('01-Destination/center/Spanish-Steps', 41.9063383, 12.4831018),
    )
    stops = data.get('stops')
    require(isinstance(stops, list) and all(isinstance(s, dict) and s.get('label') for s in stops)
            and tuple((s.get('page'), s.get('lat'), s.get('lon')) for s in stops) == expected,
            'ROUTE-0022: unexpected stop order or coordinates')
    require(all(s in lead for s in ('לא הוראת ניווט', 'נצארנו', 'סגור זמנית', 'התצפית מהרחוב אינה מובטחת'))
            and 'access-notice' in meta.get('tags', []), 'ROUTE-0022: missing access warning')
    require(not re.search(r'google\.[^\s/]+/maps|maps\.app\.goo\.gl|goo\.gl/maps|maps\.google\.|<iframe|<script|data-segments', body, re.I),
            'ROUTE-0022: navigation links not approved')



def check_caracalla_city_guide(meta, body, lead):
    """Require station-only map and exactly one separately reviewed walking link."""
    data = meta.get('route_map')
    require(isinstance(data, dict) and data.get('verified') is False
            and data.get('segments') == [] and not meta.get('route_reviewed_walking_links'),
            'ROUTE-0023: station-only map required')
    expected = (
        ('01-Destination/ancient/Circus-Maximus', 41.8879397, 12.4832728),
        ('01-Destination/ancient/Circus-Maximus', 41.8843258, 12.4886518),
        ('01-Destination/ancient/Baths-of-Caracalla', 41.8806379, 12.4923655),
    )
    stops = data.get('stops')
    require(isinstance(stops, list) and all(isinstance(s, dict) and s.get('label') for s in stops)
            and tuple((s.get('page'), s.get('lat'), s.get('lon')) for s in stops) == expected,
            'ROUTE-0023: unexpected stop order or coordinates')
    require(all(s in lead for s in ('לא הוראת ניווט', 'תחנות בלבד', 'טרם אומתו', 'ההרחבה'))
            and 'access-notice' in meta.get('tags', []), 'ROUTE-0023: missing access warning')
    approved = 'https://www.google.com/maps/dir/?api=1&origin=41.8843258%2C12.4886518&destination=41.8806379%2C12.4923655&travelmode=walking'
    walking_links = re.findall(r'https://www\.google\.com/maps/dir/\?[^)\s]+', body)
    require(walking_links == [approved], 'ROUTE-0023: navigation links not approved')
    body = body.replace(approved, '', 1)
    for url in (
        'https://www.google.com/maps/search/?api=1&query=41.8775933,12.4986702',
        'https://www.google.com/maps/search/?api=1&query=41.8774116,12.4988005',
    ):
        body = body.replace(url, '', 1)
    require(not re.search(r'google\.[^\s/]+/maps|maps\.app\.goo\.gl|goo\.gl/maps|maps\.google\.|<iframe|<script|data-segments', body, re.I),
            'ROUTE-0023: navigation links not approved')


def check_borghese_city_guide(meta, body, lead):
    """Keep the reconstructed gate gap out of the visitor guide trace."""
    data = meta.get('route_map')
    require(isinstance(data, dict) and data.get('verified') is False
            and not meta.get('route_reviewed_walking_links'),
            'ROUTE-0024: unverified map required')
    expected = (
        ('01-Destination/north/Villa-Borghese', 41.9144133, 12.4822837),
        ('01-Destination/north/Carlo-Bilotti', 41.9135016, 12.4836658),
        ('01-Destination/north/Pietro-Canonica', 41.9148855, 12.4868968),
        ('01-Destination/north/Borghese-Gallery', 41.9140384, 12.4920157),
        ('01-Destination/north/Museo-Zoologia', 41.9193739, 12.4886889),
    )
    stops = data.get('stops')
    require(isinstance(stops, list) and all(isinstance(s, dict) and s.get('label') for s in stops)
            and tuple((s.get('page'), s.get('lat'), s.get('lon')) for s in stops) == expected,
            'ROUTE-0024: unexpected stop order or coordinates')
    segments = data.get('segments')
    require(isinstance(segments, list) and len(segments) == 5
            and all(isinstance(s, dict) and s.get('advisory') is True
                    and isinstance(s.get('points'), list) and len(s['points']) >= 2
                    and all(isinstance(p, list) and len(p) == 2
                            and type(p[0]) in (int, float) and -90 <= p[0] <= 90
                            and type(p[1]) in (int, float) and -180 <= p[1] <= 180
                            for p in s['points']) for s in segments),
            'ROUTE-0024: advisory segments required')
    require(segments[1]['points'][-1] == [41.9130146, 12.4844653]
            and segments[2]['points'][0] == [41.9127276, 12.4849483]
            and [41.9128513, 12.4847395] not in [p for s in segments for p in s['points']],
            'ROUTE-0024: gate gap must remain open')
    require(all(s in lead for s in ('לא הוראת ניווט', 'רווח', 'פתיחת השער טרם אומתה'))
            and 'access-notice' in meta.get('tags', []), 'ROUTE-0024: missing access warning')
    for _, lat, lon in expected:
        body = body.replace(f'https://www.google.com/maps/search/?api=1&query={lat},{lon}', '', 1)
    require(not re.search(r'google\.[^\s/]+/maps|maps\.app\.goo\.gl|goo\.gl/maps|maps\.google\.|<iframe|<script|data-segments', body, re.I),
            'ROUTE-0024: navigation links not approved')


def check_testaccio_city_guide(meta, body, lead):
    """Pin the retained R05 geometry and allow only five coordinate location links."""
    data = meta.get('route_map')
    require(isinstance(data, dict) and data.get('verified') is False
            and not meta.get('route_reviewed_walking_links'),
            'ROUTE-0025: unverified map required')
    digest = sha256(json.dumps(data, sort_keys=True, ensure_ascii=False,
                               separators=(',', ':')).encode()).hexdigest()
    require(digest == '3e537ef22be10e85f5461fcfdf9497856d62c926934c2767e820122d4e705398',
            'ROUTE-0025: retained advisory geometry or gap changed')
    require(all(s in lead for s in ('לא הוראת ניווט', 'פערים', 'Via Romolo Gessi',
                                   'Via Marmorata', 'Via di Porta Lavernale', 'טרם אומתה'))
            and 'access-notice' in meta.get('tags', []),
            'ROUTE-0025: missing access warning')
    for stop in data['stops']:
        url = f"https://www.google.com/maps/search/?api=1&query={stop['lat']},{stop['lon']}"
        require(body.count(url) == 1, 'ROUTE-0025: missing or duplicate location link')
        body = body.replace(url, '', 1)
    require(not re.search(r'google\.[^\s/]+/maps|maps\.app\.goo\.gl|goo\.gl/maps|maps\.google\.|<iframe|<script|data-segments', body, re.I),
            'ROUTE-0025: navigation links not approved')


def public_catalog(root):
    """Return the effective catalog, or None on a checkout without a release manifest."""
    manifest_path = root / MANIFEST
    active = manifest_path.exists()
    if not active and not (root / CATALOG).is_file():
        return None
    data = (json.loads(manifest_path.read_text(encoding='utf-8'))
            if active else {'schema_version': 1, 'entries': []})
    require(isinstance(data, dict) and set(data) == {'schema_version', 'entries'}
            and type(data['schema_version']) is int and data['schema_version'] == 1
            and isinstance(data['entries'], list), 'invalid public release manifest')
    catalog = json.loads((root / CATALOG).read_text(encoding='utf-8'))
    known = {row['id']: row for row in catalog['entries']}
    seen = set()
    for row in data['entries']:
        require(isinstance(row, dict) and set(row) == {'id', 'sha256'}
                and isinstance(row['id'], str) and isinstance(row['sha256'], str)
                and bool(re.fullmatch(r'[0-9a-f]{64}', row['sha256'])), 'invalid public release row')
        eid = row['id']
        require(eid in known and eid not in seen, f'unknown or duplicate public release ID: {eid}')
        seen.add(eid)
        entry = known[eid]
        advisory = segmented_advisory(entry)
        baseline = (entry['kind'] in ('place', 'topic', 'person', 'species')
                    and entry['implementation_status'] == 'stub')
        require((baseline or advisory) and entry['publication_status'] == 'draft',
                f'{eid}: not a supported baseline stub or named advisory release')
        path = safe_path(root, entry['path'])
        text = path.read_text(encoding='utf-8')
        require(sha256(text.encode()).hexdigest() == row['sha256'], f'{eid}: public page hash differs')
        meta, body_start = frontmatter(text)
        body = "\n".join(text.splitlines()[body_start:])
        require(meta.get('entry_id') == eid and meta.get('type') == entry['kind']
                and meta.get('workflow_status') == 'implemented' and meta.get('draft') is False
                and meta.get('content_status') == 'reviewed' and not is_private(entry['path'], meta)
                and bool(re.search(r'^## מקורות\s*$', body, re.M))
                and '<!-- workflow: generated stub' not in body,
                f'{eid}: invalid public page metadata or body')
        if advisory:
            lead, marker, _ = body.partition('## תוואי וניווט')
            require(meta.get('route_access_notice') == advisory and marker
                    and lead.lstrip().startswith('> **הערה למטיילים'),
                    f'{eid}: missing access notice before map and navigation')
            if advisory == 'metro-c':
                require('המעקף טרם אומת' in lead and 'התחילו בתחנה 3' in lead,
                        f'{eid}: missing access notice before map and navigation')
            elif advisory == 'city-guide':
                check_city_guide(meta, body, lead)
            elif advisory == 'vatican-city-guide':
                check_vatican_city_guide(meta, body, lead)
            elif advisory == 'trevi-city-guide':
                check_trevi_city_guide(meta, body, lead)
            elif advisory == 'caracalla-city-guide':
                check_caracalla_city_guide(meta, body, lead)
            elif advisory == 'borghese-city-guide':
                check_borghese_city_guide(meta, body, lead)
            elif advisory == 'testaccio-city-guide':
                check_testaccio_city_guide(meta, body, lead)
            else:
                check_squares_advisory(meta, body, lead)
        else:
            entry['gaps'] = []
        entry.update(publication_status='published', implementation_status='implemented',
                     research_status='reviewed')
    for eid, entry in known.items():
        if entry['publication_status'] != 'draft':
            continue
        path = safe_path(root, entry['path'])
        if path.is_file():
            meta, _ = frontmatter(path.read_text(encoding='utf-8'))
            require(meta.get('draft') is True, f'{eid}: a draft was not approved for publication')
    return catalog if active else None


@contextmanager
def effective_catalog_path(root, fallback):
    """Give the existing CLI a temporary materialized catalog; never put it in Git."""
    state = public_catalog(root)
    if state is None:
        yield fallback
        return
    cache = root / '.work'
    cache.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix='effective-release-', dir=cache) as directory:
        path = Path(directory) / 'catalog.json'
        path.write_text(json.dumps(state, ensure_ascii=False) + '\n', encoding='utf-8')
        yield path.relative_to(root).as_posix()
