"""Single-command Thai short-form SRT pipeline for cut/trimmed clips (offline).

Extends existing subtitle tools without duplicating them:
  - reuses `scripts/words_to_short_srt.py` (`suspect_segment`, `nchars`, `join_words`, `fmt`)
  - reuses `scripts/caption_lint.py` (`lint`)
  - uses `pythainlp.tokenize.word_tokenize(..., engine="newmm")` when installed

Adds what the existing single-offset scripts lacked:
  1. Multi-segment `keep_ranges` mapping (source time -> compact cut-timeline time) so
     it plugs straight into silence-removal output later.
  2. Thai word-boundary grouping and line wrapping within house-style limits
     (<=14 Thai chars, <=1.5 s, max 2 lines, reading-speed check).
  3. Structured review list for uncertain words (low word probability, suspect segment,
     words cut or straddling a cut edge, high CPS) — never guesses or rewrites spoken text.
  4. 9:16 safe-zone metadata in the JSON report (Resolve Subtitle styling uses the
     `mitr-short` preset; SRT carries timing and text only).

Usage:
    uv run python scripts/thai_srt_pipeline.py input_asr.json out.srt \
        [--keep-ranges kept.json] [--fps 60] [--report out.report.json]
    # one SRT per planned 9:16 clip (plan from highlight/vertical_batch.py):
    uv run python scripts/thai_srt_pipeline.py input_asr.json out_dir --clips plan.json [--source-id v1]

`--keep-ranges` also accepts a `tighten_silence.py` plan file directly.
`--fps` is the frame rate of the timeline the SRT is imported into.

NOTE: Not yet live-tested against real Thai audio (`asr_words_th.py` / `ctc_align_srt.py`)
or imported into a running DaVinci Resolve session.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import asr_words_th  # noqa: E402
from scripts import caption_lint  # noqa: E402
from scripts import words_to_short_srt as w2s  # noqa: E402

try:
    from pythainlp.tokenize import word_tokenize as _pythai_tokenize  # type: ignore
except ImportError:
    _pythai_tokenize = None

MAX_CHARS = 14
MAX_SECONDS = 1.5
MIN_SECONDS = 0.5
PAUSE_BREAK_S = 0.7
GAP_FRAMES = 2
MAX_CPS = 18.0
MIN_WORD_PROB = 0.6
MAX_LINES = 2
THAI_CHAR = re.compile(r"[\u0E00-\u0E7F]")
SAFE_ZONE_9X16: dict[str, Any] = {
    "canvas_width": 1080,
    "canvas_height": 1920,
    "side_margin_px": 100,  # house-style 9:16 safe zone x 100-980
    "top_margin_px": 220,  # top/bottom: platform-UI allowance, not a measured repo rule
    "bottom_margin_px": 420,
    "subtitle_preset": "mitr-short",
    "note": "Apply saved preset `mitr-short` in Resolve; SRT stores timing and text only.",
}


def normalize_keep_ranges(raw: Any) -> list[tuple[float, float]]:
    """Parse `[{"start_s","end_s"}]`, `[[start_s, end_s]]` or a `tighten_silence` plan."""
    if isinstance(raw, dict):
        # Use the frames that are actually placed, not the rounded seconds.
        fps = float(raw["fps"])
        raw = [(start / fps, end / fps) for start, end in raw["keep"]]
    if not raw:
        return []
    ranges: list[tuple[float, float]] = []
    for item in raw:
        if isinstance(item, dict):
            s = float(item["start_s"] if "start_s" in item else item["start"])
            e = float(item["end_s"] if "end_s" in item else item["end"])
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            s, e = float(item[0]), float(item[1])
        else:
            raise ValueError(f"unsupported keep_range item: {item!r}")
        if e <= s:
            raise ValueError(f"keep_range must have end > start, got ({s}, {e})")
        ranges.append((s, e))
    ranges.sort(key=lambda r: r[0])
    # Merge overlapping intervals so cumulative offset stays monotonic.
    merged: list[tuple[float, float]] = []
    for s, e in ranges:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    return merged


def _token(item: Any) -> dict[str, Any] | None:
    """One timed token from a `{w|word, s|start, e|end, p|prob}` dict or `[w, s, e, p]` row."""
    if isinstance(item, dict):
        text = item.get("w", item.get("word"))
        start, end = item.get("s", item.get("start")), item.get("e", item.get("end"))
        prob = item.get("prob", item.get("p", item.get("probability")))
    elif isinstance(item, (list, tuple)) and len(item) >= 3:
        text, start, end = item[0], item[1], item[2]
        prob = item[3] if len(item) >= 4 else None
    else:
        return None
    if text is None or start is None or end is None:
        return None
    return {"w": str(text), "s": float(start), "e": float(end), "prob": None if prob is None else float(prob)}


def _retokenize(segments: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    """Thai dictionary words from raw Whisper tokens; None when pythainlp is missing."""
    shaped = [
        {"id": seg["id"], "words": [{"word": t["w"], "start": t["s"], "end": t["e"]} for t in seg["tokens"]]}
        for seg in segments
    ]
    try:
        return asr_words_th.build_words(shaped)
    except ImportError:
        return None


def load_words_and_segments(data: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Normalize `asr_words_th.py` or `fulltext.py` JSON into `(segments, words)`.

    Word probability lives on the Whisper tokens, so each word takes the lowest
    probability of the tokens it overlaps.
    """
    segments = []
    for idx, seg in enumerate(data.get("segments") or []):
        tokens = [t for t in map(_token, seg.get("words") or []) if t]
        segments.append({**seg, "id": seg.get("id", idx), "tokens": tokens})

    if isinstance(data.get("words"), list):
        words = []
        for item in data["words"]:
            word = _token(item)
            if word:
                word["seg"] = item.get("seg") if isinstance(item, dict) else None
                words.append(word)
    else:
        words = _retokenize(segments)
        if words is None:
            words = [{**t, "seg": seg["id"]} for seg in segments for t in seg["tokens"]]

    by_id = {seg["id"]: seg for seg in segments}
    for word in words:
        if word.get("prob") is None:
            seg = by_id.get(word.get("seg"))
            probs = [
                t["prob"] for t in (seg["tokens"] if seg else [])
                if t["prob"] is not None and t["s"] < word["e"] - 1e-6 and t["e"] > word["s"] + 1e-6
            ]
            word["prob"] = min(probs) if probs else None
    return segments, words


def map_words_to_keep_ranges(
    words: list[dict[str, Any]],
    keep_ranges: list[tuple[float, float]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Project source-time words onto the output timeline defined by `keep_ranges`.

    A word that crosses a cut is kept (clamped to the range holding most of it)
    and listed for review; a word removed entirely is listed too. Speech is never
    dropped silently.
    """
    if not keep_ranges:
        return [{**w, "src_s": w["s"], "src_e": w["e"], "range_idx": 0} for w in words], []

    offsets: list[float] = []
    acc = 0.0
    for start, end in keep_ranges:
        offsets.append(acc)
        acc += end - start

    mapped: list[dict[str, Any]] = []
    flagged: list[dict[str, Any]] = []
    for w in words:
        ws, we = float(w["s"]), float(w["e"])
        we = max(we, ws + 0.01)  # Whisper emits zero-length words; they were still spoken
        overlap, idx = max((min(we, e) - max(ws, s), i) for i, (s, e) in enumerate(keep_ranges))
        note = {"word": w["w"], "source_start_s": round(ws, 3), "source_end_s": round(we, 3)}
        if overlap <= 1e-4:
            flagged.append({**note, "reason": "word_removed_by_cut"})
            continue
        start, end = keep_ranges[idx]
        if ws < start - 1e-4 or we > end + 1e-4:
            flagged.append({**note, "range": [round(start, 3), round(end, 3)],
                            "reason": "word_straddles_cut_boundary"})
        mapped.append({
            **w, "src_s": ws, "src_e": we, "range_idx": idx,
            "s": offsets[idx] + max(ws, start) - start,
            "e": offsets[idx] + min(we, end) - start,
        })
    return mapped, flagged


def _thai_len(text: str) -> int:
    return len(THAI_CHAR.findall(text))


def _tokenize_thai_words(text: str) -> list[str]:
    if _pythai_tokenize is not None:
        return [t for t in _pythai_tokenize(text, engine="newmm", keep_whitespace=True) if t]
    return [t for t in re.split(r"(\s+)", text) if t]


def wrap_lines(text: str, max_line_chars: int = MAX_CHARS, max_lines: int = MAX_LINES) -> str:
    """Wrap at Thai word boundaries without inserting spaces between Thai characters."""
    clean = " ".join(text.replace("\r\n", "\n").split("\n")).strip()
    if _thai_len(clean) <= max_line_chars:
        return clean
    tokens = _tokenize_thai_words(clean)
    lines: list[str] = []
    cur = ""
    for tok in tokens:
        if cur and _thai_len(cur + tok) > max_line_chars and len(lines) < max_lines - 1:
            lines.append(cur.strip())
            cur = tok.lstrip()
        else:
            cur += tok
    if cur.strip():
        lines.append(cur.strip())
    return "\n".join(lines[:max_lines])


def _should_break_cue(cur: list[dict[str, Any]], nxt: dict[str, Any], max_chars: int, max_seconds: float) -> bool:
    if nxt.get("range_idx") != cur[-1].get("range_idx"):
        return True
    if nxt.get("seg") != cur[-1].get("seg"):
        return True
    if float(nxt["s"]) - float(cur[-1]["e"]) >= PAUSE_BREAK_S:
        return True
    if float(nxt["s"]) - float(cur[0]["s"]) > max_seconds:
        return True
    return w2s.nchars(w2s.join_words(cur + [nxt])) > max_chars


def build_thai_srt(
    data: dict[str, Any],
    keep_ranges: list[tuple[float, float]] | None = None,
    fps: float = 60.0,
    max_chars: int = MAX_CHARS,
    max_seconds: float = MAX_SECONDS,
    max_cps: float = MAX_CPS,
    min_word_prob: float = MIN_WORD_PROB,
    min_logprob: float = w2s.MIN_LOGPROB,
) -> tuple[str, dict[str, Any]]:
    """Convert timestamped ASR JSON -> (srt_text, report_dict) offline."""
    segments, raw_words = load_words_and_segments(data)
    kept = normalize_keep_ranges(keep_ranges)
    review: list[dict[str, Any]] = []

    skipped_segs: dict[Any, dict[str, Any]] = {}
    for seg in segments:
        reason = w2s.suspect_segment({**seg, "text": str(seg.get("text") or "")}, min_logprob)
        if reason == "stock phrase":
            # A creator's real outro says these too: keep the speech, ask for a listen.
            review.append({
                "segment_id": seg.get("id"),
                "source_start_s": seg.get("start"),
                "source_end_s": seg.get("end"),
                "text": seg.get("text", ""),
                "reason": "stock_phrase_kept_confirm_by_ear",
            })
        elif reason:
            sid = seg.get("id")
            rec = {
                "segment_id": sid,
                "source_start_s": seg.get("start"),
                "source_end_s": seg.get("end"),
                "text": seg.get("text", ""),
                "reason": f"suspect_segment: {reason}",
            }
            skipped_segs[sid] = rec
            review.append(rec)

    active_words = [
        w for w in raw_words
        if w.get("seg") not in skipped_segs and str(w.get("w", "")).strip()
    ]
    mapped_words, straddling = map_words_to_keep_ranges(active_words, kept)
    review.extend(straddling)

    # Group words into cues without crossing segment, range, pause, duration, or char limits.
    groups: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    for w in mapped_words:
        if cur and _should_break_cue(cur, w, max_chars=max_chars, max_seconds=max_seconds):
            groups.append(cur)
            cur = []
        cur.append(w)
    if cur:
        groups.append(cur)

    # Convert to timeline frames (monotonic, 2-frame gap, clamped to max_seconds).
    max_f = int(round(max_seconds * fps))
    min_f = int(round(MIN_SECONDS * fps))
    rows: list[dict[str, Any]] = []
    for grp in groups:
        s_f = int(round(float(grp[0]["s"]) * fps))
        e_f = int(round(float(grp[-1]["e"]) * fps))
        e_f = min(max(e_f, s_f + min_f), s_f + max_f)
        text = wrap_lines(w2s.join_words(grp), max_line_chars=max_chars, max_lines=MAX_LINES)
        rows.append({
            "start_f": s_f,
            "end_f": e_f,
            "src_s": round(float(grp[0].get("src_s", grp[0]["s"])), 3),
            "src_e": round(float(grp[-1].get("src_e", grp[-1]["e"])), 3),
            "text": text,
            "words": grp,
        })

    for i in range(len(rows) - 1):
        rows[i]["end_f"] = min(rows[i]["end_f"], rows[i + 1]["start_f"] - GAP_FRAMES)
    for row in rows:
        if row["end_f"] <= row["start_f"] and row["text"]:
            review.append({"source_start_s": row["src_s"], "text": row["text"],
                           "reason": "cue_dropped_no_room_before_next"})
    rows = [r for r in rows if r["end_f"] > r["start_f"] and r["text"]]

    lines: list[str] = []
    for idx, r in enumerate(rows, start=1):
        dur_s = (r["end_f"] - r["start_f"]) / fps
        chars = w2s.nchars(r["text"])
        cps = chars / dur_s if dur_s > 0 else 0.0
        for w in r["words"]:
            prob = w.get("prob")
            if prob is not None and float(prob) < min_word_prob:
                review.append({
                    "cue": idx,
                    "source_start_s": round(float(w.get("src_s", w["s"])), 3),
                    "word": w["w"],
                    "prob": round(float(prob), 3),
                    "reason": f"low_word_prob ({float(prob):.3f} < {min_word_prob})",
                })
        if cps > max_cps:
            review.append({
                "cue": idx,
                "source_start_s": r["src_s"],
                "text": r["text"],
                "cps": round(cps, 2),
                "reason": f"reading_speed_high ({cps:.1f} > {max_cps} chars/s)",
            })
        lines.extend([
            str(idx),
            f"{w2s.fmt(r['start_f'], fps)} --> {w2s.fmt(r['end_f'], fps)}",
            r["text"],
            "",
        ])

    srt_text = "\n".join(lines)
    lint_problems = [
        {"cue": cue_idx, "message": msg}
        for cue_idx, msg in caption_lint.lint(srt_text, max_chars=max_chars, max_seconds=max_seconds)
    ]
    report = {
        "cues": len(rows),
        "fps": fps,
        "keep_ranges": [[s, e] for s, e in kept],
        "tokenizer": "pythainlp:newmm" if _pythai_tokenize is not None else "fallback:whitespace",
        "safe_zone_9x16": SAFE_ZONE_9X16,
        "skipped_segments_count": len(skipped_segs),
        "review_count": len(review),
        "review": review,
        "lint_problems": lint_problems,
        "verified_on_real_audio": False,
        "verified_on_resolve": False,
    }
    return srt_text, report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("asr_json", type=pathlib.Path, help="Timestamped words JSON (asr_words_th.py or fulltext.py)")
    ap.add_argument("out_srt", type=pathlib.Path, help="Output UTF-8 SRT path (a folder with --clips)")
    ap.add_argument("--keep-ranges", type=pathlib.Path, help="Optional JSON list of kept [start_s, end_s] or {start_s, end_s}")
    ap.add_argument("--clips", type=pathlib.Path, help="vertical_batch.py plan JSON: one SRT per planned clip")
    ap.add_argument("--source-id", help="With --clips: only the clips of this source")
    ap.add_argument("--report", type=pathlib.Path, help="Optional JSON report path (default: <out_srt>.report.json)")
    ap.add_argument("--fps", type=float, default=60.0)
    ap.add_argument("--max-chars", type=int, default=MAX_CHARS)
    ap.add_argument("--max-seconds", type=float, default=MAX_SECONDS)
    ap.add_argument("--max-cps", type=float, default=MAX_CPS)
    ap.add_argument("--min-word-prob", type=float, default=MIN_WORD_PROB)
    ap.add_argument("--min-logprob", type=float, default=w2s.MIN_LOGPROB)
    args = ap.parse_args(argv)

    data = json.loads(args.asr_json.read_text(encoding="utf-8"))
    options = dict(
        fps=args.fps, max_chars=args.max_chars, max_seconds=args.max_seconds, max_cps=args.max_cps,
        min_word_prob=args.min_word_prob, min_logprob=args.min_logprob,
    )

    def write(out_srt: pathlib.Path, keep: Any, report_path: pathlib.Path | None = None) -> None:
        srt_text, report = build_thai_srt(data=data, keep_ranges=keep, **options)
        out_srt.parent.mkdir(parents=True, exist_ok=True)
        out_srt.write_text(srt_text, encoding="utf-8")
        report_path = report_path or out_srt.with_suffix(".report.json")
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(
            f"{out_srt.name}: {report['cues']} cue(s), {report['review_count']} review item(s), "
            f"{len(report['lint_problems'])} lint problem(s)"
        )

    if args.clips:
        if args.keep_ranges:
            ap.error("--clips and --keep-ranges cannot be combined")
        planned = json.loads(args.clips.read_text(encoding="utf-8"))["planned"]
        sources = {c["source_id"] for c in planned}
        if args.source_id:
            planned = [c for c in planned if c["source_id"] == args.source_id]
        elif len(sources) > 1:
            ap.error(f"the plan has several sources {sorted(sources)}; pass --source-id for this transcript")
        for clip in planned:
            write(args.out_srt / f"{clip['name']}.srt",
                  [(clip["start_frame"] / clip["fps"], clip["end_frame"] / clip["fps"])])
        return 0

    keep_raw = json.loads(args.keep_ranges.read_text(encoding="utf-8")) if args.keep_ranges else None
    write(args.out_srt, keep_raw, args.report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
