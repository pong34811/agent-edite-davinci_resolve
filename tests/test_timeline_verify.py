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
    def __init__(self, name, start, end, mpi_name=None, props=None):
        self._name = name
        self._start = start
        self._end = end
        self._mpi = FakeMediaPoolItem(mpi_name) if mpi_name else None
        self._props = props or {}

    def GetName(self):
        return self._name

    def GetStart(self):
        return self._start

    def GetEnd(self):
        return self._end

    def GetDuration(self):
        return self._end - self._start

    def GetLeftOffset(self):
        return 0

    def GetRightOffset(self):
        return 0

    def GetMediaPoolItem(self):
        return self._mpi

    def GetProperty(self, key):
        return self._props.get(key)


class FakeTimeline:
    def __init__(self, name="Main_tl", uid="tl-1", width="1080", height="1920", fps="60", tracks=None):
        self._name = name
        self._uid = uid
        self._settings = {
            "timelineResolutionWidth": str(width),
            "timelineResolutionHeight": str(height),
            "timelineFrameRate": str(fps),
        }
        self._tracks = tracks or {"video": [[]], "audio": [[]], "subtitle": []}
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
        self.set_current_calls = []

    def GetName(self):
        return self._name

    def GetCurrentTimeline(self):
        return self._tl

    def SetCurrentTimeline(self, tl):
        self._tl = tl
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

    def sleep_fn(dt):
        clock["t"] += dt

    res = tv.wait_for_resolve(
        timeout=120.0,
        poll_interval=30.0,
        connector=connector,
        sleep_fn=sleep_fn,
        monotonic_fn=lambda: clock["t"],
    )
    assert res == "RESOLVE_OBJ"
    assert attempts["n"] == 4
    assert clock["t"] == 90.0


def test_wait_for_resolve_times_out_after_120s():
    clock = {"t": 0.0}

    def sleep_fn(dt):
        clock["t"] += dt

    with pytest.raises(RuntimeError, match="120s"):
        tv.wait_for_resolve(
            timeout=120.0,
            poll_interval=30.0,
            connector=lambda: None,
            sleep_fn=sleep_fn,
            monotonic_fn=lambda: clock["t"],
        )


def test_require_saved_project_stops_on_untitled_project():
    pm = FakeProjectManager(project=FakeProject(name="Untitled Project"), saved_names=[])
    resolve = FakeResolve(pm)
    with pytest.raises(RuntimeError, match="Untitled Project"):
        tv.require_saved_project(resolve)


def test_require_saved_project_allows_named_project():
    proj = FakeProject(name="MCP_SMOKE_TEST")
    pm = FakeProjectManager(project=proj, saved_names=["MCP_SMOKE_TEST"])
    got_pm, got_proj = tv.require_saved_project(FakeResolve(pm))
    assert got_pm is pm
    assert got_proj is proj


def test_backup_timeline_duplicates_and_restores_active():
    tl = FakeTimeline(name="smoke_1080x1920")
    proj = FakeProject(name="MCP_SMOKE_TEST", timeline=tl)
    info = tv.backup_timeline(proj, tl, backup_name="smoke_bak")
    assert info["backup_timeline"] == "smoke_bak"
    assert tl.duplicated == ["smoke_bak"]
    assert proj.set_current_calls == ["smoke_1080x1920"]


def test_diff_snapshots_detects_mismatches_and_passes_when_matching():
    before_tl = FakeTimeline(
        name="smoke_1080x1920",
        tracks={"video": [[FakeItem("clip_a.mp4", 0, 120, "clip_a.mp4")]], "audio": [[]], "subtitle": []},
    )
    before = tv.snapshot_timeline(before_tl)

    same_report = tv.diff_snapshots(before, tv.snapshot_timeline(before_tl))
    assert same_report["ok"] is True
    assert same_report["mismatch_count"] == 0

    after_tl = FakeTimeline(
        name="smoke_1080x1920",
        width="1920",
        height="1080",
        tracks={"video": [[FakeItem("clip_a.mp4", 0, 118, "clip_a.mp4")]], "audio": [[]], "subtitle": []},
    )
    diff_report = tv.diff_snapshots(before, tv.snapshot_timeline(after_tl))
    assert diff_report["ok"] is False
    kinds = {m["kind"] for m in diff_report["mismatches"]}
    assert "setting" in kinds
    assert "item_end" in kinds
    assert "item_duration" in kinds
    assert "MISMATCH" in tv.format_report(diff_report)


def test_verified_timeline_edit_context_manager():
    tl = FakeTimeline(
        name="smoke_1080x1920",
        tracks={"video": [[FakeItem("clip_a.mp4", 0, 60)]], "audio": [[]], "subtitle": []},
    )
    proj = FakeProject(name="MCP_SMOKE_TEST", timeline=tl)
    pm = FakeProjectManager(project=proj, saved_names=["MCP_SMOKE_TEST"])
    resolve = FakeResolve(pm)

    with tv.verified_timeline_edit(
        resolve,
        backup_name="smoke_bak_cm",
        expected_settings={"timelineResolutionWidth": "1080", "timelineResolutionHeight": "1920"},
    ) as state:
        # Simulate an unexpected mutation
        tl._tracks["video"][0].append(FakeItem("extra.mp4", 60, 120))

    assert state["backup"]["backup_timeline"] == "smoke_bak_cm"
    assert state["report"]["ok"] is False
    assert any(m["kind"] == "item_count" for m in state["report"]["mismatches"])
    # Ensure snapshot is JSON serializable
    json.dumps(state["report"])
