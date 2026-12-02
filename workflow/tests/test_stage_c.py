import copy
import tempfile
import unittest
from pathlib import Path
from test_travel_cli import cli, fixture, ROOT

class StageC(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.cp=self.root/'catalog.json'
        self.catalog=fixture('04_CATALOG')
        e=copy.deepcopy(self.catalog['entries'][0]); e.update(id='ROUTE-0001',kind='route',path='80-Routes/Test-Route.md',location=None)
        self.catalog['entries'].append(e); self.catalog['scopes'][0]['entry_ids'].append(e['id'])
        self.cp.write_bytes(cli.json_bytes(self.catalog)); cli.mutate(self.root,self.cp,self.catalog,True)
        self.route=fixture('05C_ROUTE'); self.manifest=fixture('05B-07_RESEARCH_MANIFEST')
        self.manifest.update(research_type='routes',scope_entry_ids=[e['id']],results=[dict(self.manifest['results'][0],entry_id=e['id'])])
        self.blocks={e['id']:'Synthetic route prose.'}; self.page=self.root/e['path']
    def run_import(self,evidence=True):
        return cli.mutate(self.root,self.cp,cli.load(self.cp,'04_CATALOG'),True,self.manifest,self.blocks,{'ROUTE-0001':self.route},self.root if evidence else None)
    def test_route_draft_and_replay(self):
        (self.root/'synthetic.geojson').write_text('{}')
        self.assertEqual(self.run_import()[0]['action'],'import')
        text=self.page.read_text(); self.assertIn('route_map:',text); self.assertIn('verified: false',text); self.assertIn('draft: true',text); self.assertIn('route_evidence_sha256:',text); self.assertIn('[[01-Destination/Test-Place|',text)
        self.assertEqual(self.run_import()[0]['action'],'unchanged'); cli.check_wikilinks(self.root,cli.load(self.cp,'04_CATALOG'))
    def test_route_missing_evidence(self):
        before=self.page.read_bytes(); self.assertEqual(self.run_import(False)[0]['action'],'conflict'); self.assertEqual(self.run_import()[0]['action'],'conflict'); self.assertEqual(before,self.page.read_bytes())
    def test_route_revision_conflict(self):
        (self.root/'synthetic.geojson').write_text('{}'); self.run_import(); self.route['route_revision']='v2'; self.assertEqual(self.run_import()[0]['action'],'conflict')
    def test_route_evidence_change(self):
        evidence=self.root/'synthetic.geojson'; evidence.write_text('{}'); self.run_import()
        c=cli.load(self.cp,'04_CATALOG'); cli.check_route_binding(self.root,c,self.route,self.root)
        evidence.write_text('{"changed":true}'); self.assertRaises(cli.Invalid,cli.check_route_binding,self.root,c,self.route,self.root)
    def test_index_preview_excludes_drafts(self):
        c=cli.load(self.cp,'04_CATALOG'); self.assertEqual(cli.index_preview(c)['place'],[])
        c['entries'][0]['publication_status']='eligible'; self.assertEqual(len(cli.index_preview(c)['place']),1)
    def test_registry_metadata_and_missing_record(self):
        c=cli.load(self.cp,'04_CATALOG'); registry=self.root/'assets/licenses/images.yml'; registry.parent.mkdir(parents=True)
        registry.write_text('images: []'); cli.check_registry(self.root,c)
        page=self.root/'01-Destination/Test-Place.md'; page.write_text('![alt](https://example.invalid/image.jpg)')
        self.assertRaises(cli.Invalid,cli.check_registry,self.root,c)
        record=dict(page=c['entries'][0]['path'],image_url='https://example.invalid/image.jpg',source_url='https://example.invalid/file',creator='Synthetic',license='CC BY 4.0',license_url='https://creativecommons.org/licenses/by/4.0/',verification_date='2026-12-02')
        registry.write_text(cli.yaml.safe_dump({'images':[record]})); self.assertEqual(cli.check_registry(self.root,c)['managed_records'],1)
        record['license']='CC BY-NC 4.0'; registry.write_text(cli.yaml.safe_dump({'images':[record]})); self.assertRaises(cli.Invalid,cli.check_registry,self.root,c)
    def test_route_base_conflict(self):
        self.route['base_commit']='1'*40; self.assertEqual(self.run_import()[0]['action'],'conflict')
    def test_wikilink_missing_ambiguous(self):
        p=self.root/'01-Destination/Test-Place.md'; p.write_text(p.read_text()+'\n[[Missing]]\n'); c=cli.load(self.cp,'04_CATALOG'); self.assertRaises(cli.Invalid,cli.check_wikilinks,self.root,c)
        p.write_text('[[Test-Place-2]]'); cli.check_wikilinks(self.root,c)
        other=self.root/'02-Day-Trips/Test-Place-2.md'; other.parent.mkdir(); other.write_text('x'); self.assertRaises(cli.Invalid,cli.check_wikilinks,self.root,c)
    def test_published_link_to_draft(self):
        c=cli.load(self.cp,'04_CATALOG'); c['entries'][0]['publication_status']='eligible'; (self.root/'01-Destination/Test-Place.md').write_text('[[Test-Place-2]]'); self.assertRaises(cli.Invalid,cli.check_wikilinks,self.root,c)
    def test_numbered_prompts(self):
        self.assertEqual(len(list((ROOT/'PROMPTS').glob('*.md'))),17)
        for p in (ROOT/'STAGES').glob('*.md'):
            prefix,rest=p.stem.split('_',1); self.assertTrue((ROOT/'PROMPTS'/f'{prefix}_PROMPT_{rest}.md').is_file())

if __name__=='__main__': unittest.main()
