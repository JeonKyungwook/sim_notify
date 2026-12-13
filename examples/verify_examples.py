#!/usr/bin/env python3
"""Check that every example in examples/cases.tsv still prints exactly its expected_*.txt.

usage (from anywhere):  python examples/verify_examples.py            -> compare, exit 0 if all match
                        python examples/verify_examples.py --update   -> rewrite expected files (maintainers only:
                                                                         read the diff before committing)
No network: SIM_NOTIFY_WEBHOOK is forced empty (print-only), and SIM_NOTIFY_* defaults from your shell are cleared.
Normalised before comparing: line endings, and the elapsed time in run output (time=hh:mm:ss -> time=<t>).
Standard library only, Python 3.6+."""
import os, re, shlex, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
update = "--update" in sys.argv[1:]

env = {k: v for k, v in os.environ.items() if not k.startswith("SIM_NOTIFY_")}
env.update(SIM_NOTIFY_WEBHOOK="", PYTHONIOENCODING="utf-8")   # print-only; same bytes on Windows (cp949) and POSIX

def normalise(text):
    text = text.replace("\r\n", "\n")
    return re.sub(r"time=\d\d:\d\d:\d\d", "time=<t>", text)

cases = []
for line in open(os.path.join(here, "cases.tsv"), encoding="utf-8"):
    if line.strip() and not line.startswith("#"):
        cid, rc, exp, cmd = line.rstrip("\n").split("\t")
        cases.append((cid, int(rc), exp, cmd))

bad = 0
for cid, rc_exp, exp, cmd in cases:
    argv = [sys.executable if t == "python" else t for t in shlex.split(cmd)]
    p = subprocess.run(argv, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True, encoding="utf-8", errors="replace")
    got = normalise(p.stdout)
    path = os.path.join(here, exp)
    demo_log = os.path.join(here, "05_run_print_only", "demo.log")
    if os.path.isfile(demo_log): os.remove(demo_log)          # run example writes a log; keep the tree clean
    if update:
        open(path, "w", encoding="utf-8", newline="\n").write(got)
        print("{:<18} updated  {}".format(cid, exp)); continue
    want = normalise(open(path, encoding="utf-8").read()) if os.path.isfile(path) else None
    ok = (want == got) and (p.returncode == rc_exp)
    bad += 0 if ok else 1
    print("{:<18} {:<5} exit={} (expect {})  {}".format(cid, "OK" if ok else "DIFF", p.returncode, rc_exp, exp))
    if not ok:
        print("    command : " + cmd)
        if want is None: print("    expected file missing")
        else:
            for i, (a, b) in enumerate(zip((want or "").splitlines() + [""] * 99, got.splitlines() + [""] * 99)):
                if a != b: print("    line {}: expected {!r}\n    {}  got      {!r}".format(i + 1, a, " " * len(str(i + 1)), b)); break
if not update:
    print("\nexamples: {} / {} match expected output".format(len(cases) - bad, len(cases)))
sys.exit(1 if bad else 0)
