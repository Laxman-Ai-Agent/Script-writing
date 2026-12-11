"""Google Sheet connector for the channel tabs (one spreadsheet, one tab per channel).

health + dark (tabs "Health-Decode", "Dark-World", 2026-12-11): A ID | B Topic | C Extra | D LONG | E SHORT | F RUN | G LONG CHECK | H SHORT CHECK
          F is RUN and CHECK in one dropdown: START = generate, CHECK = monetization check (CHECKING while it runs),
          G / H = long / short issues (old line -> new line); the user edits D / E by hand (no *-UPDATED columns, no FIX)
zumba   (tab "Zumba-Fitness", 2026-12-11): A ID | B Topic | C Extra | D SHORT | E RUN (+ CHECK) | F SHORT CHECK  (short only)

The script only writes the AI columns (long/short), RUN, TEMPLATES CHECK and CHECK.
User columns (*-UPDATED) are never written. Status values: START / RUNNING / DONE / ERROR.

Usage:  python sheet.py <health|dark|zumba> <command> ...
  pending                                 rows with RUN=START/RUNNING or CHECK=START (JSON)
  status <row[,row...]> run|check RUNNING|DONE|ERROR   (several rows = one sheet write)
  write <row> <short.txt>                 zumba: short, RUN=DONE
  write <row> <long.txt> <short.txt>      health: long + short, RUN=DONE
  texts                                   final text per row (user edit if present, else AI) as JSON
  skeleton <row> [row...]                 token-saving view for the template check: target row in full, every other row
                                          reduced to hook/intro, questions, authority line, ending (user edit wins);
                                          several rows = one call for a whole CHECK batch (all listed rows in full)
  overlap <row>                           shared 4-word phrases with other rows
  check-result <row> <result.txt> [short_result.txt]   TEMPLATES CHECK=result, CHECK=DONE (dark: long -> G, short -> H)
  fix <row> <long|short> <fixed.txt> <result.txt>   CHECK=FIX / FIX ALL: fixed text -> *-UPDATED, result, CHECK=DONE,
                                          and the same text into the row's local script.txt / short.txt
  sync                                    copy every row's final text (user edit wins) into its local script folder
  stuck                                   rows with RUN or CHECK = START / RUNNING (JSON), for the watcher after a run
  dropdown                                add "FIX ALL" to the CHECK dropdown (run once per channel)
  (CHECK=FIX ALL in any row: pending lists every row whose TEMPLATES CHECK starts with REPEATED as fix=true)
python sheet.py selftest
"""
import json, re, sys
from pathlib import Path

SID = "141B4qwm4Un9dXPzULWClZaUrjhcugjhoczSGrjik040"
KEY = Path(__file__).parent / "credentials" / "service-account.json"
CHANNELS = {
    "health": {"tab": "Health-Decode", "last": "H", "long": "D", "short": "E", "run": "F",
               "long_user": None, "short_user": None, "result": "G", "result_short": "H", "check": "F",
               "check_on": {"START": "CHECK", "RUNNING": "CHECKING"}},  # 2026-12-11: same layout as dark
    "dark": {"tab": "Dark-World", "last": "H", "long": "D", "short": "E", "run": "F",
             "long_user": None, "short_user": None, "result": "G", "result_short": "H", "check": "F",
             "check_on": {"START": "CHECK", "RUNNING": "CHECKING"}},  # check shares F: own trigger values
    "zumba": {"tab": "Zumba-Fitness", "last": "F", "long": None, "short": "D", "run": "E",
              "long_user": None, "short_user": None, "result": "F", "check": "E",
              "check_on": {"START": "CHECK", "RUNNING": "CHECKING"}},  # 2026-12-11: F = short check
    "epic": {"tab": "Epic-Mythology", "last": "J", "long": "D", "short": "E", "run": "F",
             "long_user": "G", "short_user": "H", "result": "I", "check": "J"},
}
FOLDERS = {"health": "health-decode", "dark": "dark-world", "zumba": "zumba-fitness", "epic": "epic-mythology"}
FILES = {"long": "script.txt", "short": "short.txt"}
STATES = {"START", "RUNNING", "DONE", "ERROR", "FIX", "FIX ALL"}


def cval(ch, state):
    """Cell value of a CHECK state (dark: CHECK shares the RUN column, so START -> CHECK, RUNNING -> CHECKING)."""
    return CHANNELS[ch].get("check_on", {}).get(state, state)


def writable(ch):
    c = CHANNELS[ch]
    return {c[k] for k in ("long", "short", "run", "result", "result_short", "check") if c.get(k)}


def api():
    from google.oauth2.service_account import Credentials
    from googleapiclient.discovery import build
    c = Credentials.from_service_account_file(str(KEY), scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return build("sheets", "v4", credentials=c, cache_discovery=False).spreadsheets()


def rows(ch):
    c = CHANNELS[ch]
    cols = [chr(x) for x in range(ord("A"), ord(c["last"]) + 1)]
    vals = api().values().get(spreadsheetId=SID, range=f"{c['tab']}!A2:{c['last']}").execute().get("values", [])
    out = []
    for i, v in enumerate(vals, start=2):
        v = (v + [""] * len(cols))[:len(cols)]
        if any(x.strip() for x in v):
            out.append({"row": i, **dict(zip(cols, v))})
    return out


def get(r, col):
    return r.get(col, "") if col else ""


def final_text(ch, r):
    """User edits win over AI text."""
    c = CHANNELS[ch]
    lu, su = get(r, c["long_user"]), get(r, c["short_user"])
    return {"long": lu or get(r, c["long"]), "short": su or get(r, c["short"]), "edited": bool(lu or su)}


def updates(ch, row, cells):
    """cells = {col: value}. Refuses any column that is not an AI/status column of this channel."""
    bad = set(cells) - writable(ch)
    if bad:
        raise ValueError(f"refusing to write user/locked columns {sorted(bad)} on {ch}")
    tab = CHANNELS[ch]["tab"]
    return [{"range": f"{tab}!{col}{row}", "values": [[v]]} for col, v in sorted(cells.items())]


def put(ch, row, cells):
    api().values().batchUpdate(spreadsheetId=SID, body={"valueInputOption": "RAW", "data": updates(ch, row, cells)}).execute()


def ngrams(text, n=4):
    w = re.findall(r"[\wఀ-౿']+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def overlap(target, others, n=4):
    mine = ngrams(target["long"] + " " + target["short"], n)
    res = {}
    for o in others:
        shared = mine & ngrams(o["long"] + " " + o["short"], n)
        if shared:
            res[o["id"]] = sorted(shared)[:25]
    return res


def skel(text, head=4, tail=3):
    """Only the lines the template check compares: opening, every question (bridges), authority line, ending."""
    s = [x.strip() for x in re.split(r"(?<=[.!?…])\s+|\n+", text) if x.strip()]
    keep = set(range(min(head, len(s)))) | set(range(max(len(s) - tail, 0), len(s)))
    keep |= {i for i, x in enumerate(s) if x.endswith("?") or re.search(r"W-H-O|C-D-C|I-C-M-R|N-I-H|డబ్ల్యూ\. హెచ్\.|సి\. డి\. సి\.|ఐ\. సి\. ఎం\.|ఎన్\. ఐ\. హెచ్\.", x)}
    return [s[i] for i in sorted(keep)]


def has_text(ch, r):
    """Rows with text take part in overlap/skeleton/texts; imported old versions "(old ...)" in B do not."""
    t = final_text(ch, r)
    return bool(t["long"] or t["short"]) and "(old " not in r.get("B", "")


def local_dir(ch, sid):
    """Script folder of sheet ID S032 / S37 -> scripts/032_*; None if missing or ambiguous."""
    n = re.sub(r"\D", "", sid or "")
    if not n:
        return None
    hits = [d for d in (Path(__file__).parent / FOLDERS[ch] / "scripts").glob(f"{int(n):03d}_*") if d.is_dir()]
    return hits[0] if len(hits) == 1 else None


def save_local(ch, sid, kind, text):
    """Keep the local file equal to the sheet's final text (library.py / logs / later runs read the folders)."""
    d = local_dir(ch, sid)
    if d and text.strip():
        (d / FILES[kind]).write_text(text.strip() + "\n", encoding="utf-8")
        return d / FILES[kind]


def add_fix_all(ch):
    c = CHANNELS[ch]
    col = ord(c["check"]) - ord("A")
    g = api().get(spreadsheetId=SID, ranges=[f"{c['tab']}!{c['check']}2"],
                  fields="sheets(properties(sheetId),data(rowData(values(dataValidation))))").execute()["sheets"][0]
    dv = g["data"][0]["rowData"][0]["values"][0]["dataValidation"]
    vals = [v["userEnteredValue"] for v in dv["condition"]["values"]]
    if "FIX ALL" not in vals:
        vals.insert(vals.index("FIX") + 1 if "FIX" in vals else len(vals), "FIX ALL")
    rule = {**dv, "condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": v} for v in vals]}}
    rng = {"sheetId": g["properties"]["sheetId"], "startRowIndex": 1, "startColumnIndex": col, "endColumnIndex": col + 1}
    api().batchUpdate(spreadsheetId=SID, body={"requests": [{"setDataValidation": {"range": rng, "rule": rule}}]}).execute()
    print(ch, vals)


def grow(tab, rows):
    """Make sure tab has at least `rows` rows (the grid is trimmed to the data, so appends must grow it first)."""
    a = api()
    for s in a.get(spreadsheetId=SID, fields="sheets(properties(sheetId,title,gridProperties))").execute()["sheets"]:
        pr = s["properties"]
        if pr["title"] == tab and pr["gridProperties"]["rowCount"] < rows:
            a.batchUpdate(spreadsheetId=SID, body={"requests": [{"appendDimension": {
                "sheetId": pr["sheetId"], "dimension": "ROWS", "length": rows - pr["gridProperties"]["rowCount"]}}]}).execute()


def selftest():
    assert updates("health", 5, {"D": "x", "F": "DONE"})[0]["range"] == "Health-Decode!D5"
    assert updates("zumba", 5, {"D": "x", "E": "DONE"})[1]["range"] == "Zumba-Fitness!E5"
    assert updates("dark", 3, {"E": "x"})[0]["range"] == "Dark-World!E3"
    for ch, locked in (("health", "ABCI"), ("dark", "ABCI"), ("zumba", "ABCG")):
        for col in locked:
            try:
                updates(ch, 5, {col: "x"}); raise AssertionError((ch, col))
            except ValueError:
                pass
    assert final_text("health", {"D": "ai long", "E": "ai short", "G": "check"}) == \
        {"long": "ai long", "short": "ai short", "edited": False}
    assert final_text("zumba", {"D": "ai short", "F": "check"}) == {"long": "", "short": "ai short", "edited": False}
    a = {"id": "S1", "long": "ఈ వీడియోలో మనం అసలు సైన్స్ తెలుసుకుందాం ok", "short": ""}
    b = {"id": "S2", "long": "మరి ఈ వీడియోలో మనం అసలు సైన్స్ తెలుసుకుందాం", "short": ""}
    assert "ఈ వీడియోలో మనం అసలు" in overlap(a, [b])["S2"]
    sk = skel(" ".join(f"వాక్యం{i} ఇది." for i in range(20)) + " మరి ఎందుకు? అంతే.", head=2, tail=1)
    assert len(sk) == 4 and sk[-1] == "అంతే." and "మరి ఎందుకు?" in sk, sk
    assert cval("dark", "START") == "CHECK" and cval("dark", "DONE") == "DONE" and cval("health", "START") == "CHECK" and cval("zumba", "RUNNING") == "CHECKING"
    assert updates("dark", 4, {"G": "x", "H": "y"})[1]["range"] == "Dark-World!H4"
    assert local_dir("health", "") is None and local_dir("health", "S999") is None
    print("selftest ok")


def main(a):
    if a[:1] == ["selftest"]:
        return selftest()
    if len(a) < 2 or a[0] not in CHANNELS:
        return print(__doc__)
    ch, cmd, c = a[0], a[1], CHANNELS[a[0]]
    if cmd == "dropdown":  # adds "FIX ALL" to the CHECK column dropdown (keeps the other options)
        return add_fix_all(ch)
    if cmd == "pending":
        rs = rows(ch)
        fix_all = any(r[c["check"]] == "FIX ALL" for r in rs)  # FIX ALL in ANY row = fix every REPEATED row of the tab
        p = []
        for r in rs:
            rep = r[c["result"]].startswith("REPEATED")
            e = {"row": r["row"], "id": r["A"], "topic": r["B"], "extra": r["C"],
                 "result": r[c["result"]],  # current TEMPLATES CHECK text: what a FIX / re-check must address
                 "run": r[c["run"]] in ("START", "RUNNING"), "check": r[c["check"]] == cval(ch, "START"),  # RUN RUNNING: set by watcher before the run
                 "fix": r[c["check"]] == "FIX" or (fix_all and rep and r[c["check"]] not in ("RUNNING", "ERROR")),
                 "trigger": r[c["check"]] == "FIX ALL"}  # trigger rows that are not REPEATED: just set CHECK=DONE
            if e["run"] or e["check"] or e["fix"] or e["trigger"]:
                p.append(e)
        return print(json.dumps(p, ensure_ascii=False, indent=1))
    if cmd == "status":
        rows_, kind, state = [int(x) for x in a[2].split(",")], a[3], a[4]
        assert kind in ("run", "check") and state in STATES
        return api().values().batchUpdate(spreadsheetId=SID, body={"valueInputOption": "RAW", "data": [
            u for r in rows_ for u in updates(ch, r, {c[kind]: cval(ch, state) if kind == "check" else state})]}).execute()
    if cmd == "write":
        row, files = int(a[2]), [Path(f).read_text(encoding="utf-8").strip() for f in a[3:]]
        if c["long"]:
            assert len(files) == 2, "health needs <long.txt> <short.txt>"
            cells = {c["long"]: files[0], c["short"]: files[1]}
        else:
            assert len(files) == 1, "zumba is short only: <short.txt>"
            cells = {c["short"]: files[0]}
        return put(ch, row, {**cells, c["run"]: "DONE"})
    if cmd == "texts":
        return print(json.dumps([{"row": r["row"], "id": r["A"], "topic": r["B"], **final_text(ch, r)}
                                 for r in rows(ch) if has_text(ch, r)], ensure_ascii=False, indent=1))
    if cmd == "overlap":
        row, all_r = int(a[2]), rows(ch)
        me = next(r for r in all_r if r["row"] == row)
        others = [{"id": r["A"], **final_text(ch, r)} for r in all_r if r["row"] != row and has_text(ch, r)]
        return print(json.dumps(overlap({"id": me["A"], **final_text(ch, me)}, others), ensure_ascii=False, indent=1))
    if cmd == "skeleton":
        targets = {int(x) for x in a[2:]}
        out = []
        for r in rows(ch):
            if not has_text(ch, r):
                continue
            t = final_text(ch, r)
            full = r["row"] in targets
            out.append({"row": r["row"], "id": r["A"], "topic": r["B"], "full_text": full,
                        "long": t["long"] if full else skel(t["long"]),
                        "short": t["short"] if full else skel(t["short"], 1, 2)})
        return print(json.dumps(out, ensure_ascii=False, indent=1))
    if cmd == "check-result":
        row = int(a[2])
        cells = {c["result"]: Path(a[3]).read_text(encoding="utf-8").strip(), c["check"]: "DONE"}
        if c.get("result_short") and len(a) > 4:
            cells[c["result_short"]] = Path(a[4]).read_text(encoding="utf-8").strip()
        return put(ch, row, cells)
    if cmd == "fix":  # user chose CHECK=FIX: fixed text goes into the *-UPDATED column (only path allowed to write it)
        row, kind = int(a[2]), a[3]
        col = c[f"{kind}_user"]
        assert kind in ("long", "short") and col, f"{ch} has no {kind}_user column"
        fixed = Path(a[4]).read_text(encoding="utf-8").strip()
        data = [{"range": f"{c['tab']}!{k}{row}", "values": [[v]]} for k, v in
                {col: fixed, c["result"]: Path(a[5]).read_text(encoding="utf-8").strip(), c["check"]: "DONE"}.items()]
        api().values().batchUpdate(spreadsheetId=SID, body={"valueInputOption": "RAW", "data": data}).execute()
        sid = api().values().get(spreadsheetId=SID, range=f"{c['tab']}!A{row}").execute().get("values", [[""]])[0][0]
        return print("local:", save_local(ch, sid, kind, fixed) or "no folder for " + sid)
    if cmd == "sync":
        for r in rows(ch):
            if has_text(ch, r):
                t = final_text(ch, r)
                done = [save_local(ch, r["A"], k, t[k]) for k in FILES if t[k]]
                print(r["A"], "->", [x.name for x in done if x] or "no folder")
        return
    if cmd == "stuck":
        busy, cbusy = ("START", "RUNNING"), (cval(ch, "START"), cval(ch, "RUNNING"))
        return print(json.dumps([{"row": r["row"], "run": r[c["run"]] in busy, "check": r[c["check"]] in cbusy}
                                 for r in rows(ch) if r[c["run"]] in busy or r[c["check"]] in cbusy]))
    print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
