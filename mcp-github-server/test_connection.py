"""
Smoke test for the GitHub MCP server.
Verifies the `gh` CLI is found + authenticated, then exercises a couple of
read tool handlers directly (no MCP transport needed).

Run:  python3.11 test_connection.py
"""

import asyncio
import json
import sys

sys.path.insert(0, "src")
import server  # noqa: E402


async def main() -> int:
    print(f"gh binary:      {server.GH_BIN}")
    print(f"default_owner:  {server.DEFAULT_OWNER!r}")
    print(f"allow_writes:   {server.ALLOW_WRITES}")
    print(f"allowed_owners: {sorted(server.ALLOWED_OWNERS) or '(any)'}")
    print("-" * 60)

    # 1. Auth check
    try:
        auth = await server.run_gh(["auth", "status"])
        print("gh auth status OK:\n" + auth.strip())
    except Exception as e:
        print(f"FAIL: gh auth status -> {e}")
        return 1
    print("-" * 60)

    # 2. list_repos for the default owner
    owner = server.DEFAULT_OWNER or "github"
    try:
        result = await server.tool_list_repos({"owner": owner, "limit": 5})
        repos = json.loads(result[0].text)
        print(f"list_repos({owner}) -> {len(repos)} repos")
        for r in repos[:5]:
            print(f"  - {r.get('nameWithOwner')}  ({r.get('visibility')})")
    except Exception as e:
        print(f"FAIL: list_repos -> {e}")
        return 1
    print("-" * 60)

    # 3. Confirm the write guardrail blocks when allow_writes is false
    if not server.ALLOW_WRITES:
        try:
            await server.tool_create_issue({"repo": f"{owner}/_smoke_", "title": "x"})
            print("FAIL: create_issue was NOT blocked despite allow_writes=false")
            return 1
        except PermissionError:
            print("write guardrail OK: create_issue blocked (allow_writes=false)")
    else:
        print("note: allow_writes=true — write guardrail not exercised")

    print("-" * 60)
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
