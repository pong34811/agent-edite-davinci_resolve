#!/usr/bin/env python3
"""Probe configured stdio MCP servers: handshake + tools/list.

Usage:
    python verify_mcp_config.py [server-name ...]

Reads the mcp_servers block from the active Hermes config (HERMES_HOME, else
~/.hermes), spawns each stdio server with its configured env, and prints the
serverInfo version plus tool names. HTTP/OAuth servers are reported as skipped
their tokens are acquired by the Hermes client, not by a bare spawn.

Exit code is non-zero when a named server fails to answer, so it can gate a
report.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import yaml


def hermes_home() -> str:
    return os.environ.get("HERMES_HOME") or os.path.join(
        os.path.expanduser("~"), ".hermes"
    )


def load_servers() -> dict:
    path = os.path.join(hermes_home(), "config.yaml")
    with open(path, "r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle) or {}
    servers = cfg.get("mcp_servers") or {}
    return servers if isinstance(servers, dict) else {}


def probe(name: str, spec: dict, timeout: float = 60.0) -> int:
    if "url" in spec:
        print(f"{name}: HTTP/OAuth (url) - skipped; use `hermes mcp test {name}`")
        return 0
    command = spec.get("command")
    args = list(spec.get("args") or [])
    if not command:
        print(f"{name}: no command in config", file=sys.stderr)
        return 1
    env = dict(os.environ)
    env.update({str(k): str(v) for k, v in (spec.get("env") or {}).items()})
    payload = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "verify-mcp-config", "version": "1"},
            },
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    ]
    try:
        proc = subprocess.run(
            [command, *args],
            input="\n".join(json.dumps(m) for m in payload),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=timeout,
        )
    except FileNotFoundError:
        print(f"{name}: command not found: {command}", file=sys.stderr)
        return 1
    except subprocess.TimeoutExpired:
        print(f"{name}: timed out after {timeout:.0f}s", file=sys.stderr)
        return 1

    tools = None
    server_info = None
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if msg.get("id") == 1:
            server_info = (msg.get("result") or {}).get("serverInfo")
        if msg.get("id") == 2 and "result" in msg:
            tools = [t.get("name") for t in ((msg.get("result") or {}).get("tools") or [])]

    if server_info is None:
        print(f"{name}: no initialize response", file=sys.stderr)
        tail = (proc.stderr or "")[-800:]
        if tail:
            print(tail, file=sys.stderr)
        return 1

    if tools is None:
        print(f"{name}: no tools/list response", file=sys.stderr)
        return 1

    version = server_info.get("version")
    print(f"{name}: {server_info.get('name')} {version} - {len(tools)} tools")
    for tool in tools:
        print(f"    {tool}")
    return 0


def main(argv: list[str]) -> int:
    servers = load_servers()
    if not servers:
        print("no mcp_servers configured", file=sys.stderr)
        return 1
    names = argv or list(servers)
    failures = 0
    for name in names:
        spec = servers.get(name)
        if spec is None:
            print(f"{name}: not configured", file=sys.stderr)
            failures += 1
            continue
        failures += probe(name, spec)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
