"""Tests for skills/llm-wiki/scripts/lint_vault.py (both vault layouts)."""
import hashlib
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINT_SCRIPT = ROOT / "skills" / "llm-wiki" / "scripts" / "lint_vault.py"

spec = importlib.util.spec_from_file_location("lint_vault", LINT_SCRIPT)
assert spec is not None and spec.loader is not None
lint_vault = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lint_vault)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def test_standard_vault_clean(tmp_path, capsys):
    body = "Hello raw source\n"
    sha = hashlib.sha256(body.encode("utf-8")).hexdigest()
    _write(
        tmp_path / "SCHEMA.md",
        "# Schema\n\n## Tag Taxonomy\n- Meta: `alpha`, `beta`\n",
    )
    _write(tmp_path / "raw" / "articles" / "a.md", f"---\nsha256: {sha}\n---\n{body}")
    _write(
        tmp_path / "concepts" / "one.md",
        "---\ntitle: One\ncreated: 2026-12-20\nupdated: 2026-12-20\ntype: concept\ntags: [alpha]\nsources: [raw/articles/a.md]\n---\nSee [[two]].\n",
    )
    _write(
        tmp_path / "entities" / "two.md",
        "---\ntitle: Two\ncreated: 2026-12-20\nupdated: 2026-12-20\ntype: entity\ntags: [beta]\nsources: [raw/articles/a.md]\n---\nSee [[one|One alias]].\n",
    )
    _write(tmp_path / "index.md", "# Index\n- [[one]]\n- [[two]]\n")
    _write(tmp_path / "log.md", "## [2026-12-20] create | init\n")

    rc = lint_vault.main(["lint_vault.py", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0, out
    assert "layout=standard" in out
    assert "hard=0 soft=0" in out


def test_standard_vault_detects_broken_wikilink_tag_and_drift(tmp_path, capsys):
    _write(tmp_path / "SCHEMA.md", "# Schema\n\n## Tag Taxonomy\n- Meta: `alpha`\n")
    _write(
        tmp_path / "raw" / "articles" / "a.md",
        f"---\nsha256: {'0' * 64}\n---\nModified body\n",
    )
    _write(
        tmp_path / "concepts" / "one.md",
        "---\ntitle: One\ncreated: 2026-12-20\nupdated: 2026-12-20\ntype: concept\ntags: [unknown]\nsources: [raw/articles/a.md]\n---\nBroken [[missing-page]].\n",
    )
    _write(tmp_path / "index.md", "# Index\n- [[one]]\n")
    _write(tmp_path / "log.md", "## [2026-12-20] create | init\n")

    rc = lint_vault.main(["lint_vault.py", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 1
    assert "broken wikilink" in out
    assert "tag not in SCHEMA taxonomy 'unknown'" in out
    assert "raw drift (sha256 mismatch)" in out
    assert "orphan" in out


def test_sub_vault_treats_log_links_as_soft(tmp_path, capsys):
    _write(tmp_path / "raw" / "s.md", "source\n")
    _write(
        tmp_path / "wiki" / "concepts" / "a.md",
        "---\ntitle: A\ncreated: 2026-12-20\nupdated: 2026-12-20\ntype: concept\ntags: [t]\nsources: [raw/s.md]\n---\nSee [overview](../overview.md).\n",
    )
    _write(
        tmp_path / "wiki" / "overview.md",
        "---\ntitle: Overview\ncreated: 2026-12-20\nupdated: 2026-12-20\ntype: overview\ntags: [t]\nsources: [raw/s.md]\n---\nSee [a](concepts/a.md).\n",
    )
    _write(tmp_path / "wiki" / "index.md", "# Index\n- [a](concepts/a.md)\n- [o](overview.md)\n")
    _write(tmp_path / "wiki" / "log.md", "## [2026-12-20] maintenance | old\n- [old](../../OLD.md)\n")

    rc = lint_vault.main(["lint_vault.py", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0, out
    assert "layout=sub-vault" in out
    assert "historical log link" in out
    assert "hard=0 soft=1" in out


def test_repo_wikis_pass_hard_checks():
    assert lint_vault.main(["lint_vault.py", str(ROOT / "wiki")]) == 0
    assert lint_vault.main(["lint_vault.py", str(ROOT / "docs" / "highlight" / "wiki")]) == 0
