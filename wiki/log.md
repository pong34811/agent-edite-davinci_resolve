# Wiki Log

> Chronological record of all wiki actions. Append-only.
> Format: `## [YYYY-MM-DD] action | subject`
> Actions: ingest, update, query, lint, create, archive, delete
> When this file exceeds 500 entries, rotate: rename to `log-YYYY.md`, start fresh.

## [2026-12-20] create | Repo-level LLM Wiki initialized
- Domain: DaVinci Resolve editing, Thai VTuber workflows, Resolve MCP, channels, highlight pipeline, team safety rules
- Created: `wiki/SCHEMA.md`, `wiki/index.md`, `wiki/log.md`, `wiki/raw/{articles,papers,transcripts,assets}/`, `wiki/{entities,concepts,comparisons,queries}/`
- Kept existing sub-vault intact at `docs/highlight/wiki/`

## [2026-12-20] ingest | Karpathy LLM Wiki pattern idea file
- Source: `raw/articles/karpathy-llm-wiki-pattern.md` (from user-attached `pasted-text.txt`, `sha256: a402e64fc0c46e618b01acc3502f18a992b4a42222bfd7f87c9abbee3801c98f`)
- Created: `concepts/llm-wiki-pattern.md`, `comparisons/llm-wiki-vs-rag.md`

## [2026-12-20] create | Seeded repo-grounded knowledge pages
- Sources: `../AGENTS.md`, `../skills/house-style/SKILL.md`, `../docs/channels/README.md`, `../.agents/roles/README.md`, `../skills/highlight/SKILL.md`, `../scripts/INDEX.md`
- Created: `entities/channels-directory.md`, `entities/davinci-resolve-mcp.md`, `entities/highlight-pipeline.md`, `concepts/track-architecture.md`, `concepts/thai-subtitle-rules.md`, `concepts/vtuber-zoom-focus.md`, `concepts/edit-only-safety.md`, `comparisons/resolve-mcp-vs-python-api.md`
- Note: Verified against local repo files on 2026-12-20; no live DaVinci Resolve runtime checks performed.

## [2026-12-20] lint | Initial vault health check
- Command: `py -3.13 skills/llm-wiki/scripts/lint_vault.py wiki`
- Result: `layout=standard pages=10 log_entries=3 hard=0 soft=0` (exit 0)
- Checked: wikilinks, relative links, frontmatter, `sources:`, index completeness, orphan pages, page length, tag taxonomy, `raw/` `sha256` drift

## [2026-12-20] update | Built Obsidian MOC graph covering all tracked .md files
- Added `scripts/build_wiki_graph.py` generating 19 Map of Content pages under `wiki/maps/`
- Enriched `wiki/{entities,concepts,comparisons}/*.md` and `wiki/index.md` with direct relative Markdown links to live repo files
- Result: 0 isolated `.md` files and 1 single connected component across all tracked + `wiki/` Markdown files (verified with `--check` and `lint_vault.py`)
