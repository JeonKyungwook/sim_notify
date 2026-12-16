#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sim_notify: simulation-finished notifier (stdlib only, Python 3.6+). ASCII-only source. v3.5 (2026-12, package).

  run   : python3 sim_notify.py run   --name npu_sim --log sim.log [--profile vcs] -- make sim
  watch : python3 sim_notify.py watch --name npu_sim --log sim.log [--pid 1234]
  check : python3 sim_notify.py check --log sim.log        (judge only, no sending)
  test  : python3 sim_notify.py test [--channel ntfy|slack|discord]   (send one test message)
  verify: python3 sim_notify.py verify --runs runs.csv      (check run history: required fields, empty values, consistency)
  v2.5  : --known known_errors.txt -> error lines classified NEW / known; --new-only fails only on NEW; --runs runs.csv keeps history
  fix   : missing log -> explicit message + exit 2 (check/triage); missing --known file -> WARNING;
          run mode infers the profile from the command name when the log has no tool banner yet
  v3.0  : --version; Windows-safe console output (non-encodable chars -> '?'), logs/lists/CSV read as UTF-8
  v3.3  : user-test round 2: web-only changes (known-list confirm panel, list warning, feed label). CLI unchanged.
  v3.4  : user-test round 3: web-only (cascade errors cannot be added while the root cause is NEW; multi-add warning). CLI unchanged.
  v3.5  : professor feedback (midterm, HW5): UVM_ERROR/UVM_FATAL summary count != matched UVM error lines -> the difference is
          UNCLASSIFIED (counted as NEW) and SUCCESS is blocked; the done marker is searched in the whole log, not only the
          last 20 lines; verify checks value ranges (status, counts >= 0, exit code, elapsed, timestamp, sent, profile);
          the message and runs.csv carry the tool version and live/replay (--replay); paths are masked before sending
          (--no-mask to keep them, --mask REGEX for more)
  v3.2  : user-test round 1: when SIM_NOTIFY_WEBHOOK is unset, say that nothing was sent and how to set it
          (Linux/macOS export, Windows PowerShell $env:, cmd set). Judging rules unchanged.
  v3.1  : check prints the log line number of each error (L664:); triage header shows total vs shown;
          output piped into head no longer ends in a BrokenPipeError traceback
  triage: python3 sim_notify.py triage --log sim.log [--first 3 --context 5 --mask REGEX --out x.txt]
          (rule-based excerpt of the first errors with line numbers, for the optional AI cause-candidate step)
Webhook URL comes ONLY from env var SIM_NOTIFY_WEBHOOK.
  ntfy   : https://ntfy.sh/<your-topic>       Slack  : https://hooks.slack.com/services/...
  Discord: https://discord.com/api/webhooks/...  channel is auto-detected from URL
  (force with --channel or env SIM_NOTIFY_CHANNEL)
HTTPS certs: system CA bundle is auto-detected; override with SSL_CERT_FILE=<path>;
  SIM_NOTIFY_INSECURE=1 skips verification (last resort).
"""
import argparse, hashlib, io, json, os, re, ssl, subprocess, sys, time, urllib.request, collections

VERSION = "3.5.0"
ENC = dict(encoding="utf-8", errors="replace")   # v3.0: same decoding on every OS (Windows default is cp949); regexes are ASCII

# ---- simulator profiles (v2: per-simulator markers; UVM summary lines and 'no error' are NOT errors) ----
PROFILES = {
    "vcs": {   # Synopsys VCS + UVM
        "detect": r"Chronologic VCS|V C S   S i m u l a t i o n",
        "done":   r"\$finish|--- UVM Report Summary ---|--- SIM DONE ---",
        # exclude summary lines like 'UVM_ERROR :    0'; plain 'Error' only in Error-[ / Error: forms
        "err":    r"UVM_(ERROR|FATAL)(?!\s*:\s*\d)|\bError[-:\[]|^Fatal|Segmentation fault",
        "warn":   r"UVM_WARNING(?!\s*:\s*\d)|\bWarning[-:\[]",
        "summary": r"UVM_ERROR\s*:\s*(\d+)",   # v3.5: UVM_ERROR + UVM_FATAL summary must equal the matched UVM lines
        "fsummary": r"UVM_FATAL\s*:\s*(\d+)",
    },
    "xcelium": {   # Cadence Xcelium (xrun/xmsim) - added in v2.1 (HW3 reuse test)
        "detect": r"^xrun\(|TOOL:\s+xrun|xmsim:|Cadence Design Systems",
        "done":   r"Simulation complete via|\$finish|TOOL:\s+xrun.*Exiting",
        "err":    r"xmsim: \*[EF],|Simulation FAILED|\$finish\(1\)|UVM_(ERROR|FATAL)(?!\s*:\s*\d)",
        "warn":   r"xmsim: \*W,(?!RNQUIE)|UVM_WARNING(?!\s*:\s*\d)",   # RNQUIE = normal completion notice
        "summary": r"UVM_ERROR\s*:\s*(\d+)",
        "fsummary": r"UVM_FATAL\s*:\s*(\d+)",
    },
    "dc": {   # Synopsys Design Compiler (dc_shell) synthesis log - added for run_synthesis
        "detect": r"Design Compiler|DC Ultra|dc_shell",
        "done":   r"^Thank you\.\.\.|dc_shell\S*> *exit",
        "err":    r"^Error:",                      # 'Information: ... error messages' and tcl 'exit 1' echoes are not errors
        "warn":   r"^Warning:",
    },
}
TAIL_N    = 20     # lines kept from the log (v3.5: only for the message; the done marker is searched in every line)
UVM_LINE  = re.compile(r"UVM_(ERROR|FATAL)", re.I)   # matched error lines that the UVM summary counts
SEND_N    = 8      # lines put into the notification (CLAUDE.md rule 3)
MAX_CHARS = 1900   # Discord 2000-char limit
OK_ICON, NG_ICON = "\u2705", "\u274c"   # check mark / cross mark (unicode escapes keep the file ASCII)
BELL_ICON = "\U0001f514"

def safe_stdio():
    """v3.0: a console/pipe whose encoding cannot show the icons (e.g. cp949 on Windows, EUC-KR or C locale on a
    server) used to crash print() with UnicodeEncodeError. Keep the encoding, replace what it cannot show with '?'.
    Python 3.7+: reconfigure(); 3.6: re-wrap the binary buffer."""
    for nm in ("stdout", "stderr"):
        s = getattr(sys, nm)
        enc = getattr(s, "encoding", None) or "ascii"
        try:
            (OK_ICON + NG_ICON + BELL_ICON).encode(enc); continue
        except (UnicodeEncodeError, LookupError):
            pass
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")
        elif hasattr(s, "buffer"):
            s.flush()
            setattr(sys, nm, io.TextIOWrapper(s.buffer, encoding=enc, errors="replace", line_buffering=True))

CMD_HINTS = [(r"^dc_shell", "dc"), (r"^(xrun|xmsim|irun)$", "xcelium"), (r"^(vcs|simv)", "vcs")]

def profile_from_cmd(cmd):
    """10/21 fix: run mode knows the command; used only when the log itself has no tool banner (T3 attempt 1)."""
    if not cmd: return None
    base = os.path.basename(cmd[0])
    for pat, name in CMD_HINTS:
        if re.search(pat, base): return name
    return None

def pick_profile(log_path, name="auto", hint=None):
    if name != "auto": return name, PROFILES[name]
    try: head = open(log_path, **ENC).read(4000)
    except FileNotFoundError: head = ""
    for k, p in PROFILES.items():
        if re.search(p["detect"], head): return k, p
    if hint: return hint, PROFILES[hint]       # 10/21 fix: no banner in the log (e.g. interrupted early) -> command name
    return "vcs", PROFILES["vcs"]

def summarize(log_path, profile="auto", ignore="", hint=None):
    """returns errs, warns, tail, matched_error_lines, profile_name, matched_line_numbers (1-based), info.
    ignore = regex; error lines matching it are not counted (e.g. known-benign DC codes 'PWR-201|UIT-453')
    info (v3.5) = {"done": bool, "done_line": n or None, "summary": n or None, "uvm_lines": n, "unclassified": n,
                   "mismatch": bool, "lines": total line count}
    v3.5 (midterm feedback 1): if the log has a UVM summary, UVM_ERROR + UVM_FATAL there must equal the matched
    UVM_ERROR/UVM_FATAL lines. If not, the summary's surplus is UNCLASSIFIED (counted as an error, reported as NEW)
    and the caller blocks SUCCESS.  v3.5 (feedback 2): the done marker is searched in every line, not only the tail."""
    pname, p = pick_profile(log_path, profile, hint)
    err_pat, warn_pat = re.compile(p["err"], re.I | re.M), re.compile(p["warn"], re.I | re.M)
    done_pat = re.compile(p["done"], re.I | re.M)
    ign_pat = re.compile(ignore) if ignore else None
    sum_pat = re.compile(p["summary"]) if p.get("summary") else None
    fsum_pat = re.compile(p["fsummary"]) if p.get("fsummary") else None
    errs = warns = 0; esum = fsum = None; matched = []; matched_ln = []; done_ln = None; n = 0
    tail = collections.deque(maxlen=TAIL_N)
    try:
        with open(log_path, **ENC) as f:
            for ln, line in enumerate(f, 1):
                n = ln
                if err_pat.search(line) and not (ign_pat and ign_pat.search(line)):
                    errs += 1; matched.append(line.rstrip("\n")); matched_ln.append(ln)
                if warn_pat.search(line): warns += 1
                if done_ln is None and done_pat.search(line.rstrip("\n")): done_ln = ln
                if sum_pat:
                    m = sum_pat.search(line)
                    if m: esum = int(m.group(1))
                if fsum_pat:
                    m = fsum_pat.search(line)
                    if m: fsum = int(m.group(1))
                tail.append(line.rstrip("\n"))
    except FileNotFoundError:
        tail.append("(log file not found)")
    summary = None if esum is None and fsum is None else (esum or 0) + (fsum or 0)
    uvm_lines = sum(1 for m in matched if UVM_LINE.search(m))
    mismatch = summary is not None and summary != uvm_lines
    unclassified = max(0, summary - uvm_lines) if mismatch else 0
    errs += unclassified
    info = {"done": done_ln is not None, "done_line": done_ln, "summary": summary, "uvm_lines": uvm_lines,
            "unclassified": unclassified, "mismatch": mismatch, "lines": n}
    return errs, warns, list(tail), matched, pname, matched_ln, info

def summary_note(info):
    """v3.5: one line explaining a summary/matched mismatch (None when they agree)."""
    if not info["mismatch"]: return None
    return "UNCLASSIFIED: UVM summary says {} error(s) (UVM_ERROR+UVM_FATAL), {} UVM error line(s) matched -> {} unclassified, SUCCESS blocked".format(
        info["summary"], info["uvm_lines"], info["unclassified"])

# v3.5 (HW5 feedback): mask paths BEFORE the message leaves the server. Same rule as the web page (judge.js maskPath):
# account directory only (decision D10: /home/<user>), tool install paths (/opt, /tools) fully.
PATH_MASKS = [(re.compile(r"/home/[^/\s]+"), "/home/<masked>"), (re.compile(r"/(opt|tools)/\S+"), "<masked>")]

def mask_text(text, extra=""):
    for pat, rep in PATH_MASKS: text = pat.sub(rep, text)
    if extra: text = re.sub(extra, "<masked>", text)
    return text

def build_message(name, status, exit_code, elapsed, errs, warns, tail, new=None, known=None, note=None, replay=False,
                  unclassified=0):
    icon = {"SUCCESS": OK_ICON, "FAIL": NG_ICON}.get(status, BELL_ICON)   # DONE -> bell
    line2 = "errors={}  warnings={}".format(errs, warns)
    if new is not None:   # v2.5: classification against the human-approved known list
        line2 = "errors={} (NEW={} known={})  warnings={}".format(errs, len(new) + unclassified, len(known), warns)
    head = "{} **[{}] {}**  exit={}  time={}".format(icon, name, status, exit_code, elapsed)
    if replay: head += "  REPLAY"   # v3.5 (midterm feedback 4): a saved log sent again, not a live run
    body = [head, line2 + "  v" + VERSION]
    if note: body.append(note)
    if new: body += ["NEW errors:"] + ["  " + l[:160] for l in new[:3]] + (["  ... +{} more".format(len(new) - 3)] if len(new) > 3 else [])
    body += ["```"] + [l[:160] for l in tail[-SEND_N:]] + ["```"]   # 160 chars per line
    msg = "\n".join(body)
    if len(msg) > MAX_CHARS:                                   # still too long -> drop the middle
        msg = msg[:120] + "\n...(truncated)...\n" + msg[-(MAX_CHARS - 150):]
    return msg

def detect_channel(webhook, channel="auto"):
    if channel != "auto": return channel
    if "hooks.slack.com" in webhook: return "slack"
    if "discord" in webhook: return "discord"
    return "ntfy"   # ntfy or unknown URL -> plain-text POST

def build_request(text, webhook, channel, status):
    """per-channel payload: slack/discord = JSON, ntfy = plain text + headers"""
    if channel == "slack":
        body = text.replace("**", "*")                          # Slack bold is *...*
        payload, headers = json.dumps({"text": body}).encode("utf-8"), {"Content-Type": "application/json"}
    elif channel == "discord":
        payload, headers = json.dumps({"content": text}).encode("utf-8"), {"Content-Type": "application/json"}
    else:  # ntfy: first line -> title, rest -> body
        title, _, body = text.replace("**", "").partition("\n")
        body = "\n".join(l for l in body.splitlines() if l.strip() != "```")   # plain text: drop code fences
        payload = body.encode("utf-8")
        headers = {"Content-Type": "text/plain; charset=utf-8",
                   "Title": title.encode("ascii", "ignore").decode().strip(),   # HTTP header must be ASCII
                   "Priority": "high" if status == "FAIL" else "default",
                   "Tags": {"FAIL": "x", "SUCCESS": "white_check_mark"}.get(status, "bell")}
    return urllib.request.Request(webhook, data=payload, headers=headers)

CA_CANDIDATES = [   # vendor pythons (e.g. Calibre's) often ship without a CA bundle -> try system ones
    os.environ.get("SSL_CERT_FILE", ""), "/etc/pki/tls/certs/ca-bundle.crt", "/etc/ssl/certs/ca-certificates.crt",
    "/etc/ssl/ca-bundle.pem", "/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem", "/etc/ssl/cert.pem"]

def ssl_context():
    """default context; if it has no CA certs, load the first system bundle that exists.
    SIM_NOTIFY_INSECURE=1 disables verification (last resort)."""
    if os.environ.get("SIM_NOTIFY_INSECURE") == "1":
        ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE; return ctx
    ctx = ssl.create_default_context()
    if ctx.cert_store_stats().get("x509_ca", 0) == 0:
        for path in CA_CANDIDATES:
            if path and os.path.isfile(path):
                try: ctx.load_verify_locations(path); print("[sim_notify] using CA bundle", path); break
                except Exception: pass
    return ctx

WEBHOOK_HINT = "\n".join([
    "[sim_notify]   (no phone/web alert was sent. To send one, set it in THIS terminal, then rerun:",
    "[sim_notify]    Linux/macOS : export SIM_NOTIFY_WEBHOOK=https://ntfy.sh/<topic>",
    "[sim_notify]    PowerShell  : $env:SIM_NOTIFY_WEBHOOK=\"https://ntfy.sh/<topic>\"",
    "[sim_notify]    cmd.exe     : set SIM_NOTIFY_WEBHOOK=https://ntfy.sh/<topic>",
    "[sim_notify]    The topic typed into the web page is for receiving only.)"])

def send(text, webhook, retries=3, channel="auto", status="FAIL"):
    if not webhook:
        print("[sim_notify] SIM_NOTIFY_WEBHOOK not set -> printing only")
        print(WEBHOOK_HINT)   # v3.2 (user test U3/T6): say that nothing was sent and how to set it
        print(text); return True   # print-only is not a failure
    ch = detect_channel(webhook, channel)
    req = build_request(text, webhook, ch, status)
    ctx = ssl_context() if webhook.startswith("https") else None
    for i in range(1, retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=10, context=ctx) as r:
                print("[sim_notify] sent via {} (HTTP {})".format(ch, r.status)); return True
        except Exception as e:
            print("[sim_notify] send failed via {} ({}/{}): {}".format(ch, i, retries, e)); time.sleep(2 * i)
    with open("pending_notify.json", "w") as f:
        json.dump({"channel": ch, "text": text, "ts": time.time()}, f, ensure_ascii=True, indent=1)
    print("[sim_notify] gave up -> pending_notify.json"); return False

# ---- v2.5 (HW4): known/new error classification + run history --------------------
def load_known(path):
    """known_errors.txt: one regex per line, '#' comments (inline too). Human-approved list of errors that
    are understood and tolerated: still counted, but reported as 'known' instead of 'NEW'."""
    pats = []
    if path and not os.path.isfile(path):   # 10/21 fix: a typo in --known used to turn every error into NEW silently
        print("[sim_notify] WARNING: known list not found: {} -> every error is reported as NEW".format(path))
    if path and os.path.isfile(path):
        for line in open(path, **ENC):
            line = line.split("#", 1)[0].strip()
            if line:
                try: pats.append(re.compile(line, re.I))
                except re.error: print("[sim_notify] bad regex in", path, ":", line)
    return pats

def known_stamp_path(known_file): return known_file + ".evalstamp"

def known_digest(known_file):
    try: return hashlib.sha256(open(known_file, "rb").read()).hexdigest()[:16]
    except OSError: return ""

def check_known_stamp(known_file):
    """HW4 feedback made structural (v2.6): if known_errors.txt changed since tests/eval.py last passed,
    warn loudly. eval.py writes <known>.evalstamp on a 0-misjudgement run. No stamp -> no check (server copy)."""
    if not known_file or not os.path.isfile(known_stamp_path(known_file)): return True
    stamped = open(known_stamp_path(known_file)).read().strip()
    if stamped != known_digest(known_file):
        print("[sim_notify] WARNING: {} changed since the last fixed-set eval -> run tests/eval.py before trusting NEW/known".format(known_file))
        return False
    return True

def classify(matched, known_pats):
    new, known = [], []
    for m in matched:
        (known if any(p.search(m) for p in known_pats) else new).append(m)
    return new, known

RUNS_FIELDS = ["timestamp", "name", "profile", "status", "exit_code", "elapsed", "errors", "new_errors", "known_errors", "warnings", "log", "sent"]
RUNS_EXTRA = ["version", "source"]   # v3.5: which sim_notify wrote the row, live run or replay of a saved log (optional columns)
STATUS_OK, SENT_OK, SOURCE_OK = ("SUCCESS", "FAIL", "DONE", "INTERRUPTED"), ("yes", "no", "print", "failed"), ("live", "replay")

def append_run(csv_path, row):
    """append one row to the run-history CSV (header written once). v3.5: an existing file keeps its own header
    (pre-3.5 files have no version/source columns), so old histories are never misaligned."""
    import csv
    new_file = not os.path.isfile(csv_path) or os.path.getsize(csv_path) == 0
    fields = RUNS_FIELDS + RUNS_EXTRA
    if not new_file:
        with open(csv_path, newline="", **ENC) as f:
            fields = next(csv.reader(f), fields) or fields
    row = dict(row, version=VERSION, source=row.get("source", "live"))
    with open(csv_path, "a", newline="", **ENC) as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if new_file: w.writeheader()
        w.writerow({k: row.get(k, "") for k in fields})

INT_RE, ELAPSED_RE, TS_RE = re.compile(r"^-?\d+$"), re.compile(r"^\d{2,}:[0-5]\d:[0-5]\d$"), re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")

def runs_problems(rows):
    """v3.5 (midterm feedback 3): every row is checked for required fields, value ranges and consistency.
    Each problem names the CSV line, the field and the bad value."""
    problems = []
    for i, r in enumerate(rows, 2):   # line 2 = first data row
        P = lambda msg: problems.append("line {} ({}): {}".format(i, r.get("name") or "?", msg))
        missing = [k for k in RUNS_FIELDS if k not in r or r[k] in ("", None)]
        if missing: P("empty/missing {}".format(missing))
        st = r.get("status") or ""
        if st and st not in STATUS_OK: P("status={!r} not one of {}".format(st, "/".join(STATUS_OK)))
        if r.get("profile") and r["profile"] not in list(PROFILES) + ["-"]: P("profile={!r} unknown".format(r["profile"]))
        if r.get("sent") and r["sent"] not in SENT_OK: P("sent={!r} not one of {}".format(r["sent"], "/".join(SENT_OK)))
        if r.get("source") and r["source"] not in SOURCE_OK: P("source={!r} not one of live/replay".format(r["source"]))
        if r.get("elapsed") and not ELAPSED_RE.match(r["elapsed"]): P("elapsed={!r} not HH:MM:SS".format(r["elapsed"]))
        if r.get("timestamp") and not TS_RE.match(r["timestamp"]): P("timestamp={!r} not YYYY-MM-DD HH:MM:SS".format(r["timestamp"]))
        if r.get("exit_code") and not INT_RE.match(r["exit_code"]): P("exit_code={!r} not an integer".format(r["exit_code"]))
        cnt = {}
        for k in ("errors", "new_errors", "known_errors", "warnings"):
            v = r.get(k) or ""
            if not v: continue
            if not INT_RE.match(v): P("{}={!r} not an integer".format(k, v)); continue
            cnt[k] = int(v)
            if cnt[k] < 0: P("{}={} is negative".format(k, v))
        if len([k for k in ("errors", "new_errors", "known_errors") if k in cnt]) < 3: continue
        e, n, k = cnt["errors"], cnt["new_errors"], cnt["known_errors"]
        if n + k != e: P("new+known ({}+{}) != errors ({})".format(n, k, e))
        if st == "SUCCESS" and r.get("exit_code") != "0": P("SUCCESS with exit={}".format(r.get("exit_code")))
        if st == "SUCCESS" and n != 0: P("SUCCESS with NEW errors={}".format(n))
        if st == "FAIL" and e == 0 and r.get("exit_code") == "0": P("FAIL but errors=0 and exit=0")
        if st == "INTERRUPTED" and r.get("sent") != "no": P("INTERRUPTED but sent={}".format(r.get("sent")))
    return problems

def cmd_verify(a):
    """result check for the run history: required fields present, no empty values, value ranges, counts and status
    consistent. exit 0 = all rows pass, 1 = problems found (printed)."""
    import csv
    if not os.path.isfile(a.runs): print("[verify] no run history:", a.runs); return 1
    rows = list(csv.DictReader(open(a.runs, newline="", **ENC)))
    problems = runs_problems(rows)
    print("[verify] {} rows, {} problem(s)".format(len(rows), len(problems)))
    for p in problems: print("  -", p)
    return 1 if problems else 0

def fmt(sec):
    m, s = divmod(int(sec), 60); h, m = divmod(m, 60)
    return "{:02d}:{:02d}:{:02d}".format(h, m, s)

def finish(name, exit_code, t0, log, webhook, profile="auto", channel="auto", ignore="", plain=False,
           known_file="", runs_csv="", new_only=False, hint=None, replay=False, mask=True, mask_extra=""):
    if known_file: check_known_stamp(known_file)
    errs, warns, tail, matched, pname, _, info = summarize(log, profile, ignore, hint)
    new, known = classify(matched, load_known(known_file)) if known_file else (matched, [])
    n_new = len(new) + info["unclassified"]   # v3.5: unclassified summary errors count as NEW
    if plain:
        status = "DONE"
    elif info["mismatch"]:   # v3.5: summary and matched lines disagree -> never SUCCESS
        status = "FAIL"
    elif new_only:   # v2.5 rule: FAIL only on NEW errors or non-zero exit; known-only errors -> SUCCESS
        status = "SUCCESS" if (exit_code == 0 and n_new == 0) else "FAIL"
    else:
        status = "SUCCESS" if (exit_code == 0 and errs == 0) else "FAIL"
    elapsed = fmt(time.time() - t0)
    msg = build_message("{}/{}".format(name, pname), status, exit_code, elapsed, errs, warns, tail,
                        new if known_file else None, known, note=summary_note(info), replay=replay,
                        unclassified=info["unclassified"])
    if mask: msg = mask_text(msg, mask_extra)   # v3.5: before it leaves the server
    ok = send(msg, webhook, channel=channel, status=status)
    if runs_csv:
        append_run(runs_csv, {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "name": name, "profile": pname,
                              "status": status, "exit_code": exit_code, "elapsed": elapsed, "errors": errs,
                              "new_errors": n_new, "known_errors": len(known), "warnings": warns,
                              "log": os.path.abspath(log), "sent": "yes" if ok and webhook else ("print" if ok else "failed"),
                              "source": "replay" if replay else "live"})
    return 0 if ok else 2

def cmd_check(a):
    """judge only, nothing is sent (used by the skill's verification step)"""
    if not os.path.isfile(a.log):   # 10/21 fix: used to print 'errors=0 -> FAIL' as if the log had been judged
        print("[sim_notify] log not found: {} -> not judged".format(a.log)); return 2
    errs, warns, tail, matched, pname, matched_ln, info = summarize(a.log, a.profile, a.ignore)
    done = info["done"]   # v3.5: searched in every line (post-processing output after the marker no longer hides it)
    if a.known: check_known_stamp(a.known)
    new, known = classify(matched, load_known(a.known)) if a.known else (matched, [])
    n_new = len(new) + info["unclassified"]
    if info["mismatch"]: verdict = "FAIL"   # v3.5: summary count != matched UVM lines -> never SUCCESS
    else: verdict = ("SUCCESS" if n_new == 0 and done else "FAIL") if a.new_only else ("SUCCESS" if errs == 0 and done else "FAIL")
    extra = "  new={} known={}".format(n_new, len(known)) if a.known else ""
    print("profile={} done_marker={} errors={}{} warnings={} -> {}".format(pname, "yes" if done else "no", errs, extra, warns, verdict))
    for ln, m in zip(matched_ln, matched):   # v3.1: log line number, same "L<n>:" as the web page
        print("  {}: L{}: {}".format(("KNOWN" if m in known else "NEW  ") if a.known else "ERR", ln, m[:160]))
    note = summary_note(info)
    if note: print("  " + note)
    if done and info["lines"] - info["done_line"] >= TAIL_N:
        print("  note: done marker at L{}, {} line(s) of output after it".format(info["done_line"], info["lines"] - info["done_line"]))
    return 0

def cmd_triage(a):
    """Rule-based excerpt for the (optional) AI cause-candidate step: first --first error lines, each with
    +/- --context lines and 1-based line numbers. Nothing is sent anywhere. --mask REGEX replaces matches
    with <masked> (human decides whether RTL signal/path names may leave the server)."""
    if not os.path.isfile(a.log):   # 10/21 fix: used to crash with a traceback
        print("[sim_notify] log not found: {} -> no excerpt".format(a.log)); return 2
    pname, p = pick_profile(a.log, a.profile)
    err_pat = re.compile(p["err"], re.I | re.M); ign = re.compile(a.ignore) if a.ignore else None
    mask = re.compile(a.mask) if a.mask else None
    lines = open(a.log, **ENC).read().splitlines()
    all_hits = [i for i, l in enumerate(lines) if err_pat.search(l) and not (ign and ign.search(l))]
    hits = all_hits[:a.first]
    out = ["# triage excerpt: {} profile={} errors={}, showing first {} (context +/-{})".format(   # v3.1: total vs shown
        os.path.basename(a.log), pname, len(all_hits), len(hits), a.context)]
    for h in hits:
        out.append("--- error at line {} ---".format(h + 1))
        for i in range(max(0, h - a.context), min(len(lines), h + a.context + 1)):
            txt = lines[i][:200]
            if mask: txt = mask.sub("<masked>", txt)
            out.append("{:>6}{} {}".format(i + 1, ">>" if i == h else "  ", txt))
    text = "\n".join(out); print(text)
    if a.out: open(a.out, "w", **ENC).write(text + "\n"); print("[sim_notify] excerpt written to", a.out)
    return 0

def cmd_run(a, webhook):
    """Run the command, tee its output to the log byte-by-byte (prompts without newline stay visible),
    and by default give it stdin=/dev/null so interactive tools (dc_shell, vivado...) exit at the end
    of their script instead of waiting at a prompt (--interactive keeps the terminal as stdin)."""
    t0 = time.time()
    stdin = None if a.interactive else subprocess.DEVNULL
    out = getattr(sys.stdout, "buffer", sys.stdout)
    sys.stdout.flush()
    with open(a.log, "wb") as lf:                              # new log file; command output is tee'd as-is
        try:
            p = subprocess.Popen(a.cmd, stdin=stdin, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        except OSError as e:   # v3.0: command not found / not executable used to end in a traceback, no alert
            msg = "[sim_notify] could not start command {}: {}\n".format(a.cmd[0], e)
            print(msg, end=""); sys.stdout.flush(); lf.write(msg.encode("utf-8", "replace"))
            p = None
        while p is not None:
            chunk = p.stdout.read1(4096) if hasattr(p.stdout, "read1") else p.stdout.read(1)
            if not chunk: break
            out.write(chunk); out.flush(); lf.write(chunk); lf.flush()
        if p is not None: p.wait()
    rc = p.returncode if p is not None else 127   # 127 = command not found (shell convention) -> FAIL
    return finish(a.name, rc, t0, a.log, webhook, a.profile, a.channel, a.ignore, a.plain, a.known, a.runs, a.new_only,
                  hint=profile_from_cmd(a.cmd), **send_opts(a))

def send_opts(a):
    return dict(replay=a.replay, mask=not a.no_mask, mask_extra=a.mask)

def pid_alive(pid):
    try: os.kill(pid, 0); return True
    except OSError: return False

def cmd_watch(a, webhook):
    t0 = time.time(); seen = 0
    while True:
        try:
            with open(a.log, **ENC) as f:
                f.seek(seen); chunk = f.read(); seen = f.tell()
        except FileNotFoundError:
            chunk = ""
        pname, prof = pick_profile(a.log, a.profile)
        if re.search(prof["done"], chunk, re.I | re.M):
            return finish(a.name, 0, t0, a.log, webhook, a.profile, a.channel, a.ignore, a.plain, a.known, a.runs, a.new_only, **send_opts(a))   # exit code unknown -> log errors are the only fail signal
        if a.pid and not pid_alive(a.pid):
            return finish(a.name, 1, t0, a.log, webhook, a.profile, a.channel, a.ignore, a.plain, a.known, a.runs, a.new_only, **send_opts(a))   # died without done marker -> abnormal
        if time.time() - t0 > a.timeout:
            return finish(a.name, 124, t0, a.log, webhook, a.profile, a.channel, a.ignore, a.plain, a.known, a.runs, a.new_only, **send_opts(a)) # timeout
        time.sleep(a.interval)

def main():
    channels = ["auto", "ntfy", "slack", "discord"]
    profiles = ["auto"] + list(PROFILES)
    safe_stdio()
    ap = argparse.ArgumentParser(description="sim_notify " + VERSION + ": judge EDA logs and send one finish notification")
    ap.add_argument("--version", action="version", version="sim_notify " + VERSION)
    sub = ap.add_subparsers(dest="mode")   # py3.6: no required= kwarg
    r = sub.add_parser("run");   r.add_argument("--name", default="sim"); r.add_argument("--log", default="sim.log")
    r.add_argument("--profile", default="auto", choices=profiles)
    r.add_argument("--interactive", action="store_true", help="keep the terminal as the command's stdin (default: /dev/null so batch tools exit at end of script)")
    r.add_argument("cmd", nargs=argparse.REMAINDER)
    w = sub.add_parser("watch"); w.add_argument("--name", default="sim"); w.add_argument("--log", required=True)
    w.add_argument("--pid", type=int); w.add_argument("--interval", type=float, default=5)
    w.add_argument("--timeout", type=float, default=24 * 3600); w.add_argument("--profile", default="auto", choices=profiles)
    c = sub.add_parser("check"); c.add_argument("--log", required=True); c.add_argument("--profile", default="auto", choices=profiles)
    t = sub.add_parser("test")
    g = sub.add_parser("triage"); g.add_argument("--log", required=True); g.add_argument("--profile", default="auto", choices=profiles)
    g.add_argument("--first", type=int, default=3, help="how many error lines to excerpt (default 3)")
    g.add_argument("--context", type=int, default=5, help="lines before/after each error (default 5)")
    g.add_argument("--mask", default="", help="regex to mask (e.g. signal/path names) before the excerpt leaves the server")
    g.add_argument("--out", default="", help="write the excerpt to this file")
    for sp in (r, w, c):
        sp.add_argument("--known", default=os.environ.get("SIM_NOTIFY_KNOWN", ""),
                        help="known_errors.txt (one regex per line, human-approved): matching errors are 'known', others 'NEW'")
        sp.add_argument("--new-only", action="store_true", help="judge FAIL only on NEW errors (known-only errors -> SUCCESS)")
    for sp in (r, w):
        sp.add_argument("--runs", default=os.environ.get("SIM_NOTIFY_RUNS", ""), help="append one row per run to this CSV (run history)")
    v = sub.add_parser("verify"); v.add_argument("--runs", required=True, help="run-history CSV to check")
    for sp in (r, w, c, g):
        sp.add_argument("--ignore", default=os.environ.get("SIM_NOTIFY_IGNORE", ""),
                        help="regex; matching error lines are not counted (env SIM_NOTIFY_IGNORE), e.g. 'PWR-201|UIT-453'")
    for sp in (r, w):
        sp.add_argument("--plain", action="store_true", help="just say DONE when the command ends; no SUCCESS/FAIL judgement")
        sp.add_argument("--replay", action="store_true", help="v3.5: this is a saved log sent again (marked REPLAY in the message, source=replay in runs.csv)")
        sp.add_argument("--no-mask", action="store_true", help="v3.5: do not mask /home/<user> and /opt,/tools paths in the message")
        sp.add_argument("--mask", default=os.environ.get("SIM_NOTIFY_MASK", ""), help="v3.5: extra regex masked in the message before sending")
    for sp in (r, w, t):
        sp.add_argument("--channel", default=os.environ.get("SIM_NOTIFY_CHANNEL", "auto"), choices=channels,
                        help="notification channel; auto = detect from webhook URL (env SIM_NOTIFY_CHANNEL also works)")
    a = ap.parse_args()
    if not a.mode: ap.print_help(); sys.exit(1)
    webhook = os.environ.get("SIM_NOTIFY_WEBHOOK", "")
    if a.mode == "test":   # one test message to verify the setup
        text = OK_ICON + " **[sim_notify/test] SUCCESS**  exit=0  time=00:00:00\nerrors=0  warnings=0\n(setup test message)"
        sys.exit(0 if send(text, webhook, channel=a.channel, status="SUCCESS") else 2)
    if a.mode == "check": sys.exit(cmd_check(a))
    if a.mode == "verify": sys.exit(cmd_verify(a))
    if a.mode == "triage": sys.exit(cmd_triage(a))
    t0 = time.time()
    try:
        if a.mode == "run":
            if a.cmd and a.cmd[0] == "--": a.cmd = a.cmd[1:]
            if not a.cmd: ap.error("run mode needs '-- <command>'")
            sys.exit(cmd_run(a, webhook))
        sys.exit(cmd_watch(a, webhook))
    except KeyboardInterrupt:   # v2.6: user pressed Ctrl+C -> no notification (decision D7), but keep a history row
        print("\n[sim_notify] interrupted by user (Ctrl+C) -> no notification sent")
        if a.runs:
            append_run(a.runs, {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "name": a.name, "profile": "-",
                                "status": "INTERRUPTED", "exit_code": 130, "elapsed": fmt(time.time() - t0), "errors": 0,
                                "new_errors": 0, "known_errors": 0, "warnings": 0, "log": os.path.abspath(a.log), "sent": "no",
                                "source": "replay" if getattr(a, "replay", False) else "live"})
        sys.exit(130)

def _stdout_to_devnull():
    try:
        devnull = os.open(os.devnull, os.O_WRONLY); os.dup2(devnull, sys.stdout.fileno())
    except (OSError, ValueError, AttributeError):
        pass

def main_quiet_pipe():
    """v3.1: `sim_notify.py check ... | head -2` used to end in a BrokenPipeError traceback once head closed the
    pipe (Windows: OSError EINVAL on the next flush). Exit quietly instead: point stdout at devnull so the
    pending output and the interpreter's final flush go nowhere."""
    try:
        main()
    except BrokenPipeError:
        _stdout_to_devnull(); sys.exit(1)
    finally:
        try:
            sys.stdout.flush()
        except OSError:   # reader went away after main() finished (EPIPE, or EINVAL on Windows)
            _stdout_to_devnull()

if __name__ == "__main__":
    main_quiet_pipe()
