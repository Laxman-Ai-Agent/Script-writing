"""Auto-run: every POLL_SECONDS (1 min) checks all channel tabs for RUN=START / CHECK=START (no tokens while idle).
Channels with pending rows each get their own unattended `claude -p "/script run <ch>"`, run in parallel
(2026-12-04, user: channels are independent folders/tabs, no need to serialize them), then back to polling.

  pythonw script-system/watcher.py                  # loop, hidden (log: script-system/watcher.log)
  python  script-system/watcher.py --once           # check once, run if something is pending
  python  script-system/watcher.py install-startup  # auto-start at Windows logon (Startup-folder .vbs)
  python  script-system/watcher.py remove-startup

Safety: --permission-mode dontAsk (anything not allow-listed is denied, never prompted). Writes only under
each channel folder scripts/ and its 05-past-scripts-log.md; Bash only for sheet.py / check.py.
ponytail: one watcher (lock file); each channel runs in its own thread, a busy channel never holds the others (2026-12-21); no retry of a failed row (sheet shows ERROR, set START again).
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LOG = HERE / "watcher.log"
LOCK = HERE / "watcher.lock"
POLL_SECONDS = 60  # user 2026-12-21: RUN / CHECK = START must start within a minute (sheet read only, no tokens)
SYNC_SECONDS = 15 * 60  # folder sync stays every 15 minutes (user 2026-12-12)
LIMIT_WAIT = 20 * 60  # after a usage-limit stop, wait before trying again
RUN_TIMEOUT_MIN = 180  # 2026-12-07: 56 Dark rows in one run need more than 90
CHANNELS = ("health", "zumba", "dark", "names", "deep")
BATCH = 5  # rows per session for check + fix (user, 2026-12-07 / 12-08); RUN rows: 1 per session (2026-12-22); the rest go at the next poll
ALLOWED = ["Read", "Glob", "Grep", "WebSearch", "WebFetch", "Skill", "Agent",
           "Edit(script-system/*/scripts/**)", "Edit(**/05-past-scripts-log.md)",  # Edit rules also cover the Write tool
           "Edit(script-system/tmp/**)",  # check-result / fix text files (no write there = row left START -> ERROR)
           "PowerShell(*script-system/sheet.py*)", "PowerShell(*script-system/check.py*)",
           # leading-* PowerShell rules got DENIED (log 15:56, 16:14): plain prefix forms too
           "PowerShell(python -X utf8 script-system/sheet.py:*)", "PowerShell(python -X utf8 script-system/check.py:*)",
           # wildcards: the run may write the command with cd, an absolute path or quotes (exact prefix got denied)
           "Bash(*script-system/sheet.py*)", "Bash(*script-system/check.py*)", "Bash(cd *)",
           "Bash(*script-system/parts.py*)", "PowerShell(*script-system/parts.py*)"]  # 11labs parts (DENIED 2026-12-21)
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def prompt_for(ch, rows):
    mine = ", ".join(str(r) for r, _ in rows)
    return (f"/script run {ch}  (unattended run from watcher.py: do ONLY sheet rows {mine} of the {ch} tab, even if "
            "`pending` lists more (other START rows wait for the next run; never touch them). If a script folder for "
            "a topic already has facts.md, reuse it instead of researching again. "
            "then stop. Every shell call = the Bash tool (not PowerShell) with ONE plain command like "
            "`python -X utf8 script-system/sheet.py ...` or `... check.py ...`: no loops, echo, cd or && chains, "
            "those are denied here). Before you stop, run `sheet.py " + ch + " stuck` once: every row you were "
            "given that still shows START or RUNNING must be finished now (or set to ERROR with the reason)")


def batch(rows):
    """pending() rows -> the first BATCH. FIX ALL trigger rows go last: once their CHECK is cleared,
    the REPEATED rows still waiting would no longer be listed.
    RUN rows go ONE at a time (user 2026-12-22: several START rows run one after another, never all at once);
    check / fix rows keep the BATCH of 5 (one skeleton read for the whole batch)."""
    rows = sorted(rows, key=lambda x: bool(x.get("trigger")))
    return rows[:1] if rows and rows[0]["run"] else [x for x in rows if not x["run"]][:BATCH]


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


def pending():
    """-> {channel: [(row, run_or_check), ...]} for channels with pending rows (missing key = none),
    or None if a sheet could not be read (network blip: try next minute)."""
    found = {}
    for ch in CHANNELS:
        r = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "sheet.py"), ch, "pending"], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", creationflags=NOWIN)
        if r.returncode:
            return None
        # "fix" kept apart from "check": a FIX ALL set while a check run ends must not look like a stuck check
        data = json.loads(r.stdout or "[]")
        solve = [x["row"] for x in data if x.get("solve")]
        if solve:  # RUN = SOLVE (user 2026-12-22): plain python, no Claude session
            sheet(ch, "solve", ",".join(map(str, solve)))
            log(f"[{ch}] SOLVE rows {solve}")
        rows = [(x["row"], "run" if x["run"] else "check" if x["check"] else "fix") for x in batch([x for x in data if not x.get("solve")])]
        if rows:
            found[ch] = rows
    return found


def busy(ch):
    """Rows of ch with RUN or CHECK = START / RUNNING ([] if the sheet can't be read)."""
    r = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "sheet.py"), ch, "stuck"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", creationflags=NOWIN)
    return [] if r.returncode else json.loads(r.stdout or "[]")


def sheet(*args):
    subprocess.run([sys.executable, "-X", "utf8", str(HERE / "sheet.py"), *map(str, args)], cwd=ROOT,
                   capture_output=True, creationflags=NOWIN)


def run_claude(ch, rows):
    """Run one channel's unattended session; -> True if it hit a usage limit (rows left as-is, retried later)."""
    exe = shutil.which("claude") or str(Path.home() / ".local/bin/claude.exe")
    cmd = [exe, "-p", prompt_for(ch, rows), "--output-format", "json", "--permission-mode", "dontAsk",
           "--allowedTools", *ALLOWED]
    # PATH can carry "Program Files\WindowsApps\<package>" dirs: their python3.exe can't run outside the package,
    # so every hook calling python3 popped a blank App Installer window (2026-12-03). Drop those dirs.
    env = dict(os.environ, PATH=os.pathsep.join(
        p for p in os.environ.get("PATH", "").split(os.pathsep) if "program files\\windowsapps" not in p.lower()))
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env=env,
                           timeout=RUN_TIMEOUT_MIN * 60, creationflags=NOWIN)
        try:
            d = json.loads(r.stdout)
            log(f"[{ch}] claude exit {r.returncode}, ${d.get('total_cost_usd', 0):.2f}: "
                f"{(d.get('result') or '').strip()[-300:]}")
            for x in d.get("permission_denials") or []:  # what the run wanted but was not allowed
                log(f"[{ch}] DENIED {x.get('tool_name')}: {json.dumps(x.get('tool_input'), ensure_ascii=False)[:300]}")
            res = d.get("result") or ""  # usage limit or billing stop (2026-12-07): keep rows START, retry later
            return bool(r.returncode) and ("hit your" in res or "Claude subscription" in res)
        except ValueError:
            log(f"[{ch}] claude exit {r.returncode}: {(r.stdout or r.stderr).strip()[-300:]}")
    except subprocess.TimeoutExpired:
        log(f"[{ch}] claude timed out after {RUN_TIMEOUT_MIN} min")
    return False


def job(ch, rows):
    """One channel's run, in its own thread; -> True if it hit a usage limit (rows kept, retried later)."""
    if run_claude(ch, rows):
        log(f"[{ch}] usage limit -> rows kept, retry later")
        return True
    # run ended but a row it was given is still START or RUNNING (fix rows are set RUNNING first):
    # mark ERROR, else START re-runs every minute and RUNNING stays yellow forever
    mine = {row for row, _ in rows}
    stuck = [x for x in busy(ch) if x["row"] in mine]
    for x in stuck:
        sheet(ch, "status", x["row"], "run" if x["run"] else "check", "ERROR")
    if stuck:
        log(f"[{ch}] still START/RUNNING after run -> set ERROR {[x['row'] for x in stuck]}")
    return False


POOL = ThreadPoolExecutor(max_workers=len(CHANNELS))
RUNNING = {}  # channel -> Future of its run (user 2026-12-21: a long run of one channel must not hold the others)


def once(wait=False):
    """Start a run for every channel with pending rows that has no run going; -> "LIMIT" if a finished run hit one."""
    limit = False
    for ch, f in list(RUNNING.items()):
        if f.done():
            del RUNNING[ch]
            limit |= bool(f.result())
    found = pending()
    found = {ch: rows for ch, rows in (found or {}).items() if ch not in RUNNING}  # same channel: after its run
    if found and not limit:
        log(f"START found {found} -> starting {len(found)} channel(s)")
        for ch, rows in found.items():  # RUN rows show RUNNING (yellow) at once, not only when the run reaches them
            run_rows = [row for row, kind in rows if kind == "run"]
            if run_rows:
                sheet(ch, "status", ",".join(map(str, run_rows)), "run", "RUNNING")
            RUNNING[ch] = POOL.submit(job, ch, rows)
    if wait:  # --once from the command line: wait for the runs
        limit |= any(f.result() for f in RUNNING.values())
    return "LIMIT" if limit else found


def sync_folders(last=[None]):
    """Sheet = final data: copy sheet changes into the script folders (no tokens). Log only when something happened."""
    try:
        import foldersync
        res = foldersync.run(CHANNELS)
    except Exception as e:  # network blip etc.: next poll tries again
        log(f"foldersync error: {e}")
        return
    done = {ch: {k: v for k, v in o.items() if k in ("written", "renamed", "created") and v} for ch, o in res.items()}
    done = {ch: o for ch, o in done.items() if o}
    if done:
        log(f"foldersync {json.dumps(done, ensure_ascii=False)}")
    conflicts = {ch: o["conflict"] for ch, o in res.items() if o["conflict"]}
    if conflicts != last[0]:  # conflicts stay until the user decides: log them once
        last[0] = conflicts
        if conflicts:
            log(f"foldersync CONFLICT (not overwritten) {json.dumps(conflicts, ensure_ascii=False)}")


def loop():
    if LOCK.exists():
        pid = LOCK.read_text().strip()  # another watcher alive? (stale lock after reboot/crash is ignored)
        alive = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True,
                               creationflags=NOWIN).stdout
        if pid.isdigit() and "python" in alive.lower():
            return
    LOCK.write_text(str(os.getpid()))
    log("watcher started")
    try:
        synced = 0
        while True:
            limit = once() == "LIMIT"
            if time.time() - synced >= SYNC_SECONDS:
                sync_folders()
                synced = time.time()
            time.sleep(LIMIT_WAIT if limit else POLL_SECONDS)
    finally:
        LOCK.unlink(missing_ok=True)


def startup_file():
    return Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup/script-watcher.vbs"


def main(args):
    if args[:1] == ["--once"]:
        print(once(wait=True))
    elif args[:1] == ["install-startup"]:
        pyw = Path(sys.executable).with_name("pythonw.exe")
        startup_file().write_text(f'CreateObject("WScript.Shell").Run """{pyw}"" ""{HERE / "watcher.py"}""", 0\n')
        print("installed:", startup_file())
    elif args[:1] == ["remove-startup"]:
        startup_file().unlink(missing_ok=True)
        print("removed")
    else:
        loop()


if __name__ == "__main__":
    main(sys.argv[1:])
