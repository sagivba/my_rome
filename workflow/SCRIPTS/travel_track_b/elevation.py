"""Profile sampling and smoothing adapted from My Jerusalem elevation.py."""
import bisect
import math
from statistics import median

def distance(a, b):
    x, y = map(math.radians, a)
    u, v = map(math.radians, b)
    h = math.sin((v-y)/2)**2 + math.cos(y)*math.cos(v)*math.sin((u-x)/2)**2
    return 6371008.8*2*math.asin(min(1, math.sqrt(h)))


def point(p):
    if len(p) != 2 or not all(isinstance(x, (int, float)) and math.isfinite(x) for x in p):
        raise ValueError('Expected finite GeoJSON [lon, lat]')
    if not (-180 <= p[0] <= 180 and -90 <= p[1] <= 90):
        raise ValueError('Coordinate out of range')
    return tuple(p)


def line(g):
    if g['type'] != 'LineString':
        raise ValueError('Expected connected GeoJSON LineString, not an unverified join')
    return [point(p) for p in g['coordinates']]


def chain(route):
    """Use measured leg distances; optional measured subleg distances, never shortcuts."""
    groups = route.get('legs') or [route]
    vertices, chainage, boundaries = [], [], [0.0]
    total = 0.0
    for leg in groups:
        parts = leg.get('sublegs') or [leg]
        leg_start = total
        for part in parts:
            pts = line(part['geometry'])
            if len(pts) < 2:
                raise ValueError('Line has fewer than two vertices')
            if vertices and vertices[-1] != pts[0]:
                raise ValueError('Discontinuous geometry')
            lengths = [distance(a,b) for a,b in zip(pts,pts[1:])]
            physical = sum(lengths)
            measured = float(part['distance_m'])
            if not math.isfinite(measured) or measured <= 0 or physical <= 0:
                raise ValueError('Invalid segment length')
            if not vertices:
                vertices.append(pts[0]); chainage.append(total)
            subtotal = 0.0
            for p, d in zip(pts[1:], lengths):
                if d == 0:
                    continue
                subtotal += d
                vertices.append(p); chainage.append(total + measured*subtotal/physical)
            total += measured
            chainage[-1] = total
        if abs(total-leg_start-float(leg['distance_m'])) > 0.11:
            raise ValueError('Subleg total inconsistent with leg distance')
        boundaries.append(total)
    if abs(total-float(route['distance_m'])) > 0.11:
        raise ValueError('Leg distances do not match route distance')
    if route.get('geometry') and line(route['geometry']) != vertices:
        # Repeated consecutive points are immaterial; other discrepancies are not.
        original = line(route['geometry']); dedup = [p for i,p in enumerate(original) if i == 0 or p != original[i-1]]
        if dedup != vertices:
            raise ValueError('Route geometry and leg geometry differ')
    if route.get('stop_ids') and not route.get('legs') and len(route.get('stops', [])) != len(route['stop_ids']):
        raise ValueError('Stop chainages required for every stop_id')
    for stop in route.get('stops', []):
        if 'distance_m' not in stop:
            if not route.get('legs'):
                raise ValueError('Stop chainage missing; supply measured legs or stops.distance_m')
            continue
        d = float(stop['distance_m'])
        if not math.isfinite(d) or not 0 <= d <= total + 1e-7:
            raise ValueError('Stop chainage out of range')
        boundaries.append(min(d,total))
    return vertices, chainage, sorted(set(round(d,7) for d in boundaries))


def stations(route, step=30):
    if not math.isfinite(step) or step <= 0:
        raise ValueError('Invalid sample spacing')
    pts, ds, bounds = chain(route)
    if ds[-1] / step > 100000:
        raise ValueError('Too many samples')
    ticks = sorted(set(bounds + [round(i*step,7) for i in range(int(ds[-1]/step)+1)]))
    result=[]
    for d in ticks:
        i=min(len(ds)-2, max(0,bisect.bisect_right(ds,d)-1))
        f=max(0,min(1,(d-ds[i])/(ds[i+1]-ds[i])))
        p=tuple(a+(b-a)*f for a,b in zip(pts[i],pts[i+1]))
        result.append([d,*p])
    return result


def filter_heights(z):
    if len(z)<2 or not all(math.isfinite(v) for v in z):
        raise ValueError('At least two finite elevations required; no zero filling')
    return [z[0]] + [median(z[i-1:i+2]) for i in range(1,len(z)-1)] + [z[-1]]
