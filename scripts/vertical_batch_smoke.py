"""Live smoke test for `highlight/vertical_batch.py` and `timeline_verify.py`.

Default is a dry run: prints the cases, touches nothing. `--run` writes to Resolve and
stops before any change unless the open project is exactly `MCP_SMOKE_TEST`.

    uv run scripts/vertical_batch_smoke.py --run --work <folder outside this repo>

It generates its own clips with ffmpeg (with and without audio), builds the 9:16
timelines, prints expected vs actual per check, verifies framing from native stills
(no render), reruns the batch, and exercises the backup/verify helper. Nothing is
deleted: the test timelines and `_bak_` copies stay in the test project.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "scripts", ROOT / "scripts" / "highlight"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import resolve_common  # noqa: E402
import timeline_verify as tv  # noqa: E402
import vertical_batch as vb  # noqa: E402

PROJECT_NAME = "MCP_SMOKE_TEST"
CLIP_SECONDS = 20
START_S, END_S = 2.0, 18.0
STILL_AT_S = 5
SETTLE_S = 1.0
CENTRE_TOL_PX = 8
SIZE_TOL = 0.06
PROP_KEYS = ("ZoomX", "ZoomY", "Pan", "Tilt")

# key, width, height, fps, audio, focus_x, focus_y, red marker side (source px)
# `tall` is the only shape with a non-zero Tilt under crop-fill.
CASES: tuple[dict[str, Any], ...] = (
    {"key": "wide1080", "w": 1920, "h": 1080, "fps": 30, "audio": True, "fx": 0.25, "fy": 0.5, "marker": 120},
    {"key": "wide720_silent", "w": 1280, "h": 720, "fps": 60, "audio": False, "fx": 0.7, "fy": 0.5, "marker": 100},
    {"key": "tall", "w": 1080, "h": 2400, "fps": 30, "audio": True, "fx": 0.5, "fy": 0.56, "marker": 200},
)


class Checks(list):
    """One row per check: what was expected, what Resolve returned, pass or fail."""

    def add(self, case: str, check: str, expected: Any, actual: Any, ok: bool) -> None:
        row = {"case": case, "check": check, "expected": expected, "actual": actual, "ok": bool(ok)}
        self.append(row)
        print(f"{'PASS' if ok else 'FAIL'} | {case} | {check} | expected={expected} | actual={actual}", flush=True)


def require_smoke_project(resolve) -> tuple[Any, Any]:
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    name = project.GetName() if project else None
    if name != PROJECT_NAME:
        raise SystemExit(f"STOP: open project is {name!r}, not {PROJECT_NAME!r}. Nothing was changed.")
    return pm, project


def generate_clip(case: dict[str, Any], path: Path) -> None:
    side = case["marker"]
    x = round(case["fx"] * case["w"] - side / 2)
    y = round(case["fy"] * case["h"] - side / 2)
    video = (
        f"color=c=gray:s={case['w']}x{case['h']}:r={case['fps']}:d={CLIP_SECONDS},"
        f"drawbox=x={x}:y={y}:w={side}:h={side}:color=red:t=fill"
    )
    cmd = ["ffmpeg", "-v", "error", "-n", "-f", "lavfi", "-i", video]
    if case["audio"]:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={CLIP_SECONDS}", "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)]
    subprocess.run(cmd, check=True)


def find_marker(still: Path) -> dict[str, Any]:
    """Return the still size and the bounding box of its red pixels (read-only)."""
    size = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height", "-of", "csv=p=0", str(still)],
        check=True, capture_output=True, text=True,
    ).stdout.strip().split(",")
    w, h = int(size[0]), int(size[1])
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(still), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        check=True, capture_output=True,
    ).stdout
    xs: list[int] = []
    ys: list[int] = []
    for y in range(0, h, 2):
        row = raw[y * w * 3:(y + 1) * w * 3]
        for x, (r, g, b) in enumerate(zip(row[0::6], row[1::6], row[2::6])):
            if r > 170 and g < 80 and b < 80:
                xs.append(x * 2)
                ys.append(y)
    if not xs:
        return {"size": [w, h], "centre": None, "width": 0}
    return {
        "size": [w, h],
        "centre": [(min(xs) + max(xs)) / 2 + 1, (min(ys) + max(ys)) / 2 + 1],
        "width": max(xs) - min(xs) + 2,
    }


def expected_marker(case: dict[str, Any], layout: dict[str, Any]) -> tuple[list[float], float]:
    k, crop = layout["scale_x"], layout["crop"]
    centre = [(case["fx"] * case["w"] - crop["x"]) * k, (case["fy"] * case["h"] - crop["y"]) * k]
    return [round(v, 1) for v in centre], round(case["marker"] * k, 1)


def _timecode(frame: int, fps: int) -> str:
    seconds, frames = divmod(int(frame), fps)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}:{frames:02d}"


def _timelines(project) -> dict[str, Any]:
    found = (project.GetTimelineByIndex(i) for i in range(1, project.GetTimelineCount() + 1))
    return {tl.GetName(): tl for tl in found}


def build_inputs(folder: Path, run_id: str) -> tuple[list[dict], dict[str, dict]]:
    candidates, inventory = [], {}
    for order, case in enumerate(CASES, start=1):
        sid = case["key"]
        candidates.append({
            "id": sid, "order": order, "source_id": sid, "title_th": f"smoke{run_id} {sid}",
            "start_s": START_S, "end_s": END_S, "focus_x": case["fx"], "focus_y": case["fy"],
        })
        # No `has_audio` on purpose: the rerun must read "Audio Ch" from the Media Pool.
        inventory[sid] = {
            "source_id": sid, "file": str(folder / f"{run_id}_{sid}.mp4"),
            "width": case["w"], "height": case["h"], "fps": case["fps"],
        }
    return candidates, inventory


def check_timeline(checks: Checks, project, case: dict, entry: dict, tl) -> None:
    key = case["key"]
    status = entry["status"]
    checks.add(key, "create status", "applied", status if status == "applied" else f"{status} {entry.get('issues')}",
               status == "applied")
    for name, want in (("timelineResolutionWidth", 1080), ("timelineResolutionHeight", 1920),
                       ("timelineFrameRate", case["fps"])):
        got = tl.GetSetting(name)
        checks.add(key, name, want, got, _close(got, want, 0.001))

    items = tl.GetItemListInTrack("video", 1) or []
    checks.add(key, "V1 item count", 1, len(items), len(items) == 1)
    audio = tl.GetItemListInTrack("audio", 1) or []
    checks.add(key, "A1 item count", int(case["audio"]), len(audio), len(audio) == int(case["audio"]))
    mpi = vb._find_media_item(project.GetMediaPool(), entry["source_file"])
    channels = mpi.GetClipProperty("Audio Ch") if mpi is not None else None
    checks.add(key, "clip property Audio Ch", "> 0" if case["audio"] else "0", channels,
               str(channels).isdigit() and (int(channels) > 0) == case["audio"])
    if not items:
        return
    item = items[0]
    start, length = entry["start_frame"], entry["end_frame"] - entry["start_frame"]
    checks.add(key, "recordFrame (item start)", tl.GetStartFrame(), item.GetStart(), item.GetStart() == tl.GetStartFrame())
    checks.add(key, "duration (endFrame exclusive)", length, item.GetDuration(), item.GetDuration() == length)
    checks.add(key, "GetSourceStartFrame", start, item.GetSourceStartFrame(), item.GetSourceStartFrame() == start)
    end = item.GetSourceEndFrame()
    checks.add(key, "GetSourceEndFrame", f"{start + length} or {start + length - 1}", end,
               end in (start + length, start + length - 1))
    for prop, want in entry["layout"]["resolve_props"].items():
        got = item.GetProperty(prop)
        checks.add(key, prop, want, got, _close(got, want, vb.PROP_TOLERANCES[prop]))


def _close(got: Any, want: float, tol: float) -> bool:
    try:
        return abs(float(got) - float(want)) <= tol
    except (TypeError, ValueError):
        return False


def check_still(checks: Checks, project, case: dict, entry: dict, tl, folder: Path,
                marker_fn: Callable[[Path], dict], settle: float) -> None:
    key = case["key"]
    project.SetCurrentTimeline(tl)
    time.sleep(settle)
    tl.SetCurrentTimecode(_timecode(tl.GetStartFrame() + STILL_AT_S * case["fps"], case["fps"]))
    time.sleep(settle)
    still = folder / f"{key}.png"
    ok = bool(project.ExportCurrentFrameAsStill(str(still)))
    checks.add(key, "still exported", True, ok, ok)
    if not ok:
        return
    got = marker_fn(still)
    centre, width = expected_marker(case, entry["layout"])
    checks.add(key, "still size", [1080, 1920], got["size"], got["size"] == [1080, 1920])
    near = got["centre"] is not None and all(abs(a - b) <= CENTRE_TOL_PX for a, b in zip(got["centre"], centre))
    checks.add(key, "marker centre in still (Pan/Tilt)", centre, got["centre"], near)
    checks.add(key, "marker width in still (Zoom)", width, got["width"], _close(got["width"], width, width * SIZE_TOL))


def check_verify_helper(checks: Checks, resolve, project, tl, settle: float) -> None:
    """Backup + verify must pass when nothing changes and fail when framing changes."""
    project.SetCurrentTimeline(tl)
    with tv.verified_timeline_edit(resolve, tl, include_properties=PROP_KEYS) as state:
        pass
    backup = state["backup"]["backup_timeline"]
    report = state["report"]
    checks.add("verify", "unchanged timeline", "ok", report["status"] if report["ok"] else tv.format_report(report),
               report["ok"])
    copy = _timelines(project).get(backup)
    checks.add("verify", "backup timeline exists", backup, copy.GetName() if copy else None, copy is not None)
    if copy is not None:
        project.SetCurrentTimeline(copy)  # inactive timelines report scaled Pan/Tilt
        time.sleep(settle)
        same = tv.diff_snapshots(state["before"], tv.snapshot_timeline(copy, include_properties=PROP_KEYS),
                                 ignore_name=True)
        checks.add("verify", "backup matches original", "ok", same["status"] if same["ok"] else tv.format_report(same),
                   same["ok"])
        project.SetCurrentTimeline(tl)
        time.sleep(settle)

    item = tl.GetItemListInTrack("video", 1)[0]
    pan = float(item.GetProperty("Pan"))
    try:
        with tv.verified_timeline_edit(resolve, tl, include_properties=PROP_KEYS,
                                       backup_name=f"{backup}_neg") as state:
            item.SetProperty("Pan", pan + 10.0)
        status = state["report"]["status"]
        checks.add("verify", "detects changed Pan", "mismatch", status, status == "mismatch")
    finally:
        item.SetProperty("Pan", pan)
        got = item.GetProperty("Pan")
        checks.add("verify", "Pan restored", pan, got, _close(got, pan, vb.PROP_TOLERANCES["Pan"]))


def run_smoke(
    resolve,
    work: Path,
    *,
    run_id: str | None = None,
    clip_fn: Callable[[dict, Path], None] = generate_clip,
    marker_fn: Callable[[Path], dict] = find_marker,
    settle: float = SETTLE_S,
) -> Checks:
    pm, project = require_smoke_project(resolve)  # before any file or project change
    work = work.resolve()
    if work == ROOT or ROOT in work.parents:
        raise SystemExit(f"--work must be outside the repository: {work}")
    run_id = run_id or datetime.now().strftime("%m%d%H%M%S")
    folder = work / f"vertical_smoke_{run_id}"
    folder.mkdir(parents=True, exist_ok=False)

    candidates, inventory = build_inputs(folder, run_id)
    for case in CASES:
        clip_fn(case, Path(inventory[case["key"]]["file"]))

    checks = Checks()

    def guarded(name: str, fn: Callable[[], None]) -> None:
        try:
            fn()
        except Exception as exc:  # keep going so one failure does not hide the rest
            checks.add(name, "raised", "no error", repr(exc), False)

    def batch() -> dict:
        require_smoke_project(resolve)
        plan = vb.plan_vertical_batch(candidates, inventory=inventory)
        return vb._apply_plan_to_resolve(plan, expected_project=PROJECT_NAME, resolve=resolve)

    with resolve_common.preserved_state(resolve):
        resolve.OpenPage("edit")
        first = batch()
        entries = {e["candidate_id"]: e for e in first["planned"]}
        timelines = _timelines(project)
        for case in CASES:
            entry = entries[case["key"]]
            tl = timelines.get(entry["name"])
            if tl is None:
                checks.add(case["key"], "timeline created", entry["name"],
                           f"{entry['status']} {entry.get('issues')}", False)
                continue

            def one(case=case, entry=entry, tl=tl) -> None:
                project.SetCurrentTimeline(tl)
                time.sleep(settle)
                check_timeline(checks, project, case, entry, tl)
                check_still(checks, project, case, entry, tl, folder, marker_fn, settle)

            guarded(case["key"], one)

        def rerun() -> None:
            for entry in batch()["planned"]:
                status = entry["status"]
                checks.add(entry["candidate_id"], "rerun status", "already_complete",
                           status if status == "already_complete" else f"{status} {entry.get('issues')}",
                           status == "already_complete")

        guarded("rerun", rerun)

        first_tl = timelines.get(entries[CASES[0]["key"]]["name"])
        if first_tl is not None:
            guarded("verify", lambda: check_verify_helper(checks, resolve, project, first_tl, settle))
        saved = bool(pm.SaveProject())
        checks.add("project", "SaveProject", True, saved, saved)

    report = {"run_id": run_id, "project": PROJECT_NAME, "checks": list(checks),
              "failed": sum(not c["ok"] for c in checks)}
    (folder / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"{len(checks) - report['failed']} passed, {report['failed']} failed. Report: {folder / 'report.json'}")
    return checks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", action="store_true", help="Write to the open MCP_SMOKE_TEST project")
    parser.add_argument("--work", type=Path, help="Folder outside the repo for clips, stills and report")
    parser.add_argument("--wait-timeout", type=float, default=tv.DEFAULT_WAIT_TIMEOUT)
    args = parser.parse_args(argv)
    if not args.run:
        print(json.dumps({"mode": "dry-run", "project_required": PROJECT_NAME, "cases": CASES}, indent=2))
        return 0
    if args.work is None:
        parser.error("--run requires --work <folder outside this repository>")
    checks = run_smoke(tv.wait_for_resolve(timeout=args.wait_timeout), args.work)
    return 1 if any(not c["ok"] for c in checks) else 0


if __name__ == "__main__":
    raise SystemExit(main())
