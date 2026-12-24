"""load_subtitle_preset_auto: several --timeline values share one Resolve restart."""
import subprocess

from scripts import load_subtitle_preset_auto as auto
from scripts.load_subtitle_preset_auto import build_parser


def test_timeline_repeats_into_a_list():
    a = build_parser().parse_args(["--timeline", "A_9x16", "--timeline", "B_9x16", "--preset", "Mitr-short-001"])
    assert a.timeline == ["A_9x16", "B_9x16"]
    assert a.preset == "Mitr-short-001" and not a.apply


def test_single_timeline_still_works():
    a = build_parser().parse_args(["--timeline", "Timeline 1_9x16", "--preset", "Mitr-short-001", "--apply"])
    assert a.timeline == ["Timeline 1_9x16"] and a.apply


class _Timeline:
    def __init__(self, name): self.name = name
    def GetName(self): return self.name
    def GetUniqueId(self): return "id-" + self.name


class _Project:
    def GetName(self): return "demo"
    def IsRenderingInProgress(self): return False


class _Manager:
    def GetCurrentProject(self): return _Project()
    def GetCurrentDatabase(self): return {"DbName": "lib"}
    def SaveProject(self): return True
    def GotoRootFolder(self): return True


class _Resolve:
    def GetProjectManager(self): return _Manager()


def _offline(monkeypatch, tmp_path, failing):
    """Run main() with every Resolve/process boundary replaced; `failing` timelines get exit code 1."""
    monkeypatch.setattr(auto, "connect_resolve", _Resolve)
    monkeypatch.setattr(auto, "wait_resolve", _Resolve)
    monkeypatch.setattr(auto, "close_resolve", lambda: None)
    monkeypatch.setattr(auto, "find", lambda p, name: _Timeline(name))
    monkeypatch.setattr(auto, "snapshot", lambda tl: {"cues": [1]})
    monkeypatch.setattr(auto, "library_roots", lambda: {"lib": tmp_path})
    monkeypatch.setattr(auto, "find_user_db", lambda *a: tmp_path / "User.db")
    monkeypatch.setattr(auto, "find_project_db", lambda *a: tmp_path / "Project.db")
    monkeypatch.setattr(auto, "export_verified", lambda *a: 1)
    monkeypatch.setattr(auto, "_open_containing_folder", lambda *a: True)
    monkeypatch.setattr(auto.time, "sleep", lambda s: None)
    monkeypatch.setattr(auto.subprocess, "Popen", lambda *a, **k: None)

    def run(cmd, **_):
        bad = cmd[cmd.index("--timeline-id") + 1][3:] in failing
        return subprocess.CompletedProcess(cmd, int(bad), stdout="", stderr="patch error" if bad else "")
    monkeypatch.setattr(auto.subprocess, "run", run)


def test_failed_patch_is_never_reported_as_loaded(monkeypatch, tmp_path, capsys):
    _offline(monkeypatch, tmp_path, failing={"A"})
    rc = auto.main(["--timeline", "A", "--timeline", "B", "--preset", "mitr-short", "--apply",
                    "--backup-dir", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 1
    assert "PATCH_FAILED mitr-short on A" in out and "LOAD_OK mitr-short on A" not in out
    assert "LOAD_OK mitr-short on B" in out


def test_dry_run_fails_when_the_check_fails(monkeypatch, tmp_path, capsys):
    _offline(monkeypatch, tmp_path, failing={"A"})
    assert auto.main(["--timeline", "A", "--preset", "missing"]) == 1
    assert "patch error" in capsys.readouterr().out
