"""Markdown parser adapted from My Jerusalem audit_internal_links.py."""
from collections import Counter
from dataclasses import dataclass, field
import re
import unicodedata
from urllib.parse import unquote

from .common import frontmatter

WIKI = re.compile(r'(?<!\\)(!?\[\[([^\]\n]+)\]\])')
# Supports nested parentheses in URLs, escaped characters, angle-bracket destinations and reference links.
INLINE = re.compile(r'(?<![\\\[])!?\[((?:\\.|[^\[\]\\]|\[[^\]\n]*\])*)\]\((<[^>\n]+>|(?:\\.|[^()\s\\]|\((?:\\.|[^()\\]|\([^()]*\))*\))+|)(?:[ \t]+(?:"[^"\n]*"|\'[^\'\n]*\'|\([^()\n]*\)))?[ \t]*\)')
REFDEF = re.compile(r'^ {0,3}\[([^\]\n]+)\]:\s*(<[^>]+>|\S+)')
AUTOLINK = re.compile(r'<((?:https?://|//)[^<>\s]+)>', re.I)
REFUSE = re.compile(r'(?<![\\\[])!?\[([^\[\]\n]+)\](?:\[([^\]\n]*)\])?')
ATX = re.compile(r'^ {0,3}(#{1,6})\s+(.+?)(?:[ \t]+#+)?[ \t]*$')
ANCHOR = re.compile(r'\b(?:id|name)\s*=\s*[\'\"]([^\'\"]+)[\'\"]', re.I)
BLOCK = re.compile(r'(?:^|\s)\^([\w-]+)\s*$')

@dataclass
class Link:
    line: int
    target: str
    syntax: str
    label: str = ''
    image: bool = False

@dataclass
class Doc:
    path: str
    meta: dict
    headings: set[str] = field(default_factory=set)
    anchors: set[str] = field(default_factory=set)
    blocks: set[str] = field(default_factory=set)
    links: list[Link] = field(default_factory=list)
    terms: set[str] = field(default_factory=set)


def norm(value):
    return unicodedata.normalize('NFC', unquote(str(value))).casefold().strip()


def slug(value):
    value = unicodedata.normalize('NFC', value).lower().strip()
    value = re.sub(r'!?\[\[([^\]]+)\]\]', lambda m: m[1].split('|')[-1], value)
    value = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', value)
    value = re.sub(r'<[^>]*>', '', value)
    return re.sub(r'\s', '-', ''.join(c for c in value if c in '-_ ' or c.isspace() or unicodedata.category(c)[0] in 'LMN'))


def mask(pattern, text, flags=0):
    return re.sub(pattern, lambda m: ''.join('\n' if x == '\n' else ' ' for x in m[0]), text, flags=flags)


def cleaned(lines, offset):
    output = [''] * offset
    fence = None
    for line in lines[offset:]:
        match = re.match(r'^ {0,3}(?:> *)?(`{3,}|~{3,})', line)
        if fence:
            if (match and match[1][0] == fence[0] and len(match[1]) >= fence[1]
                    and not line[match.end():].strip()):
                fence = None
            output.append('')
            continue
        if match:
            fence = (match[1][0], len(match[1]))
            output.append('')
            continue
        output.append(mask(r'(?<!`)(`+)(?!`).*?\1(?!`)', line))
    return mask(r'<!--.*?(?:-->|\Z)|%%.*?(?:%%|\Z)', '\n'.join(output), re.S).split('\n')


def parse(path, text):
    lines = text.splitlines()
    meta, offset = frontmatter(text)
    body = cleaned(lines, offset)
    d = Doc(path, meta)
    defs, duplicates = {}, Counter()
    for i, line in enumerate(body, 1):
        m = REFDEF.match(line)
        if m and not m[1].startswith('^'):
            defs.setdefault(' '.join(m[1].casefold().split()), m[2].strip('<>'))
        h = ATX.match(line)
        title = h[2] if h else None
        if not title and i > 1 and re.fullmatch(r' {0,3}(?:=+|-+)\s*', line) and body[i-2].strip():
            prev = body[i-2].strip()
            if not prev.startswith(('-', '#', '|', '>')):
                title = prev
        if title:
            d.headings.add(norm(title))
            base = slug(title)
            n = duplicates[base]; duplicates[base] += 1
            d.anchors.add(base if not n else f'{base}-{n}')
        d.anchors.update(norm(x) for x in ANCHOR.findall(line))
        b = BLOCK.search(line)
        if b: d.blocks.add(norm(b[1]))
    terms = [meta.get(k) for k in ('title', 'name_he', 'name')]
    for k in ('aliases', 'alias'):
        v = meta.get(k, [])
        terms.extend(v if isinstance(v, list) else [v])
    first_h1 = next((m[2] for line in body if (m := ATX.match(line)) and len(m[1]) == 1), None)
    terms.append(first_h1)
    d.terms = {unicodedata.normalize('NFC', v.strip()) for v in terms if isinstance(v, str) and v.strip()}
    for i, line in enumerate(body, 1):
        if REFDEF.match(line): continue
        work = line
        for m in WIKI.finditer(line):
            raw = m[2].replace('\\|', '|')
            target, _, label = raw.partition('|')
            d.links.append(Link(i, target.strip(), 'wiki', label, m[1].startswith('!')))
        work = mask(WIKI, work)
        for m in INLINE.finditer(work):
            d.links.append(Link(i, m[2].strip('<>'), 'markdown', m[1], m[0].startswith('!')))
        work = mask(INLINE, work)
        for m in AUTOLINK.finditer(work):
            d.links.append(Link(i, m[1], 'autolink'))
        work = mask(AUTOLINK, work)
        matches = list(REFUSE.finditer(work))
        for m in matches:
            if m[1].startswith('^'): continue
            key = ' '.join((m[2] or m[1]).casefold().split())
            if key in defs:
                d.links.append(Link(i, defs[key], 'reference', m[1], m[0].startswith('!')))
    d.links.sort(key=lambda l: l.line)
    return d
