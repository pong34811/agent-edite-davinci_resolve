# KT404 Highlights 2026-11 — edit plan (56 timelines)

Owner: claude (lead). Recipe = KT404 Highlights 2026-10-1 batch (docs/channels/katy404.md line 102),
tools in `scripts/scratch/kt404_hl/`, work files of last month in `.hermes/kt404-hl/`.
User request (2026-11-23): edit every timeline so it is interesting and viewers watch to the end.

## Recipe per timeline (copy `<name>_edit`, original untouched until the user approves promote)
- V1 footage (as is) · V2 `VTuber Zoom` Fusion zooms on the avatar at reaction peaks (window measured PER STREAM)
- V3 `REACTIONS` GIFs (vdo preset, outside zoom ranges) · Subtitle 1 Thai cues, `Mitr Font` (<=14 chars, <=1.5 s)
- A1 dialogue (gain already set, Dialogue Leveler ON) · A2 `SFX` (whoosh/pop at punchlines, -10 dB start)
- A3 `BGM` soft bed (-21 dB start, fade 12/48), level so peaks stay <= -1 dBTP
- No title cards, no cuts inside a clip (house-style for KT404)

## Who does what (parallel prep, ONE Resolve writer)
| # | owner | part | touches Resolve |
|---|---|---|---|
| 1 | opencode | `.drp` backup; zoom window per stream (14 sources) from source frames -> `edit/windows.json` | backup only |
| 2 | chatgpt | Thai subtitles per clip from `transcripts/vNN.words.json` -> `edit/subs/<cand>.srt`, caption_lint pass, proofread, mark unsure words | no |
| 3 | hermes | SFX / GIF / BGM plan per clip (reaction keywords + loudness peaks, library `G:/My Drive/Projects/2.SFX/`) -> `edit/enrich_plan.json` | no |
| 4 | antigravity | after 1-3: PILOT one timeline, then batch the other 55, one at a time; restart Resolve when memory > 24 GB | yes (sole writer) |
| 5 | opencode | QC renders of pilot + 3 batch clips: frames, black frames, LUFS/TP, subtitle position, zoom keeps head | render only |
| 6 | claude | review pilot + QC, report to user, record lessons, commit | no |

Rules: announce the Resolve turn; never SaveProject on Untitled; keep PM in `Katy404/2026-11`;
never upload; no Descript upload without user approval (use our own ASR words).
