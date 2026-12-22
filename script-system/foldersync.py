"""Sheet = final data (user, 2026-12-12): makes every script folder equal to its sheet row.

  python -X utf8 script-system/foldersync.py [health|zumba|dark|names|deep] [--dry] [--force]   (no channel = all)
  --force = the sheet wins on conflicts too (hand-edited file overwritten, local text deleted where the sheet cell
            is empty); the old file is always backed up first. One-off use after the user decided; watcher never forces.
  watcher.py runs it every poll, so a change in the Google Sheet reaches the folder within about a minute.

Per row (found by the number at the start of column A "NNN_<title>", folder NNN_*):
  - text:   sheet long / short columns (user edit wins) -> 16x9/script.txt / 9x16/short.txt; the old file is copied to
            dashboard/backups/foldersync/<time>/ first; a missing folder is created
  - title:  column A (Topic) = the folder name; folder is renamed to NNN_<title> (the sheet keeps ":" and "?", the folder drops them)
  - merge:  a NEW or changed .mp3 directly in 16x9 / 9x16 (the user's merged audio) = the 11labs parts are joined back into
            16x9/script.txt / 9x16/short.txt (parts.merge), and that text then goes to the sheet like any folder edit
  - parts:  only a MISSING 16x9/11labs or 9x16/11labs is created (parts.py); existing parts are never touched (user edits them by hand)
Folder edited by hand while the sheet is untouched since the last sync (user 2026-12-12): the folder text is written
into the sheet cell (old sheet text saved in dashboard/backups/foldersync/<time>/) and the parts are rebuilt.
Sheet AND folder both changed (or no earlier sync): the one edited LAST wins (user 2026-12-21, latest(); loser backed up).
Only a local text whose sheet cell is empty stays a CONFLICT (nothing deleted). Folders without a sheet row = orphan.
"""
import hashlib, json, re, shutil, sys, time
from pathlib import Path

import parts
import sheet

HERE = Path(__file__).parent
STATE = HERE / "dashboard" / "backups" / "foldersync_state.json"
BAK = HERE / "dashboard" / "backups" / "foldersync"
BAD = re.compile(r'[<>:"/\\|?*‌‍​\x00-\x1f]')
MAX_TITLE = 150
RENAME = {"dark", "health", "zumba", "names", "deep"}


def norm(t):
    return re.sub(r"\s+", " ", t or "").strip()


def digest(t):
    return hashlib.sha1(norm(t).encode("utf-8")).hexdigest()


def title(b):
    return re.sub(r"\s+", " ", BAD.sub("", b or "")).strip(" .")


def decide(s, local, base):
    """sheet text, local text (None = no file), digest after the last sync (None = never synced)."""
    if not norm(s):
        return "skip" if local is None else "conflict"
    if local is None:
        return "write"
    if norm(s) == norm(local):
        return "same"
    if base is not None and digest(local) == base:
        return "write"  # sheet changed, folder untouched
    if base is not None and digest(s) == base:
        return "push"   # folder edited by hand, sheet untouched since the last sync -> the folder text goes to the sheet
    return "conflict"   # both changed (or never synced): latest() picks the winner


def latest(local_mtime, sheet_seen):
    """Conflict (user 2026-12-21): the text edited LAST is final. Sheet edit time = when sync first saw that sheet
    text (0 = before tracking began, so the folder wins); precision = one sync interval (15 min)."""
    return "push" if local_mtime > sheet_seen else "write"


def sync_channel(ch, state, dry=False, force=False):
    out = {"written": [], "merged": [], "pushed": [], "latest": [], "renamed": [], "created": [], "conflict": [], "forced": [], "orphan": []}
    base = HERE / sheet.FOLDERS[ch] / "scripts"
    stamp = time.strftime("%Y%m%d-%H%M%S")
    known = set()
    for r in sheet.rows(ch):
        n = sheet.num(sheet.topic(ch, r))  # no ID column: the number is the prefix of column A "NNN_<title>"
        if n is None or "(old " in sheet.topic(ch, r):
            continue
        sid = f"{n:03d}"
        known.add(n)
        t = sheet.final_text(ch, r)
        d = sheet.local_dir(ch, sid)
        name = title(sheet.plain_topic(ch, r))
        if d is None:
            if not (t["long"] or t["short"]):
                continue
            d = base / f"{n:03d}_{(name or sid)[:MAX_TITLE].rstrip()}"
            out["created"].append(d.name)
            if not dry:
                d.mkdir(parents=True, exist_ok=True)
        elif ch in RENAME and 0 < len(name) <= MAX_TITLE and d.name != f"{n:03d}_{name}" and not (base / f"{n:03d}_{name}").exists():
            out["renamed"].append(f"{d.name} -> {n:03d}_{name}")
            if not dry:
                d = d.rename(base / f"{n:03d}_{name}")
        changed = False
        for sub in ("16x9", "9x16"):  # user merged the mp3s and put the merged mp3 in 16x9 / 9x16: the (hand-edited) 11labs parts
            mp3s = list((d / sub).glob("*.mp3"))  # become the main script now; the push below sends it to the sheet
            if mp3s and not dry:
                mk, mt = f"{ch}/{sid}/{sub}/merged-mp3", str(max(int(p.stat().st_mtime) for p in mp3s))
                if state.get(mk) != mt:
                    state[mk] = mt
                    if parts.merge(d / sub):
                        out["merged"].append(f"{sid} {sub}: parts -> main script")
        for kind, fn in sheet.FILES.items():
            f, key = d / fn, f"{ch}/{sid}/{Path(fn).name}"  # state keys keep the bare file name (script.txt / short.txt)
            local = f.read_text(encoding="utf-8") if f.exists() else None
            act = decide(t[kind], local, state.get(key))
            sk, sd = key + "@sheet", digest(t[kind])  # when did this sheet text first appear? (for latest())
            if not isinstance(state.get(sk), dict) or state[sk].get("d") != sd:
                state[sk] = {"d": sd, "t": time.time() if isinstance(state.get(sk), dict) else 0}
            if act == "conflict" and not force and norm(t[kind]) and local is not None:
                act = latest(f.stat().st_mtime, state[sk]["t"])
                out["latest"].append(f"{sid} {fn} ({'folder' if act == 'push' else 'sheet'} edited last)")
            if act == "same":
                state[key] = digest(local)
            elif act == "push":  # user edited the folder file: it becomes the sheet text (old sheet text backed up first)
                out["pushed"].append(f"{sid} {fn} (folder -> sheet)")
                if not dry:
                    (BAK / stamp).mkdir(parents=True, exist_ok=True)
                    (BAK / stamp / f"{ch}_{sid}_{Path(fn).name}.sheet-before.txt").write_text(t[kind], encoding="utf-8")
                    sheet.put(ch, r["row"], {sheet.CHANNELS[ch][kind]: local.strip()})
                    state[key] = digest(local)
                    changed = True
            elif act == "conflict" and force:
                out["forced"].append(f"{sid} {fn} ({'deleted, sheet empty' if not norm(t[kind]) else 'overwritten'})")
                if not dry:
                    (BAK / stamp).mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, BAK / stamp / f"{ch}_{sid}_{Path(fn).name}")
                    if norm(t[kind]):
                        f.write_text(t[kind].strip() + "\n", encoding="utf-8")
                        state[key] = digest(t[kind])
                    else:
                        f.unlink()
                        state.pop(key, None)
                    changed = True
            elif act == "conflict":
                out["conflict"].append(f"{sid} {fn} ({'sheet empty' if not norm(t[kind]) else 'edited by hand / never synced'})")
            elif act == "write" and not dry:
                if local is not None:
                    (BAK / stamp).mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, BAK / stamp / f"{ch}_{sid}_{Path(fn).name}")
                f.parent.mkdir(exist_ok=True)
                f.write_text(t[kind].strip() + "\n", encoding="utf-8")
                state[key] = digest(t[kind])
                out["written"].append(f"{sid} {fn}")
                changed = True
            elif act == "write":
                out["written"].append(f"{sid} {fn}")
        # 11labs parts are the user's to edit by hand (user 2026-12-12): sync only creates a MISSING 11labs folder; the
        # generate step (SKILL: parts.py) is what refreshes parts with the final text.
        missing = [sub for sub, fn in (("16x9", "script.txt"), ("9x16", "short.txt"))
                   if (d / sub / fn).exists() and not (d / sub / "11labs").exists()]
        if missing and not dry:
            try:
                parts.main(d, only=missing)
            except Exception as e:  # one bad text must not stop the whole sync (it used to repeat every poll)
                out.setdefault("errors", []).append(f"{sid} parts: {e}")  # 16x9/11labs/long_NN.txt + 9x16/11labs/short_N.txt, automatic after every text change
    out["orphan"] = [p.name for p in sorted(base.iterdir()) if p.is_dir() and not (re.match(r"(\d{3})_", p.name) and int(p.name[:3]) in known)]
    return out


def run(channels=("health", "zumba", "dark", "names", "deep"), dry=False, force=False):
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    res = {ch: sync_channel(ch, state, dry, force) for ch in channels}
    if not dry:
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=0), encoding="utf-8")
    return res


def selftest():
    assert decide("a", None, None) == "write" and decide("", None, None) == "skip"
    assert decide("", "x", None) == "conflict" and decide("a  b", "a b\n", None) == "same"
    assert decide("new", "old", digest("old")) == "write"      # sheet changed, local untouched
    assert decide("new", "old edited", digest("old")) == "conflict"  # local edited by hand
    assert decide("new", "old", None) == "conflict"            # never synced: do not guess
    assert decide("old", "my edit", digest("old")) == "push"   # folder edited by hand, sheet untouched: folder -> sheet
    assert decide("sheet edit", "my edit", digest("old")) == "conflict"  # both changed
    assert title('Why? A:B "x"  ') == "Why AB x"
    assert latest(200, 100) == "push" and latest(100, 200) == "write" and latest(5, 0) == "push"
    print("selftest OK")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        selftest()
    else:
        chs = tuple(x for x in a if x in sheet.FOLDERS) or ("health", "zumba", "dark", "names", "deep")
        for ch, o in run(chs, "--dry" in a, "--force" in a).items():
            print(f"[{ch}]", {k: (v if k != "orphan" else v) for k, v in o.items() if v} or "in sync")
