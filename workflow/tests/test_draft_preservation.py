from base64 import b64decode
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_quality_gates import review_for
from test_travel_cli import cli, fixture
from travel_track_b import drafts
from travel_track_b.common import is_private, sha256


class DraftPreservationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.catalog = fixture('04_CATALOG')
        e = self.catalog['entries'][0]
        scope = self.catalog['scopes'][0]
        self.ids = [f'PLACE-{i:04}' for i in range(1, 7)]
        scope['entry_ids'] = self.ids
        self.catalog['scopes'] = [scope]
        self.catalog['entries'] = [dict(e, id=i, path=f'01-Destination/{i}.md', scope_id=scope['id'])
                                   for i in self.ids]
        self.manifest = fixture('05B-07_RESEARCH_MANIFEST')
        self.manifest.update(batch_id='archive-batch', scope_ids=[scope['id']], scope_entry_ids=self.ids)
        first = self.manifest['results'][0]
        self.manifest['results'] = [dict(first, entry_id=i, gaps=['Check access'], review_status='approved')
                                    for i in self.ids]
        self.markdown = ''.join(f'<!-- entry:{i} -->\n## {i} | Place\n\nResearch for {i}.\n<!-- end:{i} -->\n'
                                for i in self.ids)
        self.review = review_for(self.ids, stage='Q2')
        self.review['results'][0]['status'] = 'needs_review'
        self.findings = dict(schema_version=1, findings=[
            dict(finding_id='Q2-one', entry_id=self.ids[0], gate='Q2', base_commit=self.manifest['base_commit'],
                 severity='major', evidence='Public source summary', expected='Access evidence',
                 observed='Not checked', status='open', resolution=None, verified_at=None)])
        self.inventory = dict(schema_version=1, batch_id='archive-batch', reviewer='Fixture reviewer',
                              core_disclosure_reviewed=True, artifact_inventory_complete=True,
                              artifacts=[])
        self._evidence('content-planning/inputs/leg.json', b'{"distance_m": 125, "synthetic": true}\n')
        self._evidence('content-planning/inputs/duplicate.json', b'{"distance_m": 125, "synthetic": true}\n')
        self.inventory['artifacts'].append(dict(artifact_id='withheld', kind='source',
            entry_ids=[self.ids[0]], disposition='withhold', reason='rights_unverified'))
        self.inputs = ['--review', 'review.json', '--manifest', 'manifest.json', '--markdown', 'research.md']
        self.archive_args = [*self.inputs, '--findings', 'findings.json', '--inventory', 'inventory.json']
        self.write_inputs()

    def _evidence(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        self.inventory['artifacts'].append(dict(artifact_id=path.stem, kind='measurement',
            entry_ids=[self.ids[0]], disposition='retain', path=name, sha256=sha256(data),
            rights_basis='Synthetic fixture owned by the project', privacy_reviewed=True))

    def write_inputs(self):
        self.review['input_sha256'] = cli.fingerprint([self.manifest, self.markdown])
        decision = cli.evaluate(self.review, set(self.ids))
        self.inventory.update(input_sha256=self.review['input_sha256'],
                              review_sha256=sha256(cli.json_bytes(self.review)),
                              findings_sha256=sha256(cli.json_bytes(self.findings)),
                              resume={i: 'Check the documented gap' for i in self.ids
                                      if i not in decision['approved_ids']})
        for name, value in (('catalog', self.catalog), ('review', self.review), ('manifest', self.manifest),
                            ('findings', self.findings), ('inventory', self.inventory)):
            (self.root / (name + '.json')).write_bytes(cli.json_bytes(value))
        (self.root / 'research.md').write_text(self.markdown, encoding='utf-8')

    def call(self, *args):
        return cli.main(['--root', str(self.root), '--catalog', 'catalog.json', *args])

    def preserve(self, *extra):
        return self.call('preserve-drafts', *self.archive_args, *extra)

    def test_partial_dry_run_archive_and_replay(self):
        before = (self.root / 'catalog.json').read_bytes()
        self.assertEqual(self.preserve('--dry-run'), 0)
        self.assertFalse((self.root / drafts.DRAFTS).exists())
        self.assertEqual(self.preserve('--apply'), 0)
        archive = drafts.validate_archive(self.root, 'archive-batch')
        self.assertEqual(archive['decision']['status'], 'partial')
        self.assertEqual([x['entry_id'] for x in archive['units']], [self.ids[0]])
        self.assertEqual(len(list((self.root / drafts.DRAFTS / 'objects').glob('*/*'))), 5)
        self.assertEqual(archive['artifacts'][-1]['reason'], 'rights_unverified')
        self.assertNotIn('path', archive['artifacts'][-1])
        digest = archive['units'][0]['block_sha256']
        self.assertIn('## PLACE-0001 | Place', drafts.object_path(self.root, digest).read_text())
        receipt = drafts.batch_path(self.root, 'archive-batch')
        mtime = receipt.stat().st_mtime_ns
        self.assertEqual(self.preserve('--apply'), 0)
        self.assertEqual(receipt.stat().st_mtime_ns, mtime)
        self.assertEqual(before, (self.root / 'catalog.json').read_bytes())
        self.assertEqual(self.call('validate-drafts', '--batch', 'archive-batch'), 0)
        drafts.object_path(self.root, digest).write_text('tampered', encoding='utf-8')
        self.assertEqual(self.call('validate-drafts', '--batch', 'archive-batch'), 2)

    def test_blocked_saves_even_passes_without_approving_any(self):
        self.review['systemic_findings'] = ['Batch-wide issue']
        self.review['results'].pop()
        self.manifest['results'][-1].update(has_block=False, coverage='blocked', review_status='pending')
        self.markdown = self.markdown[:self.markdown.index(f'<!-- entry:{self.ids[-1]}')]
        self.write_inputs()
        self.assertEqual(self.preserve('--apply'), 0)
        archive = drafts.validate_archive(self.root, 'archive-batch')
        self.assertEqual(archive['decision']['approved_ids'], [])
        self.assertEqual([u['status'] for u in archive['units']],
                         ['needs_review', 'held_by_gate', 'held_by_gate', 'held_by_gate', 'held_by_gate', 'unchecked'])
        self.assertIsNone(archive['units'][-1]['block_sha256'])
        self.assertEqual(self.call(*self.import_args()), 2)

    def test_rejects_private_rights_stale_and_unchecked_core(self):
        e = self.inventory['artifacts'][0]
        for change in (
            dict(privacy_reviewed=False), dict(rights_basis=''), dict(sha256='0'*64),
            dict(path='.travel-private/leg.json'), dict(path='content-planning/../outside.json'),
        ):
            with self.subTest(change=change):
                old = e.copy()
                e.update(change)
                self.write_inputs()
                self.assertEqual(self.preserve('--apply'), 2)
                self.assertFalse((self.root / drafts.DRAFTS).exists())
                e.clear()
                e.update(old)
        self.write_inputs()
        self.inventory['artifact_inventory_complete'] = False
        (self.root / 'inventory.json').write_bytes(cli.json_bytes(self.inventory))
        self.assertEqual(self.preserve('--apply'), 2)
        self.assertFalse((self.root / drafts.DRAFTS).exists())

    def test_rejects_secret_and_private_frontmatter_without_writes(self):
        original = self.markdown
        for text in ('password: never-store-me', '---\nprivate: true\n---\nRestricted'):
            self.markdown = original.replace('Research for PLACE-0001.', text, 1)
            self.write_inputs()
            self.assertEqual(self.preserve('--apply'), 2)
            self.assertFalse((self.root / drafts.DRAFTS).exists())

    def test_rejects_symlink_and_prevents_batch_overwrite(self):
        source = self.root / self.inventory['artifacts'][0]['path']
        copy = source.with_name('source.json')
        source.replace(copy)
        try:
            source.symlink_to(copy)
        except (NotImplementedError, OSError):
            # Windows CI runners may not permit symlink creation.
            copy.replace(source)
        else:
            self.assertEqual(self.preserve('--apply'), 2)
            source.unlink()
            copy.replace(source)
        self.assertEqual(self.preserve('--apply'), 0)
        receipt = drafts.batch_path(self.root, 'archive-batch')
        before = receipt.read_bytes()
        self.markdown = self.markdown.replace('Research for PLACE-0001.', 'Changed research.')
        self.write_inputs()
        self.assertEqual(self.preserve('--apply'), 2)
        self.assertEqual(receipt.read_bytes(), before)

    def import_args(self):
        return ['import', '--review', 'review.json', '--manifest', str(self.root / 'manifest.json'),
                '--markdown', str(self.root / 'research.md'), '--base-commit', self.manifest['base_commit'], '--apply']

    def test_partial_apply_requires_matching_receipt(self):
        args = self.import_args()
        self.assertEqual(self.call(*args), 2)
        self.assertEqual(self.preserve('--apply'), 0)
        with patch.object(cli, 'mutate', return_value=[]) as mutate:
            self.assertEqual(self.call(*args), 0)
            self.assertEqual(mutate.call_args.args[-1], set(self.ids[1:]))
        self.review['results'][0]['evidence'] = 'New evidence note'
        self.write_inputs()
        self.assertEqual(self.call(*args), 2)

    def test_binary_evidence_requires_full_disclosure_review(self):
        name = 'content-planning/inputs/evidence.png'
        data = b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jc9sAAAAASUVORK5CYII=')
        self._evidence(name, data)
        artifact = self.inventory['artifacts'][-1]
        self.write_inputs()
        self.assertEqual(self.preserve('--apply'), 2)
        artifact['binary_reviewed'] = True
        self.write_inputs()
        self.assertEqual(self.preserve('--apply'), 0)
        self.assertEqual(drafts.object_path(self.root, sha256(data)).read_bytes(), data)
        self.assertEqual(self.call('validate-drafts', '--batch', 'archive-batch'), 0)

    def test_archive_paths_are_nonpublic_even_under_allowed_assets(self):
        for path in ('content-planning/drafts/receipt.json', 'assets/Content-Planning/DRAFTS/image.png'):
            self.assertTrue(is_private(path))
        self.assertFalse(is_private('assets/photos/image.png'))
