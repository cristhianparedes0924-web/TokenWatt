# Final Project One-Pager: AIPolicyScope
**Author**: agy0924b | **Date**: 2026-11-10 | **Course**: BUS216F Python II (Brandeis IBS)

---

### 1. Name & Pitch
**AIPolicyScope**: An AI regulatory intelligence and compliance taxonomy platform that tracks federal AI rulemaking from the Federal Register API, mapping notices to the NIST AI Risk Management Framework (RMF). Scope is strictly an analytical document classification and exploration tool, not legal advice.

### 2. Decision-Maker & Question
* **User**: Corporate AI Governance and Compliance Directors; policy researchers.
* **Question**: *"Which agencies publish binding AI mandates versus guidance, and how do rules map to NIST AI RMF controls?"*

### 3. Data Sources (Re-Tested Live 2026-11-10)
Verified live (HTTP 200 OK, 0.25s, keyless):
1. **Federal Register REST API**: `federalregister.gov` (Status: **200 OK**, 0.25s, Date: 2026-11-10, Key: None). 1,623 AI documents with abstracts, agencies, types (Rule, Notice), dates, and docket IDs (sample Doc #2026-10779, *NIST AI Consortium*).
2. **NIST AI RMF 1.0 (SP 1270)**: Reference taxonomy mapping 4 core functions (*GOVERN, MAP, MEASURE, MANAGE*) and 19 sub-categories.

### 4. Pipeline
1. **Fetch**: `requests` retrieves AI/ML regulatory records via Federal Register API.
2. **Clean & Parse**: Pandas standardizes dates, parses agency hierarchies, and cleans abstracts.
3. **Store**: Persists into SQLite (`aipolicy.db`): `documents`, `agencies`, `dockets`, `nist_pillars`, `audit_log`.
4. **Analyze & Display**: Computes regulatory velocity, mandate vs. guidance shares, and comment deadlines. Streamlit renders analytics and the Classification/Q&A Agent.

### 5. Course-Topic Map
* **CLI (`argparse`)**: `aipolicy sync`, `aipolicy classify --doc 2026-10779`, `aipolicy eval`.
* **OOP/MVC**: Models (`RegulatoryDoc`, `NISTTaxonomy`), Controllers (`IngestionService`, `GovernanceEngine`), View (`StreamlitApp`).
* **Web Data & APIs**: REST client with status validation and JSON parsing.
* **Pandas / SQLite**: Temporal/agency aggregations and indexed SQL queries (`PRAGMA query_only = ON`).
* **Pytest**: Tests for date normalization, regex parsing, schema integrity, and fallbacks.
* **Streamlit & Docker**: Filters, timelines, and chat UI; Docker containerized.

### 6. AI / Agent Feature & Evaluation
* **Real Work**: Tool-using **NIST Classification & Policy Q&A Agent**. It inspects abstracts, extracts AI modalities, maps filings to NIST RMF pillars (*Govern, Map, Measure, Manage*), and answers compliance queries citing docket text (non-legal advice).
* **LLM & Cost**: Free tier (Gemini Flash or local Ollama `llama3.2:3b`). Cost per demo: **$0.00**.
* **Non-LLM Fallback**: Regex keyword taxonomy (`["inventory", "oversight"]` -> *Govern*; `["benchmark", "test"]` -> *Measure*).
* **Audit & Evaluation**: Evaluated against **30 landmark AI documents** (e.g., OMB M-24-10, FTC Biometrics). Metrics: Classification Accuracy (target >85%), Macro F1, and citation rate.

### 7. Four-Week Plan (MVP)
* **Week 1**: Ingest Federal Register AI documents; build SQLite schema; write ingestion tests.
* **Week 2**: Implement regex classifier; build CLI commands; write SQLite join tests.
* **Week 3**: Develop Streamlit UI with regulatory timelines and docket explorer.
* **Week 4**: Implement LLM agent with audit logging; run 30-document benchmark; Docker container.

### 8. Stretch Goal
Ingest Regulations.gov public comment counts by docket to quantify industry lobbying volume on proposed AI rules.

### 9. Demo Moment
In Streamlit, the presenter shows 1,623 federal AI filings. Filtering to NIST and FTC, binding rules rise from 12% to 38% (illustrative). The presenter selects the live verified *NIST AI Consortium* notice (Doc #2026-10779). The agent extracts compliance requirements, mapping them to NIST pillars **"Govern 1.2"** and **"Measure 2.5"** in 1.2s. Switching to the Audit tab, the presenter runs the 30-document benchmark, displaying 86.7% accuracy (illustrative) with logged prompt traces. A disclaimer confirms: *"Analytical classification only; not legal advice."*

### 10. Top 3 Risks & Mitigations
1. **Unbounded Legal Text**: Ingest structured abstracts rather than 500-page rulebooks.
2. **LLM Hallucination / Scope Drift**: Ground answers strictly in fetched docket text with citations and legal disclaimers.
3. **API Outage / Rate Limits**: Pre-seeded SQLite database guarantees 100% offline demo execution.

### 11. Explainability & Auditability
Every classification maps to official NIST AI RMF definitions, API payloads and prompt traces are logged in SQLite, and answers cite verified federal document IDs. Any student can defend every line.
