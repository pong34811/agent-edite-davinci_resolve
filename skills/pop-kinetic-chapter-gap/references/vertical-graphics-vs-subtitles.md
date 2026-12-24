# 9:16 Pop Kinetic graphics vs Thai subtitles (Bunny Girl ep1, 2026-12-01..02)

Follow-up after the gap rebuild: the user asked to drop the slam words, then the vertical
graphics collided with `Mitr-short-001` cues (preset เก่าก่อน 2026-12-05; ep1 วัดใต้ preset นี้ — ปัจจุบันใช้ `mitr-short` และต้องวัดแถบซับใหม่) and were too small. Sources: `.hermes/projects/bunny-girl-ep1-gap/SUMMARY.md`,
`docs/channels/katy404.md`, Davinci Team channel history. Scripts are one-offs in `scripts/scratch/bunny_ep1_gap/`.

## Variant ladder (each a NEW file suffix, V3 swapped in place)

| Step | Overlay files | What changed |
|---|---|---|
| centred | `chNN_c.mov` | graphics centred on x 540 (2026-11-21) |
| no slam | `chNN_ns.mov` on the copy `Timeline 1_9x16_noslam` | 18 slam words removed (`build_pop_vertical_noslam.py`, `swap_v3_noslam.py`) |
| low | `chNN_low.mov` | graphics moved under the subtitles at 62% (`build_pop_vertical_low.py`, `swap_v3_low.py`) |
| big | `_big` suffix | scaled to 85% |
| v916 | `chNN_v916.mov`, 15 pieces / 9 chapters | redesigned for 9:16 at 100%: full-width band under the subs, y 1351-1785 (`build_pop_vertical_band.py`) — current |

Every round: verified `.drp` backup first, measure graphic extents from the real files,
render a still WITH subtitles, read back every other track unchanged. Rollback point of the last round:
`.hermes/projects/bunny-girl-ep1-gap/v_v916/pre.drp`.

## Decision rules

- **Measure the subtitle band from a burned-in frame, never from the generator's comment.** The vertical generator
  docstring said subtitles y 1500-1620 and placed every graphic in y 1080-1440; real `Mitr-short-001` cues sat at
  y ~1250-1340, so graphics covered the Thai text.
- **Measure overlay extents from the rendered alpha**, not CSS. Invoke through the `terminal` tool:
  `py -3.13 scripts/scratch/bunny_ep1_gap/measure_overlay_zone.py <suffix>` — prints per-file and ALL y/x bbox,
  skipping full-frame chapter wipes.
- **Do not shrink the 16:9 layout into 9:16.** Downscaled graphics read too small; 85% was still a patch.
  Redesign natively for 1080x1920 at 100% (full-width band) when the user says they are small.
- **Keep clear zones** in Shorts: face/ears at the top, the subtitle band, Shorts UI y > 1660 (and the right column).
  A full-width band under the subs can still cover the lower torso and enter y > 1660 — open trade-off;
  the alternative is raising the subtitles to just under the chin. Ask the user; do not pick silently.
- **Slam words live in the V3 overlay files, not in the footage**: removing them = re-render V3 without slams and swap.
  Decide the 16:9 separately (ep1's 16:9 still has its slams; ep13 removed them in both).
- **Export the graphic text before removing it** when the user wants it kept: `export_slam_pngs.py` /
  `export_text_pngs.py` wrote 18 slam PNGs + a contact sheet + zip.

## Crash-tolerant V3 swap (Resolve 21.1 closed itself on multi-file ImportMedia)

Invoke through the `terminal` tool and re-run until it prints `all ok`:
`SUF=_big py -3.13 -m scripts.scratch.bunny_ep1_gap.swap_v3_suffix`.
Order: backup `.drp` -> import missing clips ONE per run -> append to a new top track at the same record ranges ->
verify -> delete old V3 clips + track, rename -> read back every other track. After a crash, recover with
`python scripts/resolve_recover.py --project "<current project>"` and run it again; it resumes.

## Problem -> fix table (whole ep1 job)

| Problem | Cause | Fix |
|---|---|---|
| Speech starts before the wipe ends | no gap | 96-frame silent gap before each wipe, cut inside a measured pause |
| Subs jump onto the head (y ~330) after DRT | DRT drops the DB-patched preset position | Reapply `mitr-short` via the approved preset route. Warning: `bunny-girl-ep3/vertical/v916.drt` is the legacy `Mitr-short-001` style — do not clone it for new timelines |
| Graphics over Thai subs | generator zone wrong | move under the subs; measure from burn-in |
| Graphics too small | 16:9 layout downscaled | native 9:16 redesign at 100% |
| Resolve closes on import | 21.1 batch ImportMedia | one file per run + resumable swap script |
| Copied/stretched user zoom fails or hangs render | Fusion comp keeps the old length | new Adjustment Clip from a template via DRT |
| Chin on subs with 1.2x zoom in 9:16 | tight frame | 1.1x |
| BGM shorter than the clip | loops cannot overlap on one track | cut the repeat at a silent point |
| Subtitle preset will not load via UI | — | `load_subtitle_preset_auto --apply` (user-approved) |
| Render fails overwriting media in the Media Pool | file in use | new filename every render |

## Team split that worked (Davinci Team channel, historical ep1 job — current assignments are in `roles/README.md`)

- One Resolve writer only (Hermes-claude): exports, slam removal, moves, rescale, redesign.
- Read-only helpers: antigravity (image-to-text transcription correct; found the overlap cause),
  Hermes chatgpt (transcription, placement proposal), Learning Coach (layout review; its transcription had errors).
- opencode could not read images: do not assign it image transcription or visual QC; it holds render + QC only
  after the user explicitly asks to render.
- Cross-check image transcriptions from two agents before using them.

## Still open on ep1 (as of 2026-12-02)

- Full 9:16 render + QC not done (user reviewing in Resolve; no render without an explicit ask).
- v916 band covers the lower torso and some pieces enter the Shorts UI zone.
- 16:9 still has its slam words; user has not decided.
