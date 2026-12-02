"""Import reviewed remote images with byte-guarded rollback and recovery."""
from base64 import b64decode, b64encode
from copy import deepcopy
from datetime import date
import re
from urllib.parse import urlsplit

import yaml

from .common import (UniqueYamlLoader, atomic_write, frontmatter, json_bytes,
                     load, read_json, require, safe_path, sha256)
from .markdown import cleaned

REGISTRY = 'assets/licenses/images.yml'
JOURNAL = '.travel-cli-image-journal.json'
LICENSE = re.compile(r'CC (BY|BY-SA) (1\.0|2\.0|2\.5|3\.0|4\.0)')
FIELDS = ('entry_id', 'page', 'image_url', 'alt', 'creator', 'source_url', 'license',
          'license_url', 'verification_date', 'reviewer', 'page_sha256', 'media_type')
EVIDENCE = {'identification', 'availability', 'license'}


def validate_candidate(root, item):
    require(isinstance(item, dict), 'candidate must be a JSON object')
    for key in FIELDS:
        value = item.get(key)
        require(isinstance(value, str) and value.strip() == value and value
                and all(ord(char) >= 32 for char in value),
                f'invalid candidate field: {key}')
    for key in ('attribution', 'modifications'):
        if key in item:
            require(isinstance(item[key], str) and item[key].strip()
                    and all(ord(char) >= 32 for char in item[key]), f'invalid {key}')
    require(item.get('q2_status') == 'approved', 'Q2 approval required')
    require(item['media_type'] in {'photo', 'illustration', 'ai_illustration'}, 'invalid media_type')
    verified = date.fromisoformat(item['verification_date'])
    require(verified.isoformat() == item['verification_date'], 'verification date must use YYYY-MM-DD')
    require(re.fullmatch('[0-9a-f]{64}', item['page_sha256']), 'invalid page SHA256')
    for key in ('image_url', 'source_url', 'license_url'):
        value = item[key]
        url = urlsplit(value)
        require(url.scheme in {'http', 'https'} and url.hostname and url.username is None
                and not any(char.isspace() or char in '<>\\\"' for char in value),
                f'invalid {key}')
    require(item['image_url'] != item['source_url'], 'image and original source URLs must be distinct')
    license_url = urlsplit(item['license_url'])
    match = LICENSE.fullmatch(item['license'])
    if match:
        expected = '/licenses/' + match[1].lower() + '/' + match[2]
    else:
        expected = {'CC0 1.0': '/publicdomain/zero/1.0',
                    'Public Domain': '/publicdomain/mark/1.0'}.get(item['license'])
    require(expected and license_url.netloc.casefold() == 'creativecommons.org'
            and re.fullmatch(re.escape(expected) + r'(?:/|/deed(?:\.[a-zA-Z-]+)?)?',
                             license_url.path) and not license_url.query and not license_url.fragment,
            'license/version and Creative Commons license URL do not match policy')
    evidence = item.get('evidence')
    require(isinstance(evidence, dict) and evidence.keys() == EVIDENCE,
            'identification, availability and license evidence required')
    availability = evidence['availability']
    require(isinstance(availability, dict) and
            all(type(availability.get(key)) is int and 200 <= availability[key] < 300
                for key in ('source_http', 'image_http')) and
            isinstance(availability.get('content_type'), str) and
            re.fullmatch(r'image/[a-zA-Z0-9.+-]+', availability['content_type']),
            'availability evidence must record successful image and source HTTP responses and image MIME')
    for kind, record in evidence.items():
        require(isinstance(record, dict) and isinstance(record.get('path'), str)
                and isinstance(record.get('summary'), str) and record['summary'].strip(),
                f'invalid {kind} evidence')
        require(record['path'].startswith('content-planning/'), 'evidence must be in content-planning/')
        path = safe_path(root, record['path'])
        require(path.is_file(), f'missing {kind} evidence: {record["path"]}')
        data = path.read_bytes()
        require(data and sha256(data) == record.get('sha256'), f'{kind} evidence changed or empty')


def registry_data(text):
    data = yaml.load(text, Loader=UniqueYamlLoader)
    require(isinstance(data, dict) and isinstance(data.get('images'), list), 'invalid image registry')
    pairs = set()
    for row in data['images']:
        require(isinstance(row, dict) and all(isinstance(row.get(key), str) and row[key].strip()
                for key in ('page', 'image_url')), 'invalid image registry record')
        pair = row['page'].casefold(), row['image_url']
        require(pair not in pairs, 'duplicate registry page and URL')
        pairs.add(pair)
    return data


def append_registry(text, data, record):
    # Preserve existing bytes and comments. Only extend the top-level images sequence.
    tree = yaml.compose(text, Loader=UniqueYamlLoader)
    key, sequence = next((key, value) for key, value in tree.value if key.value == 'images')
    require(key.start_mark.column == 0, 'unsupported registry indentation')
    newline = '\r\n' if '\r\n' in text else '\n'
    indent = sequence.start_mark.column if not sequence.flow_style else 2
    dumped = yaml.safe_dump([record], allow_unicode=True, sort_keys=False, width=100000)
    addition = ''.join(' ' * indent + line + newline for line in dumped.splitlines())
    if sequence.flow_style:
        require(not sequence.value, 'nonempty flow sequence requires manual registry integration')
        start, end = sequence.start_mark.index, sequence.end_mark.index
        line_end = text.find('\n', end)
        if line_end == -1:
            line_end = len(text)
        suffix = text[end:line_end].rstrip('\r')
        require(not suffix.strip() or suffix.lstrip().startswith('#'), 'unsupported empty registry layout')
        updated = text[:start].rstrip(' ') + ((' ' + suffix.lstrip()) if suffix.strip() else '')
        updated += newline + addition + text[line_end + 1:]
    else:
        # Insert at the end of the last sequence item, before the next top-level key.
        end = sequence.end_mark.index
        require(not text[text.rfind('\n', 0, end) + 1:end].strip(), 'unsupported registry layout')
        prefix = text[:end]
        updated = prefix + ('' if prefix.endswith('\n') else newline) + addition + text[end:]
    expected = dict(data, images=[*data['images'], record])
    require(registry_data(updated) == expected, 'registry append does not preserve original records')
    return updated


def page_addition(item):
    def escape(value):
        return re.sub(r'([\\`*_\[\]<>!&~])', r'\\\1', value)

    label = 'איור שנוצר באמצעות AI · ' if item['media_type'] == 'ai_illustration' else ''
    credit = escape(item.get('attribution', item['creator']))
    modification = f" · שינויים: {escape(item['modifications'])}" if 'modifications' in item else ''
    return (f"![{escape(item['alt'])}](<{item['image_url']}>)\n\n"
            f"{label}{credit} · "
            f"[מקור](<{item['source_url']}>) · "
            f"[{item['license']}](<{item['license_url']}>)"
            f"{modification}")


def image_plan(root, row, item):
    require(row['path'] == item['page'] and row['implementation_status'] == 'implemented',
            'candidate must name the exact implemented catalog page')
    page = safe_path(root, row['path'])
    registry = safe_path(root, REGISTRY)
    before = page.read_bytes()
    text = before.decode('utf-8-sig')
    meta, offset = frontmatter(text)
    require(meta.get('entry_id') == row['id'], 'page front matter ID mismatch')
    old_registry = registry.read_bytes()
    registry_text = old_registry.decode('utf-8')
    data = registry_data(registry_text)
    record = {key: item[key] for key in FIELDS if key != 'page_sha256'}
    record.update({key: item[key] for key in ('attribution', 'modifications') if key in item})
    record.update(q2_status='approved', evidence=item['evidence'])
    insertion = page_addition(item)
    newline = '\r\n' if '\r\n' in text else '\n'
    insertion = insertion.replace('\n', newline)
    existing = [record for record in data['images'] if record['image_url'] == item['image_url']]
    if existing:
        require(existing == [record] and text.count(insertion) == 1
                and row['image_status'] == 'verified',
                'image URL already registered or prior attribution/state changed')
        return []
    require(item['image_url'] not in text, 'image already appears on page without exact registry record')
    require(sha256(before) == item['page_sha256'], 'page changed since image handoff')
    lines = text.splitlines(keepends=True)
    body = cleaned(text.splitlines(), offset)
    source_sections = [i for i, line in enumerate(body) if line.rstrip() == '## מקורות']
    # Insert just after front matter if there is no sources heading (safe even with an open fence).
    index = source_sections[-1] if source_sections else offset
    lines.insert(index, newline + insertion + newline * 2)
    encoding = 'utf-8-sig' if before.startswith(b'\xef\xbb\xbf') else 'utf-8'
    new_registry = append_registry(registry_text, data, record).encode('utf-8')
    return [(page, before, ''.join(lines).encode(encoding)), (registry, old_registry, new_registry)]


def import_image(root, catalog_path, catalog, item, apply):
    validate_candidate(root, item)
    row = next((row for row in catalog['entries'] if row['id'] == item['entry_id']), None)
    require(row is not None, f'unknown entry ID: {item["entry_id"]}')
    changes = image_plan(root, row, item)
    if changes and row['image_status'] != 'verified':
        before = catalog_path.read_bytes()
        updated = deepcopy(catalog)
        next(entry for entry in updated['entries'] if entry['id'] == row['id'])['image_status'] = 'verified'
        changes.append((catalog_path, before, json_bytes(updated)))
    if apply and changes:
        commit_image(root, row['path'], catalog_path, changes)
    return dict(id=row['id'], action='import' if changes else 'unchanged',
                mode='apply' if apply else 'dry-run', external_verification=False,
                files=[dict(path=path.relative_to(root).as_posix(), before=sha256(before), after=sha256(after))
                       for path, before, after in changes])


def commit_image(root, page, catalog_path, changes):
    journal_path = safe_path(root, JOURNAL)
    require(not journal_path.exists(), 'pending image transaction; use recover-images')
    for path, before, _ in changes:
        require(path.read_bytes() == before, f'{path.name} changed before apply')
    journal = dict(version=1, page=page, catalog=catalog_path.relative_to(root).as_posix(),
                   changes=[dict(path=path.relative_to(root).as_posix(),
                                 before=b64encode(before).decode('ascii'),
                                 after_sha256=sha256(after))
                            for path, before, after in changes])
    atomic_write(journal_path, json_bytes(journal))
    try:
        for path, before, after in changes:
            require(path.read_bytes() == before, f'{path.name} changed during apply')
            atomic_write(path, after)
        journal_path.unlink()
    except Exception:
        recover_images(root, catalog_path, True)
        raise


def recover_images(root, catalog_path, apply):
    journal_path = safe_path(root, JOURNAL)
    if not journal_path.exists():
        return dict(action='unchanged', files=[])
    journal = read_json(journal_path)
    require(isinstance(journal, dict) and journal.get('version') == 1
            and journal.get('catalog') == catalog_path.relative_to(root).as_posix(),
            'invalid image transaction journal or catalog mismatch')
    page = journal.get('page')
    require(isinstance(page, str) and page.endswith('.md') and page != journal['catalog'],
            'invalid journal page')
    entries = load(catalog_path, '04_CATALOG')['entries']
    require(any(row['path'] == page for row in entries), 'journal page is outside catalog')
    changes = journal.get('changes')
    require(isinstance(changes, list) and all(isinstance(row, dict) for row in changes)
            and [row.get('path') for row in changes] in ([page, REGISTRY], [page, REGISTRY, journal['catalog']]),
            'unexpected journal paths')
    rollback = []
    for row in changes:
        path = safe_path(root, row['path'])
        require(isinstance(row.get('before'), str) and isinstance(row.get('after_sha256'), str),
                'malformed image journal entry')
        before = b64decode(row['before'], validate=True)
        current = path.read_bytes()
        if current != before:
            require(sha256(current) == row['after_sha256'], f'manual conflict during recovery: {row["path"]}')
            rollback.append((path, before))
    if apply:
        for path, before in reversed(rollback):
            atomic_write(path, before)
        journal_path.unlink()
    return dict(action='rollback', mode='apply' if apply else 'dry-run',
                files=[path.relative_to(root).as_posix() for path, _ in rollback])
