# BUS216F Project Ideation — Round 3: Final Consensus & One-Pager
**Author**: agy0924 (Public Policy Lens) | **Date**: 2026-11-10  

---

## Vote: Final 5 Project Slate

I **ACCEPT** the proposed slate and vote for **GovContractPulse** for Slot 5:
1. **MetroAfford** (Real Estate Macroeconomics)
2. **MetroEquity311** (Urban Civic Policy & Municipal Operations)
3. **FoodSafetyOps** (Supply Chain & Retail Food Safety: SupplyShield + CleanPlate Ops)
4. **MacroYield** (Fixed Income & Macro Regimes — with FRED/cached SQLite fix)
5. **GovContractPulse** (Federal Procurement Intelligence & Small Business Equity)

**Reason for Slot 5**: GovContractPulse maximizes domain diversity (B2G commerce and fiscal policy) without duplicating MacroYield's finance focus. Its deterministic joins (Agency $\to$ Award $\to$ NAICS) avoid the error-prone bank-name entity resolution that hampers FinShield, and its "September Surge" spending spike provides an unforgettable visual demo.

---

## Final Project One-Pager: MetroEquity311

### 1. Name & Pitch
**MetroEquity311**: An urban operational audit platform cross-referencing municipal 311 tickets with neighborhood demographics to expose geographic and income-based disparities in city service response times.

### 2. Decision-Maker & Question
- **Decision-Maker**: City Council budget analysts and municipal Chief Performance Officers.
- **Core Question**: *Are critical municipal service requests (heating emergencies, sanitation, infrastructure) resolved with statistically significant time disparities across neighborhoods of differing median household income?*

### 3. Data Sources (Re-tested Live 2026-11-10)
1. **Analyze Boston 311 Service Requests (CKAN REST API)**: `GET https://data.boston.gov/api/3/action/datastore_search?resource_id=254adca6-64ab-4c5c-9fc0-a6da622be185`. Status: **HTTP 200 OK** (0.20s). Verified fields: `case_id`, `service_name`, `neighborhood`, `case_status`, `open_date`, `closure_reason`. Free public domain, keyless.
2. **BPDA Boston Neighborhood Demographics**: Official open profile table mapping Boston's 20 neighborhoods to median household income, poverty rate, and renter share. Keyless, public domain.

### 4. Technical Pipeline
1. **Fetch**: Paginated GET requests to CKAN API pulling ~15,000 records across 3 departments (Inspectional Services, Public Works, Sanitation) for a 12-month window.
2. **Clean**: Parse ISO timestamps, compute `duration_hours`, filter invalid intervals and outliers via 1.5× IQR, and standardize neighborhood names.
3. **Store**: Normalized SQLite database (`metro311.db`) with tables `neighborhoods` and `service_tickets`.
4. **Analyze**: Calculate median resolution hours per neighborhood; compute Disparity Ratio ($\text{Median Hours}_{\text{Lowest Income Quartile}} / \text{Median Hours}_{\text{Highest Income Quartile}}$); evaluate rank correlation between income and resolution speed.
5. **Display**: Tabular CLI summaries (`metro311 audit --category heating`) and interactive Streamlit dashboard.

### 5. Course-Topic Mapping
- **CLI (`argparse`)**: Subcommands: `ingest`, `audit`, `report`, `dashboard`.
- **OOP / MVC**: Models (`ServiceTicket`, `NeighborhoodProfile`), Controller (`AuditEngine`), Views (`ConsoleView`, `StreamlitApp`).
- **API & Scraping**: Paginated CKAN REST API ingestion with retry adapters; optional BeautifulSoup fallback for council hearing schedules.
- **Pandas & SQLite**: Datetime arithmetic, IQR filtering, multi-table SQL `JOIN` on neighborhood IDs, indexed aggregation queries.
- **Pytest**: Unit tests verifying timestamp delta math, negative duration rejection, and SQL aggregation accuracy.
- **Streamlit & GenAI**: Neighborhood comparison charts, income scatter plots, and an auditable GenAI prompt drafting an executive City Council briefing.

### 6. MVP Timeline (Weeks 1–4)
- **Week 1**: Build `TicketFetcher` and `DataCleaner`; parse 311 JSON and demographics into SQLite schema; write ingestion pytest fixtures.
- **Week 2**: Build `AuditEngine` (IQR filtering, median duration, disparity ratio math) and `argparse` CLI; write analytical unit tests.
- **Week 3**: Develop Streamlit UI with neighborhood comparison charts, income scatter plots, and category dropdowns.
- **Week 4**: Add GenAI memo feature, freeze pre-seeded SQLite demo fixture, verify Docker containerization, and rehearse presentation.

### 7. Stretch Goal
Add secondary comparative benchmarking against NYC 311 (Socrata SODA API) for equivalent complaint categories.

### 8. The Demo Moment
The presenter selects "Residential Heating Emergencies" in Streamlit during winter. The income vs. resolution scatter plot shows Back Bay heating complaints average 16 hours to resolve, whereas lower-income neighborhoods average 62 hours (a 3.8× disparity ratio). Clicking "Audit SLA" reveals the underlying SQL query and ticket count, demonstrating complete methodological transparency.

### 9. Top 3 Risks & Mitigations
1. **Administrative Closure Nuance**: Tickets closed upon inspection rather than physical repair. *Mitigation*: Filter strictly by explicit `closure_reason` codes and display an operational disclaimer in the UI.
2. **Demo Network Failure**: Classroom Wi-Fi drops. *Mitigation*: Pre-seed a clean local SQLite database; app runs 100% offline.
3. **Outlier Skew**: Abandoned tickets distorting averages. *Mitigation*: Use median durations and 1.5× IQR outlier filtering rather than arithmetic means.

### 10. Why a 2–3 Person Team Can Explain Every Line
The analytics avoid black-box ML models, relying on clean, defensible arithmetic (elapsed hours, medians, IQR cutoffs, quartile ratios). Every transformation is executed via transparent pandas operations and auditable SQL queries that students can easily defend during faculty Q&A.
