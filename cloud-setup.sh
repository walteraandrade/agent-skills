#!/bin/bash
# Paste this into a Claude Code cloud environment's "Setup script" (claude.ai/code).
# It runs before Claude starts and puts the skills in ~/.claude/skills.
set -euo pipefail
rm -rf /tmp/agent-skills
git clone --depth 1 https://github.com/walteraandrade/agent-skills /tmp/agent-skills
bash /tmp/agent-skills/install.sh
if ! command -v rg >/dev/null || ! command -v bsdtar >/dev/null; then
  (apt-get update -qq && apt-get install -y -qq ripgrep libarchive-tools bubblewrap) || echo "scan-untrusted tools not installed" >&2
fi
