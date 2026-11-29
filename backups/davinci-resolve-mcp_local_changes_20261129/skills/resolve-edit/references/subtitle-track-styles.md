# Subtitle track styles (orientation presets)

A subtitle track's font, weight and screen position are stored as a **track
style**, not per-cue text: `EffectFiltersBA` inside `Sm2TiTrack.FieldsBlob`
(`Type = 2`) in the project's `Project.db`. The user's saved track presets live
in `<library>/Resolve Projects/Users/<user>/User.db` under
`SM_User.FieldsBlob` → `SubtitlePresetsBA`. Loading a preset means copying
those bytes onto the track row.

## Choose the preset by timeline raster

- Landscape 16:9 timelines take the horizontal preset; portrait 9:16 timelines
  take the portrait preset. This user's library: `Mitr Font` for 1920x1080,
  `Mitr-short-001` for 1080x1920 (Mitr Bold + a caption position at the panel
  seam, roughly y≈990–1060 on a 1080x1920 raster). Do not rely on names alone:
  identify the preset by its font/position summary, or match its bytes against a
  known-good reference `.drt` of that orientation.
- Duplicating a landscape timeline, or importing a landscape `.drt`, carries the
  landscape style onto the portrait timeline; captions then render at the
  landscape position (mid-frame) instead of the portrait zone. Apply the
  portrait preset to every portrait variant after the build.

## Applying it (there is no API)

- No scripting call and no MCP action loads a subtitle-track preset;
  `timeline_ai set_subtitle_preset` only carries **animated** presets and
  refuses a plain track style. The write is a `Project.db` patch performed
  while the project is closed.
- Safe sequence: `SaveProject` → verified `.drp` export (zip-check it) →
  read-only SQLite backup → close the project (prove Resolve released the DB)
  → update only the target subtitle-track rows in one transaction with a
  readback before commit → reopen → `SaveProject`.
- A helper that cannot prove Resolve has released the database must stop
  instead of writing; a blocked `--apply` is a safety result, not a failure to
  retry around.
- The write touches a shared project: get explicit user approval and announce
  the Resolve write turn when other agents share the project.
- Repo helpers: `scripts/load_subtitle_preset.py` (list/dry-run plan),
  `scripts/patch_subtitle_preset_offline.py --apply` (one timeline, refuses
  while a Resolve process runs), `scripts/load_subtitle_preset_auto.py`
  (several named timelines, one close/relaunch — long, run it detached),
  `scripts/drt_set_subtitle_preset.py` (preset into an exported `.drt` for
  import, no DB write), `scripts/render_subtitle_stills.py` (burn-in frames).

## Verify by bytes, not by the runner's own report

A batch run can be killed after the write but before it writes its result
file, so a missing result JSON proves nothing either way. Read the live
`Project.db` read-only and compare it against the pre-write snapshot:

1. every target track's style bytes equal the saved preset bytes (and differ
   from the previous style);
2. every non-target track blob is byte-identical — including all other track
   types, so a stray edit elsewhere is caught;
3. every table's row count is identical and each timeline's subtitle cue count
   is identical (styles changed, cues did not);
4. the only differing rows are the intended ones.

Then prove the preset itself is the approved one: compare the applied bytes to
the preset read from `User.db` **and** to the style blob inside a known-good
reference `.drt` of the same orientation (unzip, regex the `Type=2`
`FieldsBlob` hex). Self-consistency is not approval.

Finally burn-in render one frame — native still export omits subtitles — and
measure the caption band's y range against the preset's intended zone.

## Locating the database

Resolve disk libraries are listed in `%APPDATA%\Blackmagic Design\DaVinci
Resolve\Preferences\dblist.conf`; the active one is in `activedb.conf`. Read
the library path from there (cloud-drive entries appear as shortcut targets
such as `G:\.shortcut-targets-by-id\...`) instead of guessing a drive letter.
Open the DB with SQLite `mode=ro` so a live Resolve cannot see a lock.
