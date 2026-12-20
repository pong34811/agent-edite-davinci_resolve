# Timeline interchange and round-trip checks

Source: `docs/guides/headless-edit-loop.md` (measured Studio 19.1.3.7, GUI and
`-nogui`, 2026-08-01),
`docs/kernels/timeline-edit-kernel.md`.

## Format selection — there is no single best format

**Mode does not matter:** every measured result is byte-identical between GUI and
`-nogui`. Choose a format on its properties, never on whether you have a UI.

| what you need | format | why |
|---|---|---|
| **Full fidelity**, media staying put | **DRT** | the only format that kept *everything*: transforms, colours, flags, item and timeline markers |
| **Iterative loop**, media staying put | **FCP7 XML** or AAF | no media duplication, controllable timeline name — DRT has neither |
| **Media has MOVED** (real conform) | **FCP7 XML**, AAF, FCPXML 1.10 | the only three that relink. **DRT, OTIO and EDL all fail** |

Payload/tie-breakers for the same four-item test timeline:

| format | size | links from pool | name controllable | notes |
|---|---|---|---|---|
| **fcp7xml** | 42 KB | yes | yes | the recommended loop format |
| **aaf** | 315 KB | yes | yes | same behaviour, 7x the payload |
| **edl** | 512 B | yes | yes | frame-exact for a *flat single-track* conform of timecoded media only |
| drt | 19 KB | n/a (always re-imports) | no | native; one-shot hand-off |
| otio | 85 KB | **no — offline** | yes | needs `importSourceClips: True` |
| fcpxml_1_10 | 3 KB | yes | yes | writes a bundle directory |

What each format actually keeps on a real cut (2 video tracks, audio, per-item
transform, clip colours, flags, item and timeline markers):

| format | cut | tracks | transform | colour | flags | item markers | timeline markers |
|---|---|---|---|---|---|---|---|
| **drt** | kept | kept | **kept** | **kept** | kept | **kept** | kept |
| fcpxml_1_10 | kept | **lost an audio track** | kept | lost | kept | lost | lost |
| fcp7xml | kept | kept | lost **only FlipX** | lost | kept | lost | lost |
| aaf | kept | kept | **lost: all reset to defaults** | lost | kept | lost | kept |
| otio | **lost: source** | kept | kept | lost | lost | kept | kept |
| edl | **lost** | **1v1a** | n/a | lost | lost | lost | lost |

Two details worth having: **AAF resets the entire transform to defaults** while
**FCP7 XML preserves zoom, pan and rotation exactly** (drops only `FlipX`) — a
whole-dict comparison calls both "lost". Crop returning as 39.999936 against 40.0
is unit round-tripping, not loss. **FCPXML 1.10 silently drops an audio track**
(2v2a in, 2v1a out).

Relink test (media directory renamed so every baked-in path is dead): fcp7xml
3/3, aaf 3/3, fcpxml_1_10 3/3; drt 0/3 (items stay on the dead path); edl 0/3;
otio import returned `None`. "Frame-exact" stays true even where nothing
relinked — **the cut survives offline**, so a failed relink leaves a correct
timeline you can relink by other means rather than a wrong one.

## The round-trip traps, each measured

- **A repeated `timelineName` silently stops working.** Importing the same file
  three times with the same name: 1 succeeded, 2 and 3 **returned `None`** — no
  error, no exception. Make the name unique per iteration.
- **A unique `timelineName` is still not enough — the file's internal name wins.**
  Resolve honours the sequence name *inside* the interchange file over the option
  (issue #171, Studio 21.0.4.5): export → edit → re-import as `CUT_v002` while the
  XML still says `CUT_v001` and Resolve hands back the **existing** `CUT_v001`, so
  the loop operates on one timeline forever. Bump `<sequence><name>` inside the
  XML each iteration, or use `timeline.import_timeline_checked`, which rewrites
  the internal name and errors instead of reporting success on a collision.
- **DRT ignores `timelineName`, `importSourceClips` and `sourceClipsFolders`** —
  all invalid for DRT; passing them gets a failure that says nothing about the
  format. The imported timeline is named after the **file** and repeated imports
  auto-uniquify (`iter`, `iter 2`, `iter 3`). Because `importSourceClips` cannot
  be false, each DRT import **adds another copy of the source media** (three DRT
  imports grew the pool by four items, against one per import for the XML route).
  DRT is excellent for a one-shot hand-off and wrong for a loop that runs 100 times.
- **FCPXML 1.10 exports a *directory*, not a file.**
  `Timeline.Export(path, EXPORT_FCPXML_1_10, EXPORT_NONE)` returns True and creates
  a `.fcpxmld` bundle containing `Info.fcpxml`. `path.stat().st_size` reports the
  directory inode (96 bytes) so a size check reads it as near-empty, and
  `ImportTimelineFromFile(path)` fails because the path is a directory. Point the
  import at the member: `inner = next(Path(export_path).glob("*.fcpxml"))`.
- **OTIO with `importSourceClips: False` arrives fully offline** — with
  `reuse_pool` the timeline rebuilds with correct structure and all items offline.
  Use `importSourceClips: True` with a `sourceClipsPath` if you want OTIO.

## The iterative loop, headless

```python
options = {
    "timelineName": f"CUT_v{iteration:03d}",   # MUST be unique per import
    "importSourceClips": False,                 # reuse the pool, do not re-import
    "sourceClipsFolders": [pool.GetRootFolder()],
}
timeline = pool.ImportTimelineFromFile(path, options)
```

Verified: five consecutive imports all succeeded, source in-points preserved
exactly, and **no media duplicated** (the pool grew by exactly one item per
import — the imported timeline itself).

Precondition: **headless requires external scripting to connect without the GUI.**
Preflight in 30 seconds before committing a loop to `-nogui`:
`python scripts/resolve_headless.py run -- python -c "print('ok')"` — a clean `ok`
proves boot-to-scriptable; `FAILED: no scripting response` now cleans up the
instance it started, and `stop --force` TERM/KILLs a wedged one (unclean: expect
project locks and a slow next boot).

Rules for the whole loop: **never call `SaveProject()` without checking the
project name** (on the never-saved `Untitled Project` it blocks the entire
application in both modes and needs a force-kill); **verify structure, not return
values** — every finding above involved a call that returned success; teardown
order is `CloseProject` → `LoadProject(something named)` → `DeleteProject`.

## Checking an imported `.drt`

**Readback is blind, render is truth.** A timeline can import and read back fine, then
render black or silent.

1. `timeline.import_timeline_checked`: expect `linked == total`. For `.drt`/`.drp` also
   read `cross_link_warning`, because the count alone cannot show a clip linked to the
   wrong file.
2. Render a short range and check frames at cuts, dissolve midpoints and retimes.
3. Measure audio RMS in the same windows; `-inf` is a failed placement.
4. Never trust `created_new: false`: an existing timeline with the same name is returned
   as success.

With Resolve closed, `timeline author_offline` can write a `drt` / `otio` / `edl` file.
Limits: `docs/kernels/timeline-conform-interchange-kernel.md`.
