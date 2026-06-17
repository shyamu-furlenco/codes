"""
GitHub MCP Server
Exposes GitHub to Claude Desktop by wrapping the authenticated `gh` CLI.
Capabilities: read repos & code, issues & PRs, Actions/CI runs, plus
              guarded write tools (create issue/PR, comment, trigger workflow).
Guardrails: writes disabled by default, optional owner whitelist,
            command timeout, output-size cap, default result limit.
Auth: reuses your existing `gh auth` session — no token stored here.
"""

import os
import json
import shutil
import base64
import asyncio
import logging

import mcp.types as types
from mcp.server import Server
from mcp.server.stdio import stdio_server

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("github-mcp")

# ── Config ────────────────────────────────────────────────────────────────────
def load_config() -> dict:
    cfg_path = os.path.join(os.path.dirname(__file__), "../config/settings.json")
    with open(cfg_path) as f:
        return json.load(f)

CFG = load_config()

GITHUB        = CFG.get("github", {})
DEFAULT_OWNER = os.getenv("GITHUB_DEFAULT_OWNER", GITHUB.get("default_owner", ""))

GUARDRAILS          = CFG.get("guardrails", {})
ALLOW_WRITES        = bool(GUARDRAILS.get("allow_writes",        False))
ALLOWED_OWNERS      = set(GUARDRAILS.get("allowed_owners",          []))
COMMAND_TIMEOUT_SEC = int(GUARDRAILS.get("command_timeout_sec",     30))
MAX_OUTPUT_BYTES    = int(GUARDRAILS.get("max_output_bytes", 1_000_000))
DEFAULT_LIMIT       = int(GUARDRAILS.get("default_limit",           30))

# ── gh binary discovery ─────────────────────────────────────────────────────────
# Claude Desktop spawns the server with a minimal PATH, so `gh` on /opt/homebrew/bin
# may not be found. Resolve once: PATH → config.github.gh_path → common Homebrew paths.
def _resolve_gh() -> str:
    found = shutil.which("gh")
    if found:
        return found
    cfg_path = GITHUB.get("gh_path") or os.getenv("GH_PATH", "")
    if cfg_path and os.path.exists(cfg_path):
        return cfg_path
    for cand in ("/opt/homebrew/bin/gh", "/usr/local/bin/gh", "/usr/bin/gh"):
        if os.path.exists(cand):
            return cand
    raise FileNotFoundError(
        "Could not find the `gh` CLI. Install it (brew install gh) and run `gh auth login`, "
        "or set github.gh_path in config/settings.json to its absolute path."
    )

GH_BIN = _resolve_gh()
log.info(f"using gh binary: {GH_BIN}")

# ── Guardrail helpers ─────────────────────────────────────────────────────────
def enforce_writes_allowed(tool: str):
    if not ALLOW_WRITES:
        raise PermissionError(
            f"Write tool '{tool}' is disabled. This MCP is read-only by default. "
            "Set guardrails.allow_writes = true in config/settings.json to enable writes."
        )

def enforce_owner_allowed(owner: str):
    if owner and ALLOWED_OWNERS and owner not in ALLOWED_OWNERS:
        raise PermissionError(
            f"Owner '{owner}' is not in the allowed list: {sorted(ALLOWED_OWNERS)}"
        )

def _split_repo(repo: str) -> tuple[str, str]:
    """Split 'owner/name' into (owner, name); raise if malformed."""
    if not repo or "/" not in repo:
        raise ValueError(f"'repo' must be in 'owner/name' form, got: {repo!r}")
    owner, name = repo.split("/", 1)
    return owner, name

def _truncate_text(text: str) -> tuple[str, bool]:
    encoded = text.encode("utf-8", errors="replace")
    if len(encoded) <= MAX_OUTPUT_BYTES:
        return text, False
    return encoded[:MAX_OUTPUT_BYTES].decode("utf-8", errors="ignore"), True

# ── gh subprocess runner ──────────────────────────────────────────────────────
async def run_gh(args: list[str]) -> str:
    """Run `gh <args>` as a subprocess (args are a list — never shell-interpolated).
    Returns stdout text. Raises on non-zero exit or timeout."""
    log.info("gh %s", " ".join(args))
    proc = await asyncio.create_subprocess_exec(
        GH_BIN, *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        # Force non-interactive: gh must never prompt inside an MCP transport.
        env={**os.environ, "GH_PROMPT_DISABLED": "1", "GH_PAGER": "", "NO_COLOR": "1"},
    )
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=COMMAND_TIMEOUT_SEC)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        raise TimeoutError(f"gh command exceeded {COMMAND_TIMEOUT_SEC}s timeout: gh {' '.join(args)}")

    if proc.returncode != 0:
        err = stderr.decode("utf-8", errors="replace").strip() or "(no stderr)"
        raise RuntimeError(f"gh exited {proc.returncode}: {err}")
    return stdout.decode("utf-8", errors="replace")

async def run_gh_json(args: list[str]):
    """Run gh and parse stdout as JSON. Returns parsed object."""
    out = (await run_gh(args)).strip()
    if not out:
        return []
    return json.loads(out)

def _ok(payload) -> list[types.TextContent]:
    """Serialize a result payload to a single TextContent, truncating if huge."""
    text = json.dumps(payload, default=str, indent=2)
    text, truncated = _truncate_text(text)
    if truncated:
        text += f"\n\n[truncated at {MAX_OUTPUT_BYTES} bytes — narrow your request]"
    return [types.TextContent(type="text", text=text)]

# ── MCP server setup ──────────────────────────────────────────────────────────
app = Server("github-mcp")

# JSON field sets requested from gh for each list/view tool.
_REPO_FIELDS  = "name,nameWithOwner,description,visibility,defaultBranchRef,isPrivate,isFork,updatedAt,url,primaryLanguage,stargazerCount"
_ISSUE_FIELDS = "number,title,state,author,labels,assignees,createdAt,updatedAt,url"
_PR_FIELDS    = "number,title,state,author,baseRefName,headRefName,isDraft,mergeable,createdAt,updatedAt,url,labels"
_RUN_FIELDS   = "databaseId,name,displayTitle,status,conclusion,event,headBranch,workflowName,createdAt,url"


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    handler = _DISPATCH.get(name)
    if handler is None:
        raise ValueError(f"Unknown tool: {name}")
    return await handler(arguments)


# ════════════════════════════════════════════════════════════════════════════
# READ TOOLS
# ════════════════════════════════════════════════════════════════════════════

async def tool_list_repos(args: dict) -> list[types.TextContent]:
    owner = args.get("owner") or DEFAULT_OWNER
    if not owner:
        raise ValueError("'owner' is required (no default_owner configured).")
    enforce_owner_allowed(owner)
    limit = int(args.get("limit", DEFAULT_LIMIT))
    gh_args = ["repo", "list", owner, "--limit", str(limit), "--json", _REPO_FIELDS]
    if args.get("source_only"):
        gh_args += ["--source"]
    return _ok(await run_gh_json(gh_args))


async def tool_view_repo(args: dict) -> list[types.TextContent]:
    repo = args.get("repo", "")
    owner, _ = _split_repo(repo)
    enforce_owner_allowed(owner)
    return _ok(await run_gh_json(["repo", "view", repo, "--json",
                                  _REPO_FIELDS + ",licenseInfo,repositoryTopics,diskUsage,pushedAt"]))


async def tool_list_branches(args: dict) -> list[types.TextContent]:
    repo = args.get("repo", "")
    owner, name = _split_repo(repo)
    enforce_owner_allowed(owner)
    per_page = int(args.get("limit", DEFAULT_LIMIT))
    return _ok(await run_gh_json(["api", f"repos/{owner}/{name}/branches",
                                  "-X", "GET", "-F", f"per_page={per_page}", "--jq",
                                  "[.[] | {name: .name, protected: .protected, sha: .commit.sha}]"]))


async def tool_list_commits(args: dict) -> list[types.TextContent]:
    repo = args.get("repo", "")
    owner, name = _split_repo(repo)
    enforce_owner_allowed(owner)
    per_page = int(args.get("limit", DEFAULT_LIMIT))
    gh_args = ["api", f"repos/{owner}/{name}/commits", "-X", "GET", "-F", f"per_page={per_page}"]
    if args.get("ref"):
        gh_args += ["-F", f"sha={args['ref']}"]
    if args.get("path"):
        gh_args += ["-F", f"path={args['path']}"]
    gh_args += ["--jq", "[.[] | {sha: .sha, message: .commit.message, author: .commit.author.name, date: .commit.author.date, url: .html_url}]"]
    return _ok(await run_gh_json(gh_args))


async def tool_read_file(args: dict) -> list[types.TextContent]:
    repo = args.get("repo", "")
    path = args.get("path", "")
    if not path:
        raise ValueError("'path' is required.")
    owner, name = _split_repo(repo)
    enforce_owner_allowed(owner)
    endpoint = f"repos/{owner}/{name}/contents/{path}"
    if args.get("ref"):
        endpoint += f"?ref={args['ref']}"
    meta = json.loads(await run_gh(["api", endpoint]))
    if isinstance(meta, list):
        # Directory listing
        return _ok([{"name": e["name"], "type": e["type"], "path": e["path"], "size": e.get("size")} for e in meta])
    if meta.get("encoding") == "base64":
        content = base64.b64decode(meta["content"]).decode("utf-8", errors="replace")
    else:
        content = meta.get("content", "")
    content, truncated = _truncate_text(content)
    return _ok({"path": meta.get("path"), "size": meta.get("size"), "sha": meta.get("sha"),
                "truncated": truncated, "content": content})


async def tool_search_code(args: dict) -> list[types.TextContent]:
    query = args.get("query", "")
    if not query:
        raise ValueError("'query' is required.")
    limit = int(args.get("limit", DEFAULT_LIMIT))
    gh_args = ["search", "code", query, "--limit", str(limit), "--json", "path,repository,url,textMatches"]
    if args.get("repo"):
        gh_args += ["--repo", args["repo"]]
    if args.get("owner"):
        gh_args += ["--owner", args["owner"]]
    return _ok(await run_gh_json(gh_args))


async def tool_list_issues(args: dict) -> list[types.TextContent]:
    repo = args.get("repo", "")
    owner, _ = _split_repo(repo)
    enforce_owner_allowed(owner)
    limit = int(args.get("limit", DEFAULT_LIMIT))
    gh_args = ["issue", "list", "--repo", repo, "--limit", str(limit),
               "--state", args.get("state", "open"), "--json", _ISSUE_FIELDS]
    if args.get("label"):
        gh_args += ["--label", args["label"]]
    if args.get("assignee"):
        gh_args += ["--assignee", args["assignee"]]
    if args.get("search"):
        gh_args += ["--search", args["search"]]
    return _ok(await run_gh_json(gh_args))


async def tool_view_issue(args: dict) -> list[types.TextContent]:
    repo = args.get("repo", "")
    number = args.get("number")
    if not number:
        raise ValueError("'number' is required.")
    owner, _ = _split_repo(repo)
    enforce_owner_allowed(owner)
    return _ok(await run_gh_json(["issue", "view", str(number), "--repo", repo,
                                  "--json", _ISSUE_FIELDS + ",body,comments,milestone,closed,closedAt"]))


async def tool_list_prs(args: dict) -> list[types.TextContent]:
    repo = args.get("repo", "")
    owner, _ = _split_repo(repo)
    enforce_owner_allowed(owner)
    limit = int(args.get("limit", DEFAULT_LIMIT))
    gh_args = ["pr", "list", "--repo", repo, "--limit", str(limit),
               "--state", args.get("state", "open"), "--json", _PR_FIELDS]
    if args.get("label"):
        gh_args += ["--label", args["label"]]
    if args.get("search"):
        gh_args += ["--search", args["search"]]
    return _ok(await run_gh_json(gh_args))


async def tool_view_pr(args: dict) -> list[types.TextContent]:
    repo = args.get("repo", "")
    number = args.get("number")
    if not number:
        raise ValueError("'number' is required.")
    owner, _ = _split_repo(repo)
    enforce_owner_allowed(owner)
    payload = await run_gh_json(["pr", "view", str(number), "--repo", repo,
                                 "--json", _PR_FIELDS + ",body,comments,reviews,additions,deletions,changedFiles,files,statusCheckRollup,mergedAt"])
    if args.get("include_diff"):
        try:
            diff, truncated = _truncate_text(await run_gh(["pr", "diff", str(number), "--repo", repo]))
            payload["diff"] = diff
            payload["diff_truncated"] = truncated
        except Exception as e:  # diff is best-effort
            payload["diff_error"] = str(e)
    return _ok(payload)


async def tool_list_workflow_runs(args: dict) -> list[types.TextContent]:
    repo = args.get("repo", "")
    owner, _ = _split_repo(repo)
    enforce_owner_allowed(owner)
    limit = int(args.get("limit", DEFAULT_LIMIT))
    gh_args = ["run", "list", "--repo", repo, "--limit", str(limit), "--json", _RUN_FIELDS]
    if args.get("workflow"):
        gh_args += ["--workflow", args["workflow"]]
    if args.get("branch"):
        gh_args += ["--branch", args["branch"]]
    if args.get("status"):
        gh_args += ["--status", args["status"]]
    return _ok(await run_gh_json(gh_args))


async def tool_view_run(args: dict) -> list[types.TextContent]:
    repo = args.get("repo", "")
    run_id = args.get("run_id")
    if not run_id:
        raise ValueError("'run_id' is required.")
    owner, _ = _split_repo(repo)
    enforce_owner_allowed(owner)
    payload = await run_gh_json(["run", "view", str(run_id), "--repo", repo,
                                 "--json", "databaseId,name,displayTitle,status,conclusion,event,headBranch,workflowName,createdAt,url,jobs"])
    if args.get("include_failed_logs"):
        try:
            logs, truncated = _truncate_text(await run_gh(["run", "view", str(run_id), "--repo", repo, "--log-failed"]))
            payload["failed_logs"] = logs
            payload["failed_logs_truncated"] = truncated
        except Exception as e:  # no failed jobs / logs expired
            payload["failed_logs_note"] = str(e)
    return _ok(payload)


# ════════════════════════════════════════════════════════════════════════════
# WRITE TOOLS (gated on allow_writes)
# ════════════════════════════════════════════════════════════════════════════

async def tool_create_issue(args: dict) -> list[types.TextContent]:
    enforce_writes_allowed("create_issue")
    repo = args.get("repo", "")
    title = args.get("title", "")
    if not title:
        raise ValueError("'title' is required.")
    owner, _ = _split_repo(repo)
    enforce_owner_allowed(owner)
    gh_args = ["issue", "create", "--repo", repo, "--title", title, "--body", args.get("body", "")]
    for label in args.get("labels", []) or []:
        gh_args += ["--label", label]
    for assignee in args.get("assignees", []) or []:
        gh_args += ["--assignee", assignee]
    url = (await run_gh(gh_args)).strip()
    return _ok({"status": "created", "url": url})


async def tool_add_comment(args: dict) -> list[types.TextContent]:
    enforce_writes_allowed("add_comment")
    repo = args.get("repo", "")
    number = args.get("number")
    body = args.get("body", "")
    if not (number and body):
        raise ValueError("'number' and 'body' are required.")
    owner, _ = _split_repo(repo)
    enforce_owner_allowed(owner)
    # `gh issue comment` works for PRs too, but use the pr subcommand when asked for clarity.
    kind = "pr" if args.get("is_pr") else "issue"
    url = (await run_gh([kind, "comment", str(number), "--repo", repo, "--body", body])).strip()
    return _ok({"status": "commented", "url": url})


async def tool_create_pr(args: dict) -> list[types.TextContent]:
    enforce_writes_allowed("create_pr")
    repo = args.get("repo", "")
    title = args.get("title", "")
    head = args.get("head", "")
    if not (title and head):
        raise ValueError("'title' and 'head' (source branch) are required.")
    owner, _ = _split_repo(repo)
    enforce_owner_allowed(owner)
    gh_args = ["pr", "create", "--repo", repo, "--title", title, "--body", args.get("body", ""), "--head", head]
    if args.get("base"):
        gh_args += ["--base", args["base"]]
    if args.get("draft"):
        gh_args += ["--draft"]
    url = (await run_gh(gh_args)).strip()
    return _ok({"status": "created", "url": url})


async def tool_trigger_workflow(args: dict) -> list[types.TextContent]:
    enforce_writes_allowed("trigger_workflow")
    repo = args.get("repo", "")
    workflow = args.get("workflow", "")
    if not workflow:
        raise ValueError("'workflow' (file name or ID) is required.")
    owner, _ = _split_repo(repo)
    enforce_owner_allowed(owner)
    gh_args = ["workflow", "run", workflow, "--repo", repo]
    if args.get("ref"):
        gh_args += ["--ref", args["ref"]]
    for k, v in (args.get("inputs", {}) or {}).items():
        gh_args += ["-f", f"{k}={v}"]
    out = (await run_gh(gh_args)).strip()
    return _ok({"status": "dispatched", "workflow": workflow, "message": out or "Workflow dispatched."})


_DISPATCH = {
    "list_repos":         tool_list_repos,
    "view_repo":          tool_view_repo,
    "list_branches":      tool_list_branches,
    "list_commits":       tool_list_commits,
    "read_file":          tool_read_file,
    "search_code":        tool_search_code,
    "list_issues":        tool_list_issues,
    "view_issue":         tool_view_issue,
    "list_prs":           tool_list_prs,
    "view_pr":            tool_view_pr,
    "list_workflow_runs": tool_list_workflow_runs,
    "view_run":           tool_view_run,
    "create_issue":       tool_create_issue,
    "add_comment":        tool_add_comment,
    "create_pr":          tool_create_pr,
    "trigger_workflow":   tool_trigger_workflow,
}


# ── Tool listing ──────────────────────────────────────────────────────────────
def _repo_prop():
    return {"type": "string", "description": "Repository in 'owner/name' form, e.g. 'furlenco/sms'."}

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    writes_note = "ENABLED" if ALLOW_WRITES else "DISABLED (read-only mode — set guardrails.allow_writes=true to enable)"
    return [
        # ── Read tools ──
        types.Tool(
            name="list_repos",
            description=f"List repositories for a user or org. Defaults to owner '{DEFAULT_OWNER}' if set.",
            inputSchema={"type": "object", "properties": {
                "owner": {"type": "string", "description": f"User or org login. Defaults to '{DEFAULT_OWNER}'."},
                "limit": {"type": "integer", "description": f"Max repos (default {DEFAULT_LIMIT})."},
                "source_only": {"type": "boolean", "description": "Exclude forks."},
            }},
        ),
        types.Tool(
            name="view_repo",
            description="Show metadata for one repo: description, default branch, topics, license, language, sizes.",
            inputSchema={"type": "object", "properties": {"repo": _repo_prop()}, "required": ["repo"]},
        ),
        types.Tool(
            name="list_branches",
            description="List branches in a repo with protection status and head SHA.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "limit": {"type": "integer", "description": f"Max branches (default {DEFAULT_LIMIT})."},
            }, "required": ["repo"]},
        ),
        types.Tool(
            name="list_commits",
            description="List recent commits in a repo, optionally filtered by ref (branch/sha) and file path.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "ref": {"type": "string", "description": "Branch name or commit SHA to start from."},
                "path": {"type": "string", "description": "Only commits touching this file path."},
                "limit": {"type": "integer", "description": f"Max commits (default {DEFAULT_LIMIT})."},
            }, "required": ["repo"]},
        ),
        types.Tool(
            name="read_file",
            description="Read a file's contents at a path (optionally at a ref). If the path is a directory, returns its listing.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "path": {"type": "string", "description": "File or directory path within the repo."},
                "ref": {"type": "string", "description": "Branch, tag, or commit SHA. Defaults to the default branch."},
            }, "required": ["repo", "path"]},
        ),
        types.Tool(
            name="search_code",
            description="Search code across accessible repos (GitHub code search). Optionally scope to a repo or owner.",
            inputSchema={"type": "object", "properties": {
                "query": {"type": "string", "description": "Code search query, e.g. 'invoice_cycles language:sql'."},
                "repo": {"type": "string", "description": "Limit to 'owner/name'."},
                "owner": {"type": "string", "description": "Limit to an owner/org."},
                "limit": {"type": "integer", "description": f"Max results (default {DEFAULT_LIMIT})."},
            }, "required": ["query"]},
        ),
        types.Tool(
            name="list_issues",
            description="List issues in a repo. Filter by state (open/closed/all), label, assignee, or a search string.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "state": {"type": "string", "enum": ["open", "closed", "all"], "description": "Default 'open'."},
                "label": {"type": "string"},
                "assignee": {"type": "string"},
                "search": {"type": "string", "description": "Free-text issue search."},
                "limit": {"type": "integer", "description": f"Max issues (default {DEFAULT_LIMIT})."},
            }, "required": ["repo"]},
        ),
        types.Tool(
            name="view_issue",
            description="Show a single issue with body and all comments.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "number": {"type": "integer", "description": "Issue number."},
            }, "required": ["repo", "number"]},
        ),
        types.Tool(
            name="list_prs",
            description="List pull requests in a repo. Filter by state, label, or a search string.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "state": {"type": "string", "enum": ["open", "closed", "merged", "all"], "description": "Default 'open'."},
                "label": {"type": "string"},
                "search": {"type": "string"},
                "limit": {"type": "integer", "description": f"Max PRs (default {DEFAULT_LIMIT})."},
            }, "required": ["repo"]},
        ),
        types.Tool(
            name="view_pr",
            description="Show a single PR: body, comments, reviews, changed files, CI check rollup. Set include_diff for the unified diff.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "number": {"type": "integer", "description": "PR number."},
                "include_diff": {"type": "boolean", "description": "Also fetch the unified diff (may be large)."},
            }, "required": ["repo", "number"]},
        ),
        types.Tool(
            name="list_workflow_runs",
            description="List GitHub Actions workflow runs (CI) for a repo. Filter by workflow, branch, or status.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "workflow": {"type": "string", "description": "Workflow file name or ID."},
                "branch": {"type": "string"},
                "status": {"type": "string", "description": "e.g. completed, in_progress, failure, success."},
                "limit": {"type": "integer", "description": f"Max runs (default {DEFAULT_LIMIT})."},
            }, "required": ["repo"]},
        ),
        types.Tool(
            name="view_run",
            description="Show a single workflow run with its jobs. Set include_failed_logs to pull logs of failed steps.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "run_id": {"type": "integer", "description": "Workflow run database ID."},
                "include_failed_logs": {"type": "boolean", "description": "Also fetch logs of failed jobs/steps."},
            }, "required": ["repo", "run_id"]},
        ),
        # ── Write tools (gated) ──
        types.Tool(
            name="create_issue",
            description=f"Create a new issue. Writes are currently {writes_note}.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "title": {"type": "string"},
                "body": {"type": "string"},
                "labels": {"type": "array", "items": {"type": "string"}},
                "assignees": {"type": "array", "items": {"type": "string"}},
            }, "required": ["repo", "title"]},
        ),
        types.Tool(
            name="add_comment",
            description=f"Add a comment to an issue or PR. Set is_pr=true for a pull request. Writes are currently {writes_note}.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "number": {"type": "integer", "description": "Issue or PR number."},
                "body": {"type": "string"},
                "is_pr": {"type": "boolean", "description": "True if 'number' refers to a PR."},
            }, "required": ["repo", "number", "body"]},
        ),
        types.Tool(
            name="create_pr",
            description=f"Open a pull request from 'head' into 'base'. Writes are currently {writes_note}.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "title": {"type": "string"},
                "body": {"type": "string"},
                "head": {"type": "string", "description": "Source branch."},
                "base": {"type": "string", "description": "Target branch. Defaults to the repo default branch."},
                "draft": {"type": "boolean"},
            }, "required": ["repo", "title", "head"]},
        ),
        types.Tool(
            name="trigger_workflow",
            description=f"Dispatch a workflow_dispatch GitHub Actions workflow. Writes are currently {writes_note}.",
            inputSchema={"type": "object", "properties": {
                "repo": _repo_prop(),
                "workflow": {"type": "string", "description": "Workflow file name (e.g. deploy.yml) or ID."},
                "ref": {"type": "string", "description": "Branch/tag to run on. Defaults to the default branch."},
                "inputs": {"type": "object", "description": "Key-value workflow inputs."},
            }, "required": ["repo", "workflow"]},
        ),
    ]


# ── Entry point ───────────────────────────────────────────────────────────────
async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


def run():
    asyncio.run(main())


if __name__ == "__main__":
    run()
