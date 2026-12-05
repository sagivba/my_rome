"""Offline workflow CLI; no network, publishing or Git writes."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import difflib
from datetime import date
from urllib.parse import urlsplit
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from contextlib import contextmanager
import yaml

# Also support callers that load this numbered script via importlib by filename.
_script_dir = str(Path(__file__).resolve().parent)
if _script_dir not in sys.path:
    sys.path.insert(0, _script_dir)

from travel_track_b.common import (
    Invalid, UniqueYamlLoader, atomic_write, json_bytes, load, read_json, require, safe_path, unique,
)
from travel_track_b.build import audit_build
from travel_track_b.drafts import preserve, require_archive, validate_archive
from travel_track_b.images import JOURNAL, import_image, recover_images
from travel_track_b.indexes import write_index
from travel_track_b.links import audit_links
from travel_track_b.markdown import parse as parse_note
from travel_track_b.quality import catalog_fingerprint, evaluate, fingerprint
from travel_track_b.release_exceptions import imperial_rome_advisory
from travel_track_b.routes import RecordedProvider, measure

PREFIX = {'place':'PLACE','topic':'TOPIC','person':'PERSON','species':'NATURE','route':'ROUTE','day-trip':'DAYTRIP'}
FOLDERS = {'place':{'01-Destination','02-Day-Trips'},'topic':{'01-Destination','02-Day-Trips'},'person':{'70-People'},'species':{'60-Nature'},'route':{'80-Routes'},'day-trip':{'02-Day-Trips'}}
PUBLIC = set().union(*FOLDERS.values(), {'00-Index','90-Reference','assets'})
MARKER = re.compile(r'<!-- (entry|end):((?:PLACE|TOPIC|PERSON|NATURE|ROUTE|DAYTRIP)-[0-9]{4,}) -->')

def refs(ids,sources,label):
    require(set(ids)<=sources.keys(),f'{label}: unknown sources {sorted(set(ids)-sources.keys())}')

def catalog_check(catalog,root=None):
    entries=unique(catalog['entries'],'id','catalog')
    scopes=unique(catalog['scopes'],'id','scopes')
    sources=unique(catalog['sources'],'id','catalog sources')
    paths=set(); exceptional=Counter()
    for e in entries.values():
        eid,kind,path=e['id'],e['kind'],e['path']
        require(eid.startswith(PREFIX[kind]+'-'),f'{eid}: kind mismatch')
        require(path.split('/')[0] in FOLDERS[kind],f'{eid}: wrong directory {path}')
        require(path.casefold() not in paths,f'{eid}: duplicate path {path}')
        paths.add(path.casefold())
        if root is not None:
            target=safe_path(root,path)
            require(not target.exists() or target.is_file(),f'{eid}: target is not a regular file')
        require(e['scope_id'] in scopes,f'{eid}: unknown scope')
        require(eid in scopes[e['scope_id']]['entry_ids'],f'{eid}: absent from scope')
        refs(e['source_refs'],sources,eid)
        if e['location']: refs([e['location']['source_ref']],sources,eid)
        if e['exceptional_species']:
            group=e['species_group'].strip().casefold()
            require(group,f'{eid}: empty species group')
            exceptional[group]+=1
            require(exceptional[group]<=2,f'{eid}: more than two exceptional species in {group}')
        if kind=='route' and e['publication_status'] in ('eligible','published'):
            require(e['maturity'] in ('R3','R4') or
                    (e['publication_status'] == 'published' and imperial_rome_advisory(e)),
                    f'{eid}: route below R3')
    for scope in scopes.values():
        for eid in scope['entry_ids']:
            require(eid in entries and entries[eid]['scope_id']==scope['id'],f"{scope['id']}: inconsistent member {eid}")
    return entries,scopes,sources

def parse_blocks(text):
    blocks,current,lines={},None,[]
    for line in text.splitlines():
        match=MARKER.fullmatch(line)
        if match:
            action,eid=match.groups()
            if action=='entry':
                require(current is None and eid not in blocks,f'{eid}: nested/duplicate block')
                current,lines=eid,[]
            else:
                require(current==eid,f'{eid}: unmatched end marker')
                require(lines and re.fullmatch(r'## '+re.escape(eid)+r' \| .+',lines[0]),f'{eid}: invalid block heading')
                body='\n'.join(lines[1:]).strip()
                require(body,f'{eid}: empty body')
                blocks[eid]=body; current=None
        else:
            require('<!-- entry:' not in line and '<!-- end:' not in line,'malformed block marker')
            if current is not None: lines.append(line)
    require(current is None,f'{current}: unclosed block')
    return blocks

def manifest_check(manifest,blocks,catalog):
    entries,scopes,_=catalog_check(catalog)
    results=unique(manifest['results'],'entry_id','manifest')
    sources=unique(manifest['sources'],'id','manifest sources')
    require(set(manifest['scope_ids'])<=scopes.keys(),'manifest: unknown scope')
    require(set(manifest['scope_entry_ids'])==results.keys(),'manifest: results differ from frozen denominator')
    require(set(blocks)=={k for k,v in results.items() if v['has_block']},'manifest: Markdown blocks mismatch')
    kinds={'places':{'place','topic','person','day-trip'},'routes':{'route'},'nature':{'species'}}
    for eid,r in results.items():
        require(eid in entries,f'{eid}: not in catalog')
        require(entries[eid]['scope_id'] in manifest['scope_ids'],f'{eid}: outside batch scope')
        require(entries[eid]['kind'] in kinds[manifest['research_type']],f'{eid}: wrong research type')
        refs(r['source_refs'],sources,eid)
        if r['has_block'] and r['review_status']=='approved':
            require(r['coverage'] in ('complete','partial') and r['source_refs'],f'{eid}: approved block lacks usable coverage/sources')
    return results,sources

def route_check(route,catalog,profile=None,evidence_root=None):
    entries,_,_=catalog_check(catalog)
    sources=unique(route['sources'],'id','route sources')
    eid=route['id']; stops=route['stops']; legs=route['legs']
    require(eid in entries and entries[eid]['kind']=='route',f'{eid}: missing route catalog entry')
    for s in stops:
        require(s['entry_id'] in entries and entries[s['entry_id']]['kind'] in ('place','day-trip'),f"{eid}: invalid stop {s['entry_id']}")
        refs([s['point']['source_ref']],sources,eid)
    measured=route['maturity']!='R1'
    if measured or legs:
        require([(l['from_id'],l['to_id']) for l in legs]==[(a['entry_id'],b['entry_id']) for a,b in zip(stops,stops[1:])],f'{eid}: leg sequence mismatch')
    for leg in legs:
        refs([leg['source_ref']],sources,eid)
        if evidence_root is not None: require(safe_path(evidence_root,leg['geometry_ref']).is_file(),f'{eid}: missing geometry evidence')
        alt=leg['transit_alternative']
        require((alt is not None)==(leg['transit_check']=='alternative_found'),f'{eid}: inconsistent transit alternative')
        if alt: refs([alt['source_ref']],sources,eid)
        if leg['mode']=='walking':
            base=leg['baseline_walk_m']
            if measured: require(base is not None,f'{eid}: missing walking baseline')
            if base is not None:
                require(base<=leg['distance_m'],f'{eid}: baseline exceeds route distance')
                require(leg['distance_m']-base<=200 or bool((leg['detour_reason'] or '').strip()),f'{eid}: detour >200m lacks reason')
            if route['maturity'] in ('R3','R4') and leg['distance_m']>500:
                require(leg['transit_check'] in ('alternative_found','no_practical_alternative'),f'{eid}: missing transit check >500m')
    walking=[l for l in legs if l['mode']=='walking']
    for key,total in [('walking_total_m',sum(l['distance_m'] for l in walking)),('walking_total_s',sum(l['duration_s'] for l in walking)),('transit_total_s',sum(l['duration_s'] for l in legs if l['mode']=='transit')),('visit_total_minutes',sum(s['visit_minutes'] for s in stops))]:
        require(route[key]==total,f'{eid}: incorrect {key}: expected {total}')
    if route['maturity'] in ('R3','R4'):
        require(all(l['access']=='verified' for l in legs),f'{eid}: unverified access')
        require(not route['material_blockers'],f'{eid}: material blockers')
        if route['complexity']=='complex':
            require(route['extended_checks'] and all(x['status']=='verified' for x in route['extended_checks']),f'{eid}: missing extended checks')
        if evidence_root is not None:
            for x in route['extended_checks']: require(safe_path(evidence_root,x['evidence_ref']).is_file(),f'{eid}: missing extended evidence')
    warnings=[]
    if measured and evidence_root is None:
        warnings.append(f'{eid}: evidence files not checked; supply --evidence-root')
    if profile and measured:
        p=profile['route_policy']
        if not p['walking_min_m']<=route['walking_total_m']<=p['walking_max_m']: warnings.append(f'{eid}: walking total outside destination range; review rationale')
    return warnings

def route_evidence_hashes(route,root):
    if root is None: return {}
    paths={l['geometry_ref'] for l in route['legs']} | {x['evidence_ref'] for x in route['extended_checks'] if x['status']=='verified'}
    return {name:hashlib.sha256(safe_path(root,name).read_bytes()).hexdigest() for name in sorted(paths)}

def check_route_binding(root,catalog,route,evidence_root):
    entry=next(e for e in catalog['entries'] if e['id']==route['id'])
    if entry['implementation_status']!='implemented': return
    text=safe_path(root,entry['path']).read_text(encoding='utf-8')
    fm=yaml.load(text.split('\n---\n',1)[0][4:],Loader=UniqueYamlLoader)
    require(isinstance(fm,dict),'invalid route front matter')
    require(fm.get('route_evidence_sha256')==hashlib.sha256(json_bytes(route)).hexdigest(),f"{entry['id']}: route JSON changed")
    if evidence_root is not None:
        require(fm.get('route_evidence_files')==route_evidence_hashes(route,evidence_root),f"{entry['id']}: route evidence changed")

def findings_check(findings,catalog):
    entries,_,_=catalog_check(catalog)
    for f in unique(findings['findings'],'finding_id','findings').values():
        require(f['entry_id'] in entries,f"{f['finding_id']}: unknown entry")
        if f['severity'] in ('critical','major') and f['status']!='verified':
            require(entries[f['entry_id']]['publication_status'] not in ('eligible','published'),f"{f['finding_id']}: unresolved material finding on publishable entry")

def report(catalog):
    entries,scopes,_=catalog_check(catalog)
    out=[]
    for scope in scopes.values():
        rows=[entries[x] for x in scope['entry_ids']]
        out.append(dict(scope_id=scope['id'],inventoried=len(rows),denominator=len(rows) if scope['denominator_known'] else None,reviewed=sum(x['research_status']=='reviewed' for x in rows),implemented=sum(x['implementation_status']=='implemented' for x in rows),published=sum(x['publication_status']=='published' for x in rows),blocked=sum(x['research_status']=='blocked' for x in rows),research_status=dict(Counter(x['research_status'] for x in rows)),implementation_status=dict(Counter(x['implementation_status'] for x in rows)),publication_status=dict(Counter(x['publication_status'] for x in rows)),image_status=dict(Counter(x['image_status'] for x in rows))))
    return out

def frontmatter(entry,status,route=None,entries=None,evidence_hashes=None):
    data=dict(title=entry['name_he'],aliases=list(dict.fromkeys([entry['name_he'],*entry['aliases']])),entry_id=entry['id'],name=entry['name'],name_he=entry['name_he'],name_local=entry['name_local'],visit_status='planned',content_status='draft',draft=True,workflow_status=status)
    kind=entry['kind']
    data.update(type=kind,priority=entry['priority'],tags=[{'species':'nature'}.get(kind,kind)],recheck_before_visit=[])
    if entry['location']: data['location']={k:entry['location'][k] for k in ('lat','lon')}
    if kind=='species': data['species_group']=entry['species_group']
    if route is not None:
        data.update(route_revision=route['route_revision'],route_evidence_sha256=hashlib.sha256(json_bytes(route)).hexdigest(),route_evidence_files=evidence_hashes or {},
                    estimated_duration_minutes=(route['walking_total_s']+route['transit_total_s']+59)//60+route['visit_total_minutes'],
                    route_map=dict(verified=False,source='05C route evidence; draft pending publication QA',stops=[dict(page=entries[x['entry_id']]['path'][:-3],label=entries[x['entry_id']]['name_he'],lat=x['point']['lat'],lon=x['point']['lon']) for x in route['stops']]),
                    recheck_before_visit=route['recheck_before_visit'])
    return '---\n'+yaml.safe_dump(data,allow_unicode=True,sort_keys=False)+'---\n\n'

def stub(entry):
    return frontmatter(entry,'stub')+'<!-- workflow: generated stub; do not publish -->\n'

def render_body(body):
    # Media registry and arbitrary HTML require manual integration in this version.
    require(not re.search(r'!\s*\[|<\s*img\b|<\s*iframe\b',body,re.I),'image/media registry integration required')
    lines=[]; adult=False
    for line in body.splitlines():
        if line=='<!-- adult:start -->':
            require(not adult,'nested adult block'); adult=True
            lines+=['<details>','<summary>\u05d0\u05d6\u05d4\u05e8\u05d4: \u05ea\u05d5\u05db\u05df \u05dc\u05de\u05d1\u05d5\u05d2\u05e8\u05d9\u05dd</summary>','']
        elif line=='<!-- adult:end -->':
            require(adult,'unmatched adult end'); adult=False
            lines+=['','</details>']
        else:
            require(not re.search(r'<\s*/?\s*[A-Za-z!]|\]\(\s*(?:javascript|data|file):',line,re.I),'raw HTML or unsafe link requires manual review')
            lines.append(line)
    require(not adult,'unclosed adult block')
    return '\n'.join(lines)

def render_page(entry,body,result,sources,route=None,entries=None,evidence_hashes=None):
    citations='\n'.join(f"- {sources[s]['url']}" for s in result['source_refs'])
    rendered=render_body(body)
    if route is not None:
        links='\n'.join(f"{i}. [[{entries[x['entry_id']]['path'][:-3]}|{entries[x['entry_id']]['name_he']}]]" for i,x in enumerate(route['stops'],1))
        rendered+=f"\n\n## סדר תחנות לפי נתוני המסלול\n\n{links}\n\nהליכה: {route['walking_total_m']} מטר; זמן הליכה: {route['walking_total_s']} שניות; זמן ביקור: {route['visit_total_minutes']} דקות; תחבורה: {route['transit_total_s']} שניות."
    return frontmatter(entry,'implemented',route,entries,evidence_hashes)+rendered+'\n\n## \u05de\u05e7\u05d5\u05e8\u05d5\u05ea\n\n'+citations+'\n'

@contextmanager
def writer_lock(root,apply):
    if not apply:
        yield; return
    path=safe_path(root,'.travel-cli.lock')
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        os.write(fd,str(os.getpid()).encode()); yield
    finally:
        os.close(fd); path.unlink()

def commit_unit(catalog_path,page_path,new_page,new_catalog):
    # Recover hard interruption by exact generated-byte replay; normal exceptions roll back.
    old_page=page_path.read_bytes() if page_path.exists() else None
    old_catalog=catalog_path.read_bytes()
    try:
        if old_page!=new_page: atomic_write(page_path,new_page)
        if old_catalog!=json_bytes(new_catalog): atomic_write(catalog_path,json_bytes(new_catalog))
    except Exception:
        if page_path.exists() and page_path.read_bytes()!=old_page:
            if old_page is None: page_path.unlink()
            else: atomic_write(page_path,old_page)
        if catalog_path.read_bytes()!=old_catalog: atomic_write(catalog_path,old_catalog)
        raise

def mutate(root,catalog_path,catalog,apply,manifest=None,blocks=None,routes=None,evidence_root=None,approved_ids=None):
    entries,_,_=catalog_check(catalog,root)
    results,sources=manifest_check(manifest,blocks,catalog) if manifest else ({},{})
    routes=routes or {}
    actions=[]
    for eid in (results if manifest else entries):
        if approved_ids is not None and eid not in approved_ids:
            continue
        entry=entries[eid]; path=safe_path(root,entry['path'])
        old=path.read_bytes() if path.is_file() else None
        try:
            require(not path.exists() or path.is_file(),'target is not a regular file')
            if not manifest:
                if entry['implementation_status']!='missing':
                    require(old is not None,f'{eid}: tracked page missing')
                    actions.append(dict(id=eid,action='unchanged')); continue
                new=stub(entry).encode()
                require(old is None or old==new,'existing page; no overwrite')
            else:
                r=results[eid]
                if not r['has_block'] or r['review_status']!='approved':
                    actions.append(dict(id=eid,action='skipped',reason='no approved content')); continue
                route=routes.get(eid)
                if entry['kind']=='route':
                    require(route is not None,'route JSON required')
                    require(route['base_commit']==manifest['base_commit'],'route base commit mismatch')
                    require(route['maturity']=='R1' or evidence_root is not None,'measured route requires evidence root')
                    route_check(route,catalog,evidence_root=evidence_root)
                    # Previously imported geometry-only bundles remain readable as drafts.
                    if evidence_root is not None:
                        try:
                            if uses_recorded_evidence(route, evidence_root):
                                measure(route, RecordedProvider(evidence_root))
                        except (ValueError, OSError) as exc:
                            raise Invalid(str(exc)) from exc
                    require(all(sources.get(x['id'])==x and x['id'] in r['source_refs'] for x in route['sources']),'route sources differ from manifest result')
                hashes=route_evidence_hashes(route,evidence_root) if route else None
                new=render_page(entry,blocks[eid],r,sources,route,entries,hashes).encode()
                if entry['implementation_status']=='implemented' and old==new:
                    existing=unique(catalog['sources'],'id','sources')
                    require(all(existing.get(k)==sources[k] for k in r['source_refs']), 'source metadata changed; manual reconciliation required')
                    require(entry['research_status']==('reviewed' if r['coverage']=='complete' else 'partial') and entry['gaps']==r['gaps'], 'research status changed; manual reconciliation required')
                    actions.append(dict(id=eid,action='unchanged')); continue
                require(entry['implementation_status']=='stub','only generated stubs can be imported; manual diff required')
                require(old is not None,'stub missing')
                require(old==stub(entry).encode() or old==new,'stub modified; manual diff required')
                if r['base_file_sha256'] and old!=new:
                    require(hashlib.sha256(old).hexdigest()==r['base_file_sha256'],'base file hash mismatch')
            updated=deepcopy(catalog)
            target=next(x for x in updated['entries'] if x['id']==eid)
            target['implementation_status']='implemented' if manifest else 'stub'
            target['publication_status']='draft'
            if manifest:
                if entry['kind']=='route': target['maturity']=route['maturity']
                target['research_status']='reviewed' if r['coverage']=='complete' else 'partial'
                target['gaps']=r['gaps']
                existing=unique(updated['sources'],'id','sources')
                for s in r['source_refs']:
                    require(s not in existing or existing[s]==sources[s],f'source conflict: {s}')
                    if s not in existing: updated['sources'].append(sources[s])
                target['source_refs']=list(dict.fromkeys(target['source_refs']+r['source_refs']))
            catalog_check(updated,root)
            if apply: commit_unit(catalog_path,path,new,updated)
            catalog=updated
            action=dict(id=eid,action='import' if manifest else 'create_stub',path=entry['path'])
            if manifest and not apply:
                action['diff']=''.join(difflib.unified_diff((old or b'').decode().splitlines(keepends=True),new.decode().splitlines(keepends=True),fromfile=entry['path'],tofile=entry['path']))
            actions.append(action)
        except Invalid as exc:
            actions.append(dict(id=eid,action='conflict',reason=str(exc)))
    return actions

def check_pages(root,catalog):
    for e in catalog['entries']:
        p=safe_path(root,e['path'])
        if e['implementation_status']=='missing':
            require(not p.exists(),f"{e['id']}: untracked existing page"); continue
        require(p.is_file(),f"{e['id']}: missing page")
        text=p.read_text(encoding='utf-8')
        require(text.startswith('---\n') and '\n---\n' in text[4:],f"{e['id']}: missing front matter")
        fm=yaml.load(text.split('\n---\n',1)[0][4:],Loader=UniqueYamlLoader)
        require(isinstance(fm,dict) and fm.get('entry_id')==e['id'],f"{e['id']}: page ID mismatch")
        if e['publication_status'] in ('draft','withdrawn'):
            require(fm.get('draft') is True,f"{e['id']}: draft flag missing")
        if e['implementation_status']=='stub': require(text==stub(e),f"{e['id']}: modified stub")

def check_wikilinks(root,catalog):
    result = audit_links(root, catalog, PUBLIC, include_drafts=True)
    require(not result['blockers'], json.dumps(result['blockers'], ensure_ascii=False))
    return result


def index_preview(catalog):
    # Only eligible/published records, grouped by type. No site file writes.
    entries,_,_=catalog_check(catalog)
    return {kind:[{'id':e['id'],'path':e['path'],'name_he':e['name_he']} for e in entries.values() if e['kind']==kind and e['publication_status'] in ('eligible','published')] for kind in PREFIX}

def check_registry(root,catalog):
    """Local checks for the remote Markdown image convention only; not license verification."""
    registry=safe_path(root,'assets/licenses/images.yml')
    require(registry.is_file(),'missing image registry')
    data=yaml.load(registry.read_text(encoding='utf-8'),Loader=UniqueYamlLoader)
    require(isinstance(data,dict) and isinstance(data.get('images'),list),'invalid image registry')
    entries={e['path']:e for e in catalog['entries']}
    records={}
    for r in data['images']:
        require(isinstance(r,dict),'invalid registry record')
        if r.get('page') not in entries: continue  # legacy/noncatalog records are outside this check
        required=('page','image_url','source_url','creator','license','license_url','verification_date')
        require(all(isinstance(r.get(k),str) and r[k].strip() for k in required),f"{r.get('page')}: incomplete image metadata")
        for key in ('image_url','source_url','license_url'):
            u=urlsplit(r[key]); require(u.scheme in ('https','http') and bool(u.hostname) and not u.username and not u.password,f"{r['page']}: invalid {key}")
        require(bool(re.fullmatch(r'(?:Public Domain|CC0(?: 1\.0)?|CC BY(?:-SA)? (?:1\.0|2\.0|2\.5|3\.0|4\.0))',r['license'])),f"{r['page']}: license needs manual review")
        date.fromisoformat(r['verification_date'])
        key=(r['page'],r['image_url']); require(key not in records,f'{key}: duplicate image record'); records[key]=r
    for path,e in entries.items():
        if e['implementation_status']=='missing': continue
        text=safe_path(root,path).read_text(encoding='utf-8')
        matches = [link for link in parse_note(path, text).links
                   if link.image and link.syntax in {'markdown', 'reference'}
                   and urlsplit(link.target).scheme in {'https', 'http'}]
        for image in matches:
            require(image.label.strip(),f'{path}: image alt missing')
            require((path,image.target) in records,f'{path}: remote image absent from registry')
        if e['image_status']=='verified':
            require(bool(matches),f'{path}: verified image missing from supported Markdown syntax')
    return {'managed_records':len(records),'external_verification':False,'scope':'catalog pages, inline and reference-style remote Markdown images only'}

def uses_recorded_evidence(route, evidence_root):
    for leg in route['legs']:
        payload = read_json(safe_path(evidence_root, leg['geometry_ref']))
        if isinstance(payload, dict) and {'response', 'route_sha256', 'version'} & payload.keys():
            return True
    return False


def review_inputs(review, catalog, manifest_path, markdown_path):
    scope = set(review['scope_ids'])
    if review['stage'] != 'Q2':
        return catalog_fingerprint(catalog, scope), None, None

    require(manifest_path and markdown_path, 'Q2 review requires manifest and Markdown')
    manifest = load(manifest_path, '05B-07_RESEARCH_MANIFEST')
    markdown = Path(markdown_path).read_text(encoding='utf-8')
    blocks = parse_blocks(markdown)
    results, _ = manifest_check(manifest, blocks, catalog)
    require(scope == results.keys(), 'Q2 scope differs from manifest')
    usable = {eid for eid, row in results.items()
              if row['has_block'] and row['review_status'] == 'approved'}
    passing = {row['entry_id'] for row in review['results'] if row['status'] == 'pass'}
    require(passing <= usable, 'Q2 pass requires approved manifest content')
    return fingerprint([manifest, markdown]), manifest, blocks


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--catalog',required=True,help='relative private catalog path')
    sub=parser.add_subparsers(dest='command',required=True)
    v=sub.add_parser('validate'); v.add_argument('--profile'); v.add_argument('--manifest'); v.add_argument('--markdown'); v.add_argument('--route',action='append',default=[]); v.add_argument('--findings'); v.add_argument('--pages',action='store_true'); v.add_argument('--links',action='store_true'); v.add_argument('--registry',action='store_true'); v.add_argument('--evidence-root',type=Path)
    gate = sub.add_parser('evaluate-gate')
    gate.add_argument('--review', required=True)
    gate.add_argument('--show-input-sha256', action='store_true')
    gate.add_argument('--manifest')
    gate.add_argument('--markdown')
    drafts = sub.add_parser('preserve-drafts')
    for name in ('review', 'manifest', 'markdown', 'findings', 'inventory'):
        drafts.add_argument('--' + name, required=True, help='path relative to --root')
    action = drafts.add_mutually_exclusive_group()
    action.add_argument('--apply', action='store_true')
    action.add_argument('--dry-run', action='store_true')
    draft_check = sub.add_parser('validate-drafts')
    draft_check.add_argument('--batch', required=True)
    sub.add_parser('report'); sub.add_parser('index-preview')
    links = sub.add_parser('audit-links')
    links.add_argument('--include-drafts', action='store_true')
    routes = sub.add_parser('measure-route')
    routes.add_argument('--route', required=True)
    routes.add_argument('--evidence-root', type=Path, required=True)
    build = sub.add_parser('check-build')
    build.add_argument('--output', required=True, help='Quartz output directory relative to --root')
    build.add_argument('--base-url', help='published site URL including its base path')
    build.add_argument('--draft-canary', action='append', required=True)
    build.add_argument('--private-canary', action='append', required=True)
    for cmd in ('stubs','import','import-image','recover-images','write-index'):
        p=sub.add_parser(cmd); mode=p.add_mutually_exclusive_group(); mode.add_argument('--dry-run',action='store_true'); mode.add_argument('--apply',action='store_true')
        if cmd in ('stubs', 'import'):
            p.add_argument('--review', required=True)
        if cmd == 'write-index':
            p.add_argument('--review', help='Q1 review for a draft index of approved units')
        if cmd == 'import-image':
            p.add_argument('--candidate', required=True, help='candidate JSON relative to --root')
        if cmd == 'write-index':
            p.add_argument('--output', default='00-Index/Generated-Catalog.md')
        if cmd=='import':
            p.add_argument('--manifest',required=True); p.add_argument('--markdown',required=True); p.add_argument('--base-commit',required=True); p.add_argument('--route',action='append',default=[]); p.add_argument('--evidence-root',type=Path)
    a=parser.parse_args(argv)
    try:
        root=a.root.resolve(strict=True); require(root.is_dir(),'root must be directory')
        cp=safe_path(root,a.catalog)
        require(PurePosixPath(a.catalog).parts[0].casefold() not in {x.casefold() for x in PUBLIC},'catalog must be outside published paths')
        require(PurePosixPath(a.catalog).parts[0].casefold() not in
                ('.git','.travel-cli.lock',JOURNAL),'reserved catalog path')
        with writer_lock(root,getattr(a,'apply',False)):
            catalog=load(cp,'04_CATALOG'); entries,_,_=catalog_check(catalog,root)
            if getattr(a, 'apply', False) and a.command != 'recover-images':
                require(not safe_path(root, JOURNAL).exists(),
                        'pending image transaction; use recover-images --apply')
            if a.command == 'import-image':
                require(not safe_path(root, JOURNAL).exists(), 'pending image transaction; use recover-images')
                output = import_image(root, cp, catalog, read_json(safe_path(root, a.candidate)), a.apply)
            elif a.command == 'recover-images':
                output = recover_images(root, cp, a.apply)
            elif a.command == 'preserve-drafts':
                inputs = {key: safe_path(root, getattr(a, key))
                          for key in ('review', 'manifest', 'markdown', 'findings', 'inventory')}
                review = load(inputs['review'], 'Q1-Q5_REVIEW')
                require(review['stage'] == 'Q2', 'Q2 review required for preservation')
                digest, manifest, _ = review_inputs(review, catalog, inputs['manifest'], inputs['markdown'])
                require(review['input_sha256'] == digest, 'review input changed')
                decision = evaluate(review, entries.keys())
                markdown = inputs['markdown'].read_text(encoding='utf-8')
                require(fingerprint([manifest, markdown]) == digest, 'review input changed during read')
                findings = load(inputs['findings'], 'Q1-Q5_FINDINGS')
                inventory = load(inputs['inventory'], 'Q2_DRAFT_INVENTORY')
                output = preserve(root, manifest, markdown, review, findings, decision, inventory, a.apply)
            elif a.command == 'validate-drafts':
                preserved = validate_archive(root, a.batch)
                output = dict(status='valid', batch_id=a.batch, draft_count=len(preserved['units']))
            elif a.command in ('evaluate-gate', 'stubs', 'write-index', 'import'):
                review = load(safe_path(root, a.review), 'Q1-Q5_REVIEW') if a.review else None
                manifest = blocks = None
                routes = {}
                approved = None
                if review is not None:
                    stage = review['stage']
                    if a.command in ('stubs', 'write-index'):
                        require(stage == 'Q1', 'Q1 review required')
                    if a.command == 'import':
                        require(stage == 'Q2', 'Q2 review required')
                    decision = evaluate(review, entries.keys())
                    digest, manifest, blocks = review_inputs(
                        review, catalog, getattr(a, 'manifest', None), getattr(a, 'markdown', None))
                    if getattr(a, 'show_input_sha256', False):
                        print(digest)
                        return 0
                    require(review['input_sha256'] == digest, 'review input changed')
                    approved = set(decision['approved_ids'])
                    if a.command != 'evaluate-gate':
                        require(decision['status'] != 'blocked', 'stage blocked; see evaluate-gate')
                if a.command == 'evaluate-gate':
                    output = decision
                elif a.command == 'write-index':
                    output = write_index(root, catalog, a.output, a.apply, approved)
                else:
                    if manifest:
                        if a.apply and set(manifest['scope_entry_ids']) - approved:
                            require_archive(root, manifest, review, decision)
                        require(manifest['base_commit']==a.base_commit,'manifest base commit mismatch')
                        if (root/'.git').exists():
                            head=subprocess.run(['git','-C',str(root),'rev-parse','HEAD'],check=True,capture_output=True,text=True).stdout.strip()
                            require(head==a.base_commit,'repository HEAD differs from base commit; reconcile manually')
                        routes=unique([load(p,'05C_ROUTE') for p in a.route],'id','route inputs')
                        require(set(routes)<={r['entry_id'] for r in manifest['results']},'route outside manifest')
                    actions = mutate(root, cp, catalog, a.apply, manifest, blocks, routes,
                                     getattr(a, 'evidence_root', None), approved)
                    output = dict(mode='apply' if a.apply else 'dry-run', actions=actions)
                    if any(action['action'] == 'conflict' for action in actions):
                        output['status'] = 'fail'
            elif a.command == 'audit-links':
                output = audit_links(root, catalog, PUBLIC, a.include_drafts)
            elif a.command == 'check-build':
                require(not cp.is_relative_to(safe_path(root, a.output)), 'catalog must be outside build output')
                output = audit_build(root, a.output, catalog, PUBLIC, a.draft_canary, a.private_canary, a.base_url)
            elif a.command == 'measure-route':
                route = load(a.route, '05C_ROUTE')
                route_check(route, catalog, evidence_root=a.evidence_root)
                check_route_binding(root, catalog, route, a.evidence_root)
                output = measure(route, RecordedProvider(a.evidence_root))
            elif a.command=='report': output=report(catalog)
            elif a.command=='index-preview': output=index_preview(catalog)
            elif a.command=='validate':
                profile=load(a.profile,'03_DESTINATION') if a.profile else None
                if profile:
                    p=profile['route_policy']; require(p['walking_min_m']<=p['walking_max_m'],'walking min exceeds max')
                require(bool(a.manifest)==bool(a.markdown),'manifest and markdown must be supplied together')
                if a.manifest: manifest_check(load(a.manifest,'05B-07_RESEARCH_MANIFEST'),parse_blocks(Path(a.markdown).read_text(encoding='utf-8')),catalog)
                warnings=[]
                for path in a.route:
                    route=load(path,'05C_ROUTE'); warnings+=route_check(route,catalog,profile,a.evidence_root)
                    if route['maturity'] in {'R3', 'R4'}:
                        require(a.evidence_root is not None, 'R3/R4: recorded evidence root required')
                        measurement = measure(route, RecordedProvider(a.evidence_root))
                        require(measurement['status'] == 'consistent', '; '.join(measurement['blockers']))
                    if a.pages: check_route_binding(root,catalog,route,a.evidence_root)
                if a.findings: findings_check(load(a.findings,'Q1-Q5_FINDINGS'),catalog)
                if a.pages or a.links: check_pages(root,catalog)
                output=dict(status='valid',warnings=warnings,external_verification=False)
                if a.links: output['links'] = check_wikilinks(root,catalog)
                if a.registry: output['registry']=check_registry(root,catalog)
        print(json.dumps(output,ensure_ascii=False,indent=2))
        return 2 if isinstance(output, dict) and output.get('status') in {'fail', 'blocked'} else 0
    except (OSError,ValueError,yaml.YAMLError,subprocess.CalledProcessError) as exc:
        print(f'ERROR: {exc}',file=sys.stderr); return 2

if __name__=='__main__':
    sys.exit(main())
