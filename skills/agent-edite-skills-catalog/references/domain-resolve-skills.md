# Domain skills — DaVinci Resolve MCP

Source of truth: `skills/resolve-*/SKILL.md` and the attached MCP tool schema.
Use `resolve-mcp` as the router; domain skills own their specific workflows.

| Work | Skill | Kernel |
|---|---|---|
| Color, grades, LUTs, DRX | `resolve-color` | `docs/kernels/color-grade-kernel.md` |
| Timeline editing and cut variants | `resolve-edit` | `docs/kernels/timeline-edit-kernel.md` |
| Conform and relink | `resolve-conform` | `docs/kernels/timeline-conform-interchange-kernel.md` |
| Render and delivery | `resolve-delivery` | `docs/kernels/render-deliver-kernel.md` |
| Fusion | `resolve-fusion` | `docs/kernels/fusion-composition-kernel.md` |
| Audio and Fairlight | `resolve-audio` | `docs/kernels/audio-fairlight-kernel.md` |
| Media Pool ingest | `resolve-media-pool` | `docs/kernels/media-pool-ingest-kernel.md` |
| Read-only media analysis | `resolve-media-analysis` | `docs/guides/media-analysis-guide.md` |

## Capability boundaries

The community `davinci-resolve` MCP controls a running Resolve session through
the scripting API. Before using an action, inspect the attached schema and check
build support with `resolve_control get_version` and `check_version_support`.
An `unknown` result means probe the method; it does not prove availability.
`mcp.version` is the version the process started with; restart it after an update.

Some actions work on files without a Resolve connection: `media_analysis`
(`measure_loudness`, `mix_plan`, `assess_grade`, `grade_loop`) and `timeline
author_offline`.

All Resolve work goes through the MCP or the Python scripting API. GUI click
automation, keystroke macros and computer-use are forbidden; see `resolve-mcp`.

The old standalone Resolve Advanced MCP is removed from this repository and is
not part of the active OpenBot tool catalog. Do not route requests to its former
tool names. Repository scripts remain separate workflows; check `scripts/INDEX.md`
and state an `MCP-GAP:` before writing a new Resolve script. The similarly named
directory inside the upstream checkout is a server dependency and must remain.

## Cross-cutting rules

- Preserve source media unless the user explicitly requests a change.
- Inspect representative Resolve-rendered frames before applying a grade.
- Prefer guarded and dry-run actions where the current schema provides them.
- Read refusals and verify the resulting project or output before reporting success.

For server setup, use `skills/davinci-mcp-install/SKILL.md`; for upgrades, use
`skills/davinci-mcp-update/SKILL.md`.
