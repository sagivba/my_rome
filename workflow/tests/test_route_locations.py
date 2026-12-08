"""Regression tests for the rendered Google Maps station link quality gate."""
from html import escape
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from check_route_locations import check_route_locations


STOPS = (
    {'label': 'תחנה ראשונה', 'lat': 41.875, 'lon': 12.375},
    {'label': 'תחנה שנייה', 'lat': 41.9375, 'lon': 12.5},
)
GOOGLE_MAPS = 'https://www.google.com/maps'


def coordinates(stop):
    return f"{stop['lat']},{stop['lon']}"


def location_url(stop):
    return f"{GOOGLE_MAPS}/search/?{urlencode({'api': 1, 'query': coordinates(stop)})}"


class RouteLocationTests(unittest.TestCase):
    def setUp(self):
        self.output = Path(self.enterContext(TemporaryDirectory()))

    def write_route(self, *urls):
        stops = escape(json.dumps(STOPS, ensure_ascii=False), quote=True)
        links = [
            f'<a aria-label="מיקום ב-Google Maps: {stop["label"]}" '
            f'href="{escape(url, quote=True)}">מיקום ב-Google Maps</a>'
            for stop, url in zip(STOPS, urls)
        ]
        (self.output / 'route.html').write_text(
            '\n'.join([f'<div class="route-map__canvas" data-stops="{stops}"></div>', *links]),
            encoding='utf-8',
        )

    def assert_rejected(self, *missing_stops):
        with self.assertRaisesRegex(ValueError, 'Missing matching Google Maps location links:') as error:
            check_route_locations(self.output)
        self.assertEqual(
            str(error.exception).splitlines()[1:],
            [f"route.html: {stop['label']} ({stop['lat']}, {stop['lon']})" for stop in missing_stops],
        )

    def test_accepts_matching_location_links(self):
        self.write_route(*(location_url(stop) for stop in STOPS))
        self.assertEqual(check_route_locations(self.output), len(STOPS))

    def test_rejects_missing_location_link(self):
        self.write_route(location_url(STOPS[0]))
        self.assert_rejected(STOPS[1])

    def test_rejects_swapped_location_links_even_when_both_points_are_present(self):
        self.write_route(location_url(STOPS[1]), location_url(STOPS[0]))
        self.assert_rejected(*STOPS)

    def test_rejects_walking_link_as_station_location(self):
        walking = urlencode({
            'api': 1,
            'travelmode': 'walking',
            'origin': coordinates(STOPS[0]),
            'destination': coordinates(STOPS[1]),
        })
        for params in (walking, f"{walking}&{urlencode({'query': coordinates(STOPS[1])})}"):
            with self.subTest(params=params):
                self.write_route(location_url(STOPS[0]), f'{GOOGLE_MAPS}/dir/?{params}')
                self.assert_rejected(STOPS[1])
