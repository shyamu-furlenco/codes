#!/bin/bash
# GitHub MCP server launcher.
# Auth comes from the `gh` CLI keyring (no token stored here).
# Prepend Homebrew bin so `gh` is found even under Claude Desktop's minimal PATH.
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

DIR="/Users/furlenco/Documents/codes/mcp-github-server"
exec "$DIR/.venv/bin/python" "$DIR/src/server.py"
