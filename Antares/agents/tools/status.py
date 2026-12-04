"""Print and log one status line: what an agent is doing now, and its state.

usage: python3 status.py <status_log> <agent> <STATE> "<doing now>" [done/total] ["<next>"]
STATE is one of STARTING, READING, RUNNING, WAITING, BLOCKED, DONE. The line is printed and appended to <status_log>, which the
conductor tails and relays to the owner.
"""
import sys
import time

log, agent, state, doing = sys.argv[1:5]
progress = sys.argv[5] if len(sys.argv) > 5 else "-"
nxt = sys.argv[6] if len(sys.argv) > 6 else "-"
line = f"{time.strftime('%H:%M:%S')} | {agent} | {state} | {doing} | progress {progress} | next: {nxt}"
print(line, flush=True)
with open(log, "a") as fh:
    fh.write(line + "\n")
