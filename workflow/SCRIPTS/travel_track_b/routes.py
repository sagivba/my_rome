"""Offline replay of route geometry, detour baselines and elevation profiles."""
from collections import Counter
from datetime import date
import math

from .common import json_bytes, read_json, require, safe_path, sha256
from .elevation import distance, filter_heights, stations
from .osrm import geo_point, join_paths, number, parse_response

SNAP_LIMIT_M = 20
JOIN_LIMIT_M = 3


class RecordedProvider:
    """Load a saved reply by route leg evidence reference. No live fallback."""

    def __init__(self, root):
        self.root = root

    def read(self, relative):
        path = safe_path(self.root, relative)
        require(path.is_file(), f'missing recorded evidence: {relative}')
        return read_json(path)


def rounded(value):
    return math.floor(value + 0.5)


def reply_position(stop):
    point = stop['point']
    return geo_point([point['lon'], point['lat']])


def walking_reply(reply, endpoints, vias=()):
    require(isinstance(reply, dict) and reply.get('profile') == 'foot', 'pedestrian profile required')
    expected = [endpoints[0], *vias, endpoints[1]]
    request = reply.get('requested_positions')
    require(isinstance(request, list) and [geo_point(point) for point in request] == expected, 'recorded walking request does not match ordered endpoints or via points')
    raw = reply.get('response')
    require(isinstance(raw, dict), 'missing raw OSRM response')
    legs, snaps, version = parse_response(raw, len(expected))
    path = join_paths([leg['path'] for leg in legs])
    require(all(not leg['warnings'] for leg in legs), 'nonpedestrian step in walking evidence')
    for leg in raw['routes'][0]['legs']:
        require(leg['steps'] and all(step.get('mode') in {'walking', 'foot', 'pushing bike'}
                                     for step in leg['steps']),
                'unknown or nonpedestrian step in walking evidence')
    require(all(snap <= SNAP_LIMIT_M for snap in snaps), 'provider snap exceeds limit')
    positions = [legs[0]['path'][0], *(leg['path'][-1] for leg in legs)]
    require(all(distance(a, b) <= SNAP_LIMIT_M for a, b in zip(positions, expected)),
            'geometry does not match ordered walking waypoints')
    measured = math.fsum(leg['distance_m'] for leg in legs)
    duration = math.fsum(leg['duration_s'] for leg in legs)
    validate_geometry(path, measured, duration)
    return dict(distance_m=measured, duration_s=duration, path=path, data_version=version)


def validate_geometry(path, measured, duration):
    chord_sum = math.fsum(distance(a, b) for a, b in zip(path, path[1:]))
    require(chord_sum > 0 and measured > 0 and duration > 0, 'zero-length geometry, distance or time')
    require(abs(measured - chord_sum) <= max(5, 0.1 * chord_sum),
            'provider distance is inconsistent with full geometry or units')


def evidence_header(evidence, route, leg, index):
    require(isinstance(evidence, dict), 'recorded evidence must be an object')
    require(evidence.get('version') == 1 and evidence.get('status') == 'ok',
            'recorded provider unavailable or evidence version unsupported')
    require(evidence.get('leg') == index and evidence.get('route_sha256') == sha256(json_bytes(route)),
            'stale route evidence or wrong leg number')
    require(evidence.get('units') == {'distance': 'm', 'duration': 's'},
            'recorded evidence must use metres and seconds')
    require(evidence.get('mode') == leg['mode'] and evidence.get('checked_at') == leg['checked_at'],
            'recorded evidence mode or date differs from route')
    require(evidence.get('source_ref') == leg['source_ref']
            and isinstance(evidence.get('provider'), str) and evidence['provider'].strip(),
            'missing provider provenance or source mismatch')
    require(isinstance(evidence.get('dataset'), str) and evidence['dataset'].strip(),
            'recorded routing dataset identifier required')
    require(type(evidence.get('synthetic')) is bool, 'explicit synthetic flag required')


def check_elevation(profile, path, measured):
    if profile is None:
        return dict(status='missing', ascent_m=None, descent_m=None)
    require(isinstance(profile, dict), 'invalid elevation object')
    fields = ('source', 'method', 'vertical_datum', 'limitations', 'checked_at')
    require(all(isinstance(profile.get(key), str) and profile[key].strip() for key in fields),
            'elevation provenance missing')
    require(date.fromisoformat(profile['checked_at']).isoformat() == profile['checked_at'],
            'invalid elevation date')
    resolution = number(profile.get('resolution_m'), 'elevation source resolution', 0.1)
    spacing = number(profile.get('spacing_m'), 'elevation sample spacing', 0.1)
    expected = stations(dict(distance_m=measured, geometry=dict(type='LineString', coordinates=path)), spacing)
    samples = profile.get('samples')
    require(isinstance(samples, list) and len(samples) == len(expected),
            'elevation samples do not cover the measured geometry')
    heights = []
    for sample, (chainage, lon, lat) in zip(samples, expected):
        require(isinstance(sample, list) and len(sample) == 4, 'invalid elevation sample')
        require(math.isclose(number(sample[0], 'chainage'), chainage, abs_tol=0.05)
                and distance(geo_point(sample[1:3]), [lon, lat]) <= 1,
                'elevation sample does not match measured geometry')
        z = sample[3]
        heights.append(None if z is None else number(z, 'elevation in metres', -500, 9000))
    details = dict(source=profile['source'], method=profile['method'], vertical_datum=profile['vertical_datum'],
                   checked_at=profile['checked_at'], limitations=profile['limitations'],
                   resolution_m=resolution, spacing_m=spacing, sample_count=len(heights))
    if any(height is None for height in heights):
        return dict(status='missing', ascent_m=None, descent_m=None, **details)
    filtered = filter_heights(heights)
    deltas = [b - a for a, b in zip(filtered, filtered[1:])]
    return dict(status='measured', ascent_m=round(math.fsum(max(x, 0) for x in deltas), 3),
                descent_m=round(math.fsum(max(-x, 0) for x in deltas), 3),
                profile=[[sample[0], sample[1], sample[2], raw, value]
                         for sample, raw, value in zip(samples, heights, filtered)], **details)


def measure(route, provider):
    require(route['legs'], 'no route legs to replay')
    pairs = list(zip(route['stops'], route['stops'][1:]))
    require(len(pairs) == len(route['legs']), 'missing recorded leg')
    sources = {source['id'] for source in route['sources']}
    reports = []
    blockers = []
    for index, (leg, (start, end)) in enumerate(zip(route['legs'], pairs), 1):
        require((start['entry_id'], end['entry_id']) == (leg['from_id'], leg['to_id']),
                'incorrect leg stop order')
        try:
            item = provider.read(leg['geometry_ref'])
        except TimeoutError as exc:
            raise ValueError(f'leg {index}: recorded provider timeout') from exc
        evidence_header(item, route, leg, index)
        if item['synthetic']:
            blockers.append(f'leg {index}: synthetic evidence')
        endpoints = [reply_position(start), reply_position(end)]
        if any(stop['point']['point_type'] not in {'entrance', 'exit', 'viewpoint', 'waypoint'}
               for stop in (start, end)):
            blockers.append(f'leg {index}: entrance, exit or public access point needs review')
        report = dict(leg=index, mode=leg['mode'], provider=item['provider'],
                      checked_at=item['checked_at'], dataset=item['dataset'], evidence_ref=leg['geometry_ref'],
                      evidence_sha256=sha256(json_bytes(item)))
        if leg['mode'] == 'walking':
            vias = item.get('via_positions', [])
            require(isinstance(vias, list), 'via_positions must be an ordered list')
            vias = [geo_point(point) for point in vias]
            chosen = walking_reply(item.get('chosen'), endpoints, vias)
            shortest = item.get('shortest')
            require(isinstance(shortest, dict) and shortest.get('optimization') == 'distance'
                    and shortest.get('pedestrian_access') == 'verified'
                    and shortest.get('access_source_ref') in sources,
                    'shortest valid pedestrian baseline needs distance optimization and access evidence')
            baseline = walking_reply(shortest, endpoints)
            require(chosen['data_version'] == baseline['data_version'], 'walking baseline map version differs')
            require(baseline['distance_m'] <= chosen['distance_m'],
                    'shortest walking baseline exceeds chosen distance')
            require(rounded(baseline['distance_m']) == leg['baseline_walk_m'], 'walking baseline total mismatch')
            detour_m = round(chosen['distance_m'] - baseline['distance_m'], 6)
            require(detour_m <= 200 or (leg['detour_reason'] and leg['detour_reason'].strip()),
                    'detour over 200m requires justification')
            report.update(shortest_m=baseline['distance_m'], detour_m=detour_m,
                          detour_s=round(chosen['duration_s'] - baseline['duration_s'], 6))
            if chosen['distance_m'] > 500 or leg['transit_check'] == 'alternative_found':
                transit = item.get('transit_review')
                if (not isinstance(transit, dict) or transit.get('status') != leg['transit_check']
                        or leg['transit_check'] not in {'alternative_found', 'no_practical_alternative'}
                        or transit.get('source_ref') not in sources
                        or not isinstance(transit.get('rationale'), str) or not transit['rationale'].strip()
                        or (leg['transit_check'] == 'alternative_found'
                            and (transit.get('alternative') != leg['transit_alternative']
                                 or transit['source_ref'] != leg['transit_alternative']['source_ref']))):
                    blockers.append(f'leg {index}: transit alternative review required'
                                    + (' above 500m' if chosen['distance_m'] > 500 else ''))
                else:
                    report['transit_review'] = transit
            report['elevation'] = (check_elevation(item.get('elevation'), chosen['path'], chosen['distance_m'])
                                   if route['complexity'] == 'complex' or item.get('elevation') is not None
                                   else dict(status='not_required', ascent_m=None, descent_m=None))
            if route['complexity'] == 'complex' and report['elevation']['status'] != 'measured':
                blockers.append(f'leg {index}: required elevation is unknown')
        else:
            recorded = item.get('transit')
            require(isinstance(recorded, dict) and bool(recorded.get('reference')),
                    'recorded transit geometry and reference required')
            chosen = dict(path=join_paths([recorded.get('coordinates')]),
                          distance_m=number(recorded.get('distance_m'), 'transit distance'),
                          duration_s=number(recorded.get('duration_s'), 'transit duration'))
            require(all(distance(a, b) <= SNAP_LIMIT_M for a, b in zip(
                (chosen['path'][0], chosen['path'][-1]), endpoints)), 'transit endpoints differ')
            validate_geometry(chosen['path'], chosen['distance_m'], chosen['duration_s'])
        require(rounded(chosen['distance_m']) == leg['distance_m']
                and rounded(chosen['duration_s']) == leg['duration_s'], 'recorded leg totals differ from route')
        if leg['access'] != 'verified':
            blockers.append(f'leg {index}: access review incomplete')
        if reports:
            previous_endpoint = reports[-1]['geometry']['coordinates'][-1]
            if distance(previous_endpoint, chosen['path'][0]) > JOIN_LIMIT_M:
                blockers.append(f'leg {index}: geometry disconnect at the preceding stop')
        report.update(distance_m=chosen['distance_m'], duration_s=chosen['duration_s'],
                      geometry=dict(type='LineString', coordinates=chosen['path']))
        reports.append(report)
    walking = [row for row in reports if row['mode'] == 'walking']
    if route['complexity'] == 'complex' and not walking:
        blockers.append('extended route review required')
    if route['material_blockers']:
        blockers.extend(route['material_blockers'])
    if route['maturity'] in {'R1', 'R2'}:
        blockers.append('route declaration is below R3')
    if route['independent_qa'] != 'passed':
        blockers.append('independent QA has not passed')
    totals = dict(walking_m=sum(rounded(row['distance_m']) for row in walking),
                  walking_s=sum(rounded(row['duration_s']) for row in walking),
                  transit_s=sum(rounded(row['duration_s']) for row in reports if row['mode'] == 'transit'),
                  visit_minutes=sum(stop['visit_minutes'] for stop in route['stops']))
    require(list(totals.values()) == [route[key] for key in ('walking_total_m', 'walking_total_s',
            'transit_total_s', 'visit_total_minutes')], 'recorded route totals differ from route')
    checks = Counter(check['status'] for check in route['extended_checks'])
    if route['complexity'] == 'complex' and (not checks or set(checks) != {'verified'}):
        blockers.append('verified extended review required')
    all_profiles = bool(walking) and all(row['elevation']['status'] == 'measured' for row in walking)
    elevation = dict(ascent_m=None, descent_m=None,
                     status='not_required' if route['complexity'] == 'ordinary'
                     and not any(row['elevation']['status'] != 'not_required' for row in walking) else 'missing')
    if all_profiles:
        elevation = dict(status='measured', **{
            field: round(math.fsum(row['elevation'][field] for row in walking), 3)
            for field in ('ascent_m', 'descent_m')
        })
    raw_totals = dict(walking_m=math.fsum(row['distance_m'] for row in walking),
                      walking_s=math.fsum(row['duration_s'] for row in walking),
                      transit_s=math.fsum(row['duration_s'] for row in reports if row['mode'] == 'transit'))
    return dict(status='blocked' if blockers else 'consistent', blockers=blockers,
                route_id=route['id'], route_revision=route['route_revision'],
                route_sha256=sha256(json_bytes(route)), mode='offline_replay',
                route_totals=totals, provider_totals=raw_totals, elevation=elevation,
                cumulative_detour_m=round(math.fsum(row['detour_m'] for row in walking), 6),
                cumulative_detour_s=round(math.fsum(row['detour_s'] for row in walking), 6),
                legs=reports, external_verification=False)
