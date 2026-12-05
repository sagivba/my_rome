"""Derive publication state from the tracked catalog plus a reviewed public page manifest."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from travel_track_b.common import frontmatter, is_private, require, safe_path

from travel_track_b.release_exceptions import imperial_rome_advisory

CATALOG = 'content-planning/04_CATALOG.json'
MANIFEST = 'content-planning/08_PUBLIC_RELEASES.json'


def public_catalog(root):
    """Return the effective catalog, or None on a checkout without a release manifest."""
    manifest_path = root / MANIFEST
    active = manifest_path.exists()
    if not active and not (root / CATALOG).is_file():
        return None
    data = (json.loads(manifest_path.read_text(encoding='utf-8'))
            if active else {'schema_version': 1, 'entries': []})
    require(isinstance(data, dict) and set(data) == {'schema_version', 'entries'}
            and type(data['schema_version']) is int and data['schema_version'] == 1
            and isinstance(data['entries'], list), 'invalid public release manifest')
    catalog = json.loads((root / CATALOG).read_text(encoding='utf-8'))
    known = {row['id']: row for row in catalog['entries']}
    seen = set()
    for row in data['entries']:
        require(isinstance(row, dict) and set(row) == {'id', 'sha256'}
                and isinstance(row['id'], str) and isinstance(row['sha256'], str)
                and bool(re.fullmatch(r'[0-9a-f]{64}', row['sha256'])), 'invalid public release row')
        eid = row['id']
        require(eid in known and eid not in seen, f'unknown or duplicate public release ID: {eid}')
        seen.add(eid)
        entry = known[eid]
        advisory = imperial_rome_advisory(entry)
        baseline = (entry['kind'] in ('place', 'topic', 'person', 'species')
                    and entry['implementation_status'] == 'stub')
        require((baseline or advisory) and entry['publication_status'] == 'draft',
                f'{eid}: not a supported baseline stub or named advisory release')
        path = safe_path(root, entry['path'])
        text = path.read_text(encoding='utf-8')
        require(sha256(text.encode()).hexdigest() == row['sha256'], f'{eid}: public page hash differs')
        meta, body_start = frontmatter(text)
        body = "\n".join(text.splitlines()[body_start:])
        require(meta.get('entry_id') == eid and meta.get('type') == entry['kind']
                and meta.get('workflow_status') == 'implemented' and meta.get('draft') is False
                and meta.get('content_status') == 'reviewed' and not is_private(entry['path'], meta)
                and bool(re.search(r'^## מקורות\s*$', body, re.M))
                and '<!-- workflow: generated stub' not in body,
                f'{eid}: invalid public page metadata or body')
        if advisory:
            lead, marker, _ = body.partition('## תוואי וניווט')
            require(meta.get('route_access_notice') == 'metro-c' and marker
                    and lead.lstrip().startswith('> **הערה למטיילים')
                    and 'המעקף טרם אומת' in lead and 'התחילו בתחנה 3' in lead,
                    f'{eid}: missing access notice before map and navigation')
        else:
            entry['gaps'] = []
        entry.update(publication_status='published', implementation_status='implemented',
                     research_status='reviewed')
    for eid, entry in known.items():
        if entry['publication_status'] != 'draft':
            continue
        path = safe_path(root, entry['path'])
        if path.is_file():
            meta, _ = frontmatter(path.read_text(encoding='utf-8'))
            require(meta.get('draft') is True, f'{eid}: a draft was not approved for publication')
    return catalog if active else None


@contextmanager
def effective_catalog_path(root, fallback):
    """Give the existing CLI a temporary materialized catalog; never put it in Git."""
    state = public_catalog(root)
    if state is None:
        yield fallback
        return
    cache = root / '.work'
    cache.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix='effective-release-', dir=cache) as directory:
        path = Path(directory) / 'catalog.json'
        path.write_text(json.dumps(state, ensure_ascii=False) + '\n', encoding='utf-8')
        yield path.relative_to(root).as_posix()
