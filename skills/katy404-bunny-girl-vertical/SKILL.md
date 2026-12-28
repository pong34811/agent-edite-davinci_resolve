---
name: katy404-bunny-girl-vertical
description: Use when building Katy404 Bunny Girl 9:16 vertical cuts in Resolve.
version: 0.1.4
author: Hermes
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [Katy404, BunnyGirl, VerticalVideo, DaVinciResolve, HyperFrames, Edit]
---

# Katy404 Bunny Girl 9:16 Vertical Video Editing

Build a 9:16 vertical timeline (`Timeline 1_9x16`) from a promoted 16:9 Bunny Girl master (`Timeline 1`) in DaVinci Resolve Studio without altering the master cut or queuing final video renders without explicit authorization. It pairs DRT-based `mitr-short` subtitle preset injection with the **Project 7** 9:16 HyperFrames overlay layout (no text slams, top CARD zone, bottom INFO band, 1.6 s silent CHAPTER wipes).

> For retrofitting 96-frame silent gaps onto older timelines or building the `ep1` full-width band layout (`y 1351–1785`), load `pop-kinetic-chapter-gap` instead.

## When to Use

- Converting a finished 16:9 Bunny Girl `Timeline 1` into `Timeline 1_9x16` (1080×1920 @ 60 fps)
- Applying the **Project 7** vertical design (`DROP_ALL = True`, top CARD zone, bottom INFO zone, full-screen CHAPTER wipes)
- Injecting `mitr-short` onto `Subtitle 1` via DRT without touching `Project.db` or restarting Resolve
- Framing V1 (`3.1605x` full-height) from per-episode face center `CX` and tuning V2 1.1x zooms
- Swapping low-resolution channel screenshots for high-resolution circular avatar art on V3 without overwriting placed media
- Recovering safely from Google Drive save locks or `scriptapp('Resolve') == None` disconnects

## Prerequisites

- Windows host with DaVinci Resolve Studio (`External scripting = Local`), attached `davinci-resolve` MCP (probe `resolve_control get_version` first; print `MCP-GAP:` before Python fallback)
- `py -3.13` (or repo `.venv` where `numpy` / `pillow` / `PyYAML` live — check machine Python first) + `ffmpeg` / `ffprobe` on `PATH`
- Node.js + `npx --yes hyperframes@0.8.191` cached with `assets/gsap.min.js` and `assets/fonts/Mitr-{Bold,SemiBold,Medium}.ttf`
- Database `Google drive`, folder `Katy404/bunny girl/<ep>.*`, with `mitr-short` present in `User.db` (`guest`)
- Explicit user choice of layout if ambiguous: **Project 7 layout** (top CARD + bottom INFO, default for this skill) vs **`ep1` v916 band**

## Quick Reference

| Step | Action / Formula | Verification |
|---|---|---|
| Open project via script | `SetCurrentDatabase({'DbType':'Disk','DbName':'Google drive'})` → `GotoRootFolder()` → `OpenFolder('Katy404')` → `OpenFolder('bunny girl')` → `LoadProject(...)` | `p.GetUniqueId()` matches target |
| Verified `.drp` backup | `scripts/backup_drp.py`: `export_verified(pm, project, abs_drp_path)` | Valid non-empty ZIP size > 0 |
| DRT subtitle preset | `py -3.13 -m scripts.drt_set_subtitle_preset <in.drt> <out.drt> --user-db "<User.db>" --preset mitr-short` (`User.db` via `find_user_db(library_roots()['Google drive'], 'guest')`) | `Subtitle 1` styled; Resolve open |
| Timeline raster | `useCustomSettings=1`, `1080x1920`, `timelineOutputResMatchTimelineRes=1`, `square`, `scaleToFit` | Read back every setting |
| V1 framing | `FIT = 1920 / (1080 * 1080 / 1920)` (`≈ 3.1605`), `Pan = -(CX - 0.5) * 1080 * FIT`, `Tilt = 0.0` (measure `CX` on 4 source frames with 5% grid) | Read back floats (±0.05), face centered |
| V2 Fusion zoom | `1.1x` top-anchored (`Size 1.1, Center 0.5 / 0.45`; use `0.5 / 0.5` if low face puts mouth on subs) | `GetFusionCompCount() > 0` + Transform readback |
| Render HyperFrames | `npx --yes hyperframes@0.8.191 render . --format mov --fps 60 -o <local_vrender/chNN.mov>` | `ffprobe` starts with `1080,1920,yuva` |
| Place / swap V3 | Lock non-V3 video/audio tracks, `AppendToTimeline` with exclusive `endFrame` matching `v3_layout.json` | V3 & all protected tracks equal plan |
| Still QC | `ExportCurrentFrameAsStill` (absolute path, 3+ frames into contact sheet) | Card/avatar framing OK; note subs omitted |

## Procedure

### 1. Pre-Edit Inventory & Backup
1. Probe MCP (`resolve_control get_version`). State `MCP-GAP:` (MCP lacks DRT subtitle preset patching, Fusion Transform writes, and non-archiving mutators) before running Python scripts via `scripts/resolve_common.py`.
2. Export a verified `.drp` backup (`export_verified` from `scripts/backup_drp.py`) to `<footage folder>/_work/<job>/backups/` before any write.
3. Read full track signatures `(name, start, end, left_offset, audio_volume)` of `Timeline 1` (16:9 master — **never modify**) and save V3 overlay ranges to `v3_layout.json`.
4. Measure the VTuber's face horizontal center `CX` from 4 spread source frames using a 5% grid (never reuse another episode's `CX` blindly: e.g., ep10/ep13 used `0.53`, ep9 used `0.57`).

### 2. Build `Timeline 1_9x16` via DRT
1. Export `Timeline 1` to an absolute DRT path (`timeline.Export(drt_path, r.EXPORT_DRT, r.EXPORT_NONE)`).
2. Patch `Subtitle 1` offline with `scripts/drt_set_subtitle_preset.py` (`--preset mitr-short`, `--user-db` from `find_user_db(library_roots()['Google drive'], 'guest')`).
3. Import into the root folder as `Timeline 1_9x16` (`importSourceClips: False`), rename by ID if Resolve names it after the file, and verify every track signature equals `Timeline 1`.
4. Apply the 1080×1920 `RASTER` settings (`scripts/p2_9x16_build.py`), checking each `SetSetting` return and readback.
5. Set V1 `ZoomX = ZoomY = 3.1605`, `Pan = -(CX - 0.5) * 1080 * 3.1605`, `Tilt = 0.0` on every V1 piece.
6. Set V2 Fusion zoom clips to `1.1x` top-anchored (`Center 0.5 / 0.45`, `Size 1.1`; check `GetFusionCompCount()` first — Inspector-only zooms like ep3 use Inspector Tilt instead).
7. Clear V3 (`DeleteClips` with non-V3 tracks preserved), re-compare all protected tracks and `Timeline 1` against baseline, and `ProjectManager.SaveProject()`.

### 3. Build & Render Project 7 Vertical Overlays (HyperFrames)
1. Reuse the 16:9 storyboard and timing (`WIPES` with `GAP = 1.6 s` before wiped chapters) so each output `.mov` drops onto the exact 16:9 V3 record/source interval and hits existing A2 pop/whoosh SFX.
2. Apply **Project 7 (9:16)** layout rules (all elements centered on `x = 540`):
   - **No central slam words**: `DROP_ALL = True` (convert slam beats into CARD-zone picture cards/badges at the same timing).
   - **CARD zone** (`x 335–745, y 110–560`): 360 px pink rounded card (`7 px` ink border, `10 px` ink shadow) + black/gold label, badge, or real character `art` / circular `avatar`; display one item at a time.
   - **INFO zone** (`x 100–980, y 1520–1760`): chips, stickers, horizontal timeline, or `setgrid` below the subtitle band.
   - **CHAPTER wipes**: full-screen ink/pink skewed wipe + centered title + ears in the existing 1.6 s gap.
3. Run the **zone guard** (`SLAM` / `CARD` / `INFO` overlap check) and verify card labels do not contradict the illustration (e.g., upright bunny ears → `"ไม่ใช่หูตั้งตรง"`, never `"หูไม่ตั้งตรง"`).
4. Render each chapter HTML to a **local scratch directory** (`vrender/`, **not** directly to Google Drive while Resolve has the project open):
   `npx --yes hyperframes@0.8.191 render . --format mov --fps 60 -o <local_out.mov>`
5. Verify every `.mov` with `ffprobe -v error -count_frames -show_entries stream=width,height,pix_fmt,nb_read_frames -of csv=p=0` (`1080,1920,yuva...`), then copy to the episode's `Graphics/v3_pop_9x16/` folder using a **new filename** if that name was ever imported before.

### 4. Place V3 Overlays & Save
1. Import only missing `Graphics/v3_pop_9x16/chNN.mov` files into Media Pool bin `Pop 9x16` (if Resolve 21.1 destabilizes on multi-file `ImportMedia`, import one file per run). Verify each pool item reads `1080x1920`.
2. Lock all video and audio tracks except V3 (leave Subtitle tracks unlocked/untouched), append each piece with `AppendToTimeline` (`trackIndex: 3`, `mediaType: 1`, `startFrame: left`, exclusive `endFrame: left + e - s`, `recordFrame: s`), then restore locks and root folder.
3. Read back V3 and all protected tracks against baseline, then `ProjectManager.SaveProject()`.

### 5. High-Resolution Avatar Card Replacement (When Needed)
1. Never upscale a ~80 px channel screenshot for the 380 px / 760 px circular card — ask the user for the high-resolution original artwork upfront.
2. Crop face, bunny ears, and bow tie only (exclude chest) onto a 760×760 circular white background (`assets/avatar.png`, CSS `.spot.art.avatar` at 380 px).
3. Re-render only the affected chapter with a **new filename suffix** (`SUFFIX=_avatar2` → `ch05_avatar2.mov`) — never overwrite media already in the Media Pool.
4. Import the new `.mov`, back up `.drp`, lock protected tracks, delete the old V3 clip, `AppendToTimeline` at the exact same `(recordFrame, duration, leftOffset)`, read back all tracks, and `SaveProject()`.

### 6. Verification & Non-Rendering QC
1. Export 3+ stills across hook/middle/outro with `ExportCurrentFrameAsStill` (absolute paths) and build a contact sheet to inspect card centering, avatar framing, headroom, and ear-tip clearance (note: top CARD zone can slightly touch tall bunny-ear tips as in ep7/ep10 — check and report).
2. **Subtitle clearance caveat**: `ExportCurrentFrameAsStill` omits native `Subtitle 1` cues. Do not claim INFO/CARD clearance from `mitr-short` or final loudness until an explicitly authorized burn-in subtitle frame/render and audio check are run.
3. Leave no render jobs queued (`No rendering by default`).

### 7. New 9:16 graphics as one native reel (user asks for new graphics)
Reframing the 16:9 V4/V6 alpha MOVs with Inspector Zoom/Pan leaves cut-out figures with no card (~330 px) standing on the avatar's hair; the user rejected that look (ep11, 5 screenshots: "เราต้องการออก กราฟริกใหม่"). Build native 1080x1920 graphics instead:
1. Map every graphic of the current master to its art: V4/V6 MOV frames vs the episode's `bunny/` and `school/` originals (compare the expression too), V3 keywords/countdown/chapters from the preview `cue_manifest.json`, V5 tada. Mirror the master only; do not add renders the master does not use.
2. Measure the face on a V1-only still with a 100 px grid (ep11: eyes y 1040, chin 1300). Stills omit subtitles, so take the `mitr-short` band from the user's screenshot (ep11 9:16: y ~1110–1240) and keep graphics out of it.
3. Zones: character cards 520x700 centred at y 90–790 (mock S/M/L over a still first: a 330x470 card still reads as a sign on the head), icon cards and countdown badges in the same top zone, keyword chips in INFO y 1510–1650, chapter and tada full-screen; skip a chip when an icon card on screen already carries the word.
4. Put every segment back-to-back in ONE HyperFrames composition (2-frame gap) with `placements.json` `{start,end,src_start,src_end}`; mock with `hyperframes snapshot --at ... --no-end --keep` composited over V1 frames cut from `Timeline 1.mov` through the live V1 window; `check` must show 0 errors.
5. Render to local `vrender/`, ffprobe `1080x1920 yuva444p12le 60/1` and the plan's frame count, copy to `Graphics/gfx_9x16/` under a new name, QC frames decoded from the MOV.
6. Placement (Resolve editor's turn): verified `.drp`, import to bin `GFX 9x16`, new top track `GFX 9x16`, one `AppendToTimeline` per segment (exclusive end + `recordFrame`), disable (do not delete) V3–V6, assert every other track reads back identical, save; then stills at each piece's entry and middle.
ep11 one-off scripts (git-ignored scratch folder `bunny_ep11/`, so they exist only on the PC that built ep11; the paths are listed in `docs/channels/katy404.md`): `build_gfx_916.py` (reel + placements), `qc_gfx_916.py` (mock/render QC), `render_gfx_916.py`, `place_gfx_916.py` (dry/backup/place/verify), `stills_916.py`. A 67 s reel (4019 frames) took ~9.5 min with 4 workers and is 2.1 GB: render in the background and poll the temp `hf-render-*` folder.

## Pitfalls

- **Rendering ProRes overlays to Google Drive freezes Resolve**: Writing large `.mov` files directly into `G:/My Drive/...` while Resolve holds the project open can drop Google Drive and trigger `"Critical Error Saving Project"`. Always render to local `vrender/` first and copy after `ffprobe`; if a freeze happens, copy `Project.db` and run `sqlite3` `pragma integrity_check` before deciding next steps.
- **`scriptapp('Resolve')` returns `None` after script relaunch**: Calling `Resolve.exe` directly or leaving a half-closed instance breaks external scripting even when `External scripting = Local`. Check logs for the last save, back up `Project.db`, close gracefully with `(Get-Process Resolve).CloseMainWindow()` waiting for `"Main thread exited successfully"`, and relaunch via the Start Menu shortcut (`explorer.exe "C:\ProgramData\Microsoft\Windows\Start Menu\Programs\Blackmagic Design\DaVinci Resolve\DaVinci Resolve.lnk"`) rather than repeatedly asking the user.
- **`AudioVolume` reads `None` after restart/crash**: Guard track signature comparisons with `round(float(v), 2) if v is not None else None` so readback verification does not crash with `TypeError: float() argument must be a string or a real number, not 'NoneType'`.
- **DRT round-trip drops DB-patched 9:16 subtitle positions**: If a burn-in check shows the subtitle style jumped to the top (`y ~330`; recorded under the old `Mitr-short-001`), reapply the current `mitr-short` preset through the approved preset route (`scripts/drt_set_subtitle_preset.py` from `User.db`, or the gated `load_subtitle_preset_auto.py`). Do **not** clone the subtitle style from ep3 `v916.drt`: that file carries the legacy `Mitr-short-001` style (pre-2026-12-05) and cloning it would restore the wrong preset.
- **Never overwrite placed Media Pool files**: Always use a new suffix (`_v2`, `_avatar`, `_avatar2`) and keep old items or remove old clips cleanly after swap.

## Verification

- `Timeline 1` (16:9 master) matches baseline signature 100% (untouched).
- `Timeline 1_9x16` is `1080x1920 @ 60 fps`, V1/V2/A1–A3/`Subtitle 1` match master timing, `Subtitle 1` carries `mitr-short`, V3 items match `v3_layout.json` record ranges and durations, and `ProjectManager.SaveProject()` succeeds.
- QC stills confirm card centering, high-res circular avatar sharpness, and zero unintended black bands; open items (`mitr-short` burn-in overlap check, top-card ear overlap, audio/loudness check) are explicitly reported as deferred unless rendered on user request.

## ไฟล์ชั่วคราว

ไฟล์ชั่วคราวที่สร้างใหม่ได้ (เฟรม, QC still, render ทดลอง, preview, เสียงวิเคราะห์) ไม่เก็บใน `_work` บน Drive: ใช้โฟลเดอร์ชั่วคราวในเครื่องและลบเมื่องานผ่านการตรวจ ตาม `resolve-project-media-storage` หัวข้อ Throwaway files
