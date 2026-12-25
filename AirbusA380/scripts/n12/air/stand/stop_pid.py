"""Stop one of MY OWN processes by pid (SIGTERM), refusing the owner's Blender pids. usage: stop_pid.py PID"""
import os, sys, signal
pid = int(sys.argv[1]); assert pid not in (59199, 76189, 89129, 97388)
os.kill(pid, signal.SIGTERM); print("sent SIGTERM", pid)
