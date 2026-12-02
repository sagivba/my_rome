"""Validated OSRM replay primitives adapted from My Jerusalem walking_routes."""
from math import isfinite



class InputError(ValueError):
    pass


def number(value, name, low=0, high=float('inf')):
    try:
        valid = (type(value) in {int, float} and low <= value <= high and isfinite(value))
    except OverflowError:
        valid = False
    if not valid:
        raise InputError(f'invalid {name}')
    return value


class RoutingError(ValueError):
    pass


def geo_point(p):
    if not isinstance(p, list) or len(p) != 2:
        raise RoutingError('invalid GeoJSON position')
    return [number(p[0], 'longitude', -180, 180), number(p[1], 'latitude', -90, 90)]


def join_paths(paths):
    result = []
    for path in paths:
        if not isinstance(path, list) or len(path) < 2:
            raise RoutingError('empty or malformed LineString')
        path = [geo_point(p) for p in path]
        if result and result[-1] != path[0]:
            raise RoutingError('discontinuous geometry; no artificial connector added')
        result.extend(path[1:] if result else path)
    if not result:
        raise RoutingError('missing geometry')
    return result


def parse_response(raw, count):
    try:
        if raw['code'] != 'Ok':
            raise RoutingError('recorded OSRM response did not succeed')
        route = raw['routes'][0]
        waypoints = raw['waypoints']
        if len(waypoints) != count or len(route['legs']) != count-1:
            raise RoutingError('unexpected number of waypoints or sublegs')
        locations = [geo_point(w['location']) for w in waypoints]
        snaps = [number(w['distance'], 'snap distance') for w in waypoints]
        legs = []
        for i, leg in enumerate(route['legs']):
            steps = leg['steps']
            paths = []
            warnings = []
            for step in steps:
                g = step['geometry']
                if g['type'] != 'LineString':
                    raise RoutingError('expected LineString')
                # Some arrival steps contain a degenerate point; do not discard a gap.
                paths.append(g['coordinates'])
                if step.get('mode') in {'ferry', 'train', 'driving', 'cycling'}:
                    warnings.append('Unexpected travel mode: '+step['mode'])
            path = join_paths(paths)
            if path[0] != locations[i] or path[-1] != locations[i+1]:
                raise RoutingError('geometry endpoints do not match snapped waypoints')
            legs.append(dict(distance_m=number(leg['distance'], 'distance'),
                             duration_s=number(leg['duration'], 'duration'),
                             path=path, warnings=warnings))
        # OSRM may round each leg independently to 0.1 unit.
        for key, total_key in [('distance_m','distance'), ('duration_s','duration')]:
            if abs(sum(l[key] for l in legs)-number(route[total_key], total_key)) > .1*count:
                raise RoutingError('inconsistent route total: '+key)
        return legs, snaps, raw.get('data_version')
    except (KeyError, IndexError, TypeError, InputError, AttributeError) as e:
        raise RoutingError(f'malformed OSRM response: {e}') from e
