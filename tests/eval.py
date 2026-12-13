#!/usr/bin/env python3
"""Fixed log-set evaluation (2026-10-21): runs `check` on every row of tests/logs/expected.tsv and counts misjudgements.
Completion criterion: misjudgements == 0. Rows whose log is absent (real lab logs are not shipped) are SKIPPED, not passed.
On a 0-misjudgement run with no skipped --known rows, writes <known>.evalstamp so sim_notify warns if the
human-approved known list changes later without a new eval (HW4 feedback, made structural in v2.6)."""
import csv, hashlib, os, subprocess, sys
# v3.0: decode child output as UTF-8 on every OS (Windows default pipe encoding is cp949 -> UnicodeDecodeError)
CHILD_ENV = dict(os.environ, PYTHONIOENCODING="utf-8")
def sh(cmd, **extra_env):
    env = dict(CHILD_ENV, **extra_env)
    return subprocess.run(cmd, stdout=subprocess.PIPE, universal_newlines=True, encoding="utf-8", errors="replace", env=env).stdout
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
tool, known = os.path.join(root, "sim_notify.py"), os.path.join(root, "known_errors.txt")
rows = list(csv.DictReader(open(os.path.join(here, "logs", "expected.tsv"), encoding="utf-8", newline=""), delimiter="\t"))
bad = skipped = skipped_known = run = 0
fmt = "{:<18} {:<26} {:<8} {:<8} {:<5} {:<5} {:<14} {}"
print(fmt.format("type", "file", "expect", "got", "e_exp", "e_got", "profile 1st", "result"))
for r in rows:
    log = os.path.join(here, "logs", r["file"])
    if not os.path.isfile(log):
        skipped += 1; skipped_known += r["opts"].startswith("--known")
        print(fmt.format(r["type"], r["file"], r["expect"], "-", r["errors"], "-", "-", "SKIPPED (log not shipped)")); continue
    run += 1
    if r["type"] == "hang":   # watch mode, short timeout: no done marker -> exit 124 -> FAIL
        out = sh([sys.executable, tool, "watch", "--name", "hang", "--log", log, "--interval", "0.2", "--timeout", "1"], SIM_NOTIFY_WEBHOOK="")
        got = "FAIL" if "FAIL" in out and "exit=124" in out else "SUCCESS"; e_got = "-"; prof = "-"
    else:
        cmd = [sys.executable, tool, "check", "--log", log]
        o = r["opts"]
        if o.startswith("--ignore"): cmd += ["--ignore", o.split(" ", 1)[1]]
        elif o.startswith("--known"): cmd += ["--known", known, "--new-only"]
        elif o.startswith("--profile"): cmd += ["--profile", o.split(" ", 1)[1]]
        line = [l for l in sh(cmd).splitlines() if l.startswith("profile=")][0]
        got = line.split("-> ")[1].strip(); e_got = line.split("errors=")[1].split()[0]; prof = line.split()[0].split("=")[1]
    fl_ok = True
    if r.get("first_err_line"):   # HW2 feedback: completion criterion in numbers, e.g. first error at line 1395
        ex = sh([sys.executable, tool, "triage", "--log", log, "--first", "1", "--context", "0"])
        fl = ex.split("error at line ")[1].split()[0] if "error at line " in ex else "-"
        fl_ok = (fl == r["first_err_line"]); prof += " L" + fl
    nw_ok = True
    if r.get("new_exp") and r["type"] != "hang":   # NEW/known split must match the human count
        nw = line.split("new=")[1].split()[0] if "new=" in line else "-"
        nw_ok = (nw == r["new_exp"]); prof += " N" + nw
    ok = (got == r["expect"]) and (e_got in ("-", r["errors"])) and fl_ok and nw_ok and not (r["type"] == "interrupted_early" and not prof.startswith("dc"))
    bad += 0 if ok else 1
    print(fmt.format(r["type"], r["file"], r["expect"], got, r["errors"], e_got, prof, "OK" if ok else "MISJUDGED"))
print("\nmisjudgements: {} / {} run ({} skipped: log not shipped)".format(bad, run, skipped))
if bad == 0 and skipped_known == 0:
    open(known + ".evalstamp", "w").write(hashlib.sha256(open(known, "rb").read()).hexdigest()[:16] + "\n")
    print("evalstamp written:", os.path.basename(known) + ".evalstamp")
elif bad == 0:
    print("evalstamp NOT written: {} --known row(s) skipped, the known list was not fully re-checked".format(skipped_known))
sys.exit(1 if bad else 0)
