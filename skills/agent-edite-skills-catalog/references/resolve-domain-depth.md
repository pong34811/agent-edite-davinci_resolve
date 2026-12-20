# Resolve domain depth — build gates and gotchas

Source: `skills/resolve-*/SKILL.md` (v0.3.0 family). Companion to
`references/domain-resolve-skills.md`, which carries the routing table and the
shared rules. Load this one when a domain task needs the specific gate list or
the gotcha that bites.

## The gate-reading ritual every domain skill repeats

Read `resolve_control get_version` → `build.unavailable_on_this_build` before
offering a gated surface; `check_version_support` asks about one named symbol.

- An empty `unavailable_on_this_build` means **nothing recorded is missing**, not
  that everything exists — most of the API has never been version-bisected.
- A symbol with no gate returns `unknown`, which means **probe it**.
- Probe with `name in dir(obj)`, **never bare `hasattr`**: on a Resolve object
  `hasattr` returns `True` for every name, real or invented.

## `resolve-color` — gates and gotchas

Gated: `TimelineItem.ResetAllNodeColors` (20.2) — if absent, clear node colors one
at a time via the `graph` node-color setter, or leave them.

**The frame-first rule (non-negotiable, AGENTS.md):** before applying any grade,
look, shot match, LUT, CDL, DRX, or copied grade to a real timeline, inspect
representative Resolve-rendered frames (thumbnails, contact sheets, Gallery
stills, marker frames, scratch-only visual report). Compare bypass/current/after
at matched timecodes when the API allows, restore the prior version/node state
after any temporary bypass, preserve a recoverable grade version, and report which
frames informed the change. Never grade from metadata, graph availability, or a
style label alone unless the user explicitly asks for a blind/global pass.

**Did the grade damage the image?** A readback shows that Resolve applied the grade; `media_analysis(action='assess_grade', params={source_path, graded_path |
 lut_path, time_seconds, working_space})` asks *is the result any good* — a grade
can land perfectly and still be flat, milky, crunchy or banded. Deterministic
numpy on a decoded frame of the **real** result (a rendered file, or the source
pushed through the LUT by ffmpeg) — never a simulated transform, because LUT
interpolation and encode rounding are where banding is introduced. Returns
`acceptable`, `flags` (each with a remedy), raw measurements, and a
`grade_shift_delta_e2000` magnitude. Flags: `flat`, `milky`, `washed_out`,
`noisy`, `clipped`, `posterized`, `banding`. **Display-referred only** — ACEScct /
S-Log3 / LogC are *refused*, not converted; convert first, then re-run.

Gotcha:

- **Apply targeting** — `safe_apply_drx` defaults to video track 1 / item 0;
  **always pass `track_type`/`track_index`/`item_index` explicitly**, and grab a
  still/`.drx` backup first (it does not snapshot). `ApplyGradeFromDRX`
  *replaces* the graph — no append mode.

## `resolve-conform` — gates and gotchas

| Surface | Needs | If absent |
|---|---|---|
| `MediaPoolItem.LinkProxyMedia` | 17.0 | No script-side proxy attach |
| `MediaPoolItem.LinkFullResolutionMedia` | 20.0 | Cannot swap proxies back to full-res from a script |
| `MediaPoolItem.ReplaceClipPreserveSubClip` | 20.0 | Replacing a clip loses sub-clip boundaries; relink by path instead |
| `MediaPoolItem.MonitorGrowingFile` | 20.0 | No growing-file support during ingest |
| `MediaPoolItem.GetTimeline` | 21.0.4 | Cannot ask a clip which timelines use it; walk timelines and collect their items |

Live essentials: inspect before touching (`probe_timeline_structure`,
`detect_gaps_overlaps`, `source_range_report`, `conform_boundary_report`);
interchange via `export_timeline_checked` / `import_timeline_checked`
(temp-guarded) — **`drt` is the only lossless project-native round-trip**.
**XML import through the scripting API goes _offline_** (missing media/generators
abort the import); use `import_timeline_checked` with media **sanitize**
(FCP7/FCPXML) so the API imports with links intact, then exact-path relink — and a
running MCP server must be **restarted** to pick up the sanitize fix. Missing
media: `detect_missing_media` → `build_relink_plan` (read-only, bounded; skips
broad scans when the source volume is unmounted) → execute only via
`media_pool.safe_relink` with approved paths.

**Resolve not reachable:** `timeline author_offline` writes an importable
`drt` / `otio` / `edl` from a clip plan. The live operation still failed; say so.

## `resolve-delivery` — targets, render, QC

**Delivery targets (the short path):** `list_delivery_targets` →
`prepare_delivery_job(target, target_dir)`. Ask for `prores422hq_master`,
`dnxhr_hqx_master`, `h264_1080p_web`, or an alias (`youtube`, `tiktok`, `avid`,
`stems`). **One definition emits BOTH the Resolve render settings and a matching `qc_spec`** — check the finished file against it, do not hand-write a
second spec.

- Format/codec resolve against the **live** matrix; an unsupported target fails
  with the available lists and never silently substitutes. Use
  `check_availability: true` to see what this install supports.
- Image-sequence targets return `qc_spec: null` — the spec describes one file and
  a sequence is many. Expected, not a gap.
- Bitrate is deliberately unset (Resolve has no bitrate key); pin quality yourself
  via `settings` if a spec demands it.
- **Programme loudness is a separate projection** — a target names a standard via
  `overrides: {loudness_standard: "ebu_r128"}` and the resolve step returns a
  `loudness_target` alongside `qc_spec`; compare it with
  `media_analysis measure_loudness` on the render. `render(action='list_loudness_standards')` lists them.

Live render essentials: discover → validate → apply → queue:
`probe_render_matrix` (formats/codecs/res) → `validate_render_settings` →
`safe_set_render_settings` (dry-run capable) → `prepare_render_job` (adds a job,
does **not** start it). Format AND codec accept display names or ids; a rejected
pair is a hard error with the available codecs — it never queues a job in the
previously set codec. Render lifecycle helpers require **temp output dirs by
default**; real delivery paths need explicit lower-level actions.
`GetRenderSettings` readback is version/page dependent. `safe_quick_export` forces
`EnableUpload=False` and needs `allow_render=True` before it actually renders.

**Pin the base render state with `prepare_render_job(from_preset=...)`:**
`SetRenderSettings` applies your keys *on top of* whatever the Deliver page holds
rather than replacing it, and a loaded preset carries more state than the keys you
pass — an Audio Only preset plus an explicit `ExportVideo: true` is the classic
way to ship a batch with the wrong output.

Verify the finished file with `render verify_output` before deleting the job. A
completed job alone does not prove that a usable file was written.

## `resolve-audio` — rough mix first, then buses

If the ask is "make this sound balanced" rather than "route these buses", start
with `media_analysis mix_plan` (Python server, no Resolve needed): give it the
dialogue stems and it derives the dialogue-normalisation gain, the music-bed level
under it, and ducking windows from the dialogue's own silence — then renders a
premix and **measures it**, so you report the loudness achieved rather than the
gain arithmetic. `dry_run` defaults to true: show the gains and window count
first. On a full-programme standard (`ebu_r128`, `web`) a measured programme trim
lands the whole mix on target; on `ott_dialogue_gated` it deliberately does not
trim, because dialogue is the figure being graded. Flags (`loudness_off_target`,
`true_peak_over`, `clipped`) come back with remedies and are **never
auto-corrected** — report them.

- **Named loudness standards live with the delivery targets** (`web`, `podcast`,
  `ebu_r128`, `atsc_a85`, `ott_dialogue_gated`) via
  `render(action='list_loudness_standards')`.
- **`plan_silence_ripple` calibrates its own gate.** Omit `threshold_db` and the
  threshold is measured from that clip's own dynamics (`astats` trough vs peak),
  per item, reported in `calibrations[]`. A fixed −30 dB under-detects on quiet
  location sound and over-cuts a noisy room. When trough and peak are not
  separated, no threshold distinguishes speech from room: the item is **kept
  whole** and the reason surfaced (a −30 dB default on a −33 dB programme reads as
  silent end to end and would remove the entire clip). Pass `threshold_db`
  explicitly to override; it is honoured untouched.
- Timeline audio `SetProperty` (e.g. `Volume`) can return false for some generated
  item types; `AutoSyncAudio` depends on media + Resolve's sync engine.
- **The public API does not expose Fairlight mix automation curves or plugin
  graphs.** The whole-mix preset workaround is the only write path there is:
  `GetFairlightPresets` + `ApplyFairlightPresetToCurrentTimeline`, applying a saved
  mix wholesale — both require **Resolve 20.2.2+** and are absent on 19.1.3
  (confirmed live). On an older build the per-parameter gap is the entire story;
  say the build is too old rather than suggesting a call that will not be there.
- The **AI Audio Assistant** (one-click auto-mix) is not scriptable on any build —
  no method exists on `Resolve`, `Project`, `Timeline` or `TimelineItem`.

## `resolve-fusion` — probe first

Use `fusion_comp`: `probe_fusion_comp` / `probe_fusion_tool` → `safe_add_tool` →
`safe_set_inputs` → `safe_connect_tools` → `fusion_boundary_report`. Tool availability
and input readability vary by Resolve/Fusion build, and some inputs coerce or are
write-only. Bulk mutation needs timeline scope, not the active Fusion page. Depth stays
in `docs/kernels/fusion-composition-kernel.md`.

## `resolve-media-pool` — import and organize

Live tools: `media_pool` (`safe_import_media|sequence|folder`, `organize_clips`,
`normalize_metadata`, `safe_relink|unlink`, `link_proxy_checked`, `set_clip_marks`,
`setup_multicam_timeline`).

- Non-media files are not imported; the kernel never creates proxies, transcodes,
  or derivatives of source media.
- **Native multicam clip creation/flattening is not in the public API** — the
  setup helper preps a stacked timeline you convert in Resolve's UI
  (`docs/guides/multicam-setup-guide.md`).
- **`ImportMedia` has no destination parameter** — clips always land in the
  *current* folder and an unrecognized destination argument is silently ignored.
  Create the bin, `set_current_folder` to it, **then** import.
- **`MediaPoolItem.GetTimeline` is 21.0.4+** and is not reachable through this
  server yet — a media-pool entry that *is* a timeline cannot be turned back into
  a timeline object on older builds. Check `resolve_control
  check_version_support` rather than assuming.
- **Never rename or derive camera originals** without explicit approval.

## `resolve-media-analysis` — read-only, and the gates are Resolve's own AI

**The First Rule: never touch the source.** Your relationship to source media is
READ-ONLY (full rationale in `docs/guides/media-analysis-guide.md`).

Gated surfaces in this domain are all Resolve's **own** analysis, not this repo's:
`MediaPoolItem`/`Folder.AnalyzeForIntellisearch` (21.0), `Project.ResetIntellisearchAnalysis`
(21.0), `AnalyzeForSlate` (21.0), `PerformAudioClassification` /
`ClearAudioClassification` (21.0), `RemoveMotionBlur` (21.0), `Project.GenerateSpeech`
(21.0).

**This repo's own analysis stack does not depend on any of them** — `analyze_media`
reads frames and audio off disk and runs its own vision/transcription/embedding
tiers, so an older Resolve loses Resolve's AI features, not this pipeline. **Say
which one the user is actually missing.**

Getting file paths: `media_pool_item get_clip_property(clip_id)` returns
`"File Path"`; for a timeline item, `timeline_item get_media_pool_item(item_id)`
then read clip properties; `media_storage get_files(path)` lists a directory.
Workflow: identify the media → check for existing sidecar analysis → analyze if
needed (FFprobe + optional tools) → act with context. At no point do we create
intermediate files that enter the media pipeline.

Deliverables from a transcript: `generate_captions(clip_ref, format='srt'|'vtt',
with_chapters=?)` — caption blocks under broadcast rules (line-length and
lines-per-block caps, max **and min** block duration, breaks at sentence ends then
pauses then clauses, timings snapped to spoken words, a minimum inter-block gap,
no single-word orphan); **it never drops a word to make text fit — it refuses
instead.**

Setup: on first use ask the three setup questions in the guide — (1) where to save
analysis files (alongside / directory / project), (2) tool detection (FFprobe
required, FFmpeg/Whisper optional), (3) analysis depth (quick / standard / deep).
`image_qc_capabilities` reports numpy/ffmpeg availability and cost tiers.
