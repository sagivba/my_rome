"""Decide a stage for a fixed set of independently reviewable units."""

import hashlib
import json

from .common import PACKAGE, read_json, require, unique


def fingerprint(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode('utf-8')
    return hashlib.sha256(data).hexdigest()


def catalog_fingerprint(catalog, scope_ids):
    # Stub creation changes lifecycle state but leaves the reviewed index intact.
    lifecycle = {'implementation_status', 'publication_status'}
    rows = [
        {key: value for key, value in entry.items() if key not in lifecycle}
        for entry in catalog['entries'] if entry['id'] in scope_ids
    ]
    source_ids = {ref for row in rows for ref in row['source_refs']}
    source_ids.update(row['location']['source_ref'] for row in rows if row['location'])
    sources = [source for source in catalog['sources'] if source['id'] in source_ids]
    return fingerprint([sorted(rows, key=lambda row: row['id']),
                        sorted(sources, key=lambda source: source['id'])])


def evaluate(review, catalog_ids):
    threshold = read_json(PACKAGE / 'Q1-Q5_POLICY.json')['blocking_percentage']
    require(type(threshold) is int and 0 < threshold <= 100, 'invalid blocking percentage')

    scope = set(review['scope_ids'])
    results = unique(review['results'], 'entry_id', 'review results')
    prerequisites = review.get('prerequisite_approvals', {})
    require(scope <= catalog_ids, 'review scope contains unknown catalog IDs')
    require(results.keys() <= scope, 'review results outside frozen scope')
    require(prerequisites.keys() <= catalog_ids - scope, 'invalid prerequisite approvals')

    dependencies = {eid: set(row.get('depends_on', [])) for eid, row in results.items()}
    require(all(ids <= catalog_ids and eid not in ids for eid, ids in dependencies.items()),
            'unknown dependency or self-dependency')

    pending = {eid for eid, row in results.items() if row['status'] == 'pass'}
    passed = set(prerequisites)
    while pending:
        ready = {eid for eid in pending if dependencies[eid] <= passed}
        if not ready:
            break
        passed.update(ready)
        pending.difference_update(ready)

    passed.intersection_update(scope)
    backlog = []
    for eid in sorted(scope - passed):
        row = results.get(eid)
        if row is None:
            backlog.append(dict(entry_id=eid, status='unchecked', evidence='No result recorded'))
        elif eid in pending:
            unmet = dependencies[eid] - passed - prerequisites.keys()
            backlog.append(dict(entry_id=eid, status='blocked_dependency',
                                depends_on=sorted(unmet), evidence=row['evidence']))
        else:
            backlog.append(row)

    size, problem_count = len(scope), len(backlog)
    if review['systemic_findings'] or 100 * problem_count >= threshold * size:
        status = 'blocked'
    else:
        status = 'partial' if problem_count else 'pass'
    return dict(stage=review['stage'], status=status, scope_count=size,
                problem_count=problem_count, blocking_percentage=threshold,
                problem_percentage=100 * problem_count / size,
                approved_ids=sorted(passed) if status != 'blocked' else [],
                backlog=backlog, systemic_findings=review['systemic_findings'])
