"""patch_subtitle_preset_offline: the two guards before the Project.db write."""
import sqlite3
import subprocess

import pytest

from scripts import patch_subtitle_preset_offline as patcher


def test_failed_tasklist_is_not_read_as_resolve_closed(monkeypatch):
    def run(cmd, check=False, **_):
        if check:
            raise subprocess.CalledProcessError(1, cmd)
        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="ERROR")
    monkeypatch.setattr(patcher.subprocess, "run", run)
    with pytest.raises(subprocess.CalledProcessError):
        patcher.resolve_running()


def test_two_backups_in_the_same_second_keep_the_first(tmp_path):
    db = tmp_path / "Project.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE t(x)")
    con.commit()
    con.close()
    made = {patcher.sqlite_backup(db, tmp_path / "bak") for _ in range(3)}
    assert len(made) == 3 and all(p.stat().st_size for p in made)
