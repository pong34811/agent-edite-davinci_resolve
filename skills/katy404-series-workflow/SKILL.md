---
name: katy404-series-workflow
description: "Day-by-day rice series edit, review, and delivery."
version: 0.1.1
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Katy404, Rice Series, Day-by-Day, Video, Editing, QC, Deliverable]
---

# Katy404 Rice Series Workflow

End-to-end workflow for the Katy404 “ปลูกข้าว” (rice planting) series: day-by-day video creation, edit, review, QC, and delivery. Each day is a separate job with its own source file, brief, timeline, and QC report. Track series progress (day count, cumulative followers, progress toward 10K) so you can resume and report at any time.

## When to Use

- Starting a new day of the rice planting series
- Resuming a previous day’s workflow
- Tracking series progress toward the 10K follower goal
- Managing day-specific source files, briefs, timelines, and QC reports
- Reporting to the team or the user about series status
- Running revision rounds per day (audio sync, subtitle timing, missing word)

## Prerequisites

- Series setup: create a series folder `<series footage folder>/_work/` (e.g., `G:/My Drive/Projects/Katy404/rice-planting/_work/`) and a `series.json` tracking progress
- Day-specific source file (e.g., `2026-12-01 10-00-00.mp4`) in the project folder
- Verified `.drp` backups for each day (3 pre-edit states: `pre_edit`, `pre_resync`, `pre_open`)
- DaVinci Resolve MCP attached; scripting calls supported on this build
- `scripts/resolve_common.py` and `scripts/resolve_preflight.py` available
- One editor per day; original `Timeline 1` untouched
- Day-specific naming: `DayN_16x9`, `DayN_9x16`, `Timeline 1.mp4`, `Timeline 1_9x16.mp4`

## How to Run

1. Load with `skill_view(name="katy404-series-workflow")`.
2. Work in `<series footage folder>/_work/<day>/` for each day’s job.
3. Run every CLI/script through `terminal`; read back every modified target.
4. Save via `ProjectManager.SaveProject()`; verify by readback.
5. Do not render by default; finish at verified timeline state and wait for an explicit render command.
6. Update `series.json` after each day’s delivery with day count and follower count.

## Quick Reference

| Step | Target | Tool |
|---|---|---|
| Series setup | `<series footage folder>/_work/series.json` with day count, followers, goal (10K) | write_file |
| Day folder | `<series footage folder>/_work/<day>/` | mkdir |
| Day brief | `<day>/brief.md` with day number, source, cut list, zoom, audio, subtitles | write_file |
| Source | Day-specific `<date> <time>.mp4` (e.g., 71.9s, 2560×1440, 60fps) | media pool import |
| Backup | 3 pre-edit `.drp` files: `<day>_pre_edit`, `<day>_pre_resync`, `<day>_pre_open` | `backup_drp.py export_verified` × 3 |
| Create timelines | `DayN_16x9`, `DayN_9x16` | `timeline.duplicate_timeline` |
| Cut | menu + counting intro, mid-silence cuts, pre-game ending | `timeline` edit kernel |
| Avatar zoom | 6 focus points, recalculated per source | `timeline_item.set_property` |
| Vertical layout | game top, avatar bottom, eyes visible | `timeline_item.set_property` |
| Audio | Dialogue Leveler, 7 SFX, Melody Island -20 dB | Fairlight mix |
| Subtitles | Mitr font, line-length check | `thai-subtitles-resolve` |
| Render | 16:9 -13.88 LUFS, 9:16 -13.76 LUFS | `render.add_render_job` |
| QC | frame count, black frames, stills, Drive byte verification | `ffprobe`, `ffmpeg`, `vision_analyze` |
| Series progress | Update `series.json` with day count, followers gained | write_file |
| Report | `<day>/QC_REPORT.md` with day tracking | write_file |

## Procedure

### 1. Series Setup (one-time)

1. Create `<series footage folder>/_work/` for the series (e.g., `G:/My Drive/Projects/Katy404/rice-planting/_work/`).
2. Create `<series footage folder>/_work/series.json` with:
   - Series name
   - Goal: 10K followers
   - Day count: 0
   - Current follower count: (initial)
   - Start date
3. Set up the day folder structure: `<series footage folder>/_work/<day>/`.

### 2. Day Preparation

1. Verify the day’s source file: `<date> <time>.mp4` (e.g., 71.9s, 2560×1440, 60fps). The old date’s file is gone from the folder.
1. Confirm the “Remote Audio not found” dialog is closed in Resolve before saving.
1. Export verified `.drp` backups of the 3 pre-edit states.
1. Write the day brief to `<day>/brief.md`:
   - Day number and date
   - Series goal and current progress
   - Source file and properties
   - Cut list (menu, counting, silences, ending)
   - Avatar zoom focus points (recalculated per source)
   - Audio mix (Dialogue Leveler, 7 SFX, Melody Island -20 dB)
   - Subtitles (Mitr font, line-length check)
   - Clip open/close points
1. Assign one editor for the day; keep `Timeline 1` untouched.

### 3. Editing

1. Duplicate the project into `DayN_16x9` and `DayN_9x16`.
1. Cut in order: menu + “1 2 3” intro; 4 mid-silence cuts; pre-game ending cut.
1. Apply 6 avatar zoom focus points, recalculating positions (different avatar location from the old file).
1. 9:16: game at top, avatar bottom; eyes not obscured, shoulders not cut off.
1. Audio: Dialogue Leveler on; 7 SFX; Melody Island BGM at -20 dB under voice.
1. Thai subtitles with Mitr font; line-length check per line.
1. Open clip at the greeting; end after “Bye bye” that follows the follow/Share CTA.

### 4. Render and QC

1. Render in Resolve. Do two loudness-only audio rounds; do not re-compress the image.
   - 16:9 target: -13.88 LUFS; 9:16 target: -13.76 LUFS.
1. Check: frame count; black frames (should be none); still extraction of edges, subtitles, zoom.
1. Upload to Drive.
1. Verify Drive files byte-for-byte match the files you QC’d.
1. Write `<day>/QC_REPORT.md` with:
   - Day number and date
   - Series name and goal
   - Loudness measurements
   - Frame count check
   - Black frame check
   - Revision rounds (if any)
   - File checksums and Drive verification results

### 5. Series Progress and Revision Rounds

1. After delivery, update `series.json`:
   - Day count: +1
   - Follower count: (updated)
2. Handle revision rounds:
   - **Round 1**: delivered at 63s.
   - **Round 2**: “เสียงไม่ตรงกับข้อความ” (audio out of sync with text).
     - Cause: first subtitle pass rounded; 0.3–1s early; wrong words.
     - Fix: re-transcribe word by word; reset 69 subtitle lines to sound-start points; correct words; add missing “แล้วนะครับ”.
     - Verify: re-transcription confirms corrected text.
   - **Round 3**: heard “ซัมอยู่นะ” (sound “ซัม”).
     - Cause: “sาม” (three) from “1 2 3” count ran into “สวัสด” greeting.
     - Fix: move start point 0.1s before “สวัสด”; move zoom, SFX, subtitles along.
     - Verify: first 3s transcribe to “สวัสดีทุกๆคนกันด้วยนะครับ” with no other leading word.
3. Preserve previous day versions (named `*_offsync`, `*_open3`) for rollback.

## Pitfalls

- Never edit `Timeline 1` itself; work on variants only.
- “Remote Audio not found” dialog open → project will not save.
- Zoom focus points must be recalculated per source; avatar position is not transferable from the old file.
- 9:16: check eyes visible and shoulders not overflowing.
- Loudness only on audio chain; image re-compression double-encodes and softens the look.
- Subtitle lines must pass line-length checks before rendering.
- First subtitle pass rounding is the top cause of Round 2.
- Round 3’s “ซัม” is a boundary artifact: “1 2 3” meets “สวัสด”.
- Drive verification must be byte-level; re-encode can hide the mismatch.
- Preserve `*_offsync` and `*_open3` versions, never delete.
- Day-specific source files change each day; do not carry over old file references.
- Building 9:16 from the 16:9 cut: take source in-points from `item.GetLeftOffset()`, not `GetSourceStartFrame()` (it can be 1 frame early on 60 fps segments and the V3 append then fails its range check).
- Full-file faster-whisper on CPU can loop forever on one 30 s window; run large-v3 on GPU (`scripts/highlight/gpu_env.setup()`, `int8_float16`) per silence-split chunk of ≤10 s — the whole 89 s source took under a minute.
- Several channel members may edit the same Resolve project at once: build under distinct timeline names (e.g. `Day42c_*`) and never touch the others' timelines.
- Series progress must be updated after each day; “Day 42” job should not be confused with “Day 41” job.

## Verification

Acceptance check: every bullet in the day brief has an evidence-backed Pass, or an explicitly reported Fail/Deferred. An edit needs saved-state readback and restoration; a render needs actual file/stream/pixel/audio evidence; the QC report needs full per-round detail, final file lines, and Drive verification.

No verification script exists yet. Check the brief, final file lines, revision-round chain and QC report sections by hand with `read_file`, and report each item as Pass, Fail or Deferred with its evidence path.