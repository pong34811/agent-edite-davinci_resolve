"""Sync the version column of the skill tables in README.md from each skill.

Descriptions in README.md are hand-written and never changed. Exits 1 when a
skill has no row, a row has no skill, or (with --check) a version is stale.
Requires PyYAML. Does not commit or push.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import yaml

_YAML_LOADER = getattr(yaml, 'CSafeLoader', yaml.SafeLoader)

ROOT = Path(__file__).resolve().parents[1]
ROW = re.compile(r'^\| \[`[^`]+`\]\(((?:skills|docs/related-skills)/[^/]+/SKILL\.md)\) \| ([^|]*) \|', re.M)
NO_VERSION = '—'


def skill_version(path, source=''):
    """Frontmatter version, else package.json, else the upstream pack's version."""
    text = path.read_text(encoding='utf-8-sig')
    meta = yaml.load(re.match(r'---\r?\n(.*?)\r?\n---', text, re.S)[1], Loader=_YAML_LOADER)
    if meta.get('version'):
        return str(meta['version'])
    metadata = meta.get('metadata')
    if isinstance(metadata, dict) and metadata.get('version'):
        return str(metadata['version'])
    package = path.parent / 'package.json'
    if package.is_file():
        version = json.loads(package.read_text(encoding='utf-8')).get('version')
        if version:
            return version
    pack = re.search(r'superpowers\D*(\d+\.\d+\.\d+)', source)
    return pack[1] if pack else NO_VERSION


def sync(text, root=ROOT):
    """Return (updated text, stale rows, coverage errors)."""
    manifest = json.loads((root / 'docs/skills-manifest.json').read_text(encoding='utf-8'))
    sources = {record['path']: record['source'] for record in manifest['skills']}
    versions = {}
    for base in ('skills', 'docs/related-skills'):
        for path in sorted((root / base).glob('*/SKILL.md')):
            relative = path.relative_to(root).as_posix()
            versions[relative] = skill_version(path, sources.get(relative, ''))
    rows = [match[1] for match in ROW.finditer(text)]
    errors = [f'ไม่มีใน README: {path}' for path in versions if path not in rows]
    errors += [f'README มีแต่ไม่มีไฟล์: {path}' for path in rows if path not in versions]
    errors += [f'README ซ้ำ: {path}' for path in sorted(set(rows)) if rows.count(path) > 1]
    stale = []

    def replace(match):
        path, shown = match[1], match[2]
        actual = versions.get(path, shown)
        if actual == shown:
            return match[0]
        stale.append(f'{path}: {shown} -> {actual}')
        return match[0][:match.start(2) - match.start()] + actual + ' |'

    return ROW.sub(replace, text), stale, errors


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Report only; do not write README.md')
    args = parser.parse_args()
    readme = ROOT / 'README.md'
    text, stale, errors = sync(readme.read_bytes().decode('utf-8'))  # bytes keep CRLF/LF as is
    if stale and not args.check:
        readme.write_bytes(text.encode('utf-8'))
    print('\n'.join([*errors, *stale]) or 'README skill versions: ok')
    return 1 if errors or (args.check and stale) else 0


if __name__ == '__main__':
    sys.exit(main())
