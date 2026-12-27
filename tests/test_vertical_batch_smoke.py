"""Offline tests for scripts/vertical_batch_smoke.py (mock Resolve; never connects)."""
from __future__ import annotations

import copy
import importlib.util
import pathlib
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


smoke = _load("vertical_batch_smoke_test", "scripts/vertical_batch_smoke.py")


class Clip:
    def __init__(self, path, audio):
        self.path, self.audio = path, audio

    def GetClipProperty(self, key):
        return {"File Path": self.path, "Audio Ch": "2" if self.audio else "0"}.get(key, "")


class Item:
    def __init__(self, start, end, record):
        self.start, self.end, self.record, self.props = start, end, record, {}

    def GetName(self):
        return "item"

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

    def SetProperty(self, key, value):
        self.props[key] = float(value)
        return True

    def GetProperty(self, key):
        return self.props.get(key)


class Timeline:
    def __init__(self, project, name):
        self.project, self.name = project, name
        self.settings, self.tracks = {}, {"video": [], "audio": [], "subtitle": []}

    def GetName(self):
        return self.name

    def GetUniqueId(self):
        return self.name

    def GetStartFrame(self):
        return 108000

    def GetCurrentTimecode(self):
        return "01:00:00:00"

    def SetCurrentTimecode(self, value):
        return True

    def SetSetting(self, key, value):
        if key == "timelineFrameRate" and str(value).endswith(".0"):
            return False  # live Resolve 21.2 refuses "30.0"
        self.settings[key] = value
        return True

    def GetSetting(self, key):
        return self.settings.get(key, "")

    def GetTrackCount(self, kind):
        return 1 if self.tracks[kind] else 0

    def GetItemListInTrack(self, kind, index):
        return list(self.tracks[kind])

    def DuplicateTimeline(self, name):
        dup = Timeline(self.project, name)
        dup.settings, dup.tracks = dict(self.settings), copy.deepcopy(self.tracks)
        self.project.timelines.append(dup)
        self.project.current = dup
        return dup


class Project:
    def __init__(self, name):
        self.name, self.timelines, self.current, self.clips = name, [], None, []
        self.audio_by_path = {}

    def GetName(self):
        return self.name

    def GetMediaPool(self):
        return self

    def GetRootFolder(self):
        return self

    def GetClipList(self):
        return list(self.clips)

    def GetSubFolderList(self):
        return []

    def ImportMedia(self, paths):
        new = [Clip(p, self.audio_by_path[p]) for p in paths]
        self.clips += new
        return new

    def CreateEmptyTimeline(self, name):
        tl = Timeline(self, name)
        self.timelines.append(tl)
        return tl

    def AppendToTimeline(self, infos):
        info = infos[0]
        args = (info["startFrame"], info["endFrame"], info["recordFrame"])
        self.current.tracks["video"].append(Item(*args))
        if info["mediaPoolItem"].audio:
            self.current.tracks["audio"].append(Item(*args))
        return list(self.current.tracks["video"])

    def GetTimelineCount(self):
        return len(self.timelines)

    def GetTimelineByIndex(self, index):
        return self.timelines[index - 1]

    def GetCurrentTimeline(self):
        return self.current

    def SetCurrentTimeline(self, tl):
        self.current = tl
        return True

    def ExportCurrentFrameAsStill(self, path):
        return True


class Resolve:
    def __init__(self, project):
        self.project = project

    def GetProjectManager(self):
        return self

    def GetCurrentProject(self):
        return self.project

    def SaveProject(self):
        return True

    def GetCurrentPage(self):
        return "edit"

    def OpenPage(self, page):
        return True


def test_stops_on_any_other_project_before_touching_anything(tmp_path):
    project = Project("REAL_JOB")
    calls = []
    with pytest.raises(SystemExit, match="Nothing was changed"):
        smoke.run_smoke(Resolve(project), tmp_path, clip_fn=lambda *a: calls.append(a))
    assert calls == [] and project.timelines == [] and list(tmp_path.iterdir()) == []


def test_work_folder_inside_repository_is_rejected():
    with pytest.raises(SystemExit, match="outside the repository"):
        smoke.run_smoke(Resolve(Project(smoke.PROJECT_NAME)), ROOT / "exports")


def _run(tmp_path, shift_px):
    project = Project(smoke.PROJECT_NAME)

    def clip_fn(case, path):
        project.audio_by_path[str(path)] = case["audio"]

    def marker_fn(still):
        case = next(c for c in smoke.CASES if c["key"] == still.stem)
        layout = smoke.vb.compute_layout(case["w"], case["h"], focus_x=case["fx"], focus_y=case["fy"])
        centre, width = smoke.expected_marker(case, layout)
        return {"size": [1080, 1920], "centre": [centre[0] + shift_px, centre[1]], "width": width}

    checks = smoke.run_smoke(Resolve(project), tmp_path, run_id="t", clip_fn=clip_fn,
                             marker_fn=marker_fn, settle=0)
    return project, checks


def test_full_run_passes_against_well_behaved_mock(tmp_path):
    project, checks = _run(tmp_path, 0)
    assert [c for c in checks if not c["ok"]] == []
    assert {c["check"] for c in checks} >= {"rerun status", "detects changed Pan", "backup matches original"}
    assert len(project.timelines) == 5  # 3 cases + 2 backups, nothing deleted
    assert (tmp_path / "vertical_smoke_t" / "report.json").is_file()


def test_misplaced_marker_is_reported_as_failure(tmp_path):
    _, checks = _run(tmp_path, 40)
    failed = {c["check"] for c in checks if not c["ok"]}
    assert failed == {"marker centre in still (Pan/Tilt)"}


def test_tall_case_exercises_tilt():
    case = next(c for c in smoke.CASES if c["key"] == "tall")
    layout = smoke.vb.compute_layout(case["w"], case["h"], focus_x=case["fx"], focus_y=case["fy"])
    assert layout["resolve_props"]["Tilt"] != 0
    assert smoke.expected_marker(case, layout)[0] == [540.0, 960.0]


@pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
def test_generated_clip_marker_is_found_at_the_focus_point(tmp_path):
    case = {"key": "s", "w": 320, "h": 180, "fps": 30, "audio": False, "fx": 0.25, "fy": 0.5, "marker": 40}
    clip, still = tmp_path / "c.mp4", tmp_path / "s.png"
    smoke.generate_clip(case, clip)
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(clip), "-frames:v", "1", str(still)], check=True)
    got = smoke.find_marker(still)
    assert got["size"] == [320, 180]
    assert got["centre"] == pytest.approx([80, 90], abs=3)
    assert got["width"] == pytest.approx(40, abs=4)
