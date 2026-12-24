"""verify_mcp_config must fail loudly: it gates a 'the MCP works' report."""
import importlib.util
import sys
from pathlib import Path

import pytest

pytest.importorskip("yaml")

SCRIPT = Path(__file__).resolve().parents[1] / "skills/hermes-mcp-setup/scripts/verify_mcp_config.py"
spec = importlib.util.spec_from_file_location("verify_mcp_config", SCRIPT)
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)

INIT = '{"id":1,"result":{"serverInfo":{"name":"fake","version":"1"}}}'
TOOLS = '{"id":2,"result":{"tools":[{"name":"cut"}]}}'


def fake(*lines, log=b""):
    out = log + "\n".join(lines).encode() + b"\n"
    code = (
        f"import sys; sys.stdin.read(); sys.stdout.buffer.write({out!r})"
    )
    return {"command": sys.executable, "args": ["-c", code]}


def test_answering_server_passes(capsys):
    assert verify.probe("ok", fake(INIT, TOOLS)) == 0
    assert "1 tools" in capsys.readouterr().out


def test_missing_tools_list_answer_is_a_failure(capsys):
    assert verify.probe("mute", fake(INIT)) == 1
    assert "tools/list" in capsys.readouterr().err


def test_non_utf8_server_log_does_not_crash_the_probe():
    assert verify.probe("log", fake(INIT, TOOLS, log=b"\xa1\xff\x81\n")) == 0
