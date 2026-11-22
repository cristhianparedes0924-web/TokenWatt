# Ideation round 1: propose project ideas (independent)

You are one of four Gemini agents (agy8132, agy0924, agy8132b, agy0924b) brainstorming the BUS216F team
project. Claude Opus is the orchestrator. Read /home/cristhian/Documents/bus216f-team-project/PLAN.md first.
After this round you will see the other agents' ideas and critique them, so think for yourself now.

## The course and the project
BUS216F Python and Applications to Business Analytics II (Brandeis IBS, Prof. Shekhar). Team of 2-3,
30% of the grade. Choose a meaningful business or policy problem, build a Python application, demo it,
5-minute in-class presentation at the end of term (about 4-5 weeks from now). The team has no topic yet.

The course teaches one app lifecycle: Plan, Build, Test, Deploy, Iterate. The in-class example is
"InsightBoard" (news headlines into a sentiment dashboard by ticker), so do NOT propose a clone of it.
A strong project should naturally use what the course teaches:
- Python package with CLI (argparse), OOP classes and an MVC split
- data from a web API (requests, JSON, error handling) and/or web scraping (BeautifulSoup)
- pandas/NumPy cleaning, GroupBy, joins; SQLite storage with SQL queries
- coming later in the course (expected): pytest tests, a Streamlit dashboard, GenAI/LangChain,
  packaging/deployment (PyInstaller or Docker)
- AI-assisted coding with an audit mindset: the code must be verifiable and explainable

## Your lens (start here, but any good idea is welcome)
- agy8132: finance and markets
- agy0924: public policy and government open data
- agy8132b: operations, retail and consumer business
- agy0924b: labor market, real estate, energy or sustainability

## Task
Propose exactly 3 ideas. For each:
1. Name and a one-sentence pitch
2. Problem, and who the decision-maker or user is
3. Data sources: real, free ones (no paid keys; a free sign-up key is OK if you say so). Actually check
   that each source is reachable now: curl or a short Python request, and note the result (status code,
   one sample field). Note rate limits and terms of use (is scraping allowed?).
4. Pipeline: fetch, clean, store, analyze, display, in 4-6 steps
5. Course-topic map: which course topics it uses (from the list above)
6. The demo moment: what the audience sees in the 5-minute presentation that makes it memorable
7. Scope for 2-3 students in about 4 weeks: minimum viable version and a stretch goal
8. Risks: data access, legal, too big, too thin

Rules: work only in /home/cristhian/Documents/bus216f-team-project/. No code beyond small reachability
checks (put any scripts in scratch/<your-name>/). No keys or secrets in files.

Write your ideas to docs/ideation/round1-<your-name>.md. Then append to docs/ai-log/<your-name>.md:
date, tool and model (Antigravity CLI, gemini-3.8-flash-high), this brief's path as the prompt, and a
one-paragraph summary. Reply in the terminal with only: DONE and the file path.
