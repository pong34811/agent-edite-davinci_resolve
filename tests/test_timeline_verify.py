import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import timeline_verify as tv  # noqa: E402


class FakeMediaPoolItem:
    def __init__(self, name):
        self._name = name

    def GetName(self):
        return self._name


class FakeItem:
    def __init__(self, name, start, end, mpi_name=None, props=None, left_offset=0, right_offset=0):
        self._name = name
        self._start = start
        self._end = end
        self._mpi = FakeMediaPoolItem(mpi_name) if mpi_name else None
        self._props = props or {}
        self._left_offset = left_offset
        self._right_offset = right_offset

    def GetName(self):
        return self._name

    def GetStart(self):
        return self._start

    def GetEnd(self):
        return self._end

    def GetDuration(self):
        return self._end - self._start

    def GetLeftOffset(self):
        return self._left_offset

    def GetRightOffset(self):
        return self._right_offset

    def GetMediaPoolItem(self):
        return self._mpi

    def GetProperty(self, key):
        return self._props.get(key)


class FakeTimeline:
    def __init__(self, name="Main_tl", uid="tl-1", width="1080", height="1920", fps="60", tracks=None, fail_setting=False):
        self._name = name
        self._uid = uid
        self._settings = {
            "timelineResolutionWidth": str(width),
            "timelineResolutionHeight": str(height),
            "timelineFrameRate": str(fps),
        }
        self._tracks = tracks or {"video": [[]], "audio": [[]], "subtitle": []}
        self._fail_setting = fail_setting
        self.duplicated = []

    def GetName(self):
        return self._name

    def GetUniqueId(self):
        return self._uid

    def GetStartFrame(self):
        return 0

    def GetEndFrame(self):
        return 3600

    def GetStartTimecode(self):
        return "01:00:00:00"

    def GetSetting(self, key):
        if self._fail_setting:
            raise RuntimeError("Resolve IPC error")
        return self._settings.get(key)

    def GetTrackCount(self, ttype):
        return len(self._tracks.get(ttype, []))

    def GetTrackName(self, ttype, idx):
        return f"{ttype}_{idx}"

    def GetItemListInTrack(self, ttype, idx):
        return self._tracks.get(ttype, [])[idx - 1]

    def DuplicateTimeline(self, backup_name):
        dup = FakeTimeline(
            name=backup_name,
            uid=f"{self._uid}_dup",
            width=self._settings["timelineResolutionWidth"],
            height=self._settings["timelineResolutionHeight"],
            fps=self._settings["timelineFrameRate"],
            tracks=self._tracks,
        )
        self.duplicated.append(backup_name)
        return dup


class FakeProject:
    def __init__(self, name="MCP_SMOKE_TEST", timeline=None):
        self._name = name
        self._tl = timeline
        self._timelines = [timeline] if timeline else []
        self.set_current_calls = []

    def GetName(self):
        return self._name

    def GetCurrentTimeline(self):
        return self._tl

    def GetTimelineCount(self):
        return len(self._timelines)

    def GetTimelineByIndex(self, idx):
        return self._timelines[idx - 1]

    def SetCurrentTimeline(self, tl):
        self._tl = tl
        if tl not in self._timelines:
            self._timelines.append(tl)
        self.set_current_calls.append(tl.GetName())
        return True


class FakeProjectManager:
    def __init__(self, project=None, saved_names=None):
        self._project = project
        self._saved_names = saved_names if saved_names is not None else []
        self.save_calls = 0

    def GetCurrentProject(self):
        return self._project

    def GetProjectListInCurrentFolder(self):
        return list(self._saved_names)

    def SaveProject(self):
        self.save_calls += 1
        return True


class FakeResolve:
    def __init__(self, pm):
        self._pm = pm

    def GetProjectManager(self):
        return self._pm


def test_wait_for_resolve_polls_until_ready():
    attempts = {"n": 0}
    clock = {"t": 0.0}

    def connector():
        attempts["n"] += 1
        return "RESOLVE_OBJ" if attempts["n"] >= 4 else None

    res = tv.wait_for_resolve(
        timeout=120.0,
        poll_interval=30.0,
        connector=connector,
        sleep_fn=lambda dt: clock.__setitem__("t", clock["t"] + dt),
        monotonic_fn=lambda: clock["t"],
    )
    assert res == "RESOLVE_OBJ"
    assert attempts["n"] == 4
    assert clock["t"] == 90.0


def test_wait_for_resolve_times_out_after_120s():
    clock = {"t": 0.0}
    with pytest.raises(RuntimeError, match="120s"):
        tv.wait_for_resolve(
            timeout=120.0,
            poll_interval=30.0,
            connector=lambda: None,
            sleep_fn=lambda dt: clock.__setitem__("t", clock["t"] + dt),
            monotonic_fn=lambda: clock["t"],
        )


def test_require_saved_project_stops_on_untitled_project():
    pm = FakeProjectManager(project=FakeProject(name="Untitled Project"), saved_names=[])
    with pytest.raises(RuntimeError, match="Untitled Project"):
        tv.require_saved_project(FakeResolve(pm))


def test_require_saved_project_allows_named_project():
    proj = FakeProject(name="MCP_SMOKE_TEST")
    pm = FakeProjectManager(project=proj, saved_names=["MCP_SMOKE_TEST"])
    got_pm, got_proj = tv.require_saved_project(FakeResolve(pm))
    assert got_pm is pm and got_proj is proj


def test_backup_timeline_duplicates_and_restores_active():
    tl = FakeTimeline(name="smoke_1080x1920")
    proj = FakeProject(name="MCP_SMOKE_TEST", timeline=tl)
    info = tv.backup_timeline(proj, tl, backup_name="smoke_bak")
    assert info["backup_timeline"] == "smoke_bak"
    assert tl.duplicated == ["smoke_bak"]
    assert proj.set_current_calls == ["smoke_1080x1920"]


def test_read_error_is_unverified_not_ok():
    broken_before = tv.snapshot_timeline(FakeTimeline(fail_setting=True))
    broken_after = tv.snapshot_timeline(FakeTimeline(fail_setting=True))
    report = tv.diff_snapshots(broken_before, broken_after)
    assert report["ok"] is False
    assert report["status"] == "unverified"
    assert report["read_error_count"] > 0
    assert "UNVERIFIED" in tv.format_report(report)


def test_diff_snapshots_checks_left_offset_media_pool_and_properties():
    base_item = FakeItem("clip.mp4", 0, 120, mpi_name="source_A.mp4", props={"ZoomX": 1.0}, left_offset=10)
    before = tv.snapshot_timeline(
        FakeTimeline(tracks={"video": [[base_item]], "audio": [[]], "subtitle": []}),
        include_properties=("ZoomX",),
    )

    # Same range (0..120), but wrong source offset, wrong media pool item, and wrong ZoomX
    wrong_item = FakeItem("clip.mp4", 0, 120, mpi_name="source_B.mp4", props={"ZoomX": 1.5}, left_offset=25)
    after = tv.snapshot_timeline(
        FakeTimeline(tracks={"video": [[wrong_item]], "audio": [[]], "subtitle": []}),
        include_properties=("ZoomX",),
    )
    report = tv.diff_snapshots(before, after)
    assert report["ok"] is False
    kinds = {m["kind"] for m in report["mismatches"]}
    assert "item_left_offset" in kinds
    assert "item_media_pool_item" in kinds
    assert "item_property" in kinds


def test_verified_timeline_edit_supports_expected_mode_and_unchanged_mode():
    tl = FakeTimeline(
        name="smoke_1080x1920",
        tracks={"video": [[FakeItem("clip_a.mp4", 0, 120, "clip_a.mp4")]], "audio": [[]], "subtitle": []},
    )
    proj = FakeProject(name="MCP_SMOKE_TEST", timeline=tl)
    pm = FakeProjectManager(project=proj, saved_names=["MCP_SMOKE_TEST"])
    resolve = FakeResolve(pm)

    # 1. Expected mode: cut clip_a from 0..120 to 0..90 matches expected -> OK
    with tv.verified_timeline_edit(resolve, backup_name="bak_expected") as state:
        exp = copy.deepcopy(state["before"])
        exp["tracks"]["video"][0]["items"][0]["end"] = 90
        exp["tracks"]["video"][0]["items"][0]["duration"] = 90
        state["expected"] = exp
        tl._tracks["video"][0][0]._end = 90

    assert state["report"]["ok"] is True
    assert state["report"]["mode"] == "expected"
    assert state["report"]["status"] == "ok"

    # 2. Unchanged mode: unintended mutation -> MISMATCH
    with tv.verified_timeline_edit(resolve, backup_name="bak_unchanged") as state2:
        tl._tracks["video"][0].append(FakeItem("extra.mp4", 90, 120))

    assert state2["report"]["ok"] is False
    assert state2["report"]["mode"] == "unchanged"
    assert state2["report"]["status"] == "mismatch"


def test_verified_timeline_edit_reads_original_timeline_and_reports_backup_on_crash():
    orig_tl = FakeTimeline(name="orig_tl", uid="uid-orig", width="1080", height="1920")
    other_tl = FakeTimeline(name="other_tl", uid="uid-other", width="1920", height="1080")
    proj = FakeProject(name="MCP_SMOKE_TEST", timeline=orig_tl)
    pm = FakeProjectManager(project=proj, saved_names=["MCP_SMOKE_TEST"])
    resolve = FakeResolve(pm)

    # Even if active timeline switches to other_tl, readback must inspect orig_tl
    with tv.verified_timeline_edit(resolve, timeline=orig_tl, backup_name="orig_bak") as state:
        proj.SetCurrentTimeline(other_tl)

    assert state["after"]["name"] == "orig_tl"
    assert state["report"]["ok"] is True
    assert state["report"]["backup_timeline"] == "orig_bak"

    # Mid-edit crash must report the backup timeline name
    with pytest.raises(RuntimeError, match="crash_bak"):
        with tv.verified_timeline_edit(resolve, timeline=orig_tl, backup_name="crash_bak"):
            raise ValueError("boom")
    json.dumps(state["report"])
