"""Add every script folder that is NOT yet in a channel tab as new rows, in the tab's own column format.

  python -X utf8 script-system/import_scripts.py            dry run: shows what would be added per tab
  python -X utf8 script-system/import_scripts.py --write    appends the rows (new rows only, existing rows untouched)
  python -X utf8 script-system/import_scripts.py --prune    deletes the imported "(old ...)" rows (a newer version exists)
                                                            and renumbers the remaining imported IDs
  --with-old                                                also import the old versions (default: only topics the tab lacks)

A folder counts as "already in the tab" when its text starts like a text in D/E/G/H of any row (so re-running adds
nothing twice). Per topic: if the tab already has a version, the other versions are added as "Topic (old mon dd, #NNN)"
(those rows are skipped by the template check, see sheet.has_text); a topic the tab does not have is added plainly.
New rows: ID continues the tab's numbering, long/short filled, RUN=DONE. Never writes G/H/I/J (user + check columns).
"""
import difflib, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sheet

HERE = Path(__file__).resolve().parent
DIR = {"health": "health-decode", "dark": "dark-world", "zumba": "zumba-fitness", "epic": "epic-mythology"}
LIMIT = 49000


def read(p):
    return p.read_text(encoding="utf-8", errors="replace").strip()[:LIMIT]


def first(d, *names):
    return next((read(d / n) for n in names if (d / n).is_file()), "")


def norm(t):
    return re.sub(r"\s+", "", t)[:80]


def folders(ch):
    base = HERE / DIR[ch] / "scripts"
    for d in sorted(p for p in base.iterdir() if p.is_dir()):
        subs = [s for s in sorted(d.iterdir()) if s.is_dir()]
        if subs and not any(f.is_file() for f in d.iterdir()):
            yield from ((d.name + "/" + s.name, s) for s in subs)
        else:
            yield d.name, d


def texts(ch, d):
    long_ = first(d, "script.txt", "fixed-long.txt")
    short = first(d, "short.txt", "fixed-short.txt")
    if ch == "zumba":  # short-only tab: short, else reel, else the old long script
        short = short or first(d, "script-reel.txt", "script.txt")
        long_ = ""
    return long_, short


def plan(ch, with_old=False):
    c = sheet.CHANNELS[ch]
    try:
        existing = sheet.rows(ch)
    except Exception:
        existing = []  # tab does not exist yet (epic)
    seen = {norm(r.get(c[k], "")) for r in existing for k in ("long", "short", "long_user", "short_user")
            if c[k] and r.get(c[k], "").strip()}
    pool = [r.get(c[k], "") for r in existing for k in ("long", "short", "long_user", "short_user") if c[k]]
    pool = [t for t in pool if t.strip()]
    titles = " ".join(r.get("B", "").lower() for r in existing)
    ids = {int(d) for r in existing if (d := re.sub(r"\D", "", r.get("A", "")))}  # folder NNN = sheet ID SNNN
    items = []
    for name, d in folders(ch):
        m = re.match(r"(\d{3})(?:_([a-z]{3})_(\d{2}))?_(.+)$", name.split("/")[0])
        if not m:
            continue
        long_, short = texts(ch, d)
        if not (long_ or short):
            continue
        sub = "" if "/" not in name else name.split("/")[1] + " "
        items.append({"n": m[1], "mon": m[2], "day": m[3], "topic": (m[4].replace("_", " ") + " " + sub.strip()).strip(), "key": m[4] + sub,
                      "long": long_, "short": short,
                      "have": int(m[1]) in ids or any(norm(t) in seen for t in (long_, short) if t),
                      "related": m[4].replace("_", " ").lower() in titles or any(
                          difflib.SequenceMatcher(None, t[:300], u[:300]).ratio() >= 0.45
                          for t in (long_, short) if t for u in pool),
                      "force_old": "/" in name or m[4].startswith("Compare")})
    groups = {}
    for it in items:
        groups.setdefault(it["key"], []).append(it)
    add = []
    for its in groups.values():
        its.sort(key=lambda x: x["n"])
        todo = [x for x in its if not x["have"]]
        main = any(x["related"] for x in its)
        for i, x in enumerate(todo):
            plain = not main and i == len(todo) - 1 and not x["force_old"]
            x["title"] = x["topic"] if plain else f"{x['topic']} (old {x['mon'] + ' ' + x['day'] + ', ' if x['mon'] else ''}#{x['n']})"
            if plain or with_old:
                add.append(x)
    add.sort(key=lambda x: x["n"])
    nums = [int(m[1]) for r in existing if (m := re.match(r"S(\d+)$", r.get("A", "")))]
    width = max((len(r.get("A", "")) - 1 for r in existing if re.match(r"S\d+$", r.get("A", ""))), default=3)
    nxt = max(nums, default=0) + 1
    for i, x in enumerate(add):
        x["id"] = f"S{nxt + i:0{width}d}"
    start = max((r["row"] for r in existing), default=1) + 1
    return add, start


def ensure_epic_tab():
    api = sheet.api()
    meta = api.get(spreadsheetId=sheet.SID, fields="sheets(properties(sheetId,title))").execute()["sheets"]
    ids = {s["properties"]["title"]: s["properties"]["sheetId"] for s in meta}
    if "Epic-Mythology" in ids:
        return
    r = api.batchUpdate(spreadsheetId=sheet.SID, body={"requests": [{"addSheet": {"properties": {
        "title": "Epic-Mythology", "gridProperties": {"rowCount": 200, "columnCount": 11}}}}]}).execute()
    new = r["replies"][0]["addSheet"]["properties"]["sheetId"]
    head = api.values().get(spreadsheetId=sheet.SID, range="Health-Decode!A1:J1").execute()["values"]
    api.values().update(spreadsheetId=sheet.SID, range="Epic-Mythology!A1", valueInputOption="RAW", body={"values": head}).execute()
    src = ids["Health-Decode"]
    reqs = [{"copyPaste": {"source": {"sheetId": src, "startRowIndex": 1, "endRowIndex": 2, "startColumnIndex": col, "endColumnIndex": col + 1},
                           "destination": {"sheetId": new, "startRowIndex": 1, "endRowIndex": 200, "startColumnIndex": col, "endColumnIndex": col + 1},
                           "pasteType": "PASTE_DATA_VALIDATION"}} for col in (5, 9)]  # RUN (F) and CHECK (J) dropdowns
    api.batchUpdate(spreadsheetId=sheet.SID, body={"requests": reqs}).execute()


ORIG = {"health": 19, "dark": 29, "zumba": 21, "epic": 0}  # IDs that existed before the import (never renumbered)


def prune():
    api = sheet.api()
    meta = api.get(spreadsheetId=sheet.SID, fields="sheets(properties(sheetId,title))").execute()["sheets"]
    sid = {m["properties"]["title"]: m["properties"]["sheetId"] for m in meta}
    for ch in DIR:
        c = sheet.CHANNELS[ch]
        rs = sheet.rows(ch)
        guard = [c[k] for k in ("long_user", "short_user", "result", "check") if c[k]]
        gone = [r for r in rs if "(old " in r.get("B", "") and not any(r.get(g, "").strip() for g in guard)]
        if gone:
            reqs = [{"deleteDimension": {"range": {"sheetId": sid[c["tab"]], "dimension": "ROWS",
                     "startIndex": r["row"] - 1, "endIndex": r["row"]}}} for r in sorted(gone, key=lambda r: -r["row"])]
            api.batchUpdate(spreadsheetId=sheet.SID, body={"requests": reqs}).execute()
        mine = [r for r in sheet.rows(ch) if (m := re.match(r"S(\d+)$", r.get("A", ""))) and int(m[1]) > ORIG[ch]]
        width = max((len(r["A"]) - 1 for r in mine), default=3)
        for i, r in enumerate(mine, ORIG[ch] + 1):
            if r["A"] != f"S{i:0{width}d}":
                sheet.api().values().update(spreadsheetId=sheet.SID, range=f"{c['tab']}!A{r['row']}", valueInputOption="RAW",
                                            body={"values": [[f"S{i:0{width}d}"]]}).execute()
        print(f"{ch}: removed {len(gone)} old rows, {len(mine)} imported rows kept")


def main(write, with_old=False):
    for ch in DIR:
        add, start = plan(ch, with_old)
        print(f"{ch}: {len(add)} new rows from row {start}")
        for x in add[:200]:
            print("   ", x["id"], x["title"][:70], f"long={len(x['long'].split())}w short={len(x['short'].split())}w")
        if write and add:
            if ch == "epic":
                ensure_epic_tab()
            c = sheet.CHANNELS[ch]
            vals = [[x["id"], x["title"], "", x["short"], "DONE"] if ch == "zumba"
                    else [x["id"], x["title"], "", x["long"], x["short"], "DONE"] for x in add]
            last = "E" if ch == "zumba" else "F"
            sheet.grow(c["tab"], start + len(add) + 30)
            sheet.api().values().update(spreadsheetId=sheet.SID, range=f"{c['tab']}!A{start}:{last}{start + len(add) - 1}",
                                        valueInputOption="RAW", body={"values": vals}).execute()
            print(f"   written to {c['tab']}")


if __name__ == "__main__":
    # old layout (column A = ID): the tabs have no ID column since 2026-12-12, so this one-off tool must be rewritten before reuse
    sys.exit("import_scripts.py is retired: the sheet has no ID column any more (Topic = NNN_<title>). Rewrite it first.")
    prune() if "--prune" in sys.argv else main("--write" in sys.argv, "--with-old" in sys.argv)
