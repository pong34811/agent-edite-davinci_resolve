"""Offline unit tests for scripts/highlight/vertical_batch.py (with mock Resolve API)."""
from __future__ import annotations

import importlib.util
import json
import pathlib
import sys
from unittest import mock

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
VB_PATH = ROOT / "scripts" / "highlight" / "vertical_batch.py"


def _load_vb():
    spec = importlib.util.spec_from_file_location("highlight_vertical_batch_test", VB_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["highlight_vertical_batch_test"] = mod
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------
# Minimal mock Resolve objects for offline --apply verification
# ---------------------------------------------------------------------------
class _FakeClip:
    def __init__(self, path: str, audio_ch: str = "2"):
        self._path = path
        self._audio_ch = audio_ch

    def GetClipProperty(self, key: str):
        if key == "File Path":
            return self._path
        if key == "Audio Ch":
            return self._audio_ch
        return ""


class _FakeItem:
    end_offset = 0
    duration_offset = 0

    def __init__(self, start_f: int, end_f: int):
        self._s = start_f
        self._e = end_f
        self.props: dict[str, float] = {}

    def GetSourceStartFrame(self):
        return self._s

    def GetSourceEndFrame(self):
        return self._e + self.end_offset

    def GetDuration(self):
        return self._e - self._s + self.duration_offset

    def SetProperty(self, k: str, v):
        self.props[k] = float(v)
        return True

    def GetProperty(self, k: str):
        return self.props.get(k)


class _FakeTimeline:
    def __init__(self, name: str, reject_setting: str | None = None, start_frame: int = 216000):
        self._name = name
        self._reject = reject_setting
        self._start_frame = start_frame
        self.settings: dict[str, str] = {"useCustomSettings": "0"}
        self.tracks: dict[tuple[str, int], list[_FakeItem]] = {}
        self.setting_calls: list[tuple[str, str]] = []

    def GetName(self):
        return self._name

    def GetStartFrame(self):
        return self._start_frame

    def SetSetting(self, k: str, v: str):
        self.setting_calls.append((k, str(v)))
        if k == self._reject or (k == "timelineFrameRate" and str(v).endswith(".0")):
            return False  # live Resolve 21.2 refuses "30.0"
        self.settings[k] = str(v)
        return True

    def GetSetting(self, k: str):
        return self.settings.get(k, "")

    def GetItemListInTrack(self, kind: str, idx: int):
        return list(self.tracks.get((kind, idx), []))


class _FakeFolder:
    def __init__(self, clips=None, subs=None):
        self._clips = list(clips or [])
        self._subs = list(subs or [])

    def GetClipList(self):
        return list(self._clips)

    def GetSubFolderList(self):
        return list(self._subs)


class _FakeMediaPool:
    def __init__(self, project, root_clips=None, allow_import=True):
        self._project = project
        self._root = _FakeFolder(clips=root_clips)
        self._allow_import = allow_import
        self.imported: list[str] = []
        self.appended: list[dict] = []

    def GetRootFolder(self):
        return self._root

    def ImportMedia(self, paths):
        if not self._allow_import:
            return []
        self.imported.extend(paths)
        clips = [_FakeClip(p) for p in paths]
        self._root._clips.extend(clips)
        return clips

    def CreateEmptyTimeline(self, name: str):
        tl = _FakeTimeline(name, reject_setting=self._project.reject_setting)
        self._project.timelines.append(tl)
        return tl

    def AppendToTimeline(self, infos):
        self.appended.extend(infos)
        tl = self._project.current_timeline
        out = []
        for info in infos:
            it = _FakeItem(info["startFrame"], info["endFrame"])
            tl.tracks.setdefault(("video", 1), []).append(it)
            tl.tracks.setdefault(("audio", 1), []).append(_FakeItem(info["startFrame"], info["endFrame"]))
            out.append(it)
        return out


class _FakeProject:
    def __init__(self, name: str, root_clips=None, reject_setting: str | None = None):
        self._name = name
        self.reject_setting = reject_setting
        self.timelines: list[_FakeTimeline] = []
        self.current_timeline: _FakeTimeline | None = None
        self.mp = _FakeMediaPool(self, root_clips=root_clips)

    def GetName(self):
        return self._name

    def GetMediaPool(self):
        return self.mp

    def GetTimelineCount(self):
        return len(self.timelines)

    def GetTimelineByIndex(self, idx: int):
        return self.timelines[idx - 1]

    def SetCurrentTimeline(self, tl):
        self.current_timeline = tl
        return True


class _FakePM:
    def __init__(self, project: _FakeProject):
        self._project = project
        self.saved = 0

    def GetCurrentProject(self):
        return self._project

    def SaveProject(self):
        self.saved += 1
        return True


class _FakeResolve:
    def __init__(self, project: _FakeProject):
        self.pm = _FakePM(project)

    def GetProjectManager(self):
        return self.pm


# ---------------------------------------------------------------------------
# Planning tests
# ---------------------------------------------------------------------------
def test_format_vertical_name_and_sanitization():
    vb = _load_vb()
    assert vb.format_vertical_name("ช็อตฮาสุด", 1) == "ช็อตฮาสุด_01_9x16"
    assert vb.format_vertical_name('ตกใจ: "เฮ้ย?"', 12) == "ตกใจ เฮ้ย_12_9x16"
    out = vb.format_vertical_name("ก" * 80, 3, limit=60)
    assert out.endswith("_03_9x16")
    assert len(out) <= 60


def test_duration_validation_skips_bad_and_keeps_valid():
    vb = _load_vb()
    cands = [
        {"id": "short", "source_id": "v1", "title_th": "สั้นเกิน", "start_s": 0.0, "end_s": 10.0},
        {"id": "ok15", "source_id": "v1", "title_th": "พอดี15", "start_s": 20.0, "end_s": 35.0},
        {"id": "ok60", "source_id": "v1", "title_th": "พอดี60", "start_s": 40.0, "end_s": 100.0},
        {"id": "long", "source_id": "v1", "title_th": "ยาวเกิน", "start_s": 110.0, "end_s": 180.0},
    ]
    plan = vb.plan_vertical_batch(cands)
    assert plan["mode"] == "dry-run"
    assert [p["candidate_id"] for p in plan["planned"]] == ["ok15", "ok60"]
    assert [p["name"] for p in plan["planned"]] == ["พอดี15_02_9x16", "พอดี60_03_9x16"]
    assert plan["summary"]["needs_framing_review"] == 2
    assert all(p["framing_status"] == "needs_framing_review" for p in plan["planned"])


def test_sentence_boundary_check_with_and_without_transcript():
    vb = _load_vb()
    sents = [
        {"start": 10.0, "end": 18.0, "text": "ประโยคแรก"},
        {"start": 20.0, "end": 32.0, "text": "ประโยคสอง"},
        {"start": 35.0, "end": 42.0, "text": "ประโยคสาม"},
    ]
    cands = [
        {"id": "mid_in", "source_id": "v1", "title_th": "ตัดกลางหัว", "start_s": 12.0, "end_s": 33.0},
        {"id": "mid_out", "source_id": "v1", "title_th": "ตัดกลางท้าย", "start_s": 9.0, "end_s": 38.0},
        {"id": "clean", "source_id": "v1", "title_th": "ขอบตรง", "start_s": 10.0, "end_s": 32.0},
        {"id": "no_tx", "source_id": "v2", "title_th": "ไม่มีซับ", "start_s": 5.0, "end_s": 25.0},
    ]
    plan = vb.plan_vertical_batch(cands, transcripts_by_source={"v1": sents, "v2": None})
    assert [p["candidate_id"] for p in plan["planned"]] == ["clean", "no_tx"]
    assert plan["planned"][0]["sentence_check"] == "ok"
    assert plan["planned"][1]["sentence_check"] == "skipped_no_transcript"


def test_focus_plan_from_plan_p2_focus_and_review_flag(tmp_path: pathlib.Path):
    vb = _load_vb()
    fp = tmp_path / "focus.json"
    fp.write_text(json.dumps({
        "targets": [{"name": "v1", "union_box": [0.10, 0.50, 0.30, 1.00]}]
    }), encoding="utf-8")
    fmap = vb.load_focus_plan(fp)
    assert fmap["v1"] == pytest.approx((0.20, 0.75))

    cands = [
        {"id": "c1", "source_id": "v1", "title_th": "มีโฟกัส", "start_s": 10.0, "end_s": 30.0},
        {"id": "c2", "source_id": "v2", "title_th": "ไม่มีโฟกัส", "start_s": 10.0, "end_s": 30.0},
    ]
    plan = vb.plan_vertical_batch(cands, focus_map=fmap)
    p1, p2 = plan["planned"]
    assert p1["framing_status"] == "focused"
    assert p1["layout"]["focus"] == {"x": 0.2, "y": 0.75}
    assert p1["layout"]["crop"]["x"] == pytest.approx(80.25, abs=0.01)  # 0.2*1920 - 607.5/2
    assert p2["framing_status"] == "needs_framing_review"
    assert p2["layout"]["focus"] == {"x": 0.5, "y": 0.5}
    assert plan["summary"]["needs_framing_review"] == 1


def test_layout_preserves_aspect_ratio_and_rejects_stretch():
    vb = _load_vb()
    lay = vb.compute_layout(1920, 1080, mode="crop-fill")
    assert lay["stretch_ratio"] == pytest.approx(1.0, abs=1e-4)
    assert lay["resolve_props"]["ZoomX"] == pytest.approx(lay["resolve_props"]["ZoomY"], abs=1e-6)
    with pytest.raises(ValueError, match="stretched"):
        vb.compute_layout(1920, 1080, scale_x=1.0, scale_y=1.5)


def test_idempotent_rerun_skips_existing_and_duplicate_ranges():
    vb = _load_vb()
    inv = {"v1": {"source_id": "v1", "fps": 60, "width": 1920, "height": 1080, "file": "live.mp4"}}
    cands = [
        {"id": "c1", "source_id": "v1", "title_th": "ช็อตแรก", "start_s": 10.0, "end_s": 30.0},
        {"id": "c2", "source_id": "v1", "title_th": "ช็อตซ้ำช่วง", "start_s": 10.0, "end_s": 30.0},
        {"id": "c3", "source_id": "v1", "title_th": "ช็อตใหม่", "start_s": 40.0, "end_s": 65.0},
    ]
    first = vb.plan_vertical_batch(cands, inventory=inv)
    assert [p["name"] for p in first["planned"]] == ["ช็อตแรก_01_9x16", "ช็อตใหม่_03_9x16"]
    existing = {p["name"] for p in first["planned"]}
    second = vb.plan_vertical_batch(cands, inventory=inv, existing_names=existing)
    assert second["planned"] == []
    assert second["summary"]["skipped"] == 3


# ---------------------------------------------------------------------------
# Mock Resolve --apply tests
# ---------------------------------------------------------------------------
def test_apply_requires_matching_project():
    vb = _load_vb()
    proj = _FakeProject("OTHER_PROJECT")
    res = _FakeResolve(proj)
    plan = vb.plan_vertical_batch(
        [{"id": "c1", "source_id": "v1", "title_th": "ทดสอบ", "start_s": 10, "end_s": 30}],
        inventory={"v1": {"source_id": "v1", "fps": 60, "width": 1920, "height": 1080, "file": r"C:\v\a.mp4"}},
    )
    with pytest.raises(SystemExit, match="requires --project"):
        vb._apply_plan_to_resolve(plan, expected_project=None, resolve=res)
    with pytest.raises(SystemExit, match="does not match"):
        vb._apply_plan_to_resolve(plan, expected_project="TARGET_PROJECT", resolve=res)
    assert res.pm.saved == 0


def test_apply_inserts_video_audio_sets_custom_settings_and_verifies():
    vb = _load_vb()
    src = r"C:\footage\live.mp4"
    proj = _FakeProject("MY_JOB", root_clips=[])
    res = _FakeResolve(proj)
    hook = mock.Mock()
    plan = vb.plan_vertical_batch(
        [{"id": "c1", "source_id": "v1", "title_th": "คลิปแรก", "start_s": 10.0, "end_s": 30.0, "focus_x": 0.25, "focus_y": 0.6}],
        inventory={"v1": {"source_id": "v1", "fps": 60, "width": 1920, "height": 1080, "file": src}},
    )
    out = vb._apply_plan_to_resolve(plan, expected_project="MY_JOB", resolve=res, backup_hook=hook)
    hook.assert_called_once_with(res, proj)
    assert out["summary"]["applied"] == 1
    assert out["planned"][0]["status"] == "applied"
    assert proj.mp.imported == [src]
    assert res.pm.saved == 1

    tl = proj.timelines[0]
    # useCustomSettings must be enabled first before resolution settings.
    assert tl.setting_calls[0] == ("useCustomSettings", "1")
    assert tl.GetSetting("timelineResolutionWidth") == "1080"
    assert tl.GetSetting("timelineResolutionHeight") == "1920"
    # Verify recordFrame uses tl.GetStartFrame() (01:00:00:00 @ 60fps = 216000), not hardcoded 0.
    assert proj.mp.appended[0]["recordFrame"] == 216000
    assert len(tl.GetItemListInTrack("video", 1)) == 1
    assert len(tl.GetItemListInTrack("audio", 1)) == 1
    v0 = tl.GetItemListInTrack("video", 1)[0]
    assert (v0.GetSourceStartFrame(), v0.GetSourceEndFrame()) == (600, 1800)
    assert v0.props["ZoomX"] == pytest.approx(v0.props["ZoomY"])


def test_apply_detects_incomplete_existing_without_deleting_and_skips_complete():
    vb = _load_vb()
    src = r"C:\footage\live.mp4"
    proj = _FakeProject("MY_JOB", root_clips=[_FakeClip(src)])
    plan = vb.plan_vertical_batch(
        [
            {"id": "c1", "source_id": "v1", "title_th": "ครบแล้ว", "start_s": 10.0, "end_s": 30.0},
            {"id": "c2", "source_id": "v1", "title_th": "ค้างอยู่", "start_s": 40.0, "end_s": 60.0},
            {"id": "c3", "source_id": "v1", "title_th": "เฟรมผิด", "start_s": 70.0, "end_s": 90.0},
        ],
        inventory={"v1": {"source_id": "v1", "fps": 60, "width": 1920, "height": 1080, "file": src}},
    )
    # Pre-create one complete timeline, one empty timeline, and one with wrong Zoom/Pan.
    complete_tl = _FakeTimeline("ครบแล้ว_01_9x16")
    complete_tl.settings.update({"timelineResolutionWidth": "1080", "timelineResolutionHeight": "1920"})
    v_ok = _FakeItem(600, 1800)
    v_ok.props = dict(plan["planned"][0]["layout"]["resolve_props"])
    complete_tl.tracks[("video", 1)] = [v_ok]
    complete_tl.tracks[("audio", 1)] = [_FakeItem(600, 1800)]
    empty_tl = _FakeTimeline("ค้างอยู่_02_9x16")
    bad_frame_tl = _FakeTimeline("เฟรมผิด_03_9x16")
    bad_frame_tl.settings.update({"timelineResolutionWidth": "1080", "timelineResolutionHeight": "1920"})
    v_bad = _FakeItem(4200, 5400)
    v_bad.props = {"ZoomX": 1.0, "ZoomY": 1.0, "Pan": 0.0, "Tilt": 0.0}
    bad_frame_tl.tracks[("video", 1)] = [v_bad]
    bad_frame_tl.tracks[("audio", 1)] = [_FakeItem(4200, 5400)]
    proj.timelines.extend([complete_tl, empty_tl, bad_frame_tl])
    res = _FakeResolve(proj)

    out = vb._apply_plan_to_resolve(plan, expected_project="MY_JOB", resolve=res)
    assert out["summary"]["already_complete"] == 1
    assert out["summary"]["incomplete"] == 2
    assert out["summary"]["applied"] == 0
    inc_names = {x["name"]: x["issues"] for x in out["incomplete"]}
    assert "ค้างอยู่_02_9x16" in inc_names
    assert "เฟรมผิด_03_9x16" in inc_names
    assert any("ZoomX" in iss for iss in inc_names["เฟรมผิด_03_9x16"])
    assert len(proj.timelines) == 3  # nothing deleted!


def test_silent_source_does_not_fail_missing_audio():
    vb = _load_vb()
    src = r"C:\footage\silent.mp4"
    proj = _FakeProject("MY_JOB", root_clips=[_FakeClip(src, audio_ch="0")])
    # Override append to omit audio track like Resolve does for video-only media.
    def append_video_only(infos):
        tl = proj.current_timeline
        it = _FakeItem(infos[0]["startFrame"], infos[0]["endFrame"])
        tl.tracks.setdefault(("video", 1), []).append(it)
        return [it]
    proj.mp.AppendToTimeline = append_video_only
    res = _FakeResolve(proj)

    plan = vb.plan_vertical_batch(
        [{"id": "c1", "source_id": "v1", "title_th": "ไม่มีเสียง", "start_s": 10.0, "end_s": 30.0, "has_audio": False}],
        inventory={"v1": {"source_id": "v1", "fps": 60, "width": 1920, "height": 1080, "file": src, "has_audio": False}},
    )
    out = vb._apply_plan_to_resolve(plan, expected_project="MY_JOB", resolve=res)
    assert out["summary"]["applied"] == 1
    assert out["summary"]["incomplete"] == 0


def test_apply_fails_when_set_setting_returns_false():
    vb = _load_vb()
    src = r"C:\footage\live.mp4"
    proj = _FakeProject("MY_JOB", root_clips=[_FakeClip(src)], reject_setting="timelineResolutionWidth")
    res = _FakeResolve(proj)
    plan = vb.plan_vertical_batch(
        [{"id": "c1", "source_id": "v1", "title_th": "ตั้งไม่ได้", "start_s": 10.0, "end_s": 30.0}],
        inventory={"v1": {"source_id": "v1", "fps": 60, "width": 1920, "height": 1080, "file": src}},
    )
    out = vb._apply_plan_to_resolve(plan, expected_project="MY_JOB", resolve=res)
    assert out["summary"]["applied"] == 0
    assert out["summary"]["failed"] == 1
    assert out["planned"][0]["status"] == "failed_settings"
    assert res.pm.saved == 0


def test_cli_dry_run_never_connects_to_resolve(tmp_path: pathlib.Path):
    vb = _load_vb()
    cands_p = tmp_path / "candidates.json"
    out_p = tmp_path / "plan.json"
    cands_p.write_text(
        json.dumps([{"id": "h1", "source_id": "v1", "title_th": "ไฮไลต์หนึ่ง", "start_s": 10.0, "end_s": 35.0}], ensure_ascii=False),
        encoding="utf-8",
    )
    with mock.patch.object(vb, "_apply_plan_to_resolve") as m_apply:
        rc = vb.main(["--candidates", str(cands_p), "--out", str(out_p)])
    assert rc == 0
    m_apply.assert_not_called()
    data = json.loads(out_p.read_text(encoding="utf-8"))
    assert data["mode"] == "dry-run"
    assert data["planned"][0]["name"] == "ไฮไลต์หนึ่ง_01_9x16"


_RANGE_CASES = [
    pytest.param(0, 0, True, id="end_exclusive"),
    pytest.param(-1, 0, True, id="end_inclusive"),
    pytest.param(-2, 0, False, id="end_two_short"),
    pytest.param(1, 0, False, id="end_one_long"),
    pytest.param(0, -1, False, id="duration_short_exclusive_end"),
    pytest.param(-1, -1, False, id="one_frame_missing"),
    pytest.param(0, 1, False, id="duration_long"),
]


@pytest.mark.parametrize("end_offset,duration_offset,ok", _RANGE_CASES)
def test_source_range_readback_on_create_and_rerun(monkeypatch, end_offset, duration_offset, ok):
    vb = _load_vb()
    monkeypatch.setattr(_FakeItem, "end_offset", end_offset)
    monkeypatch.setattr(_FakeItem, "duration_offset", duration_offset)
    src = r"C:\footage\live.mp4"
    proj = _FakeProject("MY_JOB", root_clips=[_FakeClip(src)])
    res = _FakeResolve(proj)

    def plan():
        return vb.plan_vertical_batch(
            [{"id": "c1", "source_id": "v1", "title_th": "ช่วง", "start_s": 10.0, "end_s": 30.0}],
            inventory={"v1": {"source_id": "v1", "fps": 60, "width": 1920, "height": 1080, "file": src}},
        )

    created = vb._apply_plan_to_resolve(plan(), expected_project="MY_JOB", resolve=res)
    assert created["planned"][0]["status"] == (
        "applied_needs_framing_review" if ok else "incomplete_after_append"
    )
    rerun = vb._apply_plan_to_resolve(plan(), expected_project="MY_JOB", resolve=res)
    assert rerun["planned"][0]["status"] == ("already_complete" if ok else "incomplete_existing")
    assert len(proj.timelines) == 1


@pytest.mark.parametrize("audio_ch,status", [("0", "already_complete"), ("2", "incomplete_existing")])
def test_rerun_reads_audio_channels_from_media_pool(audio_ch, status):
    """No `has_audio` metadata: a video-only timeline is complete only for a silent source."""
    vb = _load_vb()
    src = r"C:\footage\clip.mp4"
    proj = _FakeProject("MY_JOB", root_clips=[_FakeClip(src, audio_ch=audio_ch)])

    def append_video_only(infos):
        it = _FakeItem(infos[0]["startFrame"], infos[0]["endFrame"])
        proj.current_timeline.tracks.setdefault(("video", 1), []).append(it)
        return [it]

    proj.mp.AppendToTimeline = append_video_only
    res = _FakeResolve(proj)

    def plan():
        return vb.plan_vertical_batch(
            [{"id": "c1", "source_id": "v1", "title_th": "เสียง", "start_s": 10.0, "end_s": 30.0}],
            inventory={"v1": {"source_id": "v1", "fps": 60, "width": 1920, "height": 1080, "file": src}},
        )

    vb._apply_plan_to_resolve(plan(), expected_project="MY_JOB", resolve=res)
    out = vb._apply_plan_to_resolve(plan(), expected_project="MY_JOB", resolve=res)
    assert out["planned"][0]["status"] == status
    assert proj.mp.imported == []


def test_rerun_activates_timeline_before_reading_framing():
    """Real Resolve scales Pan/Tilt on inactive timelines, so the rerun must activate first."""
    vb = _load_vb()
    src = r"C:\footage\live.mp4"
    proj = _FakeProject("MY_JOB", root_clips=[_FakeClip(src)])
    res = _FakeResolve(proj)

    def plan():
        return vb.plan_vertical_batch(
            [{"id": "c1", "source_id": "v1", "title_th": "ซ้ำ", "start_s": 10.0, "end_s": 30.0, "focus_x": 0.2, "focus_y": 0.5}],
            inventory={"v1": {"source_id": "v1", "fps": 60, "width": 1920, "height": 1080, "file": src}},
        )

    vb._apply_plan_to_resolve(plan(), expected_project="MY_JOB", resolve=res)
    item = proj.timelines[0].tracks[("video", 1)][0]
    owner = proj.timelines[0]
    item.GetProperty = lambda k: item.props.get(k) if proj.current_timeline is owner else item.props.get(k, 0) * 0.5
    proj.current_timeline = None
    out = vb._apply_plan_to_resolve(plan(), expected_project="MY_JOB", resolve=res)
    assert out["planned"][0]["status"] == "already_complete"
