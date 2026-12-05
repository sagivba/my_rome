"""Regression tests for the narrowly scoped Vatican guide release."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'workflow' / 'SCRIPTS')]
from release_catalog import check_vatican_city_guide, public_catalog
from travel_track_b.common import frontmatter
from travel_track_b.release_exceptions import segmented_advisory


class VaticanGuideTest(unittest.TestCase):
    def setUp(self):
        text = (ROOT / '80-Routes/routes/Vatican-Castel-Sant-Angelo.md').read_text(encoding='utf-8')
        self.meta, start = frontmatter(text)
        self.body = '\n'.join(text.splitlines()[start:])
        self.lead = self.body.partition('## תוואי וניווט')[0]

    def test_release_and_dependencies(self):
        check_vatican_city_guide(self.meta, self.body, self.lead)
        rows = {e['id']: e for e in public_catalog(ROOT)['entries']}
        route = rows['ROUTE-0014']
        self.assertEqual(route['publication_status'], 'published')
        self.assertEqual(route['maturity'], 'R2')
        self.assertTrue(route['gaps'])
        for eid in ('PLACE-0031', 'PLACE-0030', 'PLACE-0032', 'PLACE-1117'):
            self.assertEqual(rows[eid]['publication_status'], 'published')
        self.assertEqual(segmented_advisory(route), 'vatican-city-guide')
        self.assertIsNone(segmented_advisory(dict(route, id='ROUTE-9999')))
        self.assertEqual(segmented_advisory(rows['ROUTE-0010']), 'city-guide')

    def test_reject_map_mutations(self):
        for change in ('verified', 'gap', 'order', 'advisory', 'geometry'):
            meta = copy.deepcopy(self.meta)
            m = meta['route_map']
            if change == 'verified':
                m['verified'] = True
            elif change == 'gap':
                m['segments'][2]['points'].pop()
            elif change == 'order':
                m['stops'].reverse()
            elif change == 'advisory':
                m['segments'][2]['advisory'] = False
            else:
                m['segments'][2]['points'][1][0] += 0.001
            with self.subTest(change=change), self.assertRaises(ValueError):
                check_vatican_city_guide(meta, self.body, self.lead)

    def test_reject_added_navigation_and_missing_warning(self):
        with self.assertRaises(ValueError):
            check_vatican_city_guide(self.meta, self.body + '\nhttps://maps.app.goo.gl/unreviewed', self.lead)
        with self.assertRaises(ValueError):
            check_vatican_city_guide(self.meta, self.body, '')
