"""Copy only publishable source files into Quartz's generated content directory."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'workflow/SCRIPTS'))

from release_catalog import public_catalog
from reviewed_route_links import prepare_route_content
from travel_track_b.common import frontmatter, is_private, require, safe_path, walk_files


def stage_content():
    release = public_catalog(ROOT)
    published = {e["path"]: e["id"] for e in release["entries"]
                 if e["publication_status"] == "published"} if release is not None else None
    content = ROOT / '.quartz-runtime/content'
    public_paths = (ROOT / 'scripts/content-paths.txt').read_text(encoding='utf-8').splitlines()
    if content.exists():
        shutil.rmtree(content)
    content.mkdir()
    page_updates = {}
    for folder in filter(None, public_paths):
        require(not is_private(folder) and folder.split('/')[0].casefold() not in
                {'content-planning', 'workflow'}, f'Non-public content directory: {folder}')
        source = safe_path(ROOT, folder)
        require(source.is_dir(), f'Missing content directory: {folder}')
        for relative, path in walk_files(ROOT, source):
            if is_private(relative):
                continue
            generated = None
            if path.suffix.lower() == '.md':
                text = path.read_text(encoding='utf-8-sig')
                meta, body_start = frontmatter(text)
                if meta.get('draft') is True or is_private(relative, meta):
                    continue
                if published is not None and meta.get('entry_id') is not None:
                    require(published.get(relative) == meta['entry_id'],
                            f'Catalog page has no reviewed release: {relative}')
                generated = prepare_route_content(text, meta, body_start)
                # Dates come from the original vault, not the generated Quartz copy.
                result = subprocess.run(
                    ["git", "log", "-1", "--format=%cs", "--", relative],
                    cwd=ROOT, capture_output=True, text=True, check=False,
                )
                date = result.stdout.strip()
                if result.returncode == 0 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
                    page_updates[relative] = date
            target = content / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if generated is None:
                shutil.copyfile(path, target)
            else:
                target.write_text(generated, encoding='utf-8', newline='\n')
    metadata = ROOT / ".quartz-runtime/quartz/util/generatedPageUpdates.ts"
    metadata.parent.mkdir(parents=True, exist_ok=True)
    metadata.write_text(
        "export const pageUpdates: Readonly<Record<string, string>> = "
        + json.dumps(page_updates, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


if __name__ == '__main__':
    stage_content()
