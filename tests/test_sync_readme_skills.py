"""README.md must list every skill once, with the version the skill declares."""
from pathlib import Path

from scripts.sync_readme_skills import skill_version, sync

ROOT = Path(__file__).resolve().parents[1]


def test_readme_lists_every_skill_with_current_version():
    _, stale, errors = sync((ROOT / 'README.md').read_text(encoding='utf-8'))
    assert errors == []
    assert stale == []


def test_stale_version_is_corrected_and_description_kept():
    text = '| [`house-style`](skills/house-style/SKILL.md) | 0.0.0 | คำอธิบาย |'
    updated, stale, _ = sync(text)
    assert len(stale) == 1
    assert '0.0.0' not in updated and updated.endswith('| คำอธิบาย |')


def test_version_fallbacks(tmp_path):
    skill = tmp_path / 'SKILL.md'
    skill.write_text('---\nname: a\ndescription: b\n---\n', encoding='utf-8')
    assert skill_version(skill) == '—'
    assert skill_version(skill, 'superpowers plugin v7.0.0 (commit 7df7bd9)') == '7.0.0'
    (tmp_path / 'package.json').write_text('{"version": "1.2.3"}', encoding='utf-8')
    assert skill_version(skill) == '1.2.3'


def test_nested_skill_version(tmp_path):
    skill = tmp_path / 'SKILL.md'
    skill.write_text('---\nmetadata:\n  version: "0.1.0"\n---\n', encoding='utf-8')
    assert skill_version(skill) == '0.1.0'
