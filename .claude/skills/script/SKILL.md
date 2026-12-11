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
4. `python -X utf8 script-system/check.py <health|zumba|dark> <file>` until OK (reads that channel's 06 live: banned words, digits, suffix space, acronyms, citation, markdown; also sentences over 22 words (one TTS breath) and 3 sentences in a row with the same first word; prints word count + ~minutes). Then re-read once for rhythm (01 rhythm section) and repetition vs 05, and answer this final quality check (fix any "no"): topic clear in the first 1-2 sentences (Dark World: 2-3) and Surya flow followed (03 Module 5)? every hard word explained simply (01 Hard Word Rule)? sounds like a real person speaking? noticeable repeated words / phrases / openings replaced with simple familiar ones (no forced or difficult new words)? every sentence clear on first hearing, natural spoken Telugu order (not translated English)? paragraph transitions smooth and logical? no opinion in Health Decode / Zumba; Dark World: narrator's own opinion present in every LONG script, and NO opinion in the Short (01 §1.2)? all original facts kept (rewrites)? same sentence structure / paragraph opening repeating? topic-specific content and structure, not the previous script with the topic swapped? Fix only what really hurts quality; leave already-natural sentences alone.
5. Show both scripts in chat, then append the 4-line log (Module 9) to `05-past-scripts-log.md`.

## Sheet run (`/script run [health|zumba|dark]`) - script `script-system/sheet.py <health|zumba> ...`, one tab per channel
If ARGUMENTS names one channel (health, zumba or dark — watcher.py now launches one such run per channel, in parallel, instead of one run for all three), do ONLY that channel's tab below and stop; with no channel named, do all three.
| Tab | AI writes | RUN | User only (NEVER write) | TEMPLATES CHECK | CHECK |
|---|---|---|---|---|---|
| Health-Decode (`health`) + Dark-World (`dark`), 2026-12-11 | D long, E short | F (START) | D, E (user edits them by hand; no *-UPDATED, no FIX) | G = LONG check, H = SHORT check | F = CHECK (shows CHECKING while running, DONE after) |
| Zumba-Fitness (`zumba`), 2026-12-11 | D short only (NO long video) | E (START) | D (by hand) | F = SHORT check | E = CHECK |
1. `python -X utf8 script-system/sheet.py <ch> pending` -> rows with RUN=START or RUNNING (generate; the watcher sets them RUNNING before the run) or CHECK=START (check). Do all three tabs as three separate plain calls (or just the one named channel, see above) (no loop, echo, cd or && chain: the watcher's unattended run denies those).
2. Generate (RUN=START): `<ch> status <row> run RUNNING` -> run that channel's rules for topic B (+ extra C) -> save to `script-system/<channel-folder>/scripts/NNN_mon_DD_<English_Title>/` (NNN = that row's sheet Script ID number, S023 -> 023, S37 -> 037; mon_DD = date, English title = topic, e.g. 042_dec_02_Stroke); if the topic ALREADY has a folder in that channel (rewrite, fix, regenerate), overwrite the files in that folder instead and never keep an old version -> health: `<ch> write <row> script.txt short.txt`; zumba: write ONLY a Short (Module 6; ends with the Follow + Comment closing only (no question), no Reels extra line) -> `zumba write <row> short.txt`. Sets RUN=DONE. On failure: `<ch> status <row> run ERROR`.
3. Template check (CHECK=START): `<ch> status <row> check RUNNING` -> `<ch> skeleton <row>` (SEVERAL CHECK=START rows: set all RUNNING, then ONE `<ch> skeleton <r1> <r2> ...` and one log read for the whole batch, never one skeleton per row: same cost saving as 3b) (target row in full, other rows reduced to opening / questions / authority line / ending: saves tokens; user edit wins over AI text) + `<ch> overlap <row>` (run it for free, local) + that channel's `05-past-scripts-log.md`. This is a **YouTube monetization check** (user, 2026-12-11; YPP "inauthentic content" policy, July 2026: templated / repetitive videos, click-bait or emotion-bait, AI persona on health / finance / legal lose monetization). Common words and transition lines repeating is FINE; never flag them. Compare against the 5 nearest rows by Script ID (before + after) and the log; check only these 6:
   1. **Hook రకం** same as a nearby row (e.g. two `ఊహించుకోండి` scenes in a row).
   2. **CTA + Comment ప్రశ్న + Short ending** same wording as a nearby row.
   3. **పోలిక (analogy)** already used in another row or the log.
   4. **Topic-swap copy:** whole skeleton / many sentences the same as another row (`overlap` high, same paragraph flow with only the topic changed).
   5. **Click-bait / fear / emotion-bait:** hook or lines promising more than the facts, fear words, shock framing (06 Part A1).
   6. **Sensitive topic** (health, money / shares / investment, legal): source named in voice, no advice (Health Decode: Doctor line; finance: "కొనమని / వద్దని చెప్పడం కాదు" line), facts only.
   - Write `I` in Telugu, short: `NO REPEAT ✅` + one line why, OR `REPEATED ⚠️` + one bullet per problem: point number (1-6) + what + which row ID + the exact fix (so CHECK=FIX can change only that line). Save it with the Write tool to `script-system/tmp/<ch>-r<row>.txt` (the ONLY temp folder the watcher run may write; never scratchpad or output/) -> `<ch> check-result <row> <file>` (sets TEMPLATES CHECK, CHECK=DONE). On failure: `<ch> status <row> check ERROR`.
3a. All three tabs (2026-12-11): the same step 3 check, started by RUN column = CHECK (`status <row> check RUNNING` writes CHECKING into F, `check-result <row> <long.txt> <short.txt>` writes G (long) + H (short) + F=DONE; zumba: `check-result <row> <short.txt>` writes F + E=DONE). Text = D / E (the user already edited them). G and H each in Telugu: `సమస్య లేదు ✅` + one line, OR `⚠️` + one bullet per problem: point (1-6) | which row it repeats, then `పాతది: "<exact line>"` and `కొత్తది: "<replacement>"` (a ready replacement line; a CTA fix is ALWAYS a line from that channel's CTA pool (Dark World LONG: 03 §5.0c (A)/(B)) not used in the 5 nearest rows, and a Short ending fix follows 04 Ending; never invent a CTA). Never change D / E yourself: the user reads the result and edits by hand, then sets CHECK again. FIX / FIX ALL and *-UPDATED columns no longer exist on any tab (Health / Zumba: user edits copied into D/E, backup tabs "<tab>-backup-2026-12-11").
3d. Before stopping: `<ch> stuck` once. Every row you were given that still shows START or RUNNING: finish it now or set ERROR (the watcher marks leftovers ERROR).
4. Never touch A, B, C or formatting.
5. The check result columns and CHECK are the user's manual controls (user, 2026-11-22). After generating (step 2) STOP: never start the template check yourself. Run step 3 only for rows where the user set CHECK=START.

## Mechanics kept (not writing style)
- Research: English sources into the script folder's `facts.md` (table: claim | source URL(s) | confidence), optionally via one Sonnet subagent; write only from facts.md, re-tell, never translate.
- Sheet connector: `script-system/sheet.py` (tabs Health-Decode, Dark-World, Zumba-Fitness), key in `script-system/credentials/` (gitignored).
