"""Audit existing Quartz output without building or modifying it."""
import html
import json
from html.parser import HTMLParser
import posixpath
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

from .common import frontmatter, is_private, read_json, require, safe_path, sha256, walk_files

ARTIFACTS = ('index.html', 'static/contentIndex.json', 'sitemap.xml', 'index.xml')


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.targets = []
        self.anchors = set()
        self.has_html = False
        self.canonical = None
        self.refresh = None
        self.noindex = False
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'html':
            self.has_html = True
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical = attrs.get('href')
        if tag == 'meta' and attrs.get('name') == 'robots':
            self.noindex = 'noindex' in (attrs.get('content') or '').lower().split(',')
        if tag == 'meta' and attrs.get('http-equiv', '').lower() == 'refresh':
            self.refresh = attrs.get('content') or ''
        for field in ('id', 'name') if tag == 'a' else ('id',):
            if attrs.get(field):
                self.anchors.add(attrs[field])
        # Quartz 5's Obsidian image wrapper keeps the authoring path on a span.
        # The browser loads the rewritten URL on the nested img element.
        image_wrapper = tag == 'span' and 'image-embed' in (attrs.get('class') or '').split()
        for key in ('href', 'src', 'poster'):
            if attrs.get(key) and not (key == 'src' and image_wrapper):
                self.targets.append(attrs[key])
        if attrs.get('srcset') and not attrs['srcset'].startswith('data:'):
            self.targets.extend(value.split()[0] for value in attrs['srcset'].split(',') if value.strip())


def variants(value):
    once = html.unescape(unquote(value))
    return {value.casefold(), once.casefold()}


def public_key(path):
    key = path.removesuffix('.md').removesuffix('.html').rstrip('/')
    if key.endswith('/index'):
        key = key[:-6]
    return key.replace(' ', '-').casefold()


def audit_build(root, output, catalog, public_roots, draft_canaries, private_canaries, base_url=None):
    require(output.split('/')[0].casefold() not in {part.casefold() for part in public_roots},
            'Quartz output must be outside the published source folders')
    out = safe_path(root, output)
    require(out.is_dir(), 'NOT VERIFIED: Quartz output directory missing')
    require(draft_canaries and private_canaries and
            all(canary.strip() for canary in [*draft_canaries, *private_canaries]),
            'provide nonempty draft and private canaries')
    files = dict(walk_files(out, out, allow_case_variants=True))
    issues = []
    seen = {}
    pages = {}
    xml = {}
    canaries = [(kind, variants(needle)) for kind, values in
                [('draft', draft_canaries), ('private', private_canaries)] for needle in values]
    hidden = {public_key(row['path']) for row in catalog['entries']
              if row['publication_status'] not in {'eligible', 'published'}
              or row['research_status'] == 'blocked' or is_private(row['path'])}
    for folder in sorted(public_roots):
        for relative, file in walk_files(root, safe_path(root, folder)):
            if file.suffix == '.md' and not is_private(relative):
                meta, _ = frontmatter(file.read_text(encoding='utf-8-sig'))
                if meta.get('draft') is True or is_private(relative, meta):
                    hidden.add(public_key(relative))

    def issue(path, kind, target=None):
        issues.append(dict(path=path, kind=kind, target=target))

    # A self-consistent output can still omit a published page entirely.
    # Reconcile the catalog against source metadata and the emitted artifacts.
    published = {public_key(row['path']): row for row in catalog['entries']
                 if row['publication_status'] == 'published'}
    for key, row in published.items():
        source = safe_path(root, row['path'])
        if not source.is_file():
            issue(row['path'], 'published_source_missing', row['id'])
            continue
        meta, _ = frontmatter(source.read_text(encoding='utf-8-sig'))
        if (row['implementation_status'] != 'implemented'
                or row['research_status'] != 'reviewed'
                or meta.get('entry_id') != row['id']
                or meta.get('draft') is not False or is_private(row['path'], meta)):
            issue(row['path'], 'published_source_inconsistent', row['id'])

    def check_canaries(path, value):
        forms = variants(value)
        for index, (kind, needles) in enumerate(canaries, 1):
            if any(token in form for form in forms for token in needles):
                issue(path, f'{kind}_canary', index)

    for path in ARTIFACTS:
        if path not in files:
            issue(path, 'required_output_missing')
    for name, path in sorted(files.items()):
        check_canaries(name, name)
        if public_key(name) in hidden or is_private(name):
            issue(name, 'hidden_output_path')
        if path.suffix.lower() not in {'.html', '.json', '.xml', '.js', '.txt', '.svg'}:
            continue
        raw = path.read_bytes()
        text = raw.decode('utf-8-sig')
        check_canaries(name, text)
        if path.suffix == '.html':
            doc = pages[name] = Page(text)
            if not doc.has_html:
                issue(name, 'missing_html_document')
            seen[name] = sha256(raw)
        elif name in {'sitemap.xml', 'index.xml'}:
            seen[name] = sha256(raw)
            try:
                xml[name] = ElementTree.fromstring(text)
            except ElementTree.ParseError:
                issue(name, 'malformed_xml')
    sitemap = xml.get('sitemap.xml')
    rss = xml.get('index.xml')
    if sitemap is not None:
        locations = [node.text.strip() for node in sitemap.findall('./{*}url/{*}loc')
                     if node.text and node.text.strip()]
        if sitemap.tag.split('}')[-1] != 'urlset' or not locations:
            issue('sitemap.xml', 'missing_sitemap_urls')
        if not base_url and locations:
            first = urlsplit(locations[0])
            if first.netloc:
                base_url = f'{first.scheme}://{first.netloc}/'
    else:
        locations = []
    base = urlsplit(base_url or 'https://travel-build.invalid/')
    require(base.scheme in {'http', 'https'} and base.hostname and not base.username
            and not base.query and not base.fragment, 'invalid --base-url')
    prefix = '/' + base.path.strip('/') if base.path.strip('/') else ''

    def check_target(origin, value, from_root=False):
        if not value:
            return
        url = urlsplit(value.strip())
        if (url.scheme and url.scheme not in {'https', 'http'}) or (
                url.netloc and url.netloc.casefold() != base.netloc.casefold()):
            return
        target = unquote(url.path)
        directory_url = target.endswith('/')
        if '\\' in target or any(ord(char) < 32 for char in target):
            issue(origin, 'invalid_internal_target', value)
            return
        if target.startswith('/'):
            if prefix and target in {prefix, prefix + '/'}:
                target = '/'
            elif prefix and target.startswith(prefix + '/'):
                target = target[len(prefix):]
            elif prefix:
                issue(origin, 'internal_target_outside_base_path', value)
                return
            target = target.lstrip('/')
        elif not target and not from_root:
            target = origin
        elif not from_root:
            target = posixpath.join(posixpath.dirname(origin), target)
        normalized = posixpath.normpath(target)
        if normalized == '..' or normalized.startswith('../'):
            issue(origin, 'internal_target_outside_output', value)
            return
        key = public_key(normalized)
        if key in hidden or is_private(normalized):
            issue(origin, 'hidden_internal_target', value)
        choices = [normalized, normalized + '.html', normalized.rstrip('/') + '/index.html']
        if directory_url:
            choices = [normalized.rstrip('/') + '/index.html']
        if normalized == '.':
            choices = ['index.html']
        actual = next((choice for choice in choices if choice in files), None)
        if actual is None:
            issue(origin, 'broken_internal_target', value)
        elif url.fragment and actual in pages and unquote(url.fragment) not in pages[actual].anchors:
            issue(origin, 'missing_html_fragment', value)

    # Quartz 5 can emit a legacy URL beside its lowercase destination.
    # An arbitrary case collision cannot stand in for a valid redirect or a published page.
    output_spellings = {}
    for name in sorted(files):
        output_spellings.setdefault(name.casefold(), []).append(name)
    for spellings in output_spellings.values():
        if len(spellings) == 1:
            continue
        canonical = next((name for name in spellings if name == name.lower()), None)
        canonical_page = pages.get(canonical)
        for name in spellings:
            if name == canonical:
                continue
            page = pages.get(name)
            redirect = (page and page.canonical and page.noindex and
                        page.refresh == f'0; url={page.canonical}')
            if redirect and canonical_page and canonical_page.refresh is None:
                url = urlsplit(page.canonical)
                relative = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(url.path)))
                if not (url.scheme or url.netloc or url.query or url.fragment) and canonical in (
                        relative, relative + '.html', posixpath.join(relative, 'index.html')):
                    continue
            require(False, f'case collision: {name}')

    for name, page in sorted(pages.items()):
        for target in page.targets:
            check_target(name, target)
    index_path = 'static/contentIndex.json'
    search_keys = set()
    if index_path in files:
        seen[index_path] = sha256(files[index_path].read_bytes())
        index = read_json(files[index_path])
        require(isinstance(index, dict) and index, 'invalid or empty Quartz content index')
        # Check decoded text too (JSON escape sequences can hide a canary in the raw file).
        check_canaries(index_path, json.dumps(index, ensure_ascii=False))
        for key, item in sorted(index.items()):
            search_keys.add(public_key(key))
            require(isinstance(key, str) and key and isinstance(item, dict)
                    and isinstance(item.get('title'), str) and isinstance(item.get('links'), list)
                    and all(isinstance(link, str) for link in item['links']), 'invalid Quartz search record')
            check_target(index_path, key, from_root=True)
            for link in item['links']:
                check_target(index_path, link, from_root=True)
    sitemap_keys = set()
    for location in locations:
        check_target('sitemap.xml', location, from_root=True)
        url = urlsplit(location)
        if url.netloc.casefold() != base.netloc.casefold():
            continue
        path = unquote(url.path)
        if prefix and not (path == prefix or path.startswith(prefix + '/')):
            continue
        sitemap_keys.add(public_key(path[len(prefix):].lstrip('/')))
    html_keys = {public_key(path) for path, page in pages.items() if page.refresh is None}
    for key, row in published.items():
        for keys, artifact, kind in (
                (html_keys, row['path'], 'published_html_missing'),
                (search_keys, index_path, 'published_search_missing'),
                (sitemap_keys, 'sitemap.xml', 'published_sitemap_missing')):
            if key not in keys:
                issue(artifact, kind, row['id'])
    if rss is not None:
        channel = rss.find('./{*}channel')
        if rss.tag.split('}')[-1] != 'rss' or channel is None:
            issue('index.xml', 'invalid_rss_channel')
        elif not channel.findtext('./{*}title'):
            issue('index.xml', 'missing_rss_title')
        if channel is not None:
            if not channel.findtext('./{*}link'):
                issue('index.xml', 'missing_rss_channel_link')
            for item in channel.findall('./{*}item'):
                if not item.findtext('./{*}link'):
                    issue('index.xml', 'missing_rss_item_link')
            for element in channel.iter():
                tag = element.tag.split('}')[-1]
                if tag == 'link' or (tag == 'guid' and element.get('isPermaLink', 'true') == 'true'):
                    check_target('index.xml', element.text, from_root=True)
                if tag == 'description' and element.text:
                    for target in Page(element.text).targets:
                        check_target('index.xml', target, from_root=True)
    issues = list({json.dumps(issue, sort_keys=True): issue for issue in issues}.values())
    return dict(status='fail' if issues else 'pass', output=output, findings=issues,
                artifacts={path: {'sha256': digest} for path, digest in sorted(seen.items())},
                html_count=len(pages), sitemap_urls=len(locations),
                draft_canaries=len(draft_canaries), private_canaries=len(private_canaries))
