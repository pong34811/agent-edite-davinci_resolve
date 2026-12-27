"""Plan and (optionally) build 9:16 vertical timelines from highlight candidates.

Extends `scripts/highlight/` (reuses `windows.snap_to_sentence`, `fulltext.sentences.json`,
`plan_p2_focus.py` `union_box` output, `p2_9x16_build.RASTER` setting order, and
`scripts/resolve_common.py`) without duplicating the highlight detection pipeline.

Default mode is **dry-run** (offline, never connects to DaVinci Resolve). Every clip is
validated before planning:
  - duration between 15.0 and 60.0 seconds
  - cuts do not land mid-sentence when transcript sentences exist
  - uniform scaling (no image stretching; aspect ratio preserved in 1080x1920)
  - focus framing from `--focus-plan` (`plan_p2_focus.py` `union_box` or `focus_x`/`focus_y`);
    falls back to centre crop with `framing_status="needs_framing_review"` when missing
  - timeline name formatted as `<ชื่อคลิป>_<ลำดับ>_9x16`
  - idempotent: separates complete existing timelines from incomplete/partial ones without
    deleting anything

`--apply` requires `--project <name>` and stops immediately if the open Resolve project
does not match. Accepts an optional `backup_hook` callable to plug in the shared
backup/verify helper once available.

The `--apply` writer path was live-tested on Resolve Studio 21.2.0.6 (`vertical_batch_smoke.py`,
generated clips only).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
import time
from typing import Any, Callable

TARGET_W = 1080
TARGET_H = 1920
MIN_DURATION_S = 15.0
MAX_DURATION_S = 60.0
SENTENCE_EPS_S = 0.05
STRETCH_TOL = 1e-3
NAME_LIMIT = 60
ACTIVATE_DELAY_S = 0.5
_BAD_CHARS = re.compile(r'[\\/:*?"<>|]')

# Order matches scripts/p2_9x16_build.py:RASTER: enable useCustomSettings first.
RASTER_SETTINGS: tuple[tuple[str, str], ...] = (
    ("useCustomSettings", "1"),
    ("timelineResolutionWidth", str(TARGET_W)),
    ("timelineResolutionHeight", str(TARGET_H)),
    ("timelineOutputResMatchTimelineRes", "1"),
    ("timelineOutputResolutionWidth", str(TARGET_W)),
    ("timelineOutputResolutionHeight", str(TARGET_H)),
    ("timelinePixelAspectRatio", "square"),
    ("timelineInputResMismatchBehavior", "scaleToFit"),
    ("timelineOutputResMismatchBehavior", "scaleToFit"),
)

_HERE = pathlib.Path(__file__).resolve().parent
_SCRIPTS_DIR = _HERE.parent
_REPO_ROOT = _SCRIPTS_DIR.parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from windows import snap_to_sentence  # noqa: E402


def _norm_path(path: str | pathlib.Path | None) -> str:
    if not path:
        return ""
    return os.path.normcase(os.path.normpath(str(path)))


def format_vertical_name(title: str, order: int, limit: int = NAME_LIMIT) -> str:
    """Format `<ชื่อคลิป>_<ลำดับ>_9x16`, truncating only the title if over `limit`."""
    seq = f"{order:02d}"
    suffix = f"_{seq}_9x16"
    clean_title = re.sub(_BAD_CHARS, " ", (title or "").strip())
    clean_title = re.sub(r"\s+", " ", clean_title).strip() or "clip"
    max_title = limit - len(suffix)
    if max_title <= 0:
        raise ValueError(f"timeline suffix {suffix!r} exceeds limit {limit}")
    if len(clean_title) > max_title:
        clean_title = clean_title[:max_title].rstrip(" _-")
    return f"{clean_title}{suffix}"


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _resolve_focus_point(
    candidate: dict[str, Any],
    focus_map: dict[str, tuple[float, float]] | None,
) -> tuple[float, float, str, str]:
    """Return (focus_x, focus_y, framing_status, focus_source)."""
    if "focus_x" in candidate and "focus_y" in candidate:
        return (
            _clamp(float(candidate["focus_x"]), 0.0, 1.0),
            _clamp(float(candidate["focus_y"]), 0.0, 1.0),
            "focused",
            "candidate",
        )
    if focus_map:
        for key in (
            str(candidate.get("id", "")),
            str(candidate.get("source_id", "")),
            str(candidate.get("title_th", "")),
            str(candidate.get("title", "")),
        ):
            if key and key in focus_map:
                fx, fy = focus_map[key]
                return _clamp(fx, 0.0, 1.0), _clamp(fy, 0.0, 1.0), "focused", f"focus_plan:{key}"
    return 0.5, 0.5, "needs_framing_review", "default_center"


def load_focus_plan(path: pathlib.Path | None) -> dict[str, tuple[float, float]]:
    """Load focus points from either `scripts/plan_p2_focus.py` JSON or a simple dict.

    Supports:
      - `plan_p2_focus.py`: `{"targets": [{"name": ..., "union_box": [x0, y0, x1, y1]}]}`
      - simple dict: `{"<key>": {"focus_x": 0.25, "focus_y": 0.72}}` or `{"<key>": [x, y]}`
    """
    if path is None or not path.exists():
        return {}
    data = _load_json(path)
    out: dict[str, tuple[float, float]] = {}
    if isinstance(data, dict) and isinstance(data.get("targets"), list):
        for entry in data["targets"]:
            box = entry.get("union_box")
            if not box or len(box) != 4:
                continue
            cx = (float(box[0]) + float(box[2])) / 2.0
            cy = (float(box[1]) + float(box[3])) / 2.0
            for key in (entry.get("candidate_id"), entry.get("source_id"), entry.get("name")):
                if key:
                    out[str(key)] = (_clamp(cx, 0.0, 1.0), _clamp(cy, 0.0, 1.0))
        return out
    if isinstance(data, dict):
        for key, val in data.items():
            if isinstance(val, dict) and "focus_x" in val and "focus_y" in val:
                out[str(key)] = (float(val["focus_x"]), float(val["focus_y"]))
            elif isinstance(val, dict) and isinstance(val.get("union_box"), list) and len(val["union_box"]) == 4:
                b = val["union_box"]
                out[str(key)] = ((float(b[0]) + float(b[2])) / 2.0, (float(b[1]) + float(b[3])) / 2.0)
            elif isinstance(val, list) and len(val) == 2:
                out[str(key)] = (float(val[0]), float(val[1]))
    return out


def compute_layout(
    src_w: int,
    src_h: int,
    target_w: int = TARGET_W,
    target_h: int = TARGET_H,
    mode: str = "crop-fill",
    scale_x: float | None = None,
    scale_y: float | None = None,
    focus_x: float = 0.5,
    focus_y: float = 0.5,
) -> dict[str, Any]:
    """Compute an aspect-preserving vertical layout centred on (focus_x, focus_y)."""
    if src_w <= 0 or src_h <= 0:
        raise ValueError(f"invalid source size: {src_w}x{src_h}")
    if target_w <= 0 or target_h <= 0:
        raise ValueError(f"invalid target size: {target_w}x{target_h}")
    if mode not in ("crop-fill", "fit-pad"):
        raise ValueError(f"unsupported layout mode: {mode}")

    if (scale_x is None) != (scale_y is None):
        raise ValueError("scale_x and scale_y must both be provided when overriding scale")

    if scale_x is not None and scale_y is not None:
        if scale_x <= 0 or scale_y <= 0:
            raise ValueError(f"invalid scale: ({scale_x}, {scale_y})")
        sx, sy = float(scale_x), float(scale_y)
    else:
        k = (
            max(target_w / src_w, target_h / src_h)
            if mode == "crop-fill"
            else min(target_w / src_w, target_h / src_h)
        )
        sx = sy = k

    rel_diff = abs(sx - sy) / max(sx, sy)
    if rel_diff > STRETCH_TOL:
        raise ValueError(
            f"image would be stretched (scale_x={sx:.4f}, scale_y={sy:.4f}, diff={rel_diff:.2%})"
        )

    fx = _clamp(float(focus_x), 0.0, 1.0)
    fy = _clamp(float(focus_y), 0.0, 1.0)

    if mode == "crop-fill":
        crop_w = min(src_w, target_w / sx)
        crop_h = min(src_h, target_h / sy)
        crop_x = _clamp(fx * src_w - crop_w / 2.0, 0.0, max(0.0, src_w - crop_w))
        crop_y = _clamp(fy * src_h - crop_h / 2.0, 0.0, max(0.0, src_h - crop_h))
        # Calibrated Resolve 21.1.0.17 transform model (scripts/fix_vtuber2d_9x16.py:place
        # and scripts/p2_9x16_layout.py): with timelineInputResMismatchBehavior=scaleToFit,
        # S0 = min(target_w/src_w, target_h/src_h), Pan is 1 canvas px/unit (+right), and
        # Tilt is TILT_PX = (src_h * S0) / target_h canvas px/unit (+up).
        s0 = min(target_w / src_w, target_h / src_h)
        tilt_px = (src_h * s0) / target_h
        zoom = sx / s0
        sx_centre = crop_x + crop_w / 2.0
        sy_centre = crop_y + crop_h / 2.0
        pan = (target_w / 2.0) - (target_w / 2.0 + (sx_centre - src_w / 2.0) * sx)
        tilt = ((target_h / 2.0 + (sy_centre - src_h / 2.0) * sy) - (target_h / 2.0)) / tilt_px
    else:
        crop_w, crop_h, crop_x, crop_y = float(src_w), float(src_h), 0.0, 0.0
        zoom, pan, tilt = 1.0, 0.0, 0.0

    return {
        "mode": mode,
        "source_width": src_w,
        "source_height": src_h,
        "target_width": target_w,
        "target_height": target_h,
        "scale_x": round(sx, 6),
        "scale_y": round(sy, 6),
        "stretch_ratio": round(sx / sy, 6),
        "focus": {"x": round(fx, 4), "y": round(fy, 4)},
        "crop": {
            "x": round(crop_x, 2),
            "y": round(crop_y, 2),
            "width": round(crop_w, 2),
            "height": round(crop_h, 2),
        },
        "resolve_props": {
            "ZoomX": round(zoom, 6),
            "ZoomY": round(zoom, 6),
            "Pan": round(pan, 2),
            "Tilt": round(tilt, 2),
        },
    }


def check_sentence_boundaries(
    start_s: float,
    end_s: float,
    sentences: list[dict[str, Any]] | None,
) -> tuple[str, list[str]]:
    """Verify cuts do not land strictly inside a transcript sentence."""
    if sentences is None:
        return "skipped_no_transcript", []

    reasons: list[str] = []
    for edge, t in (("in", start_s), ("out", end_s)):
        for sent in sentences:
            s0 = float(sent["start"])
            s1 = float(sent["end"])
            if s0 + SENTENCE_EPS_S < t < s1 - SENTENCE_EPS_S:
                suggested = snap_to_sentence(t, sentences, edge)
                hint = f", suggest {suggested:.2f}s" if suggested is not None else ""
                reasons.append(
                    f"mid_sentence_{edge}: cut at {t:.2f}s falls inside "
                    f"[{s0:.2f}s-{s1:.2f}s]{hint}"
                )
                break
    return ("ok" if not reasons else "failed"), reasons


def _load_json(path: pathlib.Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_sentences_for_source(
    source_id: str, transcripts_dir: pathlib.Path | None
) -> list[dict[str, Any]] | None:
    if transcripts_dir is None:
        return None
    p = transcripts_dir / f"{source_id}.sentences.json"
    if not p.exists():
        return None
    return _load_json(p)


def _load_existing_names(path: pathlib.Path | None) -> set[str]:
    if path is None or not path.exists():
        return set()
    if path.suffix.lower() == ".json":
        data = _load_json(path)
        if isinstance(data, list):
            return {
                str(item["name"] if isinstance(item, dict) else item).strip()
                for item in data
            }
        if isinstance(data, dict) and isinstance(data.get("timelines"), list):
            return {
                str(item["name"] if isinstance(item, dict) else item).strip()
                for item in data["timelines"]
            }
        raise ValueError(f"unsupported existing-timelines JSON format in {path}")
    return {
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def plan_vertical_batch(
    candidates: list[dict[str, Any]],
    inventory: dict[str, dict[str, Any]] | None = None,
    transcripts_by_source: dict[str, list[dict[str, Any]] | None] | None = None,
    existing_names: set[str] | None = None,
    layout_mode: str = "crop-fill",
    default_source_size: tuple[int, int] = (1920, 1080),
    default_fps: float = 30.0,
    scale_override: tuple[float, float] | None = None,
    focus_map: dict[str, tuple[float, float]] | None = None,
) -> dict[str, Any]:
    """Build a validated, idempotent 9:16 batch plan without touching Resolve."""
    inv = inventory or {}
    transcripts = transcripts_by_source or {}
    seen_names: set[str] = set(existing_names or set())
    seen_ranges: set[tuple[str, int, int]] = set()

    planned: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    for idx, c in enumerate(candidates, start=1):
        order = int(c.get("order", c.get("seq", idx)))
        cid = str(c.get("id", f"c{order:02d}"))
        sid = str(c.get("source_id", ""))
        title = str(c.get("title_th") or c.get("title") or cid)
        reasons: list[str] = []

        try:
            start_s = float(c["start_s"])
            end_s = float(c["end_s"])
        except (KeyError, TypeError, ValueError) as exc:
            skipped.append({
                "order": order,
                "candidate_id": cid,
                "name": None,
                "source_id": sid,
                "start_s": c.get("start_s"),
                "end_s": c.get("end_s"),
                "duration_s": None,
                "reasons": [f"invalid_time_range: {exc}"],
            })
            continue

        duration_s = round(end_s - start_s, 3)
        if duration_s < MIN_DURATION_S or duration_s > MAX_DURATION_S:
            reasons.append(
                f"duration_out_of_range: {duration_s:.2f}s "
                f"(required {MIN_DURATION_S:.0f}-{MAX_DURATION_S:.0f}s)"
            )

        try:
            name = format_vertical_name(title, order)
        except ValueError as exc:
            name = f"clip_{order:02d}_9x16"
            reasons.append(f"invalid_name: {exc}")

        if name in seen_names:
            reasons.append(f"duplicate_timeline: {name!r} already exists or was planned")

        src_meta = inv.get(sid, {})
        fps = float(c.get("fps", src_meta.get("fps", default_fps)))
        if fps <= 0:
            reasons.append(f"invalid_fps: {fps}")
            fps = default_fps
        start_frame = round(start_s * fps)
        end_frame = start_frame + round(duration_s * fps)
        range_key = (sid, start_frame, end_frame)
        if name in seen_names and sid:
            seen_ranges.add(range_key)
        elif sid and range_key in seen_ranges:
            reasons.append(
                f"duplicate_range: source={sid} frames={start_frame}-{end_frame} already planned"
            )

        sents = transcripts.get(sid)
        sent_status, sent_reasons = check_sentence_boundaries(start_s, end_s, sents)
        reasons.extend(sent_reasons)

        src_w = int(c.get("width", src_meta.get("width", default_source_size[0])))
        src_h = int(c.get("height", src_meta.get("height", default_source_size[1])))
        sx_ov = c.get("scale_x", scale_override[0] if scale_override else None)
        sy_ov = c.get("scale_y", scale_override[1] if scale_override else None)
        fx, fy, framing_status, focus_source = _resolve_focus_point(c, focus_map)
        layout: dict[str, Any] | None = None
        try:
            layout = compute_layout(
                src_w=src_w,
                src_h=src_h,
                target_w=TARGET_W,
                target_h=TARGET_H,
                mode=layout_mode,
                scale_x=sx_ov,
                scale_y=sy_ov,
                focus_x=fx,
                focus_y=fy,
            )
        except ValueError as exc:
            reasons.append(f"layout_invalid: {exc}")

        if reasons:
            skipped.append({
                "order": order,
                "candidate_id": cid,
                "name": name,
                "source_id": sid,
                "start_s": start_s,
                "end_s": end_s,
                "duration_s": duration_s,
                "reasons": reasons,
            })
            continue

        seen_names.add(name)
        if sid:
            seen_ranges.add(range_key)
        planned.append({
            "order": order,
            "candidate_id": cid,
            "name": name,
            "source_id": sid,
            "source_file": src_meta.get("file") or c.get("source_file"),
            "has_audio": c.get("has_audio", src_meta.get("has_audio")),
            "start_s": start_s,
            "end_s": end_s,
            "duration_s": duration_s,
            "fps": fps,
            "start_frame": start_frame,
            "end_frame": end_frame,
            "sentence_check": sent_status,
            "framing_status": framing_status,
            "focus_source": focus_source,
            "layout": layout,
            "timeline_settings": {
                "width": TARGET_W,
                "height": TARGET_H,
                "fps": fps,
            },
            "status": "planned",
        })

    needs_review = sum(1 for p in planned if p["framing_status"] == "needs_framing_review")
    return {
        "mode": "dry-run",
        "summary": {
            "total": len(candidates),
            "planned": len(planned),
            "skipped": len(skipped),
            "needs_framing_review": needs_review,
            "applied": 0,
            "already_complete": 0,
            "incomplete": 0,
            "failed": 0,
        },
        "planned": planned,
        "skipped": skipped,
        "incomplete": [],
    }


def _iter_media_pool_items(folder: Any):
    for clip in folder.GetClipList() or []:
        yield clip
    for sub in folder.GetSubFolderList() or []:
        yield from _iter_media_pool_items(sub)


def _find_media_item(media_pool: Any, source_file: str | None) -> Any:
    """Read-only Media Pool lookup by file path."""
    if not source_file:
        return None
    wanted = _norm_path(source_file)
    root = media_pool.GetRootFolder()
    if root is not None:
        for clip in _iter_media_pool_items(root):
            fp = clip.GetClipProperty("File Path") if hasattr(clip, "GetClipProperty") else ""
            if _norm_path(fp) == wanted:
                return clip
    return None


def _find_or_import_media_item(media_pool: Any, source_file: str | None) -> Any:
    if not source_file:
        return None
    found = _find_media_item(media_pool, source_file)
    if found is not None:
        return found
    imported = media_pool.ImportMedia([source_file])
    if imported:
        return imported[0]
    return None


def _apply_and_verify_settings(tl: Any, fps: float) -> list[str]:
    """Set `useCustomSettings` + raster + fps and verify every return value and readback."""
    settings = list(RASTER_SETTINGS) + [("timelineFrameRate", f"{fps:g}")]  # Resolve rejects "30.0"
    mismatches: list[str] = []
    for key, expected in settings:
        ok = bool(tl.SetSetting(key, expected))
        got = str(tl.GetSetting(key))
        if not ok:
            mismatches.append(f"SetSetting({key!r}, {expected!r}) returned False (readback={got!r})")
        elif key == "timelineFrameRate":
            try:
                if abs(float(got) - float(expected)) > 1e-3:
                    mismatches.append(f"setting {key}={got!r} (expected {expected!r})")
            except ValueError:
                mismatches.append(f"setting {key}={got!r} (expected {expected!r})")
        elif got != expected:
            mismatches.append(f"setting {key}={got!r} (expected {expected!r})")
    return mismatches


PROP_TOLERANCES: dict[str, float] = {
    "ZoomX": 0.002,
    "ZoomY": 0.002,
    "Pan": 0.5,
    "Tilt": 1.0,
}


def _source_expects_audio(entry: dict[str, Any], mpi: Any = None) -> bool:
    """Return False only when the source explicitly declares 0 audio channels."""
    if "has_audio" in entry and entry["has_audio"] is not None:
        return bool(entry["has_audio"])
    if mpi is not None and hasattr(mpi, "GetClipProperty"):
        raw = str(mpi.GetClipProperty("Audio Ch") or "").strip()
        if raw.isdigit():
            return int(raw) > 0
    return True


def _compare_clip_props(item: Any, props: dict[str, float]) -> list[str]:
    issues: list[str] = []
    for key, val in props.items():
        got = item.GetProperty(key)
        tol = PROP_TOLERANCES.get(key, 0.05)
        try:
            if abs(float(got) - float(val)) > tol:
                issues.append(f"property {key}={got!r} (expected {val}, tol={tol})")
        except (TypeError, ValueError):
            issues.append(f"property {key}={got!r} (expected {val})")
    return issues


def _check_source_range(item: Any, entry: dict[str, Any]) -> list[str]:
    """Check start frame and length; tolerate either `GetSourceEndFrame()` convention.

    Some Resolve builds/clips report the source end as `end_frame`, others as the last
    used frame (`end_frame - 1`), so the duration is what proves the range. The timeline
    frame rate is set to the source rate, so both count in the same frames.
    """
    start, end = entry["start_frame"], entry["end_frame"]
    got_s, got_e = item.GetSourceStartFrame(), item.GetSourceEndFrame()
    got_d = item.GetDuration()
    # The start can read one frame low at 60 fps; only an exact GetLeftOffset() excuses it.
    starts = got_s == start or (got_s == start - 1 and "GetLeftOffset" in dir(item) and item.GetLeftOffset() == start)
    if starts and got_d == end - start and got_e in (end, end - 1):
        return []
    return [
        f"V1 source range={got_s}-{got_e} duration={got_d} "
        f"(expected start {start}, duration {end - start}, end {end} or {end - 1})"
    ]


def _inspect_existing_timeline(tl: Any, entry: dict[str, Any], mpi: Any = None) -> list[str]:
    """Check whether an already-existing timeline matches raster, V1/A1, range, and framing."""
    issues: list[str] = []
    expected_w = str(entry["timeline_settings"]["width"])
    expected_h = str(entry["timeline_settings"]["height"])
    got_w = str(tl.GetSetting("timelineResolutionWidth"))
    got_h = str(tl.GetSetting("timelineResolutionHeight"))
    if got_w != expected_w or got_h != expected_h:
        issues.append(f"resolution={got_w}x{got_h} (expected {expected_w}x{expected_h})")

    v_items = tl.GetItemListInTrack("video", 1) or []
    a_items = tl.GetItemListInTrack("audio", 1) or []
    expect_audio = _source_expects_audio(entry, mpi)
    if not v_items:
        issues.append("missing video item on V1")
    if expect_audio and not a_items:
        issues.append("missing audio item on A1")
    if v_items:
        v0 = v_items[0]
        issues.extend(_check_source_range(v0, entry))
        resolve_props = (entry.get("layout") or {}).get("resolve_props") or {}
        if resolve_props:
            issues.extend(_compare_clip_props(v0, resolve_props))
    return issues


def _apply_clip_props_and_verify(item: Any, props: dict[str, float]) -> list[str]:
    issues: list[str] = []
    for key, val in props.items():
        if not item.SetProperty(key, val):
            issues.append(f"SetProperty({key!r}, {val}) returned False")
            continue
    issues.extend(_compare_clip_props(item, props))
    return issues


def _apply_plan_to_resolve(
    plan: dict[str, Any],
    expected_project: str | None,
    resolve: Any = None,
    backup_hook: Callable[[Any, Any], Any] | None = None,
) -> dict[str, Any]:
    """Create and populate planned 9:16 timelines in the explicitly named Resolve project.

    `backup_hook(resolve, project)` is an optional integration point for the shared
    backup/verify helper being developed separately.

    Live-tested with generated clips only (`vertical_batch_smoke.py`).
    """
    if not expected_project or not expected_project.strip():
        raise SystemExit("--apply requires --project <name> to guard against writing to the wrong project")

    if resolve is None:
        if str(_REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(_REPO_ROOT))
        from scripts.resolve_common import preserved_state, require_resolve

        resolve = require_resolve()
        ctx = preserved_state(resolve)
    else:
        import contextlib
        ctx = contextlib.nullcontext()

    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    if project is None:
        raise SystemExit("No Resolve project is currently open")
    if project.GetName() != expected_project:
        raise SystemExit(
            f"Open Resolve project {project.GetName()!r} does not match "
            f"--project {expected_project!r}; aborting without changes"
        )

    if backup_hook is not None:
        backup_hook(resolve, project)

    media_pool = project.GetMediaPool()
    existing_by_name = {}
    for i in range(1, project.GetTimelineCount() + 1):
        tl = project.GetTimelineByIndex(i)
        existing_by_name[tl.GetName()] = tl

    applied = 0
    already_complete = 0
    incomplete_count = 0
    failed = 0

    with ctx:
        for entry in plan["planned"]:
            name = entry["name"]
            if name in existing_by_name:
                # Inactive timelines report Pan/Tilt scaled by the project raster.
                project.SetCurrentTimeline(existing_by_name[name])
                time.sleep(ACTIVATE_DELAY_S)
                issues = _inspect_existing_timeline(
                    existing_by_name[name],
                    entry,
                    _find_media_item(media_pool, entry.get("source_file")),
                )
                if not issues:
                    entry["status"] = "already_complete"
                    already_complete += 1
                else:
                    entry["status"] = "incomplete_existing"
                    entry["issues"] = issues
                    incomplete_count += 1
                    plan["incomplete"].append({
                        "order": entry["order"],
                        "candidate_id": entry["candidate_id"],
                        "name": name,
                        "issues": issues,
                        "action": "left_untouched_do_not_delete",
                    })
                continue

            mpi = _find_or_import_media_item(media_pool, entry.get("source_file"))
            if mpi is None:
                entry["status"] = "failed_media_missing"
                entry["issues"] = [f"source file not found in Media Pool or import failed: {entry.get('source_file')!r}"]
                failed += 1
                continue

            tl = media_pool.CreateEmptyTimeline(name)
            if tl is None:
                entry["status"] = "failed_create"
                entry["issues"] = ["CreateEmptyTimeline returned None"]
                failed += 1
                continue
            existing_by_name[name] = tl

            setting_issues = _apply_and_verify_settings(tl, float(entry["timeline_settings"]["fps"]))
            if setting_issues:
                entry["status"] = "failed_settings"
                entry["issues"] = setting_issues
                failed += 1
                continue

            project.SetCurrentTimeline(tl)
            record_frame = int(tl.GetStartFrame()) if hasattr(tl, "GetStartFrame") else 0
            clip_info = {
                "mediaPoolItem": mpi,
                "startFrame": entry["start_frame"],
                "endFrame": entry["end_frame"],  # exclusive, matches build_timelines.py
                "recordFrame": record_frame,
            }
            appended = media_pool.AppendToTimeline([clip_info])
            if not appended:
                entry["status"] = "failed_append"
                entry["issues"] = ["AppendToTimeline returned empty/None"]
                failed += 1
                continue

            v_items = tl.GetItemListInTrack("video", 1) or []
            a_items = tl.GetItemListInTrack("audio", 1) or []
            expect_audio = _source_expects_audio(entry, mpi)
            verify_issues: list[str] = []
            if not v_items:
                verify_issues.append("readback missing video item on V1")
            if expect_audio and not a_items:
                verify_issues.append("readback missing audio item on A1")
            if v_items:
                v0 = v_items[0]
                verify_issues.extend(f"readback {issue}" for issue in _check_source_range(v0, entry))
                resolve_props = (entry.get("layout") or {}).get("resolve_props") or {}
                verify_issues.extend(_apply_clip_props_and_verify(v0, resolve_props))

            if verify_issues:
                entry["status"] = "incomplete_after_append"
                entry["issues"] = verify_issues
                incomplete_count += 1
                plan["incomplete"].append({
                    "order": entry["order"],
                    "candidate_id": entry["candidate_id"],
                    "name": name,
                    "issues": verify_issues,
                    "action": "left_untouched_do_not_delete",
                })
                continue

            entry["status"] = (
                "applied_needs_framing_review"
                if entry.get("framing_status") == "needs_framing_review"
                else "applied"
            )
            applied += 1

        if applied > 0:
            if not pm.SaveProject():
                raise RuntimeError("SaveProject() returned False after applying timelines")

    plan["mode"] = "apply"
    plan["project"] = expected_project
    plan["summary"]["applied"] = applied
    plan["summary"]["already_complete"] = already_complete
    plan["summary"]["incomplete"] = incomplete_count
    plan["summary"]["failed"] = failed
    return plan


def _parse_size(text: str) -> tuple[int, int]:
    parts = text.lower().split("x")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError(f"expected WxH, got {text!r}")
    return int(parts[0]), int(parts[1])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--candidates", type=pathlib.Path, help="Path to candidates.json")
    parser.add_argument("--inventory", type=pathlib.Path, help="Path to inventory.json")
    parser.add_argument(
        "--transcripts-dir",
        type=pathlib.Path,
        help="Directory holding <source_id>.sentences.json files",
    )
    parser.add_argument(
        "--focus-plan",
        type=pathlib.Path,
        help="Optional focus plan JSON (plan_p2_focus.py union_box or simple {key: {focus_x, focus_y}})",
    )
    parser.add_argument(
        "--existing-timelines",
        type=pathlib.Path,
        help="JSON or newline-delimited txt of existing timeline names to skip in dry-run",
    )
    parser.add_argument(
        "--project",
        type=str,
        default=None,
        help="Exact Resolve project name (mandatory when --apply is set)",
    )
    parser.add_argument("--out", type=pathlib.Path, help="Write plan JSON to this path")
    parser.add_argument(
        "--layout-mode",
        choices=("crop-fill", "fit-pad"),
        default="crop-fill",
        help="Aspect-preserving 9:16 layout strategy (default: crop-fill)",
    )
    parser.add_argument(
        "--source-size",
        type=_parse_size,
        default=(1920, 1080),
        help="Fallback source WxH when inventory lacks dimensions (default: 1920x1080)",
    )
    parser.add_argument("--scale-x", type=float, default=None, help="Optional scale X override")
    parser.add_argument("--scale-y", type=float, default=None, help="Optional scale Y override")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Plan only without connecting to Resolve (default)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        default=False,
        help="Create and populate planned timelines in running Resolve (live-tested on Resolve 21.2)",
    )
    args = parser.parse_args(argv)

    if args.apply and not (args.project and args.project.strip()):
        parser.error("--apply requires --project <name>")

    cand_path = args.candidates
    inv_path = args.inventory
    tx_dir = args.transcripts_dir
    if cand_path is None:
        import config  # requires HIGHLIGHT_JOB
        cand_path = config.WORK_DIR / "candidates.json"
        if inv_path is None:
            inv_path = config.WORK_DIR / "inventory.json"
        if tx_dir is None:
            tx_dir = config.WORK_DIR / "transcripts"

    candidates = _load_json(cand_path)
    inventory: dict[str, dict[str, Any]] = {}
    if inv_path is not None and inv_path.exists():
        raw_inv = _load_json(inv_path)
        inventory = (
            {r["source_id"]: r for r in raw_inv}
            if isinstance(raw_inv, list)
            else dict(raw_inv)
        )

    source_ids = {str(c.get("source_id", "")) for c in candidates if c.get("source_id")}
    transcripts = {sid: _load_sentences_for_source(sid, tx_dir) for sid in source_ids}
    focus_map = load_focus_plan(args.focus_plan)
    existing = _load_existing_names(args.existing_timelines)
    scale_override = (
        (args.scale_x, args.scale_y)
        if (args.scale_x is not None or args.scale_y is not None)
        else None
    )

    plan = plan_vertical_batch(
        candidates=candidates,
        inventory=inventory,
        transcripts_by_source=transcripts,
        existing_names=existing,
        layout_mode=args.layout_mode,
        default_source_size=args.source_size,
        scale_override=scale_override,
        focus_map=focus_map,
    )

    if args.apply:
        plan = _apply_plan_to_resolve(plan, expected_project=args.project)

    rendered = json.dumps(plan, ensure_ascii=False, indent=2)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
