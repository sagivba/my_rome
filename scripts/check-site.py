"""Run source and rendered-output quality gates from a repository checkout."""
import argparse
from html.parser import HTMLParser
import re
from contextlib import ExitStack
import os
from pathlib import Path
import shutil
import subprocess
import sys
from uuid import uuid4

from check_route_locations import check_route_locations

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'workflow/SCRIPTS'))
from release_catalog import effective_catalog_path
CATALOG = 'content-planning/04_CATALOG.json'
TEMPLATE_CATALOG = 'workflow/FIXTURES/04_CATALOG.json'
OUTPUT = '.quartz-runtime/public'


def run_cli(*args):
    catalog = CATALOG if (ROOT / CATALOG).exists() else TEMPLATE_CATALOG
    with effective_catalog_path(ROOT, catalog) as effective:
        subprocess.run(
            [sys.executable, 'workflow/SCRIPTS/03-07_travel_cli.py',
             '--root', '.', '--catalog', effective, *args],
            cwd=ROOT,
            check=True,
        )


class RouteButtons(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.has_canvas = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get('class') or '').split()
        if 'route-map__canvas' in classes:
            self.has_canvas = True
        if tag == 'a' and 'route-map__button' in classes:
            self.urls.append(attrs.get('href'))


def check_reviewed_route_buttons():
    """Verify the actual rendered buttons equal the existing reviewed body links."""
    for slug in ('Imperial-Rome', 'Central-Rome-Squares', 'Trastevere-Jewish-Quarter',
                 'Vatican-Castel-Sant-Angelo'):
        source = ROOT / '80-Routes/routes' / (slug + '.md')
        expected = re.findall(r'https://www\.google\.com/maps/dir/\?[^)\s]+',
                              source.read_text(encoding='utf-8'))
        # Quartz may emit a case-normalized alias as well as the canonical page.
        # Select real content by its map canvas, not an alias/redirect.
        bases = (ROOT / OUTPUT / '80-Routes/routes' / slug,
                 ROOT / OUTPUT / '80-routes/routes' / slug.lower())
        pages = set(p for base in bases for p in (base.with_suffix('.html'), base / 'index.html')
                    if p.is_file())
        rendered = []
        for page in sorted(pages):
            parser = RouteButtons()
            parser.feed(page.read_text(encoding='utf-8'))
            if parser.has_canvas:
                rendered.append(page)
                if not expected or parser.urls != expected:
                    raise ValueError(f'Reviewed walking buttons differ: {page}: {parser.urls!r}')
        if not rendered:
            raise ValueError(f'Rendered route with map missing: {slug}')
        print(f'Reviewed walking buttons: {slug}: {len(expected)}')


class PrimaryMenuLinks(HTMLParser):
    """Collect links from each primary menu in the rendered homepage."""

    def __init__(self):
        super().__init__()
        self.menu = None
        self.links = {"mobile": [], "desktop": []}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "nav":
            classes = (attrs.get("class") or "").split()
            self.menu = next((mode for mode in self.links
                              if f"primary-navigation--{mode}" in classes), None)
        if tag == "a" and self.menu:
            self.links[self.menu].append(attrs.get("href"))

    def handle_endtag(self, tag):
        if tag == "nav":
            self.menu = None


def check_route_menu():
    menu = PrimaryMenuLinks()
    menu.feed((ROOT / OUTPUT / "index.html").read_text(encoding="utf-8"))
    for mode, links in menu.links.items():
        if "./00-index/routes" not in links:
            raise ValueError(f"The walking routes index is missing from the {mode} primary menu")
    print("Walking routes index is linked from the mobile and desktop menus")


def check_build():
    repository = os.environ.get('GITHUB_REPOSITORY', 'example/travel')
    owner, name = repository.split('/', 1)
    host = f'{owner.lower()}.github.io'
    base_url = host if name.casefold() == host else f'{host}/{name}'
    environment = dict(os.environ, QUARTZ_BASE_URL=base_url,
                       QUARTZ_VERSION=(ROOT / 'QUARTZ_VERSION').read_text(encoding='utf-8').strip())
    command = (['pwsh', '-NoProfile', '-File', 'scripts/build-site.ps1'] if os.name == 'nt'
               else ['bash', 'scripts/build-site.sh'])

    runtime = ROOT / '.quartz-runtime'
    if runtime.exists():
        shutil.rmtree(runtime)

    nonce = uuid4().hex
    draft = f'CI_DRAFT_{nonce}'
    private = f'CI_PRIVATE_{nonce}'
    with ExitStack() as cleanup:
        # These never belong in the repository or output. Use distinct source paths
        # to exercise draft metadata, private metadata, and both privacy boundaries.
        probes = {
            f'01-Destination/ci-draft-{nonce}.md': f'---\ndraft: true\n---\n{draft}\n',
            f'01-Destination/ci-private-{nonce}.md': f'---\nprivate: true\n---\n{private}\n',
            f'assets/private-ci-{nonce}/private/asset.txt': private,
            f'.travel-private/ci-{nonce}/note.md': private,
            f'content-planning/ci-{nonce}/note.md': private,
            # Deliberately no draft front matter: exclusion must come from the storage boundary.
            f'content-planning/drafts/archived-{draft}.md': f'# {draft}\n{draft}\n',
            f'content-planning/drafts/objects/{draft}.json': f'{{"value": "{draft}"}}',
            f'assets/content-planning/drafts/copy-{draft}.json': f'{{"value": "{draft}"}}',
            f'workflow/ci-{nonce}/note.md': private,
        }
        for relative, value in probes.items():
            path = ROOT / relative
            missing_parents = []
            for parent in path.parents:
                if parent.is_dir():
                    break
                missing_parents.append(parent)
            for parent in reversed(missing_parents):
                cleanup.callback(parent.rmdir)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('x', encoding='utf-8') as file:
                cleanup.callback(path.unlink)
                file.write(value)

        subprocess.run([*command, '--concurrency', '1'], cwd=ROOT, env=environment, check=True)
        run_cli('check-build', '--output', OUTPUT, '--base-url', f'https://{base_url}/',
                '--draft-canary', draft, '--private-canary', private)
        check_reviewed_route_buttons()
        if not check_route_locations(ROOT / OUTPUT):
            raise ValueError('No stations found in the rendered Rome route maps')
    check_route_menu()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gate', choices=['validate', 'build'])
    if parser.parse_args().gate == 'validate':
        run_cli('validate', '--pages', '--links', '--registry')
    else:
        check_build()
