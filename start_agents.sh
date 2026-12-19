#!/usr/bin/env bash
# Starts the three Spilled agents with the Agentverse mailbox on.
# Usage:  bash start_agents.sh            (all three)
#         bash start_agents.sh matcher    (just AgentMatch)
# Each agent prints an "agent1..." address and an Agent Inspector link.
# Open the Inspector link, click Connect > Mailbox, and the agent appears on Agentverse.
set -e
cd "$(dirname "$0")"
export AGENT_MAILBOX="${AGENT_MAILBOX:-1}"
pip install -q -r requirements.txt

run() { echo "== starting $1 =="; python3 -m "agents.$1" 2>&1 | sed "s/^/[$1] /" & }

if [ -n "$1" ]; then run "$1"; else run matcher; run planner; run tea; fi
echo
echo "Agents are running. Keep this window open. Press Ctrl+C to stop them."
echo "Look for the lines with 'agent1...' and 'Agent inspector available at' above."
wait
