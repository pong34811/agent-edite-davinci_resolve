---
name: resolve-mcp
description: Orientation and index for DaVinci Resolve MCP work — grading, editing, conforming, delivery, media analysis — plus MCP capability checks, installation and updates. Load this for a map of the domain skills and the cross-cutting safety rules. The per-domain skills (resolve-color / resolve-edit / resolve-conform / resolve-delivery / resolve-media-analysis) carry the depth and self-trigger on their own descriptions; use this as the map, or when a task spans several domains.
version: 0.5.4
author: Warit (pong34811), Hermes Agent
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [Resolve, MCP, Index]
---

# DaVinci Resolve MCP — Index

Orientation for any Resolve MCP task. This is the **map, not the depth** — each

domain skill below carries its own routing and triggers on its own `description`.

Open the one that matches, or use this when a task spans several domains. This

skill does not auto-load the others; it points at them.

## Allowed channels

Only the Resolve MCP servers and the Resolve Python API. The full list of what is allowed and forbidden is `AGENTS.md` "Allowed tools".

## Install and update

- New install or stale client path: `davinci-mcp-install`.
- Check and apply a clean upstream update: `davinci-mcp-update`.
- Repo client paths live in `.mcp.json` and `.codex/config.toml`; other clients have independent settings.
- If OpenBot refuses a change to its protected Marketplace entry, stop and report the exact paths the user needs to enter there. Never delete an old install while an active client still points to it.

## Domains

| Task | Skill | Kernel | Any-MCP-client prompt |
|---|---|---|---|
| Grading, looks, shot match, LUT/CDL/DRX | `resolve-color` | `color-grade-kernel.md` | `/color_grade_workflow` |
| Cutting, trimming, ranges, variants, changelist | `resolve-edit` | `timeline-edit-kernel.md` | `/timeline_edit_workflow` |
| Conform, relink, interchange, finishing checks | `resolve-conform` | `timeline-conform-interchange-kernel.md` | `/conform_workflow` |
| Render, delivery targets, output checks | `resolve-delivery` | `render-deliver-kernel.md` | `/delivery_workflow` |
| Fusion comps (titles, MG, VFX) | `resolve-fusion` | `fusion-composition-kernel.md` | `/fusion_workflow` |
| Audio / Fairlight (tracks, buses, loudness) | `resolve-audio` | `audio-fairlight-kernel.md` | `/audio_workflow` |
| Media pool ingest / organize / multicam | `resolve-media-pool` | `media-pool-ingest-kernel.md` | `/media_pool_workflow` |
| Reading/analyzing source media | `resolve-media-analysis` | `media-analysis-guide.md` | `/analyze_media` |

## Less-common domains (no dedicated skill — go straight to the kernel/tool)

These have real coverage but low enough traffic that they route through this

index rather than their own skill:

- **Project lifecycle** — create/export/import/archive/restore projects,

  databases, settings, presets: `project_manager` compound tool →

  `docs/kernels/project-lifecycle-kernel.md`. Create and

  restore projects through the MCP tool (`create`, `import_project`)

  — never through Resolve's own "Save Current Project" dialog: a save-as copy

  is a manual GUI step with no read-back, so it cannot be verified.

  `project_manager create` takes `name` plus `media_location_path`

  (Resolve 20.2.2+), so it does not need the dialog at all; measured on

  21.1.0.17 it created `Agent Editing` with no modal. `project_settings

  set_name` is the opposite case: it returned `False` on the same build and

  cannot name a never-saved project, so it is not a way around the prompt.

  **Trap: never call `SaveProject()` on an Untitled Project** (such as immediately
  after launching Resolve): calling save without a name triggers the native
  GUI modal "Save Current Project", blocking all API and MCP calls until a human
  clicks Cancel. Always navigate to `<channel>/<YYYY-MM>` via `project_manager_folders`,
  check if the project exists, and call `project_manager create` (or Python
  `pm.CreateProject(name, media_location_path)`) before saving.
  Note that `timelinePlaybackFrameRate` cannot be set via API on 21.1.0.17
  (reads 24 fps); ask the user to adjust it in Project Settings → Master Settings.

- **Review / annotations** — timeline markers, review reports, annotation

  copy/move/scope: `timeline_markers` → `docs/kernels/review-annotation-kernel.md`.



- **Extension authoring** — install/remove Fuse/DCTL/Lua-Python plugins:

  `script_plugin` → `docs/kernels/extension-authoring-kernel.md`,

  `docs/authoring/`.

## Read the build before you promise a capability

**The scripting API changes per PATCH release, not per major one.** "Resolve 21"

is not a fine enough label to reason from: `GetFairlightPresets` exists on 20.2.2

and not on 19.1.3, and three surfaces reported in 21.0.4 are absent from 21.0.2.

Guidance given without knowing the build is how an agent ends up insisting a

method is there when it is not (issue #132).

So, before describing what is possible:

1. `resolve_control get_version` → note **both** `version_string` (the Resolve

   build) and `mcp.version` (this server).

2. `resolve_control check_version_support` → every recorded gate this build does

   **not** clear. With a `symbol`, it answers for one method.

3. `resolve_control api_truth "<topic>"` → each fact now carries a

   `version_context` saying whether it was measured on an older, newer, or

   identical build. **An older measurement is a prior, not a finding.**

Two failure modes worth naming, because neither announces itself:

- **`unknown` is the common answer, and it means probe — not yes.** Only

  surfaces with recorded evidence are gated; most of the API has never been

  version-bisected. Absence from the unavailable list is not a promise that a

  method exists.

- **`mcp.version` is the version this process STARTED with.** A running server

  keeps executing it, so `git pull` does not refresh the ledger until restart —

  an `api_truth` miss may mean "stale server", not "no known issues".

When a build is too old for what was asked, say so and name the floor. Do not

offer the call and let it fail.

## Cross-cutting rules (always)

- **Source media is sacred** (AGENTS.md): never modify, transcode, convert, proxy,

  relink, or derive source media unless explicitly asked. Outputs go to sidecars,

  scratch, or the analysis project root.

- **Frame-first color**: inspect Resolve-rendered frames before applying any

  grade/look/LUT/CDL/DRX, and preserve a recoverable grade version.

- **Guards refuse rather than fabricate** — read a "refused" message before
  retrying (usually log-encoded frames, missing media, or a missing optional
  dependency).
- **Read back every change**: a return value alone does not prove the operation worked.

## Deeper references

- `AGENTS.md` — canonical brief + the `## Domain Routing` index (all platforms).
- `docs/SKILL.md` — operating reference for the MCP server.
- `docs/kernels/` — per-action depth.
- `references/target-resolution.md` — confirm which timeline/clip the user means before adding or editing, the native read-only probe, and common placement mistakes.

## Tool selection (MCP first)

Before any script, check the davinci-resolve MCP catalog; write a Resolve Python scripting-API script only after a stated `MCP-GAP:` line shows the MCP lacks the tool/action. Follow `AGENTS.md` "Tool selection" and run `python scripts/resolve_preflight.py --need <tool[.action]>`.

### Compound tool domains

The tool and action table is `AGENTS.md` "Tool Inventory & Capabilities"; the attached schema of the session always wins. For Resolve 21.1 additions read `docs/guides/resolve211-agent-guide.md`.

### Official Resolve scripting MCP (second line, before a hand-written script)

If the `davinci-resolve` tool has no matching action, check the official Resolve MCP before writing a file in `scripts/`: `get_whats_new` (features newer than your training), `search_scripting_api` / `get_scripting_api` (confirm the method exists on this build), then `run_script` for a one-off. Use `run_script_unsafe` only with explicit user approval. Record the result in the `MCP-GAP:` line.
