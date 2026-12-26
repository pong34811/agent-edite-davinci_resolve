"""Central backup, readback, and verification helper for DaVinci Resolve timelines.

Reusable guard for scripts that mutate a Resolve timeline:
1. `wait_for_resolve`: waits at least 120s for Resolve's script server to answer.
2. `require_saved_project`: stops with clear instructions on `'Untitled Project'`.
3. `backup_timeline`: duplicates the target timeline before editing (and can also
   export a verified `.drp` via `backup_drp.export_verified`).
4. `snapshot_timeline` / `diff_snapshots`: reads back resolution, track counts,
   and clip placements after editing and reports every mismatch.
5. `verified_timeline_edit`: context manager combining backup + before/after
   readback verification.

Usage:
    uv run scripts/timeline_verify.py --snapshot before.json
    uv run scripts/timeline_verify.py --backup
    uv run scripts/timeline_verify.py --compare before.json --json
"""
from __future__ import annotations

import argparse
import contextlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import backup_drp  # noqa: E402
import resolve_common  # noqa: E402

DEFAULT_WAIT_TIMEOUT = 120.0
DEFAULT_POLL_INTERVAL = 3.0
UNTITLED_PROJECT_NAME = "Untitled Project"
TRACK_TYPES = ("video", "audio", "subtitle")
SETTING_KEYS = (
    "timelineResolutionWidth",
    "timelineResolutionHeight",
    "timelineFrameRate",
)


def wait_for_resolve(
    timeout: float = DEFAULT_WAIT_TIMEOUT,
    poll_interval: float = DEFAULT_POLL_INTERVAL,
    connector: Callable[[], Any] | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
    monotonic_fn: Callable[[], float] = time.monotonic,
):
    """Poll `connect_resolve()` until Resolve answers or `timeout` seconds elapse.

    Default timeout is 120s because DaVinci Resolve Studio on Windows can take
    ~55-90s after launch before its Fusion script server responds.
    """
    if timeout < 0:
        raise ValueError("timeout must be >= 0")
    connect = connector or resolve_common.connect_resolve
    deadline = monotonic_fn() + timeout
    while True:
        resolve = connect()
        if resolve is not None:
            return resolve
        remaining = deadline - monotonic_fn()
        if remaining <= 0:
            raise RuntimeError(
                f"Cannot connect to DaVinci Resolve within {timeout:.0f}s. "
                "Verify Resolve Studio is open, wait for startup to finish, and "
                "confirm Preferences > System > General > External scripting using = Local."
            )
        sleep_fn(min(poll_interval, remaining))


def require_saved_project(resolve) -> tuple[Any, Any]:
    """Return `(project_manager, project)` or stop with instructions on Untitled Project.

    Never closes or switches away from an open project automatically.
    """
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject() if pm else None
    if project is None:
        raise RuntimeError(
            "No project is open in DaVinci Resolve. "
            "Open or create a named project in Resolve before running this script."
        )
    name = project.GetName()
    if name == UNTITLED_PROJECT_NAME:
        listed = []
        try:
            listed = list(pm.GetProjectListInCurrentFolder() or [])
        except Exception:
            listed = []
        if UNTITLED_PROJECT_NAME not in listed:
            raise RuntimeError(
                "DaVinci Resolve is currently on the never-saved default 'Untitled Project'. "
                "SaveProject and automated project switching fail headlessly on it. "
                "Fix: in Resolve's UI, close any startup/Project Manager dialog, create or "
                "open a named project (e.g. 'MCP_SMOKE_TEST'), and re-run."
            )
    return pm, project


def _safe_call(obj: Any, method: str, *args, default=None):
    fn = getattr(obj, method, None)
    if not callable(fn):
        return default
    try:
        return fn(*args)
    except Exception:
        return default


def backup_timeline(
    project,
    timeline=None,
    backup_name: str | None = None,
    *,
    project_manager=None,
    drp_path: str | Path | None = None,
    restore_active: bool = True,
) -> dict[str, Any]:
    """Duplicate `timeline` before editing (and optionally export a verified `.drp`)."""
    tl = timeline or project.GetCurrentTimeline()
    if tl is None:
        raise RuntimeError("No active timeline to back up.")
    orig_name = tl.GetName()
    if not backup_name:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{orig_name}_bak_{stamp}"

    dup = tl.DuplicateTimeline(backup_name)
    if not dup:
        raise RuntimeError(f"DuplicateTimeline failed for {orig_name!r} -> {backup_name!r}")

    if restore_active:
        project.SetCurrentTimeline(tl)

    result: dict[str, Any] = {
        "original_timeline": orig_name,
        "backup_timeline": dup.GetName() if hasattr(dup, "GetName") else backup_name,
        "drp_path": None,
        "drp_bytes": None,
    }
    if drp_path is not None:
        if project_manager is None:
            raise RuntimeError("project_manager is required when drp_path is provided.")
        size = backup_drp.export_verified(project_manager, project, drp_path)
        result["drp_path"] = str(Path(drp_path).resolve())
        result["drp_bytes"] = size
    return result


def snapshot_timeline(timeline, *, include_properties: tuple[str, ...] = ()) -> dict[str, Any]:
    """Capture a read-only, JSON-serializable snapshot of `timeline`."""
    if timeline is None:
        raise RuntimeError("No timeline provided to snapshot.")

    settings: dict[str, Any] = {}
    for key in SETTING_KEYS:
        val = _safe_call(timeline, "GetSetting", key)
        if val is not None:
            settings[key] = str(val)

    tracks: dict[str, list[dict[str, Any]]] = {}
    for ttype in TRACK_TYPES:
        count = int(_safe_call(timeline, "GetTrackCount", ttype, default=0) or 0)
        track_list: list[dict[str, Any]] = []
        for idx in range(1, count + 1):
            raw_items = _safe_call(timeline, "GetItemListInTrack", ttype, idx, default=[]) or []
            items: list[dict[str, Any]] = []
            for item in raw_items:
                mpi = _safe_call(item, "GetMediaPoolItem")
                entry: dict[str, Any] = {
                    "name": _safe_call(item, "GetName", default=""),
                    "start": _safe_call(item, "GetStart"),
                    "end": _safe_call(item, "GetEnd"),
                    "duration": _safe_call(item, "GetDuration"),
                    "left_offset": _safe_call(item, "GetLeftOffset"),
                    "right_offset": _safe_call(item, "GetRightOffset"),
                    "media_pool_item": _safe_call(mpi, "GetName") if mpi else None,
                }
                if include_properties:
                    props: dict[str, Any] = {}
                    for pk in include_properties:
                        pv = _safe_call(item, "GetProperty", pk)
                        if pv is not None:
                            props[pk] = pv
                    entry["properties"] = props
                items.append(entry)
            track_list.append({
                "index": idx,
                "name": _safe_call(timeline, "GetTrackName", ttype, idx, default=""),
                "items": items,
            })
        tracks[ttype] = track_list

    return {
        "name": _safe_call(timeline, "GetName", default=""),
        "unique_id": _safe_call(timeline, "GetUniqueId"),
        "start_frame": _safe_call(timeline, "GetStartFrame"),
        "end_frame": _safe_call(timeline, "GetEndFrame"),
        "start_timecode": _safe_call(timeline, "GetStartTimecode"),
        "settings": settings,
        "tracks": tracks,
    }


def _add_mismatch(
    mismatches: list[dict[str, Any]],
    kind: str,
    location: str,
    expected: Any,
    actual: Any,
    message: str,
) -> None:
    mismatches.append({
        "kind": kind,
        "location": location,
        "expected": expected,
        "actual": actual,
        "message": message,
    })


def diff_snapshots(
    expected_or_before: dict[str, Any],
    after: dict[str, Any],
    *,
    expected_settings: dict[str, Any] | None = None,
    frame_tolerance: int = 0,
    ignore_name: bool = False,
) -> dict[str, Any]:
    """Compare `after` against `expected_or_before` (and optional `expected_settings`).

    Returns a structured verification report with `ok` and `mismatches`.
    """
    mismatches: list[dict[str, Any]] = []

    if not ignore_name and expected_or_before.get("name") != after.get("name"):
        _add_mismatch(
            mismatches,
            "timeline_name",
            "timeline.name",
            expected_or_before.get("name"),
            after.get("name"),
            f"Timeline name changed: {expected_or_before.get('name')!r} != {after.get('name')!r}",
        )

    target_settings = dict(expected_or_before.get("settings") or {})
    if expected_settings:
        target_settings.update({k: str(v) for k, v in expected_settings.items()})
    after_settings = after.get("settings") or {}
    for key, exp_val in target_settings.items():
        act_val = after_settings.get(key)
        if str(exp_val) != str(act_val):
            _add_mismatch(
                mismatches,
                "setting",
                f"settings.{key}",
                str(exp_val),
                act_val,
                f"Setting {key}: expected {exp_val!r}, got {act_val!r}",
            )

    exp_tracks_by_type = expected_or_before.get("tracks") or {}
    act_tracks_by_type = after.get("tracks") or {}
    for ttype in TRACK_TYPES:
        exp_tracks = exp_tracks_by_type.get(ttype) or []
        act_tracks = act_tracks_by_type.get(ttype) or []
        if len(exp_tracks) != len(act_tracks):
            _add_mismatch(
                mismatches,
                "track_count",
                f"tracks.{ttype}",
                len(exp_tracks),
                len(act_tracks),
                f"{ttype} track count: expected {len(exp_tracks)}, got {len(act_tracks)}",
            )
        for idx in range(min(len(exp_tracks), len(act_tracks))):
            exp_items = exp_tracks[idx].get("items") or []
            act_items = act_tracks[idx].get("items") or []
            track_loc = f"{ttype}[{idx + 1}]"
            if len(exp_items) != len(act_items):
                _add_mismatch(
                    mismatches,
                    "item_count",
                    track_loc,
                    len(exp_items),
                    len(act_items),
                    f"{track_loc} item count: expected {len(exp_items)}, got {len(act_items)}",
                )
            for item_i in range(min(len(exp_items), len(act_items))):
                ei = exp_items[item_i]
                ai = act_items[item_i]
                item_loc = f"{track_loc}.item[{item_i}]"
                if ei.get("name") != ai.get("name"):
                    _add_mismatch(
                        mismatches,
                        "item_name",
                        f"{item_loc}.name",
                        ei.get("name"),
                        ai.get("name"),
                        f"{item_loc} name: expected {ei.get('name')!r}, got {ai.get('name')!r}",
                    )
                for field in ("start", "end", "duration"):
                    ev, av = ei.get(field), ai.get(field)
                    if ev is None or av is None:
                        if ev != av:
                            _add_mismatch(
                                mismatches,
                                f"item_{field}",
                                f"{item_loc}.{field}",
                                ev,
                                av,
                                f"{item_loc}.{field}: expected {ev!r}, got {av!r}",
                            )
                    elif abs(int(ev) - int(av)) > frame_tolerance:
                        _add_mismatch(
                            mismatches,
                            f"item_{field}",
                            f"{item_loc}.{field}",
                            ev,
                            av,
                            f"{item_loc}.{field}: expected {ev}, got {av} (tol={frame_tolerance})",
                        )

    return {
        "ok": len(mismatches) == 0,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "timeline": after.get("name"),
    }


def format_report(report: dict[str, Any]) -> str:
    """Format a `diff_snapshots` report as human-readable text."""
    if report["ok"]:
        return f"OK: timeline {report.get('timeline')!r} matches expected state (0 mismatches)."
    lines = [
        f"MISMATCH ({report['mismatch_count']}): timeline {report.get('timeline')!r} differs:"
    ]
    for m in report["mismatches"]:
        lines.append(f"  - [{m['kind']}] {m['message']}")
    return "\n".join(lines)


@contextlib.contextmanager
def verified_timeline_edit(
    resolve,
    timeline=None,
    *,
    expected_settings: dict[str, Any] | None = None,
    backup_name: str | None = None,
    drp_path: str | Path | None = None,
    frame_tolerance: int = 0,
    raise_on_mismatch: bool = False,
):
    """Backup the current timeline, yield a state dict, then read back and compare."""
    pm, project = require_saved_project(resolve)
    tl = timeline or project.GetCurrentTimeline()
    if tl is None:
        raise RuntimeError("No active timeline in current project.")

    before = snapshot_timeline(tl)
    backup_info = backup_timeline(
        project, tl, backup_name=backup_name, project_manager=pm, drp_path=drp_path
    )
    state: dict[str, Any] = {
        "project": project,
        "timeline": tl,
        "backup": backup_info,
        "before": before,
        "after": None,
        "report": None,
    }
    yield state

    after = snapshot_timeline(project.GetCurrentTimeline() or tl)
    report = diff_snapshots(
        before,
        after,
        expected_settings=expected_settings,
        frame_tolerance=frame_tolerance,
    )
    state["after"] = after
    state["report"] = report
    if raise_on_mismatch and not report["ok"]:
        raise RuntimeError(format_report(report))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--wait-timeout", type=float, default=DEFAULT_WAIT_TIMEOUT)
    parser.add_argument("--snapshot", help="Write current timeline snapshot JSON to path")
    parser.add_argument("--backup", action="store_true", help="Duplicate current timeline")
    parser.add_argument("--backup-name", help="Explicit name for backup timeline")
    parser.add_argument("--drp-out", help="Optional .drp path when running --backup")
    parser.add_argument("--compare", help="Compare current timeline against baseline JSON")
    parser.add_argument("--frame-tolerance", type=int, default=0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    resolve = wait_for_resolve(timeout=args.wait_timeout)
    pm, project = require_saved_project(resolve)
    tl = project.GetCurrentTimeline()
    if tl is None:
        raise SystemExit("No active timeline in current project.")

    out: dict[str, Any] = {"project": project.GetName(), "timeline": tl.GetName()}
    exit_code = 0

    if args.backup:
        out["backup"] = backup_timeline(
            project, tl, backup_name=args.backup_name, project_manager=pm, drp_path=args.drp_out
        )
    if args.snapshot:
        snap = snapshot_timeline(tl)
        Path(args.snapshot).write_text(json.dumps(snap, indent=2, ensure_ascii=False), encoding="utf-8")
        out["snapshot_path"] = args.snapshot
    if args.compare:
        baseline = json.loads(Path(args.compare).read_text(encoding="utf-8"))
        current = snapshot_timeline(tl)
        report = diff_snapshots(baseline, current, frame_tolerance=args.frame_tolerance)
        out["report"] = report
        if not report["ok"]:
            exit_code = 1

    if args.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif "report" in out:
        print(format_report(out["report"]))
    else:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
