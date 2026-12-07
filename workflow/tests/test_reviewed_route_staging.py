import json
from pathlib import Path
import re
import sys
import unittest
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'workflow/SCRIPTS')]
from reviewed_route_links import FIELD, prepare_route_content, is_walking_url
from travel_track_b.common import frontmatter


class Buttons(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a' and attrs.get('class') == 'route-map__button':
            self.urls.append(attrs['href'])


class ReviewedRouteStagingTests(unittest.TestCase):
    def test_four_actual_routes(self):
        for slug in ('Imperial-Rome', 'Central-Rome-Squares', 'Trastevere-Jewish-Quarter',
                     'Vatican-Castel-Sant-Angelo'):
            with self.subTest(slug=slug):
                text = (ROOT / '80-Routes/routes' / (slug + '.md')).read_text(encoding='utf-8')
                meta, start = frontmatter(text)
                staged = prepare_route_content(text, meta, start)
                self.assertIsNotNone(staged)
                expected = re.findall(r'https://www\.google\.com/maps/dir/\?[^)\s]+', text)
                self.assertEqual(len(expected), 2)
                new_meta, new_start = frontmatter(staged)
                if meta.get('route_map'):
                    self.assertEqual(new_meta['route_map'], meta['route_map'])
                    self.assertEqual([link['url'] for link in new_meta[FIELD]], expected)
                    self.assertEqual(staged.splitlines()[new_start:], text.splitlines()[start:])
                else:
                    parser = Buttons()
                    parser.feed(staged)
                    self.assertEqual(parser.urls, expected)
                    self.assertEqual(meta, new_meta)
                    self.assertEqual(staged.count('data-segments='), text.count('data-segments='))

    def test_scope_and_fail_closed(self):
        url = 'https://www.google.com/maps/dir/?api=1&origin=41.9%2C12.4&destination=41.91%2C12.5&travelmode=walking'
        source = ('---\ntype: route\nroute_access_notice: advisory\n---\n'
                  f'- [outside]({url})\n## תוואי וניווט\n'
                  f'- [bad]({url.replace("walking", "driving")})\n'
                  f'- [good]({url})\n## מקורות\n- [source]({url})\n')
        meta, start = frontmatter(source)
        staged = prepare_route_content(source, meta, start)
        parser = Buttons()
        parser.feed(staged)
        self.assertEqual(parser.urls, [url])
        self.assertIsNone(prepare_route_content(source, {'type': 'place'}, start))
        self.assertFalse(is_walking_url(url + '&origin=1%2C2'))
        self.assertFalse(is_walking_url(url + '&waypoints='))
        self.assertFalse(is_walking_url(url.replace('walking', 'driving')))
