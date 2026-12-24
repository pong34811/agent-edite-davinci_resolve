---
name: talking-avatar-vertical-copy
description: "Use when making a 9:16 copy of a solo VTuber Resolve clip."
version: 0.1.9
author: Hermes
platforms: [windows]
metadata:
  hermes:
    tags: [Resolve, Vertical, VTuber, Overlays]
---

# Talking-Avatar Vertical Copy

Turns a 16:9 Resolve timeline whose V1 is **one avatar talking in a room (no gameplay)** into a `<name>_9x16` copy: avatar fills the frame, full-canvas alpha overlays move into the free chest band. Framing only: no cuts, subtitles and audio untouched. Uses the Resolve Python API through repo `scripts/resolve_common.py`; for gameplay + facecam layouts use `vertical-video-reframing` instead.

## When to Use
- "สร้าง timeline แนวตั้ง" / "make a vertical / 9:16 / Shorts version" and V1 is a single seated or standing avatar with no game panel.
- REACTIONS overlays are 1920x1080 alpha MOVs (`ffprobe` pix_fmt `yuva444p12le`) whose graphic sits on one side of the canvas.

## Prerequisites
- Resolve running with the project open; repo `AGENTS.md` start checklist done (MCP first; print the `MCP-GAP:` line before falling back to Python).
- `ffmpeg`/`ffprobe` on PATH, Pillow in the Python that runs `skills/talking-avatar-vertical-copy/scripts/overlay_place.py` (the script lives in this skill, not in repo `scripts/`).

## Quick Reference
| Item | Value |
|---|---|
| Timeline RASTER (set in order, read back each) | `useCustomSettings=1`, `timelineResolutionWidth=1080`, `timelineResolutionHeight=1920`, `timelineOutputResMatchTimelineRes=1`, `timelineOutputResolutionWidth=1080`, `timelineOutputResolutionHeight=1920`, `timelinePixelAspectRatio=square`, `timelineInputResMismatchBehavior=scaleToFit`, `timelineOutputResMismatchBehavior=scaleToFit` |
| V1 fill-height zoom | `ZoomX=ZoomY=1920/607.5=3.1605`, Pan 0, Tilt 0 (shows source x 0.34–0.66) |
| Base scale of a 1920x1080 clip | `0.5625*Zoom`; Pan/Tilt are timeline pixels, +Pan right, +Tilt up |
| Overlay slot | centre y ~1180 of 1920 (under the chin, above burn-in subtitles); card panel height ~620, wide strip width ~1040 |
| Overlay values | `short` preset by default; chest-band proposal from `python skills/talking-avatar-vertical-copy/scripts/overlay_place.py OVERLAY.mov --target-cy 1180 --target-h 620` (or `--target-w 1040`) |
| Duplicate | `orig.DuplicateTimeline("<name>_9x16")` (a **Timeline** method, not MediaPool) |

## Procedure
1. **Inventory (read-only).** Timelines with ID, start/end, resolution, fps; per track `(name, start, end, GetLeftOffset())`; V1/V3 file paths, current Zoom/Pan/Tilt. Stop if `<name>_9x16` exists.
2. **Look at V1.** Extract 5 spread frames to scratch, `vision_analyze` the sheet for the head/face extents (not shoulders).
3. **Fill the height.** Use Zoom 3.1605 when the **head, hair ornaments and visible hands** fall inside source x 0.34–0.66. Cropped shoulders/arms are expected. Lower the zoom only if the head or hands would be cut; never answer with a black band (house rule: full frame, no bands).
4. **Measure every overlay** with `skills/talking-avatar-vertical-copy/scripts/overlay_place.py` (invoke through the `terminal` tool). It prints the alpha box over the whole clip and the Zoom/Pan/Tilt for the slot.
5. **Full-frame cutaway stills (Zoom 1 filling the 16:9) get the cover zoom instead** (house-style exception, Laffy 2026-11-15); every other overlay goes to house-style `short`. **Set overlays to house-style `short`** (`scripts/video_presets.json["short"]`: Zoom 0.42, Pan 0, Tilt 655.26 since 2026-11-14; read the JSON, do not hard-code) on every V3 item; it is the user's binding 9:16 rule and wins over any computed slot.
   - If an overlay's measured box is < 50% of the canvas width (a side panel on a full canvas), `short` leaves the graphic ~150 px wide and off-centre. Still apply `short`, then put the `overlay_place.py` chest-band values in the handoff as a proposal and apply them only after the user approves them for that channel.
   - A channel profile in `docs/channels/` that records approved chest-band values counts as that approval.
6. **Backup, then build** in one script, dry run first, `--apply` to write: `backup_drp.export_verified(pm, project, <scratch>.drp)`; inside `preserved_state(r)`: `SetCurrentTimeline(orig)` → `DuplicateTimeline` → sleep 1.25 s → compare the full track signature with the original → RASTER (0.3 s between) → `SetProperty` floats (retry 4x, 1 s, accept readback within 0.01) → re-compare signature → `SaveProject()`.
7. **Render QC.** Activate the copy, run `python -m scripts.focus_qc_frames --start 0 --end <end> --out <scratch> --name <n> --width 1080 --height 1920 --fps <timeline fps>`, restore the previous timeline in `finally`.

## Pitfalls
- Judging the fill by full-body width: the baseline agent rejected Zoom 3.16 over shoulders and shipped a 528 px black band. Judge by head/face/hands.
- When the user explicitly rejects tiny `short` illustrations, treat the correction as authorization to enlarge the scoped illustrations, not as permission to change their timing or rebuild assets. Measure the visible alpha bounds, use MCP `timeline.bulk_set_item_properties` for existing clip transforms, and render every distinct placement with subtitles. Do not certify the helper's predicted pixel position: on the Laffy reason portrait, its computed Tilt -693.8 overlapped the caption despite correct property readback; a rendered pilot at Tilt -2200 cleared it. These numbers are project-specific, not a replacement preset.
- Skipping the measurement: `short` is still applied, but only the measured box tells you whether the handoff needs a chest-band proposal.
- `import p2_9x16_build` for RASTER fails outside `python -m` (it imports `scripts.p2_9x16_common`); copy the list.
- `SetProperty` returns False for strings and right after timeline changes; pass floats and re-read before retrying.
- `focus_qc_frames` rejects an fps that differs from the timeline, and its render has no audio: it proves picture and subtitle placement only.
- The subtitle track keeps its 16:9 style unless the 9:16 preset is applied: use `mitr-short` for the copy (see the DRT round-trip pitfall below) and check burn-in width per cue.
- **Measure the face column on this episode's source before setting the V1 Pan.** At V1 fill only 31.6% of the source width is visible, so a cx carried over from an earlier episode can push the avatar to one side. Grab 4–5 source frames with a 5% grid, read the face centre, set `Pan = -(cx - 0.5)*1080*V1_ZOOM`, then check a rendered sheet with a centre line. Bunny Girl ep12 (2026-11-22): the ep10 cx 0.57 left the face at ~37% of the width and the user asked for it centred; cx 0.53 put face and chest on the centre line.
- **Inspector Adjustment Clips on V2 (no Fusion comp):** copying the 16:9 zoom 1:1 crops the hair, because at V1 fill only 31.6% of the source width is visible. Compute a hair cap per range, `cap = (WIN_W/2) / max(sx - (hairL - 0.02), (hairR + 0.02) - sx)` with `WIN_W = 1080/(1920*0.5625*V1_ZOOM)`, then scale the push-in `Z_v = min(1 + (Z_h - 1)*k, cap)` with k chosen so the biggest punch reaches the cap (user picked this over min(Z_h, cap), which flattens every punch onto one level). Keep each range's source centre: `Tilt_v = (sy - 0.5)*Z_v*1920`, `Pan_v = (V1_cx - sx)*Z_v/WIN_W*1080`, and clamp `sy` to `0.5/Z_v .. 1 - 0.5/Z_v` against black bands. Laffy Yu-Gi-Oh (2026-11-15): 1.28/1.54/2.03 became 1.06/1.12/1.23, with the hair whole in every QC still; the one-off build script lives in the gitignored scratch folder `laffy_yugioh`.
- **Text+ captions on a video track** keep their Fusion `Size` relative to frame width, so on the 1080-wide copy they render at 56% of the 16:9 size (Laffy Mitr Size 0.07 at y 0.88). They are not a Subtitle track, so a subtitle preset does not reach them. Report the size and ask before changing the user's Text+. When the user asks to enlarge them (Laffy, 2026-11-15), set the TextPlus tool `Size` in each item's Fusion comp of the copy only: 0.07 -> 0.12 (1.71x, close to the 1/0.5625 that restores the 16:9 pixel size) kept the longest Thai cue at ~2/3 of the width. Check first that `Size` has no connected spline; the original's comps stay separate after `DuplicateTimeline` (read back 0.07 on all 61).
- **Fusion Transform Adjustment Clips on V2** (Laffy intro, 2026-11-20): keep `Size`, re-aim `Center` in 9:16 frame
  coordinates: `Cx = 0.5 - (frame_x - 0.5)*Size` with `frame_x = 0.5 + (src_x - V1_CX)/WIN_W`, `Cy = 0.5 + (src_y - 0.5)*Size`
  (Fusion y is up). Pick `src_y` from the SUBTITLE, not the 16:9 window: under the old `Mitr-short-001` band (y ~940-1056, pre-2026-12-05) the 16:9
  centre put the cue over the eyes; aiming at source y 0.53 put the chin at ~897. Re-measure the live `mitr-short` band first (one authorized short burn-in render), then aim from that band; do not reuse the y ~940-1056 numbers.
- **Side cards rebuilt as a native 1080x1920 HyperFrames reel** beat `short` for HyperFrames cards (user-approved for
  Laffy): `short` shrank a 460 px side card to ~110 px. Under the old `Mitr-short-001` band the only room was y ~1075+ (measured pre-2026-12-05; re-measure the live `mitr-short` band before applying this), past the
  Shorts/TikTok safe bottom (~1250, HyperFrames `outside_safe_zone`). Laffy's final choice was the TOP of the frame
  instead (cy 215, y 35-395, above the hair at ~434, outside every zoom range): offer the top first next time.
- **Subtitles from a 16:9 Subtitle track get a 9:16 preset by DRT round trip**: export the master DRT,
  `drt_set_subtitle_preset.patch_drt(..., read_presets(User.db)['mitr-short'])`, import as `<name>_9x16`, compare
  every track with the master, then set raster/zoom on the import. Measure the longest cues afterwards: Latin-heavy
  cues (`Body Horror น่ะพวกแบบ`) overflow 1080; report them, do not split without the user.
- **`ExportCurrentFrameAsStill` is enough for framing QC on such a copy**, because Text+ and still overlays sit on video tracks and appear in it. Only native Subtitle-track cues need a burn-in render.

## Verification
`ffprobe -show_entries stream=width,height,nb_frames` on the QC render reports `1080,1920,<timeline length>`, and a 4-tile frame sheet at each overlay's middle shows head whole, no bands, overlay off the face and clear of subtitles; the copy's track signature equals the original's.
