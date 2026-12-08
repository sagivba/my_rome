from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'workflow/SCRIPTS'))
sys.path.insert(0, str(ROOT / 'scripts'))
from release_catalog import (CATALOG, MANIFEST, effective_catalog_path, public_catalog,
                             check_city_guide, CITY_GUIDE_STOPS, CITY_GUIDE_WALKING_URLS)
from travel_track_b.common import Invalid, frontmatter


class ReleaseCatalogTests(unittest.TestCase):
    @contextmanager
    def fixture(self):
        text = ('---\nentry_id: PLACE-0001\ntype: place\nworkflow_status: implemented\n'
                'content_status: reviewed\ndraft: false\n---\n\nTest note\n\n## מקורות\n')
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            catalog = root / CATALOG
            catalog.parent.mkdir()
            catalog.write_text(json.dumps({'entries': [
                {'id': 'PLACE-0001', 'kind': 'place', 'path': 'one.md',
                 'publication_status': 'draft', 'implementation_status': 'stub'},
                {'id': 'PLACE-0002', 'kind': 'place', 'path': 'two.md',
                 'publication_status': 'draft', 'implementation_status': 'stub'},
            ]}))
            (root/'one.md').write_text(text, encoding='utf-8')
            (root/'two.md').write_text('---\ndraft: true\n---\n', encoding='utf-8')
            row = {'id': 'PLACE-0001', 'sha256': sha256(text.encode()).hexdigest()}
            manifest = root / MANIFEST
            manifest.write_text(json.dumps({'schema_version': 1, 'entries': [row]}))
            yield root, catalog, manifest, row

    def test_immutable_baseline_and_cleanup(self):
        with self.fixture() as (root, catalog, _, _):
            content = catalog.read_bytes()
            with effective_catalog_path(root, CATALOG) as effective:
                path = root / effective
                rows = json.loads(path.read_text())['entries']
                self.assertEqual([r['publication_status'] for r in rows], ['published', 'draft'])
            self.assertFalse(path.exists())
            self.assertEqual(content, catalog.read_bytes())

    def test_city_guide_does_not_offer_continuous_navigation(self):
        lead = '> **הערה למטיילים: קו הליכה להמחשה** הרווח בפונטה סיסטו. אומדן לתכנון.'
        trace = [{'points': [[41.9, 12.47], [41.91, 12.48]], 'advisory': i in (0, 1, 2, 7)}
                 for i in range(8)]
        trace[1]['points'][-1] = [41.891847, 12.470332]
        trace[2]['points'][0] = [41.891953, 12.470319]
        meta = {'route_map': {'verified': False, 'segments': trace,
                              'stops': [{'page': p, 'label': p, 'lat': 41.9, 'lon': 12.47}
                                        for p in CITY_GUIDE_STOPS]},
                'tags': ['access-notice']}
        body = lead + '\n' + '\n'.join(f'[walking]({url})' for url in CITY_GUIDE_WALKING_URLS)
        check_city_guide(meta, body, lead)
        for invalid_body in (
            body + ' [directions](https://www.google.com/maps/dir/?api=1)',
            body + ' [short](https://maps.app.goo.gl/example)',
            body.replace('41.889965%2C12.46904', '41.8951577%2C12.4707785', 1),
            body.replace('travelmode=walking', 'travelmode=driving', 1),
        ):
            with self.subTest(body=invalid_body), self.assertRaisesRegex(Invalid, 'continuous directions'):
                check_city_guide(meta, invalid_body, lead)
        meta['route_map']['segments'] = [{'points': [[41.9, 12.47], [41.91, 12.48]]}]
        with self.assertRaisesRegex(Invalid, 'distinguish uncertain legs'):
            check_city_guide(meta, body, lead)
        meta['route_map']['segments'] = trace
        trace[1]['points'][-1] = [41.891909, 12.470255]
        with self.assertRaisesRegex(Invalid, 'gap at the west crossing'):
            check_city_guide(meta, body, lead)
        trace[1]['points'][-1] = [41.891847, 12.470332]
        meta['route_map']['stops'].reverse()
        with self.assertRaisesRegex(Invalid, 'stop order'):
            check_city_guide(meta, body, lead)

    def test_reviewed_species_is_published(self):
        with self.fixture() as (root, catalog, manifest, _):
            data = json.loads(catalog.read_text())
            entry = data['entries'][0]
            entry.update(id='NATURE-0001', kind='species')
            catalog.write_text(json.dumps(data))
            note = root/'one.md'
            text = note.read_text(encoding='utf-8').replace('PLACE-0001', 'NATURE-0001').replace(
                'type: place', 'type: species')
            note.write_text(text, encoding='utf-8')
            manifest.write_text(json.dumps({'schema_version': 1, 'entries': [
                {'id': 'NATURE-0001', 'sha256': sha256(text.encode()).hexdigest()},
            ]}))
            published = public_catalog(root)['entries'][0]
            self.assertEqual(published['id'], 'NATURE-0001')
            self.assertEqual(published['publication_status'], 'published')

    def test_named_advisory_preserves_r2_and_access_gap_and_requires_warning(self):
        with self.fixture() as (root, catalog, manifest, _):
            data = json.loads(catalog.read_text())
            entry = data['entries'][0]
            relative = '80-Routes/routes/Imperial-Rome.md'
            entry.update(id='ROUTE-0009', kind='route', maturity='R2',
                         implementation_status='implemented', path=relative,
                         gaps=['Q4 ACCESS-01: not verified'])
            note = root / relative
            note.parent.mkdir(parents=True)
            text = ('---\nentry_id: ROUTE-0009\ntype: route\nroute_access_notice: metro-c\n'
                    'workflow_status: implemented\ncontent_status: reviewed\ndraft: false\n---\n\n'
                    '> **הערה למטיילים** המעקף טרם אומת. התחילו בתחנה 3.\n\n'
                    '## תוואי וניווט\n\n## מקורות\n')

            def save():
                catalog.write_text(json.dumps(data))
                note.write_text(text, encoding='utf-8')
                manifest.write_text(json.dumps({'schema_version': 1, 'entries': [
                    {'id': entry['id'], 'sha256': sha256(text.encode()).hexdigest()},
                ]}))

            save()
            out = public_catalog(root)['entries'][0]
            self.assertEqual(out['publication_status'], 'published')
            self.assertEqual(out['maturity'], 'R2')
            self.assertEqual(out['gaps'], entry['gaps'])
            text = text.replace('המעקף טרם אומת', 'מעקף')
            save()
            with self.assertRaisesRegex(Invalid, 'missing access notice'):
                public_catalog(root)
            entry['id'] = 'ROUTE-9999'
            save()
            with self.assertRaisesRegex(Invalid, 'not a supported'):
                public_catalog(root)

    def test_squares_exception_rejects_navigation_over_open_gap(self):
        with self.fixture() as (root, catalog, manifest, _):
            path = '80-Routes/routes/Central-Rome-Squares.md'
            entry = dict(id='ROUTE-0021', kind='route', path=path, implementation_status='implemented',
                         publication_status='draft', maturity='R2', gaps=['Corso del Rinascimento unverified'])
            catalog.write_text(json.dumps({'entries': [entry]}))
            note = root / path
            note.parent.mkdir(parents=True)
            text = (ROOT / path).read_text(encoding='utf-8')

            def save(value):
                note.write_text(value, encoding='utf-8')
                manifest.write_text(json.dumps({'schema_version': 1, 'entries': [
                    {'id': entry['id'], 'sha256': sha256(value.encode()).hexdigest()},
                ]}))

            save(text)
            out = public_catalog(root)['entries'][0]
            self.assertEqual(out['publication_status'], 'published')
            self.assertEqual(out['maturity'], 'R2')
            self.assertEqual(out['gaps'], entry['gaps'])
            save(text.replace('origin=41.9002877%2C12.4725037',
                              'origin=41.899469%2C12.4749724'))
            with self.assertRaisesRegex(Invalid, 'unexpected navigation'):
                public_catalog(root)
            save(text.replace('טרם אומת', 'פתוח'))
            with self.assertRaisesRegex(Invalid, 'missing warning'):
                public_catalog(root)

    def test_trevi_guide_station_only_exception(self):
        with self.fixture() as (root, catalog, manifest, _):
            path = '80-Routes/routes/Trevi-Spanish-Steps.md'
            entry = dict(id='ROUTE-0022', kind='route', path=path,
                         implementation_status='implemented', publication_status='draft',
                         maturity='R1', gaps=['Q4 NAZARENO: unverified'])
            catalog.write_text(json.dumps({'entries': [entry]}))
            note = root / path
            note.parent.mkdir(parents=True)
            text = (ROOT / path).read_text(encoding='utf-8')

            def save(value):
                note.write_text(value, encoding='utf-8')
                manifest.write_text(json.dumps({'schema_version': 1, 'entries': [
                    {'id': entry['id'], 'sha256': sha256(value.encode()).hexdigest()},
                ]}))

            save(text)
            out = public_catalog(root)['entries'][0]
            self.assertEqual(out['publication_status'], 'published')
            self.assertEqual(out['maturity'], 'R1')
            self.assertEqual(out['gaps'], entry['gaps'])
            save(text.replace('verified: false', 'verified: true'))
            with self.assertRaisesRegex(Invalid, 'station-only'):
                public_catalog(root)
            save(text + '\n[walking](https://www.google.com/maps/dir/?api=1)\n')
            with self.assertRaisesRegex(Invalid, 'navigation links not approved'):
                public_catalog(root)

    def test_caracalla_guide_station_only_exception(self):
        with self.fixture() as (root, catalog, manifest, _):
            path = '80-Routes/routes/Circus-Maximus-Caracalla.md'
            entry = dict(id='ROUTE-0023', kind='route', path=path,
                         implementation_status='implemented', publication_status='draft',
                         maturity='R1', gaps=['Q4 CARACALLA: unverified'])
            catalog.write_text(json.dumps({'entries': [entry]}))
            note = root / path
            note.parent.mkdir(parents=True)
            text = (ROOT / path).read_text(encoding='utf-8')

            def save(value):
                note.write_text(value, encoding='utf-8')
                manifest.write_text(json.dumps({'schema_version': 1, 'entries': [
                    {'id': entry['id'], 'sha256': sha256(value.encode()).hexdigest()},
                ]}))

            save(text)
            out = public_catalog(root)['entries'][0]
            self.assertEqual(out['publication_status'], 'published')
            self.assertEqual(out['maturity'], 'R1')
            self.assertEqual(out['gaps'], entry['gaps'])
            save(text.replace('verified: false', 'verified: true'))
            with self.assertRaisesRegex(Invalid, 'station-only'):
                public_catalog(root)
            approved = 'https://www.google.com/maps/dir/?api=1&origin=41.8843258%2C12.4886518&destination=41.8806379%2C12.4923655&travelmode=walking'
            save(text.replace(approved, ''))
            with self.assertRaisesRegex(Invalid, 'navigation links not approved'):
                public_catalog(root)
            save(text.replace('41.8806379', '41.8812817', 1))
            with self.assertRaisesRegex(Invalid, 'unexpected stop order'):
                public_catalog(root)
            save(text + '\n[walking](https://www.google.com/maps/dir/?api=1)\n')
            with self.assertRaisesRegex(Invalid, 'navigation links not approved'):
                public_catalog(root)

    def test_borghese_guide_advisory_exception(self):
        with self.fixture() as (root, catalog, manifest, _):
            path = '80-Routes/routes/Villa-Borghese-Art-and-Nature.md'
            entry = dict(id='ROUTE-0024', kind='route', path=path,
                         implementation_status='implemented', publication_status='draft',
                         maturity='R1', gaps=['Q4 ARANCIERA: unverified'])
            catalog.write_text(json.dumps({'entries': [entry]}))
            note = root / path
            note.parent.mkdir(parents=True)
            text = (ROOT / path).read_text(encoding='utf-8')

            def save(value):
                note.write_text(value, encoding='utf-8')
                manifest.write_text(json.dumps({'schema_version': 1, 'entries': [
                    {'id': entry['id'], 'sha256': sha256(value.encode()).hexdigest()},
                ]}))

            save(text)
            out = public_catalog(root)['entries'][0]
            self.assertEqual(out['publication_status'], 'published')
            self.assertEqual(out['maturity'], 'R1')
            self.assertEqual(out['gaps'], entry['gaps'])
            save(text.replace('verified: false', 'verified: true'))
            with self.assertRaisesRegex(Invalid, 'unverified map'):
                public_catalog(root)
            save(text.replace('41.9130146', '41.9130147'))
            with self.assertRaisesRegex(Invalid, 'gate gap'):
                public_catalog(root)
            save(text + '\n[walking](https://www.google.com/maps/dir/?api=1)\n')
            with self.assertRaisesRegex(Invalid, 'navigation links not approved'):
                public_catalog(root)

    def test_testaccio_guide_advisory_exception(self):
        with self.fixture() as (root, catalog, manifest, _):
            path = '80-Routes/routes/Testaccio-Aventine.md'
            entry = dict(id='ROUTE-0025', kind='route', path=path,
                         implementation_status='implemented', publication_status='draft',
                         maturity='R1', gaps=['Q4 TESTACCIO: unresolved crossing and climb'])
            catalog.write_text(json.dumps({'entries': [entry]}))
            note = root / path
            note.parent.mkdir(parents=True)
            text = (ROOT / path).read_text(encoding='utf-8')

            def save(value):
                note.write_text(value, encoding='utf-8')
                manifest.write_text(json.dumps({'schema_version': 1, 'entries': [
                    {'id': entry['id'], 'sha256': sha256(value.encode()).hexdigest()},
                ]}))

            save(text)
            out = public_catalog(root)['entries'][0]
            self.assertEqual(out['publication_status'], 'published')
            self.assertEqual(out['maturity'], 'R1')
            self.assertEqual(out['gaps'], entry['gaps'])
            save(text.replace('verified: false', 'verified: true'))
            with self.assertRaisesRegex(Invalid, 'unverified map'):
                public_catalog(root)
            save(text.replace('41.8807953', '41.8807954', 1))
            with self.assertRaisesRegex(Invalid, 'geometry or gap changed'):
                public_catalog(root)
            save(text.replace('https://www.google.com/maps/search/?api=1&query=41.8812999,12.4737316', ''))
            with self.assertRaisesRegex(Invalid, 'missing or duplicate location link'):
                public_catalog(root)
            save(text + '\n[walking](https://www.google.com/maps/dir/?api=1)\n')
            with self.assertRaisesRegex(Invalid, 'navigation links not approved'):
                public_catalog(root)

    def test_testaccio_trace_matches_evidence_with_explicit_gaps(self):
        path = ROOT / '80-Routes/routes/Testaccio-Aventine.md'
        meta, _ = frontmatter(path.read_text(encoding='utf-8'))
        source = ROOT / 'content-planning/evidence/route-0025/alternative_a_geometry.json'
        evidence = json.loads(source.read_text(encoding='utf-8'))
        data = meta['route_map']
        self.assertEqual([stop['page'].rsplit('/', 1)[-1] for stop in data['stops']],
                         ['Pyramid-of-Cestius', 'Monte-Testaccio', 'Emporium',
                          'Santa-Sabina', 'Orange-Garden'])
        self.assertEqual([data['stops'][2][k] for k in ('lat', 'lon')], evidence['stop'])
        self.assertEqual(len(data['segments']), 7)
        self.assertTrue(all(segment['advisory'] for segment in data['segments']))
        edges = [(tuple(x), tuple(y)) for segment in data['segments'][1:-1]
                 for x, y in zip(segment['points'], segment['points'][1:])]
        expected = [(tuple(x), tuple(y)) for leg in evidence['changed_legs']
                    for x, y, way in zip(leg['points_lat_lon'], leg['points_lat_lon'][1:], leg['ways'])
                    if way not in {'894251602', '973348307', '106205318'}]
        self.assertEqual(edges, expected)
        distance = sum(evidence['unchanged_legs_m']) + sum(
            leg['distance_m'] for leg in evidence['changed_legs'])
        self.assertAlmostEqual(distance, evidence['total_m'])
        self.assertEqual(f'{distance / 1000:.2f}', '3.01')

    def test_missing_manifest_rejects_public_stub(self):
        with self.fixture() as (root, _, manifest, _):
            manifest.unlink()
            with self.assertRaisesRegex(Invalid, 'not approved'):
                public_catalog(root)

    def test_modified_note_rejected(self):
        with self.fixture() as (root, _, _, _):
            with (root / 'one.md').open('a', encoding='utf-8') as f:
                f.write('changed')
            with self.assertRaisesRegex(Invalid, 'hash differs'):
                public_catalog(root)

    def test_duplicate_ids_rejected(self):
        with self.fixture() as (root, _, manifest, row):
            manifest.write_text(json.dumps({'schema_version': 1, 'entries': [row, row]}))
            with self.assertRaisesRegex(Invalid, 'duplicate'):
                public_catalog(root)

    def test_unlisted_entry_rejected(self):
        with self.fixture() as (root, _, _, _):
            (root/'two.md').write_text('---\ndraft: false\n---\n')
            with self.assertRaisesRegex(Invalid, 'PLACE-0002'):
                public_catalog(root)
