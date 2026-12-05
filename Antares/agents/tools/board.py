"""Print the state board: the latest status line of every agent in a status log.

usage: python3 board.py <status_log>
An agent whose last line is older than five minutes and is not DONE or BLOCKED is shown as NO STATUS (silence is never progress).
"""
import sys
import time

last = {}
for raw in open(sys.argv[1]):
    parts = [p.strip() for p in raw.rstrip("\n").split(" | ")]
    if len(parts) >= 4:
        last[parts[1]] = parts

now = time.localtime()
now_s = now.tm_hour * 3600 + now.tm_min * 60 + now.tm_sec
print(f"{'agent':<16}{'state':<11}{'progress':<10}doing")
for agent, p in last.items():
    h, m, s = (int(x) for x in p[0].split(":"))
    age = (now_s - (h * 3600 + m * 60 + s)) % 86400
    state = p[2]
    if state not in ("DONE", "BLOCKED") and age > 300:
        state = "NO STATUS"
    progress = p[4].replace("progress ", "") if len(p) > 4 else "-"
    print(f"{agent:<16}{state:<11}{progress:<10}{p[3]} ({age // 60} min ago)")
