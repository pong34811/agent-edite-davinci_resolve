---
name: vertical-video-reframing
description: Use when reframing edited landscape video to portrait.
version: 0.3.2
---

# Reframe an existing cut for portrait delivery

This is a **reframing** workflow, not the raw-footage assembly covered by `resolve-rough-cut`. For Resolve-specific edit operations also load `resolve-edit`; for media reads follow the repo's source-media safety rules. Do not treat a marketing example or a source-file contact sheet as proof that a Resolve timeline renders correctly.

## Procedure

1. **Inventory before deciding.** Read the current project/build, timeline names and IDs, source and target frame rates/resolutions, duration, track structure and current output state. Check whether the intended portrait timeline or a project backup already exists; inspect an existing target instead of duplicating its name or overwriting it. Record which subtitle, audio, cut-point, GIF and graphic tracks are protected, and whether rendering is requested.
2. **Study the actual picture.** Inspect representative frames at the opening, middle, focus/reaction passages and ending. Map record frames to source frames using each item's reported `source_fps`; ffprobe the source and decode review frames only into session scratch or an analysis root. Do not assume a clip titled for a game actually shows gameplay throughout: it may show a slide, chat, an illustration or a full-face reaction instead. When useful, inspect Resolve-rendered frames too; source frames cannot prove the composite, subtitles, effects or grade.
3. **Choose a content-aware layout.** Fit legible *primary content* (gameplay, slide, illustration or conversation) in one region and make the avatar large enough for expressions in the other. Reassess at scene changes rather than imposing a game-only template. Compare a stacked composition against a scaled-full-frame/blur-fill alternative on the actual footage. Check platform UI occlusion and the unchanged subtitle zone before finalizing the crop. Favor an avatar close-up at a reaction beat only when the actual picture and timing support it. Treat a reaction GIF's name or active interval as an overlay cue, not evidence of the avatar's expression. If no separate focus clip is found, report which frames and animation surfaces were inspected; sparse still samples cannot rule out a brief baked-in or keyframed focus passage. Do not add new focus beats under an instruction to preserve existing ones.
4. **If reference clips are requested, inspect them as clips.** Find relevant local-language and broader-niche examples, examine more than a thumbnail with temporally spaced frames, and separate observed composition from creators' or vendors' claims. If the user delegates the artistic choice, make one recommendation with reasons rather than returning an undecided menu. The optional capture recipe is in `references/reference-study.md`.
5. **Make a visual proposal before editing when requested.** Build a scratch mockup from an actual source frame, label it as an analysis illustration, and state what it cannot show (motion, subtitle layout, overlays, Resolve effects). Compare the opening and an existing reaction/overlay beat side by side; supply individual target-raster images as well as comparison sheets so the design can be judged at mobile size. Identify a baked-in avatar explicitly: enlarging it also enlarges its original background, not an independently keyed character. If subtitle position/style cannot be established, do not draw invented captions or certify overlay clearance; carry subtitle collision as an unresolved composite-QC gate. A placeholder-only mockup is a fallback, not evidence that the crop works. When using subagents, require independent spec compliance first, visual quality review second, then human approval; a mockup passing review is not authorization to mutate Resolve. Show the selected design and resolve the approval gate before changing the project.
6. **Protect the original and implement one sample.** Export a fresh project backup to an authorized safe destination before mutation, duplicate or resume only the explicitly scoped target timeline, and make framing-only changes first. Preserve locked/protected tracks; do not introduce cuts, title bars, SFX or a render destination just to make a vertical version. Stop after the first sample when the user wants to review it before the rest.
7. **Verify the rendered result, not just settings.** Read back the target's name, portrait settings, duration and track inventory; compare representative rendered frames against the original and check subtitle/GIF placement at actual timestamps. Compare protected track item timing/text/audio properties before and after. Confirm Resolve remains responsive before moving to the next timeline. Clearly distinguish a scratch mockup, a Resolve timeline and a finished render in the handoff.

## Resolve conversion mechanics (the API layer)

- **The resolution write is gated.** `Timeline.SetSetting("timelineResolutionWidth")`
  returns False while the timeline inherits project settings
  (`useCustomSettings == "0"`). Set `useCustomSettings = "1"` first, then width
  (1080), then height (1920); each `SetSetting` returns a bool you must check —
  a `False` does not throw.
- **Verify the duplicate structurally, not by eyeballing frames.** Compare
  per-track `(name, start, end, enabled)` tuples and end-frame equality against
  the source for every audio/subtitle track plus the V1 video track; overlay
  tracks may legitimately differ.
- **Overlay transforms do not carry across the aspect change.** A 16:9 `Pan` of
  ~2000 pushes an inset off a 1080-wide canvas. Still images (`.jpg`/`.png`) →
  center + enlarge (`Pan=0`, `Zoom=1.0`). Reaction GIFs / short inserts → shrink
  to a corner (`Zoom≈0.38`, `Pan≈-250`, `Tilt≈+1250` = upper-left). Resolve sign:
  positive `Tilt` moves up, positive `Pan` moves right.
- **Full-canvas alpha overlays (1920x1080 MOV with the graphic on one side):**
  measure the graphic with `ffmpeg -vf fps=2,alphaextract` + PIL `getbbox()` over
  the whole clip, then place it by arithmetic: in a scaleToFit 1080x1920 timeline
  the clip's effective scale is `0.5625*Zoom`, and `Pan`/`Tilt` are timeline
  pixels, so `Pan = target_x_offset - src_x_offset*0.5625*Zoom` (same for Tilt,
  up positive). A side-third card panel centred in the chest band under the chin
  and above the subtitles read well (Laffy 004); verify on a burn-in render. It
  deviates from house-style `short`, so offer it as a proposal until the user
  approves it for that channel.
  The measuring script `overlay_place.py` lives in skill
  `talking-avatar-vertical-copy` at `skills/talking-avatar-vertical-copy/scripts/overlay_place.py` (not repo `scripts/`).
- **Single talking avatar, no gameplay** (a VTuber in a room): use skill
  `talking-avatar-vertical-copy` (fill height, overlays in the chest band).
- **Full-frame 16:9 clips letterbox in a 9:16 timeline.** Budget a per-clip crop
  pass over gameplay segments instead of imposing a one-size template.
- **Mixed-rate appends need a tolerant end frame.** In a 24 fps timeline,
  `AppendToTimeline` of a 25/50 fps GIF or a 60 fps source range lands one
  record frame short or long depending on rounding, and `GetSourceEndFrame()`
  is inclusive for some GIFs. Try nearby source ends (`se+1`, `se`, `se+2`;
  for video ±1 source frame), keep the first whose record range equals the
  16:9 item, and delete the misses (KT404 HL 2026-10-1 9:16 batch).
- **Do not walk dozens of timelines reading Fusion comps.** Activating each
  timeline and calling `GetFusionCompByIndex` across 67 timelines hung
  Resolve's scripting; the same comps read fine from the inactive timelines in
  one pass. If Resolve hangs while its library is on `G:`, check `G:\` with a
  thread timeout first: a stuck Drive leaves Resolve unkillable until the user
  restarts Google Drive.

## Reading back an existing 9:16 transform (measure, don't nudge)

- **Geometry model, verified against `scripts/fix_vtuber2d_9x16.py`** (1280x720 source, 1080x1920 canvas): `S0 = 1080/1280 = 0.84375`, `k = ZoomX * S0`, so `canvas_x = 540 + (src_x - 640) * k + Pan` (Pan in timeline px, +right) and `canvas_y = 960 + (src_y - 360) * k - Tilt * TILT_PX` with `TILT_PX = 720*S0/1920 = 0.31640625` (+Tilt up). Crop fields are a pre-zoom source window in S0 units: `CropLeft = x0*S0`, `CropRight = (1280 - x1)*S0`, same for top/bottom. Solve these inversely for a target canvas point; do not tune Pan/Zoom by eye.
- **Pan and crop are coupled.** The crop window must equal the window the zoom/pan actually shows, or the uncovered area renders black. Derive both from one window; a negative crop side means the window ran past the source edge, so widen nothing — shrink the window or lower the zoom.
- **Lock `ZoomGang = True` (`ZoomX == ZoomY`).** Never unlock aspect ratio (`ZoomX != ZoomY`) to cover a side black border when centering a corner-baked avatar; on Katy404 day 36 that stretched the avatar horizontally (`3.64` vs `2.963`). Instead compute the minimum uniform scale `k >= (CW / 2) / min(AV_CX, SRC_W - AV_CX)` (`540.0 / (1280.0 - AV_CX)` on 720p-normalized coordinates when the avatar sits on the right) and derive `window_crop` from that same uniform `k`.
- **Measure the subject from that stream day's source frame.** Decode one frame, mask the avatar (hair/face colour mask with PIL), take the bbox centre as the centre you feed `place()`. Reusing a previous day's centre moved the day-35 avatar ~150 px off-centre and put the subtitle band over the eyes.
- **Read back, then look at pixels.** After writing, re-read Zoom/Pan/Tilt/Crop through MCP and check them against the model; then scan exported stills for black frame borders and re-check protected tracks' `(name, start, end, enabled)` tuples. Values that read back correct but still show black mean the crop/window math is wrong, not the write.

## Full-screen V4 VTuber Zoom without Adjustment-Clip/DRT traps (verified 2026-11-25)

Track numbers below follow the current `AGENTS.md` 9:16 layout (`V1` Game Top, `V2` REACTIONS, `V3` VTuber Bottom, `V4` VTuber Zoom). The 2026-11-25 verification ran on the older KT404 highlight layout (V2 bottom avatar / V3 zoom); the method is identical, only the track index differs. When adding or fixing `V4` `"VTuber Zoom"` punch-ins on stacked `9:16` timelines (subtitle preset `mitr-short`; re-measure its live band from one authorized short test render — the old `Mitr-short-001` band `y ≈ 974–1090` predates 2026-12-05 and must not be reused), replace `16:9` Adjustment Clips with **raw uncropped source clip segments** on `V4` (`CropTop=0`, `AppendToTimeline`, `trackIndex=4`) matching the original `16:9` V2 ranges:

- **Why not scale `V3` via a `V4` Adjustment Clip Fusion Transform**: `Pivot=(0.5,0), Center=(0.5,0.5)` lifts the bottom panel into a half-screen black void; scaling `V3` when `CropTop > 0` also crops avatar width down tightly. Raw `V4` source segments fill `1080x1920` cleanly and align source bottom (`1080`) to canvas bottom (`1920`) so **eyes sit below the live `mitr-short` band** (measure the band first; the old `y > 1090` rule came from the `Mitr-short-001` band) while hair/ahoge, mic, hands, and shoulders remain unclipped.
- **Split zoom ranges across multi-segment `V1` cuts:** When the `16:9` timeline has multiple cut segments `(s0, s1, lo)` (e.g. silence cuts), a single `16:9` zoom range `[a, b)` can span one or more `V1` cut boundaries. Never append `[a, b)` as one contiguous source span on the vertical full-screen avatar track (`V3`/`V4`): split `[a, b)` at every `V1` segment into `x0 = max(a, s0) .. x1 = min(b, s1)` with `src_in = lo + (x0 - s0)` and append each piece in order (Katy404 Day 44: 15 `V1` segments, 6 zoom ranges → 8 vertical pieces).
- **No DRT round-trip**: Removing/appending `V4` via Python avoids DRT export/import, preserving `mitr-short` (`EffectFiltersBA`) and zero `_archived` timelines (whereas MCP `delete_clips` / `set_track_enable` auto-archive copies).
- **Mandatory guards on Resolve `21.1.0.17`**:
  1. Call `r.OpenPage("edit")` before `tl.DeleteClips` and confirm `items(tl, "video", 4) == []` via readback retry.
  2. Assert `item.GetFusionCompCount() == 0` on placed V4 source clips so stale/competing Fusion Transforms cannot double-scale frames.
  3. On disabled (`Flags=2`) tracks, `SetTrackEnable("video", 4, True)` may read back `False` until reload or offline `Project.db` `Flags=0` update + reopen.
  4. Verify item/property integrity across large batches (`50+` timelines) from inactive timelines in one pass (avoiding ~24 GB RAM / ~45s switch lag) and activate representative multi-game samples for `GetIsTrackEnabled`; burn-in `H.264 Master` render QC only when rendering is explicitly authorized, otherwise report picture QC as not checked.

## Decision boundaries

- An unspecified maximum duration is **not** permission to shorten an existing cut; preserve it until a duration is supplied or a cut is approved.
- If the user requests only a timeline, do not invent a codec or output path. A render is a separate deliverable.
- Preserve the original file and its chain of custody. Temporary review stills and external reference clips belong only in session scratch/analysis storage and are never imported as replacement source media.
- A source crop may make a slide readable while the subtitle or GIF still collides at runtime. Do not claim the layout is done until Resolve-rendered frames verify those layers together.
