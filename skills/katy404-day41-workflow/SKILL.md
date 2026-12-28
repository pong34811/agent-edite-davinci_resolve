---
name: katy404-day41-workflow
description: "Day 41 Katy404 edit, review, and delivery workflow."
version: 0.1.3
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Katy404, Day 41, Video, Editing, QC, Deliverable]
---

# Katy404 Day 41 Video Edit Workflow

End-to-end recipe for the Katy404 "Day 41 Grow Rice Until 10K Followers" video: preparation, editing, render + QC, three revision rounds, final delivery. Every step below was measured on this build and source, not a universal default.

## When to Use

- Starting or re-running a Day 41 Katy404 edit from a brief and source mp4
- Creating `Day41v2_16x9` / `Day41v2_9x16` timelines
- Applying the 6-point avatar zoom with recalculated avatar positions
- Setting up the vertical 9:16 layout (game top, avatar bottom)
- Mixing Dialogue Leveler, 7 SFX, and Melody Island BGM at -20 dB
- Applying Mitr-font Thai subtitles with line-length checks
- Rendering (when ordered) and fixing loudness in Resolve
- Checking frame count, black frames, and still extraction
- Verifying Drive uploads byte-for-byte
- Running revision rounds 1-3 (audio sync, subtitle timing, missing word)
- Producing `<footage folder>/_work/day41v2_resolve/QC_REPORT.md`

## Prerequisites

- Verified `.drp` backups of `day41v2_pre_edit`, `day41v2_pre_resync`, `day41v2_pre_open`
- Source `2026-11-30 22-20-55.mp4` (71.9 s, 2560×1440, 60 fps); `18-17-22.mp4` is gone from the folder
- DaVinci Resolve MCP attached; scripting calls supported on this build
- `scripts/resolve_common.py` and `scripts/resolve_preflight.py` available
- Team brief written to `<footage folder>/_work/day41_v2/brief.md`
- One editor per timeline; original `Timeline 1` untouched

## How to Run

1. Load with `skill_view(name="katy404-day41-workflow")`.
2. Work in `<footage folder>/_work/day41_v2/`; brief and QC report live there.
3. Run every CLI/script through `terminal`; read back every modified target.
4. Save via `ProjectManager.SaveProject()`; verify by readback.
5. Do not render by default; finish at verified timeline state and wait for an explicit render command.

## Quick Reference

| Step | Target | Tool |
|---|---|---|
| Backup | 3 files: `day41v2_pre_edit`, `day41v2_pre_resync`, `day41v2_pre_open` | `backup_drp.py export_verified` × 3 |
| Replace source | `18-17-22.mp4` → `2026-11-30 22-20-55.mp4` | media pool import / relink |
| Close dialog | "Remote Audio not found" popup | UI close |
| Create timelines | `Day41v2_16x9`, `Day41v2_9x16` | `timeline.duplicate` |
| Cut | menu+counting, 4 mid-silences, pre-game ending | `timeline` edit kernel |
| Avatar zoom | 6 focus points, recalculated positions | `timeline_item.set_property` |
| Vertical layout | game top, avatar bottom, eyes visible | `timeline_item.set_property` |
| Audio | Dialogue Leveler, 7 SFX, Melody Island -20 dB | Fairlight mix |
| Subtitles | Mitr font, line-length check | `thai-subtitles-resolve` |
| Render | 16:9 -13.88 LUFS, 9:16 -13.76 LUFS | `render.add_job` |
| QC | frame count, black frames, stills | `ffprobe`, `ffmpeg`, `vision_analyze` |
| Drive verify | byte-for-byte match | `drive_preview`, `ffprobe` hash |
| Report | `<footage folder>/_work/day41v2_resolve/QC_REPORT.md` | write_file |

## Procedure

### 1. Preparation

1. Verify source: `2026-11-30 22-20-55.mp4` (71.9 s, 2560×1440, 60 fps); confirm `18-17-22.mp4` is gone.
1. Close the "Remote Audio not found" dialog in Resolve before saving.
1. Export verified `.drp` backups of the 3 pre-edit states; read back and confirm each opens.
1. Write the team brief to `<footage folder>/_work/day41_v2/brief.md` (cut list, zoom focus points, audio, subtitles, clip open/close points).
1. Assign one editor per timeline; keep `Timeline 1` untouched.

### 2. Editing

1. Duplicate the project into `Day41v2_16x9` and `Day41v2_9x16`.
1. Cut in order: menu + "1 2 3" intro; 4 mid-silence cuts; pre-game ending cut.
1. Apply 6 avatar zoom focus points, recalculating positions (different avatar location from the old file).
1. 9:16: game at top, avatar at bottom; eyes not obscured, shoulders not cut off.
1. Audio: Dialogue Leveler on; 7 SFX; Melody Island BGM at -20 dB under voice.
1. Thai subtitles with Mitr font; line-length check per line.
1. Open clip at the greeting; end after "Bye bye" that follows the follow/Share CTA.

### 3. Render and QC

1. Render in Resolve only when ordered. Fix loudness in Resolve (Dialogue Leveler, per-clip `AudioVolume`) and re-render; never rewrite the file with FFmpeg (`AGENTS.md`).
   - Target -13 to -14 LUFS, true peak <= -1 dBTP. Day 41 measured -13.88 (16:9) and -13.76 (9:16) with the old FFmpeg pass.
1. Check: frame count; black frames (should be none); still extraction of edges, subtitles, zoom.
1. Upload to Drive.
1. Verify Drive files byte-for-byte match the files you QC'd.

### 4. Revision rounds

**Round 1 — delivered at 63 s.**

**Round 2 — "เสียงไม่ตรงกับข้อความ" (audio out of sync with text).**
- Cause: the first subtitle pass rounded; many subtitles were 0.3–1 s early; some words were wrong.
- Fix: re-transcribe the trimmed clip word by word; reset all 69 subtitle lines to actual sound-start points; correct words (e.g. "ทุกๆคน" → "ทุกคน", "ให้ผมเลย" → "ให้ผมด้วย"); add missing "แล้วนะครับ".
- Verify: re-transcription confirms the corrected text.

**Round 3 — heard "ซัมอยู่นะ" (sound "ซัม").**
- Cause: "สาม" (three) from the "1 2 3" count ran into the "สวัสด" greeting.
- Fix: move the start point 0.1 s before "สวัสด"; move zoom, SFX, and subtitles along to match.
- Verify: first 3 s transcribe to "สวัสดีทุกๆคนกันด้วยนะครับ" with no other leading word.

### 5. Final deliverables

- `Timeline 1.mp4` — 1920×1080, 61.8 s
- `Timeline 1_9x16.mp4` — 1080×1920, 61.8 s
- Both in the clip's Drive folder.
- Earlier versions preserved (named `*_offsync`, `*_open3`) for rollback.
- Report: `<footage folder>/_work/day41v2_resolve/QC_REPORT.md` with full QC detail.

## Pitfalls

- Never edit `Timeline 1` itself; work on variants only.
- "Remote Audio not found" dialog open → project will not save.
- Zoom focus points must be recalculated per source; avatar position is not transferable from the old file.
- 9:16: check eyes visible and shoulders not overflowing.
- Subtitle lines must pass line-length checks before rendering.
- First subtitle pass rounding is the top cause of Round 2.
- Round 3's "ซัม" is a boundary artifact: "1 2 3" meets "สวัสด".
- Drive verification must be byte-level; re-encode can hide the mismatch.
- Preserve `*_offsync` and `*_open3` versions, never delete.

## Verification

Acceptance check: every bullet in the team brief has an evidence-backed Pass, or an explicitly reported Fail/Deferred. An edit needs saved-state readback and restoration; a render needs actual file/stream/pixel/audio evidence; the QC report needs full per-round detail and final file lines.

No verification script exists yet. Check the brief, final file lines, revision-round chain and QC report sections by hand with `read_file`, and report each item as Pass, Fail or Deferred with its evidence path.

## ไฟล์ชั่วคราว

ไฟล์ชั่วคราวที่สร้างใหม่ได้ (เฟรม, QC still, render ทดลอง, preview, เสียงวิเคราะห์) ไม่เก็บใน `_work` บน Drive: ใช้โฟลเดอร์ชั่วคราวในเครื่องและลบเมื่องานผ่านการตรวจ ตาม `resolve-project-media-storage` หัวข้อ Throwaway files
