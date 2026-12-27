"""Offline unit tests for scripts/thai_srt_pipeline.py."""
from __future__ import annotations

import json
import pathlib

import pytest

from scripts import thai_srt_pipeline as tsp


def test_multi_keep_ranges_compact_timeline_and_straddle_review():
    data = {
        "segments": [{"id": 0, "start": 0.0, "end": 20.0, "avg_logprob": -0.2, "text": "ทดสอบ"}],
        "words": [
            {"w": "สวัสดี", "s": 1.0, "e": 1.5, "seg": 0, "prob": 0.95},
            {"w": "ทุกคน", "s": 1.5, "e": 2.0, "seg": 0, "prob": 0.92},
            {"w": "เงียบ", "s": 4.0, "e": 4.5, "seg": 0, "prob": 0.90},   # dropped (cut out)
            {"w": "ข้ามตัด", "s": 9.8, "e": 10.3, "seg": 0, "prob": 0.90},  # straddles 10.0 cut
            {"w": "กลับมา", "s": 10.5, "e": 11.0, "seg": 0, "prob": 0.91},
        ],
    }
    srt, report = tsp.build_thai_srt(
        data,
        keep_ranges=[{"start_s": 0.0, "end_s": 3.0}, {"start_s": 10.0, "end_s": 12.0}],
        fps=60.0,
    )
    assert report["cues"] == 2
    assert "สวัสดีทุกคน" in srt
    # The straddling word is kept (never drop speech) and flagged; it starts the second range.
    assert "ข้ามตัดกลับมา" in srt
    assert "เงียบ" not in srt
    # Second kept range [10,12] starts at 3.0 s on the cut timeline and ends the cue at 4.0 s.
    assert "00:00:03,000 --> 00:00:04,000" in srt
    assert any(r["reason"] == "word_removed_by_cut" and r["word"] == "เงียบ" for r in report["review"])
    assert any(r["reason"] == "word_straddles_cut_boundary" and r["word"] == "ข้ามตัด" for r in report["review"])
    assert report["safe_zone_9x16"]["subtitle_preset"] == "mitr-short"


def test_uncertain_words_and_suspect_segments_go_to_review_without_rewriting():
    data = {
        "segments": [
            {"id": 0, "start": 0.0, "end": 2.0, "avg_logprob": -2.5, "text": "ข้อความไม่ชัด"},
            {"id": 1, "start": 3.0, "end": 5.0, "avg_logprob": -0.2, "text": "สวัสดีครับ"},
        ],
        "words": [
            {"w": "ข้อความไม่ชัด", "s": 0.1, "e": 1.0, "seg": 0, "prob": 0.4},
            {"w": "สวัสดี", "s": 3.0, "e": 3.6, "seg": 1, "prob": 0.95},
            {"w": "ครับ", "s": 3.6, "e": 4.0, "seg": 1, "prob": 0.42},
        ],
    }
    srt, report = tsp.build_thai_srt(data, fps=60.0, min_word_prob=0.6)
    assert "ข้อความไม่ชัด" not in srt
    # Uncertain word stays intact (not guessed/rewritten) and is flagged in review!
    assert "สวัสดีครับ" in srt
    assert report["skipped_segments_count"] == 1
    assert any(r.get("reason", "").startswith("low_word_prob") and r.get("word") == "ครับ" for r in report["review"])


def test_fulltext_tuple_format_and_reading_speed_flag():
    data = {
        "segments": [
            {
                "id": 0,
                "start": 0.0,
                "end": 1.0,
                "avg_logprob": -0.1,
                "text": "พูดเร็วมากเลยนะ",
                "words": [["พูดเร็วมากเลยนะ", 0.0, 0.5, 0.9]],
            }
        ]
    }
    srt, report = tsp.build_thai_srt(data, fps=60.0, max_cps=18.0)
    # pythainlp may split the token into words; no text may be lost either way.
    spoken = "".join(body for _i, _s, _e, body in tsp.caption_lint.parse_srt(srt))
    assert spoken.replace("\n", "") == "พูดเร็วมากเลยนะ"
    assert any(r.get("reason", "").startswith("reading_speed_high") for r in report["review"])
    assert report["verified_on_real_audio"] is False
    assert report["verified_on_resolve"] is False


def test_cli_writes_srt_and_report(tmp_path: pathlib.Path):
    asr_p = tmp_path / "asr.json"
    keep_p = tmp_path / "kept.json"
    out_p = tmp_path / "clip.srt"
    asr_p.write_text(json.dumps({
        "segments": [{"id": 0, "start": 0.0, "end": 5.0, "avg_logprob": -0.2, "text": "โอเค"}],
        "words": [{"w": "โอเค", "s": 1.0, "e": 1.6, "seg": 0, "prob": 0.95}],
    }, ensure_ascii=False), encoding="utf-8")
    keep_p.write_text(json.dumps([[0.5, 2.5]]), encoding="utf-8")

    rc = tsp.main([str(asr_p), str(out_p), "--keep-ranges", str(keep_p), "--fps", "30"])
    assert rc == 0
    out_p = tmp_path / "clip.draft.srt"
    assert out_p.exists()
    rep = json.loads((tmp_path / "clip.draft.report.json").read_text(encoding="utf-8"))
    assert rep["cues"] == 1
    assert rep["lint_problems"] == []
    assert "00:00:00,500" in out_p.read_text(encoding="utf-8")


def test_normalize_keep_ranges_merges_and_validates():
    assert tsp.normalize_keep_ranges([[5.0, 8.0], [1.0, 3.0], [2.5, 4.0]]) == [(1.0, 4.0), (5.0, 8.0)]
    with pytest.raises(ValueError, match="end > start"):
        tsp.normalize_keep_ranges([[3.0, 3.0]])


def test_probability_comes_from_whisper_tokens_when_words_have_none():
    """`asr_words_th.py` keeps probability on segment tokens, not on the Thai words."""
    data = {
        "segments": [{"id": 0, "avg_logprob": -0.1, "words": [
            {"word": "สวัสดี", "start": 0.0, "end": 0.6, "p": 0.95},
            {"word": "ครับ", "start": 0.6, "end": 1.0, "p": 0.2},
        ]}],
        "words": [{"w": "สวัสดี", "s": 0.0, "e": 0.6, "seg": 0}, {"w": "ครับ", "s": 0.6, "e": 1.0, "seg": 0}],
    }
    _srt, report = tsp.build_thai_srt(data)
    assert [r["word"] for r in report["review"] if r["reason"].startswith("low_word_prob")] == ["ครับ"]


def test_one_srt_per_planned_vertical_clip(tmp_path: pathlib.Path):
    asr = tmp_path / "asr.json"
    asr.write_text(json.dumps({"words": [
        {"w": "หนึ่ง", "s": 11.0, "e": 11.5, "seg": 0}, {"w": "สอง", "s": 41.0, "e": 41.5, "seg": 1},
    ]}, ensure_ascii=False), encoding="utf-8")
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"planned": [
        {"name": "a_01_9x16", "source_id": "v1", "fps": 60, "start_frame": 600, "end_frame": 1800},
        {"name": "b_02_9x16", "source_id": "v1", "fps": 60, "start_frame": 2400, "end_frame": 3600},
    ]}), encoding="utf-8")
    out = tmp_path / "srt"
    assert tsp.main([str(asr), str(out), "--clips", str(plan), "--fps", "60"]) == 0
    for name, text in (("a_01_9x16", "หนึ่ง"), ("b_02_9x16", "สอง")):
        srt = (out / f"{name}.draft.srt").read_text(encoding="utf-8")
        assert text in srt and "00:00:01,000 --> 00:00:01,500" in srt


def test_zero_length_word_is_kept_not_reported_as_cut():
    data = {"words": [{"w": "มาก", "s": 1.0, "e": 1.4, "seg": 0}, {"w": "นะ", "s": 1.4, "e": 1.4, "seg": 0}]}
    srt, report = tsp.build_thai_srt(data, keep_ranges=[[0.0, 5.0]])
    assert "มากนะ" in srt
    assert report["review"] == []


def test_stock_phrase_is_kept_and_flagged_but_low_confidence_is_still_skipped():
    data = {
        "segments": [
            {"id": 0, "avg_logprob": -0.4, "text": "กดติดตามแล้ว"},
            {"id": 1, "avg_logprob": -2.0, "text": "มั่ว"},
        ],
        "words": [{"w": "กดติดตาม", "s": 1.0, "e": 1.8, "seg": 0}, {"w": "มั่ว", "s": 3.0, "e": 3.5, "seg": 1}],
    }
    srt, report = tsp.build_thai_srt(data)
    assert "กดติดตาม" in srt and "มั่ว" not in srt
    assert report["review"][0]["reason"] == "stock_phrase_kept_confirm_by_ear"


def test_spaces_between_thai_tokens_are_removed_before_word_splitting():
    chars = [(c, 0.0, 0.1) for c in "ประชา สัมพันธ์ content ใน"]
    assert "".join(c[0] for c in tsp.asr_words_th.drop_thai_spaces(chars)) == "ประชาสัมพันธ์ content ใน"


def _data(words):
    return {
        "segments": [{"id": 0, "start": 0.0, "end": 60.0, "avg_logprob": -0.2, "text": "x"}],
        "words": [{"w": w, "s": s, "e": e, "seg": 0, "prob": 0.9} for w, s, e in words],
    }


def _bodies(srt):
    return [body.replace("\n", "") for _i, _s, _e, body in tsp.caption_lint.parse_srt(srt)]


def test_numbers_compounds_and_names_are_not_split_across_cues():
    words = [("จะ", 0.0, 0.3), ("มี", 0.3, 0.6), ("คน", 0.6, 0.9), ("สองพันสี่", 0.9, 1.4), ("ร้อย", 1.4, 1.8),
             ("ยอด", 2.6, 2.9), ("ผู้", 2.9, 3.2), ("ติดตาม", 3.2, 3.8), ("ของ", 3.8, 4.0),
             ("เก", 4.0, 4.3), ("ที้", 4.3, 4.6)]
    bodies = _bodies(tsp.build_thai_srt(_data(words), terms=("เกที้",))[0])
    for whole in ("สองพันสี่ร้อย", "ยอดผู้ติดตาม", "เกที้"):
        assert any(whole in b for b in bodies), (whole, bodies)


def test_counting_is_not_glued_into_one_number():
    units = tsp.glue_units([{"w": w, "s": i, "e": i + 0.5} for i, w in enumerate(["1", "2", "สอง", "สาม"])], ())
    assert [u["w"] for u in units] == ["1", "2", "สอง", "สาม"]


def test_flash_cue_merges_with_neighbour_and_is_reported_when_over_limit():
    words = [("สวัสดีทุกคนครับ", 0.0, 1.2), ("เลย", 1.6, 1.7), ("ขอบคุณมากมาย", 1.75, 2.6)]
    srt, report = tsp.build_thai_srt(_data(words))
    assert all(e - s >= tsp.FLASH_S for _i, s, e, _b in tsp.caption_lint.parse_srt(srt))
    assert "".join(_bodies(srt)) == "สวัสดีทุกคนครับเลยขอบคุณมากมาย"
    assert any(r["reason"].startswith("over_char_limit") for r in report["review"])


def test_unrecovered_retry_range_is_listed_for_review():
    data = _data([("ครับ", 0.0, 0.5)])
    data["retries"] = [{"start": 10.0, "end": 20.0, "unrecovered": [[12.0, 20.0]]}]
    review = tsp.build_thai_srt(data)[1]["review"]
    assert any(r["reason"].startswith("speech_not_recovered") and r["source_end_s"] == 20.0 for r in review)


def test_long_wordless_stretch_is_listed_even_without_a_suspect_segment():
    data = _data([("ครับ", 0.5, 1.0), ("ค่ะ", 9.0, 9.5)])
    data["duration"] = 20.0
    gaps = [(r["source_start_s"], r["source_end_s"]) for r in tsp.build_thai_srt(data)[1]["review"]
            if r["reason"] == "no_words_check_if_speech"]
    assert gaps == [(1.0, 9.0), (9.5, 20.0)]


LATIN_WORDS = [("ครับ", 0.0, 0.5), ("leave", 0.6, 0.7), ("my", 0.7, 0.8), ("VTuber", 0.8, 1.2), ("ค่ะ", 1.3, 1.8)]


def test_latin_text_is_kept_by_default_and_always_listed():
    srt, report = tsp.build_thai_srt(_data(LATIN_WORDS))
    assert "leave" in srt and report["status"] == "draft_needs_human_review"
    assert [r["text"] for r in report["review"] if r["reason"] == "latin_text_confirm_by_ear"] == ["leave my VTuber"]


def test_drop_latin_removes_only_unlisted_words_and_still_lists_them():
    srt, report = tsp.build_thai_srt(_data(LATIN_WORDS), drop_latin=True, keep_latin=("vtuber",))
    assert "leave" not in srt and "VTuber" in srt
    reasons = {r["text"]: r["reason"] for r in report["review"] if r["reason"].startswith("latin")}
    assert reasons == {"leave my": "latin_text_dropped_confirm_by_ear", "VTuber": "latin_text_confirm_by_ear"}


def test_cli_marks_output_as_draft_and_writes_listen_list(tmp_path, capsys):
    asr = tmp_path / "a.json"
    asr.write_text(json.dumps(_data(LATIN_WORDS)), encoding="utf-8")
    assert tsp.main([str(asr), str(tmp_path / "clip.srt")]) == 0
    assert (tmp_path / "clip.draft.srt").exists() and not (tmp_path / "clip.srt").exists()
    assert "leave my VTuber" in (tmp_path / "clip.draft.review.txt").read_text(encoding="utf-8")
    assert "DRAFT, needs human review" in capsys.readouterr().out
    assert tsp.draft_path(tmp_path / "clip.draft.srt").name == "clip.draft.srt"


def test_clips_mode_does_not_list_speech_outside_the_clip_as_removed(tmp_path):
    data = _data([("ก่อน", 1.0, 1.5), ("คร่อม", 9.8, 10.4), ("ใน", 11.0, 11.5), ("หลัง", 40.0, 40.5)])
    asr, plan = tmp_path / "a.json", tmp_path / "plan.json"
    asr.write_text(json.dumps(data), encoding="utf-8")
    plan.write_text(json.dumps({"planned": [
        {"name": "c", "source_id": "v", "start_frame": 600, "end_frame": 1800, "fps": 60}]}), encoding="utf-8")
    assert tsp.main([str(asr), str(tmp_path / "out"), "--clips", str(plan)]) == 0
    review = json.loads((tmp_path / "out" / "c.draft.report.json").read_text(encoding="utf-8"))["review"]
    reasons = [r["reason"] for r in review]
    assert "word_removed_by_cut" not in reasons
    assert "word_straddles_cut_boundary" in reasons


def test_minimum_cue_length_never_runs_past_the_cut_picture():
    data = {"duration": 30.0, "segments": [{"id": 0, "start": 19.9, "end": 19.96, "text": "โอเค",
                                            "words": [{"word": "โอเค", "start": 19.9, "end": 19.96,
                                                       "probability": 0.99}]}]}
    srt, report = tsp.build_thai_srt(data, keep_ranges=[(10.0, 20.0)], fps=60.0)
    assert "00:00:09,500 --> 00:00:10,000" in srt
    assert any(r["reason"] == "cue_moved_to_fit_clip_end_check_timing" for r in report["review"])
