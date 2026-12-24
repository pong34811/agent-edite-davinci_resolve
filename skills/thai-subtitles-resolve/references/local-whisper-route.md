# Local Whisper + FFmpeg route: commands, troubleshooting, measured trial

Default source of Thai subtitle text since the user's order of 2026-12-24 ("ใช้ whisper + FFmpeg เเทน").
Nothing is uploaded. FFmpeg only decodes audio into a new WAV; it never rewrites footage or a deliverable.
Run everything from the repository root. `<job>` is `<footage folder>\_work\<job>` (see `AGENTS.md`).

## Commands

```powershell
nvidia-smi --query-gpu=memory.used,memory.free --format=csv     # want about 4 GB free
$env:HF_HUB_OFFLINE = '1'                                        # models are already cached

# 1. Audio of the CUT timeline. Repeat -ss/-t to match the cut; -n refuses to overwrite.
ffmpeg -n -ss <in_s> -i <source> -t <length_s> -vn -ac 1 -ar 16000 -c:a pcm_s16le <job>\cut_16k.wav

# 2. Transcribe
py -3.13 -X utf8 scripts/asr_words_th.py <job>\cut_16k.wav <job>\asr.json --model large-v3 --compute-type int8_float16

# 3. Draft cues, then the text + timing check
py -3.13 -X utf8 scripts/words_to_short_srt.py <job>\asr.json <job>\draft.srt --fps 60 --end-frame <frames> --report <job>\draft.report.json
py -3.13 -X utf8 scripts/ctc_align_srt.py <job>\cut_16k.wav <job>\draft.srt --spoken <job>\spoken.json --report <job>\draft.sync.json

# 4. Re-listen by machine to the flagged ranges only (one model load, times stay absolute)
py -3.13 -X utf8 scripts/asr_words_th.py <job>\cut_16k.wav <job>\asr_windows.json --model large-v3 --compute-type int8_float16 --beam-size 8 --no-vad --window 2.2 5.6 --window 16.7 20.5

# 5. Correct the text and cue breaks in a copy (proof.srt), then retime and lint
py -3.13 -X utf8 scripts/ctc_align_srt.py <job>\cut_16k.wav <job>\proof.srt --spoken <job>\spoken.json --out <job>\final.srt --report <job>\final.sync.json
py -3.13 -X utf8 scripts/caption_lint.py <job>\final.srt
```

`spoken.json` maps what is written to how it is said, e.g. `{"Bunny Girl": "บันนี่เกิร์ล", "Subscribe": "ซับสไครบ์"}`.
Integers and `ๆ` are expanded automatically. If the timeline has several A1 pieces or gaps, build the WAV from
the same pieces in the same order; a WAV of the uncut source gives source times, not timeline times.

## Reading the `ctc_align_srt.py` report

The CTC model (`airesearch/wav2vec2-large-xlsr-53-th`) is not Whisper, so it is an independent witness.

| Output | Meaning | Action |
|---|---|---|
| `text_suspect` | Cue text differs from what CTC heard (`sim` < 0.8) | Compare with `heard`; re-transcribe the range (step 4) |
| `missing text A-Bs` | Words were spoken between cues but are not in the text | Same; this is how dropped names are found |
| `timing_weak` | Score < 0.35, the aligned time is a guess | Check against the RMS onset or a listen |
| `not_aligned` | The cue has no Thai characters to align | Add its reading to `spoken.json` |
| `latin_without_spoken_form` | Latin letters were ignored in the alignment | Add the reading to `spoken.json` |
| `too_short` / `order_conflict` | Under 0.27 s, or the start collides with the previous cue | Merge or re-split, then run again |
| `note: sound without caption` | Level above `--speech-db` with no words decoded | Breath, laugh or game audio; glance only |

- Exit code 1 means "read the flags", not "wrong". Correct text is flagged too when it holds names, English or
  mumbled speech (13 of 68 delivered cues in the trial). `heard` is badly spelt: evidence, never replacement text.
- **Accept** a flagged cue when a windowed Whisper pass or known job facts (title, card, channel name) support the
  same words. Two Whisper passes that agree do not outweigh a different CTC reading.
- **A one-syllable error can pass** (`วางโต` for `วางตัว` scored 0.86). Read the whole `text`/`heard` list in the JSON once.
- Still unclear: write the cue number, timeline time and the candidate wordings, and ask the user to listen. Leave
  the cue out if the user said to skip unclear speech. Do not guess and do not upload to Descript.

## Troubleshooting

| Symptom | Check | Fix |
|---|---|---|
| Wrong or invented words | `text_suspect`; `avg_logprob` < -1.5; a 20+ s segment; loops; stock phrases | Step 4 on that range. Use `large-v3`, never `large-v3-turbo`, for caption text. No `initial_prompt`: Whisper repeats it back on unclear speech |
| Words silently dropped | `missing text`. `avg_logprob` does **not** show this (-0.08 on a line that lost "Bunny Girl") | Step 4 with `--no-vad`; take the name from the job title or cards |
| English sentence appended after Thai | Latin words in the draft SRT | `words_to_short_srt.py --drop-latin --keep-latin <real terms>`; not on game clips, where announcer lines are real |
| Foreign glyph inside a Thai word | Search the SRT for Hangul/Han/Kana/Cyrillic | `asr_words_th.py` already drops them with their time; re-check the word that remains |
| Captions early or late | `start shift` in the report. Whisper starts lead the voice after a pause | Import `final.srt` (retimed), never `draft.srt`. Same offset on every cue = wrong WAV start or wrong timeline range |
| Captions drift more and more | WAV length against timeline length | The WAV is not the cut: rebuild it from the A1 pieces; check clip `Speed` |
| Nothing printed for minutes | stderr shows `imports done`, `ready on cuda/...`, then `audio x/y`; `nvidia-smi` | No `ready` line: model load. `ready` but no `audio`: GPU memory or load. Stop only the PID you started |
| GPU out of memory or very slow | Free memory below about 4 GB | Keep `--compute-type int8_float16`; ask the user before closing a game, emulator or OBS; else `--device cpu` (minutes per clip minute). CTC uses the CPU by itself below 1.8 GB free |
| `cublas64_12.dll` not found, or falls back to CPU | The stderr line says `cpu/int8` | Use the Python that has CUDA wheels; see "Environment (Windows)" in `SKILL.md` |
| `ModuleNotFoundError` | `py -0p` | Use `py -3.13` here (`py` = 3.14 and `.venv` lack the ASR packages). Other PCs differ: see `docs/OPERATING-NOTES.md` |
| `expected 16 kHz mono 16-bit WAV` | `ffprobe` on the WAV | Re-extract with step 1 |
| Quiet voice | `level_db` p90 in the report; `ffmpeg -af volumedetect` | Lower `--speech-db` (e.g. -50). Try `--no-vad` before filtering |
| Game audio or music over the voice | Many `text_suspect`, foreign words, `missing text` in game sounds | "Hard clips" in `SKILL.md`: separate vocals, transcribe short chunks, proofread. Compare with the raw pass per range; a filter can make a clean range worse |
| Scream or laughter covers words | `timing_weak` with a loud RMS burst | Pin the start to the burst; do not write words nobody can hear |

## Measured trial (2026-12-24, Katy404 Bunny Girl ep12, 64.75 s, clean read, RTX 5060 Ti 16 GB)

Reference: the delivered 68-cue SRT whose text came from Descript. Files only; Resolve was not touched.

| Step | Time | Result |
|---|---|---|
| FFmpeg extract | 2 s | |
| `large-v3` full pass, an Android emulator also using the GPU | 124 s | 16 word differences in 192 (8.3 %): "Bunny Girl" lost twice and garbled once |
| CTC check of the raw draft | 25 s | Flagged every one of those three, plus `วิดีโอ` and `ไว้`; missed `วางโต` |
| Windowed pass, 7 ranges (27 s of audio) | 35 s | Recovered `วางตัว`, `ช่องของผม`, `วิดีโอ` |
| Proofread, retime, lint | 22 s + reading | 68 cues, lint 0, one wording difference left (`ตอนเนี้ย` / `ตอนนี้`) |

- Cue starts against the delivered SRT (same words): draft median 0.140 s, max 1.01 s; final median 0.033 s, max 0.34 s.
- Starts against 24 speech onsets after a pause: draft median 0.260 s; final 0.007 s, two over 0.2 s.
- An earlier attempt with 2.6 GB of GPU memory free had printed nothing after 110 s and was stopped. Whisper took about 3.4 GB.
- Limits: one clean clip. The proofreader had already seen the Descript text, so the final word score is not a blind
  result, and nobody listened to it. Long talk and game audio are untested on this route.
