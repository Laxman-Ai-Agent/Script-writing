"""Script-Library tab: one row per script folder of every channel, with ALL the text (long, short, other versions, facts).

  python -X utf8 script-system/library.py          rebuild the tab "Script-Library" (own tab: clears + rewrites it, never
                                                   touches the channel tabs or their user columns)
  python -X utf8 script-system/library.py selftest

Columns: A Channel | B Title (folder name) | C Last modified | D Long script | E Short script | F Other versions |
         G Facts | H Long words | I Short words | J Folder
"""
import datetime, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAB = "Script-Library"
CHANNELS = ["health-decode", "zumba-fitness", "dark-world", "epic-mythology"]
HEAD = ["Channel", "Title", "Last modified", "Long script", "Short script", "Other versions", "Facts",
        "Long words", "Short words", "Folder"]
LIMIT = 49000  # Google Sheets cell limit is 50000 characters


def read(p):
    return p.read_text(encoding="utf-8", errors="replace").strip()


def cut(s):
    return s if len(s) <= LIMIT else s[:LIMIT] + "\n...[cut: cell limit]"


def pick(d, *names):
    for n in names:
        if (d / n).is_file():
            return n, read(d / n)
    return None, ""


def row(ch, d, title):
    ln, long_ = pick(d, "script.txt", "fixed-long.txt")
    sn, short = pick(d, "short.txt", "fixed-short.txt")
    used = {ln, sn, "facts.md"}
    others = [f"=== {f.name} ===\n{read(f)}" for f in sorted(d.iterdir())
              if f.is_file() and f.name not in used and f.suffix in (".txt", ".json", ".md")]
    texts = [f for f in d.iterdir() if f.is_file()]
    mt = max((f.stat().st_mtime for f in texts), default=0)
    facts = read(d / "facts.md") if (d / "facts.md").is_file() else ""
    return [ch, title, datetime.datetime.fromtimestamp(mt).strftime("%Y-%m-%d"), cut(long_), cut(short),
            cut("\n\n".join(others)), cut(facts), len(long_.split()), len(short.split()), f"{ch}/scripts/{title}"]


def collect():
    out = []
    for ch in CHANNELS:
        base = HERE / ch / "scripts"
        for d in sorted(p for p in base.iterdir() if p.is_dir()):
            subs = [s for s in sorted(d.iterdir()) if s.is_dir()]
            has_files = any(f.is_file() for f in d.iterdir())
            if subs and not has_files:  # container folder (e.g. Revise-Batch/S005): one row per subfolder
                out += [row(ch, s, f"{d.name}/{s.name}") for s in subs]
            else:
                out.append(row(ch, d, d.name))
        for f in sorted(p for p in base.iterdir() if p.is_file()):  # loose file (e.g. pending log notes)
            out.append([ch, f.name, datetime.datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d"),
                        "", "", cut(read(f)), "", 0, 0, f"{ch}/scripts/{f.name}"])
    return out


def push(rows):
    sys.path.insert(0, str(HERE))
    import sheet
    api = sheet.api()
    meta = api.get(spreadsheetId=sheet.SID, fields="sheets(properties(sheetId,title))").execute()
    sid = next((s["properties"]["sheetId"] for s in meta["sheets"] if s["properties"]["title"] == TAB), None)
    if sid is None:
        r = api.batchUpdate(spreadsheetId=sheet.SID, body={"requests": [{"addSheet": {"properties": {
            "title": TAB, "gridProperties": {"frozenRowCount": 1, "rowCount": len(rows) + 50, "columnCount": 12}}}}]}).execute()
        sid = r["replies"][0]["addSheet"]["properties"]["sheetId"]
    sheet.grow(TAB, len(rows) + 21)
    api.values().clear(spreadsheetId=sheet.SID, range=TAB).execute()
    api.values().update(spreadsheetId=sheet.SID, range=f"{TAB}!A1", valueInputOption="RAW",
                        body={"values": [HEAD] + rows}).execute()
    widths = [110, 230, 100, 320, 320, 220, 220, 80, 80, 260]
    reqs = [{"updateDimensionProperties": {"range": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": i, "endIndex": i + 1},
                                           "properties": {"pixelSize": w}, "fields": "pixelSize"}} for i, w in enumerate(widths)]
    reqs.append({"repeatCell": {"range": {"sheetId": sid, "startRowIndex": 0, "endRowIndex": 1},
                                "cell": {"userEnteredFormat": {"textFormat": {"bold": True}}}, "fields": "userEnteredFormat.textFormat.bold"}})
    reqs.append({"updateSheetProperties": {"properties": {"sheetId": sid, "gridProperties": {"frozenRowCount": 1}},
                                           "fields": "gridProperties.frozenRowCount"}})
    api.batchUpdate(spreadsheetId=sheet.SID, body={"requests": reqs}).execute()


def selftest():
    rows = collect()
    assert rows and all(len(r) == len(HEAD) for r in rows)
    assert all(len(str(c)) <= LIMIT + 40 for r in rows for c in r)
    assert {r[0] for r in rows} >= {"health-decode", "dark-world", "zumba-fitness"}
    print("selftest ok", len(rows), "rows")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
    else:
        rows = collect()
        push(rows)
        print(f"{TAB}: {len(rows)} rows written")
