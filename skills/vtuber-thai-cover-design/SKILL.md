---
name: vtuber-thai-cover-design
description: Design rules for effective Thai VTuber YouTube covers.
version: 0.1.1
author: Hermes
metadata:
  hermes:
    tags: [VTuber, Thumbnail, Thai, YouTube, CTR, Design]
---

Use a local image viewer such as `view_image` wherever this guide names `vision_analyze`.

# Thai VTuber Cover Design

Decision rules for what makes a Thai VTuber YouTube cover (16:9 1920x1080 and Shorts 9:16 1080x1920) readable, accurate and clickable. It covers design and judgement only; for the batch pipeline over Resolve timelines load `vtuber-cover-pairs`. It does not claim a design causes higher CTR: popularity of reference covers is correlation, not proof.

## When to Use

- "ทำปกคลิป VTuber", "ปกไทยที่ดี", "ตรวจ/รีวิวปก", "hook ควรเขียนยังไง"
- Choosing avatar pose, hook text, colours or background for a cover
- Reviewing a built cover before delivery (see Verification)

## Prerequisites

- `vision_analyze` to actually look at every cover (never judge from filenames).
- In this repo the cover house rules live in `skills/vtuber-thumbnail-layout/SKILL.md` and `skills/vtuber-thumbnail-qc/SKILL.md`; open them with `read_file`. The repo's AGENTS.md wins on conflicts.
- Thai text needs Mitr Bold plus libraqm, otherwise vowels/tone marks render wrongly.

## How to Run

1. Pick the archetype from the clip (table below) and one idea for the whole cover.
2. Write the hook from real subtitle/audio evidence, then pick the avatar expression that matches the climax.
3. Build, then review every output with `vision_analyze` at full size and at roughly 320x180 (landscape) / 180x320 (Shorts).

## Quick Reference

- Hook: 1-4 Thai words, 130-165 px, red `#EC1C24`, black stroke ~8% of size; secondary line white `#FFFFFF`, 75-100 px, at most one short line.
- Red appears once (the hook). Markers (`!`, `?`, red brush circle) only when they point at a real event.
- Avatar: right side in landscape (35-50% of width), centred in Shorts; face never under text; clear of the bottom-right duration badge (about x 1580-1900, y 980-1060).
- Landscape text at y about 380-520; Shorts text y about 280-650, centred at x 540; Shorts avoid bottom 25% and right 15-20%.
- Gameplay background: 0 px blur plus a left gradient for text; talk/chat clips: heavy blur (46-60 px) and dim.
- Avatar separation: white stroke 8-18 px, soft drop shadow, optional rim light.
- Font Thai: Mitr Bold (or Kanit/Prompt ExtraBold); spell-check every word.

## Procedure

1. **Archetype.** Gameplay/horror: sharp scene, shocked avatar, hook in red. Chit-chat/storytime: blurred room, big avatar, curiosity hook. Karaoke: mood colours, soft rim light. Collab: host right, friend small left. Milestone/debut: silhouette or gold-purple, a real number only if it is in the clip.
2. **Hook = emotion or question, title = context.** Never paste the video title on the cover. Use the words actually said (check the subtitle cue) and natural spoken Thai (e.g. "ผู้หญิง", not a stiff variant). No invented events, names, numbers or logos.
3. **Expression.** Exaggerate: shock (wide eyes, open mouth), laugh (closed curved eyes), smug (half-lidded smirk), despair (drooping brows). A neutral face reads as a doll. If no pose fits, use the nearest neutral pose and say so. Vary pose/colour across a batch so covers are distinguishable in the feed.
4. **Avatar scale and placement.** Crop transparent margins first, then scale to fill the zone (bigger is better; oversized PNGs get cropped off-canvas if pasted at native size). Cut-off art (bust/knee crop) must bleed off the bottom edge with no stroke seam; complete full-body art floats slightly above the edge. Never use art labelled as another character or with a background baked in; avoid watermarked art, or trim the watermark region.
5. **Background without distortion.** Never stretch a 16:9 frame into 9:16. Landscape: aspect-preserving fill with centre crop. Shorts: keep the frame at full width with its aspect, over a blurred dimmed fill (or recompose). Crop away stream overlays (leaderboard, webcam, logos) before use and pick a dramatic frame, not a menu, lobby, black or stats screen.
6. **Shorts are recomposed, not cropped** from the landscape cover.
7. **Colour and clutter.** One idea per cover. Remove any arrow, emoji or circle that has no job.

## References (load on demand with `skill_view`, file_path="references/<file>")

- `references/text-placement.md` - load when positioning, sizing, or breaking hook/secondary text on landscape or Shorts covers (zones, size ranges, reading path, anti-patterns).
- `references/click-appeal.md` - load when judging whether a cover will attract viewers on YouTube, choosing candidates for A/B tests, or checking YouTube upload specs; separates YouTube-documented facts from unverified vendor statistics.

## Pitfalls

- Strong stroke can swallow upper vowels and tone marks (ป ฝ ฟ, marks before ไ ใ โ); check at small size, not only at 1920 px.
- Do not chase CTR with misleading hooks; clickbait must still match the clip.
- Duplicate `?!` plus a `!` marker is redundant.
- Hook taken from an auto-generated subtitle can be a transcription error; prefer the clip topic plus a cue you verified.
- Thin white stroke in gaps between legs is normal outline, not a seam.

## Verification

For each cover, `vision_analyze` the full image and a downscaled copy, then confirm all of: hook readable at 320x180; avatar face unobstructed, not cropped, no watermark; background undistorted and sharp; no text under the bottom-right badge (landscape) or in Shorts danger zones; Thai spelling matches the cue; covers in the set look different. In the repo also run the QC skill's preview script through the `terminal` tool as described in `skills/vtuber-thumbnail-qc/SKILL.md`.
