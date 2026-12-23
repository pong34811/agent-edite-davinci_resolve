"""Job files live beside the footage, never in this repository.

Covers the rule text (AGENTS.md, skills) and the reusable scripts that used to default
their `.drp` backups or batch state into the repo.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import consolidate_project_media as cpm  # noqa: E402
from scripts import delete_archived_timelines as dat  # noqa: E402
from scripts import load_subtitle_preset_auto as auto  # noqa: E402
from scripts import p2_export_final as export  # noqa: E402
from scripts import patch_subtitle_preset_offline as offline  # noqa: E402


def _must_not_connect():
    raise AssertionError('connected to Resolve before checking --backup-dir')


def _refused_for_backup_dir(run, capsys):
    with pytest.raises(SystemExit):
        run()
    assert '--backup-dir' in capsys.readouterr().err


def test_consolidate_backs_up_beside_the_footage():
    dest = 'G:\\job'
    assert cpm.backup_dir_for(dest, None) == Path(dest) / '_work' / 'backups'
    assert cpm.backup_dir_for(dest, Path('Z:\\elsewhere')) == Path('Z:\\elsewhere')


def test_export_keeps_batch_state_beside_the_renders():
    assert export.state_dir('G:/job/vdo', 'p') == Path('G:/job/vdo') / '_work' / 'final-export' / 'p'


def test_delete_archived_needs_backup_dir(monkeypatch, capsys):
    monkeypatch.setattr(dat, 'connect_resolve', _must_not_connect)
    monkeypatch.setattr(sys, 'argv', ['x', '--project', 'p', '--confirm'])
    _refused_for_backup_dir(dat.main, capsys)


def test_preset_auto_needs_backup_dir(monkeypatch, capsys):
    monkeypatch.setattr(auto, 'connect_resolve', _must_not_connect)
    _refused_for_backup_dir(lambda: auto.main(['--timeline', 't', '--preset', 'x', '--apply']), capsys)


def test_preset_offline_needs_backup_dir(monkeypatch, capsys):
    monkeypatch.setattr(sys, 'argv', ['x', '--project-db', 'no.db', '--user-db', 'no.db',
                                      '--timeline-id', 't', '--preset', 'x', '--apply'])
    _refused_for_backup_dir(offline.main, capsys)


def test_agents_md_sends_job_files_to_the_footage_folder():
    text = (ROOT / 'AGENTS.md').read_text(encoding='utf-8')
    assert 'skills/resolve-project-media-storage/SKILL.md' in text
    assert '<footage folder>\\_work\\' in text


def test_no_instruction_sends_new_jobs_into_the_repo():
    docs = [ROOT / 'AGENTS.md', ROOT / 'scripts/INDEX.md', ROOT / 'scripts/highlight/config.py',
            ROOT / 'docs/highlight/prompt-template.md',
            ROOT / 'docs/highlight/pipeline-plan.md', *sorted((ROOT / 'skills').rglob('*.md'))]
    old = ('work/highlight/<channel>', 'work\\highlight\\<CHANNEL>')
    stale = [str(p.relative_to(ROOT)) for p in docs
             if any(s in p.read_text(encoding='utf-8', errors='replace') for s in old)]
    assert stale == []
