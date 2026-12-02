"""Render the catalog's public index without replacing hand-written notes."""
from pathlib import PurePosixPath
import posixpath
import re

from .common import atomic_write, frontmatter, is_private, require, safe_path, sha256

MARKER = re.compile(rb'<!-- travel-index v1 sha256=([a-f0-9]{64}) -->\n')
DRAFT_HEADER = '---\ntitle: מלאי Q1\ndraft: true\ncontent_status: draft\n---\n'.encode('utf-8')
GROUPS = {'place': 'מקומות', 'topic': 'נושאים', 'person': 'אישים',
          'species': 'טבע', 'route': 'מסלולים', 'day-trip': 'טיולי יום'}


def write_index(root, catalog, output, apply, approved_ids=None):
    require(output.startswith('00-Index/') and output.endswith('.md'), 'index must be under 00-Index/')
    require(not is_private(output), 'private index path')
    if approved_ids is not None:
        require(output != '00-Index/Generated-Catalog.md', 'use a separate --output for the draft index')
    path = safe_path(root, output)
    rows = {row['path'].casefold(): row for row in catalog['entries']}
    require(output.casefold() not in rows, 'index path collides with catalog page')
    require(not path.exists() or path.is_file(), 'index destination is not a regular file')
    old = path.read_bytes() if path.is_file() else None
    if old is not None:
        known = old.removeprefix(DRAFT_HEADER) if approved_ids is not None else old
        marker = MARKER.match(known)
        require((approved_ids is None or known != old)
                and marker and known.count(b'<!-- travel-index') == 1
                and sha256(known[marker.end():]).encode() == marker[1],
                'index exists with manual content, edits, or ambiguous markers')
    groups = {kind: [] for kind in GROUPS}
    for row in rows.values():
        if approved_ids is not None:
            if row['id'] in approved_ids:
                page = safe_path(root, row['path'])
                require(page.is_file(), f"approved page missing: {row['path']}")
                meta, _ = frontmatter(page.read_text(encoding='utf-8-sig'))
                require(meta.get('entry_id') == row['id'], f"page ID mismatch: {row['path']}")
                groups[row['kind']].append(row)
            continue
        if (row['publication_status'] != 'published'
                or row['implementation_status'] != 'implemented'
                or row['research_status'] != 'reviewed'):
            continue
        page = safe_path(root, row['path'])
        require(page.is_file(), f"published page missing: {row['path']}")
        meta, _ = frontmatter(page.read_text(encoding='utf-8-sig'))
        if meta.get('draft') is True or is_private(row['path'], meta):
            continue
        require(meta.get('entry_id') == row['id'], f"page ID mismatch: {row['path']}")
        groups[row['kind']].append(row)
    lines = ['# אינדקס תוכן', '']
    for kind, label in GROUPS.items():
        if not groups[kind]:
            continue
        lines.extend([f'## {label}', ''])
        for row in sorted(groups[kind], key=lambda row: (row['path'].casefold(), row['id'])):
            target = row['path'].removesuffix('.md')
            title = ' '.join(row['name_he'].split())
            require(title, f"missing display title: {row['id']}")
            if re.search(r'[\[\]|]', title):
                # Fallback for labels that cannot be encoded safely as a WikiLink alias.
                escaped = re.sub(r'([\\`*_\[\]<>!&~])', r'\\\1', title)
                relative = posixpath.relpath(row['path'], str(PurePosixPath(output).parent))
                lines.append(f'- [{escaped}]({relative})')
            else:
                lines.append(f'- [[{target}|{title}]]')
        lines.append('')
    body = ('\n'.join(lines) + '\n').encode('utf-8')
    updated = f'<!-- travel-index v1 sha256={sha256(body)} -->\n'.encode() + body
    if approved_ids is not None:
        updated = DRAFT_HEADER + updated
    if apply and old != updated:
        require((path.read_bytes() if path.exists() else None) == old, 'index changed before apply')
        atomic_write(path, updated)
    return dict(path=output, action='unchanged' if old == updated else 'write',
                mode='apply' if apply else 'dry-run', entries=sum(map(len, groups.values())),
                sha256=sha256(updated))
