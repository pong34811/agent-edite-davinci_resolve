"""Plan and (optionally) build 9:16 vertical timelines from highlight candidates.

Extends `scripts/highlight/` (reuses `windows.snap_to_sentence`, `fulltext.load_sentences`,
and `resolve_common`) without duplicating the highlight detection pipeline.

Default mode is **dry-run** (offline, never connects to DaVinci Resolve). Every clip is
validated before planning:
  - duration between 15.0 and 60.0 seconds
  - cuts do not land mid-sentence when transcript sentences exist
  - uniform scaling (no image stretching; aspect ratio preserved in 1080x1920)
  - timeline name formatted as `<ชื่อคลิป>_<ลำดับ>_9x16`
  - idempotent: existing timeline names or duplicate candidate ranges are skipped

Failing clips are skipped with explicit reasons without stopping the batch.

Usage (dry-run default):
    uv run python scripts/highlight/vertical_batch.py --candidates candidates.json \
        --inventory inventory.json --transcripts-dir transcripts/ \
        --existing-timelines existing.json --out vertical_plan.json

NOTE: The `--apply` Resolve writer path uses `scripts/resolve_common.py` and has NOT
been live-tested against a running DaVinci Resolve session yet.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any

TARGET_W = 1080
TARGET_H = 1920
MIN_DURATION_S = 15.0
MAX_DURATION_S = 60.0
SENTENCE_EPS_S = 0.05
STRETCH_TOL = 1e-3
NAME_LIMIT = 60
_BAD_CHARS = re.compile(r'[\\/:*?"<>|]')

_HERE = pathlib.Path(__file__).resolve().parent
_SCRIPTS_DIR = _HERE.parent
_REPO_ROOT = _SCRIPTS_DIR.parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from windows import snap_to_sentence  # noqa: E402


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


def compute_layout(
    src_w: int,
    src_h: int,
    target_w: int = TARGET_W,
    target_h: int = TARGET_H,
    mode: str = "crop-fill",
    scale_x: float | None = None,
    scale_y: float | None = None,
) -> dict[str, Any]:
    """Compute an aspect-preserving vertical layout and validate zero stretching."""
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

    if mode == "crop-fill":
        crop_w = min(src_w, target_w / sx)
        crop_h = min(src_h, target_h / sy)
        crop_x = max(0.0, (src_w - crop_w) / 2.0)
        crop_y = max(0.0, (src_h - crop_h) / 2.0)
    else:
        crop_w, crop_h, crop_x, crop_y = float(src_w), float(src_h), 0.0, 0.0

    return {
        "mode": mode,
        "source_width": src_w,
        "source_height": src_h,
        "target_width": target_w,
        "target_height": target_h,
        "scale_x": round(sx, 6),
        "scale_y": round(sy, 6),
        "stretch_ratio": round(sx / sy, 6),
        "crop": {
            "x": round(crop_x, 2),
            "y": round(crop_y, 2),
            "width": round(crop_w, 2),
            "height": round(crop_h, 2),
        },
    }


def check_sentence_boundaries(
    start_s: float,
    end_s: float,
    sentences: list[dict[str, Any]] | None,
) -> tuple[str, list[str]]:
    """Verify cuts do not land strictly inside a transcript sentence.

    Returns (status, reasons).
    """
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

        # Sentence boundary check (skipped safely if no transcript exists).
        sents = transcripts.get(sid)
        sent_status, sent_reasons = check_sentence_boundaries(start_s, end_s, sents)
        reasons.extend(sent_reasons)

        # Layout & anti-stretch check.
        src_w = int(c.get("width", src_meta.get("width", default_source_size[0])))
        src_h = int(c.get("height", src_meta.get("height", default_source_size[1])))
        sx_ov = c.get("scale_x", scale_override[0] if scale_override else None)
        sy_ov = c.get("scale_y", scale_override[1] if scale_override else None)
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
            "source_file": src_meta.get("file"),
            "start_s": start_s,
            "end_s": end_s,
            "duration_s": duration_s,
            "fps": fps,
            "start_frame": start_frame,
            "end_frame": end_frame,
            "sentence_check": sent_status,
            "layout": layout,
            "timeline_settings": {
                "width": TARGET_W,
                "height": TARGET_H,
                "fps": fps,
            },
            "status": "planned",
        })

    return {
        "mode": "dry-run",
        "summary": {
            "total": len(candidates),
            "planned": len(planned),
            "skipped": len(skipped),
            "applied": 0,
        },
        "planned": planned,
        "skipped": skipped,
    }


def _apply_plan_to_resolve(plan: dict[str, Any]) -> dict[str, Any]:
    """Create planned 9:16 timelines in the open Resolve project.

    WARNING: Not yet live-tested against a running DaVinci Resolve session.
    """
    if str(_REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(_REPO_ROOT))
    from scripts.resolve_common import preserved_state, require_resolve

    resolve = require_resolve()
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    if project is None:
        raise SystemExit("No Resolve project is currently open")
    media_pool = project.GetMediaPool()

    live_names = {
        project.GetTimelineByIndex(i).GetName()
        for i in range(1, project.GetTimelineCount() + 1)
    }
    applied = 0
    with preserved_state(resolve):
        for entry in list(plan["planned"]):
            if entry["name"] in live_names:
                entry["status"] = "skipped_exists_live"
                plan["skipped"].append({
                    "order": entry["order"],
                    "candidate_id": entry["candidate_id"],
                    "name": entry["name"],
                    "source_id": entry["source_id"],
                    "start_s": entry["start_s"],
                    "end_s": entry["end_s"],
                    "duration_s": entry["duration_s"],
                    "reasons": [f"duplicate_timeline_live: {entry['name']!r} already exists in Resolve"],
                })
                continue
            tl = media_pool.CreateEmptyTimeline(entry["name"])
            if tl is None:
                entry["status"] = "failed_create"
                continue
            tl.SetSetting("timelineResolutionWidth", str(TARGET_W))
            tl.SetSetting("timelineResolutionHeight", str(TARGET_H))
            tl.SetSetting("timelineFrameRate", str(entry["timeline_settings"]["fps"]))
            live_names.add(entry["name"])
            entry["status"] = "created_empty_pending_media"
            applied += 1
        pm.SaveProject()

    plan["mode"] = "apply"
    plan["summary"]["applied"] = applied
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
        "--existing-timelines",
        type=pathlib.Path,
        help="JSON or newline-delimited txt of existing timeline names to skip",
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
        help="Create planned timelines in running Resolve (NOT YET LIVE-TESTED)",
    )
    args = parser.parse_args(argv)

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
    )

    if args.apply:
        plan = _apply_plan_to_resolve(plan)

    rendered = json.dumps(plan, ensure_ascii=False, indent=2)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
