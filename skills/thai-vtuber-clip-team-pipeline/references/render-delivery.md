# Render, loudness rescue, QC, and delivery

Depth for steps 7–9 of `SKILL.md`. Use the repo's own scripts (`scripts/resolve_common.py`) and keep every generated tool inside the repo. No YouTube upload.

## Render job lifecycle

1. Before writing any render script, list processes and the existing queue:
   - `Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" | Select ProcessId,CreationDate,CommandLine`
   - `p.GetRenderJobList()` and `p.IsRenderingInProgress()` through `connect_resolve()`.
   Reuse a finished job's output; never add a second job for the same timeline.
2. Give each job a unique `CustomName` and refuse to overwrite an existing output (`if output.exists(): raise`). A preset such as `H.264 Master` already sets MP4/H264 — prefer it over extra format/codec calls.
3. Per timeline, set `TargetDir`, `CustomName`, `SelectAllFrames`, `ExportVideo/ExportAudio/ExportSubtitle=True`, `SubtitleFormat="BurnIn"`, exact `FormatWidth/FormatHeight`, and `FrameRate` from `timeline.GetSetting("timelineFrameRate")`. Verify native subtitle cues exist before adding the job.
4. `AddRenderJob()` → `StartRendering([job_id])` → poll `GetRenderJobStatus(job_id)["JobStatus"]` until `Complete`/`Failed`/`Cancelled`; delete only jobs this script created, restore the original format, and `pm.SaveProject()`.
5. Wrap all state changes in `preserved_state(resolve)` so the user's active project, timeline, playhead, folder, and page are restored even on error.

### Diagnosing an apparent freeze

An active render blocks Resolve's UI thread: UIA returns zero elements, window capture times out, `Responding=False`, and a scripting connect can exceed its timeout. Do not conclude a crash from those signals. Run the connect/poll under a bounded `timeout <seconds> python -c ...`, and check for a peer's render process first. A completed render stays in Resolve even if the polling client was killed — read the queue before re-rendering.

## Audio-only loudness rescue (historical Day 40/41 record — superseded)

> **Superseded:** the 2-pass audio-only `loudnorm` rewrite below was the Day 40/41 rescue. Current rule (`AGENTS.md`): in Resolve work FFmpeg is for measurement and QC only — never write a deliverable file with it. Fix loudness in Resolve/Fairlight (Dialogue Leveler + per-clip `AudioVolume`) and re-measure the render with Pass 1. The passes below are kept as the record of how the original Day 40/41 numbers were produced.

Measured render audio is often far below the channel gate (e.g. around -27 LUFS) despite a timeline leveler; in the Day 40/41 jobs the rendered file was fixed, not the timeline (superseded — see note above).

Pass 1 — measure:

```bash
ffmpeg -nostats -hide_banner -i in.mp4 -vn -map 0:a:0 \
  -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null NUL
```

The JSON has `input_i`, `input_tp`, `input_lra`, `input_thresh`, `target_offset` — **not** `measured_*`. Map explicitly: `measured_I=input_i`, `measured_TP=input_tp`, `measured_LRA=input_lra`, `measured_thresh=input_thresh`, `offset=target_offset`.

Pass 2 — apply linearly and stream-copy the video:

```bash
ffmpeg -i in.mp4 -map 0:v:0 -map 0:a:0 -c:v copy -c:a aac -ar 48000 -b:a 320k \
  -af "loudnorm=I=-13.5:TP=-1.5:LRA=11:linear=true:measured_I=..:measured_TP=..:measured_LRA=..:measured_thresh=..:offset=.." \
  -movflags +faststart out_final.mp4
```

Re-measure with `loudnorm=I=-13.5:TP=-1:print_format=json`; target `-14..-13 LUFS`, `TP <= -1 dBTP`. Parse the JSON with a non-greedy `{[^{}]*}` match over combined stdout+stderr. Keep the untouched Resolve render beside the final.

## QC gate (run on each final, not one sample)

- `ffprobe -v error -count_frames -show_entries stream=codec_name,width,height,avg_frame_rate,nb_read_frames,sample_rate -show_entries format=duration,size` — codec, exact resolution, 60 fps, frame count equal to the timeline's expected count, and audio `sample_rate=48000` (not `96000`). Resolve MP4s carry an extra `data` stream; `-map 0` fails, so map only `0:v:0`/`0:a:0` when remuxing.
- `ffmpeg -i out.mp4 -vf "blackdetect=d=0.1:pic_th=0.98:pix_th=0.10,blackframe=amount=98:threshold=32" -an -f null NUL` — zero black frames.
- Contact sheets from the rendered video frames (native stills omit burn-in subtitles): 16:9 `-vf "fps=1/6,scale=640:-1,tile=3x4"`; 9:16 `-vf "fps=1/6,scale=270:-1,tile=5x2"`. View them; check no black bars, subtitles clear of eyes/face, full head in zooms, no avatar remnant in the 9:16 game area.
- Record `<footage folder>/_work/dayNN_resolve/QC_REPORT.md` with passed/failed/not-verified sections, MD5 values, and evidence paths. Flag ear-check items (ASR numerals, uncertain words) as not verified rather than guessing.

## Delivery gate

Copy the QC-approved finals to the channel drive as `Timeline 1.mp4` (16:9) and `Timeline 1_9x16.mp4` (9:16). Compare `md5sum` of each drive file to its local source and to the QC report. In a multi-agent job, re-check both files and MD5s again at the end of the turn: a peer may overwrite or remove the same names after an earlier check. Restore the approved bytes and re-verify before claiming done; end with the render queue empty and the project saved.
