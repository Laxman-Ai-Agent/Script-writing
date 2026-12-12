"""Split a script folder into voice-ready parts (no API call).

Usage: python -X utf8 script-system/parts.py <script folder>
       python -X utf8 script-system/parts.py merge <script folder>   (reverse: the 11labs parts, edited by hand, are joined
                                    back into 16x9/script.txt / 9x16/short.txt; tts.py does this after converting audio)
  16x9/script.txt -> 16x9/11labs/long_01.txt ...  whole paragraphs, each part 500-1000 chars
  9x16/short.txt  -> 9x16/11labs/short_1.txt, short_2.txt  two parts, cut at the paragraph nearest the middle
A channel without a long script (Zumba = Short only) just gets 9x16/. Re-running replaces the old part .txt files
(never the .mp3 files tts.py put beside them). The script folder itself holds only facts.md; the merged audio
the user makes goes in 16x9 / 9x16 (not in 11labs).
"""
import math, re, sys, time
from pathlib import Path

LO, HI = 500, 1000  # user 2026-12-12: parts of 500-1000 characters (applies to splits made from now on)


def sentences(p):
    return [s for s in re.split(r"(?<=[.?!…])\s+", p) if s]


def units(text, limit, need=1):
    """[(text, paragraph no.)]: whole paragraphs; a paragraph over limit (or too few paragraphs for `need`) falls back to sentences."""
    ps = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    if len(ps) < need:
        return [(s, i) for i, p in enumerate(ps) for s in sentences(p)]
    return [(s, i) for i, p in enumerate(ps) for s in (sentences(p) if len(p) > limit else [p])]


def join(us):
    """Sentences of one original paragraph stay in one paragraph (space); a blank line only where the script had one."""
    out = us[0][0]
    for prev, cur in zip(us, us[1:]):
        out += ("\n\n" if cur[1] != prev[1] else " ") + cur[0]
    return out


def cut(us, k):
    """k parts at unit boundaries closest to equal size (cumulative length nearest i*total/k)."""
    k = max(1, min(k, len(us)))  # fewer units than parts (a one-sentence Short): fewer parts, never a crash
    if not us:
        return [""]
    total, acc, run = sum(len(u[0]) for u in us), [], 0
    for u in us:
        run += len(u[0])
        acc.append(run)
    cuts, prev = [], 0
    for i in range(1, k):
        want = total * i / k
        j = min(range(prev, len(us) - (k - i)), key=lambda j: abs(acc[j] - want))
        cuts.append(j + 1)
        prev = j + 1
    b = [0] + cuts + [len(us)]
    return [join(us[b[i]:b[i + 1]]) for i in range(k)]


def split_long(text):
    us = units(text, HI)
    k = max(1, math.ceil(len(text) / HI))
    while k < len(us):
        ps = cut(us, k)
        if all(LO <= len(p) <= HI for p in ps) or k == len(us):
            return ps
        k += 1
    return cut(us, min(k, len(us)))


def split_short(text):
    return cut(units(text, 10**9, need=2), 2)


def write(d, names, parts):
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob(names.format("*")):
        old.unlink()
    for i, p in enumerate(parts, 1):
        (d / names.format(f"{i:02d}" if "long" in names else i)).write_text(p + "\n", encoding="utf-8")
    return [len(p) for p in parts]


def main(folder, only=None):
    """only = e.g. ["16x9"]: cut just those formats (the other 11labs folder, maybe hand-edited, stays untouched)."""
    folder = Path(folder)
    for fname, sub, names, fn in (("script.txt", "16x9", "long_{}.txt", split_long),
                                  ("short.txt", "9x16", "short_{}.txt", split_short)):
        f = folder / sub / fname
        if f.exists() and (only is None or sub in only):
            print(f"{sub}/11labs: {write(folder / sub / '11labs', names, fn(f.read_text(encoding='utf-8')))}")


def merge(sub):
    """sub = the 16x9 or 9x16 folder: join all 11labs parts (in number order, blank line between) into its main script.
    Old main script is saved in dashboard/backups/merge/<time>/. Returns True when the main script changed."""
    sub = Path(sub)
    main_f = sub / ("script.txt" if sub.name == "16x9" else "short.txt")
    ps = sorted((p for p in (sub / "11labs").glob("*.txt") if re.fullmatch(r"(long_\d+|short_\d+)", p.stem)),
                key=lambda p: int(re.search(r"\d+", p.stem)[0]))
    if not ps:
        return False
    text = "\n\n".join(p.read_text(encoding="utf-8").strip() for p in ps) + "\n"
    old = main_f.read_text(encoding="utf-8") if main_f.exists() else ""
    if re.sub(r"\s+", " ", old).strip() == re.sub(r"\s+", " ", text).strip():
        return False
    if old:
        bk = Path(__file__).parent / "dashboard" / "backups" / "merge" / time.strftime("%Y%m%d-%H%M%S")
        bk.mkdir(parents=True, exist_ok=True)
        (bk / f"{sub.parent.name[:3]}_{sub.name}_{main_f.name}").write_text(old, encoding="utf-8")
    main_f.write_text(text, encoding="utf-8")
    return True


if __name__ == "__main__":
    if sys.argv[1:2] == ["merge"] and len(sys.argv) > 2:
        for s in ("16x9", "9x16"):
            if (Path(sys.argv[2]) / s / "11labs").exists():
                print(s, "main script updated" if merge(Path(sys.argv[2]) / s) else "unchanged")
        sys.exit()
    import tempfile
    t = Path(tempfile.mkdtemp()) / "16x9"
    (t / "11labs").mkdir(parents=True)
    for n, x in (("long_02", "రెండు."), ("long_01", "ఒకటి."), ("long_10", "పది.")):
        (t / "11labs" / f"{n}.txt").write_text(x + "\n", encoding="utf-8")
    (t / "script.txt").write_text("పాతది\n", encoding="utf-8")
    assert merge(t) and (t / "script.txt").read_text(encoding="utf-8") == "ఒకటి.\n\nరెండు.\n\nపది.\n" and not merge(t)
    t = "\n\n".join("అ ఆ ఇ. " * (20 + 7 * i % 40) for i in range(14))
    ps = split_long(t)
    assert len(ps) > 1 and all(LO <= len(p) <= HI for p in ps), [len(p) for p in ps]
    assert len(split_short("ఒకటి.\n\nరెండు.\n\nమూడు.\n\nనాలుగు.")) == 2 and len(split_short("ఒకటి. రెండు. మూడు.")) == 2
    assert split_short("ఒక్కటే వాక్యం ఇది.") == ["ఒక్కటే వాక్యం ఇది."] and split_short("") == [""]
    one = "అ ఆ ఇ. " * 500  # one 3500-char paragraph: parts are cut at sentences but stay single paragraphs
    assert all("\n" not in p for p in split_long(one)) and len(split_long(one)) > 1
    assert split_long("మొదటి.\n\n" + one)[0].count("\n\n") <= 1
    main(sys.argv[1]) if len(sys.argv) > 1 else sys.exit(__doc__)
