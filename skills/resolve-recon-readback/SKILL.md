---
name: resolve-recon-readback
description: Read Resolve project state via the scripting API safely.
version: 0.1.6
author: Warit (pong34811), Hermes Agent
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [Resolve, Recon, Readback, Scripting]
---

# Resolve recon and readback traps

## When to Use

Use for baselining timelines, confirming track state or project identity, and checking what an earlier edit actually contains. Prefer MCP for live reads and exports. Use `scripts/resolve_common.py` for scripting readback when MCP does not cover the task.

## Inspect an earlier edit without switching projects

1. Confirm the exact project in the current library and folder with `project_manager list`. If it is not active and you only need its saved structure, call `project_manager export_project` with the exact name, a fresh absolute `.drp` path and `with_stills_and_luts: false`. This avoids switching away from the current project just to inspect the reference.
2. Verify the DRP ZIP CRC. Read `SeqContainer/*.xml` for video, audio and subtitle track contents; check source `In`, record `Start` and `Duration`, plus track names and item counts. Identify the requested timeline before quoting totals; the archive can hold multiple variants. If a render is available, cross-check its raster, frame count and duration with `ffprobe`.
3. Separate the saved edit from the original brief and from what the render proves. Use the verified track pattern as an exemplar, not permission to copy trims, timings, transforms or mix levels onto another episode.

## Verify compared audio at both layers

When a duplicate is meant to leave audio untouched, read the original and copy's track processing (for example `timeline probe_audio_track` for Voice Isolation) and relevant clip processing, then measure the rendered audio against the intended reference. An unchanged setting can still produce audio different from the raw source because the duplicate inherits processing. Say whether you preserved the timeline mix or matched the raw recording; don't use the two claims interchangeably.

## Track state and playhead are per-active-timeline reads

- **Read `GetIsTrackEnabled` / `GetIsTrackLocked` only after `SetCurrentTimeline`.**
  An inactive timeline reports every track as disabled. A baseline built by
  walking `GetTimelineByIndex` without activating reports the whole project as
  disabled tracks, and the report reads like a real defect.
- **Mutate track state only on the active timeline too.** `SetTrackEnable` on an
  inactive timeline returns success and changes nothing. Prove it by toggling on
  the active timeline and reading back, never by trusting the return value.
- **Toggle once before reading on an already-enabled track.** If the state is
  already what you set, the readback cannot distinguish "applied" from "no-op";
  flip it away and back, or compare against a recorded baseline.
- **Restore the playhead the same way**: `SetCurrentTimecode` can return `True`
  and still read back the wrong frame. Wait ~1 s, set again, read again.

## Sanity-check the numbers before reporting them

- **Verify every timeline in a walk with one activating probe.** Set
  `SetCurrentTimeline(t)` then assert `GetCurrentTimeline().GetUniqueId() ==
  t.GetUniqueId()`; a mismatch means the read belongs to a different timeline.
- **Guard every count**: `GetTimelineCount()` returns `None` transiently right
  after a long render or a project switch. Use `p.GetTimelineCount() or 0` and
  skip `None` timelines — arithmetic on `None` aborts a whole cleanup loop.
- **Probe the native method on its owning object, with exact casing.** For example, test `'AppendToTimeline' in dir(media_pool)`, not the MCP action `append_to_timeline`; the action and the native method are different names, so a lookup with the wrong name gives a false negative. Avoid bare `hasattr` on Resolve proxies because it can accept nonexistent names.
- **Do not report a still frame as evidence about motion, or a silence map as
  evidence about speech.** Sample frames and silence thresholds are separate
  instruments; label what was actually measured.

## A long walk can hang the scripting API — pilot it and bound it

- **Pilot the walk before committing to it.** Activate and read a small number of
  timelines, time them, and extrapolate to the whole project. `SetCurrentTimeline`
  on a large Drive-backed project costs seconds per timeline, so a full-project
  read is a minutes-long foreground command.
- **Run long walks in a background process with a hard timeout**, and confirm the
  script is still alive by polling it, never by re-running it in the foreground.
- **Once the API stops answering, it stays stopped.** Every later scripting call
  hangs with no error, including from an unrelated process. Diagnose with a
  minimal independent probe (connect, read the project name, exit) before drawing
  any conclusion — if the probe hangs too, the bridge is gone, not your script.
- **Recover through the repo's authorised path, and check the library drive
  first.** Where the repo authorises it (agent-edite: `scripts/resolve_recover.py
  --project "<name>"`), run that rather than killing Resolve by hand; otherwise
  ask the user to quit and reopen. A hang on a Drive-backed library often means
  the drive itself stopped answering (any `ls` of it hangs too). The recover
  script starts Google Drive when the library path is missing; when the path is
  there but hangs, the user must restart Drive before anything else works. Probe the drive with `os.path.isdir` in a
  daemon thread joined with a timeout, writing the result to a file: `ls` and
  even `timeout N ls` block uninterruptibly on a stuck drive, and a Resolve
  stuck on it cannot be killed until the drive answers. Reopen only Resolve
  yourself; never quit a running Google Drive (the user does that). Killing
  your own hung script does not restore scripting.
- **Plan batches from a read-only inventory, not an activation walk.** Read what
  the plan needs (track items, Fusion Transform inputs) once without
  `SetCurrentTimeline`, save it to JSON, and compute the plan offline, so the
  only long Resolve session is the build itself.

## Long build batches: restart Resolve before it hangs

- **Measure private bytes, not the working set.** `Get-Process Resolve` ->
  `PrivateMemorySize64` is what grows per built timeline (DRT import, appended
  clips); `tasklist`'s Mem Usage under-reads it by several GB, so a threshold on
  it fires too late. Resolve hung near 13 GB private on a 16 GB machine.
- **Chunk and restart proactively.** Build 2-3 timelines per subprocess (with a
  timeout) from a runner that, between chunks, probes scripting and memory;
  above ~10 GB private it saves, calls `Quit()`, waits for the process to exit,
  and reopens via the repo's recover script. On an unanswered probe it recovers
  immediately: the user wants a stalled Resolve closed and reopened, not waited
  on.
- **Make every per-item step idempotent** (skip finished outputs, delete a
  leftover intermediate first) so a crash mid-item resumes cleanly, and run a
  final verify pass that also lists leftover intermediates.
- **Right after a relaunch, setters can misbehave once** (a `preserved_state`
  restore warning, `None` from `SetCurrentTimeline`): read state back instead of
  trusting return values.
- **Make the verify pass resumable too.** Resolve can close itself partway
  through a long verify (one DRT export per timeline); append one JSON row per
  checked timeline, skip rows already written, and drive it from a loop of
  recover -> verify `--limit 20` until nothing is unverified. Results kept only
  in memory are lost with the crash.

## Readback traps in the setters and getters

- **Verify the seek before exporting a boundary still.** Activate the target by ID, set the playhead, and read its timecode back before calling `ExportCurrentFrameAsStill` with a fresh absolute output path. If the seek or export misses, re-seek, wait ~1 s and retry up to four times; a stale seek can capture a valid image of the wrong frame. For a half-open record range, inspect `IN` and `OUT - 1`; open both images rather than using file size as evidence that the frames differ.
- **`Timeline.GetCurrentVideoItem()` can return a lower track's clip** (an
  avatar on V3 instead of the GIF on V2). To capture an overlay's Inspector
  values, select the item on the named track whose `[GetStart, GetEnd)` holds
  the playhead frame.
- **A freshly re-saved Inspector or subtitle preset may not be in `User.db`
  yet.** Resolve can keep it in memory; the file on disk still holds the old
  values. When the user has loaded the new preset onto a clip or track, read the
  values from that clip (`GetProperty`) or the track style from an exported DRT,
  not from `User.db`.
- **Mixed-rate `AppendToTimeline` needs a tolerant source end.** In a 24 fps
  timeline a 25/50 fps GIF or a 60 fps video range lands one record frame short
  or long, and `GetSourceEndFrame()` is inclusive for some clips. Try nearby
  source ends (GIF: `se+1`, `se`, `se+2`; video: ±1 source frame on start and
  end), keep the first placement whose record range equals the target, and
  delete each miss before the next try.

## `ProjectManager.GetCurrentDatabase()` returns a plain dict

It is a lookup map, not a database object: read keys with `.get()` and never
call `.GetDbName()` / `.GetDbUser()` / `.GetProjectCount()` on it — those raise
`AttributeError: 'dict' object has no attribute ...`. When a project must be
found by name, search the dict; do not assume an API surface from the name.

## Recon probes are still session mutations — disclose them

A "read-only" recon that creates a `DuplicateTimeline` to test a duplicate path,
or flips a track enable to prove a setter works, leaves the session changed even
after you restore it. Wrap recon in `preserved_state(resolve)`, read back the
restored values, and state in the handoff exactly which probes touched the
project. Never describe such a pass as untouched.

## Finish: record the pre-existing failures before your own changes

Run the test suite before touching anything and write down the counts; a
bundle-validator or manifest failure that predates the task is not yours to fix
and must not be reported as a regression. Do not commit an unrelated manifest
drift — if a refresh rewrites checksums you did not change, `git restore` it and
say so in the handoff.
