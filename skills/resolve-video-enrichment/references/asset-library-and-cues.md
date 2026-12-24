# Asset library layout and cue-to-asset mapping

How to turn a subtitled gameplay timeline into a placement plan without guessing timings.

## Read the cue map off the subtitle track

A timeline with native editable subtitle items provides a useful frame-addressed cue map. For each subtitle track index, `GetItemListInTrack("subtitle", i)` yields text through `GetName()` and timeline frames through `GetStart()`/`GetEnd()`. Burned-in pixels alone do not expose these items, and a subtitle track is not proof of complete or correct transcription.

Use captions to shortlist emotional beats, then verify the actual speech, action, and reaction before placing an asset. Caption appearance can precede or span the punchline; it is not automatically the accent frame. Visual-only surprises, pauses, and avatar expressions require performance review, not keyword matching.

Game-specific cues deserve game-specific SFX — a Minecraft death, a MOBA ace, and a boss despawn each have an idiomatic sound in a large library. Match the game named in the timeline name before reaching for a generic meme sound.

## Asset library conventions (user's Google Drive)

| Kind | Root | Scale | Naming |
|---|---|---|---|
| SFX | `G:\My Drive\Projects\2.1_sfx` | ~1.7k files, flat | Free-form; mixed Thai/English meme and game names |
| BGM | `G:\My Drive\Projects\1.bgm` | ~10 files, flat | Free-form; mostly no-copyright/NCS gaming mixes |
| Reaction GIF | `G:\My Drive\Projects\3.gif` | ~165 files, flat | `<Thai emotion> - <slug>.gif`, plus a few `.mp4` |

The GIF folder is pre-categorised by the Thai emotion prefix before the dash: เศร้า (sad), โกรธ (angry), ขำ (laughing), งง (confused), ดีใจ (happy), ตกใจ (shocked), ทักทาย (greeting), ปฏิเสธ (refusing), หิว (hungry), อาย (shy), คิดหนัก (thinking), เท่ (cool), เบื่อ (bored), plus animal sets หมา / กระต่าย / คาปิบารา. Caption text maps onto that prefix directly, so pick the emotion first and any slug within it second.

Treat these paths and counts as historical examples, not live inventory or license evidence. Discover the current authorized library with `search_files`, persist a manifest through `write_file`, and search that manifest rather than re-enumerating per cue. Never import the whole library into the Media Pool to use a handful of files. A filename or folder label such as no-copyright/NCS does not prove permission; verify each selected asset's current license and attribution requirements.

## Drive library notes and the scripted enrichment route (verified)

- BGM root is now `G:\My Drive\Projects\1.1 bgm` (28 WAV plus `README.md` and `bgm_catalog.json` with
  title, duration, mood, best_for). Pick from the catalog; it does NOT state licences, so report
  every chosen asset as licence-unverified. SFX (~1.75k mp3) and GIF (~165) roots are unchanged.
  Directory listing on Drive can stall `ls`; use a Python `os.scandir` manifest.
- GIF holds: Resolve conforms a GIF to 25 fps, so frames = duration x 25. Check with PIL:
  `n_frames x frame_duration >= 1.5 s` (one-second GIFs such as `confused-cat` fail). Validate every GIF
  BEFORE touching the timeline; `scripts/apply_enrichment_d22.py` now does.
- `python -m scripts.apply_enrichment_d22 --plan plan.json --backup pre.drp [--in-place] --apply` builds A2 `SFX`,
  A3 `BGM`, V3 `REACTIONS` on an `[ENHANCED]` copy (or in place when the user says so), imports only the chosen
  files into one bin, sets `AudioVolume`, and audits original tracks. Levels from measured loudness:
  BGM = speech - 20 LU - BGM LUFS, SFX = speech - 3 LU - SFX LUFS (cap 0). BGM `endFrame` = timeline length
  gave exactly the timeline length on this build.
- Order on a 16:9 timeline with a zoom track: V1 base, V2 `VTuber Zoom`, V3 `REACTIONS`. GIFs sit above the
  zoom so they are not magnified; keep them out of zoom ranges. Then `scripts/apply_vdo_preset.py --timeline <name> --apply`.

- GIF length pre-filter: use the real play time (sum of PIL frame `duration` >= 1.5 s), not `n_frames / 25`;
  the frame-count filter wrongly drops `งง - mochi-cat-what` (46 frames, 1.9 s), which Resolve held for 112 record
  frames at 60 fps. In the 2026-11 scan only ~30 of 164 GIFs held >= 1.5 s, and most `ขำ`/`เบื่อ`/`หมา` picks were
  0.5-1 s; scan once and choose from the passing list. `Reaction - Laughing Pointing.gif` is a real person's photo:
  skip it for VTuber channels.

## Track convention on this user's shorts projects

`V1` gameplay · `V2` reaction overlays · `A1` dialogue/game audio · `A2` SFX · `A3` BGM · `ST1` Thai subtitles. Inspect an already-finished timeline in the same project to confirm the names before creating tracks — an existing exemplar timeline is the spec.

## Project-specific placement starting points

These are historical exemplar settings, not universal audience preferences or required quotas. Use current scope, the actual performance, and the approved exemplar; omit an asset that has no editorial job.

- Density around 5 SFX cues per minute reads as "punchy but not spammy" for gameplay shorts; 8-10/min is a deliberate comedy-edit choice, not a default.
- One BGM per clip, trimmed to the full timeline length, rotated so neighbouring clips in a batch do not share a bed. After activating and ID-verifying each target, use that Timeline's `GetSetting("timelineFrameRate")` as record FPS; a Project-level frame-rate setting can differ. Read source `Duration` and `FPS` separately with named `GetClipProperty` calls, compute required source frames from the per-timeline record span and source FPS, and verify both source and record ranges after append. Fail before appending if no approved candidate covers the whole timeline; do not assume a short source loops or layer a second bed to hide a duration mismatch.
- For SFX, plan record duration using the target Timeline's FPS, read each asset's source FPS and available duration, then convert that duration to source frames; do not pass record-frame counts as source `endFrame` values. Cap to the source's available frames and derive the actual record end from the same source/timeline FPS ratio.
- Call `GetClipProperty("FPS")` and `GetClipProperty("Frames")` separately on each GIF MediaPoolItem; Resolve may return scalar values rather than a dictionary. Skip missing/malformed metadata and GIFs shorter than the approved minimum.
- Plan a nominal two-second GIF hold in record frames using the target Timeline's own FPS, then convert to source frames with the actual source/timeline FPS ratio (Resolve floors source-to-record conversion). Cap to available `Frames` only if the resulting record duration remains within 1.5–2.5s, and verify the inserted source and record ranges with timeline readback.
- On resume, identify an existing GIF by target track, record start, and asset; then validate its actual duration is within the approved range and timeline bounds. Do not require an exact planned end as the identity key, because source FPS conversion can change record duration; reject duplicate or out-of-range matches before appending.
- Leave `V1`, `A1` source ranges, and the subtitle track untouched; enrichment is additive.

## Build-measured metadata and source-end guards

- On Studio 21.1.0.17, imported MP3 `Frames` can be empty while `FPS` and
  `Duration` are populated. Read the pool's own FPS and duration timecode to
  derive available source frames; validate its timebase first. Do not cast an
  empty Frames string to float or assume a WAV/MP3 always follows timeline FPS.
- Verify source-end convention with an isolated approved placement before a
  batch. On this build an MP3 append with startFrame=0, endFrame=10377 produced
  10377 record frames; endFrame=10378 produced the intended 10378-frame bed.
  Historical inclusive-end guidance is not proof on the current build. Compare
  GetStart(True)/GetEnd(True), source start/end and actual conformed duration;
  require BGM to cover the exact approved timeline, not merely within one frame.
- Probe GIF alpha by inspecting the actual Resolve composite. Some GIFs retain
  transparency on this build; neither a historical alpha-loss observation nor
  a Media Pool Alpha mode label proves current pixel behavior.

## Batch recipe for talk/chat (non-gameplay) timelines

Proven order for "add SFX + BGM + GIF to every timeline, copies first, then originals":

1. Export a `.drp` backup, then dump each timeline's ID, FPS, range, V1 range, and subtitle cues (start/end/text) to scratch files; write the SFX and GIF filename lists to scratch too.
2. Fan out `delegate_task` planners (read-only, file toolset, two timelines each) that write `plan_T<N>.json` (`frame` = a real cue start, exact filenames). Subagents finish in seconds with little verification, so validate every plan in code: files exist, frames are real cue starts, spacing, first/last limits, no duplicates within a timeline.
3. Filter the GIF library to usable items before accepting plans: Resolve duration >= 1.5s and >= 8 frames (hold target 2s must stay inside 1.5-2.5s). Swap rejected picks for a same-emotion-prefix GIF not already used in that timeline.
4. Set levels per timeline, not globally: source speech loudness varied by ~20 LU between timelines of one batch. Measure speech from the V1 source file at `GetLeftOffset()/fps` with ffmpeg `ebur128`; BGM gain = speech LUFS - 20 - BGM LUFS (clamp -60..0); SFX gain = speech LUFS - 3 - SFX LUFS, capped at 0 dB. `ebur128` reports -70 for very short files; use `loudnorm=print_format=json` (`input_i`) for SFX.
5. `DuplicateTimeline(name + " [ENHANCED]")` on the activated original; the copy is appended at the END of the timeline list, so list indices of originals stay valid, but still resolve targets by stored ID + expected name.
6. Append with `{mediaPoolItem, startFrame, endFrame, mediaType, trackIndex, recordFrame}`: audio source frames equal seconds x timeline FPS (60 here); BGM `endFrame` = timeline length; SFX trimmed to <= 3s with `SetFades({FadeOut: 9})`; GIF `endFrame = n` (exclusive) where `n = min(Frames, round(2*FPS))` from Resolve's own properties. Lock V1/A1/subtitle tracks first and restore their previous lock state in a `finally`.
7. Overlay slot on a centered-avatar + right-chat facecam layout: the user's own Inspector Video preset (named `vdo`: Zoom 0.42 gang, Position 0 / ~32.3, all else default) is the approved GIF placement and overrides any slot you compute. A computed top-left slot (40 px margin, at most 420x300) is only a fallback that clears face, hair, chat and captions. Prove placement with the overlay-on/off pixel diff, not Inspector numbers.
   - Resolve has no scripting call for Inspector > Video Presets > Load Preset (`Project.SetPreset`/`GetPresetList` are project-settings presets) and the preset body is not readable in `User.db` (`VideoPresetsBA` shows no preset names). Reproduce a preset by capturing `TimelineItem.GetProperty()` from a clip the user loaded it onto and re-applying the transform/composite keys with numeric `SetProperty` (readback + one retry, ~0.45s apart).
   - Repo tool: `scripts/apply_vdo_preset.py` (dry run by default; `--apply`, `--only-originals`, `--timeline`, `--capture NAME` stores the clip under the playhead into `scripts/video_presets.json`). It only touches GIFs on the `REACTIONS` track and restores timeline/playhead/page.
   - A fixed centered zoom covers the face for tall (portrait) GIFs; flag that to the user instead of silently moving them.
8. Pilot one timeline end to end (copy), fix calibration, run the remaining copies 2-4 per call (~30s each), then promote to originals with the same idempotent function and a full readback comparison against the pre-edit dump and against the copy.
9. Finish by restoring the captured active timeline, playhead (re-set after any still export, which moves it), page and Media Pool folder.

## Verified run: day 24 in-place enrichment (21.1.0.17)

- Drive listings: `ls` on `G:\My Drive\Projects\*` stalled >2 min; `os.scandir` returned in seconds (SFX 1749, BGM 30 = 28 WAV + README + `bgm_catalog.json`, GIF 164). Build the manifest once and search it.
- GIF choice: filter with PIL BEFORE running `apply_enrichment_d22`. Its Resolve check is `min(frames, round(2*fps))/fps >= 1.5`; `ดีใจ - mochi-cat-glomp` (26 frames @ 25 fps = 1.04 s) aborted the run. Single-frame GIFs (`งง - cat-huh`, `เท่ - omg-cute-cool`) and `ทักทาย - cat-kitty-hi` (0.6 s) are unusable; `cat-joy`, `happy-cat-day`, `mochi-cat-what`, `hi-there`, `peachcat-cool` hold 1.9-2.0 s after conform (47-50 frames).
- Side effect of an aborted run: the script has already imported the chosen files into its bin and left the Media Pool current folder on that bin. Reset it (`media_pool set_current_folder Master`) before re-running, or the re-run restores the wrong folder. Clips imported for the rejected GIFs stay in the bin; list them, do not delete silently.
- Placement: keep GIFs outside VTuber Zoom ranges (the 5 chosen sat in the gaps); a second SFX on the same track starting inside a 3 s SFX is pushed to the earlier one's end (requested 3079, landed 3121), so space SFX >= 3 s apart or accept the shift and report it.
- Levels measured from the source: speech -33.8 LUFS integrated -> BGM gain -40.1 dB for Blossom Day (-13.7 LUFS), SFX -16 to -30 dB each. `apply_vdo_preset --timeline <name> --apply` then moved the 5 GIFs to Zoom 0.42 / Tilt 32.3, clear of the corner avatar in the 16:9 frame.
- Verified: readback of 8 SFX / 1 BGM / 5 GIF items and 4 rendered stills; not verified: listening QC or a rendered range. Licences stay unverified.
