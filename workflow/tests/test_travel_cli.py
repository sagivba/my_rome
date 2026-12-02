import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'SCRIPTS/03-07_travel_cli.py'
spec=importlib.util.spec_from_file_location('travel_cli',SCRIPT)
cli=importlib.util.module_from_spec(spec); spec.loader.exec_module(cli)

def fixture(name):
    return json.loads((ROOT/'FIXTURES'/f'{name}.json').read_text())

class SemanticTests(unittest.TestCase):
    def setUp(self):
        self.catalog=fixture('04_CATALOG')
        self.manifest=fixture('05B-07_RESEARCH_MANIFEST')
        self.blocks=cli.parse_blocks((ROOT/'FIXTURES/05B_PLACE_RESEARCH.md').read_text())
    def test_valid_catalog_manifest(self):
        cli.catalog_check(self.catalog); cli.manifest_check(self.manifest,self.blocks,self.catalog)
    def test_duplicate_ids_paths_sources(self):
        for field,mutate in [('entries',lambda x:x.append(copy.deepcopy(x[0]))),('entries',lambda x:x[1].update(path=x[0]['path'].lower())),('sources',lambda x:x.append(x[0]))]:
            with self.subTest(field=field):
                c=copy.deepcopy(self.catalog); mutate(c[field]); self.assertRaises(cli.Invalid,cli.catalog_check,c)
    def test_wrong_kind_and_unknown_source(self):
        for changes in ({'kind':'species'},{'source_refs':['absent']},{'path':'70-People/Test.md'}):
            c=copy.deepcopy(self.catalog); c['entries'][0].update(changes); self.assertRaises(cli.Invalid,cli.catalog_check,c)
    def test_exception_limit_per_group(self):
        c=copy.deepcopy(self.catalog); c['entries']=[]; c['scopes'][0]['entry_ids']=[]
        for i in range(3):
            e=copy.deepcopy(self.catalog['entries'][0]); e.update(id=f'NATURE-{i:04}',kind='species',path=f'60-Nature/Test-{i}.md',species_group='birds',exceptional_species=True,exception_reason='test'); c['entries'].append(e); c['scopes'][0]['entry_ids'].append(e['id'])
        self.assertRaises(cli.Invalid,cli.catalog_check,c)
        c['entries'][-1]['species_group']='plants'; cli.catalog_check(c)
    def test_frozen_denominator(self):
        e=copy.deepcopy(self.catalog['entries'][0]); e.update(id='PLACE-0003',path='01-Destination/Third.md'); self.catalog['entries'].append(e); self.catalog['scopes'][0]['entry_ids'].append(e['id']); cli.manifest_check(self.manifest,self.blocks,self.catalog)
        self.manifest['results'].pop(); self.assertRaises(cli.Invalid,cli.manifest_check,self.manifest,self.blocks,self.catalog)
    def test_bad_markers(self):
        text=(ROOT/'FIXTURES/05B_PLACE_RESEARCH.md').read_text()
        for bad in (text+text,text.replace('<!-- end:PLACE-0001 -->',''),text.replace('end:PLACE-0001','end:PLACE-0002')):
            self.assertRaises(cli.Invalid,cli.parse_blocks,bad)
    def test_unknown_denominator(self):
        self.catalog['scopes'][0]['denominator_known']=False
        self.assertIsNone(cli.report(self.catalog)[0]['denominator'])
    def test_route_rules(self):
        e=copy.deepcopy(self.catalog['entries'][0]); e.update(id='ROUTE-0001',kind='route',path='80-Routes/Test.md',location=None); self.catalog['entries'].append(e); self.catalog['scopes'][0]['entry_ids'].append(e['id'])
        route=fixture('05C_ROUTE'); cli.route_check(route,self.catalog)
        for key,value in [('baseline_walk_m',1999),('transit_check','pending'),('access','uncertain'),('to_id','PLACE-0001')]:
            r=copy.deepcopy(route); r['legs'][0][key]=value; self.assertRaises(cli.Invalid,cli.route_check,r,self.catalog)
        r=copy.deepcopy(route); r['walking_total_m']+=1; self.assertRaises(cli.Invalid,cli.route_check,r,self.catalog)
        r=copy.deepcopy(route); r['complexity']='complex'; self.assertRaises(cli.Invalid,cli.route_check,r,self.catalog)
        r=copy.deepcopy(route); r['legs'][0].update(baseline_walk_m=1900,detour_reason='test rationale'); cli.route_check(r,self.catalog)
    def test_adult_markers_and_media(self):
        text=cli.render_body('before\n<!-- adult:start -->\ntext\n<!-- adult:end -->')
        self.assertIn('<details>',text); self.assertIn('<summary>',text); self.assertNotIn('<details open',text)
        for bad in ('<!-- adult:start -->','![x](url)','<script>alert(1)</script>'):
            self.assertRaises(cli.Invalid,cli.render_body,bad)

class FileTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.cp=self.root/'catalog.json'; self.cp.write_bytes(cli.json_bytes(fixture('04_CATALOG')))
        self.manifest=fixture('05B-07_RESEARCH_MANIFEST'); self.blocks=cli.parse_blocks((ROOT/'FIXTURES/05B_PLACE_RESEARCH.md').read_text())
        self.page=self.root/'01-Destination/Test-Place.md'
        catalog = fixture('04_CATALOG')
        ids = [row['id'] for row in catalog['entries']]
        self.write_review('Q1', ids, cli.catalog_fingerprint(catalog, set(ids)))

    def write_review(self, stage, ids, digest):
        review = dict(schema_version=1, stage=stage, input_sha256=digest,
                      scope_ids=ids, systemic_findings=[],
                      results=[dict(entry_id=eid, status='pass', evidence='synthetic fixture')
                               for eid in ids])
        (self.root / f'{stage}.json').write_bytes(cli.json_bytes(review))
    def run_cli(self,*args):
        if args[0] == 'stubs':
            args = (*args, '--review', 'Q1.json')
        return subprocess.run([sys.executable,str(SCRIPT),'--root',str(self.root),'--catalog','catalog.json',*args],capture_output=True,text=True)
    def stubs(self):
        return cli.mutate(self.root,self.cp,cli.load(self.cp,'04_CATALOG'),True)
    def import_pages(self):
        return cli.mutate(self.root,self.cp,cli.load(self.cp,'04_CATALOG'),True,self.manifest,self.blocks)
    def test_dry_run_and_apply_replay(self):
        original=self.cp.read_bytes(); r=self.run_cli('stubs','--dry-run'); self.assertEqual(r.returncode,0,r.stderr); self.assertEqual(self.cp.read_bytes(),original); self.assertFalse(self.page.exists())
        r=self.run_cli('stubs','--apply'); self.assertEqual(r.returncode,0,r.stderr); self.assertTrue(self.page.exists()); before=self.page.read_bytes(),self.cp.read_bytes(); self.stubs(); self.assertEqual(before,(self.page.read_bytes(),self.cp.read_bytes()))
        self.assertEqual(self.run_cli('validate','--pages').returncode,0)
    def test_import_and_replay(self):
        self.stubs(); a=self.import_pages(); self.assertEqual([x['action'] for x in a],['import','skipped']); before=self.page.read_bytes(),self.cp.read_bytes(); self.assertIn(b'draft: true',before[0]); self.assertEqual(self.import_pages()[0]['action'],'unchanged'); self.assertEqual(before,(self.page.read_bytes(),self.cp.read_bytes()))
    def test_preserve_existing_page_and_continue(self):
        self.page.parent.mkdir(); self.page.write_text('existing content'); a=self.stubs(); self.assertEqual([x['action'] for x in a],['conflict','create_stub']); self.assertEqual(self.page.read_text(),'existing content')
    def test_import_cli_dry_run_and_apply(self):
        self.stubs(); before=self.page.read_bytes(),self.cp.read_bytes()
        manifest = copy.deepcopy(self.manifest)
        manifest['results'].pop()
        manifest['scope_entry_ids'].pop()
        manifest_path = self.root / 'manifest.json'
        manifest_path.write_bytes(cli.json_bytes(manifest))
        markdown = ROOT / 'FIXTURES/05B_PLACE_RESEARCH.md'
        self.write_review('Q2', manifest['scope_entry_ids'],
                          cli.fingerprint([manifest, markdown.read_text(encoding='utf-8')]))
        args = ['import', '--manifest', str(manifest_path), '--markdown', str(markdown),
                '--review', 'Q2.json', '--base-commit', '0' * 40]
        r=self.run_cli(*args,'--dry-run'); self.assertEqual(r.returncode,0,r.stderr); self.assertIn('diff',json.loads(r.stdout)['actions'][0]); self.assertEqual(before,(self.page.read_bytes(),self.cp.read_bytes()))
        mismatch = [*args[:-1], '1' * 40, '--apply']
        r = self.run_cli(*mismatch)
        self.assertEqual(r.returncode, 2)
        self.assertIn('base commit mismatch', r.stderr)
        r=self.run_cli(*args,'--apply'); self.assertEqual(r.returncode,0,r.stderr); self.assertEqual(json.loads(r.stdout)['actions'][0]['action'],'import')
        replay = self.run_cli(*args, '--apply')
        self.assertEqual(replay.returncode, 0, replay.stderr)
        self.assertEqual(json.loads(replay.stdout)['actions'][0]['action'], 'unchanged')
    def test_lock_blocks_second_writer(self):
        lock=self.root/'.travel-cli.lock'; lock.write_text('existing writer'); r=self.run_cli('stubs','--apply'); self.assertEqual(r.returncode,2); self.assertEqual(lock.read_text(),'existing writer'); self.assertFalse(self.page.exists())
    def test_modified_stub_conflict(self):
        self.stubs(); self.page.write_text('manual edit'); self.assertEqual(self.import_pages()[0]['action'],'conflict'); self.assertEqual(self.page.read_text(),'manual edit')
    def test_symlink_and_case_collision(self):
        with tempfile.TemporaryDirectory() as outside:
            (self.root/'01-Destination').symlink_to(outside,target_is_directory=True); self.assertRaises(cli.Invalid,self.stubs); (self.root/'01-Destination').unlink()
        (self.root/'01-destination').mkdir(); self.assertRaises(cli.Invalid,self.stubs)
    def test_rollback_on_catalog_write_failure(self):
        original=self.cp.read_bytes(); real=cli.atomic_write
        def fail(path,data):
            if path==self.cp: raise OSError('injected')
            return real(path,data)
        with patch.object(cli,'atomic_write',side_effect=fail): self.assertRaises(OSError,self.stubs)
        self.assertFalse(self.page.exists()); self.assertEqual(original,self.cp.read_bytes())
    def test_recover_interrupted_stub(self):
        e=fixture('04_CATALOG')['entries'][0]; self.page.parent.mkdir(); self.page.write_bytes(cli.stub(e).encode('utf-8')); self.assertEqual(self.stubs()[0]['action'],'create_stub')
    def test_recover_interrupted_import(self):
        self.stubs(); e=cli.load(self.cp,'04_CATALOG')['entries'][0]; r=self.manifest['results'][0]; self.page.write_bytes(cli.render_page(e,self.blocks[e['id']],r,{'S1':self.manifest['sources'][0]}).encode('utf-8')); self.assertEqual(self.import_pages()[0]['action'],'import')
    def test_draft_flag_and_duplicate_yaml(self):
        self.stubs(); text=self.page.read_text(); self.page.write_text(text.replace('draft: true','draft: false')); self.assertEqual(self.run_cli('validate','--pages').returncode,2); self.page.write_text(text.replace('draft: true','draft: false\ndraft: true')); self.assertEqual(self.run_cli('validate','--pages').returncode,2)

if __name__=='__main__': unittest.main()
