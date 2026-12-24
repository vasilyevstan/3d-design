P=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
k=$1; $P ../../work/memguard.py --max-gb 6 -- $P -u g_byte_v3.py N11-ctl-$k --ctl $k > gbyte-ctl-$k.log 2>&1
