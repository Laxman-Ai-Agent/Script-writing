"""Rule checker for finished scripts. Banned words are read live from the channel's 06-banned-words.md,
so a word added there is enforced at once (no second list to keep in sync).

Usage:  python script-system/check.py <health|zumba|dark|names|deep> <script.txt> [...]   exit 1 on any problem
        (a file whose name contains "short" is checked as a Short: Dark World Short must have NO opinion)
        python script-system/check.py facts <facts.md>     health/zumba: every claim with a number needs 2 sources
        python script-system/check.py selftest
"""
import re, sys
from pathlib import Path

RULES = Path(__file__).parent  # each channel folder sits next to this file
FOLDER = {"health": "health-decode", "zumba": "zumba-fitness", "dark": "dark-world", "names": "behind-the-names", "deep": "deep-think"}
WHO = r"డబ్ల్యూ\. హెచ్\. ఓ\.|ఐ\. సి\. ఎం\. ఆర్\.|సి\. డి\. సి\.|ఎన్\. ఐ\. హెచ్\."  # 04 Module 7: initialisms = Telugu letters + ". "
CITE = {"health": WHO, "zumba": WHO + r"|ఏ\. సి\. ఎస్\. ఎం\."}
NO_OPINION = r"నాకు అనిపి|నా దృష్టిలో|నా అభిప్రాయం|నా ఊహ|నా ఉద్దేశంలో"  # health + zumba: narrator opinion never (user, 2026-12-12)
OPINION = {"dark": r"నాకు అనిపి|నా దృష్టిలో|నా అభిప్రాయం|నా ఊహ",  # long: own opinion mandatory (2026-12-07); short: none (2026-12-11)
           "names": r"(?i)\b(I think|I believe|I feel|in my view|in my opinion|to me,|for me,|my take)"}
OPINION["deep"] = OPINION["names"]
ENGLISH = {"names", "deep"}  # Deep Think too (2026-12-21)  # Behind The Names narration is English (user 2026-12-21): Telugu-script checks skipped
MAX_WORDS = 22       # one sentence = one TTS breath; existing scripts: p99 = 20 words (2026-12-06)
WORDS_PER_MIN = 150  # estimate; recalibrate from a real recording
SHORT_WORDS = (150, 250)  # user 2026-12-12: every NEW Short (04 Module 6); existing Shorts left as they are
LONG_WORDS = {"names": (450, 1200)}  # Behind The Names long = 3-8 minutes at ~150 words/min (user 2026-12-21)


def sentences(text):
    return [x.strip() for x in re.split(r"(?<=[.!?…])\s+|\n+", text) if x.strip()]


def banned(ch):
    """(hard_ban_terms, limited_terms) from 06-banned-words.md."""
    hard, limited = set(), set()
    for line in (RULES / FOLDER[ch] / "06-banned-words.md").read_text(encoding="utf-8").splitlines():
        if not line.startswith("- ") and not line.startswith("  `"):
            continue
        line = line.split("బదులుగా")[0]  # words after it are the replacements, not bans
        if "Limited Frames" in line:
            limited.update(t.strip(". ") for t in re.findall(r"`([^`]+)`", line))
            continue
        if "→" in line:
            left = line[2:].split("→")[0]
            if "వద్దు" in left:                       # Part A2: - `X` వద్దు → ...
                hard.update(re.findall(r"`([^`]+)`", left))
            elif "`" not in left:                      # sections 1..: - X / Y → ...
                hard.update(w.strip() for w in left.split("/") if w.strip() and "(" not in w)
            continue
        if "`" in line:                                # Part A1 NEVER USE lists
            hard.update(t for t in re.findall(r"`([^`]+)`", line) if "..." not in t)
    return {t for t in hard if len(t) > 1}, limited


def check(ch, text, short=False):
    hard, limited = banned(ch)
    bad = []
    if ch not in ENGLISH and re.search(r"\d", text):
        bad.append("digits: " + ", ".join(sorted(set(re.findall(r"\S*\d\S*", text)))[:6]))
    for t in sorted(hard):
        if t.isascii():
            hit = re.search(rf"\b{re.escape(t)}\b", text, re.I)
        elif len(t) <= 3:  # short Telugu word (అంట, వల) must stand alone, not inside అంటే / వల్ల
            hit = re.search(rf"(?<![ఀ-౿]){re.escape(t)}(?![ఀ-౿])", text)
        else:
            hit = t in text
        if hit:
            bad.append(f"banned: {t}")
    low = text.lower() if ch in ENGLISH else text  # English: "Picture this" = "picture this"
    bad += [f"limited x{low.count(t.strip('.'))}: {t}" for t in limited if low.count(t.strip(".")) > 1]
    if ch in ENGLISH and re.search(r"[₹$%—]|[ఀ-౿]", text):  # 04 Module 7: symbols + em dash confuse the voice
        bad.append("symbol / em dash / Telugu letters (write it as spoken English)")
    latin = [] if ch in ENGLISH else re.findall(r"[A-Za-z][A-Za-z-]*", text)  # 04 Module 7 (2026-12-11): every English word in Telugu script
    if latin:
        bad.append("English letters (write in Telugu script): " + ", ".join(sorted(set(latin))[:6]))
    if re.search(r"[ఀ-౿]\.?-[ఀ-౿]", text):
        bad.append("hyphen in acronym/word (UNESCO -> యునెస్కో, WHO -> డబ్ల్యూ. హెచ్. ఓ.)")
    if re.search(r"ఫాలో\s*[!.]", text):  # Common DNA 1.8.5: CTA needs a full verb
        bad.append("CTA without verb: ఫాలో! -> ఫాలో అవ్వండి!")
    if ch in CITE and not re.search(CITE[ch], text):
        bad.append("no voice citation")
    if short and not SHORT_WORDS[0] <= len(text.split()) <= SHORT_WORDS[1]:
        bad.append(f"Short length {len(text.split())} words (must be {SHORT_WORDS[0]}-{SHORT_WORDS[1]})")
    if ch in LONG_WORDS and not short and not LONG_WORDS[ch][0] <= len(text.split()) <= LONG_WORDS[ch][1]:
        bad.append(f"long length {len(text.split())} words (must be {LONG_WORDS[ch][0]}-{LONG_WORDS[ch][1]} = 3-8 min)")
    if ch in OPINION and short and re.search(OPINION[ch], text):
        bad.append("opinion in Short (01 §1.2: Shorts have no opinion)")
    elif ch in OPINION and not short and not re.search(OPINION[ch], text):
        bad.append("no narrator opinion (01 §1.2)")
    if ch in ("health", "zumba") and re.search(NO_OPINION, text):
        bad.append("narrator opinion (health / zumba: never)")
    if re.search(r"[\[\]#*•]|[\U0001F300-\U0001FAFF☀-➿]", text):
        bad.append("markdown/emoji")
    s = sentences(text)
    bad += [f"long sentence ({len(x.split())} words, max {MAX_WORDS}): {x[:40]}..." for x in s if len(x.split()) > MAX_WORDS]
    first = [x.split()[0] for x in s]
    bad += [f"3 sentences in a row start with: {first[i]}" for i in range(len(first) - 2)
            if first[i] == first[i + 1] == first[i + 2]]
    return bad


def facts(text):
    """Table rows of facts.md whose claim has a number but fewer than 2 sources (sources split by ';')."""
    bad = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and re.search(r"\d", cells[0]):
            if len([x for x in cells[1].split(";") if x.strip()]) < 2:
                bad.append(f"1 source for a number: {cells[0][:60]}")
    return bad


def selftest():
    for ch in FOLDER:
        hard, _ = banned(ch)
        assert len(hard) >= (30 if ch in ("dark", "names", "deep") else 4), (ch, len(hard))
    assert any("long length" in b for b in check("names", "In 1999 he was told no. I think that made him."))
    assert not check("names", " ".join(["He tried hard.", "She waited there.", "They left early."] * 67) + " I think that made him.")
    assert any("opinion" in b for b in check("names", "He was told no.")) and any("opinion" in b for b in check("names", "To me, he won.", short=True))
    assert any("murder" in b for b in check("names", "It was a murder. I think so.")) and any("limited" in b for b in check("names", "A tapestry. Tapestry. I think so."))
    assert any("symbol" in b for b in check("names", "He paid $5 — I think."))
    assert any("banned" in b for b in check("health", "మీ డౌట్ కామెంట్ చేయండి. డబ్ల్యూ. హెచ్. ఓ.")), "06 word not enforced"
    assert check("health", "Cells లో 37 W-H-O") and not check("health", "సెల్స్ లో డబ్ల్యూ. హెచ్. ఓ. ప్రకారం ముప్పై ఏడు.")
    assert any("hyphen" in b for b in check("dark", "నా దృష్టిలో డబ్ల్యూ-హెచ్-ఓ నిజం."))
    assert not check("dark", "నా దృష్టిలో నాసా, యునెస్కో... నిజం.")
    assert any("CTA" in b for b in check("dark", "నా దృష్టిలో ఇది నిజం. కథల కోసం ఫాలో!"))
    assert any("హత్య" in b for b in check("dark", "అక్కడ హత్య జరిగింది."))
    assert any("opinion" in b for b in check("dark", "అది జరిగింది.")) and not check("dark", "నా దృష్టిలో ఇది నిజం.")
    assert any("opinion" in b for b in check("dark", "నా దృష్టిలో ఇది నిజం.", short=True)) and not any("opinion" in b for b in check("dark", "అది జరిగింది.", short=True))
    assert any("Short length" in b for b in check("health", "చిన్న స్క్రిప్ట్.", short=True)) and not any("Short length" in b for b in check("health", " ".join(["పదం"] * 200), short=True))
    assert not any("banned" in b for b in check("dark", "అంటే దాని వల్ల ఇలా జరుగుతుంది."))
    lim = check("health", "ఇప్పుడు తెలుసుకుందాం. ఇప్పుడు తెలుసుకుందాం. డబ్ల్యూ. హెచ్. ఓ.")
    assert any("limited" in b for b in lim) and not any("banned" in b for b in lim), lim
    assert not check("dark", "సింపుల్‌గా చెప్పాలంటే ఇదే. నాకు అనిపించేది అదే.")  # Limited Frame once = OK
    long = " ".join(["పదం"] * 23) + ". డబ్ల్యూ. హెచ్. ఓ."
    assert any("long sentence" in b for b in check("health", long))
    rep = check("health", "అది ఒకటి. అది రెండు. అది మూడు. డబ్ల్యూ. హెచ్. ఓ.")
    assert any("in a row" in b for b in rep), rep
    assert facts("| Claim | Source |\n|---|---|\n| 24% slower | Lancet |\n| 30% less | A ; B |\n| no number | X |") == \
        ["1 source for a number: 24% slower"]
    print("selftest OK", {ch: len(banned(ch)[0]) for ch in FOLDER})


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["selftest"]:
        selftest(); sys.exit(0)
    if len(a) < 2 or a[0] not in (*FOLDER, "facts"):
        sys.exit(__doc__)
    if a[0] == "facts":
        b = facts(Path(a[1]).read_text(encoding="utf-8"))
        print(a[1], "OK" if not b else b)
        sys.exit(bool(b))
    rc = 0
    for f in a[1:]:
        text = Path(f).read_text(encoding="utf-8")
        b = check(a[0], text, short="short" in Path(f).name.lower())
        words = len(text.split())
        print(f, f"({words} words, ~{words / WORDS_PER_MIN:.1f} min)", "OK" if not b else b)
        rc |= bool(b)
    sys.exit(rc)
