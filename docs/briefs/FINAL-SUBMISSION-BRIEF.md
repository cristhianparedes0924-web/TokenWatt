# Brief: finish TokenWatt for submission (BUS216F, presentation on 2026-12-09)

You are `agy0924` (Antigravity CLI, Gemini 4 Neon High), working for the orchestrator (Claude Opus 5.5 in Claude Code).
Repository: `/Users/cristhian0924/Documents/projects/TokenWatt` (a clone of https://github.com/cristhianparedes0924-web/TokenWatt).
Work only inside this folder, plus the output folder `/Users/cristhian0924/Documents/projects/TokenWatt-submission/`.
Do NOT git commit or push. The orchestrator reviews and commits.

## What the course requires (from the professor's slides, Lec01 slides 8, 14, 16, 17; Lec06 slide 6; Lec09 deployment)
- Team project, groups of 2–3. Meaningful business or policy problem; build a Python application; **demo the application and present**.
- **UPDATED by the professor on Moodle, 2026-12-05 ("Instructions for final presentation"), overrides the 5 minutes in Lec01:**
  > Each team will have **10 minutes to present + time for Q&A**. You'll be evaluated on: How clean your **problem definition and motivation** is? What **real problem** your project is addressing? An **overview of approach and design**. **Challenges and your learnings** from the project, and what **future improvements** you see. And finally, a **live demo** for the class. I expect **each member of the team to present**.
- Exam day: 2026-12-09, 9:00–12:00 (80 min written exam, then 80 min team presentations). Code-submission details "to follow" (nothing posted on Moodle yet), so we prepare a GitHub repo plus an uploadable zip.
- Milestone 1 feedback should be incorporated (we do NOT have the feedback text; see rule 4 below).
- Generative AI: allowed, but **you MUST attribute** every tool/model/prompt and **include the entire conversation with the AI tool at the end**. No attribution = plagiarism. Every member must be able to explain every line.
- Late policy: latest Moodle upload time is the submission time.
- Course conventions: project structure with `cli.py`, `data/`, `tests/`, `README.md`, `requirements.txt`; argparse CLI; SQLite; pytest; logging; Dockerfile with `requirements.txt` (Lec09).

## Team (final, exactly two people)
- **Cristhian Paredes** presents the first half (about 0:00–5:00).
- **Juliana Salcedo** presents the second half (about 5:00–10:00), including the live demo.
- Do not put any email addresses anywhere.

## Final slide order for the 10-minute talk (3D deck)
| # | id | Title | Speaker | Time | Grading point |
|---|---|---|---|---|---|
| 1 | title | TokenWatt (+ both names) | Cristhian | 0:00–0:30 | |
| 2 | problem (NEW) | The real problem | Cristhian | 0:30–1:30 | problem definition, motivation, real problem |
| 3 | dilemma | The dilemma | Cristhian | 1:30–2:10 | problem definition |
| 4 | data | Approach & design (how it works) | Cristhian | 2:10–3:10 | approach & design |
| 5 | vram | Rule 1: memory | Cristhian | 3:10–3:45 | |
| 6 | breakeven | Rule 2: load & cost | Cristhian | 3:45–4:30 | |
| 7 | esg | Rule 3: energy | Cristhian | 4:30–5:00 | |
| 8 | ai | AI assistant | Juliana | 5:00–5:40 | approach & design |
| 9 | quality | Quality | Juliana | 5:40–6:00 | |
| 10 | demo | Live demo | Juliana | 6:00–8:30 | live demo |
| 11 | challenges (NEW) | Challenges & what we learned | Juliana | 8:30–9:15 | challenges & learnings |
| 12 | next (promoted from backup "limits") | Limits & future improvements | Juliana | 9:15–9:40 | future improvements |
| 13 | takeaways | Takeaways + Thank you / Questions | Juliana | 9:40–10:00 | |
| — | math | Backup: the math (appendix) | Anyone | Q&A | |

- **Slide 2 "The real problem"** (new station + overlay, same visual language as the others, ≤ 6 objects, one message): who has this problem (startups/companies deploying open-weight LLMs; CTO/FinOps teams; ESG/sustainability reporting), why it matters now (LLM inference spend is a growing line item; teams choose between per-token API and renting GPUs mostly by guessing; energy/Scope 2 reporting), and the question TokenWatt answers. Use only claims supported by the repo docs (`docs/SPEC.md`, `docs/DATA.md`, ideation files); do not invent market statistics. If you want a number, use our own engine numbers.
- **Slide 11 "Challenges & what we learned"** (new): 3–4 real challenges taken from the repo history, e.g. from `docs/REVIEW-1.md`, `REVIEW-2.md`, `REVIEW-3.md`, `docs/BUILD-NOTES.md`, `docs/eval/SUMMARY.md` (examples to verify: infeasible-VRAM offers that looked like savings; prompt vs completion GPU load (w_in); LLMs making arithmetic mistakes → LLM-extracts-JSON/Python-computes; messy API data/offers; keeping CLI and dashboard consistent). Each with a one-line learning. Every item must be traceable to a file; list the source files in the slide's `tip`.
- **Slide 12** = the existing `LimitsSlide` promoted to the main sequence (not appendix), retitled "Limits & future improvements".
- Keep all existing numbers unchanged. `say` fields: write a provisional spoken text for every slide (the orchestrator will replace them with the final script afterwards), and use `(→)` at every reveal, matching `steps`.

## Tasks
1. **3D deck (`presentation-deck/`, the primary deck).**
   - Restructure the slides exactly as in the table above (new stations/overlays for `problem` and `challenges`; `limits` → main slide 12; keep `math` as the only appendix). Update `layout.ts` camera shots, keyboard jumps (1–9, 0 and beyond: make sure all 13 slides are reachable; document the keys in the README), presenter view and notes export.
   - `src/content.ts`: `TEAM = ["Cristhian Paredes", "Juliana Salcedo"]`. Replace `SPEAKERS` with two people (Cristhian Paredes, Juliana Salcedo) per the table; adapt types and any code that reads it so there is no "Speaker 1/2/3" anywhere. Update each slide's `time` to the table.
   - Update the README story table and any "5:00"/"5-minute" wording to the 10-minute format (deck README, top-level README, SPEAKER-NOTES header).
   - Leave `M1_FEEDBACK` empty (it hides that reveal) and remove the M1 item from `MISSING`, so the presenter view shows nothing as "still to fill in".
   - Run `npm run dev` or a Playwright script and screenshot every slide's final reveal (1280×720) to `presentation-deck/qa/`; look at every screenshot and fix overlap, clipping, unreadable text or empty 3D scenes. Delete the qa screenshots folder before finishing if it is larger than 5 MB.
   - `npm install` (if needed), `npm run build`, `npm run notes`. Then regenerate `presentation-deck/TokenWatt-slides.pdf` from the built deck (find how it was produced in `scripts/` or package.json; Google Chrome is NOT installed, use Playwright's Chromium or `/Applications/Brave Browser.app/Contents/MacOS/Brave Browser` headless). Open the PDF pages as images and check the title slide shows both names and nothing says Speaker 1/2/3, [..], TODO or placeholder.
2. **Simple HTML deck (`docs/presentation.html`, `docs/presentation.pdf`, `docs/PRESENTATION.md`), the backup.**
   - Slide 1: replace the "[Team Members: …]" line with "Cristhian Paredes · Juliana Salcedo".
   - Slide 6: remove the `[Milestone 1 Feedback Addressed: …]` placeholder card entirely (do not invent feedback); rebalance the slide so it still looks complete.
   - Add the same "The real problem", "Challenges & what we learned" and "Limits & future improvements" content (same facts as the 3D deck) so the backup deck covers every grading point, in the same order as the 3D deck.
   - `PRESENTATION.md`: rewrite as the 10-minute run-of-show table (slide, time, speaker, grading point) matching the 3D deck; no `[Speaker N]` placeholders. The orchestrator writes the final spoken script separately, so keep only the run-of-show and demo steps there.
   - Re-export `docs/presentation.pdf` headless (Brave or Playwright Chromium, `--no-pdf-header-footer`) and check it visually.
3. **README.md**
   - Add a short "Team" line (the two names) and "Course: BUS216F, Brandeis IBS, Fall 2026" near the top.
   - Fix the install step: it says `cd /home/cristhian/Documents/bus216f-team-project`; replace with `git clone https://github.com/cristhianparedes0924-web/TokenWatt.git && cd TokenWatt`.
   - Add a "Presenting" section: open `presentation-deck/dist/index.html` (F fullscreen, P presenter view), backup `docs/presentation.pdf`, demo commands (`make setup`, `.venv/bin/tokenwatt sync --offline`, `make app`).
   - Keep the README test count accurate (run the suite and use the real number).
3b. **`docs/DEMO.md`**: make it a 2:30 live-demo run sheet (exact commands, what to point at, expected numbers, the fallback if the network/LLM fails: offline sync and the `rules` provider). Run each command and paste the real outputs' key numbers.
4. **requirements.txt** at repo root (course convention, Lec01/Lec09): pinned runtime deps for the app, consistent with `pyproject.toml` (`.[app]`), installable with `pip install -r requirements.txt` followed by `pip install -e .` or equivalent. Mention it in the README. Do not change the Dockerfile's behavior unless it is broken; if you touch it, keep it working.
5. **Delete `inputs/README-NEEDED.md`** (all its items are now handled) or rewrite it as "Nothing pending" — choose delete, and remove any links to it.
6. **AI attribution (mandatory).**
   - Append to `docs/AI-ATTRIBUTION.md` a section "Final submission pass (2026-12-07/08)": orchestrator Claude Code with Claude Opus 5.5; worker `agy0924` Antigravity CLI with Gemini 4 Neon High; what each changed. Include the verbatim brief path `docs/briefs/FINAL-SUBMISSION-BRIEF.md`.
   - Append your own log to `docs/ai-log/agy0924.md` (date, tool+model, this prompt summary and the brief path, files changed).
   - Re-run `scripts/export_ai_transcript.py` so `docs/AI-TRANSCRIPT-APPENDIX.md` includes the new brief and log. Check the output for secrets (API keys, tokens, cookies, emails) and redact if any.
7. **Verify everything** and record it:
   - Create the venv if missing (`uv venv --python 3.12 .venv && uv pip install -p .venv -e ".[app,dev]"` works on this Mac; `make setup` needs `python3.12` on PATH).
   - `.venv/bin/python -m pytest -q` (all pass), `make verify`, `make demo-offline`.
   - Start Streamlit headless on a free port, confirm `/_stcore/health` returns ok, then stop it.
   - `grep -rn -i "\[Speaker\|\[Team Members\|\[your names\]\|Name 1\|README-NEEDED\|/home/cristhian"` over the repo (excluding .git, node_modules, .venv, docs/AI-TRANSCRIPT-APPENDIX.md, docs/ai-log, docs/ideation*, docs/briefs) must print nothing.
   - Update `docs/TEST-REPORT.md` if the count changed.
8. **Submission bundle** in `/Users/cristhian0924/Documents/projects/TokenWatt-submission/`:
   - `TokenWatt-BUS216F-Paredes-Salcedo.zip`: the repository source as it will be committed (use `git ls-files` plus your new/changed untracked files; no `.venv`, `node_modules`, `.git`, `*.db`, caches). It must include `presentation-deck/dist/index.html`.
   - `TokenWatt-slides.pdf` (copy of the 3D deck PDF), `TokenWatt-presentation-backup.pdf` (docs/presentation.pdf), `AI-Attribution-and-Transcript.md` (attribution followed by the transcript appendix, or the two files).
   - Unzip the zip into a temp folder, create a fresh venv there, install, run pytest: it must pass from the zip alone.
9. Write `reports/FINAL-SUBMISSION-STATUS.md`: what you changed (file list), every verification command with its real result, anything you could not do and why. Never claim a check passed unless you ran it.

## Rules
- Never fabricate data, results, feedback or quotes. Keep every number in the decks identical to what the engine produces.
- Do not change engine math or tests to make things pass.
- No secrets in files. No emails.
- When completely done, end your final reply with the line `MILESTONE_DONE: final-submission`.
