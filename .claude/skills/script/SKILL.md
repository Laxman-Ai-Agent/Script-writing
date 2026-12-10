---
name: script
description: Telugu narration script writer for Health Decode, Zumba Fitness and The Dark World. All channels first read the Common DNA script-system/surya/surya_dna.md, then their own rules folder script-system/<channel>/ (writingdna.md + 5 files each). Use when the user gives a topic or new writing rules.
---

# Telugu Narration Script Writer

## Status
**Common DNA (all channels, read FIRST): `script-system/surya/surya_dna.md` Module 1-2** (single DNA, user 2026-12-10: shared style). Its Module S is only for a "surya" request. Channel file wins on conflict.

| Category | Rules folder (channel-only rules; never read another channel's folder) |
|---|---|
| Health Decode | `script-system/health-decode/` (6 files: writingdna, 02-style-examples, 03-ymyl-and-structure, 04-shorts-tts-blacklist, 05-past-scripts-log, 06-banned-words) |
| Zumba Fitness | `script-system/zumba-fitness/` (same 6 files, fitness version; run steps below with this folder) |
| The Dark World | `script-system/dark-world/` (6 files: writingdna, 02-style-examples, 03-monetization-and-structure, 04-shorts-tts-blacklist, 05-past-scripts-log, 06-banned-words) |
| Epic Mythology | `script-system/epic-mythology/` (writingdna.md EMPTY: no rules yet, ask the user; not wired into check.py/sheet.py yet) |
- A channel whose folder has no rules: do NOT write scripts for it; ask the user for rules. Never reuse any old rule, old script style, `sample script/`, earlier scripts or anything from git history.
- A shared style rule (voice, hooks, transitions, sentence formation, repetition, word bank, ending shape) goes into the Common DNA; a channel-only rule (opinion, YMYL / monetization, TTS, CTA, banned words) goes into that channel's folder only (channel rules never mix). A later rule replaces the line it contradicts in the same edit (no stacking, no duplicates).

## Channel run - Health Decode / Zumba Fitness / The Dark World (use only that channel's folder)
1. Read the Common DNA (`script-system/surya/surya_dna.md` Module 1-2), then that channel's 01, 02, 03, 04, 06 fully and only the log entries of 05 (hooks, intro lines, analogies, CTAs already used). Never read another channel's folder.
2. Research -> `facts.md` in that script's own folder (`script-system/<channel>/scripts/NNN_mon_DD_<Title>/`). Health / Zumba: every claim with a number needs 2 sources (`;`-separated in the Source column): `python -X utf8 script-system/check.py facts <facts.md>` until OK.
3. Write `script.txt` (main, Module 4-5) and `short.txt` (Module 6: ending exactly as that channel's 04 file says; Dark World = no extra Reels line).
4. `python -X utf8 script-system/check.py <health|zumba|dark> <file>` until OK (reads that channel's 06 live: banned words, digits, suffix space, acronyms, citation, markdown; also sentences over 22 words (one TTS breath) and 3 sentences in a row with the same first word; prints word count + ~minutes). Then re-read once for rhythm (01 rhythm section) and repetition vs 05, and answer this final quality check (fix any "no"): topic clear in the first 1-2 sentences (Dark World: 2-3) and Surya flow followed (03 Module 5)? every hard word explained simply (01 Hard Word Rule)? sounds like a real person speaking? noticeable repeated words / phrases / openings replaced with simple familiar ones (no forced or difficult new words)? every sentence clear on first hearing, natural spoken Telugu order (not translated English)? paragraph transitions smooth and logical? no opinion in Health Decode / Zumba; Dark World: narrator's own opinion present in EVERY script, long and short (01 §1.2, mandatory)? all original facts kept (rewrites)? same sentence structure / paragraph opening repeating? topic-specific content and structure, not the previous script with the topic swapped? Fix only what really hurts quality; leave already-natural sentences alone.
5. Show both scripts in chat, then append the 4-line log (Module 9) to `05-past-scripts-log.md`.

## Sheet run (`/script run [health|zumba|dark]`) - script `script-system/sheet.py <health|zumba> ...`, one tab per channel
If ARGUMENTS names one channel (health, zumba or dark — watcher.py now launches one such run per channel, in parallel, instead of one run for all three), do ONLY that channel's tab below and stop; with no channel named, do all three.
| Tab | AI writes | RUN | User only (NEVER write) | TEMPLATES CHECK | CHECK |
|---|---|---|---|---|---|
| Health-Decode (`health`) | D long, E short | F | G, H | I | J |
| Dark-World (`dark`) | D long, E short | F | G, H | I | J |
| Zumba-Fitness (`zumba`) | D short only (NO long video) | E | F | G | H |
1. `python -X utf8 script-system/sheet.py <ch> pending` -> rows with RUN=START or RUNNING (generate; the watcher sets them RUNNING before the run) or CHECK=START (check). Do all three tabs as three separate plain calls (or just the one named channel, see above) (no loop, echo, cd or && chain: the watcher's unattended run denies those).
2. Generate (RUN=START): `<ch> status <row> run RUNNING` -> run that channel's rules for topic B (+ extra C) -> save to `script-system/<channel-folder>/scripts/NNN_mon_DD_<English_Title>/` (NNN = that row's sheet Script ID number, S023 -> 023, S37 -> 037; mon_DD = date, English title = topic, e.g. 042_dec_02_Stroke); if the topic ALREADY has a folder in that channel (rewrite, fix, regenerate), overwrite the files in that folder instead and never keep an old version -> health: `<ch> write <row> script.txt short.txt`; zumba: write ONLY a Short (Module 6; ends with the Follow + Comment closing only (no question), no Reels extra line) -> `zumba write <row> short.txt`. Sets RUN=DONE. On failure: `<ch> status <row> run ERROR`.
3. Template check (CHECK=START): `<ch> status <row> check RUNNING` -> `<ch> skeleton <row>` (SEVERAL CHECK=START rows: set all RUNNING, then ONE `<ch> skeleton <r1> <r2> ...` and one log read for the whole batch, never one skeleton per row: same cost saving as 3b) (target row in full, other rows reduced to opening / questions / authority line / ending: saves tokens; user edit wins over AI text) + `<ch> overlap <row>` (run it for free, local) + that channel's `05-past-scripts-log.md`. Judge STRUCTURE, not just words, against every other row of the same tab and the log:
   - hook type/shape, intro closing line, authority line wording, transition/bridge lines, analogies, end CTA + comment question, Short ending, paragraph order, repeated sentence openings or frames (e.g. "X అంటే...", "మరి ... ఎందుకు?") used the same way.
   - Write `I` in Telugu, short: `NO REPEAT ✅` + one line why, OR `REPEATED ⚠️` + bullets (what repeats, which row ID, suggested fix). Save it with the Write tool to `script-system/tmp/<ch>-r<row>.txt` (the ONLY temp folder the watcher run may write; never scratchpad or output/) -> `<ch> check-result <row> <file>` (sets TEMPLATES CHECK, CHECK=DONE). On failure: `<ch> status <row> check ERROR`.
3b. Fix ALL (CHECK=FIX ALL in ANY row of the tab, user, 2026-12-02): `pending` then lists every row whose TEMPLATES CHECK starts with REPEATED as `fix: true` (a `trigger: true` row that is not REPEATED -> just `status <row> check DONE`). First set `status <row> check RUNNING` on every fix row (so the user sees the batch started). Read ONE `skeleton` + the log once for the whole batch, fix all those rows together (so a problem shared by two rows is changed in only one of them), then run the per-row fix below for each; a failed row -> `check ERROR`, the others go on.
3c. Fix (CHECK=FIX, user clicked it after a ⚠️): first `<ch> status <row> check RUNNING` (yellow in the sheet while fixing; on failure `check ERROR`) -> take the final text (user edit wins) + the problems written in TEMPLATES CHECK -> change ONLY what those problems name (and anything `check.py` flags), keep the rest of the user's wording -> `check.py` OK -> template check again -> `<ch> fix <row> <long|short> <fixed.txt> <result.txt>` (both files in `script-system/tmp/`) (writes the fixed text into the *-UPDATED column, the result, CHECK=DONE, and the same text into that row's local `script.txt` / `short.txt`, so folders never drift from the sheet; `<ch> sync` copies every row's final text to its folder). Result should now be `NO REPEAT ✅`; if a problem can't be fixed safely, write `REPEATED ⚠️` + why.
3d. Before stopping: `<ch> stuck` once. Every row you were given that still shows START or RUNNING: finish it now or set ERROR (the watcher marks leftovers ERROR).
4. Never touch A, B, C or formatting. *-UPDATED columns are written ONLY by step 3b (`sheet.py fix`); `put` refuses them.
5. The *-UPDATED, TEMPLATES CHECK and CHECK columns are the user's manual controls (user, 2026-11-22). After generating (step 2) STOP: never start the template check yourself. Run step 3 only for rows where the user set CHECK=START.

## Mechanics kept (not writing style)
- Research: English sources into the script folder's `facts.md` (table: claim | source URL(s) | confidence), optionally via one Sonnet subagent; write only from facts.md, re-tell, never translate.
- Sheet connector: `script-system/sheet.py` (tabs Health-Decode, Dark-World, Zumba-Fitness), key in `script-system/credentials/` (gitignored).
