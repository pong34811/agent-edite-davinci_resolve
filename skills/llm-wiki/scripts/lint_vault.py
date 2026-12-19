#!/usr/bin/env python3
"""Lint a Karpathy LLM Wiki vault (stdlib only).

Usage: python lint_vault.py <vault_dir> [--max-lines 200]

Supports both vault layouts:
- Standard SCHEMA.md layout (entities/, concepts/, comparisons/, queries/ at vault root)
- Sub-vault AGENTS.md layout (wiki/ subfolder with relative .md links, e.g. docs/highlight/wiki)

Checks: frontmatter fields, `sources:` paths exist, index coverage, broken
relative .md links and [[wikilinks]], orphan pages, oversize pages, tag taxonomy,
log entry count (>500 rotation warning), and recursive raw/**/*.md sha256 drift.
Broken links inside append-only log.md are reported as SOFT so immutable history
need not be rewritten. Exit code 1 if any HARD problem is found. Read-only.
"""
import collections
import hashlib
import pathlib
import re
import sys

REQUIRED = ("title", "type", "created", "updated", "tags", "sources")
KNOWLEDGE_DIRS = ("concepts", "entities", "analyses", "sources", "comparisons", "queries", "maps")
MD_LINK = re.compile(r"\]\(([^)#\s]+\.md)(?:#[^)]*)?\)")
WIKILINK = re.compile(r"(?<!!)\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
FENCE = re.compile(r"```.*?```", re.S)
INLINE_CODE = re.compile(r"`[^`\n]+`")
TAXONOMY_TAG = re.compile(r"`([a-z][a-z0-9-]*)`")
SKIP_DIRS = {".obsidian", "_archive", "templates"}


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---", text.replace("\r\n", "\n"), re.S)
    return m.group(1) if m else None


def listfield(fm, key):
    m = re.search(rf"^{key}:\s*\[(.*?)\]", fm, re.M)
    return [x.strip().strip('"').strip("'") for x in m.group(1).split(",") if x.strip()] if m else []


def load_taxonomy(schema_path):
    if not schema_path.exists():
        return None
    text = schema_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = re.search(r"^##\s+Tag Taxonomy\s*\n(.*?)(?=\n##\s|\Z)", text, re.M | re.S)
    if not m:
        return None
    tags = set(TAXONOMY_TAG.findall(m.group(1)))
    return tags or None


def strip_code(text):
    return INLINE_CODE.sub("", FENCE.sub("", text))


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    root = pathlib.Path(argv[1]).resolve()
    if not root.is_dir():
        print(f"ERROR: vault directory not found: {root}")
        return 2
    max_lines = int(argv[argv.index("--max-lines") + 1]) if "--max-lines" in argv else 200

    # Auto-detect standard SCHEMA.md root layout vs sub-vault wiki/ layout.
    if (root / "wiki" / "index.md").exists() or (root / "wiki").is_dir():
        wiki = root / "wiki"
        layout = "sub-vault"
    else:
        wiki = root
        layout = "standard"

    pages = [p for d in KNOWLEDGE_DIRS if (wiki / d).is_dir() for p in sorted((wiki / d).glob("*.md"))]
    if (wiki / "overview.md").exists():
        pages.append(wiki / "overview.md")

    slug_map = {p.stem: p.resolve() for p in pages}
    index_path = wiki / "index.md"
    index_text = index_path.read_text(encoding="utf-8") if index_path.exists() else ""
    log_path = wiki / "log.md"
    taxonomy = load_taxonomy(root / "SCHEMA.md")

    hard, soft = [], []
    inbound = collections.defaultdict(set)

    # Scan relative Markdown links across vault docs (skipping .obsidian, _archive, templates).
    for f in sorted(root.rglob("*.md")):
        if SKIP_DIRS.intersection(f.relative_to(root).parts):
            continue
        if f.resolve().is_relative_to((root / "raw").resolve()):
            continue
        rel_f = f.relative_to(root)
        is_log = f.resolve() == log_path.resolve()
        cleaned = strip_code(f.read_text(encoding="utf-8"))
        for link in MD_LINK.findall(cleaned):
            if "://" in link or link.startswith("mailto:"):
                continue
            target = (f.parent / link).resolve()
            if not target.exists():
                if is_log:
                    soft.append(f"historical log link {rel_f} -> {link}")
                else:
                    hard.append(f"broken link {rel_f} -> {link}")
            inbound[target].add(f.resolve())

    # Scan [[wikilinks]] in knowledge pages and index.md.
    wiki_scan_files = list(pages)
    if index_path.exists():
        wiki_scan_files.append(index_path)
    for f in wiki_scan_files:
        rel_f = f.relative_to(root)
        cleaned = strip_code(f.read_text(encoding="utf-8"))
        for raw_target in WIKILINK.findall(cleaned):
            slug = pathlib.Path(raw_target.strip()).stem
            target_path = slug_map.get(slug)
            if target_path is None:
                hard.append(f"broken wikilink {rel_f} -> [[{raw_target.strip()}]]")
            else:
                inbound[target_path].add(f.resolve())

    tags = collections.Counter()
    index_resolved = index_path.resolve()
    for p in pages:
        text = p.read_text(encoding="utf-8")
        rel = p.relative_to(root)
        fm = frontmatter(text)
        if fm is None:
            hard.append(f"no frontmatter {rel}")
            continue
        for k in REQUIRED:
            if not re.search(rf"^{k}:", fm, re.M):
                hard.append(f"missing field '{k}' {rel}")
        for s in listfield(fm, "sources"):
            if not (root / s).exists():
                hard.append(f"sources path missing {rel} -> {s}")
        page_tags = listfield(fm, "tags")
        tags.update(page_tags)
        if taxonomy is not None:
            for t in page_tags:
                if t not in taxonomy:
                    soft.append(f"tag not in SCHEMA taxonomy '{t}' {rel}")
        in_index = (p.name in index_text) or (f"[[{p.stem}" in index_text)
        if p.name != "overview.md" and not in_index:
            hard.append(f"not in index {rel}")
        other_inbound = inbound[p.resolve()] - {p.resolve(), index_resolved}
        if not other_inbound:
            soft.append(f"orphan (no inbound from other pages) {rel}")
        n = len(text.splitlines())
        if n > max_lines:
            soft.append(f"{n} lines (> {max_lines}) {rel}")

    raw_dir = root / "raw"
    if raw_dir.is_dir():
        for r in sorted(raw_dir.rglob("*.md")):
            text = r.read_text(encoding="utf-8").replace("\r\n", "\n")
            m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
            h = re.search(r"^sha256:\s*([0-9a-f]{64})", m.group(1), re.M) if m else None
            if h and hashlib.sha256(m.group(2).encode("utf-8")).hexdigest() != h.group(1):
                soft.append(f"raw drift (sha256 mismatch) {r.relative_to(root)}")

    entries = len(re.findall(r"^## \[", log_path.read_text(encoding="utf-8"), re.M)) if log_path.exists() else 0
    if entries > 500:
        soft.append(f"log has {entries} entries (> 500); rotate to log-YYYY.md")

    print(f"layout={layout} pages={len(pages)} log_entries={entries} tags={dict(tags)}")
    for line in hard:
        print("HARD", line)
    for line in soft:
        print("SOFT", line)
    print(f"hard={len(hard)} soft={len(soft)}")
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
