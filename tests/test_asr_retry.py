"""Offline tests for the automatic re-transcription of suspect segments."""
from __future__ import annotations

import pytest

from scripts import asr_words_th as asr


def _seg(start, end, text="ปกติ", logprob=-0.2, words=None):
    words = words if words is not None else [(text, start, end)]
    return {"id": 0, "start": start, "end": end, "text": text, "avg_logprob": logprob,
            "words": [{"word": w, "start": s, "end": e, "p": 0.9} for w, s, e in words]}


LOOP = "บ่อ" * 8


def test_recovered_speech_replaces_suspect_segment_without_neighbour_words():
    calls = []

    def run(start, end):
        calls.append((start, end))
        return [_seg(start, end, "x", words=[("ก่อน", 9.5, 9.8), ("หนึ่ง", 10.2, 11.0),
                                             ("สอง", 13.0, 13.5), ("หลัง", 16.1, 16.4)])]

    segs, log = asr.retry_suspects([_seg(0, 10, "ก่อน"), _seg(10, 16, LOOP), _seg(16, 20, "หลัง")], run)
    assert calls == [(9.5, 16.5)]
    assert [s["id"] for s in segs] == [0, 1, 2]
    assert segs[1]["text"] == "หนึ่งสอง"
    assert log[0]["status"] == "recovered" and log[0]["unrecovered"] == []


def test_still_suspect_or_silent_second_pass_is_reported_with_its_range():
    _, log = asr.retry_suspects([_seg(10, 30, LOOP)], lambda s, e: [_seg(10, 30, LOOP, words=[("บ่อ", 11, 12)])])
    assert log[0]["status"] == "failed" and log[0]["unrecovered"] == [[10, 30]]
    segs, log = asr.retry_suspects([_seg(10, 30, LOOP)], lambda s, e: [])
    assert log[0]["unrecovered"] == [[10, 30]] and segs[0]["text"] == LOOP
    _, log = asr.retry_suspects([_seg(10, 30, LOOP)], lambda s, e: [_seg(10, 12, "ครับ")])
    assert log[0]["status"] == "partial" and log[0]["unrecovered"] == [[12, 30]]


def test_normal_and_stock_phrase_segments_are_not_retried():
    def run(start, end):
        raise AssertionError("must not re-transcribe")

    segs, log = asr.retry_suspects([_seg(0, 3), _seg(3, 6, "ขอบคุณที่รับชม")], run)
    assert log == [] and len(segs) == 2


def test_fast_flag_selects_int8_and_default_is_unchanged():
    plain, fast = asr.parse_args(["a.wav", "o.json"]), asr.parse_args(["a.wav", "o.json", "--fast"])
    assert (plain.model, plain.compute_type) == ("large-v3-turbo", "float16")
    assert (fast.model, fast.compute_type) == ("large-v3-turbo", "int8_float16")
    with pytest.raises(SystemExit):
        asr.parse_args(["a.wav", "o.json", "--fast", "--model", "large-v3"])
