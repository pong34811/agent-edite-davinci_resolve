# New illustrative stills: source, organize, place, verify

Use this workflow when adding new static images as visual illustrations or overlays in a Resolve clip. It covers still images, not generated art production or a blanket asset-library cleanup. Research and planning do not authorize a live Resolve edit; import, track creation, placement, relinking, or publishing require explicit scope.

## 1. Define the visual job

- Describe the image's editorial purpose in one phrase: clarify an object, punctuate a joke, show a reference, or reinforce a reaction. If it has no clear job, leave it out.
- Identify the exact clip/timeline, cue or frame range, expected hold, audience, approved aspect ratio, and whether the image is an overlay or a full-frame insert.
- Check an approved same-project exemplar and current house style before inventing placement, scale, track names, borders, or animation.
- Protect gameplay evidence, avatar head/face/hands, headroom, subtitles, and important HUD. Keep the original approved aspect ratio; do not convert a horizontal project to vertical by assumption.

### User-designated vertical placement exemplar

- Load `assets/katy404-vertical-reaction-layout.png` with `vision_analyze`, resolving its absolute path from this skill's directory. This is a preserved user-supplied screenshot of the intended placement, not a new render or an extracted reusable cat asset.
- Visible arrangement: gameplay occupies the upper panel; the large VTuber avatar occupies the lower panel. A rectangular cat reaction image sits horizontally centered within the gameplay panel and reaches down near the panel boundary. Gameplay remains visible above and on both sides of it.
- The bold white Thai caption with black outline sits at the top of the lower panel, immediately below the gameplay/image area and above the avatar's head. The reaction image stays out of the avatar's face/hands and the caption area in this example.
- Use this as the user's placement reference for comparable vertical illustration/reaction overlays: preserve the game-above/avatar-below structure, place the reaction visual within the upper gameplay area, and keep captions and avatar unobstructed. Verify that the overlay does not hide the event/HUD needed for the current joke; match its editorial function, not blindly identical coordinates.
- Do not infer exact Zoom/Pan/Tilt, output raster, panel ratio, hold duration, animation or source transparency from this screenshot. It cannot establish whether the reaction asset is a still or animated GIF. Inspect live settings and motion only in an authorized task.
- This example does not specify a horizontal layout or require a cat/reaction overlay in every cue. Review horizontal versions separately, preserve existing approved edits, and ask only if a materially different placement needs a user decision.
- Keep the screenshot as reference evidence; its availability is not permission or a license to extract/reuse the pictured cat asset. No live edit, import, render or timing change is authorized by saving this example.

## 2. Source and validate the image

- Prefer an authorized, user-provided or appropriately licensed image. Record exact source URL/path, creator, license, attribution requirement, acquisition date if relevant, and intended use. A search result, filename, or "free" label is not proof of reuse rights.
- If the user requests a newly generated image, use `image_generate` only when available and within the requested art direction; save it as a new derivative asset, never over a source image.
- Inspect the actual image with `vision_analyze` or a viewer. Check subject identity, legibility at intended display size, edge/crop quality, palette, and unwanted text/watermarks. Do not rely on filename or metadata as visual QC.
- Record actual pixel width and height, color mode, and alpha/transparency. Do not assume a PNG has transparency or a JPEG does not contain a critical background.
- Preserve the received source file. If an approved crop, resize, or background removal is needed, create a separate derivative with a traceable name and retain source-to-derivative provenance. Do not overwrite originals.
- Check file existence and supported format before import. Flag missing, corrupt, unsupported, low-resolution, or license-unclear files rather than silently substituting another image.

## 3. Organize a small, traceable selection

- Inventory only the candidate folder through `search_files` and `read_file` or inspect it with the authorized file tools available; do not import the whole library to use one still.
- Use a dedicated, clearly named asset bin/folder when supported by the verified Resolve workflow. `ImportMedia` has no destination parameter in the documented project workflow: set the current folder first, then import, and read back the resulting folder.
- Keep a task manifest with: asset ID, source path, derivative path if any, source/creator/license/attribution, dimensions/alpha, intended cue, approved timeline, and import status.
- Avoid ambiguous names such as `new.png` or duplicate basenames. Preserve the original basename when it carries provenance; otherwise use a descriptive stable name without claiming an unverified origin.

## 4. Place only after approval

- For an existing finished timeline, first inventory video/audio/subtitle coverage and existing overlays. If a relevant image is already present, do not duplicate it. Use a recoverable `[ENHANCED]` variant unless the user explicitly approves edits to original timeline IDs behind a fresh verified `.drp`.
- Present a cue-level plan before importing or appending: image/path, purpose, exact record-frame range, target track, scale/position, overlap risks, and any license note. A caption or keyword may suggest a beat but does not prove the right frame; review speech, action, and reaction.
- Import only approved selections. Add a dedicated overlay track only if needed and consistent with the project's exemplar. Keep picture/audio/subtitle source ranges untouched.
- For a still, set the approved duration explicitly; do not assume its default hold. Match the source raster to the approved timeline raster and derive fitting from actual image dimensions. Numeric transform properties must be numeric, and read back accepted values instead of guessing API names.
- Keep image placement on-screen long enough to read but short enough not to obscure the underlying action. No universal duration, corner, or scale applies; use the clip's pace, approved exemplar, and user direction.
- Start structural mutations with about 1.2 seconds of spacing, serialize live bridge calls, save and read back each batch, and pilot one representative placement before any batch.

## 5. Verify the result

- After import, read back exact file path and Media Pool location; after placement, verify timeline ID, target track, item name/path, start/end/duration, transform, enable state, and that no duplicate path+record-frame pair exists.
- Confirm all inserted ends are within the intended timeline. Inspect the actual composite at cue start, midpoint, and end for transparency, scaling, crop, safe areas, legibility, offline-media indicators, and occlusion. A source still or Media Pool thumbnail does not prove its timeline composite is correct.
- Render-check at least one frame where the image is visible, using the actual approved output/render route. Native still export can omit subtitles; use a viewer capture or appropriate authorized preview when subtitle overlap matters.
- Recheck protected picture/audio/subtitle ranges and track states, save with `ProjectManager.SaveProject()`, restore and read back the original active project/timeline/playhead/page/folder/track states, and report exact verification performed.
- Before publication, recheck the selected license terms and provide required attribution. Editing permission and attribution alone do not establish copyright clearance or platform monetization eligibility.

## Emoji pop illustrations for talk clips (verified 2026-11-07, Aomi-mama flood day 1)

- `scripts/emoji_pop_overlay.py plan.json <dir beside footage>/illustrations` renders each Noto Emoji 3D PNG
  into a full-raster alpha MOV (pop-in with 115% overshoot, 2 s hold, 0.25 s fade). Put the position in the
  render and place at Zoom 1 / Pan 0 / Tilt 0; no transform-unit guessing.
- Pick beats from the subtitle cue that speaks the word (22 beats in 18:45, roughly one a minute), then
  look at every emoji: Noto's 📅 prints "July 17", which contradicts a spoken date; 🗓️ (1f5d3) is blank.
- Placement: on a copy (`<timeline>_edit`), new V2 `ILLUSTRATIONS`; MCP `media_pool append_to_timeline`
  with `clip_infos` (`track_index` 2, `media_type` 1, end exclusive 120) placed all 22 exactly. Alpha MOVs
  carry no audio, so no audio items appear.
- MCP `timeline duplicate` / `add_track` / `delete_track` each auto-archive a `_archived_vNN` timeline;
  wrap a batch in `timeline_versioning begin_run/end_run` to keep it to one.
- Compare a burned-in QC frame with the same frame of the untouched timeline before blaming the overlay:
  the cut-off subtitle here was the unstyled default track, identical without V2.

## Pitfalls

- A visually relevant image can still be wrong, illegible, low resolution, misleading, or unauthorized.
- Transparent-looking checkerboard pixels may be baked into the image; confirm the alpha channel and rendered composite.
- A static image may default to an unexpectedly long hold or alter timeline duration; verify its exact inserted range.
- Overlay media can show the composite as Media Offline while the base video remains online; inspect the overlay before diagnosing the original footage.
- Reimporting, relinking, replacing, deleting, database patching, or publishing are distinct operations; do not infer their authorization from a request to learn or plan.
- Windows paths and historical track labels in examples are not live project state. Discover current paths, build, raster, tracks, and capabilities first.

## Verification

A placement passes only when the manifest and Resolve readback agree on source/path, target timeline/track, and frame range, and a rendered/viewer composite confirms correct appearance and no protected-range change. For advice-only tasks, verify the plan identifies authorization, provenance/rights, exact cue, import location, and visual QC without claiming a live edit.

## User-supplied card stills (verified 2026-11-12, Laffy 004 Yu-Gi-Oh! card explainer)

- `scripts/card_pop_overlay.py plan.json <dir beside footage>/overlays --fps <timeline fps>` turns the user's own
  card images into full-raster ProRes 4444 alpha MOVs: pop-in with 115% overshoot, hold, 0.25 s fade, soft drop
  shadow, aspect kept. Several cards in one item pop `stagger` seconds apart and stack later-over-earlier (a fan).
- Layout used for a centred VTuber on 16:9: one card 820 px tall at cx 1600 (right) or 320 (left), cy 470. The first
  pass (860 px at cx 1560) left only ~10 px between the `Mitr Font` cue `Underworld Goddess` and the card; measure the
  gap on rendered frames over the whole card range (white text pixels in the subtitle rows vs the card edge, >= 60 px); six cards 520 px tall as two fans of three (cx 230/380/530 and
  1390/1540/1690, cy 430). Check a composite frame (ffmpeg overlay on the source) before importing.
- Timing: show a card from the cue that speaks its name to the end of the sentence about it; use the "overframe"
  art on the first mention and the plain card (readable text) while the effect is explained. Keep cards out of the
  VTuber Zoom ranges.
- Place with MCP `media_pool append_to_timeline` (`track_index` 3, `media_type` 1, `end_frame` = MOV frames,
  exclusive); all four landed exactly and rendered at Zoom 1 / Pan 0 / Tilt 0.


## Thai keyword cards beside a centred avatar (verified 2026-11-15, Laffy intro)

- One card per spoken topic change: emoji row, small accent tag (category), big title (Mitr Bold, black stroke), optional
  detail line; 460x360 px, centred at x 280 (left) or 1640 (right), y 400 on a 1920x1080 frame so a centred VTuber's
  face and the bottom subtitle line stay clear. Alternate sides; start on the keyword's cue frame; 2-8 s holds.
- Render the PNG in headless Chrome (Thai shaping), animate with `scripts/card_pop_overlay.py --fps <timeline fps>`,
  place on V3 `REACTIONS` with a -13 dB pop on A2 at each card start when the voice is hot (see OPERATING-NOTES).
- Keep cards and VTuber Zoom ranges disjoint (assert it in the plan): the V2 Adjustment Clip does not scale V3, but a
  zoomed avatar widens toward the side cards.
- Embed Mitr as a base64 `data:` URI and run the title shrink loop inside `document.fonts.ready.then(...)`. On this
  machine Mitr is in `C:\Windows\Fonts` (not `%LOCALAPPDATA%\Microsoft\Windows\Fonts`), and a missing `file://` font
  silently falls back to a serif face; a loop that runs before the font loads lets titles overflow the card edge.
  Tile all PNGs into one contact sheet and look at it before rendering MOVs (Laffy reason video, 2026-11-20).
- Corner chapter badges (story chapters, `บทที่ n/3` + title + progress dots, top-left at x 44 / y 36): render one
  full-raster PNG per chapter and encode a still MOV with `ffmpeg -f image2 -loop 1 -framerate 30 -i ch.png -t <sec>
  -vf "format=argb,fade=t=in:st=0:d=0.3:alpha=1,fade=t=out:st=<sec-0.3>:d=0.3:alpha=1" -c:v qtrle`; place on V4
  `CHAPTER` above the Adjustment Clip so zoom does not scale it. Without `-f image2` ffmpeg looped forever printing
  `Failed to reallocate parser buffer to -2147482428`. Sample: `scripts/scratch/laffy_reason/chapters.py`.

## Keyword card style v2 for the Laffy channel (user approved 2026-12-09, intro + reason videos)

- Supersedes the emoji card above for talk/intro clips. Make it in HyperFrames as one reel per format and swap each V3
  piece 1:1 on a COPY of the master (same record range, text, side and pop SFX); promote by rename, old kept `_old_hf1`.
- Look: white Lucide line icon (lucide-static, ISC) in a `#ff4d6d` circle instead of emoji; detail line Mitr Bold 46 px
  (was Medium 32, unreadable on phones); 16:9 card 500x410 with a drop shadow at cx 280/1640, cy 400.
- 9:16: one large card 860x560 under the subtitles (y 1150-1710), the Fusion monster placement. A small card above the
  head (460x360) was rejected as too small; keep every channel vertical on this one placement.
- Real Yu-Gi-Oh! card art stays as the picture in card-explainer clips (viewers want the card); this style is for talk.
- Samples: `scripts/scratch/laffy_intro/build_hf_cards_v2.py`, `build_reason_hf2.py`, `apply_hf2.py dump|apply|render`.

## 9:16 copies of 16:9 corner overlays (verified 2026-12-09, Laffy reason chapter badges)

- Never reuse a full-raster 16:9 overlay on a 9:16 timeline by shrinking it in the Inspector: the reason video's V4
  chapter badge at Zoom 0.42 / Tilt 655 landed as a tiny label across the avatar's eyes and was reported as "missing".
- Build a 1080x1920 version instead: `ffmpeg -i ch.mov -vf "format=rgba,crop=W:H:X:Y,scale=...,pad=1080:1920:x:y:
  color=0x00000000,format=argb" -c:v qtrle` (find the crop box from the alpha bbox of sampled frames), then swap it in at
  Zoom 1 / Pan 0 / Tilt 0 and check stills before, inside and after each chapter. Use qtrle, not ProRes 4444, for
  mostly-empty alpha frames on Google Drive (108 MB vs 1.1 GB for 3 badges). Sample: `apply_chapter_916.py`.
