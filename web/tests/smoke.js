#!/usr/bin/env node
/* Browser smoke test for web/index.html: serves web/ with `python -m http.server`, starts headless Chrome/Edge,
 * clicks through the main flows over the DevTools protocol (no npm packages; Node >= 22 for global WebSocket),
 * asserts DOM results and saves screenshots to web/tests/screens/.
 * Usage (repo root):  node web/tests/smoke.js      Env: CHROME=<path to chrome/msedge>, PYTHON=<python>
 * Result: printed and written to web/tests/smoke_result.txt ; exit 1 on any failed check.
 * Does NOT contact ntfy: the live tab is only checked for its empty-topic message. */
"use strict";
const fs = require("fs"), path = require("path"), cp = require("child_process"), os = require("os");
const WEB = path.resolve(__dirname, ".."), ROOT = path.resolve(WEB, ".."), SHOTS = path.join(__dirname, "screens");
const PORT = 8765, DBG = 9333, BASE = `http://127.0.0.1:${PORT}/`;
const PY = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
const CHROME = process.env.CHROME || [
  "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  "/usr/bin/google-chrome", "/usr/bin/chromium", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"].find((p) => fs.existsSync(p));
const out = [], fails = [];
const log = (s) => { out.push(s); console.log(s); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function check(name, ok, detail) { (ok ? null : fails.push(name)); log((ok ? "PASS  " : "FAIL  ") + name + (detail ? "  — " + detail : "")); }

async function main() {
  fs.mkdirSync(SHOTS, { recursive: true });
  const srv = cp.spawn(PY, ["-m", "http.server", String(PORT), "--bind", "127.0.0.1"], { cwd: WEB, stdio: "ignore" });
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), "simnotify-smoke-"));
  const chrome = cp.spawn(CHROME, ["--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
    `--remote-debugging-port=${DBG}`, `--user-data-dir=${prof}`, "--window-size=1280,900", "about:blank"], { stdio: "ignore" });
  let ws;
  try {
    let tabs;
    for (let i = 0; i < 50; i++) { try { tabs = await (await fetch(`http://127.0.0.1:${DBG}/json`)).json(); if (tabs.find((t) => t.type === "page")) break; } catch (e) {} await sleep(200); }
    for (let i = 0; i < 50; i++) { try { if ((await fetch(BASE)).ok) break; } catch (e) {} await sleep(200); }
    const page = tabs.find((t) => t.type === "page");
    ws = new WebSocket(page.webSocketDebuggerUrl);
    await new Promise((r) => ws.addEventListener("open", r));
    let id = 0; const pend = new Map(); const errors = [];
    ws.addEventListener("message", (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); }
      if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception ? m.params.exceptionDetails.exception.description : m.params.exceptionDetails.text);
      if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") errors.push(m.params.args.map((a) => a.value || a.description).join(" "));
      if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && !/favicon/.test(m.params.entry.url || "")) errors.push(m.params.entry.text + " " + (m.params.entry.url || ""));
    });
    const send = (method, params = {}) => new Promise((res, rej) => { const i = ++id; pend.set(i, (m) => m.error ? rej(new Error(method + ": " + m.error.message)) : res(m.result)); ws.send(JSON.stringify({ id: i, method, params })); });
    const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(expr + " -> " + r.exceptionDetails.text + " " + (r.exceptionDetails.exception || {}).description); return r.result.value; };
    const waitFor = async (expr, ms = 5000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (await ev(expr)) return true; await sleep(100); } return false; };
    const shot = async (name, full = true) => {
      const r = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: full });
      fs.writeFileSync(path.join(SHOTS, name), Buffer.from(r.data, "base64")); log("      screenshot web/tests/screens/" + name);
    };
    const desktop = () => send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
    const mobile = () => send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
    await send("Page.enable"); await send("Runtime.enable"); await send("Log.enable"); await send("DOM.enable");
    await desktop();
    const nav = async (hash) => { await send("Page.navigate", { url: BASE + hash }); await waitFor("document.readyState==='complete' && !!window.SimJudge"); await sleep(300); };
    const visible = (sel) => `(()=>{const e=document.querySelector(${JSON.stringify(sel)}); return !!e && !e.hidden && e.offsetParent!==null;})()`;
    const text = (sel) => ev(`(document.querySelector(${JSON.stringify(sel)})||{}).textContent||""`);

    log("# sim_notify web smoke test  " + new Date().toISOString() + "  browser: " + path.basename(CHROME));
    // 1. first screen
    await nav("");
    check("1 start tab shown by default", await ev(visible("#tab-start")));
    check("1 hero has the two entry buttons", await ev(`!!document.getElementById('heroTry') && !!document.querySelector('#tab-start a[href="#download"]')`));
    check("1 v3.2 F01: first screen says no synthesis needed and shows 3 numbered steps", await ev(`(()=>{const h=document.querySelector('#tab-start .hero'); return h.textContent.includes('직접 돌릴 필요 없습니다') && h.querySelectorAll('.startsteps li').length===3;})()`));
    check("1 v3.2 F01: long explanations folded into <details> (closed)", await ev(`(()=>{const d=document.querySelector('#tab-start details.more'); return !!d && !d.open;})()`));
    await shot("01_start_desktop.png");
    // 2. hero button -> sample xcelium_fail.log (same log as user-test task T2, friction V07), compare all match
    await ev(`document.getElementById('heroTry').click()`);
    check("2 [예시로 바로 써보기] opens try tab and judges xcelium_fail.log (V07)", await waitFor(visible("#resultCard") + ` && document.getElementById('resultTitle').textContent.includes('xcelium_fail.log')`));
    check("2 sample shows the download-sample button", await ev(visible("#dlSample")));
    check("2 xcelium card text states the 5 counted lines (V08)", await ev(`(()=>{const t=document.getElementById('compare').textContent; return t.includes('5개') && t.includes('*E 2줄') && t.includes('$finish(1) 2줄');})()`));
    // V05 filter + per-code summary
    check("2 code summary lists *E,ASRTST and $finish(1) x2 (V05)", await ev(`(()=>{const t=document.getElementById('codeSummary').textContent; return t.includes('*E,ASRTST ×1') && t.includes('$finish(1) ×2');})()`));
    await ev(`document.querySelector('.filters button[data-f="known"]').click()`);
    check("2 filter KNOWN만 hides NEW lines (V05)", (await text("#matched")).includes("이 필터에 맞는 줄 없음") && (await text("#filterInfo")).startsWith("0 / 5"));
    await ev(`document.querySelector('.filters button[data-f="all"]').click()`);
    await ev(`document.querySelector('#codeSummary button[data-code="$finish(1)"]').click()`);
    check("2 clicking a code chip shows only that code (V05)", (await text("#filterInfo")).startsWith("2 / 5"));
    await ev(`document.querySelector('#codeSummary button[data-code="$finish(1)"]').click()`);
    check("2 clicking the chip again shows all lines", (await text("#filterInfo")).startsWith("5 / 5"));
    check("2 verdict FAIL", (await text(".verdict-big")) === "FAIL");
    check("2 v3.2 F02: own-log upload box is above the example cards", await ev(`document.getElementById('logDrop').getBoundingClientRect().top < document.getElementById('samples').getBoundingClientRect().top`));
    check("2 v3.2 F03: why line says NEW 5 lines caused FAIL", (await text("#judge .why")).includes("NEW 5줄") && (await text("#judge .why")).includes("때문에 FAIL"));
    check("2 v3.2 F08: result says the default known list was used", (await text("#knownInfo")).includes("기본 목록"));
    check("2 expected vs actual all ✔", await ev(`document.querySelectorAll('.cmp td.ok').length===8 && !document.querySelector('.cmp td.no')`));
    await shot("02_try_xcelium_desktop.png");
    // 3. every sample matches its expected result, with --new-only on and off
    const ids = await ev(`[...document.querySelectorAll('.sample')].map(b=>b.dataset.id)`);
    check("3 sample cards rendered", ids.length === 10, ids.length + " cards");
    for (const no of [true, false]) {
      await ev(`(()=>{const c=document.getElementById('newOnly'); if(c.checked!==${no}){c.checked=${no}; c.dispatchEvent(new Event('change'));}})()`);
      for (const sid of ids) {
        await ev(`document.querySelector('.sample[data-id="${sid}"]').click()`);
        await waitFor(`document.getElementById('resultTitle').textContent.includes(${JSON.stringify(sid)})`);
        await sleep(80);
        const r = await ev(`({ok:document.querySelectorAll('.cmp td.ok').length, no:document.querySelectorAll('.cmp td.no').length, v:document.querySelector('.verdict-big').textContent})`);
        check(`3 sample ${sid} (new-only=${no}) matches CLI expect`, r.ok === 8 && r.no === 0, "verdict " + r.v);
      }
    }
    await ev(`(()=>{const c=document.getElementById('newOnly'); c.checked=true; c.dispatchEvent(new Event('change'));})()`);
    await ev(`document.querySelector('.sample[data-id="dc_synth_new_error"]').click()`); await sleep(200);
    await shot("03_try_dc_new_error_desktop.png");
    // 4. known_errors edit changes the result and the page says why
    await nav("#known");
    await ev(`(()=>{const k=document.getElementById('known'); k.value=k.value.replace(/^PWR-201.*$/m,''); k.dispatchEvent(new Event('input'));})()`);
    check("4 editing known list shows 'changed' warning", (await text("#knownWarn")).includes("변경됨"));
    await nav("#try/dc_synth_known_only");
    await waitFor(`document.getElementById('resultTitle').textContent.includes('dc_synth_known_only')`);
    check("4 removing PWR-201 makes dc_synth_known_only FAIL (NEW 1)", (await text(".verdict-big")) === "FAIL" && await ev(`document.querySelector('.cmp').textContent.includes('known')`));
    check("4 mismatch note names the changed setting", (await text("#compare")).includes("known_errors 목록"));
    await shot("04_known_edited_mismatch.png");
    await nav("#known"); await ev(`document.getElementById('resetKnown').click()`);
    await nav("#try/dc_synth_known_only"); await sleep(300);
    check("4 [기본값으로] restores SUCCESS", (await text(".verdict-big")) === "SUCCESS");
    // 5. own file upload (DOM.setFileInputFiles on the hidden input, same path as click-to-select)
    const doc = await send("DOM.getDocument"); const q = await send("DOM.querySelector", { nodeId: doc.root.nodeId, selector: "#logFile" });
    await send("DOM.setFileInputFiles", { nodeId: q.nodeId, files: [path.join(ROOT, "tests", "logs", "xcelium_fail.log")] });
    check("5 own log file is judged in the browser", await waitFor(`document.getElementById('resultTitle').textContent.includes('내 파일')`) && (await text(".verdict-big")) === "FAIL");
    check("5 own file: profile auto-detected as xcelium", (await text("#judge")).includes("xcelium"));
    check("5 own file: '이 예시 로그 내려받기' is hidden (V11)", !(await ev(visible("#dlSample"))));
    await shot("05b_own_file_desktop.png");
    // 5b. known_errors from a .txt file (V04): replaces the list, re-judges
    const ktxt = path.join(os.tmpdir(), "simnotify_known_start.txt");
    fs.writeFileSync(ktxt, "# start list\nUIT-453\n");
    await nav("#runs"); await nav("#try/dc_synth_known_only"); await waitFor(`document.getElementById('resultTitle').textContent.includes('dc_synth_known_only')`);
    await nav("#known");
    check("5b known tab has a [파일에서 불러오기(.txt)] control above the editor", await ev(`(()=>{const b=document.getElementById('knownFileBtn'), k=document.getElementById('known'); return !!b && b.getBoundingClientRect().bottom <= k.getBoundingClientRect().top;})()`));
    { const d = await send("DOM.getDocument"); const k = await send("DOM.querySelector", { nodeId: d.root.nodeId, selector: "#knownFile" });
      await send("DOM.setFileInputFiles", { nodeId: k.nodeId, files: [ktxt] }); }
    check("5b file replaced the list (V04)", await waitFor(`document.getElementById('known').value.trim()==='# start list\\nUIT-453'`) && (await text("#knownWarn")).includes("불러옴"));
    await shot("05c_known_loaded_from_file.png");
    await nav("#try"); await sleep(200);
    const rj = await ev(`document.getElementById("resultTitle").textContent+" :: "+document.getElementById("judge").innerText.split(String.fromCharCode(10)).join(" ")`);
    check("5b re-judged with the loaded list: dc_synth_known_only -> NEW 3 / known 1", rj.includes("dc_synth_known_only") && rj.includes("3 / 1"), rj.slice(0,160));
    // v3.2: user-test T4 flow (start list loaded -> add one harmless NEW error from the result -> re-judged)
    check("5c v3.2 F08: result says the list is changed and not saved", (await text("#knownInfo")).includes("아직 저장 안 한 목록"));
    check("5c v3.2 F03: why line names NEW 3 and known 1", (await text("#judge .why")).includes("NEW 3줄") && (await text("#judge .why")).includes("known 1줄"));
    const addBtns = await ev(`document.querySelectorAll('#addButtons button[data-add]').length`);
    check("5c v3.2 F07: '+ known' buttons shown for NEW codes", addBtns >= 1, addBtns + " buttons");
    check("5c v3.3 F10: non-default list is shown in a yellow warning box with a reset button", await ev(`!!document.querySelector('#knownInfo .kiwarn') && !!document.getElementById('kiReset')`));
    await ev(`document.querySelector('#addButtons button[data-add]').click()`); await sleep(200);
    const risk = await ev(`(document.querySelector('#addPanel [data-risk]')||{}).dataset ? document.querySelector('#addPanel [data-risk]').dataset.risk : ''`);
    check("5c v3.3 F11: [+ known] opens a confirm panel with a risk level, nothing added yet", ["danger","warn","ok","info"].includes(risk) && !(await ev(`document.getElementById('known').value.includes('# web: approved')`)), "risk=" + risk);
    await ev(`document.getElementById('addPanel').scrollIntoView()`); await shot("05d0_add_confirm_panel.png", false);
    await ev(`document.getElementById('addConfirm').click()`); await sleep(200);
    const rj2 = await ev(`document.getElementById("judge").innerText.split(String.fromCharCode(10)).join(" ")`);
    check("5c v3.2 F07: one click adds a message-level line and re-judges (NEW 3 -> 2)", rj2.includes("2 / 2") && (await ev(`document.getElementById('known').value.includes('# web: approved')`)), rj2.slice(0,160));
    check("5c v3.2 F07: confirmation says it is not saved yet", (await text("#knownInfo")).includes("known 목록에 1줄 추가") && (await text("#knownInfo")).includes("저장 전"));
    await shot("05d_known_added_from_result.png");
    await nav("#known"); await ev(`document.getElementById('resetKnown').click()`);
    // 5d. v3.4 F12 (user test 3): root cause still NEW -> cascade errors cannot be added; several adds -> warning
    { const base = fs.readFileSync(path.join(__dirname, "..", "samples", "dc_synth_known_only.log"), "utf8").split("\n");
      const at = base.findIndex(l => l.startsWith("Warning: Design 'npu_top' has '3' unresolved"));
      const ins = ["Error: rtl/npu_top.v:12: Syntax error at or near token 'endmodule'. (VER-294)",
                   "Error: Current design is not defined. (UID-4)", "Error: Current design is not defined. (UID-4)", "Error: Current design is not defined. (UID-4)",
                   "Error: Scan chain 'sc0' is not defined for design 'npu_top'. (TEST-1)", "Error: Cannot read SAIF file 'npu_top.saif'. (PWR-999)"];
      const flog = path.join(os.tmpdir(), "simnotify_f12_synth.log");
      fs.writeFileSync(flog, [...base.slice(0, at + 1), ...ins, ...base.slice(at + 1)].join("\n"));
      await nav("#try"); const d2 = await send("DOM.getDocument"); const q2 = await send("DOM.querySelector", { nodeId: d2.root.nodeId, selector: "#logFile" });
      await send("DOM.setFileInputFiles", { nodeId: q2.nodeId, files: [flog] });
      await waitFor(`document.getElementById('resultTitle').textContent.includes('simnotify_f12_synth')`); await sleep(200);
      check("5d v3.4 F12: add box says NEW 0 is not the goal", (await text("#addGoal")).includes("NEW 를 0 으로 만드는 것이"));
      await ev(`document.querySelector('#addButtons button[data-add="UID-4"]').click()`); await sleep(150);
      const blk = await ev(`(()=>{const p=document.querySelector('#addPanel [data-risk]'); return (p?p.dataset.risk:'')+'|'+!!document.getElementById('addConfirm')+'|'+!!document.getElementById('addShowRoot');})()`);
      check("5d v3.4 F12: cascade error after a NEW root cause is blocked (no add button, root-cause button)", blk === "block|false|true", blk);
      await ev(`document.getElementById('addPanel').scrollIntoView()`); await shot("05e_cascade_blocked.png", false);
      await ev(`document.getElementById('addShowRoot').click()`); await sleep(150);
      check("5d v3.4 F12: [근본 원인 줄 보기] filters to VER-294", (await text("#filterInfo")).includes("VER-294"));
      for (const c of ["TEST-1", "PWR-999"]) { await ev(`document.querySelector('#addButtons button[data-add="${c}"]').click()`); await sleep(120);
        if (c === "TEST-1") { await ev(`document.getElementById('addConfirm').click()`); await sleep(200); } }
      check("5d v3.4 F12: second kind shows '이미 1종류를 추가' warning", (await text("#addPanel")).includes("이미 1종류"));
      await ev(`document.getElementById('addConfirm').click()`); await sleep(200);
      check("5d v3.4 F12: after 2 kinds the result counts them and repeats the goal", (await text("#knownInfo")).includes("추가한 종류: 2개"));
      check("5d v3.4 F12: root cause still NEW -> verdict stays FAIL", (await text(".verdict-big")) === "FAIL");
      await nav("#known"); await ev(`document.getElementById('resetKnown').click()`); }
    // 5e. v3.5 professor feedback (midterm 1, 2): summary count mismatch blocks SUCCESS; done marker found anywhere
    for (const [f, verdict, why] of [["vcs_summary_mismatch.log", "FAIL", "미분류 3개"], ["vcs_postproc_after_finish.log", "SUCCESS", "후처리"]]) {
      await nav("#try"); const d3 = await send("DOM.getDocument"); const q3 = await send("DOM.querySelector", { nodeId: d3.root.nodeId, selector: "#logFile" });
      await send("DOM.setFileInputFiles", { nodeId: q3.nodeId, files: [path.join(__dirname, "..", "..", "tests", "logs", f)] });
      await waitFor(`document.getElementById('resultTitle').textContent.includes('${f}')`); await sleep(200);
      const vt = await text(".verdict-big"), wt = await text("#judge");
      check("5e v3.5 " + f + " -> " + verdict + " with reason '" + why + "'", vt === verdict && wt.includes(why), vt + " | " + wt.slice(0, 200));
      if (f.includes("mismatch")) { await ev(`document.getElementById("resultTitle").scrollIntoView(); window.scrollBy(0,-110)`); await shot("05f_summary_mismatch.png", false); }
    }
    // 6. runs dashboard
    await nav("#runs"); await ev(`document.getElementById('demoCsv').click()`);
    check("6 runs.csv sample: verify 0 problems, matches CLI", await waitFor(`document.getElementById('verifyOut').textContent.includes('0 problem') && document.getElementById('csvExpect').textContent.includes('✔')`));
    check("6 runs table has 8 rows", (await ev(`document.querySelectorAll('#runsTable tr').length`)) === 9);
    await shot("05_runs_desktop.png");
    await ev(`document.getElementById('demoCsvBad').click()`);
    check("6 runs_with_problems.csv: verify 7 problems (v3.5 range checks), matches CLI", await waitFor(`document.getElementById('verifyOut').textContent.includes('7 problem') && document.getElementById('csvExpect').textContent.includes('✔')`));
    check("6 v3.5 verify names the line, field and bad value", (await text("#verifyOut")).includes("status='PASS'") && (await text("#verifyOut")).includes("is negative"));
    await shot("06_runs_problems_desktop.png");
    // 7. triage
    await nav("#triage/xcelium_fail");
    check("7 triage excerpt built from the sample", await waitFor(`document.getElementById('triage').textContent.includes('error at line 10')`));
    check("7 /tools/ path masked", (await text("#triage")).includes("<masked>") || !(await text("#triage")).includes("/tools/"));
    await shot("07_triage_desktop.png");
    // 8. static tabs + feedback copy + live empty-topic + clear local storage
    for (const t of ["download", "caution", "feedback", "live"]) { await nav("#" + t); check("8 tab " + t + " shown", await ev(visible("#tab-" + t))); }
    await nav("#download"); await shot("08_download_desktop.png");
    check("8 sample file links listed", (await ev(`document.querySelectorAll('#sampleFiles a').length`)) === 13);
    check("8 download tab: ZIP shows v3.5 (2026-12-16), no '준비 중' (V02)", await ev(`(()=>{const t=document.getElementById('tab-download').textContent; return t.includes('v3.5 (2026-12-16)') && !t.includes('준비 중') && document.getElementById('zipLink').href.endsWith('/v3.5/sim_notify_v3.5.zip');})()`));
    check("8 v3.2 F04: download tab warns about the nested folder after unzip", await ev(`document.getElementById('tab-download').textContent.includes('한 번 더 생길 수 있습니다')`));
    check("8 download step 3 says python on Windows, python3 on the server (V12)", await ev(`(()=>{const t=document.getElementById('pyNote').textContent; return t.includes('Windows') && t.includes('python3');})()`));
    check("8 GitHub repo link present", await ev(`!!document.querySelector('a[href="https://github.com/JeonKyungwook/sim_notify"]')`));
    const sf = await ev(`fetch('samples/known_errors.txt').then(r=>r.status)`); check("8 sample download URL served", sf === 200);
    await nav("#live"); await ev(`document.getElementById('subBtn').click()`);
    check("8 live: empty topic gives a message (no network)", (await text("#subState")).includes("토픽 이름"));
    check("8 v3.3 F09: live tab says the cards are delivered alerts and SUCCESS/FAIL is the log verdict", (await text("#feedNote")).includes("전송에 성공한") && (await text("#feedNote")).includes("로그 판정 결과"));
    check("8 v3.2 F06: live tab says the topic here is for receiving and shows PowerShell/export commands", await ev(`(()=>{const t=document.getElementById('tab-live').textContent; return t.includes('받기') && t.includes('$env:SIM_NOTIFY_WEBHOOK') && t.includes('export SIM_NOTIFY_WEBHOOK');})()`));
    check("8 v3.5 HW5: live tab says alerts arrive only while the page is open and points to the ntfy app", (await text("#closedNote")).includes("열려 있는 동안에만") && (await text("#closedNote")).includes("ntfy 앱"));
    const rp = await ev(`(()=>{ addMsg({id:'smk1',time:1000,event:'message',title:'[m/vcs] FAIL  exit=0  time=00:00:01  REPLAY',message:'errors=1  warnings=0  v3.5.0'},false);
      return document.getElementById('feed').textContent; })()`);
    check("8 v3.5 midterm 4: a --replay alert is labelled 재전송 on its card", rp.includes('재전송'), rp.slice(0, 160));
    const cu = await ev(`(async()=>{ const of=window.fetch;
      F.topic='t'; F.server='https://example.invalid'; let url=''; window.fetch=async(u)=>{ url=u; return {ok:true, text:async()=>JSON.stringify({id:'smk2',time:2000,event:'message',title:'[n/dc] SUCCESS  exit=0  time=00:00:02',message:'errors=0  warnings=0  v3.5.0'})+String.fromCharCode(10)}; };
      await catchUp('재연결'); window.fetch=of; const r=url+'|'+document.getElementById('catchState').textContent;
      F.items=[]; F.seen.clear(); F.topic=''; F.lastT=0; document.getElementById('catchState').textContent=''; renderFeed(); return r; })()`);
    check("8 v3.5 HW5: after a reconnect the page asks ntfy for what arrived since the last alert and reports it", cu.includes("since=1000|") && cu.includes("놓친 알림 1건"), cu);
    await nav("#feedback"); await ev(`document.getElementById('fbStuck').value='test'; document.getElementById('fbCopy').click()`);
    check("8 feedback copy gives confirmation", (await text("#fbMsg")).includes("복사"));
    await ev(`document.getElementById('formLink').click()`);
    check("8 survey placeholder explains it is not ready", (await text("#fbMsg")).includes("준비 중"));
    await shot("09_feedback_desktop.png");
    await nav("#caution"); await ev(`localStorage.setItem('ntfy_topic','x'); document.getElementById('clearLocal').click()`);
    check("8 clear local storage", await ev(`localStorage.getItem('ntfy_topic')===null`));
    await shot("10_caution_desktop.png");
    // 9. mobile one-column layout
    await mobile();
    for (const [h, name] of [["", "11_start_mobile.png"], ["#try/xcelium_fail", "12_try_xcelium_mobile.png"], ["#runs/runs", "13_runs_mobile.png"], ["#download", "14_download_mobile.png"]]) {
      await nav(h); await sleep(400);
      const w = await ev(`({doc:document.documentElement.scrollWidth, vw:window.innerWidth, cols:getComputedStyle(document.querySelector('.grid2')).gridTemplateColumns.split(' ').length})`);
      check(`9 mobile ${h || "#start"}: no horizontal overflow, one column`, w.doc <= 390 && w.vw === 390 && w.cols === 1, `scrollWidth ${w.doc} / viewport ${w.vw}, grid cols ${w.cols}`);
      await shot(name);
    }
    // V06: every tab link inside the 390px viewport (wrapped, not cut), error lines wrap instead of being cut
    const navr = await ev(`(()=>{const n=document.getElementById('tabs'); const a=[...n.querySelectorAll('a')].map(x=>x.getBoundingClientRect()); return {sw:n.scrollWidth, cw:n.clientWidth, out:a.filter(r=>r.right>390.5||r.left<0).length, rows:new Set(a.map(r=>Math.round(r.top))).size};})()`);
    check("9 mobile: all 9 tabs visible inside 390px (wrapped) (V06)", navr.out === 0 && navr.sw <= navr.cw, `nav scrollWidth ${navr.sw}/${navr.cw}, rows ${navr.rows}, out-of-view ${navr.out}`);
    await nav("#try/xcelium_fail"); await sleep(500);
    const pr = await ev(`(()=>{const p=document.getElementById('matched'); return {sw:p.scrollWidth, cw:p.clientWidth, ws:getComputedStyle(p).whiteSpace};})()`);
    check("9 mobile: error lines wrap, no sideways cut (V06)", pr.sw <= pr.cw && pr.ws === "pre-wrap", `pre scrollWidth ${pr.sw}/${pr.cw}, white-space ${pr.ws}`);
    await ev(`document.getElementById('matched').scrollIntoView()`); await sleep(200);
    await shot("15_error_lines_mobile.png", false);
    await nav("#known"); await shot("16_known_mobile.png");
    check("9 mobile: known file button visible", await ev(visible("#knownFileBtn")));
    check("10 no JS errors / failed requests in console", errors.length === 0, errors.slice(0, 5).join(" | "));
  } finally {
    try { ws && ws.close(); } catch (e) {}
    chrome.kill(); srv.kill();
  }
  log("");
  log("failed checks: " + fails.length + (fails.length ? "\n  - " + fails.join("\n  - ") : ""));
  fs.writeFileSync(path.join(__dirname, "smoke_result.txt"), out.join("\n") + "\n");
  process.exit(fails.length ? 1 : 0);
}
main().catch((e) => { console.error(e); process.exit(2); });
