#!/usr/bin/env python3
"""Generate Obsidian-friendly Map of Content (MOC) pages under wiki/maps/.

Scans every tracked Markdown file in the repository (plus wiki/**/*.md) and
builds categorized MOC hub pages so Obsidian Graph View links the entire repo
without modifying upstream skill files, raw sources, or append-only logs.

Usage:
    py -3.13 scripts/build_wiki_graph.py           # regenerate wiki/maps/*.md
    py -3.13 scripts/build_wiki_graph.py --check   # verify 0 isolated .md files (read-only)
"""
from __future__ import annotations

import argparse
import collections
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAPS_DIR = ROOT / "wiki" / "maps"
TODAY = "2026-12-20"
MAX_ITEMS_PER_PAGE = 140

MD_LINK = re.compile(r"\]\(([^)#\s]+\.md)(?:#[^)]*)?\)")
WIKILINK = re.compile(r"(?<!!)\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
FENCE = re.compile(r"```.*?```", re.S)
INLINE_CODE = re.compile(r"`[^`\n]+`")

CORE_EDITING_SKILLS = {
    "house-style",
    "resolve-audio",
    "resolve-color",
    "resolve-conform",
    "resolve-delivery",
    "resolve-edit",
    "resolve-fusion",
    "resolve-mcp",
    "resolve-media-analysis",
    "resolve-media-pool",
    "resolve-rough-cut",
    "resolve-session",
    "resolve-tighten-recording",
    "resolve-video-enrichment",
    "thai-proofread",
    "thai-subtitles-resolve",
    "video-footage-review",
}

WORKFLOW_SKILLS = {
    "agent-edite-skills-catalog",
    "agent-skill-repo-release",
    "grill-me",
    "grilling",
    "hermes-mcp-setup",
    "last30days",
    "llm-wiki",
    "new-channel-job-setup",
    "openbot-channel-task",
    "ponytail",
    "ponytail-audit",
    "ponytail-debt",
    "ponytail-gain",
    "ponytail-help",
    "ponytail-review",
    "project-learning",
    "user-feedback-capture",
}

RESOLVE_KEYWORDS = (
    "resolve",
    "katy404",
    "kt404",
    "vtuber",
    "highlight",
    "livestream",
    "long-video-highlight",
    "thai-",
    "subtitle",
    "sfx-",
    "timeline-naming",
    "vertical-video",
    "talking-avatar",
    "video-cut-review",
    "video-footage-review",
    "video-provider-smoke",
    "davinci-",
    "pop-kinetic",
    "youtube-",
    "gif-search",
)


def list_markdown_files(root: pathlib.Path = ROOT) -> list[str]:
    """Include existing tracked Markdown, pending skill additions and wiki pages."""
    tracked = subprocess.check_output(
        ["git", "ls-files", "*.md"],
        cwd=root,
        text=True,
        encoding="utf-8",
    ).splitlines()
    wiki_files = [
        p.relative_to(root).as_posix()
        for p in sorted((root / "wiki").rglob("*.md"))
        if p.is_file()
    ]
    pending_skills = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard", "skills/*/SKILL.md"],
        cwd=root, text=True, encoding="utf-8",
    ).splitlines()
    return sorted({p for p in tracked + pending_skills + wiki_files if (root / p).is_file()})


def rel_link(from_file: pathlib.Path, target_rel: str, root: pathlib.Path = ROOT) -> str:
    """Compute a forward-slash relative Markdown link from `from_file` to `target_rel`."""
    rel = os.path.relpath(root / target_rel, start=from_file.parent)
    return rel.replace("\\", "/")


def label_for(target_rel: str) -> str:
    p = pathlib.PurePosixPath(target_rel)
    if p.name == "SKILL.md" and len(p.parts) >= 2:
        return f"{p.parts[-2]}/SKILL.md"
    return target_rel


def classify_skill(skill_name: str) -> str:
    if skill_name in CORE_EDITING_SKILLS:
        return "skills-editing"
    if skill_name.startswith("superpowers-") or skill_name in WORKFLOW_SKILLS:
        return "skills-workflow"
    if skill_name == "hyperframes-animation":
        return "skills-hf-animation"
    if skill_name.startswith("hyperframes") or skill_name in {
        "media-use",
        "remotion-to-hyperframes",
    }:
        return "skills-hf-core"
    if skill_name in {"davinci-mcp-install", "davinci-mcp-update"} or any(k in skill_name for k in RESOLVE_KEYWORDS):
        return "skills-resolve"
    return "skills-motion-video"


def classify_work(rel: str) -> str:
    if rel.startswith("work/highlight/Aommimama/"):
        return "work-aomimama"
    if rel.startswith("work/highlight/Katy404/"):
        return "work-katy404"
    if rel.startswith("work/highlight/Sakuyako-Cheris/"):
        return "work-sakuyako"
    if rel.startswith("work/highlight/hoshi"):
        return "work-hoshi"
    return "work-root"


def render_moc(
    slug: str,
    title: str,
    description: str,
    sections: dict[str, list[str]],
    related_wikilinks: list[str],
    root: pathlib.Path = ROOT,
    tags: list[str] | None = None,
) -> str:
    out_file = root / "wiki" / "maps" / f"{slug}.md"
    tag_list = tags or ["wiki", "architecture", "map"]
    lines = [
        "---",
        f'title: "{title}"',
        f"created: {TODAY}",
        f"updated: {TODAY}",
        "type: map",
        f"tags: [{', '.join(tag_list)}]",
        "sources: [../AGENTS.md, ../README.md]",
        "confidence: high",
        "---",
        "",
        f"# {title}",
        "",
        description,
        "",
        "> สร้างอัตโนมัติโดย `scripts/build_wiki_graph.py` — ห้ามแก้รายการไฟล์ด้วยมือ ให้รันสคริปต์สร้างใหม่",
        "",
    ]
    for heading, items in sections.items():
        if not items:
            continue
        lines.append(f"## {heading}")
        lines.append("")
        for item in sorted(set(items)):
            lines.append(f"- [{label_for(item)}]({rel_link(out_file, item, root)})")
        lines.append("")

    if related_wikilinks:
        lines.append("## หน้าที่เกี่ยวข้อง")
        lines.append("")
        for wl in related_wikilinks:
            lines.append(f"- [[{wl}]]")
        lines.append("")

    return "\n".join(lines)


def split_sections_if_large(
    base_slug: str,
    base_title: str,
    description: str,
    grouped: dict[str, list[str]],
    hub_links: list[str],
    root: pathlib.Path = ROOT,
    tags: list[str] | None = None,
) -> dict[str, str]:
    """Emit one MOC page or split into numbered parts when items exceed MAX_ITEMS_PER_PAGE."""
    total = sum(len(v) for v in grouped.values())
    if total <= MAX_ITEMS_PER_PAGE:
        return {
            base_slug: render_moc(base_slug, base_title, description, grouped, hub_links, root, tags)
        }

    pages: dict[str, dict[str, list[str]]] = {}
    cur_idx = 1
    cur_count = 0
    cur_sections: dict[str, list[str]] = {}
    for heading, items in sorted(grouped.items()):
        sorted_items = sorted(set(items))
        if cur_count and cur_count + len(sorted_items) > MAX_ITEMS_PER_PAGE:
            pages[f"{base_slug}-{cur_idx}"] = cur_sections
            cur_idx += 1
            cur_sections = {}
            cur_count = 0
        # Handle a single heading larger than MAX_ITEMS_PER_PAGE by slicing.
        if len(sorted_items) > MAX_ITEMS_PER_PAGE:
            for start in range(0, len(sorted_items), MAX_ITEMS_PER_PAGE):
                chunk = sorted_items[start : start + MAX_ITEMS_PER_PAGE]
                part_label = f"{heading} ({start + 1}-{start + len(chunk)})"
                if cur_count and cur_count + len(chunk) > MAX_ITEMS_PER_PAGE:
                    pages[f"{base_slug}-{cur_idx}"] = cur_sections
                    cur_idx += 1
                    cur_sections = {}
                    cur_count = 0
                cur_sections[part_label] = chunk
                cur_count += len(chunk)
        else:
            cur_sections[heading] = sorted_items
            cur_count += len(sorted_items)
    if cur_sections:
        pages[f"{base_slug}-{cur_idx}"] = cur_sections

    rendered: dict[str, str] = {}
    part_slugs = list(pages.keys())
    for idx, pslug in enumerate(part_slugs, 1):
        rendered[pslug] = render_moc(
            pslug,
            f"{base_title} (Part {idx}/{len(part_slugs)})",
            description,
            pages[pslug],
            [base_slug, "repo-overview-moc"],
            root,
            tags,
        )
    # Hub page linking to all parts.
    rendered[base_slug] = render_moc(
        base_slug,
        base_title,
        description + f"\n\nแบ่งออกเป็น {len(part_slugs)} หน้าย่อยเพื่อให้เปิดอ่านใน Obsidian ได้ลื่น:",
        {},
        part_slugs + hub_links,
        root,
        tags,
    )
    return rendered


def build_maps(root: pathlib.Path = ROOT) -> dict[str, str]:
    """Build all MOC markdown contents keyed by slug (without .md)."""
    all_md = [
        p
        for p in list_markdown_files(root)
        if not p.startswith("wiki/maps/")
    ]

    repo_sections: dict[str, list[str]] = collections.defaultdict(list)
    docs_sections: dict[str, list[str]] = collections.defaultdict(list)
    archive_sections: dict[str, list[str]] = collections.defaultdict(list)
    skill_buckets: dict[str, dict[str, list[str]]] = collections.defaultdict(
        lambda: collections.defaultdict(list)
    )
    work_buckets: dict[str, dict[str, list[str]]] = collections.defaultdict(
        lambda: collections.defaultdict(list)
    )

    for rel in all_md:
        parts = rel.split("/")
        if len(parts) == 1:
            repo_sections["Root"].append(rel)
        elif parts[0] == ".agents":
            repo_sections["Team Roles (.agents/)"].append(rel)
        elif parts[0] == "scripts":
            repo_sections["Scripts Docs (scripts/)"].append(rel)
        elif parts[0] == "patches":
            repo_sections["Patches"].append(rel)
        elif parts[0] == "backups":
            repo_sections["Backups Notes"].append(rel)
        elif parts[0] == "wiki":
            # Core wiki pages are already indexed by wiki/index.md; link entrypoints and raw sources.
            if rel in {"wiki/index.md", "wiki/SCHEMA.md", "wiki/log.md"}:
                repo_sections["LLM Wiki Entrypoints"].append(rel)
            elif len(parts) >= 3 and parts[1] == "raw":
                repo_sections["Raw Sources (wiki/raw/)"].append(rel)
        elif parts[0] == "docs":
            if len(parts) == 2:
                docs_sections["Docs Root"].append(rel)
            elif parts[1] in {"related-skills", "skill-variants"}:
                sub = f"{parts[1]}/{parts[2]}" if len(parts) >= 4 else parts[1]
                archive_sections[sub].append(rel)
            else:
                docs_sections[parts[1]].append(rel)
        elif parts[0] == "skills" and len(parts) >= 3:
            sk_name = parts[1]
            bucket = classify_skill(sk_name)
            skill_buckets[bucket][sk_name].append(rel)
        elif parts[0] == "work":
            bucket = classify_work(rel)
            heading = "/".join(parts[:3]) if len(parts) >= 4 else "/".join(parts[:2])
            work_buckets[bucket][heading].append(rel)
        else:
            repo_sections["Other"].append(rel)

    out: dict[str, str] = {}

    out.update(
        split_sections_if_large(
            "docs-moc",
            "Documentation Map (docs/)",
            "แผนที่เอกสารทั้งหมดใน `docs/` รวมโปรไฟล์ช่อง คู่มือ kernels, reference, highlight wiki และแผนงาน",
            dict(sorted(docs_sections.items())),
            ["repo-overview-moc", "docs-archive-moc", "channels-directory", "highlight-pipeline"],
            root,
            tags=["wiki", "architecture", "map", "resolve"],
        )
    )
    out["docs-archive-moc"] = render_moc(
        "docs-archive-moc",
        "Archived Skills & Variants Map",
        "เอกสารอ้างอิงที่เก็บถาวร (`docs/related-skills/`, `docs/skill-variants/`) ไม่ใช่สกิลที่เปิดใช้งานอัตโนมัติ",
        dict(sorted(archive_sections.items())),
        ["docs-moc", "repo-overview-moc"],
        root,
        tags=["wiki", "architecture", "map"],
    )

    skill_specs = [
        ("skills-editing-moc", "Core Editing Skills Map (17)", "ชุดสกิลหลักงานตัดต่อ DaVinci Resolve ทั้ง 17 ชุดและไฟล์อ้างอิง", "skills-editing", ["davinci-resolve-mcp", "house-style" if False else "thai-subtitle-rules", "track-architecture"]),
        ("skills-resolve-moc", "Supporting Resolve & VTuber Skills Map", "สกิลเสริมด้าน Resolve, ไฮไลต์, ซับไทย, ช่อง, ปก และ YouTube", "skills-resolve", ["davinci-resolve-mcp", "highlight-pipeline", "channels-directory"]),
        ("skills-hf-animation-moc", "HyperFrames Animation References Map", "ไฟล์อ้างอิงทั้งหมดของสกิล `hyperframes-animation`", "skills-hf-animation", ["skills-hf-core-moc", "repo-overview-moc"]),
        ("skills-hf-core-moc", "HyperFrames Core & Media Skills Map", "ชุดสกิล HyperFrames, media-use และ remotion-to-hyperframes", "skills-hf-core", ["skills-hf-animation-moc", "repo-overview-moc"]),
        ("skills-motion-video-moc", "Motion, Video & 3D Skills Map", "สกิลด้าน animation, motion graphics, FFmpeg, Shorts, Three.js และ shader", "skills-motion-video", ["repo-overview-moc", "skills-hf-core-moc"]),
        ("skills-workflow-moc", "Workflow, Wiki, Ponytail & Superpowers Skills Map", "สกิลด้านกระบวนการทีม, LLM Wiki, Ponytail และ Superpowers", "skills-workflow", ["llm-wiki-pattern", "edit-only-safety"]),
    ]
    skill_hub_links = []
    for slug, title, desc, bucket, related in skill_specs:
        pages = split_sections_if_large(
            slug,
            title,
            desc,
            dict(sorted(skill_buckets[bucket].items())),
            ["repo-overview-moc"] + [r for r in related if r != "repo-overview-moc"],
            root,
            tags=["wiki", "workflow", "map"],
        )
        out.update(pages)
        skill_hub_links.append(slug)

    work_specs = [
        ("work-root-moc", "Work Logs & Day Projects Map", "บันทึกงานทั่วไปใน `work/` และโฟลเดอร์รายวัน (`work/day*`)", "work-root"),
        ("work-aomimama-moc", "Work Highlight: Aomimama Map", "รายงานและบันทึกไฮไลต์ช่อง Aomimama", "work-aomimama"),
        ("work-katy404-moc", "Work Highlight: Katy404 Map", "รายงานและบันทึกไฮไลต์ช่อง Katy404", "work-katy404"),
        ("work-sakuyako-moc", "Work Highlight: Sakuyako-Cheris Map", "รายงานและบันทึกไฮไลต์ช่อง Sakuyako-Cheris", "work-sakuyako"),
        ("work-hoshi-moc", "Work Highlight: Hoshi Map", "รายงานและบันทึกไฮไลต์ช่อง Hoshi / Hoshi_1489", "work-hoshi"),
    ]
    work_hub_links = []
    for slug, title, desc, bucket in work_specs:
        pages = split_sections_if_large(
            slug,
            title,
            desc,
            dict(sorted(work_buckets[bucket].items())),
            ["work-index-moc", "highlight-pipeline"],
            root,
            tags=["wiki", "highlight", "map"],
        )
        out.update(pages)
        work_hub_links.append(slug)

    out["work-index-moc"] = render_moc(
        "work-index-moc",
        "Work Artifacts Index Map",
        "สารบัญกลางของบันทึกงานและรายงานไฮไลต์ที่ track อยู่ใน `work/`",
        {},
        work_hub_links + ["highlight-pipeline", "channels-directory", "repo-overview-moc"],
        root,
        tags=["wiki", "highlight", "map"],
    )

    out["repo-overview-moc"] = render_moc(
        "repo-overview-moc",
        "Repository Overview Map (Master Hub)",
        "ศูนย์กลางเชื่อมโยงไฟล์ Markdown ทั้งหมดใน `agent-edite-davinci_resolve` สำหรับ Obsidian Graph View",
        dict(sorted(repo_sections.items())),
        [
            "docs-moc",
            "docs-archive-moc",
            "work-index-moc",
            "llm-wiki-pattern",
            "edit-only-safety",
            "davinci-resolve-mcp",
            "channels-directory",
            "highlight-pipeline",
            "track-architecture",
            "thai-subtitle-rules",
            "vtuber-zoom-focus",
        ]
        + skill_hub_links,
        root,
        tags=["wiki", "architecture", "map", "workflow"],
    )

    return out


def compute_graph_stats(root: pathlib.Path = ROOT) -> tuple[int, int, list[str], int]:
    """Return (total_md, edge_count, isolated_rel_paths, component_count) across tracked + wiki .md files."""
    all_md = list_markdown_files(root)
    all_set = set(all_md)
    stem_map: dict[str, list[str]] = collections.defaultdict(list)
    for p in all_md:
        stem_map[pathlib.PurePosixPath(p).stem].append(p)

    edges: set[tuple[str, str]] = set()
    adj: dict[str, set[str]] = {p: set() for p in all_md}
    in_deg: collections.Counter[str] = collections.Counter()
    out_deg: collections.Counter[str] = collections.Counter()

    for rel in all_md:
        fp = root / rel
        if not fp.is_file():
            continue
        cleaned = INLINE_CODE.sub("", FENCE.sub("", fp.read_text(encoding="utf-8", errors="replace")))
        for link in MD_LINK.findall(cleaned):
            if "://" in link or link.startswith("mailto:"):
                continue
            try:
                tgt = (fp.parent / link).resolve().relative_to(root.resolve()).as_posix()
            except Exception:
                continue
            if tgt in all_set and tgt != rel:
                edges.add((rel, tgt))
                adj[rel].add(tgt)
                adj[tgt].add(rel)
        for wl in WIKILINK.findall(cleaned):
            stem = pathlib.PurePosixPath(wl.strip()).stem
            for tgt in stem_map.get(stem, ()):
                if tgt != rel:
                    edges.add((rel, tgt))
                    adj[rel].add(tgt)
                    adj[tgt].add(rel)

    for u, v in edges:
        out_deg[u] += 1
        in_deg[v] += 1

    seen: set[str] = set()
    components = 0
    for node in all_md:
        if node in seen:
            continue
        components += 1
        stack = [node]
        seen.add(node)
        while stack:
            cur = stack.pop()
            for nxt in adj[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)

    isolated = [p for p in all_md if in_deg[p] == 0 and out_deg[p] == 0]
    return len(all_md), len(edges), isolated, components


def write_maps(root: pathlib.Path = ROOT) -> list[pathlib.Path]:
    maps_dir = root / "wiki" / "maps"
    maps_dir.mkdir(parents=True, exist_ok=True)
    generated = build_maps(root)
    expected_names = {f"{slug}.md" for slug in generated}
    for old in list(maps_dir.glob("*.md")):
        if old.name not in expected_names:
            old.unlink()
    written = []
    for slug, content in sorted(generated.items()):
        dst = maps_dir / f"{slug}.md"
        dst.write_text(content, encoding="utf-8", newline="\n")
        written.append(dst)
    return written


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Read-only check for isolated .md files")
    args = parser.parse_args(argv[1:])

    if not args.check:
        written = write_maps(ROOT)
        print(f"Generated {len(written)} MOC pages in wiki/maps/")

    total, edges, isolated, components = compute_graph_stats(ROOT)
    print(f"graph: files={total} edges={edges} isolated={len(isolated)} components={components}")
    for p in isolated[:25]:
        print("  ISOLATED", p)
    if len(isolated) > 25:
        print(f"  ... and {len(isolated) - 25} more")
    return 1 if (isolated or components != 1) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
