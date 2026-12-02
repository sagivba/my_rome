import copy
import json
import tempfile
import unittest
from pathlib import Path

from test_travel_cli import cli, fixture


def review_for(ids, *, stage='Q1', digest='0' * 64):
    return dict(schema_version=1, stage=stage, input_sha256=digest,
                scope_ids=list(ids), systemic_findings=[],
                results=[dict(entry_id=eid, status='pass', evidence='synthetic test')
                         for eid in ids])


class GateTests(unittest.TestCase):
    def setUp(self):
        self.ids = [f'PLACE-{i:04}' for i in range(1, 11)]
        self.review = review_for(self.ids)

    def test_percentage_boundaries(self):
        for failures, status in [(0, 'pass'), (1, 'partial'), (2, 'blocked'), (3, 'blocked')]:
            with self.subTest(failures=failures):
                review = copy.deepcopy(self.review)
                for result in review['results'][:failures]:
                    result['status'] = 'needs_review'
                result = cli.evaluate(review, set(self.ids))
                self.assertEqual(result['status'], status)
                self.assertEqual(result['problem_percentage'], failures * 10)
                self.assertEqual(result['approved_ids'], self.ids[failures:] if failures < 2 else [])
                self.assertEqual(len(result['backlog']), failures)

    def test_systemic_failure_at_zero_percent(self):
        self.review['systemic_findings'] = ['Build fails']
        decision = cli.evaluate(self.review, set(self.ids))
        self.assertEqual(decision['status'], 'blocked')
        self.assertEqual(decision['problem_percentage'], 0)
        self.assertEqual(decision['approved_ids'], [])

    def test_unchecked_dependencies_and_transitive_blocking(self):
        self.review['results'][1]['depends_on'] = [self.ids[0]]
        self.review['results'][2]['depends_on'] = [self.ids[1]]
        self.review['results'].pop(0)
        decision = cli.evaluate(self.review, set(self.ids))
        self.assertEqual([row['status'] for row in decision['backlog']],
                         ['unchecked', 'blocked_dependency', 'blocked_dependency'])
        self.assertEqual(decision['approved_ids'], [])

    def test_external_prerequisite_requires_recorded_approval(self):
        external = 'PLACE-0011'
        self.review['results'][0]['depends_on'] = [external]
        known = {*self.ids, external}
        self.assertEqual(cli.evaluate(self.review, known)['problem_count'], 1)
        self.review['prerequisite_approvals'] = {external: 'Approved in earlier Q1 batch'}
        self.assertEqual(cli.evaluate(self.review, known)['problem_count'], 0)

    def test_cyclic_dependencies_cannot_approve_each_other(self):
        self.review['results'][0]['depends_on'] = [self.ids[1]]
        self.review['results'][1]['depends_on'] = [self.ids[0]]
        self.assertEqual(cli.evaluate(self.review, set(self.ids))['problem_count'], 2)

    def test_stub_requires_approved_scope_and_index_is_draft(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            catalog = fixture('04_CATALOG')
            scope = catalog['scopes'][0]
            scope['entry_ids'] = self.ids[:6]
            catalog['entries'] = [
                dict(catalog['entries'][0], id=eid, path=f'01-Destination/{eid}.md')
                for eid in scope['entry_ids']
            ]
            (root / 'catalog.json').write_bytes(cli.json_bytes(catalog))
            ids = scope['entry_ids']
            review = review_for(ids, digest=cli.catalog_fingerprint(catalog, set(ids)))
            review_path = root / 'review.json'
            base = ['--root', temp, '--catalog', 'catalog.json']
            review['results'][0]['status'] = 'blocked'
            review['results'][1]['status'] = 'blocked'
            review_path.write_bytes(cli.json_bytes(review))
            self.assertEqual(cli.main([*base, 'stubs', '--review', 'review.json', '--apply']), 2)
            self.assertFalse((root / catalog['entries'][0]['path']).exists())
            self.assertFalse((root / catalog['entries'][2]['path']).exists())
            review['results'][1]['status'] = 'pass'
            review_path.write_bytes(cli.json_bytes(review))
            self.assertEqual(cli.main([*base, 'stubs', '--review', 'review.json', '--apply']), 0)
            self.assertFalse((root / catalog['entries'][0]['path']).exists())
            generated = root / catalog['entries'][1]['path']
            self.assertIn('draft: true', generated.read_text(encoding='utf-8'))
            index = '00-Index/Q1-Approved.md'
            args = [*base, 'write-index', '--review', 'review.json', '--output', index, '--apply']
            self.assertEqual(cli.main(args), 0)
            self.assertEqual(cli.main(args), 0)
            content = (root / index).read_text(encoding='utf-8')
            self.assertIn('draft: true', content)
            self.assertIn(f'[[01-Destination/{ids[1]}|', content)
            self.assertNotIn(f'[[01-Destination/{ids[0]}|', content)

            changed = json.loads((root / 'catalog.json').read_bytes())
            changed['entries'][1]['name_he'] = 'כותרת שהשתנתה'
            (root / 'catalog.json').write_bytes(cli.json_bytes(changed))
            self.assertEqual(cli.main([*base, 'stubs', '--review', 'review.json', '--apply']), 2)
