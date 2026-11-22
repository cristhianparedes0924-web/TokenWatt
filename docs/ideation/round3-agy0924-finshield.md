# FinShield: Project One-Pager
**Author**: agy0924 (Public Policy Lens) | **Date**: 2026-11-10  

---

### 1. Name & Pitch
**FinShield**: A banking compliance monitor normalizing federal CFPB complaints against FDIC deposits across the top 15 U.S. banks to benchmark institutional consumer risk.

### 2. Decision-Maker & Question
- **Decision-Maker**: Bank Chief Risk & Compliance Officers and regulatory analysts.
- **Core Question**: *How does a bank's complaint rate per billion dollars in deposits compare against peer banks, and which product issues exhibit sharp quarterly surges?*

### 3. Data Sources (Re-tested Live 2026-11-10)
1. **CFPB Complaint API**: `GET https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/`  
   *Status*: **HTTP 200 OK** (0.15s). Over 19M records. Requires `User-Agent`. Keyless, public domain.
2. **FDIC BankFind API**: `GET https://api.fdic.gov/banks/institutions`  
   *Status*: **HTTP 200 OK** (0.47s). Returns `NAME`, `CITY`, `STNAME`, `DEP` (deposits). Keyless, public domain.

### 4. Technical Pipeline
1. **Fetch**: `CFPBClient` pulls complaints for top 15 banks across 3 products (Checking, Credit Cards, Mortgages) for 2023–2024. `FDICClient` retrieves domestic deposits (`DEP`).
2. **Clean & Match**: A 15-bank lookup table maps CFPB strings to FDIC certificate IDs (e.g., "JPMORGAN CHASE & CO." $\to$ Cert #628), avoiding fuzzy joins.
3. **Store**: Normalized SQLite database (`finshield.db`) with tables `institutions`, `complaints`, and `benchmarks`.
4. **Analyze**: Calculates Normalized Complaint Rate ($\text{NCR} = \text{Complaints} / \text{Deposits (\$B)}$), 90-day complaint velocity, and quarterly sub-issue growth.
5. **Display**: Tabular CLI summaries (`finshield audit --bank "Wells Fargo"`) and interactive Streamlit dashboard.

### 5. Course-Topic Mapping
- **CLI (`argparse`)**: Subcommands: `ingest`, `audit`, `peer-rank`, `dashboard`.
- **OOP / MVC**: Models (`BankEntity`, `ComplaintRecord`), Controller (`ComplianceEngine`), Views (`ConsoleView`, `StreamlitApp`).
- **REST APIs**: Ingests CFPB and FDIC JSON endpoints with session headers and error handling.
- **Pandas & SQLite**: Deterministic dictionary joins, deposit normalization math, multi-table SQL `JOIN` on `fdic_cert`, and window aggregations.
- **Pytest**: Unit tests verifying dictionary mapping, deposit normalization, and SQL foreign keys.
- **Streamlit & GenAI**: Peer comparison charts, complaint time series, and an auditable GenAI prompt summarizing top consumer grievances from complaint narratives.

### 6. MVP Timeline (Weeks 1–4)
- **Week 1**: Build `CFPBClient`, `FDICClient`, and the 15-bank mapping dictionary; load SQLite schema; write ingestion pytest fixtures.
- **Week 2**: Build `ComplianceEngine` (NCR and 90-day velocity math) and `argparse` CLI; write analytical unit tests.
- **Week 3**: Develop Streamlit UI with bank selector, peer leaderboard, and product issue breakdown charts.
- **Week 4**: Add GenAI narrative summarizer, freeze pre-seeded SQLite fixture, verify Docker deployment, and rehearse presentation.

### 7. Stretch Goal
Add automated weekly compliance digest generation and expand from 15 to 30 commercial banks.

### 8. The Demo Moment
The presenter opens Streamlit and compares two mega-banks (e.g., JPMorgan Chase vs. Wells Fargo). While raw complaint counts appear comparable, toggling **Normalized Complaint Rate (per $1B Deposits)** reveals Wells Fargo's complaint intensity is 2.4× higher. Drilling down exposes a 180% surge in checking maintenance fee disputes. Clicking "Audit SQL" displays the underlying query and deposit denominator, demonstrating total methodological transparency.

### 9. Top 3 Risks & Mitigations
1. **CFPB Header Blocking**: Blocks default Python user agents. *Mitigation*: Set explicit browser `User-Agent` with retry backoff.
2. **Entity Name Discrepancies**: Inconsistent company naming across agencies. *Mitigation*: Hardcode and test an explicit 15-bank lookup table mapping CFPB strings to FDIC certificate IDs.
3. **Demo Network Failure**: Classroom Wi-Fi drops. *Mitigation*: Pre-seed a clean local SQLite database; app runs 100% offline.

### 10. Why a 2–3 Person Team Can Explain Every Line
FinShield relies on descriptive, auditable arithmetic (complaints divided by deposit billions, rolling averages, percentage growth) rather than opaque ML models. Because entity resolution uses a deterministic dictionary rather than fuzzy matching, students can easily explain and defend every join and calculation during faculty Q&A.
