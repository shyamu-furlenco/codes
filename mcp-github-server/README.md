# GitHub MCP Server

A local [MCP](https://modelcontextprotocol.io) server that lets **Claude Desktop** work with GitHub:
read repos & code, browse issues & PRs, and inspect GitHub Actions / CI runs. It wraps your
already-authenticated **`gh` CLI**, so there is **no token to configure here** — it reuses your
`gh auth` session.

Built to mirror the sibling `mcp-databricks-server/` (stdio transport, `config/settings.json`
guardrails, JSON-returning tools), minus the SDK/auth plumbing.

## Prerequisites

- Python 3.11+
- [`gh` CLI](https://cli.github.com/) installed and logged in:
  ```bash
  brew install gh
  gh auth login        # needs scopes: repo, read:org, workflow
  gh auth status       # confirm you're logged in
  ```

## Install

```bash
cd mcp-github-server
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Verify

```bash
python3.11 test_connection.py
```

Expects: `gh auth status` OK → a non-empty repo list → the write guardrail blocking `create_issue`.

Optionally inspect every tool in a browser UI (no Claude restart needed):

```bash
npx @modelcontextprotocol/inspector python3.11 src/server.py
```

## Register in Claude Desktop

Edit `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "github": {
      "command": "python3.11",
      "args": ["/Users/furlenco/Documents/codes/mcp-github-server/src/server.py"],
      "cwd": "/Users/furlenco/Documents/codes/mcp-github-server"
    }
  }
}
```

No `env` block is needed — `gh` reads its own keyring. Restart Claude Desktop with **Cmd+Q** (closing
the window is not enough). Then try: *"list my Furlenco repos"* or *"show failing CI runs on furlenco/sms"*.

> **PATH note:** Claude Desktop launches with a minimal `PATH`. The server auto-discovers `gh` from
> `PATH` → `config.github.gh_path` → common Homebrew locations. If it can't find `gh`, set
> `github.gh_path` in `config/settings.json` to its absolute path (e.g. `/opt/homebrew/bin/gh`).

## Tools

### Read (always allowed)

| Tool | Purpose |
|---|---|
| `list_repos` | List repos for a user/org (defaults to `default_owner`) |
| `view_repo` | Repo metadata: default branch, topics, license, language, sizes |
| `list_branches` | Branches with protection status and head SHA |
| `list_commits` | Recent commits, optionally by ref/path |
| `read_file` | File contents at a path/ref (dir path → listing) |
| `search_code` | GitHub code search, optionally scoped to a repo/owner |
| `list_issues` | Issues, filtered by state/label/assignee/search |
| `view_issue` | One issue with body + comments |
| `list_prs` | Pull requests, filtered by state/label/search |
| `view_pr` | One PR: body, reviews, files, CI checks (+ optional diff) |
| `list_workflow_runs` | Actions/CI runs, filtered by workflow/branch/status |
| `view_run` | One run with jobs (+ optional failed-step logs) |

### Write (gated)

`create_issue`, `add_comment`, `create_pr`, `trigger_workflow`.

These are **disabled by default**. To enable, set `guardrails.allow_writes = true` in
`config/settings.json`. While disabled, calling any write tool returns a clear `PermissionError`
instead of acting.

## Configuration — `config/settings.json`

```json
{
  "github": {
    "default_owner": "furlenco",   // used when a tool omits 'owner'
    "gh_path": ""                  // absolute path to gh, if not on PATH
  },
  "guardrails": {
    "allow_writes": false,         // master switch for all write tools
    "allowed_owners": [],          // [] = any repo you can reach; else whitelist owners
    "command_timeout_sec": 30,     // per-gh-command timeout
    "max_output_bytes": 1000000,   // truncate large tool responses
    "default_limit": 30            // default page size for list tools
  }
}
```

No secrets live in this file — auth comes entirely from `gh`.

## Notes

- The server never builds shell strings; every `gh` invocation passes arguments as a list
  (`asyncio.create_subprocess_exec`), so tool arguments can't trigger shell injection.
- Headless/remote use (cron, no keyring) would need a `GH_TOKEN` env var instead of the keyring —
  out of scope for this local Claude Desktop setup.
