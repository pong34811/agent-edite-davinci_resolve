from pathlib import Path
import importlib.util


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "release.py"
SPEC = importlib.util.spec_from_file_location("release", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)


def test_patch_is_default_and_increments_patch():
    assert release.bump_version("0.16.0") == "0.16.1"


def test_explicit_minor_and_major_bumps():
    assert release.bump_version("1.2.3", "minor") == "1.3.0"
    assert release.bump_version("1.2.3", "major") == "2.0.0"


def test_rejects_non_semver_versions():
    try:
        release.bump_version("v1.2.3")
    except ValueError as exc:
        assert "SemVer" in str(exc)
    else:
        raise AssertionError("invalid version should be rejected")


def test_changelog_entry_requires_thai_bullet_notes():
    entry = release.format_changelog("0.16.1", "ปรับปรุงขั้นตอน", "- เพิ่มเครื่องมือ release ภาษาไทย")
    assert entry.startswith("## v0.16.1 — ")
    assert "- เพิ่มเครื่องมือ release ภาษาไทย" in entry


def test_changelog_entry_rejects_non_bulleted_notes():
    try:
        release.format_changelog("0.16.1", "Release", "รายละเอียดที่ไม่มี bullet")
    except ValueError as exc:
        assert "bullet" in str(exc).lower()
    else:
        raise AssertionError("notes without bullets should be rejected")


def test_preflight_rejects_wrong_branch_before_publish(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(release, "run", lambda *args, cwd=None: calls.append(args) or "feature")
    try:
        release.preflight("1.2.3", tmp_path)
    except RuntimeError as exc:
        assert "branch" in str(exc).lower()
    else:
        raise AssertionError("wrong branch should be rejected")
    assert calls == [("git", "branch", "--show-current")]


def test_preflight_rejects_dirty_tree_before_publish(monkeypatch, tmp_path):
    calls = []
    def fake_run(*args, cwd=None):
        calls.append(args)
        return "main" if args == ("git", "branch", "--show-current") else "?? stray.txt"
    monkeypatch.setattr(release, "run", fake_run)
    try:
        release.preflight("1.2.3", tmp_path)
    except RuntimeError as exc:
        assert "working tree" in str(exc).lower()
    else:
        raise AssertionError("dirty tree should be rejected")


def test_preflight_rejects_remote_tag(monkeypatch, tmp_path):
    calls = []
    def fake_run(*args, cwd=None):
        calls.append(args)
        if args == ("git", "branch", "--show-current"):
            return "main"
        if args == ("git", "rev-parse", "HEAD") or args == ("git", "rev-parse", "origin/main"):
            return "same"
        if args[:2] == ("git", "status"):
            return ""
        if args[:2] == ("git", "tag"):
            return ""
        if args[:3] == ("git", "ls-remote", "--tags"):
            return "abc123 refs/tags/v1.2.3"
        raise AssertionError(args)
    monkeypatch.setattr(release, "run", fake_run)
    (tmp_path / "RELEASE-NOTES.md").write_text("# Changelog\\n", encoding="utf-8")
    try:
        release.preflight("1.2.3", tmp_path)
    except RuntimeError as exc:
        assert "remote tag" in str(exc).lower()
    else:
        raise AssertionError("existing remote tag should be rejected")


def test_preflight_requires_exactly_one_changelog_header(monkeypatch, tmp_path):
    calls = []
    def fake_run(*args, cwd=None):
        calls.append(args)
        if args == ("git", "branch", "--show-current"):
            return "main"
        if args == ("git", "rev-parse", "HEAD") or args == ("git", "rev-parse", "origin/main"):
            return "same"
        if args[:2] == ("git", "status"):
            return ""
        return ""
    monkeypatch.setattr(release, "run", fake_run)
    (tmp_path / "RELEASE-NOTES.md").write_text("# Changelog\n# Changelog\n", encoding="utf-8")
    try:
        release.preflight("1.2.3", tmp_path)
    except RuntimeError as exc:
        assert "changelog" in str(exc).lower()
    else:
        raise AssertionError("duplicate changelog headers should be rejected")


def test_run_decodes_thai_output_as_utf8():
    # Windows default codepage cannot decode git's Thai commit summary (v0.17.0 crash)
    import sys
    out = release.run(sys.executable, "-c", "import sys; sys.stdout.buffer.write('ปกคลิป'.encode('utf-8'))")
    assert out == "ปกคลิป"


def test_dry_run_prints_thai_on_a_cp1252_console(tmp_path):
    # Without PYTHONIOENCODING=utf-8 the Windows console encoding could not print the Thai preview
    import os, subprocess, sys
    notes = tmp_path / "notes.md"
    notes.write_text("- ทดสอบ\n", encoding="utf-8")
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    r = subprocess.run([sys.executable, str(SCRIPT), "--title", "ทดสอบ", "--notes-file", str(notes)],
                       capture_output=True, env=env)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    assert "ทดสอบ" in r.stdout.decode("utf-8")


NAME_STATUS = "\n".join([
    "A\tskills/talking-avatar-vertical-copy/SKILL.md",
    "A\tskills/talking-avatar-vertical-copy/scripts/overlay_place.py",
    "M\tskills/vertical-video-reframing/SKILL.md",
    "D\tskills/old-skill/SKILL.md",
    "R100\tscripts/a.py\tscripts/b.py",
    "M\tRELEASE-NOTES.md",
    "M\tVERSION",
    "M\tdocs/channels/laffy.md",
])


def test_summarize_changes_groups_skills_with_status():
    text = release.summarize_changes(NAME_STATUS)
    skills = text.split("### Skill ที่อัปเดต", 1)[1].split("###", 1)[0]
    assert "- `talking-avatar-vertical-copy` (ใหม่): `SKILL.md`, `scripts/overlay_place.py`" in skills
    assert "- `vertical-video-reframing` (แก้ไข): `SKILL.md`" in skills
    assert "- `old-skill` (ลบ): `SKILL.md`" in skills


def test_summarize_changes_lists_every_file_except_release_bookkeeping():
    text = release.summarize_changes(NAME_STATUS)
    files = text.split("### ไฟล์ที่เปลี่ยน", 1)[1]
    assert "- เพิ่ม `skills/talking-avatar-vertical-copy/SKILL.md`" in files
    assert "- แก้ไข `docs/channels/laffy.md`" in files
    assert "- ลบ `skills/old-skill/SKILL.md`" in files
    assert "- เปลี่ยนชื่อ `scripts/a.py` → `scripts/b.py`" in files
    assert "RELEASE-NOTES.md" not in files and "`VERSION`" not in files


def test_summarize_changes_without_skills_or_files():
    text = release.summarize_changes("M\tVERSION\nM\tRELEASE-NOTES.md")
    assert "### Skill ที่อัปเดต\n- ไม่มี" in text
    assert "### ไฟล์ที่เปลี่ยน\n- ไม่มี" in text


def test_summarize_changes_caps_long_file_lists():
    lines = "\n".join(f"M\tdocs/f{i}.md" for i in range(65))
    files = release.summarize_changes(lines).split("### ไฟล์ที่เปลี่ยน", 1)[1]
    assert files.count("- แก้ไข `docs/f") == release.MAX_FILES
    assert f"และอีก {65 - release.MAX_FILES} ไฟล์" in files


def test_changelog_entry_appends_change_summary():
    entry = release.format_changelog("1.0.1", "หัวข้อ", "- ข้อหนึ่ง", release.summarize_changes(NAME_STATUS))
    assert entry.index("### รายละเอียด") < entry.index("### Skill ที่อัปเดต") < entry.index("### ไฟล์ที่เปลี่ยน")


def test_gh_uses_the_multica_proxy_when_set(monkeypatch):
    monkeypatch.delenv("MULTICA_GH_PATH", raising=False)
    assert release.gh() == "gh"
    monkeypatch.setenv("MULTICA_GH_PATH", r"C:\shims\gh.cmd")
    assert release.gh() == r"C:\shims\gh.cmd"


def test_preflight_stops_when_gh_is_logged_out(monkeypatch, tmp_path):
    # v0.22.0: a logged-out gh was only noticed after the tag had been pushed
    import subprocess
    monkeypatch.setenv("MULTICA_GH_PATH", "gh-proxy")

    def fake_run(*args, cwd=None):
        if args[0] == "gh-proxy":
            raise subprocess.CalledProcessError(1, args)
        return "main" if args[1] == "branch" else ""
    monkeypatch.setattr(release, "run", fake_run)
    (tmp_path / "RELEASE-NOTES.md").write_text("# Changelog\n", encoding="utf-8")
    try:
        release.preflight("1.2.3", tmp_path)
    except RuntimeError as exc:
        assert "GitHub login" in str(exc)
    else:
        raise AssertionError("logged-out gh should be rejected before anything is pushed")


def test_publish_commits_a_refreshed_manifest_before_tagging(monkeypatch, tmp_path):
    version, changelog = tmp_path / "VERSION", tmp_path / "RELEASE-NOTES.md"
    changelog.write_text("# Changelog\n", encoding="utf-8")
    calls = []
    monkeypatch.setattr(release, "VERSION_FILE", version)
    monkeypatch.setattr(release, "CHANGELOG_FILE", changelog)
    monkeypatch.setattr(release, "preflight", lambda *_a: None)
    monkeypatch.setattr(release, "run", lambda *args, cwd=None: calls.append(args) or "")
    release.publish("1.0.1", "ทดสอบ", "## v1.0.1\n\n### รายละเอียด\n- ทดสอบ\n")
    steps = [next((a for a in c[1:] if "manifest" in a or "bundle" in a), c[1]) if c[0] != "git" else c[1]
             for c in calls]
    assert steps[:6] == ["scripts/refresh_skill_manifest.py", "scripts/verify_skill_bundle.py",
                         "add", "commit", "tag", "push"]
    commit = calls[3]
    assert release.MANIFEST_PATH in commit and "VERSION" in commit
