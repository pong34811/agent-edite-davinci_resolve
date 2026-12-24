# Worked example: Day 41 (Katy404, 100-day Minecraft)

A verified, single-job instance of the parent runbook. Use it as a frame-math **template** for the next "day N" clip — every number below is this day's own measurement, not a reusable constant. Note on loudness: the audio-only 2-pass `loudnorm` rescue (§ "Loudness rescue" and reusable rule 5) is the historical Day 41 method and is **superseded** — current `AGENTS.md` rule allows FFmpeg for measurement/QC only in Resolve work; fix loudness in the timeline (Dialogue Leveler + `AudioVolume`) instead of rewriting the render. Distilled from `work/day41/`, `work/day41_editor/`, and `work/day41_resolve/` in the `agent-edite-davinci_resolve` repo. Load with `skill_view(name="thai-vtuber-clip-team-pipeline", file_path="references/worked-example-day41.md")`.

## Source and probe (verified)

- Media: `G:\My Drive\Projects\Katy404\Mincecraft_100_day\วันที่ 41 ปลูกข้าวจนกว่าจะ 10K ผู้ติดตาม - Katy404\2026-11-30 18-17-22.mp4`
- 300,697,725 bytes; **66.5167 s = 3,991 frames @ 60 fps**; 2560x1440; H.264 yuv420p; AAC 48 kHz stereo 152 kbps.
- Raw loudness **-28.29 LUFS / -4.80 dBTP / LRA 7.70** (threshold -38.91, offset +1.47) — about 14 dB below the channel's -13~-14 LUFS gate. Never flat-gain quiet OBS audio: +14 dB would clip the true peak. Level in the timeline (the Day 41 audio-only loudnorm rescue that followed is superseded — see the note at the top of this file).
- Backup before any edit: `backups/day41_pre_edit_20261130.drp`, 38,555 bytes, zip test passed. `Timeline 1` stayed intact (3,991 frames, read back after render).
- Read-only evidence: `work/day41/day41_contact.jpg`, `sheet_head_0-8s.jpg`, `sheet_mid_36-46s.jpg`, `sheet_tail_50-66s.jpg`; local ASR `work/day41/asr_words.json` (timing only, never subtitle text).

## Silence map → cut decisions

Silence at -35 dB, >=0.5 s; notable: **37.13-38.44 s (mid)**, **64.93-66.50 s (tail)**; full list in `work/day41/opencode_probe.md`.

- Tail silence: safe to cut.
- Mid silence: inspect the picture/audio first — a gap can sit inside a spoken sentence (52.20-52.87 s overlapped "สามารถมารับชมได้ที่ช่อง..."). Never cut from the silence map alone; general dead air is only removable on the KT404 series (menu head, tail).
- Cold open: cut the Game Menu and the 1-2-3 count (0-5.70 s); first kept frame is the greeting, not the menu.

## Draft plan vs final cut — re-check the in-point by ear

The brief (`work/day41/brief_cut_plan.md`) proposed source frames `[180,2232) + [2307,3883)` = 3,628 frames / 60.47 s, opening at 3.00 s. After listening, the editor moved the cold open to the greeting at frame **342 (5.70 s)**. Final plan (`work/day41_editor/cut_plan.json`):

| seg | src_in | src_out | rec_in | rec_out | source time | why |
|---|---|---|---|---|---|---|
| 1 | 342 | 2236 | 0 | 1894 | 5.70-37.27 s | cut menu + 1-2-3 count; open on greeting, end after CTA before mid silence |
| 2 | 2306 | 3902 | 1894 | 3490 | 38.43-65.03 s | skip 37.27-38.43 s dead air; end after goodbye, cut 65.03-66.52 s tail |

Total **3,490 frames / 58.17 s** (from 66.52 s). Frame math maps source in/out to contiguous record frames; both readbacks confirm `start_frame=0`, `end_frame=3490`, `duration_frames=3490`. The brief is a proposal — the readback and `cut_plan.json` are the truth.

## Timeline build (one write turn; sole editor = Antigavity)

- `Day41_16x9` — 1920x1080@60, 3,490 frames. V1 = 2 cut clips; V2 = 6 avatar zoom clips, window `[0.47, 1.0, 0.735]`, transform `Size=1.887`. Subtitle track 51 cues, preset `Mitr Font`. A1 = dialogue with **AI Dialogue Leveler** (gain 0, reduce_loud + lift_soft on); A2 = 6 SFX; A3 = BGM `Melody Island` at **-20 dB** (fade in 12, out 96).
- `Day41_9x16` — 1080x1920@60, 3,490 frames. Game on top / avatar below. Avatar measured **this day** from `ref_720p_10s.png`: hair x 963-1178, centre x 1070.5, ahoge top y 365, eye centre y 508. Game window `[290, 90, 920, 650]` with `ZoomX/Y=2.032` (V1); avatar stack `k=2.68` (V3, readback Zoom 3.176) and full `k=3.0` (readback Zoom 3.556); subtitle preset `Mitr-short-001` (preset เก่าก่อนเปลี่ยนเป็น `mitr-short` ใน 2026-12-05; ค่านี้เป็นบันทึกงาน Day41 จริง ไม่ใช่ค่าปัจจุบัน); audio identical to 16:9. Fix any avatar remnant bleeding into the game top.
- Focus zoom ranges, identical on both (record frames): `[6,190] [410,845] [1180,1530] [1625,1890] [1900,2150] [3280,3485]`.
- Read back every change: `work/day41_editor/full_readback.json`, `day41_16x9_readback.json`, `day41_9x16_readback.json`.
- House style: **no title card, no chibi** (as days 29-40). Measure each day's own avatar geometry — never copy the previous day's coordinates.
- Subtitles came from a trusted SRT remapped to source time (`day41_source.srt` -> `day41_remapped.srt`), NOT from ASR. Ear-check flags: "วันที่ 41", **"10,000" (ASR emitted "1,000")**, "+7 คน", "เคที่" (spelled เคที่, not KT).

## Loudness rescue — exact numbers, video stream copied (historical Day 41 record — superseded, see top note)

Render measured **-27.47 LUFS / -6.46 dBTP** → below gate. Both formats recorded in `work/day41_resolve/loudness_final_report.json`.

Pass 1 (measure):

```bash
ffmpeg -nostats -hide_banner -i in.mp4 -vn -map 0:a:0 \
  -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null NUL
```

→ `input_i=-27.47`, `input_tp=-6.46`, `input_lra=3.20`, `input_thresh=-37.48`, `target_offset=0.87`. Pass 1 emits `input_*` / `target_offset`, **not** `measured_*`.

Pass 2 (linear; map pass-1 fields; stream-copy video):

```bash
ffmpeg -i in.mp4 -map 0:v:0 -map 0:a:0 -c:v copy -c:a aac -b:a 320k \
  -movflags +faststart \
  -af "loudnorm=I=-13.5:TP=-1.5:LRA=11:linear=true:measured_I=-27.47:measured_TP=-6.46:measured_LRA=3.20:measured_thresh=-37.48:offset=0.87:print_format=summary" \
  out_final.mp4
```

→ final **-13.88 LUFS / -1.26 dBTP** (QC report headline; JSON `final_measure.input_tp` reads -1.36), `video_stream_copied=true`. Re-measure with `loudnorm=I=-13.5:TP=-1:print_format=json` and keep the untouched Resolve render beside `_final.mp4`.

## Verification and handoff

- Both finals: ffprobe + `-count_frames` = 3,490 frames, 60 fps, exact resolution; `blackdetect(d=0.1)` = 0; 16 still frames in `work/day41_editor/stills/` (8 per format — normal head/mid/outro + zoom open/day41/plus7/joke/cta) checked against `stills_report.json`: no black bars, subtitles clear of eyes, full head in zooms, no avatar remnant in the 9x16 game top.
- `work/day41_resolve/QC_REPORT.md` records passed/not-verified sections and MD5 of the channel-drive copies (16:9 `2e47f6d6a618eb507e30e682c5f2f87f`, 9x16 `9d70ec3faa480671cbaf61db6cc7e93c`). No YouTube upload; no final render was made by the read-only roles before handoff.
- Incident worth remembering: `SetCurrentRenderFormatAndCodec` plus concurrent scripting froze Resolve — the `H.264 Master` preset already sets mp4/H264, so drop that call; a second agent's `render_day41_9x16.py` output was reused rather than racing a duplicate render.

## Reusable rules from this day

1. Draft cut points are proposals: re-listen at the head and move the cold open to the first complete word before locking (3.00 s -> 5.70 s here); record final frames in `cut_plan.json` and the readback.
2. Silence map is a candidate list only: check picture/audio before removing mid-clip silence; tail silence is safe.
3. ASR is for timing only: numerals and names need an ear check; never promote ASR digits to captions.
4. Measure the day's own avatar geometry and raw loudness; never inherit the previous day's coordinates or dB value.
5. Level in the timeline; never flat-gain quiet audio. (Day 41 then rescued the render with audio-only 2-pass `loudnorm` — superseded: FFmpeg is now measure/QC only in Resolve work, so keep the leveling in Resolve/Fairlight.)
6. One Resolve writer; verified `.drp` backup before edits; read back every timeline. An `@everyone` broadcast is not a write-turn grant — stay read-only and hand off a draft plan.
7. No title card/chibi for this channel; open on the greeting, end on the goodbye after the CTA.
