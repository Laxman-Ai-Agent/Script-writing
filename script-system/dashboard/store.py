"""Shared Google Sheet access for the dashboard: one write lock, a JSON backup of the tab before every write."""
import functools, json, re, sys, threading, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sheet  # noqa: E402  (reuse the project's connector: SID, api(), rows(), CHANNELS, grow())

# one client + token for the server's life (token refreshes itself); was a new login per call = slow.
# Safe because server.py is single-threaded.
sheet.api = functools.cache(sheet.api)

BACKUPS = Path(__file__).parent / "backups"
KEEP = 50  # backups kept per tab
LOCK = threading.Lock()  # ponytail: one global write lock, fine for a single-user localhost dashboard
CHANNELS = {"health": "Health Decode", "dark": "The Dark World", "zumba": "Zumba Fitness", "names": "Behind The Names", "deep": "Deep Think"}


class Bad(Exception):
    """Request error shown to the user (HTTP 400/409)."""


def values(tab):
    return sheet.api().values().get(spreadsheetId=sheet.SID, range=f"{tab}!A1:Z").execute().get("values", [])


def backup(tab):
    BACKUPS.mkdir(exist_ok=True)
    f = BACKUPS / f"{tab}_{time.strftime('%Y%m%d-%H%M%S')}_{time.time_ns() % 10**6:06d}.json"
    f.write_text(json.dumps(values(tab), ensure_ascii=False), encoding="utf-8")
    for old in sorted(BACKUPS.glob(f"{tab}_*.json"))[:-KEEP]:
        old.unlink()
    return f


def sheet_id(tab):
    for s in sheet.api().get(spreadsheetId=sheet.SID, fields="sheets.properties").execute()["sheets"]:
        if s["properties"]["title"] == tab:
            return s["properties"]["sheetId"]
    return None


def cell(tab, row, col):
    v = sheet.api().values().get(spreadsheetId=sheet.SID, range=f"{tab}!{col}{row}").execute().get("values", [[""]])
    return v[0][0] if v and v[0] else ""


def write(tab, row, cells):
    """cells = {col: value}; caller holds LOCK and has made the backup."""
    data = [{"range": f"{tab}!{c}{row}", "values": [[v]]} for c, v in cells.items()]
    sheet.api().values().batchUpdate(spreadsheetId=sheet.SID, body={"valueInputOption": "RAW", "data": data}).execute()


def delete_row(tab, row, col, expect):
    """Delete sheet row only if column `col` still holds `expect` (stale page / shifted rows never delete the wrong row)."""
    if cell(tab, row, col).strip() != expect.strip():
        raise Bad("Row changed in the sheet since the page loaded. Refresh and try again.")
    sheet.api().batchUpdate(spreadsheetId=sheet.SID, body={"requests": [{"deleteDimension": {"range": {
        "sheetId": sheet_id(tab), "dimension": "ROWS", "startIndex": row - 1, "endIndex": row}}}]}).execute()


def append(tab, cells):
    """Write cells {col: value} into the first row after the data; returns the row number."""
    row = len(values(tab)) + 1
    sheet.grow(tab, row)
    write(tab, row, cells)
    return row


def next_id(topics):
    """Topic cells ['001_a', '007_b'] -> '008' (next 3-digit serial; there is no ID column, the number is the topic's prefix)."""
    return f"{sheet.next_num(topics):03d}"


def busy(ch):
    """True while the watcher may be writing to this tab by row number (deleting a row then would shift its target)."""
    c = sheet.CHANNELS[ch]
    return any(r.get(c["run"]) in ("START", "RUNNING", "SOLVE") or r.get(c["check"]) in ("START", "RUNNING", "FIX", "FIX ALL", "CHECK", "CHECKING")
               for r in sheet.rows(ch))


def selftest():
    assert next_id(["001_a", "007_b", "x"]) == "008"
    assert next_id([]) == "001"
    print("store selftest OK")


if __name__ == "__main__":
    selftest()
