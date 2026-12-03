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
from release_catalog import CATALOG, MANIFEST, effective_catalog_path, public_catalog
from travel_track_b.common import Invalid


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
