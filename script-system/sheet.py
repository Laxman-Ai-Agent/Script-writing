"""Google Sheet connector for the channel tabs (one spreadsheet, one tab per channel).

No ID column (user, 2026-12-12): column A "Topic" = the script folder name `NNN_<title>` (NNN = serial number, 3 digits).
health + dark + names + deep (tabs "Health-Decode", "Dark-World", "Behind-The-Name", "Deep-Think"): A Topic | B Extra | C LONG | D SHORT | E RUN | F LONG CHECK | G SHORT CHECK
          E is RUN and CHECK in one dropdown: START = generate, CHECK = monetization check (CHECKING while it runs),
          F / G = long / short issues (old line -> new line); the user edits C / D by hand (no *-UPDATED columns, no FIX)
zumba   (tab "Zumba-Fitness", long column added 2026-12-16): A Topic | B Extra | C LONG | D SHORT | E RUN (+ CHECK) | F SHORT CHECK | G UPLOAD, H SCHEDULES (user)

The script only writes the AI columns (long/short), RUN, TEMPLATES CHECK and CHECK.
User columns (*-UPDATED) are never written. Status values: START / RUNNING / DONE / ERROR.

Usage:  python sheet.py <health|dark|names|deep|zumba> <command> ...
  pending                                 rows with RUN=START/RUNNING or CHECK=START (JSON)
  status <row[,row...]> run|check RUNNING|DONE|ERROR   (several rows = one sheet write)
  title <row> <title>                     set column A to NNN_<title> (number kept, or the next free one for a new row)
  write <row> <long.txt> <short.txt>      long + short, RUN=DONE
  texts                                   final text per row (user edit if present, else AI) as JSON
  skeleton <row> [row...]                 token-saving view for the template check: target row in full, every other row
                                          reduced to hook/intro, questions, authority line, ending (user edit wins);
                                          several rows = one call for a whole CHECK batch (all listed rows in full)
  overlap <row>                           shared 4-word phrases with other rows
  check-result <row> <result.txt> [short_result.txt]   TEMPLATES CHECK=result, CHECK=DONE (dark: long -> G, short -> H)
  fix <row> <long|short> <fixed.txt> <result.txt>   CHECK=FIX / FIX ALL: fixed text -> *-UPDATED, result, CHECK=DONE,
                                          and the same text into the row's local 16x9/script.txt / 9x16/short.txt
  sync                                    sheet -> local folders (text, folder title, parts): see foldersync.py
  stuck                                   rows with RUN or CHECK = START / RUNNING (JSON), for the watcher after a run
  solve <row[,row...]>                    RUN=SOLVE: warning's old -> new lines applied to C / D, F / G cleared, E=DONE (solve.py)
  dropdown                                add SOLVE / SOLVING to the RUN dropdown (run once per channel)
  (CHECK=FIX ALL in any row: pending lists every row whose TEMPLATES CHECK starts with REPEATED as fix=true)
python sheet.py selftest
"""
import json, re, sys
from pathlib import Path

SID = "141B4qwm4Un9dXPzULWClZaUrjhcugjhoczSGrjik040"
KEY = Path(__file__).parent / "credentials" / "service-account.json"
CHANNELS = {
    # topic = column A "NNN_<title>" (no ID column since 2026-12-12); the check column shares the RUN column
    "health": {"tab": "Health-Decode", "last": "G", "topic": "A", "extra": "B", "long": "C", "short": "D", "run": "E",
               "long_user": None, "short_user": None, "result": "F", "result_short": "G", "check": "E",
               "check_on": {"START": "CHECK", "RUNNING": "CHECKING"}},
    "dark": {"tab": "Dark-World", "last": "G", "topic": "A", "extra": "B", "long": "C", "short": "D", "run": "E",
             "long_user": None, "short_user": None, "result": "F", "result_short": "G", "check": "E",
             "check_on": {"START": "CHECK", "RUNNING": "CHECKING"}},
    "names": {"tab": "Behind-The-Name", "last": "G", "topic": "A", "extra": "B", "long": "C", "short": "D", "run": "E",
              "long_user": None, "short_user": None, "result": "F", "result_short": "G", "check": "E",
              "check_on": {"START": "CHECK", "RUNNING": "CHECKING"}},  # Behind The Names (2026-12-21): same layout as Dark-World
    "deep": {"tab": "Deep-Think", "last": "G", "topic": "A", "extra": "B", "long": "C", "short": "D", "run": "E",
             "long_user": None, "short_user": None, "result": "F", "result_short": "G", "check": "E",
             "check_on": {"START": "CHECK", "RUNNING": "CHECKING"}},  # Deep Think (2026-12-21, English): same layout
    "zumba": {"tab": "Zumba-Fitness", "last": "F", "topic": "A", "extra": "B", "long": "C", "short": "D", "run": "E",
              "long_user": None, "short_user": None, "result": "F", "check": "E",
              "check_on": {"START": "CHECK", "RUNNING": "CHECKING"}},  # F = short check (no long-check column yet)
    "epic": {"tab": "Epic-Mythology", "last": "J", "topic": "B", "extra": "C", "long": "D", "short": "E", "run": "F",
             "long_user": "G", "short_user": "H", "result": "I", "check": "J"},  # old layout (A ID), not used
}
FOLDERS = {"health": "health-decode", "dark": "dark-world", "names": "behind-the-names", "deep": "deep-think", "zumba": "zumba-fitness", "epic": "epic-mythology"}
FILES = {"long": "16x9/script.txt", "short": "9x16/short.txt"}  # nothing but facts.md sits in the script folder itself (user 2026-12-12)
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


def num(text):
    """Serial number of a topic cell `014_Title` (also legacy `S014`) -> 14, None when the cell has no number."""
    m = re.match(r"\s*S?(\d+)(?:_|$)", text or "")
    return int(m[1]) if m else None


def next_num(texts):
    return max([n for t in texts if (n := num(t)) is not None], default=0) + 1


def topic(ch, r):
    return get(r, CHANNELS[ch]["topic"])


def plain_topic(ch, r):
    """Topic text without the NNN_ prefix."""
    t = topic(ch, r).strip()
    return re.sub(r"^S?\d+_", "", t) if num(t) is not None else t


def row_id(ch, r, rs=None):
    """3-digit serial of a row (its prefix); a row without a number gets the next free one (rs = all rows)."""
    n = num(topic(ch, r))
    if n is None:
        n = next_num([topic(ch, x) for x in (rs if rs is not None else rows(ch))])
    return f"{n:03d}"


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
    return bool(t["long"] or t["short"]) and "(old " not in topic(ch, r)


def local_dir(ch, sid):
    """Script folder of a topic cell `032_Title` (legacy S032) -> scripts/032_*; None if missing or ambiguous."""
    n = num(sid)
    if n is None:
        return None
    hits = [d for d in (Path(__file__).parent / FOLDERS[ch] / "scripts").glob(f"{n:03d}_*") if d.is_dir()]
    return hits[0] if len(hits) == 1 else None


def save_local(ch, sid, kind, text):
    """Keep the local file equal to the sheet's final text (logs / later runs read the folders)."""
    d = local_dir(ch, sid)
    if d and text.strip():
        f = d / FILES[kind]
        f.parent.mkdir(exist_ok=True)
        f.write_text(text.strip() + "\n", encoding="utf-8")
        return f


def add_options(ch, new=("SOLVE", "SOLVING")):
    """Add values to the RUN column dropdown (keeps the other options)."""
    c = CHANNELS[ch]
    col = ord(c["check"]) - ord("A")
    g = api().get(spreadsheetId=SID, ranges=[f"{c['tab']}!{c['check']}2"],
                  fields="sheets(properties(sheetId),data(rowData(values(dataValidation))))").execute()["sheets"][0]
    dv = g["data"][0]["rowData"][0]["values"][0]["dataValidation"]
    vals = [v["userEnteredValue"] for v in dv["condition"]["values"]]
    vals += [v for v in new if v not in vals]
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
    assert updates("health", 5, {"C": "x", "E": "DONE"})[0]["range"] == "Health-Decode!C5"
    assert updates("zumba", 5, {"C": "x", "E": "DONE"})[1]["range"] == "Zumba-Fitness!E5"
    assert updates("dark", 3, {"D": "x"})[0]["range"] == "Dark-World!D3"
    for ch, locked in (("health", "ABH"), ("dark", "ABH"), ("zumba", "ABGH")):
        for col in locked:
            try:
                updates(ch, 5, {col: "x"}); raise AssertionError((ch, col))
            except ValueError:
                pass
    assert final_text("health", {"C": "ai long", "D": "ai short", "F": "check"}) == \
        {"long": "ai long", "short": "ai short", "edited": False}
    assert final_text("zumba", {"C": "ai long", "D": "ai short", "F": "check"}) == {"long": "ai long", "short": "ai short", "edited": False}
    a = {"id": "S1", "long": "ఈ వీడియోలో మనం అసలు సైన్స్ తెలుసుకుందాం ok", "short": ""}
    b = {"id": "S2", "long": "మరి ఈ వీడియోలో మనం అసలు సైన్స్ తెలుసుకుందాం", "short": ""}
    assert "ఈ వీడియోలో మనం అసలు" in overlap(a, [b])["S2"]
    sk = skel(" ".join(f"వాక్యం{i} ఇది." for i in range(20)) + " మరి ఎందుకు? అంతే.", head=2, tail=1)
    assert len(sk) == 4 and sk[-1] == "అంతే." and "మరి ఎందుకు?" in sk, sk
    assert cval("dark", "START") == "CHECK" and cval("dark", "DONE") == "DONE" and cval("health", "START") == "CHECK" and cval("zumba", "RUNNING") == "CHECKING"
    assert updates("dark", 4, {"F": "x", "G": "y"})[1]["range"] == "Dark-World!G4"
    assert local_dir("health", "") is None and local_dir("health", "999_x") is None
    assert num("014_Chernobyl 2") == 14 and num("S032") == 32 and num("2012 Voyager") is None and num("") is None
    assert next_num(["001_a", "007_b", "free text", ""]) == 8 and plain_topic("dark", {"A": "014_Title: x?"}) == "Title: x?"
    print("selftest ok")


def main(a):
    if a[:1] == ["selftest"]:
        return selftest()
    if len(a) < 2 or a[0] not in CHANNELS:
        return print(__doc__)
    ch, cmd, c = a[0], a[1], CHANNELS[a[0]]
    if cmd == "dropdown":  # adds SOLVE / SOLVING to the RUN column dropdown
        return add_options(ch)
    if cmd == "solve":  # RUN = SOLVE: apply the warning's ready replacement lines to C / D, clear F / G (solve.py)
        import solve
        return print(solve.solve(ch, [int(x) for x in a[2].split(",")]))
    if cmd == "pending":
        rs = rows(ch)
        fix_all = any(r[c["check"]] == "FIX ALL" for r in rs)  # FIX ALL in ANY row = fix every REPEATED row of the tab
        p = []
        for r in rs:
            rep = r[c["result"]].startswith("REPEATED")
            e = {"row": r["row"], "id": row_id(ch, r, rs), "numbered": num(topic(ch, r)) is not None,
                 "topic": plain_topic(ch, r), "extra": get(r, c["extra"]),
                 "result": r[c["result"]],  # current TEMPLATES CHECK text: what a FIX / re-check must address
                 "run": r[c["run"]] in ("START", "RUNNING"), "check": r[c["check"]] == cval(ch, "START"),  # RUN RUNNING: set by watcher before the run
                 "fix": r[c["check"]] == "FIX" or (fix_all and rep and r[c["check"]] not in ("RUNNING", "ERROR")),
                 "trigger": r[c["check"]] == "FIX ALL", "solve": r[c["run"]] == "SOLVE"}  # trigger rows that are not REPEATED: just set CHECK=DONE
            if e["run"] or e["check"] or e["fix"] or e["trigger"] or e["solve"]:
                p.append(e)
        return print(json.dumps(p, ensure_ascii=False, indent=1))
    if cmd == "status":
        rows_, kind, state = [int(x) for x in a[2].split(",")], a[3], a[4]
        assert kind in ("run", "check") and state in STATES
        return api().values().batchUpdate(spreadsheetId=SID, body={"valueInputOption": "RAW", "data": [
            u for r in rows_ for u in updates(ch, r, {c[kind]: cval(ch, state) if kind == "check" else state})]}).execute()
    if cmd == "write":
        row, files = int(a[2]), [Path(f).read_text(encoding="utf-8").strip() for f in a[3:]]
        assert len(files) == 2, "needs <long.txt> <short.txt>"
        cells = {c["long"]: files[0], c["short"]: files[1]}
        return put(ch, row, {**cells, c["run"]: "DONE"})
    if cmd == "texts":
        return print(json.dumps([{"row": r["row"], "id": row_id(ch, r), "topic": plain_topic(ch, r), **final_text(ch, r)}
                                 for r in rows(ch) if has_text(ch, r)], ensure_ascii=False, indent=1))
    if cmd == "overlap":
        row, all_r = int(a[2]), rows(ch)
        me = next(r for r in all_r if r["row"] == row)
        others = [{"id": row_id(ch, r, all_r), **final_text(ch, r)} for r in all_r if r["row"] != row and has_text(ch, r)]
        return print(json.dumps(overlap({"id": row_id(ch, me, all_r), **final_text(ch, me)}, others), ensure_ascii=False, indent=1))
    if cmd == "skeleton":
        targets = {int(x) for x in a[2:]}
        out = []
        for r in rows(ch):
            if not has_text(ch, r):
                continue
            t = final_text(ch, r)
            full = r["row"] in targets
            out.append({"row": r["row"], "id": row_id(ch, r), "topic": plain_topic(ch, r), "full_text": full,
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
    if cmd == "title":  # column A = NNN_<title>: the number stays, a row without one gets the next free number
        row, text = int(a[2]), " ".join(a[3:]).strip()
        rs = rows(ch)
        me = next(r for r in rs if r["row"] == row)
        text = re.sub(r"^S?\d+_", "", text)
        value = f"{row_id(ch, me, rs)}_{text}"
        api().values().update(spreadsheetId=SID, range=f"{c['tab']}!{c['topic']}{row}", valueInputOption="RAW",
                              body={"values": [[value]]}).execute()
        return print(value)
    if cmd == "sync":
        import foldersync
        return print(json.dumps(foldersync.run((ch,))[ch], ensure_ascii=False, indent=1))
    if cmd == "stuck":
        busy, cbusy = ("START", "RUNNING", "SOLVE", "SOLVING"), (cval(ch, "START"), cval(ch, "RUNNING"))
        return print(json.dumps([{"row": r["row"], "run": r[c["run"]] in busy, "check": r[c["check"]] in cbusy}
                                 for r in rows(ch) if r[c["run"]] in busy or r[c["check"]] in cbusy]))
    print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
