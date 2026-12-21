"""Channel tab as a grid, same columns and dropdowns as the Google Sheet: read, write one cell, add row, delete row,
plus the rule check for the cell editor. Writing RUN/CHECK = START works exactly like picking it in the sheet
(watcher.py picks it up)."""
from store import LOCK, Bad, append, backup, busy, cell, delete_row, next_id, sheet, values
import check  # noqa: E402  script-system/check.py (store.py puts script-system on sys.path)

COLS = [chr(c) for c in range(ord("A"), ord("Z") + 1)]


def _conf(ch):
    if ch not in ("health", "dark", "zumba", "names", "deep"):
        raise Bad(f"unknown channel {ch!r}")
    return sheet.CHANNELS[ch]


def dropdowns(tab):
    """{col: [options]} from the sheet's own data validation on row 2 (RUN, CHECK ...)."""
    g = sheet.api().get(spreadsheetId=sheet.SID, ranges=[f"{tab}!A2:Z2"],
                        fields="sheets(data(rowData(values(dataValidation))))").execute()
    vals = (g["sheets"][0]["data"][0].get("rowData") or [{}])[0].get("values", [])
    out = {}
    for i, v in enumerate(vals):
        cond = (v.get("dataValidation") or {}).get("condition", {})
        if cond.get("type") == "ONE_OF_LIST":
            out[COLS[i]] = [x.get("userEnteredValue", "") for x in cond.get("values", [])]
    return out


def shape(raw):
    """Raw tab values -> (headers, rows): width = widest of header / data, fully empty rows dropped."""
    width = max([len(r) for r in raw] + [1])
    head = (raw[0] if raw else []) + [""] * width
    rows = [{"row": i, "cells": (r + [""] * width)[:width]}
            for i, r in enumerate(raw[1:], start=2) if any(str(x).strip() for x in r)]
    return head[:width], rows


def grid(q):
    c = _conf(q["ch"])
    headers, rows = shape(values(c["tab"]))
    return {"tab": c["tab"], "cols": COLS[:len(headers)], "headers": headers, "rows": rows,
            "dropdowns": dropdowns(c["tab"])}


def _sync_local(ch, c, row, sid, col):
    """A script cell changed: keep the local script.txt / short.txt equal to the final text (user edit wins)."""
    for kind in ("long", "short"):
        if col in (c[kind], c[f"{kind}_user"]) and c[kind]:
            user = cell(c["tab"], row, c[f"{kind}_user"])
            sheet.save_local(ch, sid, kind, user or cell(c["tab"], row, c[kind]))


def write_cell(b):
    ch, row, col = b["ch"], int(b["row"]), b["col"]
    c = _conf(ch)
    if col not in COLS:
        raise Bad("bad column")
    with LOCK:
        if row < 2 or cell(c["tab"], row, "A").strip() != b["id"].strip():
            raise Bad("Row changed in the sheet since the page loaded. Refresh and try again.")
        backup(c["tab"])
        sheet.api().values().update(spreadsheetId=sheet.SID, range=f"{c['tab']}!{col}{row}",
                                    valueInputOption="RAW", body={"values": [[b["value"]]]}).execute()
    sid = b["value"] if col == "A" else b["id"]
    _sync_local(ch, c, row, sid, col)
    return {"ok": True}


def add_row(b):
    c = _conf(b["ch"])
    with LOCK:
        sid = next_id([sheet.topic(b["ch"], r) for r in sheet.rows(b["ch"])])
        backup(c["tab"])
        row = append(c["tab"], {"A": sid + "_"})  # topic column starts with the serial number; type the title after it
    return {"ok": True, "id": sid, "row": row}


def delete(b):
    """Removes the sheet row only; the local script folder stays (one folder per topic, never auto-deleted)."""
    c = _conf(b["ch"])
    with LOCK:
        if busy(b["ch"]):
            raise Bad("A RUN/CHECK is START or RUNNING in this tab. Delete after it finishes (rows would shift under it).")
        backup(c["tab"])
        delete_row(c["tab"], int(b["row"]), "A", b["id"])
    return {"ok": True}


def rule_check(b):
    """check.py rules (06-banned-words.md read live) on unsaved text."""
    _conf(b["ch"])
    words = len(b["text"].split())
    return {"problems": check.check(b["ch"], b["text"]), "words": words,
            "minutes": round(words / check.WORDS_PER_MIN, 1)}


ROUTES = {
    ("GET", "/api/grid"): grid,
    ("PUT", "/api/cell"): write_cell,
    ("POST", "/api/row"): add_row,
    ("DELETE", "/api/row"): delete,
    ("POST", "/api/check"): rule_check,
}

if __name__ == "__main__":
    h, r = shape([["ID", "Topic"], ["S1", "a", "extra"], [], ["", " "], ["S2"]])
    assert h == ["ID", "Topic", ""] and [x["row"] for x in r] == [2, 5] and r[1]["cells"] == ["S2", "", ""], (h, r)
    print("grid selftest OK")
