#!/usr/bin/env python3
"""Stand-in for a simulator/synthesis command so `run` mode can be tried on any OS without EDA tools.
usage: python examples/fake_sim.py <log-to-replay> [exit-code] [delay-seconds]
Prints the given log file as-is (as if the tool produced it) and exits with the given code (default 0)."""
import sys, time
if len(sys.argv) < 2:
    sys.exit(__doc__)
if len(sys.argv) > 3:
    time.sleep(float(sys.argv[3]))
out = getattr(sys.stdout, "buffer", sys.stdout)
out.write(open(sys.argv[1], "rb").read()); out.flush()
sys.exit(int(sys.argv[2]) if len(sys.argv) > 2 else 0)
