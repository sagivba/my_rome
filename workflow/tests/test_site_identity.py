"""Exercise the same Node validation that the Bash and PowerShell builds use."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / 'workflow/FIXTURES/site-identity'


class SiteIdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if shutil.which('node') is None:
            raise unittest.SkipTest('Node is required by the Quartz template')
        cls.schema = json.loads((ROOT / 'site.config.schema.json').read_text(encoding='utf-8'))
        Draft202012Validator.check_schema(cls.schema)
        cls.validator = Draft202012Validator(cls.schema)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for file in ['site.config.schema.json', 'scripts/site-config.mjs', '00-Index/Home.md']:
            target = self.root / file
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / file, target)
        shutil.copyfile(FIXTURES / 'Synthetic-Desert-Home.md', self.root / '00-Index/Synthetic-Desert-Home.md')
        subprocess.run(
            [sys.executable, str(FIXTURES / 'make-assets.py'), str(self.root)],
            capture_output=True, check=True,
        )

    def validate(self, value):
        (self.root / 'site.config.json').write_text(json.dumps(value), encoding='utf-8')
        return subprocess.run(
            ['node', 'scripts/site-config.mjs'], cwd=self.root, capture_output=True, text=True, encoding='utf-8',
        )

    def test_default_and_legacy_config(self):
        full = json.loads((ROOT / 'site.config.json').read_text(encoding='utf-8'))
        self.validator.validate(full)
        branding = full.get('branding', {})
        photo = full.get('home', {}).get('intro', {}).get('photo', {})
        assets = {branding.get('logo', {}).get('path'), branding.get('favicon'), photo.get('path')}
        for file in assets - {None}:
            target = self.root / file
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / file, target)
        legacy = {key: full[key] for key in ('siteTitle', 'baseUrl', 'explorerTitle', 'hiddenTopLevel', 'navigation')}
        for cfg in ({}, full, legacy):
            with self.subTest(config=cfg):
                self.validator.validate(cfg)
                proc = self.validate(cfg)
                self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_synthetic_configs(self):
        for path in sorted(FIXTURES.glob('*.json')):
            with self.subTest(path=path):
                cfg = json.loads(path.read_text(encoding='utf-8'))
                self.validator.validate(cfg)
                proc = self.validate(cfg)
                self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_schema_fields_report_the_bad_path(self):
        cases = [
            ([], 'site.config.json: expected an object'),
            ({'siteTitel': 'test'}, 'site.config.json.siteTitel'),
            ({'siteTitle': '  '}, 'site.config.json.siteTitle'),
            ({'baseUrl': 'https://example.org/demo'}, 'site.config.json.baseUrl'),
            ({'navigation': [{'label': 'test', 'slug': '../private'}]}, 'site.config.json.navigation[0].slug'),
            ({'branding': {'logo': {}}}, 'site.config.json.branding.logo.path'),
            ({'branding': {'favicon': 'assets/images/test.ico'}}, 'site.config.json.branding.favicon'),
            ({'branding': {'logo': {'path': 'https://example.org/test.png'}}}, 'site.config.json.branding.logo.path'),
            ({'theme': {'colors': {'lightMode': {'secondary': 'red'}}}}, 'site.config.json.theme.colors.lightMode.secondary'),
            ({'theme': {'typography': {'body': 'Arial"; }'}}}, 'site.config.json.theme.typography.body'),
            ({'components': {'search': 'false'}}, 'site.config.json.components.search'),
            ({'home': {'sections': ['intro', 'intro']}}, 'site.config.json.home.sections'),
            ({'home': {'sections': []}}, 'site.config.json.home.sections'),
            ({'home': {'quickLinks': {'heading': 'test', 'items': [], 'style': 'grid'}}}, 'site.config.json.home.quickLinks.items'),
            ({'home': {'markdownPath': '90-Reference/Trip-Facts.md'}}, 'site.config.json.home.markdownPath'),
        ]
        for cfg, field in cases:
            with self.subTest(config=cfg):
                self.assertFalse(self.validator.is_valid(cfg))
                proc = self.validate(cfg)
                self.assertEqual(proc.returncode, 1, proc.stdout)
                self.assertIn(field, proc.stderr)

    def test_semantic_validation(self):
        cases = [
            ({'home': {'sections': ['intro']}}, 'site.config.json.home.intro'),
            ({'home': {'sections': ['quickLinks']}}, 'site.config.json.home.quickLinks'),
            ({'home': {'markdownPath': '00-Index/Missing.md'}}, 'site.config.json.home.markdownPath'),
            ({'branding': {'favicon': 'assets/images/Missing.png'}}, 'site.config.json.branding.favicon'),
            ({'navigation': [{'label': 'a', 'slug': '00-Index/Routes'},
                             {'label': 'b', 'slug': '00-index/routes'}]}, 'duplicate navigation targets'),
        ]
        for cfg, field in cases:
            with self.subTest(config=cfg):
                self.assertTrue(self.validator.is_valid(cfg))
                proc = self.validate(cfg)
                self.assertEqual(proc.returncode, 1, proc.stdout)
                self.assertIn(field, proc.stderr)

    def test_reject_invalid_png(self):
        (self.root / 'assets/images/Bad.png').write_text('not PNG data')
        proc = self.validate({'branding': {'favicon': 'assets/images/Bad.png'}})
        self.assertEqual(proc.returncode, 1)
        self.assertIn('expected PNG data', proc.stderr)
