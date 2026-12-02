# MCP server recipes

Verified endpoint and environment per server. Paths below are this project's
install; re-verify they exist before reuse on another machine.

## davinci-resolve (community MCP, stdio)

Source checkout: `C:/Users/pc-server/tools/davinci-resolve-mcp`
(origin `https://github.com/samuelgursky/davinci-resolve-mcp`, `src/server.py`,
`venv/Scripts/python.exe`). The repo's `.mcp.json` points at the same two
paths plus this env block — keep the two in sync, and run
`python scripts/check_mcp_update.py` before reporting the install healthy.

```
hermes mcp add davinci-resolve \
  --env RESOLVE_SCRIPT_API="C:/ProgramData/Blackmagic Design/DaVinci Resolve/Support/Developer/Scripting" \
  --env RESOLVE_SCRIPT_LIB="C:/Program Files/Blackmagic Design/DaVinci Resolve/fusionscript.dll" \
  --env PYTHONPATH="C:/ProgramData/Blackmagic Design/DaVinci Resolve/Support/Developer/Scripting/Modules" \
  --connect-timeout 120 \
  --command "C:/Users/pc-server/tools/davinci-resolve-mcp/venv/Scripts/python.exe" \
  --args "C:/Users/pc-server/tools/davinci-resolve-mcp/src/server.py"
```

Expected result: ~37 compound tools (`resolve_control`, `timeline`,
`media_pool`, `render`, `fusion_comp`, ...). Probe with
`resolve_control get_version`.

Note: this server ignores unrecognised argv, which is exactly why a misplaced
`--env` in `args` does not fail the add — check the saved config.

## Descript (remote, OAuth)

```
hermes mcp add descript --url https://api.descript.com/v2/mcp --auth oauth --connect-timeout 600
```

Consent page opens in the browser; the callback is loopback. Scope is a single
Descript Drive — the Drive signed into in the browser is the one the MCP can
see. `hermes mcp login descript` re-runs the flow if the token expires.

### Descript rejects Hermes' CIMD client identity

Descript's authorization server is Stytch-backed and does not resolve
unregistered CIMD client metadata, so the consent page renders and then fails
with `The Connected App requested could not be found.` (Stytch
`connected_app_not_found`). Hermes' timeout message suggests `cimd: false`, but
that alone is not enough — it only stops sending the metadata URL; with no
client identity at all the flow still fails. Register a client at the server's
advertised RFC 7591 `registration_endpoint` and pin the issued `client_id`.
This is the general repair for any OAuth MCP server that advertises CIMD but
rejects Hermes' document.

```
# 1. Dynamic client registration (open endpoint, no auth) -> HTTP 201 + client_id
curl -s -X POST "https://auth.descript.com/v1/oauth2/register" \
  -H "Content-Type: application/json" \
  --data '{
    "client_name": "Hermes Agent (local)",
    "client_uri": "https://hermes-agent.nousresearch.com",
    "application_type": "native",
    "redirect_uris": ["http://127.0.0.1:27890/callback", "http://localhost:27890/callback",
                      "http://127.0.0.1:27891/callback", "http://localhost:27891/callback"],
    "grant_types": ["authorization_code", "refresh_token"],
    "response_types": ["code"],
    "token_endpoint_auth_method": "none"
  }'

# 2. Pin the registered client (redirect_port must match a registered redirect_uri)
hermes config set mcp_servers.descript.url https://api.descript.com/v2/mcp
hermes config set mcp_servers.descript.auth oauth
hermes config set mcp_servers.descript.oauth.flow browser
hermes config set mcp_servers.descript.oauth.client_id connected-app-live-<uuid>
hermes config set mcp_servers.descript.oauth.redirect_port 27890
hermes config set mcp_servers.descript.oauth.cimd false
hermes config set mcp_servers.descript.enabled true

# 3. Consent now resolves; verify
login:  hermes mcp login descript      # browser -> Allow -> token persists
test:   hermes mcp test descript       # connects and lists the project/transcript tools
```

`hermes config set` is the sanctioned writer for these nested `oauth.*` keys
(`hermes mcp add` has no flag for them). The entry must exist in config before
`hermes mcp login` will touch it. This is also the way to register a server
whose provider needs a pinned identity: write the entry with `config set`, then
run `hermes mcp login <name>` — login performs the browser flow and re-probes.

The registration endpoint is discoverable rather than guessed: fetch
`https://<authorization-server-host>/.well-known/oauth-authorization-server` and
read `registration_endpoint` (and `client_id_metadata_document_supported`). When
it is present, a provider that rejects the CIMD document can always be reached
by registering a client and pinning its `client_id`; the same recipe covers
Descript (`auth.descript.com/v1/oauth2/register`) and HeyGen
(`api2.heygen.com/v1/oauth/register`).

## HyperFrames by HeyGen (remote, OAuth)

```
hermes mcp add hyperframes --url https://mcp.heygen.com/mcp/hyperframes/ --auth oauth --connect-timeout 600
```

Needs a HeyGen account with HyperFrames access and credits. Its authorization
server is `https://api2.heygen.com` (metadata at
`https://api2.heygen.com/.well-known/oauth-authorization-server`); it advertises
both `client_id_metadata_document_supported: true` and an RFC 7591
`registration_endpoint`, so the Descript CIMD/DCR repair above applies if the
consent page rejects Hermes' document. Verified live: CIMD works here, 18 tools
discovered (`compose`, `render_video`, `list_projects`, ...).

If `hermes mcp add hyperframes` hangs after the `Enable all N tools?` prompt
and never writes config, the completed browser flow has already left
`$HERMES_HOME/mcp-tokens/hyperframes.json`; write the entry with `config set`
(`url`, `auth oauth`, `oauth.flow browser`, `enabled true`) and verify with
`hermes mcp test hyperframes`.
