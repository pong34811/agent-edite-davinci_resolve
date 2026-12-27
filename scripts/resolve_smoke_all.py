"""One live smoke test for vertical clips, backup/verify, silence tightening and Thai SRT.

Default is a dry run: prints the plan, touches nothing. `--run` writes to Resolve and
stops before any change unless the open project is exactly `MCP_SMOKE_TEST`.

    uv run --extra asr scripts/resolve_smoke_all.py --run --work <folder outside this repo>

Part 1 is `vertical_batch_smoke.py` (vertical clips + `timeline_verify.py`). Part 2
generates a clip with a silent gap, builds a timeline, tightens a copy of it with
`tighten_silence.py`, writes the SRT for the kept ranges with `thai_srt_pipeline.py`,
imports it on the copy's subtitle track and reads the cues back. No render, nothing
is deleted. The transcript is synthetic: speech recognition is not tested here.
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
for _p in (ROOT, ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import resolve_common  # noqa: E402
import thai_srt_pipeline as tsp  # noqa: E402
import tighten_silence as ts  # noqa: E402
import timeline_verify as tv  # noqa: E402
import vertical_batch_smoke as vs  # noqa: E402

FPS = 30
CLIP_SECONDS = 14
SILENCE = (4, 9)
SETTLE_S = 1.5
WORDS = (
    {"word": "สวัสดี", "start": 1.0, "end": 2.0, "seg": 0},
    {"word": "ครับ", "start": 11.0, "end": 12.0, "seg": 1},
)
SETTINGS = (
    ("useCustomSettings", "1"),
    ("timelineResolutionWidth", "1920"),
    ("timelineResolutionHeight", "1080"),
    ("timelineFrameRate", str(FPS)),
)


def generate_clip(path: Path) -> None:
    """Gray picture with a tone that is silent between `SILENCE` seconds."""
    tone = f"sine=frequency=440:duration={CLIP_SECONDS},volume=0:enable='between(t,{SILENCE[0]},{SILENCE[1]})'"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-n", "-f", "lavfi", "-i", f"color=c=gray:s=1920x1080:r={FPS}:d={CLIP_SECONDS}",
         "-f", "lavfi", "-i", tone, "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)],
        check=True,
    )


def _build_source_timeline(project, clip: Path, name: str):
    media_pool = project.GetMediaPool()
    imported = media_pool.ImportMedia([str(clip)])
    if not imported:
        raise RuntimeError(f"ImportMedia failed for {clip}")
    timeline = media_pool.CreateEmptyTimeline(name)
    if timeline is None:
        raise RuntimeError(f"CreateEmptyTimeline failed for {name!r}")
    for key, value in SETTINGS:
        if not timeline.SetSetting(key, value):
            raise RuntimeError(f"SetSetting({key!r}, {value!r}) returned False")
    project.SetCurrentTimeline(timeline)
    if not media_pool.AppendToTimeline([{"mediaPoolItem": imported[0]}]):
        raise RuntimeError("AppendToTimeline failed for the source clip")
    return timeline


def _check_subtitles(checks, project, variant_name: str, srt: Path, settle: float) -> None:
    variant = next(
        project.GetTimelineByIndex(i) for i in range(1, project.GetTimelineCount() + 1)
        if project.GetTimelineByIndex(i).GetName() == variant_name
    )
    project.SetCurrentTimeline(variant)
    time.sleep(settle)
    media_pool = project.GetMediaPool()
    imported = media_pool.ImportMedia([str(srt)])
    checks.add("subtitles", "SRT imported", True, bool(imported), bool(imported))
    if not imported:
        return
    if not variant.GetTrackCount("subtitle"):
        variant.AddTrack("subtitle")
        time.sleep(settle)
    # Bare payload: the only route recorded as working (thai-subtitles-resolve).
    media_pool.AppendToTimeline([{"mediaPoolItem": imported[0]}])
    time.sleep(settle)

    cues = list(tsp.caption_lint.parse_srt(srt.read_text(encoding="utf-8")))
    items = sorted(variant.GetItemListInTrack("subtitle", 1) or [], key=lambda i: i.GetStart())
    checks.add("subtitles", "cue count", len(cues), len(items), len(items) == len(cues))
    base = variant.GetStartFrame()
    for n, ((_index, start, _end, text), item) in enumerate(zip(cues, items), start=1):
        want = base + round(start * FPS)
        checks.add("subtitles", f"cue {n} text", text, item.GetName(), item.GetName() == text)
        checks.add("subtitles", f"cue {n} start frame", want, item.GetStart(), abs(item.GetStart() - want) <= 1)


def run_edit_smoke(
    resolve,
    folder: Path,
    run_id: str,
    *,
    clip_fn: Callable[[Path], None] = generate_clip,
    plan_fn: Callable[..., dict[str, Any]] = ts.plan_silence_cuts,
    settle: float = SETTLE_S,
) -> vs.Checks:
    """Silence tightening, then subtitles for the kept ranges on the tightened copy."""
    pm, project = vs.require_smoke_project(resolve)
    folder.mkdir(parents=True, exist_ok=True)
    clip = folder / f"{run_id}_silence.mp4"
    clip_fn(clip)
    checks = vs.Checks()

    try:
        plan = plan_fn(clip, words=[dict(w) for w in WORDS])
        checks.add("silence", "cut count", 1, plan["cut_count"], plan["cut_count"] == 1)
        removed = plan["removed_seconds"]
        checks.add("silence", "removed seconds", "4.0-5.0", removed, 4.0 <= removed <= 5.0)
        with resolve_common.preserved_state(resolve):
            name = f"smoke{run_id} silence"
            _build_source_timeline(project, clip, name)
            time.sleep(settle)
            result = ts.apply_plan_to_variant(
                resolve, plan, project_name=vs.PROJECT_NAME, source_timeline_name=name)
            issues = result["verification"]["issues"]
            checks.add("silence", "copy matches plan, original unchanged", [], issues, not issues)

            data = {"words": [{"w": w["word"], "s": w["start"], "e": w["end"], "seg": w["seg"]} for w in WORDS]}
            srt_text, report = tsp.build_thai_srt(data, keep_ranges={**plan, "keep": result["keep"]}, fps=FPS)
            srt = folder / f"{run_id}.draft.srt"
            srt.write_text(srt_text, encoding="utf-8")
            checks.add("subtitles", "lint and review", 0,
                       len(report["lint_problems"]) + report["review_count"],
                       not report["lint_problems"] and not report["review"])
            _check_subtitles(checks, project, result["variant_timeline"], srt, settle)
            saved = bool(pm.SaveProject())
            checks.add("project", "SaveProject", True, saved, saved)
    except Exception as exc:  # report it next to the other checks
        checks.add("silence/subtitles", "raised", "no error", repr(exc), False)
    return checks


def run_all(resolve, work: Path, run_id: str | None = None) -> int:
    vs.require_smoke_project(resolve)  # before any file or project change
    work = work.resolve()
    if work == ROOT or ROOT in work.parents:
        raise SystemExit(f"--work must be outside the repository: {work}")
    run_id = run_id or datetime.now().strftime("%m%d%H%M%S")
    checks: list[dict] = []
    try:
        checks += vs.run_smoke(resolve, work, run_id=run_id)
    except Exception as exc:
        checks.append({"case": "vertical", "check": "raised", "expected": "no error", "actual": repr(exc), "ok": False})
        print(f"FAIL | vertical | raised | {exc!r}", flush=True)
    folder = work / f"edit_smoke_{run_id}"
    checks += run_edit_smoke(resolve, folder, run_id)
    failed = sum(not c["ok"] for c in checks)
    report = folder / "report_all.json"
    report.write_text(
        json.dumps({"run_id": run_id, "checks": checks, "failed": failed}, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8")
    print(f"ALL: {len(checks) - failed} passed, {failed} failed. Report: {report}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", action="store_true", help="Write to the open MCP_SMOKE_TEST project")
    parser.add_argument("--work", type=Path, help="Folder outside the repo for clips, stills and reports")
    parser.add_argument("--wait-timeout", type=float, default=tv.DEFAULT_WAIT_TIMEOUT)
    args = parser.parse_args(argv)
    if not args.run:
        print(json.dumps({"mode": "dry-run", "project_required": vs.PROJECT_NAME,
                          "parts": ["vertical clips", "backup/verify", "silence tightening", "Thai SRT"]}, indent=2))
        return 0
    if args.work is None:
        parser.error("--run requires --work <folder outside this repository>")
    return run_all(tv.wait_for_resolve(timeout=args.wait_timeout), args.work)


if __name__ == "__main__":
    raise SystemExit(main())
