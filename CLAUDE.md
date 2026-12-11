# Telugu Script Writing System

Research a topic in English -> write a natural Telugu narration script in the user's channel voice. **All writing rules cleared 2026-11-22 (second reset) - the user will give new rules.**

## User
- Runs Telugu YouTube channels: **Health Decode**, **Zumba Fitness**, **The Dark World**. None has writing rules now; the user gives new ones.
- Reply in **Telugu script** (user writes Telugu / Tanglish). Native speaker - their language corrections are final.
- Wants narration text only in script.txt: no b-roll cues, no timestamps. Final script shown directly (no fact-sheet approval step).

## How to use
- `/script run [health|zumba|dark]` processes that one tab, or all three with no channel given (RUN=START generate, CHECK=START template check = YouTube monetization check, 6 points in SKILL.md step 3, 2026-12-11); Zumba = Short only. watcher.py (2026-12-04) runs one such session per pending channel in parallel, not one session for all three. See SKILL.md.

## File map
| Path | What it is |
|---|---|
| `.claude/skills/script/SKILL.md` | Status (no rules) + research mechanics |
| `script-system/health-decode/` | ALL Health Decode rules, nothing else: writingdna (Directive, Module 1.1-1.6, 2), 02-style-examples (1.7 training pack), 03-ymyl-and-structure (3-5), 04-shorts-tts (6-7), 05-past-scripts-log (9 + log), 06-banned-words (8 + 10: every banned word of the channel, by section) |
| `script-system/zumba-fitness/` | ALL Zumba Fitness rules: same 6-file layout, adapted to fitness science (independent copy made 2026-11-22; never sync with health-decode/) |
| `script-system/dark-world/` | ALL Dark World rules: writingdna (Surya explainer voice; narrator's own opinion mandatory in every LONG script (2026-12-07); Shorts have NO opinion (2026-12-11, check.py enforces on files named short*), 02-style-examples, 03-monetization-and-structure (3-5, Surya flow), 04-shorts-tts (6-7), 05-past-scripts-log (9), 06-banned-words (8 + 10). Old sample_content.txt removed 2026-12-05 |
| `script-system/surya/` | surya_dna.md: **Common DNA of all 3 channels** (2026-12-10: voice, hooks, transitions, hard word rule, sentence formation, repetition, word bank, ending shape; every channel reads it first, channel file wins on conflict). Module S = standalone Surya style, only on a "surya" request |
| `script-system/epic-mythology/` | Ramayana + Mahabharata channel. writingdna.md is EMPTY: no rules yet, do not write scripts until the user gives them |
| `script-system/check.py` | Script checker per channel; reads 06-banned-words.md live; also long sentences (>22 words), 3 same sentence openings in a row, word count/minutes. `facts <facts.md>`: numbers need 2 sources. `selftest` command |
| `script-system/<health-decode or zumba-fitness>/visual-direction*.md` | Video visual/Remotion direction (not script rules; zumba split in 2 files for the 450-line rule) |
| `script-system/sheet.py` | Google Sheet connector, tab "Health-Decode" (long+short, A-J), "Dark-World" (2026-12-11: A-H, F = RUN + CHECK dropdown, G / H = long / short monetization check (old line -> new line); user edits D/E by hand; backup tab "Dark-World-backup-2026-12-11") and "Zumba-Fitness" (short only, A-H). Never writes *-UPDATED user columns except `fix`. `fix` also writes the row's local script.txt/short.txt; `sync` copies every row's final text (user edit wins) to its folder; `stuck` lists START/RUNNING rows. `selftest` command |
| `script-system/library.py` | Builds sheet tab "Script-Library": one row per script folder of all channels with long/short/other versions/facts. Run after new scripts: `python -X utf8 script-system/library.py` |
| `script-system/import_scripts.py` | Adds every script folder missing from a channel tab as new rows in that tab's format (older versions as "Topic (old mon dd, #NNN)", skipped by the template check). Dry run by default, `--write` to append. Epic-Mythology tab created by it |
| `script-system/dashboard/` | Script Studio web dashboard (2026-12-10): `server.py` (stdlib, single-threaded, localhost:8765) + `api_grid.py` (channel tab shown like the sheet: all columns, sheet dropdowns, cell write) / `api_topics.py` (one ROUTES dict per feature) + `store.py` (backup to `backups/` before every write) + `static/`. Any cell editable like the sheet (RUN/CHECK dropdown = same trigger for watcher.py); "Trending Topics" tab = sheet tab "Trending", 3 channel columns. Desktop shortcut runs `launch.pyw` (Edge app window) |
| `script-system/credentials/service-account.json` | Google service-account key (gitignored, never commit) |
| `script-system/<channel>/scripts/NNN_mon_DD_<English_Title>/` | per-script outputs of THAT channel only (NNN = the row's sheet Script ID number, S019 -> 019_dec_02_Stroke; Dark World tool folders without a sheet row (Compare, Ideas_Json, Revise_Batch) are named `tool_*`, no number, so they never clash with a Script ID; renumbered 2026-12-06 so S37-S45 = folders 037-045): facts.md, script.txt / short.txt. **One folder per topic**: a rewrite/fix of an existing topic overwrites that topic's folder (no old version kept, no second numbered folder). |
| `sample script/` | User's old sample scripts (Health-decode.txt removed). NOT analyzed, NOT used |

## Rules for future changes
- **No file over 450 lines**: split code into modules.
- **Single Common DNA + channel rules (user, 2026-12-10):** shared style lives once in `script-system/surya/surya_dna.md`; each channel folder (`health-decode/`, `zumba-fitness/`, `dark-world/`, `epic-mythology/`) keeps only its own rules (opinion, YMYL / monetization, TTS, CTA, 06 banned words). A script reads the Common DNA + its own folder, never another channel's folder. Channel rules never carry over between channels.
- **No stacking:** a new rule goes into its section of the right file and the older line it replaces is deleted or rewritten in the same edit. Show corrections as a table (old | new | reason).
- Words/min (~150) is an estimate; recalibrate when the user reports a real recorded duration.
- Git: remote `origin` = https://github.com/Laxman-Ai-Agent/Script-writing.git (branch `main`). Author "Script-writing". Commit + push only when the user asks.

## Status
- 2026-11-22: all old rules/outputs reset (old code only in git history, commit 7c8ea07 and earlier). Current rules written fresh per channel.
- 2026-12-05: all 3 channels rewritten to Surya explainer style (01 + 03 Module 5 + 02 models); Health Decode / Zumba never use narrator opinion.
- 2026-12-10: single Common DNA (`surya/surya_dna.md`) for all 3 channels; channel writingdna files trimmed to channel-only overrides.
- 2026-11-22 restructure: every channel folder = 01 style DNA, 02 examples, 03 structure, 04 shorts + TTS, 05 log, 06 ALL banned words (Module 8 blacklist + word swaps + Module 10 lists). New banned words go only into that channel's 06. `script-system/check.py` enforces 06 automatically.
