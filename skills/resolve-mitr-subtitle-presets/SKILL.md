---
name: resolve-mitr-subtitle-presets
description: "Apply Mitr subtitle presets to 16:9 and 9:16 Resolve tracks."
version: 0.2.6
author: Hermes
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [DaVinci-Resolve, Subtitles, Fonts, Thai, Presets]
---

# Mitr Subtitle Presets for Horizontal and Vertical Timelines

Loads the user's saved Subtitle *track* presets (Inspector > Load Preset) onto
DaVinci Resolve subtitle tracks by script, picking the exact approved preset by timeline
orientation: landscape 16:9 vs portrait 9:16 Shorts. It does NOT create cues,
retime captions, or invent styles. It only copies an existing preset. Uses the
stdlib plus Resolve's own scripting bridge. Resolve has no preset API, so the
write goes into the disk-database `Project.db` while the project is closed.

## Keep-open route first (no Project.db write)

No styled DRT at hand (the normal case for `mitr-short`): patch the preset from
`User.db` into the timeline's own DRT with `scripts/drt_set_subtitle_preset.py`;
steps in `thai-subtitles-resolve`, `references/srt-insertion-and-presets.md`,
"โหลด preset ผ่าน DRT โดยไม่ปิด Resolve". The `Project.db` route below is the
last resort.

When a DRT already holds a Subtitle track with the wanted style (for example
`.hermes/kt404-hl/batch/pilot_edit.drt`, `Mitr Font`), prefer
`py -3.13 -m scripts.drt_clone_subtitle_style --timeline <src> --new <name> --styled <drt> --workdir <dir>`:
export -> clone the styled track with the timeline's own cues -> import as a new
timeline -> every track, gain and fade read back equal to the source. Resolve
stays open and the source timeline is untouched. Check one burned-in render to
see the style. Bunny Girl ep5 (2026-11-07): 48 cues, Fusion zooms equal within
1e-15 (the DRT keeps 15 significant digits, so compare transforms with a
tolerance). Reference DRTs on disk: 16:9 `Mitr Font` =
`.hermes/kt404-hl/batch/pilot_edit.drt`; 9:16 legacy `Mitr-short-001` =
`.hermes/projects/bunny-girl-ep3/vertical/v916.drt` (used historically for Bunny Girl ep5
9:16, 2026-11-07, and Bunny Girl ep1 9:16 after a DRT gap edit lost the style, 2026-11-21; V1 crop and Fusion zooms read back equal). Do **not** clone the subtitle style from `v916.drt` for new timelines: it carries the old `Mitr-short-001` style (pre-2026-12-05); the current required 9:16 preset is `mitr-short`. Any DRT export/import of a 9:16 timeline can drop a `mitr-short` style that was applied by the `Project.db` patch: re-check the style bytes, and check one burned-in subtitle frame only when the user has authorized a render (otherwise report subtitle picture QC as not checked). The MCP `timeline_ai set_subtitle_preset` is not a substitute for a
plain track style: it only carries animated presets (`FusionCompHolderItems`)
and refuses with "No animation preset".

## When to Use

- "load preset Mitr Font ให้ทุก timeline", "ใส่ฟอนต์ Mitr ให้ซับ"
- "จัดการ font mitr แนวนอน / แนวตั้ง", "ซับ shorts ใช้ mitr-short"
- Batch-applying one subtitle style across many timelines without clicking
  Inspector > Load Preset per track.

## Prerequisites

- Windows, Resolve Studio running (verified on 21.1.0.17), project open, on a
  **Disk** database (`pm.GetCurrentDatabase()['DbType'] == 'Disk'`).
- Python 3.10+ (`python`). Python 3.14 `compression.zstd` (or `pip install
  zstandard`) is optional and only used for the `--list` font summary.
- The preset must already be saved in Resolve (Inspector > Save Track as Preset).
- Scripting paths used: `C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting`
  and `C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll`.
- For any future write-enabled implementation: a verified `.drp` backup and
  explicit user approval after showing the dry-run plan and exact affected
  timeline/track list. Merely naming a preset or timeline is not authorization.
- Resolve must be fully closed before any offline `Project.db` patch. If the
  helper cannot guarantee that condition, do not run `--apply`; use a supported
  Resolve action or stop as `BLOCKED` and report the limitation.

## How to Run

Use the repository helpers after checking the Resolve MCP catalog and recording
an `MCP-GAP:` if it lacks preset loading. `scripts/load_subtitle_preset.py` is
read-only discovery/dry-run planning (its `--apply` stays blocked). The nested
skill copy is a compatibility wrapper, not an independent database writer.
The only writing route is the reviewed `scripts/load_subtitle_preset_auto.py`
(verified `.drp` export -> graceful Resolve close -> offline patch by
`scripts/patch_subtitle_preset_offline.py` -> relaunch -> readback), and only
under the `AGENTS.md` exception gates: explicit user approval after the dry-run
plan and exact timeline/track list are shown, a verified `.drp`/SQLite backup,
and Resolve fully closed before any byte is written. If those gates cannot be
met, stop as `BLOCKED` and report the limitation; never bypass them with
ad-hoc SQLite. Always dry-run first and present the exact plan.

## Quick Reference

Preset mapping in the user's library (historical survey, verified on project KT404_2026-09-29:
30 tracks of 1920x1080 used Mitr Font, 30 tracks of 1080x1920 `_9x16` used
Mitr-short-001; current required vertical preset is `mitr-short` only):

| Orientation | Raster | Preset | Notes |
|---|---|---|---|
| horizontal (แนวนอน) | 1920x1080 | `Mitr Font` | Mitr SemiBold, default position |
| vertical (แนวตั้ง) | 1080x1920 | `mitr-short` | **Required** vertical preset (171 bytes in `User.db`); never use `Mitr-short-001` |
| (legacy/deprecated) | 1080x1920 | `Mitr-short-001`, `mitr` | Do not use for new 9:16 timelines; user mandated `mitr-short` only (2026-12-05) |

```
python scripts/load_subtitle_preset.py --list
python scripts/load_subtitle_preset.py --preset "Mitr Font" --orientation horizontal
python scripts/load_subtitle_preset.py --preset "mitr-short" --orientation vertical
python scripts/load_subtitle_preset.py --preset "Mitr Font" --all-timelines
python scripts/load_subtitle_preset.py --preset "Mitr Font" --timeline "TL name" --timeline "TL 2"
```

`--apply` currently exits before writing any database bytes. Use this helper
for read-only discovery and dry-run planning only.

Other flags: `--user` (default guest), `--project-db`, `--user-db` overrides.
No target flag = current timeline only.

## Procedure

1. `--list` and confirm the exact preset name. Preset names are case- and
   punctuation-sensitive. If the user's requested name differs from the saved
   name (for example `Mitr-Font` vs `Mitr Font`), do not silently substitute;
   show both names and ask which exact preset they intend.
2. Dry run per orientation. Output lists every subtitle track and
   `already_matches`, then `N of M subtitle track(s) would change.`
   A mixed project (16:9 + `_9x16` copies) needs **two** runs: horizontal with
   `Mitr Font`, vertical with `mitr-short`. Never `--all-timelines` one
   preset over a mixed project.
3. `load_subtitle_preset.py --apply` is unavailable by design (it cannot verify
   Resolve fully exited). Do not work around that helper's gate with the nested
   copy or a direct SQLite command. If a write is approved under the gates in
   "How to Run", use `scripts/load_subtitle_preset_auto.py --timeline ... --preset ... --apply --backup-dir <footage folder>/_work/backups`:
   it saves, exports a verified `.drp`, closes Resolve gracefully, verifies no
   Resolve process holds the database, patches only the named timeline's
   subtitle-track row, relaunches, and reads back every cue against the
   pre-patch snapshot. Re-run the dry run afterwards and require
   `already_matches=True`.
4. Report `verified_tracks`, `changed_tracks`, cue counts, backup dir; ask the
   user to eyeball one horizontal and one vertical timeline in the viewer.

How it works (for debugging): presets live in
`<library>\Resolve Projects\Users\guest\User.db`, `SM_User.FieldsBlob`, key
`SubtitlePresetsBA`. A styled track stores the identical bytes under
`EffectFiltersBA` in `Sm2TiTrack.FieldsBlob`. Library path comes from
`%APPDATA%\Blackmagic Design\DaVinci Resolve\Preferences\dblist.conf` (drive
colon stripped, e.g. `G\My Drive\...`). Orientation comes from
`Timeline.GetSetting("timelineResolutionWidth"/"timelineResolutionHeight")`.

## Pitfalls

- `load_subtitle_preset_auto` on a large project: Armigon Shorts 2026-10 (96 timelines) needed more than 90 s to exit, so the first `--apply` stopped with 'did not close gracefully' and wrote nothing. The close timeout is now 240 s; if it still trips, reopen with `resolve_recover.py --project` and rerun. 48 `_9x16` tracks then patched in one relaunch (2,405 cues, every LOAD_OK), and a second dry run read `already_matches=True` on all 48 (2026-11-12).
- `No target timeline has a subtitle track (orientation=vertical)` is normal
  for a project with only 16:9 timelines. It's not a bug.
- `DB has N subtitle tracks but Resolve reports M`: unsaved new tracks. Save in
  Resolve and rerun.
- A track added by SRT import has no `EffectFiltersBA` (unstyled stub). The
  script appends the key, which reproduces Resolve's own bytes exactly.
- Re-importing an SRT (DeleteTrack/AddTrack) resets the track style. Reapply
  the preset afterwards.
- Projects sit in nested folders (`Projects\Tygarina\2026-09-30\<name>`). The
  script globs recursively and requires the DB to contain the target timeline IDs
  (`GetUniqueId()` == `Sm2Timeline_id`).
- Never write while the project is open; the script refuses if Save/Export/Close
  fails. Don't hand-edit `pointSize` to change Inspector Size (8.14286 is the
  descriptor, not the UI size). Save a new preset in the UI instead.
- Running with a preset that already matches is a no-op (`Nothing to do`).
- Any future approved writer must snapshot each target timeline (cue text and frames, video/audio items, track states, range) and diff after. The current helper is dry-run only and has no live-write verification.
- This agent cannot reliably read Inspector/viewer screenshots and viewer capture is prohibited by the repo rules; ask the user to eyeball one vertical timeline at a stated cue timecode.
- In this repo the SQLite write needs explicit approval after the dry-run plan is shown (house-style); naming the preset alone is not enough.

## Verification

For `load_subtitle_preset.py`, preserve the dry-run report and state that the preset
was not applied. For the gated `load_subtitle_preset_auto.py` route, preserve the
dry-run plan and approval, the verified backup path, and the post-write dry run
(`already_matches=True`) plus cue/track readback; without those, report the
preset as not verified.
