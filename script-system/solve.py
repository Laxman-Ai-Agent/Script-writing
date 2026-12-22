"""RUN = SOLVE (user 2026-12-22): apply the ready replacement lines of a template-check warning (F / G) to the script
(C / D) and clear the warning. No AI call: the check text already holds `పాతది: "<old line>"` + `కొత్తది: "<new line>"` pairs.

  sheet.py <ch> solve <row[,row...]>      called by watcher.py for rows whose RUN cell is SOLVE
  python solve.py selftest
Old C / D text is saved in dashboard/backups/solve/<time>/ first. Pairs whose old line is not in the text any more
(the user already edited it) stay in the warning; a warning with no pairs is left untouched.
"""
import datetime
import re
from pathlib import Path

BAK = Path(__file__).parent / "dashboard" / "backups" / "solve"
OK = "సమస్య లేదు ✅ (సరిచేశాను)"


def pairs(check):
    """Check text -> [(old, new)] from consecutive `పాతది: "..."` / `కొత్తది: "..."` lines."""
    out, old = [], None
    for line in check.splitlines():
        m = re.match(r'\s*(పాతది|కొత్తది):\s*"?(.*?)"?\s*$', line)
        if not m:
            continue
        if m[1] == "పాతది":
            old = m[2]
        elif old is not None:
            out.append((old, m[2]))
            old = None
    return out


def apply(text, check):
    """-> (new_text, applied pairs, failed pairs, new check text); check with no pairs / no warning is returned as is."""
    ps = pairs(check)
    if not ps:
        return text, [], [], check
    done, failed = [], []
    for old, new in ps:
        if old and old in text:
            text, done = text.replace(old, new, 1), done + [(old, new)]
        else:
            failed.append((old, new))
    if not failed:
        return text, done, failed, OK
    left = "\n".join(f'  పాతది: "{o}"\n  కొత్తది: "{n}"' for o, n in failed)
    return text, done, failed, "⚠️ ఈ లైన్లు script లో కనబడలేదు (మీరే మార్చి ఉండొచ్చు):\n" + left


def solve(ch, rows):
    """Fix every given row of channel ch in the sheet; -> {row: (applied, failed)}."""
    import sheet
    c = sheet.CHANNELS[ch]
    by = {r["row"]: r for r in sheet.rows(ch)}
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    res = {}
    for row in rows:
        r = by[row]
        # long check column F -> C, short check column G -> D; zumba has only F = short check -> D
        targets = [("short", c["result"])] if not c.get("result_short") else [("long", c["result"]), ("short", c["result_short"])]
        cells = {}
        n_ok = n_bad = 0
        for kind, rcol in targets:
            text, check = r.get(c[kind], ""), r.get(rcol, "")
            new, done, failed, new_check = apply(text, check)
            if done:
                BAK.joinpath(stamp).mkdir(parents=True, exist_ok=True)
                BAK.joinpath(stamp, f"{ch}_{row}_{kind}.txt").write_text(text, encoding="utf-8")
                cells[c[kind]] = new
            if new_check != check:
                cells[rcol] = new_check
            n_ok, n_bad = n_ok + len(done), n_bad + len(failed)
        sheet.put(ch, row, {**cells, c["run"]: "ERROR" if n_bad and not n_ok else "DONE"})
        res[row] = (n_ok, n_bad)
    return res


def selftest():
    chk = '⚠️\n- 2 | 001: x\n  పాతది: "Let me know."\n  కొత్తది: "Tell me."\n- 4 | 002: y\n  పాతది: "Gone line."\n  కొత్తది: "New."\n'
    assert pairs(chk) == [("Let me know.", "Tell me."), ("Gone line.", "New.")]
    t, done, failed, nc = apply("A. Let me know. B.", chk)
    assert t == "A. Tell me. B." and len(done) == 1 and failed == [("Gone line.", "New.")] and nc.startswith("⚠️ ఈ లైన్లు")
    t, done, failed, nc = apply("A. Let me know. B.", '⚠️\n  పాతది: "Let me know."\n  కొత్తది: "Tell me."')
    assert nc == OK and t == "A. Tell me. B."
    assert apply("x", "సమస్య లేదు ✅ fine") == ("x", [], [], "సమస్య లేదు ✅ fine")
    print("solve selftest ok")


if __name__ == "__main__":
    selftest()
