# BUS216F team project: agent pipeline

Orchestrator: Claude Opus (herdr workspace w4, pane p1). Every worker runs with --yolo.

## What the course says about the project (Lec01 slides 16-17, Lec06 slide 3)
- 30% of the grade. Groups of 2-3 (sign-up on a Google spreadsheet linked from Moodle).
- Choose a meaningful business or policy problem; build a Python application; demo it.
- 5-minute in-class presentation at the end of term.
- Graded in milestones. Milestone 1 is already graded; Lec06 says to incorporate its feedback.
- AI use is expected, but every tool, model and prompt must be attributed, and the full AI
  conversation must be attached at the end. Missing attribution = plagiarism. Every team member
  must be able to explain every line.
- Moodle has no project assignment page (checked 2026-11-10: only HW0 is an assignment,
  no lecture recordings).

## Inputs needed from the user (inputs/)
1. Project instructions / rubric / milestone list (whatever the professor gave in class or on the sheet).
2. Milestone 1 submission + feedback.
3. Team members and the chosen problem.
4. Existing code or repo, if any.

## Roles
| Pane | Agent | Account / model | Role |
|---|---|---|---|
| w4:p2 | agy8132 | agy8132, gemini-3.8-flash-high | Requirements: instructions + feedback → milestone checklist and gap list |
| w4:p3 | agy0924 | agy0924, gemini-3.8-flash-high | Data sourcing: find and test APIs / scrape targets, sample data, ToS and rate limits |
| w4:p5 | agy8132b | agy8132, gemini-3.8-flash-high | Builder: package (OOP/MVC models, fetcher, pandas cleaning, SQLite) |
| w4:p6 | agy0924b | agy0924, gemini-3.8-flash-high | Tests + audit: pytest suite, audit builder code for silent wrong-data bugs |
| w4:p8 | sonnet | Claude Sonnet, medium | UI: Streamlit dashboard, 5-minute demo flow |
| w4:p9 | codex123 | codex123, gpt-6.1-sol medium | Deploy + final code review (requirements, packaging, review) |

## Rules
- Work only inside this folder. No git commit or push unless the user asks.
- AI log (required by course policy): after each task, every agent appends to
  `docs/ai-log/<agent>.md`: date, tool + model, the prompt it received (verbatim) and a summary of
  what it produced, with file paths. The orchestrator's briefs live in `docs/briefs/`.
- After each milestone the orchestrator writes `docs/walkthrough-<milestone>.md` so the user can
  explain every line.
- No secrets (API keys, Moodle cookies) in code or logs; keys go in `.env`, which is gitignored.
