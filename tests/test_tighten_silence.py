"""Offline tests for scripts/tighten_silence.py (mock Resolve; never connects)."""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import thai_srt_pipeline as tsp  # noqa: E402
from scripts import tighten_silence as ts  # noqa: E402

PROJECT = "MCP_SMOKE_TEST"


def _fake_probe(_path: str):
    """Shape of `skills/ffmpeg-skill` probe()."""
    return {
        "duration": 30.0,
        "video": {"r_frame_rate": "60/1", "fps": 60.0, "start_time": 0.0},
        "audio": {"start_time": 0.0, "duration": 30.0},
    }


def _plan(words, silences, **kwargs):
    return ts.plan_silence_cuts(
        "dummy.mp4", words=words, detect_fn=lambda _p, _t, _m: silences, probe_fn=_fake_probe, **kwargs
    )


def _word(text, start, end, seg=0):
    return {"word": text, "start": start, "end": end, "seg": seg}


def test_margins_inside_sentence_and_long_silence_review():
    words = [_word("Hello", 0.5, 1.8), _word("world.", 3.1, 4.9), _word("Next", 7.1, 9.8), _word("end", 28.5, 29.9, 1)]
    plan = _plan(words, [(2.0, 3.0), (5.0, 7.0), (10.0, 28.0)])
    assert [(c["start"], c["end"], c["position"]) for c in plan["cuts"]] == [(5.35, 6.85, "sentence_end")]
    assert plan["skipped_mid_sentence"][0]["reason"] == "inside_sentence"
    assert plan["review_required_lifts"][0]["raw_start"] == 10.0
    assert plan["keep"] == [[0, 321], [411, 1800]]
    json.dumps(plan)


def test_thai_without_punctuation_cuts_between_segments_and_at_edges():
    words = [_word("สวัสดี", 3.0, 4.0, 0), _word("ครับ", 4.0, 5.0, 0),
             _word("วันนี้", 8.0, 9.0, 1), _word("มาเล่น", 11.0, 12.0, 1), _word("จบ", 25.0, 26.0, 2)]
    silences = [(0.0, 2.9), (5.0, 8.0), (9.0, 11.0), (27.0, 30.0)]
    plan = _plan(words, silences)
    assert [c["position"] for c in plan["cuts"]] == ["edge", "sentence_end", "edge"]
    assert [s["start"] for s in plan["skipped_mid_sentence"]] == [9.0]  # inside segment 1


def test_quiet_stretch_the_transcript_says_has_speech_is_not_cut():
    words = [_word("a", 0.0, 1.0, 0), _word("เบามาก", 6.0, 6.5, 1), _word("b", 12.0, 13.0, 2)]
    plan = _plan(words, [(4.0, 9.0)])
    assert plan["cuts"] == []
    assert plan["review_required_lifts"][0]["reason"] == "transcript_has_words_here_check_audio"


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_real_probe_and_detector_on_a_generated_clip(tmp_path: Path):
    clip = tmp_path / "s.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=10",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=10,volume=0:enable='between(t,3,6)'",
         "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(clip)],
        check=True,
    )
    plan = ts.plan_silence_cuts(clip)
    assert plan["fps"] == 30.0
    assert len(plan["keep"]) == 2
    assert plan["removed_seconds"] == pytest.approx(2.6, abs=0.2)


def test_plan_file_feeds_subtitle_times():
    """Silence plan -> SRT: words after the cut move earlier by exactly the removed frames."""
    words = [_word("สวัสดี", 3.0, 4.0, 0), _word("ครับ", 8.0, 9.0, 1)]
    plan = _plan(words, [(4.0, 8.0)])
    data = {"words": [{"w": w["word"], "s": w["start"], "e": w["end"], "seg": w["seg"]} for w in words]}
    srt, report = tsp.build_thai_srt(data, keep_ranges=json.loads(json.dumps(plan)), fps=plan["fps"])
    (start0, end0), (start1, _end1) = plan["keep"]
    assert "00:00:03,000 --> 00:00:04,000" in srt
    second = tsp.w2s.fmt(end0 - start0 + round(8.0 * 60) - start1, 60.0)
    assert f"{second} -->" in srt
    assert report["review"] == []


def test_apply_requires_project_flag(tmp_path):
    with pytest.raises(SystemExit):
        ts.main([str(tmp_path / "a.mp4"), "--apply"])


# --- mock Resolve ------------------------------------------------------------
class MPI:
    def __init__(self, path):
        self.path = path

    def GetName(self):
        return Path(self.path).name

    def GetClipProperty(self, key):
        return {"File Path": self.path, "Frames": "1800"}.get(key, "")


class Item:
    def __init__(self, mpi, start, end, record):
        self.mpi, self.start, self.end, self.record = mpi, start, end, record

    def GetName(self):
        return self.mpi.GetName()

    def GetStart(self):
        return self.record

    def GetEnd(self):
        return self.record + self.end - self.start

    def GetDuration(self):
        return self.end - self.start

    def GetSourceStartFrame(self):
        return self.start

    def GetSourceEndFrame(self):
        return self.end - 1

    def GetMediaPoolItem(self):
        return self.mpi


class Timeline:
    def __init__(self, project, name):
        self.project, self.name = project, name
        self.tracks = {"video": [[]], "audio": [[]], "subtitle": []}

    def GetName(self):
        return self.name

    def GetUniqueId(self):
        return self.name

    def GetStartFrame(self):
        return 216000

    def GetSetting(self, key):
        return "60" if key == "timelineFrameRate" else "1920"

    def GetTrackCount(self, kind):
        return len(self.tracks[kind])

    def GetItemListInTrack(self, kind, index):
        return list(self.tracks[kind][index - 1])

    def DuplicateTimeline(self, name):
        dup = Timeline(self.project, name)
        dup.tracks = copy.deepcopy(self.tracks)
        self.project.timelines.append(dup)
        return dup

    def DeleteClips(self, items):
        for kind in ("video", "audio"):
            self.tracks[kind] = [[i for i in track if i not in items] for track in self.tracks[kind]]
        return True


class Project:
    def __init__(self, source, ripple_audio=True):
        first = Timeline(self, "Orig")
        mpi = MPI(source)
        for kind in ("video", "audio"):
            first.tracks[kind][0].append(Item(mpi, 0, 1800, 216000))
        self.timelines, self.current = [first], first

    def GetName(self):
        return PROJECT

    def GetCurrentTimeline(self):
        return self.current

    def SetCurrentTimeline(self, tl):
        self.current = tl
        return True

    def GetTimelineCount(self):
        return len(self.timelines)

    def GetTimelineByIndex(self, index):
        return self.timelines[index - 1]

    def GetMediaPool(self):
        return self

    def AppendToTimeline(self, infos):
        for info in infos:
            for kind in ("video", "audio"):
                self.current.tracks[kind][0].append(
                    Item(info["mediaPoolItem"], info["startFrame"], info["endFrame"], info["recordFrame"]))
        return infos


class Resolve:
    def __init__(self, project):
        self.project = project

    def GetProjectManager(self):
        return self

    def GetCurrentProject(self):
        return self.project

    def SaveProject(self):
        return True


def _apply_setup(tmp_path):
    source = str(tmp_path / "src.mp4")
    project = Project(source)
    plan = {"source": source, "fps": 60.0, "total_frames": 1800, "keep": [[0, 321], [411, 1800]]}
    return project, Resolve(project), plan


def test_apply_rebuilds_only_the_copy(tmp_path):
    project, resolve, plan = _apply_setup(tmp_path)
    with pytest.raises(RuntimeError, match="expected 'OTHER'"):
        ts.apply_plan_to_variant(resolve, plan, project_name="OTHER")
    result = ts.apply_plan_to_variant(resolve, plan, project_name=PROJECT)
    assert result["verification"] == {"ok": True, "issues": []}
    original, variant = project.timelines
    assert variant.name == "Orig_tightened"
    assert [i.GetDuration() for i in original.GetItemListInTrack("video", 1)] == [1800]
    for kind in ("video", "audio"):
        assert [(i.GetStart(), i.GetDuration()) for i in variant.GetItemListInTrack(kind, 1)] == [
            (216000, 321), (216321, 1389)]


@pytest.mark.parametrize("damage,message", [
    (lambda tl, plan: tl.tracks["subtitle"].append([object()]), "exactly one clip"),
    (lambda tl, plan: tl.tracks["video"].append(list(tl.tracks["video"][0])), "exactly one clip"),
    (lambda tl, plan: plan.update(source="other.mp4"), "not the analysed file"),
    (lambda tl, plan: plan.update(fps=30.0), "fps"),
    (lambda tl, plan: setattr(tl.tracks["video"][0][0], "start", 100), "already trimmed"),
])
def test_apply_refuses_timelines_it_would_damage(tmp_path, damage, message):
    project, resolve, plan = _apply_setup(tmp_path)
    damage(project.timelines[0], plan)
    with pytest.raises(RuntimeError, match=message):
        ts.apply_plan_to_variant(resolve, plan, project_name=PROJECT)
    assert len(project.timelines) == 1


def test_apply_accepts_whole_clip_when_container_outlasts_video(tmp_path):
    project, resolve, plan = _apply_setup(tmp_path)
    plan["total_frames"] = 1840  # audio runs past the 1800 video frames
    result = ts.apply_plan_to_variant(resolve, plan, project_name=PROJECT)
    assert result["verification"]["ok"], result["verification"]


def test_apply_refuses_to_reuse_an_existing_variant_name(tmp_path):
    project, resolve, plan = _apply_setup(tmp_path)
    ts.apply_plan_to_variant(resolve, plan, project_name=PROJECT)
    project.current = project.timelines[0]
    with pytest.raises(RuntimeError, match="already exists"):
        ts.apply_plan_to_variant(resolve, plan, project_name=PROJECT)


def test_pauses_split_by_a_click_leave_no_silent_sliver():
    plan = _plan(None, [(25.0, 27.0), (27.003, 30.0)])
    assert plan["keep"] == [[0, 1515]]


def test_source_start_one_frame_low_needs_left_offset_to_agree():
    class Low:
        def __init__(self, left):
            self.left = left

        def GetSourceStartFrame(self):
            return 16377

        def GetLeftOffset(self):
            return self.left

    assert ts._starts_at(Low(16378), 16378)
    assert not ts._starts_at(Low(16377), 16378)
    assert not ts._starts_at(Low(16379), 16379)


def test_cuts_removing_less_than_the_minimum_are_skipped_and_counted():
    words = [_word("a.", 0.0, 1.0), _word("b.", 4.0, 5.0), _word("c.", 8.0, 9.0), _word("d", 29.0, 30.0)]
    silences = [(2.0, 2.79), (6.0, 6.8), (10.0, 11.0)]  # 0.5 s of margins: removes 0.29, 0.3, 0.5
    plan = _plan(words, silences)
    assert [c["duration"] for c in plan["cuts"]] == [0.3, 0.5]
    assert plan["skipped_short_count"] == 1
    assert plan["skipped_short"][0]["raw_start"] == 2.0
    assert plan["removed_seconds"] == pytest.approx(0.8)

    everything = _plan(words, silences, min_cut=0.0)
    assert everything["cut_count"] == 3 and everything["skipped_short_count"] == 0


def test_min_cut_option_reaches_the_plan(tmp_path, monkeypatch, capsys):
    seen = {}

    def fake_plan(_source, **kwargs):
        seen.update(kwargs)
        return {"keep": []}

    monkeypatch.setattr(ts, "plan_silence_cuts", fake_plan)
    assert ts.main(["x.mp4", "--min-cut", "0.5"]) == 0 and seen["min_cut"] == 0.5
    with pytest.raises(SystemExit):
        ts.main(["x.mp4", "--min-cut", "-1"])
