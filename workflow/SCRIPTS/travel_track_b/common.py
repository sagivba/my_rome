"""Shared validation and filesystem primitives for the travel workflow."""
import json
import math
from hashlib import sha256 as digest
import os
from pathlib import Path, PurePosixPath
import tempfile

from jsonschema import Draft202012Validator, FormatChecker
import yaml

PACKAGE = Path(__file__).resolve().parents[2]

class Invalid(ValueError):
    pass

def require(ok, message):
    if not ok:
        raise Invalid(message)

def unique(rows, key, label):
    out = {}
    for row in rows:
        require(row[key] not in out, f'{label}: duplicate {row[key]}')
        out[row[key]] = row
    return out

def read_json(path):
    def pairs(items):
        out = {}
        for key, value in items:
            require(key not in out, f'{path}: duplicate JSON key {key}')
            out[key] = value
        return out
    def invalid_number(value):
        raise Invalid(f'invalid JSON number {value}')
    def finite_float(value):
        result = float(value)
        return result if math.isfinite(result) else invalid_number(value)

    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=pairs,
                      parse_constant=invalid_number, parse_float=finite_float)

def load(path, schema):
    obj = read_json(path)
    spec = json.loads((PACKAGE/'SCHEMAS'/(schema+'.schema.json')).read_text())
    errors = sorted(Draft202012Validator(spec,format_checker=FormatChecker()).iter_errors(obj),key=lambda e:str(e.json_path))
    require(not errors,'\n'.join(f'{path}:{e.json_path}: {e.message}' for e in errors))
    return obj

def safe_path(root, relative, *, allow_case_variants=False):
    p = PurePosixPath(relative)
    require(not p.is_absolute() and '\\' not in relative and ':' not in relative and all(x not in ('','.','..') for x in relative.split('/')),f'unsafe path: {relative}')
    current = root.resolve(strict=True)
    for part in p.parts:
        require(not current.exists() or current.is_dir(),f'parent is not a directory: {current}')
        if current.is_dir() and not allow_case_variants:
            matches = [x.name for x in current.iterdir() if x.name.casefold()==part.casefold()]
            require(not matches or matches==[part],f'case collision: {relative}')
        current = current/part
        require(not current.is_symlink(),f'symlink rejected: {current}')
    require(current.resolve().is_relative_to(root.resolve()),f'outside root: {relative}')
    return current

def atomic_write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='.travel-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name): os.unlink(name)

def json_bytes(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')

class UniqueYamlLoader(yaml.SafeLoader):
    pass

def strict_mapping(loader, node):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        require(isinstance(key, str), 'YAML mapping keys must be strings')
        require(key not in mapping, f'duplicate YAML key: {key}')
        mapping[key] = loader.construct_object(value_node)
    return mapping

UniqueYamlLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,strict_mapping)


def frontmatter(text):
    """Return parsed metadata for a Markdown note with optional front matter."""
    lines = text.splitlines()
    if not lines or lines[0] != '---':
        return {}, 0
    for i, line in enumerate(lines[1:], 1):
        if line in ('---', '...'):
            meta = yaml.load('\n'.join(lines[1:i]), Loader=UniqueYamlLoader)
            require(meta is None or isinstance(meta, dict), 'front matter must be a mapping')
            return meta or {}, i + 1
    raise Invalid('unclosed front matter')


def is_research_draft(path):
    parts = [part.casefold() for part in PurePosixPath(path).parts]
    return any(parts[i:i + 2] == ['content-planning', 'drafts']
               for i in range(len(parts) - 1))


def is_private(path, meta=None):
    meta = meta or {}
    return (is_research_draft(path) or any(part.casefold() in {'private', 'templates'} or part.startswith('.')
                for part in PurePosixPath(path).parts)
            or meta.get('private') is True or meta.get('publish') is False
            or meta.get('visibility') == 'private')


def walk_files(root, base, *, allow_case_variants=False):
    """Walk a trusted subtree; case variants are only needed for generated redirects."""
    def stop_on_error(error):
        raise error

    if not base.exists():
        return
    require(base.is_dir(), f'expected directory: {base}')
    root = root.resolve(strict=True)
    for folder, dirs, files in os.walk(base, followlinks=False, onerror=stop_on_error):
        for name in sorted(dirs + files):
            path = Path(folder) / name
            relative = path.relative_to(root).as_posix()
            safe_path(root, relative, allow_case_variants=allow_case_variants)
            if name in files:
                require(path.is_file(), f'not a regular file: {relative}')
                yield relative, path
        dirs.sort()


def sha256(data):
    return digest(data).hexdigest()
