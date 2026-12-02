"""Read-only link and orphan diagnostics for the travel vault."""
from collections import defaultdict
from pathlib import PurePosixPath
import posixpath
from urllib.parse import unquote, urlsplit

from .common import is_private, safe_path, walk_files
from .markdown import norm, parse, slug


def audit_links(root, catalog, public_roots, include_drafts=False):
    tracked = {row['path']: row for row in catalog['entries']}
    docs = {}
    paths = defaultdict(set)
    names = defaultdict(set)
    hidden = set()
    issues = []
    for folder in sorted(public_roots):
        base = safe_path(root, folder)
        for relative, file in walk_files(root, base):
            paths[norm(relative)].add(relative)
            if is_private(relative):
                hidden.add(relative)
                continue
            if file.suffix == '.md':
                doc = parse(relative, file.read_text(encoding='utf-8-sig'))
                docs[relative] = doc
                key = relative.removesuffix('.md')
                paths[norm(key)].add(relative)
                for alias in {PurePosixPath(key).name, *doc.terms, *tracked.get(relative, {}).get('aliases', [])}:
                    names[norm(alias)].add(relative)
                row = tracked.get(relative)
                draft = (row is not None and
                         (row['publication_status'] not in {'published', 'eligible'}
                          or row['research_status'] == 'blocked'))
                if draft or doc.meta.get('draft') is True or is_private(relative, doc.meta):
                    hidden.add(relative)
            else:
                names[norm(PurePosixPath(relative).name)].add(relative)

    for key, targets in sorted(paths.items()):
        if len(targets) > 1:
            issues.append(dict(path=key, kind='ambiguous_path', targets=sorted(targets)))

    inbound = set()
    for path, doc in sorted(docs.items()):
        if path in hidden and (not include_drafts or is_private(path, doc.meta)):
            continue
        for link in doc.links:
            kind, target = resolve_link(path, link, paths, names)
            if kind == 'external':
                continue
            if kind == 'resolved':
                if target in hidden and path not in hidden:
                    kind = 'link_to_draft_or_private'
                elif not valid_fragment(docs.get(target), link):
                    kind = 'missing_anchor'
                elif path not in hidden and target != path:
                    inbound.add(target)
            if kind != 'resolved':
                issues.append(dict(path=path, line=link.line, kind=kind, link=link.target, target=target))
    orphans = sorted(path for path in docs.keys() - hidden - inbound
                     if path.split('/')[0] != '00-Index')
    return dict(status='fail' if issues else 'pass', published_notes=len(docs.keys() - hidden),
                blockers=issues, orphans=orphans)


def resolve_link(source, link, paths, names):
    try:
        url = urlsplit(link.target)
    except ValueError:
        return 'invalid_target', None
    if url.scheme or url.netloc:
        return 'external', None
    target = unquote(url.path)
    if not target:
        return ('resolved', source) if url.fragment else ('empty_target', None)
    if '\\' in target or any(ord(char) < 32 for char in target):
        return 'invalid_target', None
    if link.syntax == 'wiki' and '/' not in target:
        choices = names.get(norm(target.removesuffix('.md')), set())
    else:
        relative = posixpath.normpath(posixpath.join(posixpath.dirname(source), target))
        if target.startswith('/'):
            candidates = [posixpath.normpath(target.lstrip('/'))]
        elif link.syntax == 'wiki' and not target.startswith(('./', '../')):
            candidates = [posixpath.normpath(target), relative]
        else:
            candidates = [relative]
        choices = set()
        for candidate in candidates:
            if candidate == '..' or candidate.startswith('../'):
                return 'invalid_target', None
            choices = paths.get(norm(candidate), set())
            if choices:
                break
        if not choices and '/' not in target and link.syntax in {'markdown', 'reference'}:
            choices = names.get(norm(target.removesuffix('.md')), set())
    if len(choices) == 1:
        return 'resolved', next(iter(choices))
    if choices:
        return 'ambiguous_target', sorted(choices)
    if any(part.casefold() in {'private', 'templates'} for part in target.split('/')):
        return 'link_to_draft_or_private', target
    return 'missing_target', None


def valid_fragment(doc, link):
    fragment = unquote(urlsplit(link.target).fragment)
    if not fragment or doc is None:
        return True
    if fragment.startswith('^'):
        return norm(fragment[1:]) in doc.blocks
    return (norm(fragment) in doc.anchors or
            (link.syntax == 'wiki' and (norm(fragment) in doc.headings or slug(fragment) in doc.anchors)))
