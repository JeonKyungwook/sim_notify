#!/usr/bin/env node
/* Parity test: the browser judge (web/judge.js) must give the same answer as the CLI
 *   python sim_notify.py check --log <log> [--known K] [--new-only] [--profile P]
 *   python sim_notify.py triage --log <log> --first 1 --context 0     (first error line)
 *   python sim_notify.py verify --runs <csv>                          (problem count)
 * for every sample in web/samples/manifest.json (4 option modes each) and for every
 * tests/logs/*.log present locally (lab logs that are not shipped are just absent).
 * It also checks that manifest 'expect' (what the page shows as the expected result) equals the CLI output.
 *
 * Usage (from the repo root):  node web/tests/parity.js [--write-expect]
 *   --write-expect  fill manifest.json 'expect' from the CLI output (run after changing samples)
 * Env: PYTHON=<python executable> (default: python on Windows, python3 elsewhere)
 * Result: printed and written to web/tests/parity_result.txt ; exit 1 on any mismatch. */
"use strict";
const fs = require("fs"), path = require("path"), cp = require("child_process");
const J = require("../judge.js");

const WEB = path.resolve(__dirname, ".."), ROOT = path.resolve(WEB, ".."), SAMPLES = path.join(WEB, "samples");
const TOOL = path.join(ROOT, "sim_notify.py");
const PY = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
const WRITE = process.argv.includes("--write-expect");
const out = [], fails = [];
const log = (s) => { out.push(s); console.log(s); };

function py(args) {
  const r = cp.spawnSync(PY, [TOOL].concat(args), { encoding: "utf8",
    env: Object.assign({}, process.env, { PYTHONIOENCODING: "utf-8", SIM_NOTIFY_WEBHOOK: "", SIM_NOTIFY_KNOWN: "", SIM_NOTIFY_IGNORE: "" }) });
  if (r.error) throw r.error;
  return r.stdout;
}
function pyCheck(file, profile, knownFile, newOnly) {
  const args = ["check", "--log", file, "--profile", profile];
  if (knownFile) args.push("--known", knownFile);
  if (newOnly) args.push("--new-only");
  const txt = py(args);
  const m = /profile=(\S+) done_marker=(yes|no) errors=(\d+)(?:\s+new=(\d+) known=(\d+))? warnings=(\d+) -> (\w+)/.exec(txt);
  if (!m) throw new Error("cannot parse CLI output for " + file + ":\n" + txt);
  const lines = txt.split(/\r?\n/).filter((l) => /^  (NEW  |KNOWN|ERR): /.test(l))
    .map((l) => { const k = l.slice(2, 7).trim(); const rest = l.slice(l.indexOf(": ") + 2);   // CLI v3.1: "NEW  : L664: msg"
      const m2 = /^L(\d+): ([\s\S]*)$/.exec(rest); return (k === "KNOWN" ? "K" : "N") + "|" + (m2 ? "L" + m2[1] + "|" + m2[2] : rest); });
  const un = /UNCLASSIFIED: .* -> (\d+) unclassified/.exec(txt);   // v3.5: summary surplus counted as NEW
  const errLines = lines.length + (un ? +un[1] : 0);
  return { profile: m[1], done: m[2] === "yes", errors: +m[3],
           new: m[4] !== undefined ? +m[4] : errLines, known: m[5] !== undefined ? +m[5] : 0,
           warnings: +m[6], verdict: m[7], lines: lines };
}
function pyFirstLine(file, profile) {
  const t = py(["triage", "--log", file, "--profile", profile, "--first", "1", "--context", "0"]);
  const m = /error at line (\d+)/.exec(t); return m ? +m[1] : null;
}
function jsCheck(text, profile, known, newOnly) {
  const r = J.judge(text, { profile: profile, known: known, newOnly: newOnly });
  return { profile: r.profile, done: r.done, errors: r.errors, new: r.newCount, known: r.knownLines.length,
           warnings: r.warnings, verdict: r.verdict, first: r.firstErrorLine,
           lines: r.matched.map((x) => (x.known ? "K" : "N") + "|L" + x.i + "|" + x.l.slice(0, 160)) };
}
const KEYS = ["profile", "done", "errors", "new", "known", "warnings", "verdict"];
function cmp(label, a, b) {
  const diff = KEYS.filter((k) => a[k] !== b[k]);
  if (JSON.stringify(a.lines) !== JSON.stringify(b.lines)) diff.push("matched-lines");
  return diff;
}

const manifest = JSON.parse(fs.readFileSync(path.join(SAMPLES, "manifest.json"), "utf8"));
const knownFile = path.join(SAMPLES, manifest.known);
const knownText = fs.readFileSync(knownFile, "utf8");
const KP = J.parseKnown(knownText).pats;

log("# sim_notify web parity test  " + new Date().toISOString());
log("# python: " + cp.spawnSync(PY, ["--version"], { encoding: "utf8" }).stdout.trim() + " | node: " + process.version);
log("# JS = web/judge.js  vs  CLI = sim_notify.py check/triage/verify");
log("");

// 0. the page's built-in default known list must be the sample file
const norm = (s) => s.replace(/\r\n/g, "\n").trim();
if (norm(J.DEFAULT_KNOWN) !== norm(knownText)) { fails.push("DEFAULT_KNOWN != samples/known_errors.txt"); log("FAIL  judge.js DEFAULT_KNOWN differs from samples/known_errors.txt"); }
else log("OK    judge.js DEFAULT_KNOWN == samples/known_errors.txt");

const MODES = [["known+new-only", true, true], ["known", true, false], ["no-known+new-only", false, true], ["no-known", false, false]];
function runLog(label, file, profile, withExpect) {
  const text = fs.readFileSync(file, "utf8");
  const res = {};
  const cells = [];
  MODES.forEach(([name, useKnown, newOnly]) => {
    const c = pyCheck(file, profile, useKnown ? knownFile : "", newOnly);
    const j = jsCheck(text, profile, useKnown ? KP : [], newOnly);
    const d = cmp(name, c, j);
    res[name] = c;
    if (d.length) { fails.push(label + " [" + name + "] " + d.join(",")); cells.push(name + ":DIFF(" + d.join(",") + ")"); }
    else cells.push(name + ":" + c.verdict);
  });
  const fl = pyFirstLine(file, profile), jfl = jsCheck(text, profile, [], false).first;
  if (fl !== jfl) { fails.push(label + " first-error-line CLI " + fl + " JS " + jfl); cells.push("L1:DIFF(" + fl + "/" + jfl + ")"); }
  const a = res["known+new-only"];
  log((cells.some((c) => c.includes("DIFF")) ? "FAIL  " : "OK    ") + label.padEnd(30) + " profile=" + a.profile + " done=" + (a.done ? "yes" : "no") +
      " errors=" + a.errors + " new=" + a.new + " known=" + a.known + " warn=" + a.warnings + " first=" + (fl === null ? "-" : fl) + " | " + cells.join(" "));
  return { profile: a.profile, done: a.done, errors: a.errors, new: a.new, known: a.known, warnings: a.warnings,
           verdict_new_only: a.verdict, verdict_all: res["known"].verdict, first_error_line: fl };
}

log("");
log("## 1. web/samples (manifest) x 4 modes");
let changed = false;
manifest.logs.forEach((s) => {
  const exp = runLog("samples/" + s.file, path.join(SAMPLES, s.file), s.profile, true);
  if (WRITE) { s.expect = exp; changed = true; }
  else if (JSON.stringify(s.expect) !== JSON.stringify(exp)) {
    fails.push("manifest expect out of date: " + s.file); log("FAIL  manifest expect != CLI for " + s.file + " (run with --write-expect)");
  }
});

log("");
log("## 2. tests/logs/*.log (whatever is present locally) x 4 modes, profile auto");
const TL = path.join(ROOT, "tests", "logs");
if (fs.existsSync(TL)) fs.readdirSync(TL).filter((f) => f.endsWith(".log")).sort()
  .forEach((f) => runLog("tests/logs/" + f, path.join(TL, f), "auto", false));

log("");
log("## 3. verify --runs (problem count)");
manifest.runs.forEach((s) => {
  const file = path.join(SAMPLES, s.file);
  const t = py(["verify", "--runs", file]);
  const m = /\[verify\] (\d+) rows, (\d+) problem/.exec(t);
  const cli = { rows: +m[1], problems: +m[2] };
  const rows = J.parseCSV(fs.readFileSync(file, "utf8"));
  const js = { rows: rows.length, problems: J.verifyRuns(rows).length };
  const ok = cli.rows === js.rows && cli.problems === js.problems;
  if (!ok) fails.push("verify " + s.file);
  log((ok ? "OK    " : "FAIL  ") + ("samples/" + s.file).padEnd(30) + " CLI rows=" + cli.rows + " problems=" + cli.problems + " | JS rows=" + js.rows + " problems=" + js.problems);
  if (WRITE) { s.expect = cli; changed = true; }
  else if (JSON.stringify(s.expect) !== JSON.stringify(cli)) { fails.push("manifest expect out of date: " + s.file); log("FAIL  manifest expect != CLI for " + s.file); }
});

if (WRITE && changed) {
  fs.writeFileSync(path.join(SAMPLES, "manifest.json"), JSON.stringify(manifest, null, 2) + "\n");
  log("\nmanifest.json 'expect' rewritten from the CLI output");
}
log("");
log("mismatches: " + fails.length + (fails.length ? "\n  - " + fails.join("\n  - ") : ""));
fs.writeFileSync(path.join(__dirname, "parity_result.txt"), out.join("\n") + "\n");
process.exit(fails.length ? 1 : 0);
