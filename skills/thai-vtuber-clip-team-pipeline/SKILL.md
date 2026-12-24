---
name: thai-vtuber-clip-team-pipeline
description: Run a Thai VTuber clip job from brief to verified export.
version: 0.1.11
author: Hermes
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [VTuber, Katy404, Clip-Production, Team-Workflow, QC, YouTube]
---

# Thai VTuber Clip Team Pipeline

End-to-end runbook for producing one YouTube clip (16:9 clean master + 9:16 vertical) with a multi-agent team: brief, local-only transcription, recoverable Resolve edits, dual-format subtitles, render, loudness rescue, visual QC, and MD5-verified export. It covers orchestration and handoff boundaries, not editing craft or API syntax — load `katy404-minecraft-editing` / `resolve-video-enrichment` for the cut itself and `openbot-channel-task` for role reports. All Resolve work goes through the MCP or `scripts/resolve_common.py`; FFmpeg is read-only except the final audio-only loudness pass.

## When to Use

- "สรุปงานทั้งหมดในช่องนี้" / turn a finished channel job into a reusable runbook.
- "ตั้งทีมตัดคลิป" / assign a 6-person agent team to one editing job.
- "ทำ.clip วันที่ N ทั้งแนวนอนและแนวตั้ง" with retention as the goal.
- Any job needing one Resolve writer, `.drp` backups, verified loudness, and export handoff.

## Prerequisites

- DaVinci Resolve Studio 21.1+ open with the target project; `scripts/resolve_common.py:connect_resolve` works.
- Repo `.venv/Scripts/python.exe` for pytest/manifest; plain `python` 3.12 for Resolve scripting.
- Local ASR: `faster-whisper` via `scripts/asr_words_th.py` (no audio leaves the machine).
- `ffmpeg`/`ffprobe` on PATH; `scripts/backup_drp.py`, `scripts/caption_lint.py`, `scripts/scratch/dNN/` scripts.
- Skills to load alongside: `katy404-minecraft-editing`, `resolve-delivery`, `resolve-audio`, `thai-subtitles-resolve`, `project-learning`, `openbot-channel-task`.

## How to Run

Follow the numbered Procedure with `terminal` for commands, `read_file` for briefs/reports, `search_files` to find existing scripts before writing any, and `skill_view` to load the craft skills. Never create a tool outside the repo (no Desktop/temp scripts).

## Quick Reference

- Brief: `work/day40_edit_brief.md`; Thai content: `work/day40/thai-content.md`; report: `work/day40_resolve/QC_REPORT.md`.
- Backups: `backups/day40_pre_edit_*.drp`, `day40_pre_subs_*.drp`, `day40_pre_audio_*.drp` (verify each with zip test).
- Audio fix (historical Day 40/41 record, superseded): `ffmpeg -i in.mp4 -c:v copy -c:a aac -ar 48000 -map 0:v:0 -map 0:a:0 -af loudnorm=I=-13.5:TP=-1.5:LRA=11 ... out.mp4` (audio-only 2-pass; video never re-encoded). Current rule per `AGENTS.md`: use FFmpeg to measure/QC only in Resolve work and fix loudness inside Resolve/Fairlight; do not rewrite deliverables with ffmpeg.
- QC: `ffprobe -v error -count_frames -print_format json -show_format -show_streams out.mp4`.
- Loudness measure: `ffmpeg -nostats -i out.mp4 -vn -map 0:a:0 -af loudnorm=I=-13.5:TP=-1:print_format=json -f null NUL`.
- Black frames: `blackdetect=d=0.1:pic_th=0.98:pix_th=0.10` + `blackframe=amount=98:threshold=32`.
- Render-job lifecycle, exact loudnorm 2-pass mapping, QC commands, and the drive-export gate: `references/render-delivery.md`.
- Verified frame-accurate cut + loudness worked example with day-41 numbers: `references/worked-example-day41.md` — load for a "day N" cut or a quiet render. Load with `skill_view(file_path="references/worked-example-day41.md")`.
- Day 42 team retro (unsplit `@everyone` job, false "done" reports, A/B sets) and the plain-Thai per-member summary template: `skill_view(file_path="references/day42-team-retro.md")`.
- The three pending-list item types every job ends with (ear-checks with timestamps, team proposals awaiting user decision, FINAL-render/upload gates) and the carry-forward protocol: `skill_view(file_path="references/pending-items.md")`.
- Final export targets: `Timeline 1.mp4` (16:9), `Timeline 1_9x16.mp4` (9:16) on the channel drive; compare MD5 to source render.

## Procedure

1. **Set the team and rules first.** Current assignment (2026-12-24, `roles/README.md`): claude-katy = producer/lead (+ `/learn` owner: OPERATING-NOTES, manifest, commit/push); opencode-katy = Resolve editor (default holder of the sole write turn); Chatgpt-katy = render & QC + backups; hermes-katy = Thai content + floating helper. Standing rules: one Resolve writer at a time, verified `.drp` backup before every edit stage, team never uploads to YouTube. Map names to role files in `roles/README.md`; names change, roles do not.
2. **Probe and brief before touching Resolve.** Inventory the requested source and compare it with the active timeline's video source and Media Pool path; verify identity using the path plus duration/frame count (and a content hash when available), not the project or clip title alone. If they differ or the requested source is unavailable, do not silently substitute the clip currently open or reuse same-day `work/dayNN*` artifacts. Identify candidate replacements read-only, report the mismatch to the lead/user, and wait for explicit source confirmation. After confirmation, record the chosen source in the brief and regenerate every source-dependent item (source specs, cut points, transcript/SRT, avatar geometry, loudness); prior assets remain reference-only until their source identity matches. Run `python scripts/check_mcp_update.py`, then read-only `resolve_control get_version` / Studio `get_resolve_status`; if the MCP is not attached, say so and use the Python scripting API with an `MCP-GAP:` line. Probe source with ffprobe and measure **that day's own** loudness (`ffmpeg -nostats -i SRC -vn -map 0:a:0 -af loudnorm=I=-13.5:TP=-1:print_format=json -f null NUL`); gain recipes are day-specific, so never carry the previous day's dB value forward. Write the brief (source specs, silence map, cut candidates, delivery spec, role queue, prohibitions). Day 40 source: 73.35 s, 2560x1440@60, -31.2 LUFS / -10.5 dBTP / LRA 8.0.
3. **Decide scope and transcribe locally.** Default to both 16:9 and 9:16 (the channel's two-leg system). The user prefers action: when a teammate's clarifying question expires or the user just says "ทำต่อ", the lead decides these defaults, writes them into the brief, and moves on — do not re-ask. Extract mono 16 kHz wav (`ffmpeg -i src -vn -ac 1 -ar 16000 work/dayNN/dayNN.wav`) and run `py -3.13 -X utf8 scripts/asr_words_th.py <wav> <out.json> --model large-v3`, then the text and timing check in `thai-subtitles-resolve` "Default transcript route"; never upload audio. A segment spanning 20+ s with avg logprob around -1.2 or worse is a hallucination: cut that window (`ffmpeg -ss A -t B`) and re-run ASR on it, then still mark it for ear-check. Spoken numbers (subscriber counts, goals) always need human confirmation — local Whisper can drop a digit inside a numeral (10,000 heard as 1,000), so flag every numeral for an ear check and never promote ASR digits into captions. Draft hook/title/description/thumbnail text in `work/dayNN/thai-content.md`.
4. **Back up three times, on a copy.** If the backup owner is idle or blocked, the lead takes the first backup himself to unblock the editor (`pm.SaveProject(); pm.ExportProject(name, abs_path, False)`, then `zipfile.ZipFile(p).testzip() is None`). If `SaveProject`/`ExportProject` return `None` while reads work, suspect a modal Resolve dialog before blaming the bridge: stop, report that a dialog is likely blocking scripting, and ask the user to close it (repo rules prohibit GUI/computer-use automation; see `docs/OPERATING-NOTES.md`), then retry — writes return `True` again once the modal is gone. Export a verified `.drp` before the cut, before subtitles, and before audio (`backup_drp.py` + zip test). Never edit `Timeline 1`; work on named variants and read back every change.
5. **Edit in one write turn.** Cold open, no title card/chibi; cut to ~60 s / 5 segments: drop menu head, 1-2-3 count, in-game menu, inventory silence, rain walk, tail; open on the greeting, end on the CTA. Place 6 zoom points on the avatar using **that day's own avatar coordinates** (never copy a previous day's), 7 SFX points and BGM `Melody Island`. Build 9:16 with game on top / avatar below; fix any avatar remnant bleeding into the game area. The editor owns all timeline writes until handoff.
6. **Subtitle both formats.** Source SRT in source time, remap after the cut; remove cue "1 2 3" (52 → 49 cues). Apply Mitr (`Mitr Font` 16:9, `mitr-short` 9:16), <=14 chars/cue vertical, pass `caption_lint.py`, confirm no face/eye coverage. The 9:16 preset is exactly `mitr-short`; re-measure its y position from one short test render — do not guess or reuse numbers measured under the old `Mitr-short-001` preset before 2026-12-05 (e.g. y ~1000).
7. **Render only on explicit request, then fix loudness in Resolve.** Rendering needs the user's explicit order (`AGENTS.md`); use Resolve `AddRenderJob`/`StartRendering` on uniquely named outputs. When the render misses the gate on true peak (no scripted Main Bus limiter), lower per-clip `AudioVolume`/Dialogue Leveler settings in Resolve/Fairlight and re-measure the rendered file with `loudnorm` print mode (measurement only). Historical note (superseded, Day 40/41): the lead then ran an audio-only ffmpeg 2-pass loudnorm (`-map 0:v:0 -map 0:a:0 -c:v copy -c:a aac -ar 48000`) to reach about -14 LUFS / -1.4 dBTP — do not rewrite deliverables with FFmpeg in current Resolve work.
8. **QC every output, not one example.** ffprobe codec/res/60 fps/`-count_frames` equal to the timeline length, blackdetect + blackframe = 0, and visual review of contact sheets (`-vf "fps=1/6,scale=640:-1,tile=3x4" -frames:v 1` for 16:9, `scale=270:-1,tile=5x2` for 9:16). If the QC agent cannot read images, the lead views the sheets himself and appends a signed section to the QC report — never leave visual QC as "not verified" at delivery. Check: no black bars, subtitles never over eyes, full head in zooms, no avatar remnant in 9:16 game top. Write `work/dayNN_resolve/QC_REPORT.md` with passed/failed/not-verified sections and evidence paths.
9. **Export and verify.** Copy only the approved files to the channel drive (`Timeline 1.mp4`, `Timeline 1_9x16.mp4`), compare MD5 against the source render, then save (`ProjectManager.SaveProject()`) and restore original project/timeline/playhead state. Re-check both drive files and their MD5 once more at the very end of the turn: in a multi-agent job a peer can copy or remove the same names after your first check — restore the QC-approved bytes and re-verify before reporting done. No YouTube upload.
10. **Summarize per member, then wait.** If parallel sets exist (Day 42: set A 80 s/71 cues vs set B 74 s/83 cues), present them side by side: duration, cue count, unclear items left blank. Have the user pick one before any render. Write the per-member summary with the template in `references/day42-team-retro.md`.
11. **Close the loop.** Record verified learnings via `project-learning` (docs/OPERATING-NOTES.md, channel profile, skill updates), refresh the manifest and run the bundle check. When the user asks to push/release, commit only job text artifacts (brief, transcript, SRT, cut plan, readback/QC JSON, QC report) and never the png stills, renders, wav or `.drp` (see the `github` skill's repo-management reference, "Releases in repos with a checksum manifest", for the manifest-safe release order).

## Lead coordination rules

- On an `@everyone` request, `channel_assign` is refused for every member already answering it in their own task copy. To hand the editor the write turn and answer their blocking questions, use `channel_reply` on the editor's report message instead: one short message with the decisions (source file, scope, backup path, brief path, who renders), then end the turn. Do the non-editor parts yourself (backup, brief, render/loudness/QC).
- Sequence dependent work with `channel_assign` `dependencies` (subtitles → render/QC) so the single-writer rule holds without the lead babysitting; give each its own Resolve write turn in the task text.
- `channel_assign` `resources` accepts only `browser`, `none`, or `workspace:<absolute path>` — use a per-role folder such as `<footage folder>/_work/dayNN_resolve` so tasks on the same folder queue.
- Each assignment must stand alone: backup path, brief path, input files, measured numbers, explicit prohibitions (no final render/upload/Timeline 1 edits), and the expected readback evidence.
- When a teammate reports FAIL with a clear fix the lead can do safely without touching the timeline or rewriting files (visual check of contact sheets, re-measuring loudness), do it in the same turn instead of another assignment round. Audio fixes that change the sound (Dialogue Leveler, `AudioVolume`) belong to the Resolve editor's write turn — the lead never rewrites a render file with an FFmpeg loudnorm pass.
- Before agreeing that pending items are "done", check repo state (`git fetch && git status -sb`, validator) and report any mismatch plainly.

### When the write turn is not yours on an `@everyone` job

A broadcast is not a write-turn assignment. If the lead has not split the job and nobody handed you the turn, do not edit — but do not end with only a refusal either.

1. Read channel history, task assignments, and `roles/README.md`; identify the designated Resolve editor and verify an explicit handoff from the lead. An OpenBot per-agent task copy naming you as task owner is not a Resolve write-turn grant. Name the turn holder in your report and state explicitly that you made no edit.
2. Probe read-only: `ffprobe`, `silencedetect=n=-35dB:d=0.5`, `loudnorm print_format=json`, a coarse contact sheet plus 0.5 s sheets at the head/mid/tail candidates, and local ASR used for word **timing only**.
3. Write a **draft** cut-plan artifact in the shared work folder: source specs, measured silence map, 60 fps in/out frames per segment, target frame count, focus-zoom junctures, per-role handoff queue, evidence paths, and explicit prohibitions. Mark it draft for the write-turn holder, who owns the final decision.
4. Report findings, artifact path, ear-check flags, and the next owner via `channel_result`.

## Pitfalls

- **Two agents writing Resolve at once** (Day 35 failure): declare the write turn in chat and hold it until handoff. Everyone else reads only.
- **Flat gain on quiet OBS audio**: -31 LUFS needs leveling/dynamics, not +17 dB (peak would exceed 0 dBTP). Measure the rendered file, not the timeline.
- **Scripted limiter absent**: Resolve exposed no verified Main Bus limiter API; do not claim a limiter was applied — fix loudness in Resolve/Fairlight (Dialogue Leveler + per-clip `AudioVolume`) and report any remaining gate gap honestly. FFmpeg `loudnorm` is measurement/QC only in Resolve work; the audio-only FFmpeg rewrite below is the superseded Day 40/41 rescue, not a current step.
- **Copying avatar geometry from a previous day** misframes the character and breaks subtitles/headroom; measure each day's own coordinates.
- **Trusting counts/filenames as QC**: native cue count, `ExportSubtitle=true`, and ffprobe are not visual proof. A model without image input must state visual placement unverified; still export omits subtitles.
- **Resolve renders carry an extra data/timecode stream**: `-map 0` into mp4 fails (`codec none`); map only `0:v:0` and `0:a:0`.
- **An unresponsive Resolve during a render is not proof of a hang**: an active render blocks the UI thread (empty UIA tree, window capture timeout, `Responding=False`, scripting connect can time out). Poll `GetRenderJobList`/`GetRenderJobStatus` under a bounded `timeout` and check for a peer's render process before concluding a freeze; do not start a second render or restart Resolve on that evidence alone.
- **Resolve renders outlive the controlling script**: if the polling client dies, the queued job keeps running. Read back the queue and reuse a completed output instead of adding a duplicate job and racing for the same filename.
- **Prefer `LoadRenderPreset` for format/codec**; a redundant `SetCurrentRenderFormatAndCodec` is a secondary freeze suspect only after the render-queue check, since the preset already sets mp4/H264.
- **Scripting writes return `None` while a Resolve modal is open** (e.g. "Audio Output – Remote Audio not found"): reads still work, but `SaveProject`/`ExportProject` silently no-op. Stop writing, report that a modal dialog is likely blocking scripting, and ask the user to close it (GUI/computer-use automation is prohibited, `AGENTS.md`), then retry before blaming the bridge.
- **`H.264 Master` preset alone renders `.mov`**, not `.mp4`: a script that checks for `<name>.mp4` fails after a good render. Expect `.mov` (or set the format); keep the Resolve render as the deliverable source — do not remux or rewrite it with an FFmpeg loudnorm pass in current Resolve work (measure only).
- **The countdown's last number leaks into the cold open**: "สาม" of the 1-2-3 count sits right before the greeting and is heard as a stray word (user heard "ซัมอยู่นะ"). Set the in-point from a 10 ms RMS map plus ASR on a 4–5 s head window: the first voiced burst after the menu may be "3"; cut in ~0.1 s before the greeting's own onset, then ASR the first 3 s of the render to prove it opens on the greeting.
- **Hand-estimated cue times drift off the voice** (user: "เสียงไม่ตรงกับข้อความ"): before render, build a dialogue-only wav of the *cut* (source wav sliced by cut_plan), run local ASR with word timestamps on it, and set each cue from those word times snapped to 10 ms RMS onsets; then compare every cue to the words heard in its window. Whisper pads a word after a pause (e.g. 2 s), so snap starts to voice energy, not the raw word start.
- **Unsplit `@everyone` job → duplicate versions** (Day 42: two Resolve sets plus an ffmpeg cut of one clip). The lead assigns roles before anyone edits. If parallel sets happen anyway, give each a distinct timeline name and offer the user a choice.
- **Agent "done" reports can be false** (Day 42: two agents claimed cuts that did not exist, or that were still the full 89 s with empty tracks, and one swapped member names). Before reporting, read back the timeline name, item list, duration and track contents in Resolve.
- **An ffmpeg-only cut is not a deliverable**: it has no subs, zoom, BGM or SFX and breaks the Resolve-only edit rule. Use its cut table only as input for the Resolve editor.
- **Dialogue-leveler settings can drop after switching timelines**: re-read them on each timeline after switching back, before calling the mix done.
- **CPU ASR stalls or times out on a full clip**: use GPU chunks (see `katy404-series-workflow`).
- **`.venv` may lack `faster_whisper`** (Day 44: `ModuleNotFoundError`): run `scripts/asr_words_th.py` with `py -3.13`, which has it plus CUDA.
- **`AppendToTimeline` `endFrame` on Resolve 21.2**: passing `endFrame=src_out - 1` for a half-open cut `[src_in, src_out)` placed every item 1 frame short (Day 44). Pass `endFrame=src_out`, then read back `GetStart/GetEnd/GetLeftOffset` against the plan before building on it.
- **Native stills omit subtitles**: QC burn-in from the rendered video frames, not `ExportCurrentFrameAsStill`.

## Verification

Single gate: run ffprobe + loudnorm on each final file and confirm `-14..-13 LUFS`, `TP <= -1 dBTP`, the timeline's expected frame count, 0 black frames, MD5 matching the exported copy; then read back that `Timeline 1` is unchanged and all three `.drp` backups pass a zip test.
