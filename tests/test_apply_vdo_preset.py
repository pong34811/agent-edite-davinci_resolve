"""apply_vdo_preset --apply must fail when Resolve refuses to save, and still restore the session."""
import sys

from scripts import apply_vdo_preset as vdo


class Timeline:
    def GetName(self): return "t"
    def GetUniqueId(self): return "1"
    def GetCurrentTimecode(self): return "00:00:00:00"
    def SetCurrentTimecode(self, tc): return True
    def GetTrackCount(self, kind): return 0


class Project:
    tl = Timeline()
    def GetName(self): return "demo"
    def GetCurrentTimeline(self): return self.tl
    def SetCurrentTimeline(self, tl): return True
    def GetTimelineCount(self): return 1
    def GetTimelineByIndex(self, i): return self.tl


class Resolve:
    def GetProjectManager(self): return self
    def GetCurrentProject(self): return Project()
    def GetCurrentPage(self): return "edit"
    def SaveProject(self): return False


def test_failed_save_is_a_failure(monkeypatch, capsys):
    monkeypatch.setattr(vdo, "connect", Resolve)
    monkeypatch.setattr(vdo.time, "sleep", lambda s: None)
    monkeypatch.setattr(sys, "argv", ["apply_vdo_preset.py", "--apply"])
    assert vdo.main() == 1
    assert "restored: True True True" in capsys.readouterr().out
