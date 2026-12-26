# Per-Machine `davinci-resolve-mcp` Configuration

Project MCP configs (`.mcp.json` for Claude Code and `.codex/config.toml` for Codex CLI) default to `D:\mcp-servers\davinci-resolve-mcp` so machines using that path continue working without extra setup.

On machines where `davinci-resolve-mcp` is installed elsewhere (for example `C:\Users\pc-server\tools\davinci-resolve-mcp-11.6.0` on `pc-server`), set the `DAVINCI_RESOLVE_MCP_DIR` environment variable instead of editing tracked config files.

## Set `DAVINCI_RESOLVE_MCP_DIR`

PowerShell (current user, persistent):

```powershell
[Environment]::SetEnvironmentVariable("DAVINCI_RESOLVE_MCP_DIR", "C:\Users\pc-server\tools\davinci-resolve-mcp-11.6.0", "User")
```

PowerShell (current session only):

```powershell
$env:DAVINCI_RESOLVE_MCP_DIR = "C:\Users\pc-server\tools\davinci-resolve-mcp-11.6.0"
```

Restart your editor / terminal / MCP client after setting a user-level environment variable so child processes inherit it.

## How Each Client Resolves the Path

- **Claude Code (`.mcp.json`)**: Uses Claude Code's built-in `${DAVINCI_RESOLVE_MCP_DIR:-D:\mcp-servers\davinci-resolve-mcp}` expansion in `command` and `args[0]`. When `DAVINCI_RESOLVE_MCP_DIR` is unset, it falls back to `D:\mcp-servers\davinci-resolve-mcp`.
- **Codex CLI (`.codex/config.toml`)**: TOML strings do not expand `${VAR:-default}`, and Codex filters inherited environment variables unless listed in `env_vars`. The `[mcp_servers.davinci-resolve]` entry forwards `env_vars = ['DAVINCI_RESOLVE_MCP_DIR']` to a `powershell.exe -NoProfile` launcher that uses `$env:DAVINCI_RESOLVE_MCP_DIR` when set and falls back to `D:\mcp-servers\davinci-resolve-mcp` otherwise.
- **Note on `scripts/check_mcp_update.py`**: That helper reads `.mcp.json`'s `args[0]` literally without expanding `${...}`. Until it is updated separately, pass a machine-specific JSON via `--mcp-json` when running it on a non-`D:\` machine.
