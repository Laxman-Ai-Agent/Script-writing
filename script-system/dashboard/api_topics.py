"""Trending Topics: tab "Trending" (A Channel | B Topic | C Notes | D Added | E Sent). Last 10 per channel shown.
Generate = new row in the channel tab with RUN=START; watcher.py picks it up like any other START row."""
import time

from store import LOCK, Bad, append, backup, cell, delete_row, next_id, sheet, values, write

TAB = "Trending"
HEAD = ["Channel", "Topic", "Notes", "Added", "Sent"]
LAST = 10


def _ensure_tab():
    titles = [s["properties"]["title"] for s in sheet.api().get(spreadsheetId=sheet.SID, fields="sheets.properties")
              .execute()["sheets"]]
    if TAB not in titles:
        sheet.api().batchUpdate(spreadsheetId=sheet.SID, body={"requests": [{"addSheet": {"properties": {
            "title": TAB, "gridProperties": {"rowCount": 50, "columnCount": len(HEAD), "frozenRowCount": 1}}}}]}).execute()
        write(TAB, 1, dict(zip("ABCDE", HEAD)))


def last_for(rows, ch, n=LAST):
    """rows = raw tab values incl. header -> newest n topics of channel ch, with sheet row numbers."""
    mine = [{"row": i, "topic": (r + [""] * 5)[1], "notes": (r + [""] * 5)[2], "added": (r + [""] * 5)[3],
             "sent": (r + [""] * 5)[4]} for i, r in enumerate(rows[1:], start=2) if r and r[0] == ch]
    return mine[::-1][:n]


def _text(b, key):
    v = (b.get(key) or "").strip()
    if key == "topic" and not v:
        raise Bad("Topic is empty")
    return v


def list_topics(q):
    _ensure_tab()
    return last_for(values(TAB), q["ch"])


def add_topic(b):
    if b["ch"] not in ("health", "dark", "zumba", "names", "deep"):
        raise Bad("unknown channel")
    with LOCK:
        _ensure_tab()
        backup(TAB)
        append(TAB, {"A": b["ch"], "B": _text(b, "topic"), "C": _text(b, "notes"), "D": time.strftime("%Y-%m-%d %H:%M")})
    return {"ok": True}


def edit_topic(b):
    with LOCK:
        if cell(TAB, b["row"], "B").strip() != b["old_topic"].strip():
            raise Bad("Row changed in the sheet since the page loaded. Refresh and try again.")
        backup(TAB)
        write(TAB, b["row"], {"B": _text(b, "topic"), "C": _text(b, "notes")})
    return {"ok": True}


def delete_topic(b):
    with LOCK:
        backup(TAB)
        delete_row(TAB, b["row"], "B", b["topic"])
    return {"ok": True}


def generate(b):
    """Topic -> new channel-tab row (topic cell NNN_<topic> with the next serial, RUN=START). Marks the topic row Sent with that ID."""
    ch = b["ch"]
    c = sheet.CHANNELS.get(ch) if ch in ("health", "dark", "zumba", "names", "deep") else None
    if not c:
        raise Bad("unknown channel")
    with LOCK:
        if cell(TAB, b["row"], "B").strip() != b["topic"].strip():
            raise Bad("Row changed in the sheet since the page loaded. Refresh and try again.")
        sid = next_id([sheet.topic(ch, r) for r in sheet.rows(ch)])
        backup(c["tab"])
        append(c["tab"], {c["topic"]: f"{sid}_{b['topic'].strip()}", c["extra"]: (b.get("notes") or "").strip(), c["run"]: "START"})
        write(TAB, b["row"], {"E": sid})
    return {"ok": True, "id": sid}


ROUTES = {
    ("GET", "/api/topics"): list_topics,
    ("POST", "/api/topics"): add_topic,
    ("PUT", "/api/topics"): edit_topic,
    ("DELETE", "/api/topics"): delete_topic,
    ("POST", "/api/topics/generate"): generate,
}

if __name__ == "__main__":
    rows = [HEAD, ["dark", "a"], ["health", "b"]] + [["dark", f"t{i}", "", "", ""] for i in range(12)]
    got = last_for(rows, "dark")
    assert len(got) == 10 and got[0]["topic"] == "t11" and got[0]["row"] == 15, got[0]
    assert last_for(rows, "health")[0] == {"row": 3, "topic": "b", "notes": "", "added": "", "sent": ""}
    print("topics selftest OK")
