"""Central backup, readback, and verification helper for DaVinci Resolve timelines.

Reusable guard for scripts that mutate a Resolve timeline:
1. `wait_for_resolve`: waits at least 120s for Resolve's script server to answer.
2. `require_saved_project`: stops with clear instructions on `'Untitled Project'`.
3. `backup_timeline`: duplicates the target timeline before editing (and can also
   export a verified `.drp` via `backup_drp.export_verified`).
4. `snapshot_timeline` / `diff_snapshots`: reads back resolution, track counts,
   and clip placements (including `left_offset`, `right_offset`, `media_pool_item`,
   and `properties`) and reports read errors as unverified rather than passing.
5. `verified_timeline_edit`: context manager combining backup + before/after or
   expected-state readback verification on the original target timeline.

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
_SENTINEL = object()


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


def _read_call(
    obj: Any,
    method: str,
    *args,
    read_errors: list[dict[str, str]],
    location: str,
    required: bool = True,
    default=None,
):
    """Invoke a Resolve read method and record failures in `read_errors` instead of hiding them."""
    fn = getattr(obj, method, None)
    if not callable(fn):
        if required:
            read_errors.append({
                "location": location,
                "method": method,
                "error": f"missing method {method}",
            })
        return _SENTINEL if required else default
    try:
        return fn(*args)
    except Exception as exc:
        read_errors.append({
            "location": location,
            "method": method,
            "error": repr(exc),
        })
        return _SENTINEL if required else default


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

    read_errors: list[dict[str, str]] = []
    settings: dict[str, Any] = {}
    for key in SETTING_KEYS:
        val = _read_call(
            timeline,
            "GetSetting",
            key,
            read_errors=read_errors,
            location=f"settings.{key}",
            required=True,
        )
        if val is not _SENTINEL and val is not None:
            settings[key] = str(val)

    tracks: dict[str, list[dict[str, Any]]] = {}
    for ttype in TRACK_TYPES:
        raw_count = _read_call(
            timeline,
            "GetTrackCount",
            ttype,
            read_errors=read_errors,
            location=f"tracks.{ttype}",
            required=True,
        )
        count = 0 if raw_count is _SENTINEL or raw_count is None else int(raw_count)
        track_list: list[dict[str, Any]] = []
        for idx in range(1, count + 1):
            track_loc = f"{ttype}[{idx}]"
            raw_items = _read_call(
                timeline,
                "GetItemListInTrack",
                ttype,
                idx,
                read_errors=read_errors,
                location=track_loc,
                required=True,
            )
            if raw_items is _SENTINEL or raw_items is None:
                raw_items = []
            items: list[dict[str, Any]] = []
            for item_i, item in enumerate(raw_items):
                item_loc = f"{track_loc}.item[{item_i}]"
                mpi = _read_call(
                    item,
                    "GetMediaPoolItem",
                    read_errors=read_errors,
                    location=f"{item_loc}.media_pool_item",
                    required=False,
                    default=None,
                )
                mpi_name = None
                if mpi is not None:
                    got_mpi = _read_call(
                        mpi,
                        "GetName",
                        read_errors=read_errors,
                        location=f"{item_loc}.media_pool_item.name",
                        required=True,
                    )
                    mpi_name = None if got_mpi is _SENTINEL else got_mpi

                name_val = _read_call(item, "GetName", read_errors=read_errors, location=f"{item_loc}.name", required=True)
                start_val = _read_call(item, "GetStart", read_errors=read_errors, location=f"{item_loc}.start", required=True)
                end_val = _read_call(item, "GetEnd", read_errors=read_errors, location=f"{item_loc}.end", required=True)
                dur_val = _read_call(item, "GetDuration", read_errors=read_errors, location=f"{item_loc}.duration", required=True)
                lo_val = _read_call(item, "GetLeftOffset", read_errors=read_errors, location=f"{item_loc}.left_offset", required=False, default=None)
                ro_val = _read_call(item, "GetRightOffset", read_errors=read_errors, location=f"{item_loc}.right_offset", required=False, default=None)

                entry: dict[str, Any] = {
                    "name": "" if name_val is _SENTINEL else name_val,
                    "start": None if start_val is _SENTINEL else start_val,
                    "end": None if end_val is _SENTINEL else end_val,
                    "duration": None if dur_val is _SENTINEL else dur_val,
                    "left_offset": lo_val,
                    "right_offset": ro_val,
                    "media_pool_item": mpi_name,
                }
                if include_properties:
                    props: dict[str, Any] = {}
                    for pk in include_properties:
                        pv = _read_call(
                            item,
                            "GetProperty",
                            pk,
                            read_errors=read_errors,
                            location=f"{item_loc}.properties.{pk}",
                            required=False,
                            default=None,
                        )
                        if pv is not None:
                            props[pk] = pv
                    entry["properties"] = props
                items.append(entry)

            tname = _read_call(
                timeline,
                "GetTrackName",
                ttype,
                idx,
                read_errors=read_errors,
                location=f"{track_loc}.name",
                required=False,
                default="",
            )
            track_list.append({
                "index": idx,
                "name": "" if tname is _SENTINEL else tname,
                "items": items,
            })
        tracks[ttype] = track_list

    tl_name = _read_call(timeline, "GetName", read_errors=read_errors, location="timeline.name", required=True)
    tl_uid = _read_call(timeline, "GetUniqueId", read_errors=read_errors, location="timeline.unique_id", required=False, default=None)
    sf = _read_call(timeline, "GetStartFrame", read_errors=read_errors, location="timeline.start_frame", required=False, default=None)
    ef = _read_call(timeline, "GetEndFrame", read_errors=read_errors, location="timeline.end_frame", required=False, default=None)
    stc = _read_call(timeline, "GetStartTimecode", read_errors=read_errors, location="timeline.start_timecode", required=False, default=None)

    return {
        "name": "" if tl_name is _SENTINEL else tl_name,
        "unique_id": tl_uid,
        "start_frame": sf,
        "end_frame": ef,
        "start_timecode": stc,
        "settings": settings,
        "tracks": tracks,
        "read_errors": read_errors,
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


def _compare_frame_field(
    mismatches: list[dict[str, Any]],
    kind: str,
    location: str,
    ev: Any,
    av: Any,
    frame_tolerance: int,
) -> None:
    if ev is None or av is None:
        if ev != av:
            _add_mismatch(mismatches, kind, location, ev, av, f"{location}: expected {ev!r}, got {av!r}")
    elif abs(int(ev) - int(av)) > frame_tolerance:
        _add_mismatch(
            mismatches,
            kind,
            location,
            ev,
            av,
            f"{location}: expected {ev}, got {av} (tol={frame_tolerance})",
        )


def _values_match(a: Any, b: Any, float_tol: float = 1e-4) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(float(a) - float(b)) <= float_tol
    return a == b


def diff_snapshots(
    expected_or_before: dict[str, Any],
    after: dict[str, Any],
    *,
    expected_settings: dict[str, Any] | None = None,
    frame_tolerance: int = 0,
    ignore_name: bool = False,
    mode: str = "unchanged",
) -> dict[str, Any]:
    """Compare `after` against `expected_or_before` (and optional `expected_settings`).

    Any `read_errors` recorded in either snapshot makes `ok=False` and `status='unverified'`.
    """
    mismatches: list[dict[str, Any]] = []

    all_read_errors = []
    for side, snap in (("expected", expected_or_before), ("after", after)):
        for err in snap.get("read_errors") or []:
            all_read_errors.append({"side": side, **err})
            _add_mismatch(
                mismatches,
                "read_error",
                err.get("location", side),
                None,
                err.get("error"),
                f"Unverified read ({side} {err.get('location')}.{err.get('method')}): {err.get('error')}",
            )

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
                for field in ("start", "end", "duration", "left_offset", "right_offset"):
                    if field in ei or field in ai:
                        _compare_frame_field(
                            mismatches,
                            f"item_{field}",
                            f"{item_loc}.{field}",
                            ei.get(field),
                            ai.get(field),
                            frame_tolerance,
                        )
                if ei.get("media_pool_item") != ai.get("media_pool_item"):
                    _add_mismatch(
                        mismatches,
                        "item_media_pool_item",
                        f"{item_loc}.media_pool_item",
                        ei.get("media_pool_item"),
                        ai.get("media_pool_item"),
                        f"{item_loc}.media_pool_item: expected {ei.get('media_pool_item')!r}, got {ai.get('media_pool_item')!r}",
                    )
                ei_props = ei.get("properties") or {}
                ai_props = ai.get("properties") or {}
                for pk in sorted(set(ei_props) | set(ai_props)):
                    ev, av = ei_props.get(pk), ai_props.get(pk)
                    if not _values_match(ev, av):
                        _add_mismatch(
                            mismatches,
                            "item_property",
                            f"{item_loc}.properties.{pk}",
                            ev,
                            av,
                            f"{item_loc}.properties.{pk}: expected {ev!r}, got {av!r}",
                        )

    if all_read_errors:
        status = "unverified"
    elif mismatches:
        status = "mismatch"
    else:
        status = "ok"

    return {
        "ok": status == "ok",
        "status": status,
        "mode": mode,
        "mismatch_count": len(mismatches),
        "read_error_count": len(all_read_errors),
        "read_errors": all_read_errors,
        "mismatches": mismatches,
        "timeline": after.get("name"),
    }


def format_report(report: dict[str, Any]) -> str:
    """Format a `diff_snapshots` report as human-readable text."""
    status = report.get("status", "ok" if report["ok"] else "mismatch")
    if status == "ok":
        return f"OK ({report.get('mode', 'unchanged')}): timeline {report.get('timeline')!r} matches expected state (0 mismatches)."
    header = (
        f"UNVERIFIED ({report.get('read_error_count', 0)} read errors, {report['mismatch_count']} total)"
        if status == "unverified"
        else f"MISMATCH ({report['mismatch_count']})"
    )
    lines = [f"{header}: timeline {report.get('timeline')!r}:"]
    for m in report["mismatches"]:
        lines.append(f"  - [{m['kind']}] {m['message']}")
    return "\n".join(lines)


def _find_timeline_by_id_or_ref(project, tl, tl_uid: Any):
    if tl_uid:
        count = 0
        try:
            count = int(project.GetTimelineCount())
        except Exception:
            count = 0
        for i in range(1, count + 1):
            try:
                cand = project.GetTimelineByIndex(i)
                if cand and cand.GetUniqueId() == tl_uid:
                    return cand
            except Exception:
                continue
    return tl


@contextlib.contextmanager
def verified_timeline_edit(
    resolve,
    timeline=None,
    *,
    expected_snapshot: dict[str, Any] | None = None,
    expected_builder: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    expected_settings: dict[str, Any] | None = None,
    backup_name: str | None = None,
    drp_path: str | Path | None = None,
    include_properties: tuple[str, ...] = (),
    frame_tolerance: int = 0,
    raise_on_mismatch: bool = False,
):
    """Backup `timeline`, yield a state dict, then read back that same timeline and compare.

    Modes:
      - `expected`: compares `after` against `expected_snapshot`, `expected_builder(before)`,
        or `state['expected']` if set inside the `with` block.
      - `unchanged`: default when no expected state is supplied; verifies nothing changed.
    """
    pm, project = require_saved_project(resolve)
    tl = timeline or project.GetCurrentTimeline()
    if tl is None:
        raise RuntimeError("No active timeline in current project.")

    before = snapshot_timeline(tl, include_properties=include_properties)
    tl_uid = before.get("unique_id")
    backup_info = backup_timeline(
        project, tl, backup_name=backup_name, project_manager=pm, drp_path=drp_path
    )
    state: dict[str, Any] = {
        "project": project,
        "timeline": tl,
        "backup": backup_info,
        "before": before,
        "expected": expected_snapshot,
        "after": None,
        "report": None,
    }
    try:
        yield state
    except Exception as exc:
        raise RuntimeError(
            f"Edit failed on timeline {before.get('name')!r}; "
            f"rollback backup timeline is {backup_info['backup_timeline']!r}: {exc}"
        ) from exc

    target_tl = _find_timeline_by_id_or_ref(project, tl, tl_uid)
    after = snapshot_timeline(target_tl, include_properties=include_properties)

    if state["expected"] is not None:
        baseline = state["expected"]
        mode = "expected"
    elif expected_builder is not None:
        baseline = expected_builder(before)
        mode = "expected"
    else:
        baseline = before
        mode = "unchanged"

    report = diff_snapshots(
        baseline,
        after,
        expected_settings=expected_settings,
        frame_tolerance=frame_tolerance,
        mode=mode,
    )
    report["backup_timeline"] = backup_info["backup_timeline"]
    state["after"] = after
    state["report"] = report
    if raise_on_mismatch and not report["ok"]:
        raise RuntimeError(
            f"{format_report(report)}\nBackup timeline: {backup_info['backup_timeline']!r}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--wait-timeout", type=float, default=DEFAULT_WAIT_TIMEOUT)
    parser.add_argument("--snapshot", help="Write current timeline snapshot JSON to path")
    parser.add_argument("--backup", action="store_true", help="Duplicate current timeline")
    parser.add_argument("--backup-name", help="Explicit name for backup timeline")
    parser.add_argument("--drp-out", help="Optional .drp path when running --backup")
    parser.add_argument("--compare", help="Compare current timeline against baseline JSON")
    parser.add_argument("--mode", choices=("unchanged", "expected"), default="unchanged")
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
        report = diff_snapshots(baseline, current, frame_tolerance=args.frame_tolerance, mode=args.mode)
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
