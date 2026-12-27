"""Plan and apply dead-air / silence tightening onto a variant Resolve timeline.

Reuses:
- `skills/ffmpeg-skill/scripts/silence.py` for silence detection and speech
  lead/tail margin math.
- `scripts/thai_srt_pipeline.py` for reading transcript JSON.
- `scripts/timeline_verify.py` for Resolve readiness, the Untitled Project guard,
  the timeline copy and snapshots.
- `scripts/qc_cut_joins.py` plan format (`{"keep": [[start_frame, end_frame], ...]}`).

With a transcript, a pause is cut only at a boundary: after sentence punctuation,
between two transcript segments (Thai has no punctuation), or before the first /
after the last word. Pauses inside a segment are listed, not cut.

A cut that would remove less than --min-cut seconds (default 0.3) is skipped and
counted: it saves little and adds a visible jump. `--min-cut 0` cuts every pause.

Defaults to `--dry-run`. Writing (`--apply`) requires `--project <name>`, works on
a copy of the timeline, and only accepts a timeline holding one untrimmed clip of
the analysed file (no other layers or subtitles).

Limits: silence is judged by the microphone only, so a long quiet demonstration
shorter than --visual-review-seconds is still cut; fillers and retakes are not
detected. `--apply` was live-tested on Resolve Studio 21.2.0.6 with a generated clip.
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import os
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
_FFMPEG_SKILL_SCRIPTS = str(ROOT / "skills" / "ffmpeg-skill" / "scripts")
for _p in (_SCRIPTS_DIR, _FFMPEG_SKILL_SCRIPTS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import silence as ffmpeg_silence  # noqa: E402
import resolve_common  # noqa: E402
import thai_srt_pipeline  # noqa: E402
import timeline_verify  # noqa: E402
from _common.decision import frame_rate as probe_frame_rate  # noqa: E402

DEFAULT_THRESHOLD_DB = -35.0
DEFAULT_MIN_SILENCE = 0.6
DEFAULT_MARGIN_LEAD = 0.15
DEFAULT_MARGIN_TAIL = 0.25
DEFAULT_SENTENCE_MARGIN_TAIL = 0.35
DEFAULT_VISUAL_REVIEW_SECONDS = 15.0
DEFAULT_MIN_KEEP = 0.2
DEFAULT_MIN_CUT = 0.3  # seconds actually removed; a cut of exactly this length is kept
SILENCE_JOIN = 0.05  # silencedetect splits one pause on a click of a few ms


def _load_words(words_path: str | Path) -> list[dict[str, Any]]:
    """`{"word", "start", "end", "seg"}` rows from asr_words_th / fulltext / Whisper JSON."""
    raw = json.loads(Path(words_path).read_text(encoding="utf-8"))
    _segments, words = thai_srt_pipeline.load_words_and_segments(raw)
    return [
        {"word": w["w"], "start": w["s"], "end": w["e"], "seg": w.get("seg")}
        for w in words
        if math.isfinite(w["s"]) and math.isfinite(w["e"]) and w["e"] > w["s"]
    ]


def _pause_position(start: float, end: float, words: list[dict[str, Any]], mids: list[float]) -> str:
    """`edge`, `sentence_end` or `inside` for a pause, judged by the words around its middle."""
    k = bisect.bisect_left(mids, (start + end) / 2)
    if k == 0 or k == len(words):
        return "edge"
    prev, nxt = words[k - 1], words[k]
    if ffmpeg_silence.ends_sentence(prev["word"]) or prev.get("seg") != nxt.get("seg"):
        return "sentence_end"
    return "inside"


def _join_silences(silences: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Treat pauses separated by a blip as one, so margins do not keep a silent sliver."""
    joined: list[tuple[float, float]] = []
    for start, end in sorted(silences):
        if joined and start - joined[-1][1] <= SILENCE_JOIN:
            joined[-1] = (joined[-1][0], max(joined[-1][1], end))
        else:
            joined.append((start, end))
    return joined


def _subtract_removals(
    duration: float,
    removals: list[tuple[float, float]],
    min_keep: float = DEFAULT_MIN_KEEP,
) -> list[tuple[float, float]]:
    merged = ffmpeg_silence.merge_spans(removals)
    keeps: list[tuple[float, float]] = []
    cursor = 0.0
    for s, e in merged:
        s_clamped = max(cursor, min(duration, s))
        e_clamped = max(s_clamped, min(duration, e))
        if s_clamped - cursor >= min_keep:
            keeps.append((round(cursor, 4), round(s_clamped, 4)))
        cursor = max(cursor, e_clamped)
    if duration - cursor >= min_keep:
        keeps.append((round(cursor, 4), round(duration, 4)))
    return keeps


def plan_silence_cuts(
    source: str | Path,
    *,
    words: list[dict[str, Any]] | None = None,
    threshold_db: float = DEFAULT_THRESHOLD_DB,
    min_silence: float = DEFAULT_MIN_SILENCE,
    margin_lead: float = DEFAULT_MARGIN_LEAD,
    margin_tail: float = DEFAULT_MARGIN_TAIL,
    sentence_margin_tail: float = DEFAULT_SENTENCE_MARGIN_TAIL,
    cut_mid_sentence: bool = False,
    visual_review_seconds: float = DEFAULT_VISUAL_REVIEW_SECONDS,
    include_review_lifts: bool = False,
    fps: float | None = None,
    min_cut: float = DEFAULT_MIN_CUT,
    detect_fn: Callable[[str, float, float], list[tuple[float, float]]] | None = None,
    probe_fn: Callable[[str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a dry-run silence-tightening plan using `silence.py`."""
    src_str = str(source)
    prober = probe_fn or ffmpeg_silence.probe
    detector = detect_fn or ffmpeg_silence.detect

    meta = prober(src_str)
    duration = float(meta["duration"])
    if duration <= 0:
        raise ValueError(f"cannot read the duration of {src_str}")
    detected_fps = float(fps) if fps else float(probe_frame_rate(meta) or 60.0)
    sound = ffmpeg_silence.sound_span(meta, duration)

    raw_silences = _join_silences(detector(src_str, threshold_db, min_silence))
    words = sorted(words or [], key=lambda w: w["start"] + w["end"])
    mids = [(w["start"] + w["end"]) / 2 for w in words]

    cuts: list[dict[str, Any]] = []
    skipped_mid_sentence: list[dict[str, Any]] = []
    review_required_lifts: list[dict[str, Any]] = []
    removal_spans: list[tuple[float, float]] = []
    skipped_short: list[dict[str, Any]] = []

    for raw_s, raw_e in raw_silences:
        end_clamped = duration if raw_e == float("inf") else min(duration, raw_e)
        raw_dur = max(0.0, end_clamped - raw_s)
        pos = _pause_position(raw_s, end_clamped, words, mids) if words else "no_transcript"

        if words and pos == "inside" and not cut_mid_sentence:
            skipped_mid_sentence.append({
                "start": round(raw_s, 3),
                "end": round(end_clamped, 3),
                "duration": round(raw_dur, 3),
                "reason": "inside_sentence",
            })
            continue

        tail = sentence_margin_tail if pos == "sentence_end" else margin_tail
        trimmed = ffmpeg_silence.inside_margin(
            [(raw_s, raw_e)], duration, tail, lead=margin_lead, sound=sound
        )
        if not trimmed:
            continue
        cut_s, cut_e = trimmed[0]
        cut_dur = cut_e - cut_s
        entry = {
            "start": round(cut_s, 3),
            "end": round(cut_e, 3),
            "duration": round(cut_dur, 3),
            "raw_start": round(raw_s, 3),
            "raw_end": round(end_clamped, 3),
            "position": pos,
        }

        if raw_dur >= visual_review_seconds and not include_review_lifts:
            entry["reason"] = f"long_silence>={visual_review_seconds:.1f}s_check_visuals"
            review_required_lifts.append(entry)
            continue

        if any(cut_s < mid < cut_e for mid in mids):
            entry["reason"] = "transcript_has_words_here_check_audio"
            review_required_lifts.append(entry)
            continue

        if entry["duration"] < min_cut:  # rounded to ms, so 0.3 is not read as 0.29999
            entry["reason"] = f"shorter_than_min_cut_{min_cut:g}s"
            skipped_short.append(entry)
            continue

        cuts.append(entry)
        removal_spans.append((cut_s, cut_e))

    keep_seconds = _subtract_removals(duration, removal_spans)
    keep_frames = [
        [int(round(s * detected_fps)), int(round(e * detected_fps))]
        for s, e in keep_seconds
        if int(round(e * detected_fps)) > int(round(s * detected_fps))
    ]
    kept_seconds = sum(e - s for s, e in keep_seconds)
    removed_seconds = max(0.0, duration - kept_seconds)
    reduction_pct = (removed_seconds / duration * 100.0) if duration > 0 else 0.0

    return {
        "dry_run": True,
        "source": src_str,
        "duration_seconds": round(duration, 3),
        "fps": detected_fps,
        "total_frames": int(round(duration * detected_fps)),
        "has_transcript": bool(words),
        "cut_count": len(cuts),
        "cuts": cuts,
        "skipped_mid_sentence": skipped_mid_sentence,
        "review_required_lifts": review_required_lifts,
        "min_cut_seconds": min_cut,
        "skipped_short_count": len(skipped_short),
        "skipped_short": skipped_short,
        "keep_seconds": [[round(s, 3), round(e, 3)] for s, e in keep_seconds],
        "keep": keep_frames,
        "kept_seconds": round(kept_seconds, 3),
        "removed_seconds": round(removed_seconds, 3),
        "reduction_pct": round(reduction_pct, 2),
    }


def _items(timeline, kind: str) -> list[tuple[int, Any]]:
    count = int(timeline.GetTrackCount(kind))
    return [(i, item) for i in range(1, count + 1) for item in (timeline.GetItemListInTrack(kind, i) or [])]


def _norm(path: str) -> str:
    return os.path.normcase(os.path.normpath(os.path.abspath(path)))


def _require_single_clip(timeline, plan: dict[str, Any]) -> Any:
    """Return the Media Pool item, or refuse a timeline this tool would damage."""
    video, audio, subtitles = (_items(timeline, k) for k in ("video", "audio", "subtitle"))
    if len(video) != 1 or video[0][0] != 1 or len(audio) > 1 or any(i != 1 for i, _ in audio) or subtitles:
        raise RuntimeError(
            f"Timeline {timeline.GetName()!r} must hold exactly one clip on V1 (and its audio on A1) "
            f"and no subtitles; found video={len(video)} audio={len(audio)} subtitle={len(subtitles)}."
        )
    item = video[0][1]
    mpi = item.GetMediaPoolItem()
    path = mpi.GetClipProperty("File Path") if mpi is not None else ""
    if not path or _norm(path) != _norm(plan["source"]):
        raise RuntimeError(f"Timeline clip {path!r} is not the analysed file {plan['source']!r}.")
    fps = float(timeline.GetSetting("timelineFrameRate"))
    if abs(fps - plan["fps"]) > 0.01:
        raise RuntimeError(f"Timeline is {fps} fps but the plan is {plan['fps']} fps.")
    # Container duration can exceed the video stream (audio runs longer, common in OBS
    # recordings), so a whole clip is judged against the frames Resolve reports.
    frames = str(mpi.GetClipProperty("Frames") or "")
    whole = min(plan["total_frames"], int(frames)) if frames.isdigit() else plan["total_frames"]
    if item.GetSourceStartFrame() != 0 or item.GetDuration() < whole - 2:
        raise RuntimeError("The timeline clip is already trimmed; plan frames would not line up.")
    return mpi


def _starts_at(item, frame: int) -> bool:
    """`GetSourceStartFrame()` can report one frame low (16378 at 60 fps reads 16377);
    `GetLeftOffset()` is exact, so it has to confirm such a reading."""
    got = item.GetSourceStartFrame()
    return got == frame or (got == frame - 1 and "GetLeftOffset" in dir(item) and item.GetLeftOffset() == frame)


def _verify_variant(timeline, keep: list[list[int]], has_audio: bool) -> list[str]:
    issues: list[str] = []
    base = timeline.GetStartFrame()
    for kind, wanted in (("video", True), ("audio", has_audio)):
        items = sorted((item for _, item in _items(timeline, kind)), key=lambda i: i.GetStart())
        if len(items) != (len(keep) if wanted else 0):
            issues.append(f"{kind} item count={len(items)} (expected {len(keep) if wanted else 0})")
            continue
        record = base
        for n, (item, (start, end)) in enumerate(zip(items, keep), start=1):
            if item.GetStart() != record or item.GetDuration() != end - start:
                issues.append(f"{kind} #{n} record={item.GetStart()} duration={item.GetDuration()} "
                              f"(expected {record}, {end - start})")
            got_s, got_e = item.GetSourceStartFrame(), item.GetSourceEndFrame()
            # Some builds report the source end as the last used frame.
            if not _starts_at(item, start) or got_e not in (end, end - 1):
                issues.append(f"{kind} #{n} source={got_s}-{got_e} (expected {start}-{end})")
            record += end - start
    return issues


def apply_plan_to_variant(
    resolve,
    plan: dict[str, Any],
    *,
    project_name: str,
    source_timeline_name: str | None = None,
    variant_name: str | None = None,
) -> dict[str, Any]:
    """Copy the timeline and rebuild the copy from the kept ranges (never edits the original)."""
    if not project_name:
        raise ValueError("project_name is required when applying to Resolve.")
    pm, project = timeline_verify.require_saved_project(resolve)
    if project.GetName() != project_name:
        raise RuntimeError(
            f"Active project is {project.GetName()!r}, expected {project_name!r}. "
            "Open the expected project in Resolve before applying."
        )
    if not plan.get("keep"):
        raise RuntimeError("The plan keeps nothing.")

    timelines = {}
    for i in range(1, int(project.GetTimelineCount()) + 1):
        tl = project.GetTimelineByIndex(i)
        timelines[tl.GetName()] = tl
    if source_timeline_name:
        original = timelines.get(source_timeline_name)
    else:
        original = project.GetCurrentTimeline()
    if original is None:
        raise RuntimeError(f"Source timeline not found: {source_timeline_name!r}")
    target = variant_name or f"{original.GetName()}_tightened"
    if target in timelines:
        raise RuntimeError(f"Timeline {target!r} already exists; nothing was changed.")

    project.SetCurrentTimeline(original)
    mpi = _require_single_clip(original, plan)
    frames = str(mpi.GetClipProperty("Frames") or "")
    limit = int(frames) if frames.isdigit() else plan["total_frames"]
    keep = [[s, min(e, limit)] for s, e in plan["keep"] if s < limit]
    has_audio = bool(_items(original, "audio"))
    before = timeline_verify.snapshot_timeline(original)

    copied = timeline_verify.backup_timeline(project, original, backup_name=target, restore_active=False)
    variant = next(
        (project.GetTimelineByIndex(i) for i in range(1, int(project.GetTimelineCount()) + 1)
         if project.GetTimelineByIndex(i).GetName() == copied["backup_timeline"]),
        None,
    )
    if variant is None or not project.SetCurrentTimeline(variant):
        raise RuntimeError(f"Could not activate the copy {target!r}; the original is untouched.")

    old = [item for kind in ("video", "audio") for _, item in _items(variant, kind)]
    if not variant.DeleteClips(old) or _items(variant, "video") or _items(variant, "audio"):
        raise RuntimeError(f"Could not empty the copy {target!r}; the original is untouched.")

    record = variant.GetStartFrame()
    infos = []
    for start, end in keep:
        infos.append({"mediaPoolItem": mpi, "startFrame": start, "endFrame": end, "recordFrame": record})
        record += end - start
    if not project.GetMediaPool().AppendToTimeline(infos):
        raise RuntimeError(f"AppendToTimeline failed on {target!r}; the original is untouched.")

    issues = _verify_variant(variant, keep, has_audio)
    unchanged = timeline_verify.diff_snapshots(before, timeline_verify.snapshot_timeline(original))
    if not unchanged["ok"]:
        issues.append("original timeline: " + timeline_verify.format_report(unchanged))
    saved = bool(pm.SaveProject())
    if not saved:
        issues.append("SaveProject() returned False")
    return {
        "dry_run": False,
        "project": project_name,
        "source_timeline": original.GetName(),
        "variant_timeline": variant.GetName(),
        "kept_segments": len(keep),
        "keep": keep,
        "verification": {"ok": not issues, "issues": issues},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", help="Source video/audio file path")
    parser.add_argument("--words", help="Optional transcript JSON with word timings")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD_DB)
    parser.add_argument("--min-silence", type=float, default=DEFAULT_MIN_SILENCE)
    parser.add_argument("--min-cut", type=float, default=DEFAULT_MIN_CUT,
                        help="Skip cuts removing less than this many seconds (0 cuts all)")
    parser.add_argument("--margin-lead", type=float, default=DEFAULT_MARGIN_LEAD)
    parser.add_argument("--margin-tail", type=float, default=DEFAULT_MARGIN_TAIL)
    parser.add_argument("--sentence-margin-tail", type=float, default=DEFAULT_SENTENCE_MARGIN_TAIL)
    parser.add_argument("--cut-mid-sentence", action="store_true")
    parser.add_argument("--visual-review-seconds", type=float, default=DEFAULT_VISUAL_REVIEW_SECONDS)
    parser.add_argument("--include-review-lifts", action="store_true")
    parser.add_argument("--fps", type=float)
    parser.add_argument("--plan-out", help="Optional path to write plan JSON (compatible with qc_cut_joins.py)")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Plan only (default)")
    parser.add_argument("--apply", action="store_true", help="Write plan to a variant timeline in Resolve")
    parser.add_argument("--project", help="Required with --apply: exact Resolve project name")
    parser.add_argument("--timeline", help="Source timeline name (defaults to active timeline)")
    parser.add_argument("--variant-name", help="Name for duplicated variant timeline")
    parser.add_argument("--wait-timeout", type=float, default=timeline_verify.DEFAULT_WAIT_TIMEOUT)
    args = parser.parse_args(argv)

    if args.apply and not args.project:
        parser.error("--apply requires --project <name>.")
    if not args.min_cut >= 0:
        parser.error("--min-cut must be 0 or more.")

    words = _load_words(args.words) if args.words else None
    plan = plan_silence_cuts(
        args.source,
        words=words,
        threshold_db=args.threshold,
        min_silence=args.min_silence,
        margin_lead=args.margin_lead,
        margin_tail=args.margin_tail,
        sentence_margin_tail=args.sentence_margin_tail,
        cut_mid_sentence=args.cut_mid_sentence,
        visual_review_seconds=args.visual_review_seconds,
        include_review_lifts=args.include_review_lifts,
        fps=args.fps,
        min_cut=args.min_cut,
    )

    if args.plan_out:
        Path(args.plan_out).write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")

    if not args.apply:
        print(json.dumps(plan, indent=2, ensure_ascii=False))
        return 0

    resolve = timeline_verify.wait_for_resolve(timeout=args.wait_timeout)
    with resolve_common.preserved_state(resolve):
        result = apply_plan_to_variant(
            resolve,
            plan,
            project_name=args.project,
            source_timeline_name=args.timeline,
            variant_name=args.variant_name,
        )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["verification"]["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
