# Subtitle track audit & repair via exported .drt

Use when the question is "do the subtitles in the timeline match the audio / the reference
SRT?" — verify by reading what Resolve actually holds, never by trusting the script that
built it.

## Read the timeline's real cues (offline)

1. `tl.Export(path, EXPORT_DRT, EXPORT_NONE)` → bool. Project-level export needs
   `SaveProject()` first or it returns False / writes 0 bytes.
2. Open the archive, take the sequence member, then **replace every `::` byte pair with a
   placeholder before parsing** — exported members carry colon tag names and ElementTree
   rejects them as not well-formed.
3. Cues live at `SubtitleTrackVec / Element / Sm2TiTrack / Items / Element /
   Sm2TiGenerator`; each has `Name` (text), `Start`, `Duration`. `Start`/`Duration` are in
   **frames** — divide by the project frame rate for seconds.
4. Comparing against the reference SRT: cue count, normalized text per cue, and per-cue
   start delta. All-zero delta means the timeline matches the file exactly.

## Does the text match the speech?

Map each cue time back to source-stream time (`clip_start_s + cue_start`) and score the cue
text against the ASR character/word tokens inside a small window around it. Scanning a
constant offset over a range shows whether cues systematically lead or lag the speech.

**Do not roll out a global shift from that measurement alone.** When the subtitles and the
scoring transcript come from the same ASR family, its word timestamps carry their own bias,
so the optimum offset can be an artifact. Pilot on 2–3 clips, have the user confirm by ear,
then apply to the rest. Character-level similarity stays low on game/VTuber audio regardless
(game sound, overlapping voices) — treat the score as a ranking signal, not a pass/fail gate.

## Repair path

Patch only the subtitle track in the exported DRT: clone the styled template track, rebuild
`Items` from the corrected `(start, end, text)` cue list, assign fresh `DbId`s to every
element in the new track, then delete the timeline and re-import the patched DRT with
`{"timelineName": <same name>, "importSourceClips": False}`, then `SaveProject()`.
Export/import carries all other item settings (transforms, composites, audio gains), but
**read the items back afterwards** and confirm the clip count, adjustment clips, GIF items and
subtitle cue count are unchanged.

## Pitfalls

- Delete + re-import moves the timeline to the **end** of the project list. Never identify
  timelines by index afterwards; always resolve by name through a full
  `GetTimelineByIndex` scan (name lookups on the API object can return None).
- A cached `.drt` from an earlier run hides every later edit. Delete the cached export before
  re-verifying, or a fix will look unapplied.
- Searching video tracks for subtitle text finds nothing — cues are subtitle generators on
  the subtitle track.
- Normalizing text for comparison should strip whitespace only; do not strip punctuation or
  Thai tone/vowel marks, or genuinely different cues compare equal.
