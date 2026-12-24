import pytest

np = pytest.importorskip("numpy")  # the ASR venv has numpy; the base test env may not

from scripts import ctc_align_srt as m


def _logp(frames, vocab=6):
    """One dominant label per frame."""
    p = np.full((len(frames), vocab), 0.01)
    p[np.arange(len(frames)), frames] = 1 - 0.01 * (vocab - 1)
    return np.log(p)


def test_viterbi_finds_cues_and_skips_uncaptioned_speech():
    # blank=0; cue A = 1,2; labels 3,4 are spoken but not captioned; cue B = 5,1
    frames = [0, 0, 1, 0, 2, 0, 3, 3, 4, 4, 3, 0, 5, 5, 1, 0]
    a, b = m.viterbi(_logp(frames), [[1, 2], [5, 1]], 0)
    assert a[:2] == (2, 5) and b[:2] == (12, 15)
    assert a[2] > 0.9 and b[2] > 0.9


def test_viterbi_scores_wrong_text_low_and_keeps_empty_cue_unaligned():
    good, empty, bad = m.viterbi(_logp([0, 1, 2, 0, 0, 3, 4, 0]), [[1, 2], [], [5, 5]], 0)
    assert good[2] > 0.9 and empty is None and bad[2] < 0.35


def test_viterbi_repeated_character_needs_a_blank():
    (hit,) = m.viterbi(_logp([0, 1, 0, 1, 0]), [[1, 1]], 0)
    assert hit[:2] == (1, 4)


def test_viterbi_window_shorter_than_text_is_not_aligned():
    assert m.viterbi(_logp([1]), [[1, 2, 3]], 0) == [None]


def test_to_spoken_maps_latin_numbers_and_repetition():
    out = m.to_spoken("Girl 37 ช้าๆนะ", {"Girl": "เกิร์ล"}, tokenize=lambda s: s.split(" "),
                      number=lambda s: "<%s>" % s)
    assert out == "เกิร์ล <37> ช้าช้านะ"


def test_blocks_cover_every_cue_once_and_cut_at_the_widest_pause():
    cues = [(i * 10.0, i * 10.0 + 9, "x") for i in range(12)]
    cues[4] = (40.0, 45.0, "x")
    out = [list(b) for b in m.blocks(cues, 60)]
    assert [i for b in out for i in b] == list(range(12))
    assert out[0] == [0, 1, 2, 3, 4]


def test_retime_snaps_to_onset_caps_and_flags():
    cues = [(0.5, 1.0, "ก"), (3.0, 3.5, "ข"), (6.0, 6.4, "ค")]
    aligned = [(1.06, 1.5, 0.9), (4.0, 9.0, 0.1), None]
    rows, flags = m.retime(cues, aligned, [(1.0, 1.6)], 60, 10.0)
    assert rows[0][0] == 60                                    # onset, not aligned start - lead
    assert rows[1][0] == round((4.0 - m.LEAD) * 60)
    assert all(0 < e - s <= 90 for s, e, _ in rows)
    assert all(rows[i][1] <= rows[i + 1][0] for i in range(2))
    assert flags == [[], ["timing_weak"], ["not_aligned"]]


def test_speech_runs_and_uncovered():
    db = np.full(300, -80.0)
    db[50:100] = -20
    db[105:150] = -20
    db[200:203] = -20                                           # 30 ms blip
    runs = m.speech_runs(db, -40)
    assert runs == [(0.5, 1.5)]
    assert m.uncovered(runs, [(0.4, 0.9)]) == [(0.9, 1.5)]
    assert m.uncovered(runs, [(0.4, 1.3)]) == []


def test_gaps_and_similarity_expose_dropped_words():
    assert m.gaps_between([(2, 5, 0.9), None, (12, 15, 0.9)], 16) == [(0, 2), (5, 12), (15, 16)]
    assert m.similarity("วางตัว", "วาง ตัว") == 1.0
    assert m.similarity("เป็นมันนิกอลไป", "เป็น บรณิกอ ไป") < 0.8


def test_out_must_not_overwrite_input(tmp_path):
    srt = tmp_path / "a.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nก\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        m.main([str(tmp_path / "a.wav"), str(srt), "--out", str(srt)])


def test_viterbi_handles_more_states_than_int8_can_hold():
    frames = [0] + [1, 2, 0] * 60
    hits = m.viterbi(_logp(frames), [[1, 2]] * 60, 0)
    assert [h[:2] for h in hits] == [(1 + 3 * i, 3 + 3 * i) for i in range(60)]
