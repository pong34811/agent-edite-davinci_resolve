"""The one-off cleanup must not delete timelines unless --apply and a backup folder are given."""
import pytest

from scripts import cleanup_and_rename_timelines as cleanup


class Timeline:
    def GetName(self): return "01_original_bak"


class Pool:
    deleted = 0
    def DeleteTimelines(self, tls): self.deleted += len(tls)


class Project:
    pool = Pool()
    def GetName(self): return "tygarina_2026-09-30_Climbing"
    def GetMediaPool(self): return self.pool
    def GetTimelineCount(self): return 1
    def GetTimelineByIndex(self, i): return Timeline()


class Resolve:
    def GetProjectManager(self): return self
    def GetCurrentProject(self): return Project()


def test_default_run_deletes_nothing(monkeypatch):
    monkeypatch.setattr(cleanup, "require_resolve", Resolve)
    cleanup.main([])
    assert Project.pool.deleted == 0


def test_apply_without_backup_dir_is_refused():
    with pytest.raises(SystemExit):
        cleanup.main(["--apply"])
