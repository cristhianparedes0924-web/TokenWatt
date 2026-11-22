# Ideation v2, round 1: AI, agents, electricity, data

The user reviewed the first shortlist (docs/ideation/, MetroAfford, MetroEquity311, SafeBite Ops, MacroYield,
FinShield) and wants project ideas more related to **AI, AI agents, electricity/energy, and data**. Start
over in a new folder: /home/cristhian/Documents/bus216f-team-project/docs/ideation-v2/.
Read PLAN.md and the round 1 brief (docs/briefs/ideation-round1.md) for the course context, which still applies:
BUS216F Python II, team of 2-3 business-analytics master's students, about 4 weeks, 5-minute demo, course stack
CLI (argparse), OOP/MVC, web APIs and scraping, pandas, SQLite, pytest, Streamlit, GenAI/LangChain, packaging.

## Lessons from v1 (apply them)
- The round 2 critiques punished hype ("real-time", "enterprise", long forecasts). Propose honest scopes.
- Data must be free and reachable. v1 lost ideas to a 403 download, sparse fields and a 422 API. Test every
  source now (status code, latency, one sample field) and say if it needs a free key.
- Do not put invented results in the demo moment as if they were real. If you quote a number, it must come
  from data you actually fetched today, otherwise write "(illustrative)".

## AI and agent features: rules
- An AI/agent feature must do real work in the app (classify, extract, summarize, plan tool calls, answer
  questions over the app's own SQLite data), not be decoration.
- Students pay for nothing beyond a few dollars: say which LLM option you assume (a free tier, a cheap API, or
  a small local model via Ollama) and give a non-LLM fallback so the demo never depends on one API call.
- The team must be able to audit it: log every prompt and response, and evaluate AI output against a small
  hand-labelled set (accuracy, error cases). Evaluation is a feature, not an afterthought.

## Your topic list (broad; cover at least two different bullets across your ideas)
- agy8132: AI agents for business workflows (tool-using agents, LangChain, agents over SQL/data), LLM
  evaluation and cost/latency benchmarking, AI model ecosystem data (Hugging Face Hub, arXiv, GitHub, model
  pricing pages)
- agy0924: electricity markets and the grid (ISO-NE, CAISO, ERCOT, PJM, EIA open data), prices, demand,
  generation mix, carbon intensity, outages, renewables
- agy8132b: AI x energy: data-center power demand, compute and GPU economics, cloud and AI cost data, energy
  use of AI, utility load forecasts, siting
- agy0924b: data and AI in society and business: AI policy and regulation tracking, AI incident databases,
  AI adoption and jobs, open data quality, AI benchmarks and leaderboards, EV charging and electrification

## Task
Propose exactly 3 ideas, in the same 8-section format as v1 round 1 (name and pitch; problem and
decision-maker; data sources with live checks; pipeline; course-topic map; demo moment; MVP and stretch for 4
weeks; risks), plus a section 9: "AI/agent feature and how it is evaluated".

Rules: work only in the project folder; scripts in scratch/<your-name>/; no keys or secrets in files.
If you need a key, a login, or a paid service, stop and write "NEED:" with what you need in your terminal reply.
Write docs/ideation-v2/round1-<your-name>.md. Append to docs/ai-log/<your-name>.md (date, Antigravity CLI,
gemini-3.8-flash-high, this brief's path, a one-paragraph summary). Reply in the terminal with only: DONE and
the file path (or NEED: ...).
