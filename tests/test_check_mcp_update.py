import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import check_mcp_update as cmu  # noqa: E402

LS_REMOTE = """\
aaa\trefs/tags/v4.9.3
bbb\trefs/tags/v4.10.3
ccc\trefs/tags/v4.13.0
ddd\trefs/tags/v4.13.1
eee\trefs/tags/v4.13.1^{}
fff\trefs/tags/not-a-version
"""


def test_latest_tag_uses_numeric_order_and_ignores_peeled_and_junk_tags():
    assert cmu.latest_tag(LS_REMOTE) == "v4.13.1"


def test_numeric_not_lexical_ordering():
    assert cmu.parse_version("4.10.3") < cmu.parse_version("4.13.1")
    assert cmu.parse_version("4.9.3") < cmu.parse_version("4.10.0")


def test_installed_version_read_from_server_py(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "server.py").write_text('import os\nVERSION = "4.10.3"\n', encoding="utf-8")
    assert cmu.installed_version(tmp_path) == "4.10.3"


def test_install_dir_comes_from_mcp_json(tmp_path):
    cfg = tmp_path / ".mcp.json"
    cfg.write_text(json.dumps({"mcpServers": {"davinci-resolve": {
        "command": "x", "args": [str(tmp_path / "mcp" / "src" / "server.py")]}}}), encoding="utf-8")
    assert cmu.install_dir(cfg) == tmp_path / "mcp"


def test_install_dir_expands_env_var_when_set(tmp_path, monkeypatch):
    custom = tmp_path / "custom-mcp"
    cfg = tmp_path / ".mcp.json"
    default_dir = tmp_path / "default-mcp"
    cfg.write_text(json.dumps({"mcpServers": {"davinci-resolve": {
        "command": "${DAVINCI_RESOLVE_MCP_DIR:-" + str(default_dir) + "}\\venv\\Scripts\\python.exe",
        "args": ["${DAVINCI_RESOLVE_MCP_DIR:-" + str(default_dir) + "}/src/server.py"]}}}), encoding="utf-8")
    monkeypatch.setenv("DAVINCI_RESOLVE_MCP_DIR", str(custom))
    assert cmu.install_dir(cfg) == custom


def test_install_dir_uses_default_when_env_var_unset(tmp_path, monkeypatch):
    default_dir = tmp_path / "default-mcp"
    cfg = tmp_path / ".mcp.json"
    cfg.write_text(json.dumps({"mcpServers": {"davinci-resolve": {
        "command": "${DAVINCI_RESOLVE_MCP_DIR:-" + str(default_dir) + "}/venv/Scripts/python.exe",
        "args": ["${DAVINCI_RESOLVE_MCP_DIR:-" + str(default_dir) + "}/src/server.py"]}}}), encoding="utf-8")
    monkeypatch.delenv("DAVINCI_RESOLVE_MCP_DIR", raising=False)
    assert cmu.install_dir(cfg) == default_dir


def test_missing_configured_install_reports_blocked_without_traceback(tmp_path, capsys):
    cfg = tmp_path / ".mcp.json"
    server = tmp_path / "missing-mcp" / "src" / "server.py"
    cfg.write_text(json.dumps({"mcpServers": {"davinci-resolve": {
        "command": "x", "args": [str(server)]}}}), encoding="utf-8")

    assert cmu.main(["--mcp-json", str(cfg)]) == 1
    output = capsys.readouterr().out
    assert output.startswith("BLOCKED: configured MCP install is missing")
    assert str(server) in output


def test_decide_up_to_date_update_and_dirty():
    assert cmu.decide("4.13.1", "v4.13.1", dirty=False).action == "up-to-date"
    assert cmu.decide("4.10.3", "v4.13.1", dirty=False).action == "update"
    blocked = cmu.decide("4.10.3", "v4.13.1", dirty=True)
    assert blocked.action == "blocked" and "local changes" in blocked.reason


def test_apply_checks_out_tag_in_clean_repo(tmp_path):
    def git(*a, cwd):
        subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True)
    up = tmp_path / "up"
    up.mkdir()
    git("init", "-q", cwd=up)
    git("config", "user.email", "t@t", cwd=up)
    git("config", "user.name", "t", cwd=up)
    (up / "src").mkdir()
    (up / "requirements.txt").write_text("", encoding="utf-8")
    (up / "src" / "server.py").write_text('VERSION = "1.0.0"\n', encoding="utf-8")
    git("add", "-A", cwd=up)
    git("commit", "-qm", "v1", cwd=up)
    git("tag", "v1.0.0", cwd=up)
    local = tmp_path / "local"
    subprocess.run(["git", "clone", "-q", str(up), str(local)], check=True, capture_output=True)
    (up / "src" / "server.py").write_text('VERSION = "1.1.0"\n', encoding="utf-8")
    git("commit", "-qam", "v1.1", cwd=up)
    git("tag", "v1.1.0", cwd=up)
    assert cmu.is_dirty(local) is False
    cmu.apply_update(local, "v1.1.0", install_requirements=False)
    assert cmu.installed_version(local) == "1.1.0"


def test_slow_upstream_reports_unknown(tmp_path, monkeypatch, capsys):
    (tmp_path / "src").mkdir()
    server = tmp_path / "src" / "server.py"
    server.write_text('VERSION = "1.0.0"\n', encoding="utf-8")
    cfg = tmp_path / ".mcp.json"
    cfg.write_text(json.dumps({"mcpServers": {"davinci-resolve": {"command": "x", "args": [str(server)]}}}),
                   encoding="utf-8")

    def run(cmd, **_):
        raise subprocess.TimeoutExpired(cmd, 60)
    monkeypatch.setattr(cmu.subprocess, "run", run)
    assert cmu.main(["--mcp-json", str(cfg)]) == 0
    assert capsys.readouterr().out.startswith("UNKNOWN:")


def test_failed_pip_returns_to_the_previous_checkout(tmp_path, monkeypatch):
    (tmp_path / "requirements.txt").write_text("x", encoding="utf-8")
    calls = []
    monkeypatch.setattr(cmu, "_git", lambda directory, *a: calls.append(a) or "")

    def run(cmd, **_):
        raise subprocess.CalledProcessError(1, cmd)
    monkeypatch.setattr(cmu.subprocess, "run", run)
    try:
        cmu.apply_update(tmp_path, "v2.0.0")
    except subprocess.CalledProcessError:
        pass
    else:
        raise AssertionError("pip failure must stay visible")
    assert calls[-1] == ("checkout", "--quiet", "-")
