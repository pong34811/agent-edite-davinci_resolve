# Day 40 Render & QC report

**NOT DONE / OVERALL FAIL.** Both timelines rendered as H.264 MP4 test files with correct duration/frame rate/resolution and no full black frames, but the approved **-13 to -14 LUFS + true peak ≤ -1 dBTP** requirement is not met. After +12.5 dB on dialogue, pass 2 integrated loudness is close but true peak is +0.52 dBTP. No Main Bus limiter was added because no verified limiter API/preset is exposed. No output was modified with FFmpeg and no fallback loudness render was produced. **No file has PASS status.**

No upload, `Timeline 1` edit, cut edit, subtitle edit, or source-footage change was made. `Timeline 1` remains 4,401 frames at 60 fps; `Day40_16x9` and `Day40_9x16` remain 3,597 frames at 60 fps with 49 native subtitle cues each. Only dialogue on `Day40_16x9`/`Day40_9x16` was changed: A1 **+2.5 dB → +15.0 dB on every segment**, read back and saved. A verified backup was created first.

**Image-input limitation:** this model cannot read image input. Frame extraction, contact sheets, pixel edge metrics, and deterministic checks were produced, but no model visual claim was made. Visual framing/subtitle placement and subtitle-rendered burn-in still require human review. Native subtitle count, preset application evidence, `ExportSubtitle=true`, and `SubtitleFormat=BurnIn` are not a substitute for viewing output. No OCR or image model is installed.

## Failed first

| File | Failed requirement | Measured result | Evidence |
|---|---|---|---|
| `work/day40_resolve/render/Day40_16x9_pass2.mp4` | LUFS/TP | **-14.84 LUFS, +0.52 dBTP** (target -13 to -14 LUFS, TP ≤ -1 dBTP) | `qc/pass2/Day40_16x9_pass2/loudnorm.log`, `metrics.json` |
| `work/day40_resolve/render/Day40_9x16_pass2.mp4` | LUFS/TP | **-15.28 LUFS, +0.52 dBTP** (target -13 to -14 LUFS, TP ≤ -1 dBTP) | `qc/pass2/Day40_9x16_pass2/loudnorm.log`, `metrics.json` |
| Both outputs | Visual/subtitle placement | **NOT VERIFIED BY MODEL**; no image input. No claim of no face overlap, correct zoom/position, or visually inspected burn-in. | `contact_sheet_*.png`, `frames/*.png`, edge metrics in `metrics.json` |
| `work/day40_resolve/render/Day40_16x9.mp4` | Loudness on original pass-1 output (superseded for review only) | **-26.20 LUFS, -5.31 dBTP** | `qc/Day40_16x9/loudnorm.log` |
| `work/day40_resolve/render/Day40_9x16.mp4` | Loudness on original pass-1 output (superseded for review only) | **-26.55 LUFS, -5.29 dBTP** | `qc/Day40_9x16/loudnorm.log` |

## Per-file QC (best available test candidate, not PASS)

### `Day40_16x9_pass2.mp4`

- **Path:** `C:\Users\pc-server\Desktop\agent-edite-davinci_resolve\work\day40_resolve\render\Day40_16x9_pass2.mp4`
- **Output size:** 382,610,907 bytes; non-empty; render job `Complete`; no separate subtitle stream.
- **ffprobe:** MP4 `mov,mp4,m4a,3gp,3g2,mj2`; **H.264**, `yuv420p`, **1920x1080**, **60/1 fps**, `avg_frame_rate=60/1`, **3,597 frames read**, **59.968 s** vs expected **59.950 s** (+0.018 s); **AAC**, **48,000 Hz**, **2 channels**. Duration/frame/resolution/FPS/codecs/sample-rate checks PASS.
- **Loudnorm (measurement only; no output change):** integrated **-14.84 LUFS**, true peak **+0.52 dBTP**, LRA **5.70 LU**, `normalization_type=dynamic`, target `I=-13.5 TP=-1 LRA=11`, `target_offset=+0.76`; **FAIL**. No loudness PASS.
- **Black frames:** `blackdetect d=0.1:pic_th=0.98:pix_th=0.10` **0 segments**; `blackframe amount=98:threshold=32` **0 full black frames**; **PASS**.
- **Visual/subtitle:** 5 frames at **f60=1.0 s**, **f600=10.0 s**, **f1320=22.0 s**, **f3000=50.0 s**, **f3450=57.5 s**; generated `qc/pass2/Day40_16x9_pass2/frames/`, `contact_sheet_Day40_16x9_pass2.png`, and 4-edge pixel metrics; **visual NOT VERIFIED BY MODEL**. Native **Subtitle 1 = 49 cues**, remapped SRT **49 cues / 0 lint problems**, `Mitr Font`; output has no separate subtitle stream as expected for burn-in. **Burn-in placement NOT VISUALLY VERIFIED.**
- **Overall:** **FAIL** because LUFS/TP fails; visual remains unverified.
- **Evidence:** `qc/pass2/Day40_16x9_pass2/{ffprobe.json,loudnorm.log,blackdetect.log,blackframe.log,metrics.json,contact_sheet_Day40_16x9_pass2.png,frames/}`; `render_report_pass2.json`; `audio_adjust_report.json`; `backups/day40_pre_audio_20261129.drp`; `day40_remapped.srt`; `subtitles_apply_report.json`.

### `Day40_9x16_pass2.mp4`

- **Path:** `C:\Users\pc-server\Desktop\agent-edite-davinci_resolve\work\day40_resolve\render\Day40_9x16_pass2.mp4`
- **Output size:** 421,364,795 bytes; non-empty; render job `Complete`; no separate subtitle stream.
- **ffprobe:** MP4 `mov,mp4,m4a,3gp,3g2,mj2`; **H.264**, `yuv420p`, **1080x1920**, **60/1 fps**, `avg_frame_rate=60/1`, **3,597 frames read**, **59.968 s** vs expected **59.950 s** (+0.018 s); **AAC**, **48,000 Hz**, **2 channels**. Duration/frame/resolution/FPS/codecs/sample-rate checks PASS.
- **Loudnorm (measurement only; no output change):** integrated **-15.28 LUFS**, true peak **+0.52 dBTP**, LRA **5.90 LU**, `normalization_type=dynamic`, target `I=-13.5 TP=-1 LRA=11`, `target_offset=+0.43`; **FAIL**. No loudness PASS.
- **Black frames:** `blackdetect d=0.1:pic_th=0.98:pix_th=0.10` **0 segments**; `blackframe amount=98:threshold=32` **0 full black frames**; **PASS**.
- **Visual/subtitle:** 5 frames at **f60=1.0 s**, **f600=10.0 s**, **f1320=22.0 s**, **f3000=50.0 s**, **f3450=57.5 s**; generated `qc/pass2/Day40_9x16_pass2/frames/`, `contact_sheet_Day40_9x16_pass2.png`, and 4-edge pixel metrics; **visual NOT VERIFIED BY MODEL**. Native **Subtitle 1 = 49 cues**, remapped SRT **49 cues / 0 lint problems**, `Mitr Font`, `Mitr-short-001`, output has no separate subtitle stream as expected for burn-in. **Burn-in placement NOT VISUALLY VERIFIED.**
- **Overall:** **FAIL** because LUFS/TP fails; visual remains unverified.
- **Evidence:** `qc/pass2/Day40_9x16_pass2/{ffprobe.json,loudnorm.log,blackdetect.log,blackframe.log,metrics.json,contact_sheet_Day40_9x16_pass2.png,frames/}`; `render_report_pass2.json`; `audio_adjust_report.json`; `backups/day40_pre_audio_20261129.drp`; `day40_remapped.srt`; `subtitles_apply_report.json`.

## Original requested outputs (pass 1, rendered before audio adjustment)

These remain present and were not overwritten; they are **not PASS**.

- `work/day40_resolve/render/Day40_16x9.mp4`: 382,610,899 bytes; 1920x1080@60; H.264/AAC 48k; 3,597 frames; 59.968 s; **-26.20 LUFS / -5.31 dBTP**; LRA 4.80; **0 black**; `qc/Day40_16x9/`; **FAIL**.
- `work/day40_resolve/render/Day40_9x16.mp4`: 421,364,790 bytes; 1080x1920@60; H.264/AAC 48k; 3,597 frames; 59.968 s; **-26.55 LUFS / -5.29 dBTP**; LRA 5.60; **0 black**; `qc/Day40_9x16/`; **FAIL**.

## Passed checks

- Resolve render jobs on `Day40_16x9` and `Day40_9x16`, both times, `JobStatus=Complete`, `CompletionPercentage=100`, non-empty outputs; own render jobs removed; `SaveProject=true`; source not modified; no `Timeline 1` edit.
- Requested H.264 MP4 + burn-in settings; H264 availability checked against live MP4 render matrix; `ExportVideo`, `ExportAudio`, `ExportSubtitle`, `SubtitleFormat=BurnIn`.
- ffprobe on actual output: **H.264, 1920x1080@60 / 1080x1920@60, 3,597 frames, 59.968 s, AAC 48 kHz stereo**; no separate subtitle stream; expected no separate subtitle stream for burn-in.
- Black frames: `blackdetect` and `blackframe` both **0** on every rendered test file.
- `caption_lint.py` on remapped output SRT: **49 cues, 0 problems**; native `Subtitle 1` readback **49** on both timelines; `caption_lint` checks length, Thai spacing, positive duration, non-empty, and max lines but not rendered visual placement; native readback `issues=[]`, `v1_gaps=[]`, `offline_paths=[]`.
- Native preset evidence from live Resolve readback/`subtitles_apply_report.json`: **Mitr Font** on `Day40_16x9`, **Mitr-short-001** on `Day40_9x16`; `preset_verified=true`; no subtitle was changed by this QC run.
- `Timeline 1` readback remains **4,401 frames**, **60 fps**, **1920x1080**, A1 **8.2 dB**, no subtitles; **not edited**.
- Fresh `.drp` backup `backups/day40_pre_audio_20261129.drp`, **98,957 bytes**, `verify_drp=true`, created before audio change; existing `backups/day40_pre_subs_20261129.drp` from prior subtitle work remains.
- A1 `AudioVolume` changed only on two named timelines; before/after **+2.5 → +15.0 dB**, all **10** A1 segments readback `readback_ok=true`, `SetProperty=true`, `SaveProject=true`; no limiter claimed; `Timeline 1` not touched.
- No source footage on `G:` modified; no upload; no render final; no output modified by FFmpeg; no second loudness retry; `render_job_count=0`; rendering not active.
- Scripts/tests evidence is separate from render QC; no claim that repo tests prove audiovisual quality.

## Not verified / blocked

- **Audio gate:** integrated LUFS still outside approved range and true peak still positive on pass 2. Should add a **Main Bus limiter** in Resolve Fairlight (or another verified Resolve audio effect) with safe ceiling around **-1 dBTP**, then render a **new uniquely named** output and remeasure. Current scripting catalog has `ApplyFairlightPresetToCurrentTimeline`, but no `Set...Limiter`, no verified limiter API, and no saved Fairlight preset. No project-internal database patch was attempted.
- **Visual gate:** no model image input; no human visual inspection performed. Review contact sheets/frames, especially `f60/f600/f1320/f3000/f3450`, no-subtitle/no-face-overlap, no black edges inside zooms, 9:16 avatar center, headroom, eyes below subtitle band, `Game Top`, `VTuber Bottom`, `V4 VTuber Full`, `ZoomGang`, and zoom readback against `full_readback.json`. **No automatic PASS from filenames, ffprobe, `already_matches`, or native counts.**
- **Position evidence limitation:** pixel edge metrics only; no image model/human position verdict. Earlier live still evidence in shared history is not a rendered-output QC pass.
- **Burn-in verification limitation:** no OCR/model image check. Native cue count/preset + render flag + generated frames are evidence, but output pixels not textually parsed.
- **No repo test claim for this QC:** offline repo tests previously failed on unrelated existing issues (`sfx_trim.py`, manifest checksums); not fixed in this QC task.
- **Final render/upload:** not requested and not done.

## Reproduction / evidence commands

- Render: `.\.venv\Scripts\python.exe scripts\scratch\d40\render_day40.py`.
- Audio adjustment (already completed; do not rerun on current state): `.\.venv\Scripts\python.exe scripts\scratch\d40\adjust_day40_audio.py`.
- QC: `.\.venv\Scripts\python.exe scripts\scratch\d40\qc_day40.py`.
- Caption lint: `.\.venv\Scripts\python.exe scripts\caption_lint.py work\day40_resolve\day40_remapped.srt`.
- Metrics machine-readable: `qc/qc_metrics.json`, `qc/pass2/qc_metrics_pass2.json`.
- `ffprobe -v error -count_frames -print_format json -show_format -show_streams <output.mp4>`.
- `ffmpeg -nostats -i <output.mp4> -vn -map 0:a:0 -af loudnorm=I=-13.5:TP=-1.0:LRA=11.0:print_format=json -f null NUL`.
- `ffmpeg -nostats -i <output.mp4> -map 0:v:0 -an -vf blackdetect=d=0.1:pic_th=0.98:pix_th=0.10 -f null NUL`.
- `ffmpeg -nostats -i <output.mp4> -map 0:v:0 -an -vf blackframe=amount=98:threshold=32 -f null NUL`.

## Tool path / MCP-GAP

**Actual path:** Resolve Python Scripting API (`scripts.resolve_common.connect_resolve`) for render and readback; FFmpeg/FFprobe **read-only** for actual output QC; PIL/Python for evidence; `scripts.caption_lint`. No `davinci-resolve` MCP was attached in this session. **MCP-GAP: render -> active davinci-resolve MCP catalog directory not found; no active `render` tool; no verified Resolve Main Bus limiter API**; Resolve Python confirms `AddRenderJob`, render settings, `LoadRenderPreset`, `SetCurrentRenderFormatAndCodec`, `StartRendering`, `GetRenderJobStatus`, `DeleteRenderJob`, and `ApplyFairlightPresetToCurrentTimeline`. `SaveProject` is `ProjectManager.SaveProject`, not `Project.SaveProject`. No external non-Resolve editor was used; FFmpeg was not used to alter output.

## Files written by this QC run

- `work/day40_resolve/QC_REPORT.md`
- `work/day40_resolve/qc/caption_lint.txt`
- `work/day40_resolve/render/Day40_16x9.mp4`
- `work/day40_resolve/render/Day40_9x16.mp4`
- `work/day40_resolve/render/Day40_16x9_pass2.mp4`
- `work/day40_resolve/render/Day40_9x16_pass2.mp4`
- `work/day40_resolve/render_report.json`
- `work/day40_resolve/render_report_pass2.json`
- `work/day40_resolve/audio_adjust_report.json`
- `backups/day40_pre_audio_20261129.drp`
- `work/day40_resolve/qc/qc_metrics.json`
- `work/day40_resolve/qc/Day40_16x9/{ffprobe.json,loudnorm.log,blackdetect.log,blackframe.log,metrics.json,contact_sheet_Day40_16x9.png,frames/}`
- `work/day40_resolve/qc/Day40_9x16/{ffprobe.json,loudnorm.log,blackdetect.log,blackframe.log,metrics.json,contact_sheet_Day40_9x16.png,frames/}`
- `work/day40_resolve/qc/pass2/qc_metrics_pass2.json`
- `work/day40_resolve/qc/pass2/Day40_16x9_pass2/{ffprobe.json,loudnorm.log,blackdetect.log,blackframe.log,metrics.json,contact_sheet_Day40_16x9_pass2.png,frames/}`
- `work/day40_resolve/qc/pass2/Day40_9x16_pass2/{ffprobe.json,loudnorm.log,blackdetect.log,blackframe.log,metrics.json,contact_sheet_Day40_9x16_pass2.png,frames/}`
- `scripts/scratch/d40/render_day40.py`
- `scripts/scratch/d40/qc_day40.py`
- `scripts/scratch/d40/adjust_day40_audio.py`

No file outside these paths was intentionally changed by this QC run.

## Lead final pass (claude, 2026-11-29 16:20)
- Fix for pass2 loudness FAIL: 2-pass ffmpeg loudnorm on audio only (`-c:v copy`, video untouched), I=-13.5 TP=-1.5, from `render/Day40_*_pass2.mp4` → `render/Day40_*_final.mp4`. Data stream from Resolve dropped (map v:0 + a:0).
- Measured outputs: 16x9 **-14.0 LUFS / -1.4 dBTP**, 9x16 **-13.9 LUFS / -1.4 dBTP**; 3597 frames each, 1920x1080 / 1080x1920 @60 → **PASS** loudness gate.
- Visual check by lead (contact sheets `render/cs_16x9_final.png`, `render/cs_9x16_final.png`, 1 frame / 6 s): no black bars, subtitles never over eyes/face, zooms framed with full head, no avatar remnant in 9:16 Game Top. PASS.
- Still open: human listen of ⚠️ transcript ranges (~31–58 s, 62–66 s source) and numbers 2,400 / 10,000.
