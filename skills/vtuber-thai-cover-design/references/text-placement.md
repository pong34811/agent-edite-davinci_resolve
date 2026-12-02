# Text Placement on Landscape and Shorts Covers

Distilled from the agent-thumbnail repo (`src/engine/compositor.py`, `src/engine/layout.py`, `.agents/skills/vtuber-thumbnail-layout/references/landscape-layout.md` and `portrait-layout.md`) plus review of a 70-cover Sakuyako batch. Numbers are the repo's defaults; the repo's AGENTS.md wins on conflict.

## Principles that make text interesting (not just legible)

1. **Scale contrast.** Hook is roughly 1.6-1.8x the secondary line (165 vs 95 px landscape; 150 vs 90 px Shorts). If both lines look alike the cover has no entry point.
2. **Colour contrast.** Hook red `#EC1C24` with a black stroke (~8% of font size), secondary white with black stroke. Red only once. The black stroke, not the red, carries readability over busy gameplay.
3. **Short and punchy.** Hook 1-4 words, ends with `!` or `?` only when the emotion is real; secondary supplies context in one short line. Long phrases force auto-shrink to the minimum size and lose impact.
4. **One reading path.** Eye goes avatar face -> hook -> secondary. Landscape: face right, text left-centre; Shorts: text on top, face below, read top to bottom.
5. **Break by meaning.** If a hook needs two lines, split at a natural phrase boundary (Thai has no spaces, so add a space deliberately, e.g. between verb and object) and keep lines near equal length; avoid one-word orphans.
6. **Never compete with the footage's own text.** Stream captures contain banners, chat and scoreboards. Crop them out of the background, or place the hook where it does not overlay another text line; two Thai text layers become noise.
7. **Give text a backing.** Gameplay stays sharp (0 px blur); use the left gradient mask on landscape (x 0-980, alpha up to about 0.65) or a darkened fill on Shorts so the hook reads without blurring the scene.

## Landscape 16:9 (1920x1080)

| Item | Value |
|---|---|
| Text safe zone | x 80-930, y about 380-520 start (centre-left) |
| Max text width | 850 px |
| Hook size | auto-fit from 165 px down to 120 px |
| Secondary size | auto-fit from 95 px down to 70 px |
| Line step | font size x 1.15, then +20 px before the secondary line |
| Avatar zone | x 950-1850, right side, 35-50% of width |
| Keep clear | bottom-right duration badge x 1580-1900, y 980-1060; bottom scrubber y 1062+; outer margin >= 40 px |

- Left-align the text block; the left edge is the anchor and the avatar balances the right.
- Keep the block vertically near the middle, not hugging the bottom-left where the scrubber and badge area crowd it.
- If the avatar's head overlaps x < 930 the text must shrink or the avatar must move right; text never sits on a face.

## Shorts 9:16 (1080x1920)

| Item | Value |
|---|---|
| Text safe zone | y about 280-650 (hook starts at about y 320) |
| Alignment | centred on x = 540 (tolerance 15 px) |
| Max text width | 940 px |
| Hook size | auto-fit from 150 px down to 100 px |
| Secondary size | auto-fit from 90 px down to 60 px |
| Avatar zone | head y about 700-1100, base on the bottom edge, centred |
| Keep clear | bottom 25% (y > 1350) feed UI, right 15-20% (x > 880) action buttons; channel grid 4:5 crop keeps y 285-1635 |

- Centre both lines; do not hug an edge.
- Do not place key text above y 285 or the 4:5 channel-grid crop cuts it.
- Large avatars (about 1250 px tall) will occupy y 670-1920; check the secondary line does not touch the head.
- Shorts are recomposed, not a crop of the landscape cover: text order and size are re-fitted for the 940 px width.

## Review procedure

1. Render, then `vision_analyze` full size and a downscaled copy (about 320x180 landscape, 180x320 Shorts).
2. Ask: can the hook be read in one second? Is the secondary line still readable? Does any text touch a face, the badge, or a stream banner?
3. In a contact sheet of the whole batch, check that hook length and avatar pose vary; identical layouts with identical poses look like one cover.

## Anti-patterns

- Hook and secondary both red or both white; three or more text lines.
- Copying the video title onto the cover.
- Stroke too thin on gameplay or too thick so upper vowels and tone marks fill in.
- Text centred on landscape under the avatar, or left-aligned on Shorts.
- Arrows, emoji or circles added only to fill space.
