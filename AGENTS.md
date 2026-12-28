# agent-edite-davinci_resolve — Editing Agent Rules

## Local skills

List `skills/*/SKILL.md` from the repository root and read `skills/<name>/SKILL.md` before using a skill. Codex, Antigravity and any client without automatic discovery must open these files directly. Prefer this checkout over global or cached copies. OpenCode uses `skills.paths` in `opencode.json`.

This repository packages the user's existing DaVinci Resolve editing skills. It is not the MCP server implementation and does not contain footage or a Resolve project database.

## Start of task checklist (Claude Code, Codex, Hermes)

Entry points: Claude Code reads `CLAUDE.md` (a thin pointer to this file); Codex and Hermes read this file; skills live in `skills/`. Keep the rules here only.

0. Follow `skills/davinci-mcp-update/SKILL.md`, then run `uv run scripts/check_mcp_update.py` (compares the installed community MCP with the newest tag of https://github.com/samuelgursky/davinci-resolve-mcp). If it says `UPDATE`, read the upstream release notes for the new version and use `--apply` only when the install is clean; tell the user to restart the agent session so the MCP reloads. `BLOCKED` (local changes in the install) or `UNKNOWN` (offline): report it, do not force.
   If `BLOCKED` reports a missing configured install, read `.mcp.json` to identify the stale paths, then search local checkouts. Verify the candidate's `origin` is `https://github.com/samuelgursky/davinci-resolve-mcp`, `src/server.py` exists, and the configured venv Python exists and runs; check its version and working tree before use. Update only `mcpServers.davinci-resolve.command` and `args[0]` to the verified paths, preserve `env` and other settings, and rerun the checker. Never clone, overwrite local changes, or guess a replacement path. A corrected project config does not prove the active client attached the server: restart the session and probe `resolve_control get_version`; if its tools remain absent, report that the active client still needs its own MCP configuration. For OpenBot's protected Marketplace entry, follow `davinci-mcp-install`; stop if OpenBot refuses the change.
1. Read `skills/house-style/SKILL.md` and `docs/OPERATING-NOTES.md`; load the domain skill that matches the request (`resolve-mcp` is the index). If the user names a channel or project (Katy404, Aomi-mama, Armigon, Tygarina, Sakuyako-Cheris, Laffy, Kael, Hoshi_1489), read its profile in `docs/channels/` first.
   For an editing assignment, also follow `skills/project-learning/SKILL.md`: research current guidance at the start per `skills/resolve-video-enrichment/references/post-edit-review.md`, and prepare its evidence-limited review after edit verification (skip rendering unless explicitly requested).
2. Check the attached MCP tool catalog and run a read-only probe (`resolve_control get_version`; Studio MCP `get_resolve_status`). If the `davinci-resolve` MCP is disabled or unreachable, say so before falling back.
3. Search `scripts/INDEX.md` and `grep -r` in `scripts/` for an existing tool. **Never create a tool outside this repository** (no new folders on the Desktop, no temp scripts under `%TEMP%` or the home directory).
4. Only if nothing exists, print the `MCP-GAP:` line and write the script in `scripts/scratch/` (gitignored, code only, no approval needed; its output goes to `_work`, see "Where job files go"). Promote it to `scripts/` only when it is reusable: use `resolve_common`, add a test, add a row to `scripts/INDEX.md`.

## Where job files go (mandatory)

User rule: every file of a job lives in the same folder tree as that job's footage. **Before creating the first file of a job, read `skills/resolve-project-media-storage/SKILL.md`**; it owns the layout.

- **Footage folder** = the folder that holds the job's source clips, wherever it really is (`G:\My Drive\Projects\<channel>\<job>\`, `Z:\armigon\<job>\`, ...). Read it from the live project or the user; do not guess it.
- **Media a timeline uses** goes in kind subfolders: `<footage folder>\<kind>\` (`illustrations/`, `gif/`, `bgm/`, `sfx/`, `subtitles/`, ...), as the skill describes.
- **Records** go in `<footage folder>\_work\<job>\`: `job.json`, transcripts, `.drp`/`.drt` backups, readbacks, reports and work logs.
- **Throwaway files** that can be made again (frames, contact sheets, QC stills, trial renders, previews, analysis audio) go in the local `%LOCALAPPDATA%\Temp\agent-edite\<job>\`, not on Drive. Keep one version and delete that folder once the work passes review (only folders this job created). Scripts still never live there. Details: `skills/resolve-project-media-storage/SKILL.md`.
- **Never create job files in this repository**: not in `.hermes/projects/`, `work/`, `exports/` or `scripts/scratch/`. `scripts/scratch/` holds code only; a scratch script takes its output folder as an argument pointing into `_work`.
- **Source footage is never edited or deleted.** Creating `_work` and the kind subfolders beside it is allowed.
- Footage folder unknown, offline or not writable: stop and ask. Do not fall back to the repository.
- Some older scripts still hardcode an output folder under `exports/` or `.hermes/`, including several marked `ใช้ซ้ำ` in `scripts/INDEX.md` (the enrichment review chain) as well as the project-specific and one-off ones. Before running any script, check where it writes and point that constant or option at `_work`. Repo paths in `docs/channels/`, `work/` and older skill examples are history, not templates.

## Team roles (several agents on one project)

When more than one agent works on a job, each takes one role from `roles/README.md` (producer-lead, resolve-editor, render-qc, thai-content, floating-helper) and follows its file. Only the agent holding the Resolve write turn changes Resolve; everyone else reads only. By default, complete editing on the timeline without invoking `render-qc` for video rendering; run render/deliver steps only when the user explicitly requests rendering.

## Before editing

- Read `skills/house-style/SKILL.md` and `docs/OPERATING-NOTES.md`, then load the skill matching the actual request. Use `read_file` if a project skill is not yet registered in `skill_view`.
- Skills are in `skills/`; Resolve manuals and kernels live under `docs/`. `docs/related-skills/` and `docs/skill-variants/` are archives, not default editing instructions.
- Current explicit user instructions govern scope. Historical skill usage does not authorize a new edit, render, import, relink, cleanup, or database patch.
- **No rendering by default (edit-only completion):** Skip all rendering and Deliver-page exports (including test renders and burn-in QC renders) unless the user explicitly asks to render. Finish all timeline edits cleanly in DaVinci Resolve, save (`SaveProject()`), verify via readback/stills, and wait for the user's explicit command before queuing or running any render.
- Discover the live project, timeline IDs, exact Resolve build, resolution, both frame-rate settings, media paths, and existing video/audio/subtitle coverage before writing.
- Preserve the project's approved aspect ratio. Do not automatically turn a 16:9 project into 9:16 or assume settings from another project.

## Allowed tools: Resolve MCP and Resolve Python ONLY (Strict Mandate)

All DaVinci Resolve editing, cutting, conforming, grading, audio mixing, track modification, and rendering work MUST go through exactly two authorized channels:
1. **DaVinci Resolve MCP servers** (`davinci-resolve` community MCP and `DaVinci Resolve Studio` built-in MCP)
2. **Python scripting API** utilizing `scripts/resolve_common.py` (`connect_resolve`, `require_resolve`, `preserved_state`) or standalone verified scripts in `scripts/`.

### STRICTLY PROHIBITED:
- **NO screenshots/GUI automation** (e.g. `pyautogui`, `pynput`, `win32gui` mouse/keyboard clicking, computer-use).
- **NO keystroke macros or hotkey emulation**.
- **NO browser automation** to manipulate Resolve.
- **NO external non-Resolve video editing software** (e.g. Premiere, CapCut, ffmpeg-only assembly when timeline editing is requested).
- **Exceptions that are not Resolve control**:
  - `ffprobe`/`ffmpeg` for **read-only** media analysis, probe, and render QC verification (see Verification section).
  - Last-resort offline SQLite database inspection/patching when Resolve is completely closed and a verified `.drp` backup exists.

### Tool Inventory & Capabilities

**A. `davinci-resolve` MCP** (community server `davinci-resolve-mcp`; its exact checkout and Python paths come from `.mcp.json`, and `scripts/check_mcp_update.py` reports the installed version). Tools are grouped by domain; each takes an `action`:

| Domain | Tools & Primary Actions |
|---|---|
| Session / meta | `resolve_control` (`get_version`, `runtime_mode`, `check_version_support`, `search_api`, `describe_api`, `api_truth`, `get_page`, `open_page`, `save_state`, `restore_state`, `report_issue`), `setup`, `knowledge`, `layout_presets`, `script_plugin` |
| Projects | `project_manager` (`list`, `get_current`, `snapshot`, `create`, `load`, `save`, `close`, `export_project`, `import_project`, `archive`), `project_manager_folders`, `project_manager_database`, `project_manager_cloud`, `project_settings` (`get_setting`, `set_setting`, `project_summary`) |
| Media | `media_storage`, `media_pool` (`get_root_folder`, `get_current_folder`, `set_current_folder`, `import_media`, `create_timeline`, `create_timeline_from_clips`, `append_to_timeline`, `import_timeline`), `media_pool_item` (`get_clip_property`, `set_clip_property`), `media_pool_item_markers`, `folder`, `media_analysis` |
| Timeline | `timeline` (`list`, `get_current`, `set_current`, `get_track_count`, `get_items_in_track`, `probe_timeline_structure`, `detect_gaps_overlaps`, `duplicate`, `duplicate_clips`, `copy_clips`, `move_clips`, `edit_as_copy`, `insert_generator`, `export`, `lock`, `unlock`), `timeline_frame`, `timeline_markers`, `timeline_versioning` (`begin_run`, `archive_current`, `diff_versions`, `rollback`), `timeline_ai` (`create_subtitles`, `set_subtitle_preset`, `detect_scene_cuts`, `grab_still`) |
| Planned edits | `edit_engine` (`plan_selects`/`execute_selects`, `plan_tighten`/`execute_tighten`, `plan_silence_ripple`/`execute_silence_ripple`, `plan_swap`/`execute_swap`, `conform_lint`, `list_plans`, `get_plan`) |
| Timeline items | `timeline_item` (`get_name`, `get_start`, `get_end`, `get_duration`, `get_property`, `set_property`), `timeline_item_markers`, `timeline_item_takes`, `timeline_item_color`, `timeline_item_fusion` (`get_comp_count`, `add_comp`, `import_comp`, `export_comp`) |
| Color | `graph`, `color_group`, `gallery`, `gallery_stills`, `lut`, `dctl` |
| Fusion | `fusion_comp` (`get_tool_list`, `add_tool`, `connect`, `get_input`, `set_input`, `add_keyframe`), `fuse_plugin` |
| Delivery (only when a render is requested) | `render` (`prepare_render_job`, `add_job`, `start`, `get_job_status`, `verify_output`, `list_jobs`, `delete_job`), `render_presets` |

Action names above were checked against the v11.6.0 tool schema on 2026-12-20 (37 tools). The attached schema always wins over this table. Since v5 the server has had breaking releases: deletes and other guarded actions may answer with a preview and a confirm token, so read the result before you report success. `resolve_control` `ui_state`, `get_edit_history` and `undo_last_edit` work on macOS only; on Windows recover from the `.drp` backup or `timeline_versioning`.

Matching domain skills in `skills/`: `resolve-edit`, `resolve-color`, `resolve-audio`, `resolve-fusion`, `resolve-media-pool`, `resolve-media-analysis`, `resolve-conform`, `resolve-delivery`, `resolve-rough-cut`, `resolve-tighten-recording`, `resolve-video-enrichment`, with `resolve-mcp` as the index.

**B. `DaVinci Resolve Studio` MCP** (Blackmagic's built-in server, Resolve 21.1+):
- Discovery (read-only): `get_resolve_status`, `get_whats_new`, `search_scripting_api`, `get_scripting_api`, `get_scripting_docs`.
- Execution: `run_script` (sandboxed Python for execution on the running host); `run_script_unsafe` only when `run_script` is demonstrated insufficient and explicitly authorized.
- Assets: `list_luts`, `generate_lut`, `delete_lut`, `list_dctls`, `update_dctl`, `delete_dctl`.
- `launch_resolve`: only when the user explicitly requests starting Resolve.

**C. Python Scripting API via `scripts/`** — the catalogue is `scripts/INDEX.md` (task → script → scope). Do not duplicate script lists here.
- Shared plumbing: `scripts/resolve_common.py` (`connect_resolve`, `require_resolve`, `preserved_state`, `api_has_method`), `resolve_preflight.py` (`--need`, `--list-tools`, `--probe-api`), `backup_drp.py` (`export_verified`).
- Scope labels in the index: `ใช้ซ้ำ` (any project), `p2` / `armigon` / `sakuyako` (project-specific constants), `ครั้งเดียว` (one-off; use as an example only).

**D. Other MCP servers, and what is not installed.** The full list with install paths is the "MCP servers" section of `README.md`.
- `hyperframes`, `filmcraft` and `descript` are attached to OpenBot agents. They never control Resolve. Use them only when the user asks for that product or for an asset made with it; they are not a fallback for Resolve timeline work. `hyperframes` and `descript` are cloud services: uploading footage to them needs the user's explicit request.
- `davinci-resolve-advanced` was removed from this repo and is not a separately registered service. The main upstream `davinci-resolve-mcp` checkout has its own `resolve-advanced/` dependency directory; keep that directory in the install because the main server imports files from it.

## Tool Selection Hierarchy: MCP First, Scripting API Second (Mandatory)

For any task touching DaVinci Resolve, follow this exact sequence:
1. **Check the `davinci-resolve` MCP first** (Inventory A). Read the tool schema. Use `resolve_control get_version` and `check_version_support`.
2. **Execute via MCP** when a tool/action covers the task. Always test with a read-only probe call first.
3. **Fallback to Resolve Python Scripting API** only when:
   - No matching MCP tool or action exists in the current version.
   - An MCP call fails due to a recorded build limitation or bug.
4. **Mandatory Documentation Line before script writing:**
   `MCP-GAP: <tool/action checked> -> <result/reason for script fallback>`
5. Script location and standards:
   - New script: `scripts/scratch/` first, promoted to `scripts/` only when reusable (checklist step 4).
   - Always connect using `scripts/resolve_common.py:connect_resolve`.
   - Wrap state mutations in `preserved_state(resolve)`.
   - Read back and verify every modification.
6. If neither MCP nor Python Scripting API supports the feature, mark task as `BLOCKED` with evidence. Never invent method names.
7. Always end each task by reporting the path used (`davinci-resolve` MCP, Studio MCP, or Python script) and the rationale.

## Editing Architecture and House Rules

### 1. Track Architecture Standards
- **16:9 Landscape Video:**
  - `Video 1`: Base Footage (Gameplay + VTuber webcam)
  - `Video 2`: `VTuber Zoom` (Adjustment Clip track with Fusion Transform)
  - `Video 3`: `REACTIONS` (Overlays, GIFs, popups, illustrations)
  - `Subtitle 1`: Native Thai Subtitles (always on top, unaffected by Adjustment Clips)
- **9:16 Vertical Shorts / TikTok:**
  - `Video 1`: `Game Top` (Cropped & panned gameplay in top frame)
  - `Video 2`: `REACTIONS` (GIFs / popups)
  - `Video 3`: `VTuber Bottom` (Framed avatar in bottom frame)
  - `Video 4`: `VTuber Zoom` (Adjustment Clip track zooming the avatar)
  - `Subtitle 1`: Native Thai Subtitles (always on top; **always use exact preset `mitr-short`** on 9:16 vertical timelines, never `Mitr-short-001`)

### 2. VTuber Zoom Focus Guidelines
- **Target Adjustment Clips only**: Never modify underlying Video 1/3 clips or audio/subtitle tracks.
- **Focal Point**: Avatar centered (`Center X / Y`), scale adjusted so avatar is the dominant subject.
- **Framing**: Frame from head to chest/hands.
- **Headroom**: Maintain ~5–8% headroom above the head.
- **Crop Prohibition**: NEVER cut off the head, face, ears/hair ornaments, or hands. If tight framing risks cropping, reduce zoom level.
- **Subtitle & HUD Safety**: Ensure no critical HUD or subtitle overlap.

**QC gate สำหรับ Zoom Focus:** ยืนยันว่าตัวละครในทุกช่วงเป็น Armigon ก่อนซูม; ตรวจภาพเต็มเฟรม ไม่มีขอบดำหรือ blur ที่เพิ่มจาก `Adjustment Clip`; อ่าน `Center`/`Size` และ keyframe ของ transform พร้อม `MotionBlur` เพื่อประเมินความเสี่ยงการสั่น แล้วตรวจภาพเคลื่อนไหวเมื่อจำเป็น เทียบภาพเฟรมเดียวกันเมื่อเปิด/ปิด `Adjustment Clip` เพื่อแยกการตัดเขา/มือหรือ overlay ที่มีอยู่ใน source ออกจากผลของ zoom ภาพ still และการไม่พบ keyframe ใน input ที่ตรวจไม่ใช่หลักฐานว่า motion ทุกเฟรมไม่มีอาการสั่น บันทึกผลและขอบเขตหลักฐานตาม `skills/resolve-video-enrichment/references/adjustment-focus.md`.

### 3. DRT Transfer Pattern for Safe Track Injections
Direct API insertion (`InsertGeneratorIntoTimeline`) can misplace clips across track indices on complex timelines. The verified bulletproof pattern:
1. Export timeline to DRT: `timeline.Export(drt_path, resolve.EXPORT_DRT, resolve.EXPORT_NONE)`
2. Parse and inject target track/clips via `scripts/drt_focus_track.py`
3. Import back into project: `media_pool.ImportTimelineFromFile(drt_path)`
4. Read back and verify all original tracks against baseline.

### 4. Safety and Recoverability
- Never overwrite source footage.
- Always export a verified `.drp` backup before running batch operations (`backup_drp.py`).
- Work in recoverable variants (`_focus_variant`, `_bak`). Only update original master timelines upon explicit user instruction.
- Always save via `project_manager.SaveProject()` and read back all modified items.
- If Resolve closes itself or hangs mid-task, recover without asking (user-authorised 2026-10-28): run `uv run scripts/resolve_recover.py --project "<current project>"`, then re-verify the item that was in flight and continue. Do not use it to quit a healthy Resolve with other work open.

## Livestream highlight finding (Thai-audio mp4 from YouTube lives)

Merged from the `agent-seacrh-virus-cut` repo on 2026-11-02 (that folder is kept unchanged as history). For "find the interesting moments / cut highlights from these stream files":

- Start from `highlight` (`skills/highlight/SKILL.md`: one-page map, `python pipeline.py status` prints the next step), then `long-video-highlight-clipping` (full funnel + pitfalls), then `new-channel-job-setup` for a new channel/folder, `timeline-naming-convention`, `resolve-project-folder-targeting`, `user-feedback-capture` after the user reviews clips, and `llm-wiki` when maintaining `docs/highlight/wiki/` (follow its own `AGENTS.md`; `raw/` and old log entries are immutable).
- Job variables: one `<footage folder>\_work\<job>\job.json` per job (template and Thai brief: `docs/highlight/prompt-template.md`). Set `HIGHLIGHT_JOB` to its absolute path; `scripts/highlight/config.py` raises without it. All job artifacts stay in that folder, not in this repository.
- Pipeline: from `scripts/highlight/`, `uv run --extra asr --extra media python pipeline.py status|inventory|features|shortlist|fulltext|readpacks|readbriefs|proposals|sheets|packets|briefs`, then `resolve_clips.py <probe.json>` and `build_timelines.py` / `build_timelines.py calls <start> <end>` for MCP payloads. Catalogue: `scripts/INDEX.md` section 9. Tests: `uv run --extra dev python -m pytest -q tests/highlight`.
- Deps (managed via `pyproject.toml` / `uv.lock`, Python 3.12): extras `media` (`numpy`, `pillow`), `asr` (`faster-whisper`, `numpy`, `pythainlp`, `torch`, `transformers`), `dev` (`pytest` + test deps); on Windows NVIDIA also `nvidia-cublas-cu12 nvidia-cudnn-cu12` (`gpu_env.setup()`). Run `tools/gpu_smoke.py` before `transcribe`.
- Rules: never edit or delete source footage (the only thing this pipeline adds to a footage folder is `_work\`); read inventory, fps and Resolve clip IDs live every job. Whisper Thai text is unverified: flag low-confidence clips. Verify reviewer subagents with the schema test, not their summaries. Timelines are assembly only (house-style). Never upload to YouTube unless asked.

## Finish of task: record what you learned

Record reusable learnings in the matching skill/docs and improve a reusable tool when useful. Follow `skills/project-learning/SKILL.md` for the verification tier. Don't invent a lesson when there was none, change Resolve state without authorization, or publish a release for a live-only edit.

Before reporting done:

- Channel facts -> `docs/channels/`; a new failure rule -> `docs/OPERATING-NOTES.md`; reusable workflow/trap -> matching `skills/<domain>/SKILL.md`; user taste correction -> `house-style/SKILL.md`.
- Skills live only in this repo's `skills/`, never only in a global folder (`~/.claude`, `~/.codex`, `~/.hermes`, `~/.agents`). Search existing skills first: if one covers the work, update it and bump its `version`; create a new skill only when none fits (project-learning, "Writing or updating a skill").
- Reusable scripts belong in `scripts/`, use `resolve_common` for Resolve work, have tests, and appear in `scripts/INDEX.md`; one-off code remains in `scripts/scratch/` (code only).
- Skip pytest in the live Resolve iteration loop; use a test timeline and read back the edits. For tracked skill, script, or docs changes, refresh the manifest first and run the targeted bundle check plus any affected code tests. Run the full suite before release or when changing shared validation, packaging, or test infrastructure.
- For repo-level Python checks, inspect the root `.venv` before creating one and record whether it pre-existed. Reuse a suitable environment. From the repository root, remove a test-only `.venv` after checks only if this task created it; in PowerShell, verify the resolved target before deletion and confirm cleanup with `Test-Path` because `.venv` is ignored by Git:
  ```powershell
  $repoRoot = (Get-Location).Path
  $venvPath = (Resolve-Path -LiteralPath '.venv').Path
  if ($venvPath -ne (Join-Path $repoRoot '.venv')) { throw "Unexpected venv path: $venvPath" }
  Remove-Item -LiteralPath $venvPath -Recurse -Force
  if (Test-Path -LiteralPath '.venv') { throw 'Temporary venv was not removed' }
  ```
  Never remove a pre-existing or nested environment.
- Read `git status` and stage only this task's intended files. Never stage footage, renders, `.drp`/`.drt`, `.env`, credentials, or unrelated pre-existing changes.
- Write release notes in Thai as bullet points, include only verified changes/results, and save the bullets to `notes.txt` at the repository root (gitignored; release notes are repository maintenance, not job files). Preview the default patch bump with `uv run scripts/release.py --title "<หัวข้อไทย>" --notes-file <ไฟล์>`; publish with the same command plus `--publish`. Use `--bump minor|major` only when the change warrants it. The helper updates `VERSION` and `RELEASE-NOTES.md`, refreshes and verifies `docs/skills-manifest.json`, commits those three paths only, creates a version tag, pushes `main` and the tag, and creates a GitHub Release. Verify the tag/release and report failures honestly; never force-push or move an existing tag.
- Every release entry (RELEASE-NOTES.md and GitHub Release) has three parts, in order:
  1. `### รายละเอียด`: your Thai bullets, saying what changed and why, and the verified result.
  2. `### Skill ที่อัปเดต`: one line per skill under `skills/`, with ใหม่/แก้ไข/ลบ and the files touched inside it.
  3. `### ไฟล์ที่เปลี่ยน`: every file changed since the previous tag, marked เพิ่ม/แก้ไข/ลบ/เปลี่ยนชื่อ, capped at 40 lines.
  `release.py` generates parts 2 and 3 from `git diff --name-status <previous tag> HEAD`. Do not type them into the notes file. Commit and push the task's content commit before running `--publish`: the helper needs a clean tree with `HEAD == origin/main`, and it reads the diff from `HEAD`. A local-only `.mcp.json` blocks the clean check: copy it outside the repository, `git checkout -- .mcp.json`, release, then copy it back. Never `git stash` it; all worktrees share one stash list. Check the dry-run preview: if part 2 or 3 lists files that are not this task's, say so in the bullets instead of hiding them.
- Include the release URL/version and Thai bullet summary in the final report. If auth, network, tests, or push prevent release, state the exact blocker; never claim a release that was not verified.

## Verification and handoff

Save with `ProjectManager.SaveProject()`. Read back every modified target and restore the original active project/timeline, playhead, page, folder, and track states. Verify each batch item, not just one example. **Do not render by default** — finish at verified timeline state (including readback and native still checks where needed; native still export can omit subtitles) and wait for the user to ask before rendering. Only when rendering is explicitly requested, require Complete status, a nonempty output, ffprobe video/audio verification, and visual QC.

Only report what was actually verified. Skills/documents are not proof that a tool is installed or an API works on the currently running build. This packaging task does not itself authorize connecting to or changing Resolve.
