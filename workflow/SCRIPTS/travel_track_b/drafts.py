"""Local preservation of non-approved Q2 research; not an approval source."""

import json
import re
from pathlib import PurePosixPath

from .common import atomic_write, frontmatter, is_private, json_bytes, load, require, safe_path, sha256, unique

DRAFTS = 'content-planning/drafts'
BATCH = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,95}')
TEXT_TYPES = {'.md', '.txt', '.json', '.csv', '.tsv', '.geojson', '.gpx', '.kml', '.xml', '.log'}
BINARY_TYPES = {'.png', '.jpg', '.jpeg', '.webp', '.pdf'}
MAX_BYTES = 16 * 1024 * 1024
# Defense in depth, not a substitute for the rights/privacy review of the exact bytes.
SENSITIVE = re.compile(
    r'-----BEGIN [^-\r\n]*PRIVATE KEY-----|'
    r'(?i:\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|password|authorization)'
    r'["\x27]?\s*[:=]\s*["\x27]?(?:bearer\s+)?[^\s"\x27,;}]+|'
    r'[?&](?:sig|token|x-amz-signature|x-goog-signature)=|'
    r'https?://[^/\s@]+:[^/\s@]+@)|'
    r'\b(?:gh[pousr]_[A-Za-z0-9_]{16,}|AKIA[A-Z0-9]{16})\b'
)


def batch_path(root, batch):
    require(BATCH.fullmatch(batch), 'unsafe draft batch ID')
    return safe_path(root, f'{DRAFTS}/batches/{batch}.json')


def object_path(root, digest):
    require(re.fullmatch(r'[0-9a-f]{64}', digest), 'invalid draft object digest')
    return safe_path(root, f'{DRAFTS}/objects/{digest[:2]}/{digest}')


def checked_text(data, *, markdown=False):
    require(len(data) <= MAX_BYTES, 'draft input exceeds the text size limit')
    text = data.decode('utf-8-sig')
    require(not any(ord(c) < 32 and c not in '\t\r\n' for c in text),
            'non-text draft payload')
    require(not SENSITIVE.search(text), 'possible secret or signed URL; do not archive')
    if markdown:
        require(not is_private('note.md', frontmatter(text)[0]), 'private Markdown payload')
    return text


def binary_signature(data, suffix):
    if suffix == '.png':
        return data.startswith(b'\x89PNG\r\n\x1a\n')
    if suffix in {'.jpg', '.jpeg'}:
        return data.startswith(b'\xff\xd8\xff')
    if suffix == '.webp':
        return data.startswith(b'RIFF') and data[8:12] == b'WEBP'
    if suffix == '.pdf':
        return data.startswith(b'%PDF-')
    return False


def read_payload(path):
    require(path.is_file(), 'reviewed artifact missing or not a regular file')
    require(path.stat().st_size <= MAX_BYTES, 'draft input exceeds the text size limit')
    return path.read_bytes()


def read_reviewed_artifact(path, relative, binary_reviewed):
    data = read_payload(path)
    suffix = PurePosixPath(relative).suffix.casefold()
    if suffix in BINARY_TYPES:
        require(binary_reviewed and binary_signature(data, suffix),
                'opaque evidence needs explicit binary review and matching format')
        # Triage plaintext secrets only; the reviewer checks embedded/compressed data and metadata.
        require(not SENSITIVE.search(data.decode('latin-1')), 'possible secret in binary evidence')
        return data
    require(suffix in TEXT_TYPES and not binary_reviewed,
            'unsupported artifact format or inappropriate binary attestation')
    checked_text(data, markdown=suffix == '.md')
    if suffix in {'.json', '.geojson'}:
        def mapping(pairs):
            result = dict(pairs)
            require(len(result) == len(pairs), 'duplicate JSON key in evidence')
            return result

        stack = [json.loads(data.decode('utf-8-sig'), object_pairs_hook=mapping)]
        while stack:
            value = stack.pop()
            if isinstance(value, dict):
                require(not is_private('evidence.json', value), 'private JSON payload')
                stack.extend(value.values())
            elif isinstance(value, list):
                stack.extend(value)
    return data


def validate_archive(root, batch):
    receipt = load(batch_path(root, batch), 'Q2_DRAFT_RECEIPT')
    require(receipt['batch_id'] == batch, 'draft receipt batch mismatch')
    scope = set(receipt['scope_ids'])
    approved = set(receipt['decision']['approved_ids'])
    units = unique(receipt['units'], 'entry_id', 'draft units')
    require(approved <= scope and units.keys() == scope - approved, 'draft receipt coverage mismatch')
    artifacts = unique(receipt['artifacts'], 'artifact_id', 'draft artifacts')
    digests = set(receipt['metadata'].values())
    for unit in units.values():
        if unit['block_sha256']:
            digests.add(unit['block_sha256'])
    for a in artifacts.values():
        require(set(a['entry_ids']) <= scope and set(a['entry_ids']) & units.keys(),
                'draft artifact outside non-approved scope')
        if a['disposition'] == 'retain':
            digests.add(a['sha256'])
    for digest in sorted(digests):
        path = object_path(root, digest)
        require(path.is_file() and sha256(read_payload(path)) == digest,
                'missing or modified draft object')
    for artifact in artifacts.values():
        if artifact['disposition'] == 'retain':
            read_reviewed_artifact(object_path(root, artifact['sha256']), artifact['path'],
                                   artifact.get('binary_reviewed', False))
    metadata = receipt['metadata']
    manifest = load(object_path(root, metadata['manifest']), '05B-07_RESEARCH_MANIFEST')
    review = load(object_path(root, metadata['review']), 'Q1-Q5_REVIEW')
    load(object_path(root, metadata['findings']), 'Q1-Q5_FINDINGS')
    require(manifest['batch_id'] == batch and manifest['base_commit'] == receipt['base_commit']
            and review['stage'] == 'Q2' and review['input_sha256'] == receipt['input_sha256']
            and scope == set(manifest['scope_entry_ids']) == set(review['scope_ids'])
            and receipt['decision']['scope_count'] == len(scope),
            'draft receipt disagrees with its source metadata')
    results = unique(manifest['results'], 'entry_id', 'archived manifest')
    require(results.keys() == scope and all(
        bool(unit['block_sha256']) == results[eid]['has_block'] and unit['gaps'] == results[eid]['gaps']
        for eid, unit in units.items()), 'draft unit disagrees with its manifest')
    return receipt


def require_archive(root, manifest, review, decision):
    receipt = validate_archive(root, manifest['batch_id'])
    require(receipt['base_commit'] == manifest['base_commit']
            and receipt['input_sha256'] == review['input_sha256']
            and receipt['metadata']['review'] == sha256(json_bytes(review))
            and receipt['metadata']['manifest'] == sha256(json_bytes(manifest))
            and receipt['decision'] == decision,
            'draft receipt does not match this evaluated Q2; preserve this revision first')


def preserve(root, manifest, markdown, review, findings, decision, inventory, apply):
    scope = set(manifest['scope_entry_ids'])
    approved = set(decision['approved_ids'])
    rejected = scope - approved
    batch = manifest['batch_id']
    target = batch_path(root, batch)
    require(inventory['batch_id'] == batch
            and inventory['input_sha256'] == review['input_sha256']
            and inventory['review_sha256'] == sha256(json_bytes(review))
            and inventory['findings_sha256'] == sha256(json_bytes(findings)),
            'disclosure review is not for these exact Q2 inputs')
    require(set(inventory['resume']) == rejected, 'resume notes must match all non-approved IDs')
    unique(findings['findings'], 'finding_id', 'Q2 findings')
    require(all(f['gate'] == 'Q2' and f['entry_id'] in scope
                and f['base_commit'] == manifest['base_commit'] for f in findings['findings']),
            'findings must belong to this frozen Q2 batch and base')
    checked_text(json_bytes(inventory))
    checked_text(markdown.encode('utf-8'), markdown=True)
    if not rejected:
        require(not inventory['artifacts'], 'no artifacts expected for a fully approved batch')
        return dict(status='unchanged', batch_id=batch, draft_count=0)

    payloads = {}

    def add(data, *, binary=False):
        if not binary:
            checked_text(data)
        digest = sha256(data)
        payloads.setdefault(digest, data)
        return digest

    metadata = {name: add(json_bytes(value)) for name, value in
                [('manifest', manifest), ('review', review), ('findings', findings)]}
    # The existing CLI has already strictly checked block boundaries, IDs and scope.
    # Keep original headings and content rather than generating a second authoring file.
    raw_blocks = {m[1]: m[0].encode('utf-8') for m in re.finditer(
        r'^<!-- entry:([A-Z]+-[0-9]+) -->\n.*?^<!-- end:\1 -->(?:\n|$)',
        markdown, re.MULTILINE | re.DOTALL)}
    results = {r['entry_id']: r for r in manifest['results']}
    require(set(raw_blocks) == {eid for eid, r in results.items() if r['has_block']},
            'draft block extraction disagrees with manifest')
    statuses = {row['entry_id']: row for row in decision['backlog']}
    units = []
    for eid in sorted(rejected):
        data = raw_blocks.get(eid)
        if data:
            # Also check private metadata at the start of the block body.
            checked_text(b'\n'.join(data.splitlines()[2:-1]).lstrip(), markdown=True)
        units.append(dict(entry_id=eid,
                          status=statuses.get(eid, {}).get('status', 'held_by_gate'),
                          gaps=results[eid]['gaps'], resume=inventory['resume'][eid],
                          block_sha256=add(data) if data else None))

    artifact_rows = unique(inventory['artifacts'], 'artifact_id', 'draft inventory')
    artifacts = []
    seen_paths = set()
    for key in sorted(artifact_rows):
        row = artifact_rows[key]
        ids = set(row['entry_ids'])
        require(ids <= scope and ids & rejected, 'artifact must support a non-approved unit')
        if row['disposition'] == 'withhold':
            # No path, digest or unsafe payload is read or stored for excluded material.
            artifacts.append(row)
            continue
        relative = row['path']
        parts = PurePosixPath(relative).parts
        require(len(parts) >= 3 and parts[0] == 'content-planning'
                and parts[1].casefold() != 'drafts' and not is_private(relative),
                'reviewed artifact must be in the non-public evidence handoff, outside the draft store')
        require(relative.casefold() not in seen_paths, 'duplicate artifact path; combine its associated IDs')
        seen_paths.add(relative.casefold())
        path = safe_path(root, relative)
        binary = row.get('binary_reviewed', False)
        data = read_reviewed_artifact(path, relative, binary)
        require(sha256(data) == row['sha256'], 'artifact changed after disclosure review')
        add(data, binary=binary)
        artifacts.append(row)

    receipt = dict(schema_version=1, batch_id=batch, base_commit=manifest['base_commit'],
                   scope_ids=sorted(scope), input_sha256=review['input_sha256'], metadata=metadata,
                   decision=decision, units=units, artifacts=artifacts,
                   reviewer=inventory['reviewer'])
    encoded = json_bytes(receipt)
    checked_text(encoded)
    if target.exists():
        require(target.is_file() and target.read_bytes() == encoded,
                'conflicting existing draft batch; preserve a separately identified revision')
    stored = {}
    for digest, data in payloads.items():
        path = object_path(root, digest)
        if path.exists():
            require(path.is_file() and path.read_bytes() == data, 'existing draft object changed')
        else:
            stored[path] = data
    if apply:
        # Publish the local receipt last. Interrupted object writes are reusable only by exact digest.
        for path, data in stored.items():
            atomic_write(path, data)
        if not target.exists():
            atomic_write(target, encoded)
        validate_archive(root, batch)
    return dict(status='preserved' if apply else 'preview', batch_id=batch,
                gate_status=decision['status'], draft_count=len(units),
                retained_artifacts=sum(a['disposition'] == 'retain' for a in artifacts),
                withheld_artifacts=sum(a['disposition'] == 'withhold' for a in artifacts),
                new_objects=len(stored), receipt=target.relative_to(root).as_posix())
