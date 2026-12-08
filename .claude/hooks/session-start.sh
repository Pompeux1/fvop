#!/bin/bash
# Installs the agent tools this repo's Claude Code config uses (cloud sessions only):
#   rtk       - rewrites shell commands to shrink their output (PreToolUse hook)
#   graphify  - knowledge-graph skill + read/search nudges (PreToolUse hooks)
#   headroom  - local compression proxy + MCP server (headroom_compress/retrieve/stats)
# ponytail is a Claude Code plugin, enabled in .claude/settings.json; nothing to install.
set -euo pipefail

if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then
  exit 0
fi

RTK_VERSION=v0.49.0
GRAPHIFY_VERSION=0.9.128
HEADROOM_VERSION=0.45.0

export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"

# graphify (PyPI package is "graphifyy")
if ! graphify --version 2>/dev/null | grep -qx "graphify $GRAPHIFY_VERSION"; then
  uv tool install --force "graphifyy==$GRAPHIFY_VERSION"
fi

# headroom CLI with proxy + MCP extras
if ! headroom --version 2>/dev/null | grep -q "version $HEADROOM_VERSION\$" \
   || ! "$(uv tool dir)/headroom-ai/bin/python" -c 'import fastapi, mcp' 2>/dev/null; then
  uv tool install --force --python 3.13 "headroom-ai[proxy,mcp]==$HEADROOM_VERSION"
fi

# rtk: GitHub release downloads are blocked by the cloud proxy, so build from the tagged source.
# (crates.io "rtk" is a different project.) First build takes a few minutes; later sessions reuse it.
if ! rtk --version 2>/dev/null | grep -q "${RTK_VERSION#v}"; then
  cargo install --locked --force --git https://github.com/rtk-ai/rtk --tag "$RTK_VERSION" rtk
fi

# Start the headroom proxy in the background if it isn't already answering.
# Telemetry, the upload beacon and the Anthropic usage poller are switched off.
if ! curl -fs -o /dev/null --max-time 2 http://127.0.0.1:8787/health; then
  mkdir -p "$HOME/.headroom"
  HEADROOM_BEACON=off HEADROOM_TELEMETRY=off DO_NOT_TRACK=1 \
    nohup headroom proxy --port 8787 --no-subscription-tracking \
    >"$HOME/.headroom/proxy.log" 2>&1 </dev/null &
  disown || true
fi

if [ -n "${CLAUDE_ENV_FILE:-}" ]; then
  echo 'export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"' >> "$CLAUDE_ENV_FILE"
fi
