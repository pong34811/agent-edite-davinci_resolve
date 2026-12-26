"""Offline tests for scripts/resolve_smoke_all.py (mock Resolve; never connects)."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from scripts import resolve_smoke_all as smoke
from tests import test_tighten_silence as mocks


class Cue:
    def __init__(self, name, start):
        self.name, self.start = name, start

    def GetName(self):
        return self.name

    def GetStart(self):
        return self.start


class Timeline(mocks.Timeline):
    def SetSetting(self, key, value):
        return True

    def GetSetting(self, key):
        return "30" if key == "timelineFrameRate" else "1920"

    def AddTrack(self, kind):
        self.tracks[kind].append([])
        return True

    def DuplicateTimeline(self, name):
        dup = super().DuplicateTimeline(name)
        dup.__class__ = Timeline
        return dup


class Media(mocks.MPI):
    def GetClipProperty(self, key):
        return {"File Path": self.path, "Frames": "420"}.get(key, "")


class Project(mocks.Project):
    def __init__(self, name=mocks.PROJECT):
        self.name, self.timelines, self.current = name, [], None

    def GetName(self):
        return self.name

    def ImportMedia(self, paths):
        return [Media(paths[0])]

    def CreateEmptyTimeline(self, name):
        timeline = Timeline(self, name)
        self.timelines.append(timeline)
        return timeline

    def AppendToTimeline(self, infos):
        media = infos[0]["mediaPoolItem"]
        tracks = self.current.tracks
        if media.path.endswith(".srt"):
            text = Path(media.path).read_text(encoding="utf-8")
            tracks["subtitle"][0] += [
                Cue(body, self.current.GetStartFrame() + round(start * 30))
                for _i, start, _e, body in smoke.tsp.caption_lint.parse_srt(text)
            ]
        elif "startFrame" not in infos[0]:
            for kind in ("video", "audio"):
                tracks[kind][0].append(mocks.Item(media, 0, 420, self.current.GetStartFrame()))
        else:
            super().AppendToTimeline(infos)
        return infos


class Resolve(mocks.Resolve):
    def GetCurrentPage(self):
        return "edit"

    def OpenPage(self, page):
        return True


def test_dry_run_never_connects(monkeypatch, capsys):
    monkeypatch.setattr(smoke.tv, "wait_for_resolve", lambda **_k: pytest.fail("connected"))
    assert smoke.main([]) == 0
    assert "dry-run" in capsys.readouterr().out


def test_stops_on_any_other_project_before_writing(tmp_path):
    project = Project("REAL_JOB")
    with pytest.raises(SystemExit, match="Nothing was changed"):
        smoke.run_all(Resolve(project), tmp_path)
    assert project.timelines == [] and list(tmp_path.iterdir()) == []


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_silence_and_subtitle_part_against_mock(tmp_path):
    project = Project()
    checks = smoke.run_edit_smoke(Resolve(project), tmp_path, "t", settle=0)
    assert [c for c in checks if not c["ok"]] == []
    assert {"cue count", "cue 2 start frame"} <= {c["check"] for c in checks}
    assert [t.GetName() for t in project.timelines] == ["smoket silence", "smoket silence_tightened"]
