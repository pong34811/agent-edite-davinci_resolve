# Inserting gaps into a finished multi-track timeline (DRT patch)

Use when a finished edit (V1 footage, zoom Adjustment Clips, overlay track, A1 voice, SFX, BGM, Subtitle track) needs
silent gaps inserted and everything after each gap pushed right — e.g. giving every chapter card its own silent beat.
Live API has no razor/ripple insert, so patch an exported `.drt` and import it as a new timeline. The same plan works for
the 16:9 and the 9:16 copy of an episode; run it per timeline (ID constant / env switch), never edit the source timeline.
The SKILL.md of `resolve-edit` points here.

## Procedure
1. **Measure where to cut.** Decode A1 with ffmpeg to 16 kHz mono, 10 ms RMS dB; around each planned cut print the last
   voiced frame before and the next onset after (threshold ~-40 dB). Put the A/V cut inside the measured pause, not on
   the old chapter bound — a bound can sit a few frames before a word ends.
2. **Check the first subtitle cue of each chapter.** If it starts before the A/V cut, start the card at or before that
   cue and trim the previous overlay, otherwise the shifted cue shows on the card's exit.
3. **Baseline.** Verified `.drp` backup; save page/timeline/timecode; dump every item (start, end, left/right offset,
   name, media path, properties, fusion count) to JSON; `Timeline.Export(path, EXPORT_DRT, EXPORT_NONE)`.
4. **Patch the DRT** with the `scripts/drt_focus_track.py` helpers (`_read_archive`, `_sequence_member`, `_parse_xml`,
   `_all_archive_dbids`, `_fresh_dbid`, `_serialize_xml`, `_build_archive`):
   - split V1 and A1 elements at each cut (deep copy, fresh DbIds, tail `In += cut - start`);
   - shift every later item on video tracks, A1 and SFX by `G x (cuts passed)`; SFX tied to a card (whoosh) go to the
     new card start - 2;
   - subtitles shift by the number of cuts they **end** after (a cue straddling a cut moves with its speech);
   - fill each V1 gap with the `G` source frames before the next piece (hidden by the card); leave A1 empty;
   - BGM pieces keep their positions; extend the last piece by `G x cuts`;
   - drop the overlays that are being re-rendered and re-place them after import;
   - assert V1 is contiguous before writing.
5. **Import** with `MediaPool.ImportTimelineFromFile(drt, {'timelineName': ..., 'importSourceClips': False})`, find the
   new timeline by ID difference, rename, re-apply `AudioVolume` per item from the baseline, `AppendToTimeline` the new
   overlays with `recordFrame`, read back each placed range, save.
6. **Verify by rule**: rebuild the expected inventory from the baseline with the same shift rules and compare every
   field; the only extra items must be the planned overlays. Compare audio properties tolerating keys that read as
   None/False/0 — the dialogue-leveler/voice-isolation keys appear and disappear between reads.
7. **Render QC** (burn-in subtitles): frame count, LUFS/peak, blackdetect, RMS inside each gap vs speech after it, and a
   frame sheet per card (card mid, card end, gap end-2, gap end+12) proving no subtitle sits on a card.
8. **9:16:** burn in one subtitle frame and compare with the previous render. A DRT round-trip can drop a
   `Mitr-short-001` style that was applied by the Project.db patch; restyle with `scripts/drt_clone_subtitle_style.py`
   (see `resolve-mitr-subtitle-presets`). The 16:9 `Mitr Font` survived the same round-trip.
9. **Promote only when asked**: fresh `.drp`, `MediaPool.DeleteTimelines([old, intermediates])`, rename the new one,
   re-read content (excluding name/id) equal to before, restore page/timeline/playhead, save. A deliverable of the other
   aspect ratio is not a "backup timeline"; keep it.

## Overlay re-render with the gap built in
Re-render a chapter overlay instead of splitting the old file: the composition starts at the card's record frame `W`,
the card plays at local 0-1.55 s, every other element at `t - W/60 + GAP`, duration `+GAP`; the chapter ends where the
next card starts, and element ends are clamped to it. Compare a few content frames with the old file at
`n + GAP_frames` (pixel diff ~0) before placing. Never overwrite the placed media; write `<id>_gap.mov`.

## Pitfalls
- Subtitle items carry their start inside `FieldsBlob` as well; when moving cues in XML also patch it with
  `drt_shift_subtitles._patch_fields_blob` so the DRT stays self-consistent.
- Render helpers that switch timelines can leave the Deliver page and the rendered timeline active; re-read and restore
  state, and delete only the temporary render preset they created.
- Long HyperFrames renders (several ~1000-frame ProRes 4444 files) belong in a background process; do the DRT
  baseline/patch meanwhile.
