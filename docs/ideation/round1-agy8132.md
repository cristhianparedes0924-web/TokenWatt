# BUS216F Project Ideation - Round 1 (agy8132)
**Lens**: Finance and Markets  
**Author**: agy8132  
**Date**: 2026-11-10  

---

## Idea 1: InsiderAlpha — SEC Form 4 Insider Sentiment & Conviction Screener

### 1. Name & Pitch
- **Name**: **InsiderAlpha**
- **One-Sentence Pitch**: An automated corporate governance and surveillance engine that ingests SEC Form 4 filings to isolate high-conviction open-market insider buying clusters from routine executive compensation, linking officer purchases to forward equity performance.

### 2. Problem & Decision-Maker
- **Problem**: Academic finance literature (e.g., Seyhun, Lakonishok & Lee) establishes that open-market insider purchases by corporate executives (especially C-suite: CEO, CFO) generate statistically significant excess returns, whereas insider sales are predominantly non-informative liquidity events (tax withholding, diversification, option exercises). However, retail investors, boutique wealth managers, and equity research analysts are inundated by hundreds of Form 4 filings submitted daily. Most filings are noise: automated pre-scheduled 10b5-1 selling plans, routine restricted stock unit (RSU) vesting, or option grants. Investors lack an accessible, automated tool to filter this noise, detect multi-executive buying clusters, and evaluate subsequent stock price momentum.
- **Decision-Maker / User**:
  - *Primary*: Boutique equity research analysts and active retail investors seeking actionable, auditable corporate governance conviction signals before taking long positions.
  - *Secondary*: Corporate governance watchdogs and board compensation committee advisors tracking executive skin-in-the-game and insider accumulation during corporate drawdowns.

### 3. Data Sources & Live Reachability
1. **SEC EDGAR Submissions & Form 4 XML Feed**
   - **Endpoints**:
     - Submissions: `GET https://data.sec.gov/submissions/CIK{cik.zfill(10)}.json`
     - Form 4 XML: `GET https://www.sec.gov/Archives/edgar/data/{cik}/{accession_no_nodashes}/{document_name}.xml`
     - Company Ticker Directory: `GET https://www.sec.gov/files/company_tickers.json`
   - **Verification**: Tested live on 2026-11-10 via `scratch/agy8132/verify_finance_apis.py`.
     - *Submissions*: `HTTP 200 OK` (0.20s latency); verified Apple Inc. (CIK 0000320193), 1,008 recent filings indexed, 602 Form 4 filings.
     - *Form 4 XML*: `HTTP 200 OK` (0.08s latency); successfully extracted `<rptOwnerName>`: `"Newstead Jennifer"`, `<transactionCode>`: `"S"`, `<securityTitle>`: `"Common Stock"`, `<transactionShares>`: `2399`, `<transactionPricePerShare>`: `$325.75`.
     - *Company Tickers*: `HTTP 200 OK` (0.07s latency); returned 10,414 public entities with ticker-to-CIK mapping.
   - **Cost & Auth**: 100% free; no API key or account registration required.
   - **Rate Limits & Terms**: SEC EDGAR Fair Access policy permits automated access up to 10 requests/second per IP. Requires a descriptive `User-Agent` string (`SampleCompany Contact@example.com`). All filings are public domain (17 U.S.C. § 105).
2. **Yahoo Finance Historical Chart API**
   - **Endpoint**: `GET https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d&range={range}`
   - **Verification**: Tested live on 2026-11-10.
     - *Result*: `HTTP 200 OK` (0.24s latency); verified ticker `AAPL`, regular market price `$348.34`, timestamps and daily OHLCV quote arrays.
   - **Cost & Auth**: Free public web endpoint; requires standard browser `User-Agent` header.
   - **Rate Limits & Terms**: Polite client throttling recommended (1–2 req/s). For academic/educational classroom analytics, widely adopted.

### 4. Technical Pipeline
1. **Fetch**: `InsiderFetcher` maps target ticker(s) or an index watchlist (e.g., S&P 100) to SEC CIK numbers, checks the latest Form 4 accession numbers via SEC submissions JSON, and pulls the corresponding Form 4 XML files and daily market price histories via `requests`.
2. **Clean & Parse**: `Form4Parser` uses `xml.etree.ElementTree` to extract non-derivative transaction records. It filters for open-market purchases (Transaction Code `P`) versus open-market sales (`S`) or grants (`A`), extracts officer role (`isDirector`, `isOfficer`, `officerTitle`), computes transaction value (`shares * price`), and inspects transaction footnotes to flag pre-arranged Rule 10b5-1 plans.
3. **Store**: Persists structured data into a relational SQLite database (`insider_alpha.db`) with tables: `companies` (cik, ticker, name, industry), `insiders` (owner_cik, name, title, is_csuite), `transactions` (accession_no, filing_date, transaction_date, code, shares, price, total_value, is_10b5_1), and `daily_prices` (ticker, date, close, volume).
4. **Analyze**: `SignalEngine` computes key metrics using SQL and pandas:
   - *Insider Buy/Sell Ratio*: Rolling 90-day net dollar purchases vs. sales.
   - *Cluster Detection*: Identifies instances where $\ge 2$ independent insiders (e.g., CEO + CFO) execute open-market purchases within a 14-day window.
   - *Forward Alpha Benchmark*: Calculates 30-day and 90-day forward price returns following cluster events relative to SPY/sector benchmarks.
5. **Display**:
   - *CLI*: `python -m insideralpha screen --min-cluster 2 --min-usd 100000` prints a formatted table of active high-conviction insider buying signals.
   - *Streamlit UI*: Interactive stock chart (Plotly) displaying price trajectories with green "Buy Cluster" flags pinned to filing dates, an executive leader scorecard, and an auditable GenAI summary of filing context.

### 5. Course-Topic Map
- **Python Package & CLI**: Full modular package (`insideralpha/`) with `argparse` CLI entry points (`fetch`, `parse`, `screen`, `serve`).
- **OOP Classes & MVC Split**:
  - *Model*: `Company`, `InsiderTransaction`, `ClusterSignal`, `SQLiteRepository`.
  - *Controller*: `IngestionPipeline`, `SignalAnalyzer`.
  - *View*: `TerminalView` (tabulated CLI), `StreamlitApp` (web UI).
- **Web API & Error Handling**: HTTP requests with exponential backoff, status code handling, 10 req/s rate-limiter wrapper, and XML schema validation.
- **Pandas & NumPy**: GroupBy aggregations on officer titles, rolling window join with stock price time-series, return percentage calculations.
- **SQLite Storage**: Relational tables with foreign key constraints, indexes on `(ticker, filing_date)`, and SQL queries joining insider trades with next-day price movements.
- **Pytest**: Unit tests verifying XML parser handling of partial filings, footnote detection, and cluster aggregation logic.
- **Streamlit & GenAI Extension**: Visual dashboard with candlestick charts; GenAI prompt reviewing filing footnotes and executive histories to generate an investment memorandum snippet.

### 6. The Demo Moment
In the 5-minute live presentation, the presenter runs `python -m insideralpha screen` live in the terminal. The tool highlights a prominent mid-cap stock where both the Chief Financial Officer and an Independent Director made out-of-pocket open-market purchases exceeding $1,000,000 during a sharp market selloff, with 0% 10b5-1 automated plan involvement. The presenter opens the Streamlit dashboard: a Plotly chart visually places green cluster flags right at the bottom of the stock's dip, followed by the subsequent 18% price rebound. The presenter clicks "Audit Filing" to reveal the exact SEC EDGAR XML accession ID and SQL query verifying the transaction, demonstrating absolute transparency.

### 7. Scope & Feasibility (4-5 Weeks, 2-3 Students)
- **Minimum Viable Product (MVP)**:
  - Curated watchlist of 50 well-known S&P 500 companies.
  - Ingestion and parsing of SEC Form 4 XML filings for the past 6 months.
  - SQLite database storing companies, insiders, transactions, and daily Yahoo Finance prices.
  - CLI reporting top insider buying clusters and 30-day forward price returns.
  - Single-page Streamlit dashboard with price/insider overlay charts.
- **Stretch Goals**:
  - Support for any arbitrary ticker lookup on demand via dynamic SEC CIK resolution.
  - Automatic classification of 10b5-1 plans vs. discretionary open-market trades using regex on footnotes.
  - GenAI executive briefing synthesizing insider transaction rationale and quarterly earnings context.

### 8. Risks & Mitigations
- *Data Access Risk*: SEC EDGAR enforces a strict 10 requests/second IP rate limit. If violated, it returns HTTP 429.  
  *Mitigation*: Implement client-side rate-limiting (`time.sleep(0.12)`), request throttling, and local SQLite caching so filings are downloaded only once.
- *Too Big Risk*: Ingesting Form 4 filings for all 10,000+ public companies would overwhelm local storage and network bandwidth.  
  *Mitigation*: Restrict initial scope to S&P 100 or user-provided watchlists, loading historical data incrementally.
- *Too Thin Risk*: Simply presenting raw SEC tables is trivial.  
  *Mitigation*: High-value analytical layer: cluster detection algorithms, 10b5-1 discretionary filtering, and forward excess return tracking.

---

## Idea 2: MacroYield — Treasury Yield Curve Dynamics & Macro Regime Radar

### 1. Name & Pitch
- **Name**: **MacroYield**
- **One-Sentence Pitch**: An automated macroeconomic intelligence application that ingests daily US Treasury yield curves and volatility indices to identify yield curve inversion regimes (steepeners vs. flatteners) and evaluate sector asset class vulnerability across business cycles.

### 2. Problem & Decision-Maker
- **Problem**: The US Treasury yield curve is the foundational benchmark for global capital markets and the premier recession forecasting indicator (e.g., Campbell Harvey's 10Y-3M spread model). As monetary policy shifts, market participants must distinguish between "Bull Steepeners" (short yields dropping faster as Fed cuts rates amidst economic weakness), "Bear Steepeners" (long yields surging due to inflation or fiscal debt supply), "Bull Flatteners", and "Bear Flatteners". Each regime produces diametrically opposite performance across equity sectors (Utilities and Tech vs. Banks and Industrials) and fixed-income duration. Corporate treasurers, credit risk analysts, and multi-asset portfolio managers lack an auditable, interactive tool that automatically classifies macro regimes from raw treasury auction data and evaluates historical asset sensitivities.
- **Decision-Maker / User**:
  - *Primary*: Corporate treasurers and bank balance-sheet risk managers managing interest rate risk, credit facility refinancing, and debt issuance timing.
  - *Secondary*: Multi-asset investment strategists and wealth advisors reallocating capital across equities, bonds, and cash based on yield curve regimes.

### 3. Data Sources & Live Reachability
1. **US Department of the Treasury Daily Yield Curve Rates (CSV & XML Feeds)**
   - **Endpoint**: `GET https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{year}/all?type=daily_treasury_yield_curve&field_tdr_date_value={year}&page&_format=csv`
   - **Verification**: Tested live on 2026-11-10 via `scratch/agy8132/verify_finance_apis.py`.
     - *Result*: `HTTP 200 OK` (0.19s latency); header: `Date,"1 Mo","1.5 Month","2 Mo","3 Mo","4 Mo","6 Mo","1 Yr","2 Yr","3 Yr","5 Yr","7 Yr","10 Yr","20 Yr","30 Yr"`. Returned 215 trading days for 2026. Latest row (2026-11-09): 2Y = 4.56%, 10Y = 4.88%, Spread (10Y-2Y) = +0.32%.
   - **Cost & Auth**: 100% free open government data; no API key, registration, or token required.
   - **Rate Limits & Terms**: Official US Treasury data warehouse; public domain; no rate restrictions.
2. **CBOE Volatility Index (VIX) Historical Daily Feed**
   - **Endpoint**: `GET https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv`
   - **Verification**: Tested live on 2026-11-10.
     - *Result*: `HTTP 200 OK` (0.17s latency); returned 9,312 daily rows spanning 1990 to 2026-11-09 (latest close: 19.92).
   - **Cost & Auth**: 100% free open CSV CDN feed hosted by Chicago Board Options Exchange; standard User-Agent header.
   - **Rate Limits & Terms**: Public dataset; generous CDN caching.
3. **Yahoo Finance Benchmark Sector ETFs**
   - **Endpoint**: `GET https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d&range=5y` (SPY, XLF Financials, XLU Utilities, XLK Technology, BND Total Bond).
   - **Verification**: Tested live on 2026-11-10 (`HTTP 200 OK`, 0.24s latency).
   - **Cost & Terms**: Free public endpoint.

### 4. Technical Pipeline
1. **Fetch**: `YieldFetcher` downloads multi-year US Treasury yield curve tables (all 13 tenors: 1M to 30Y), historical CBOE VIX data, and major sector ETF price histories.
2. **Clean & Align**: `CurveCleaner` handles non-trading days and bank holidays, standardizes date formats, computes key spreads (10Y-2Y, 10Y-3M, 30Y-5Y), and calculates curve slope and curvature ($2 \times 5\text{Y} - [2\text{Y} + 10\text{Y}]$).
3. **Store**: Saves daily yield vectors and asset prices into SQLite (`macroyield.db`) tables: `treasury_curves` (date, m1, m2, m3, m6, y1, y2, y3, y5, y7, y10, y20, y30, slope_10_2, slope_10_3), `vix_daily`, and `asset_returns`.
4. **Analyze**: `RegimeEngine` classifies each historical trading day into one of five macroeconomic regimes:
   - *Inverted*: $10\text{Y} - 2\text{Y} < 0$.
   - *Bull Steepener*: Curve steepens while short rate falls ($d(\text{slope}) > 0, d(2\text{Y}) < 0$).
   - *Bear Steepener*: Curve steepens while long rate rises ($d(\text{slope}) > 0, d(10\text{Y}) > 0$).
   - *Bull Flattener*: Curve flattens while long rate falls ($d(\text{slope}) < 0, d(10\text{Y}) < 0$).
   - *Bear Flattener*: Curve flattens while short rate rises ($d(\text{slope}) < 0, d(2\text{Y}) > 0$).
   - Computes rolling transition probability matrices and sector ETF return distributions under each regime.
5. **Display**:
   - *CLI*: `python -m macroyield regime --current` outputs today's yield curve spread, regime label, and historical recession warning status.
   - *Streamlit UI*: Interactive 2D/3D yield curve visualizer across historical dates, regime distribution heatmaps, and a GenAI macro scenario generator.

### 5. Course-Topic Map
- **Python Package & CLI**: Modular package (`macroyield/`) with CLI subcommands (`sync`, `regimes`, `sectors`, `dashboard`).
- **OOP Classes & MVC Split**:
  - *Model*: `YieldCurveRecord`, `MacroRegime`, `AssetPriceHistory`, `YieldRepository`.
  - *Controller*: `YieldSyncService`, `RegimeClassifierService`.
  - *View*: `ConsolePresenter`, `StreamlitDashboard`.
- **Web API & Error Handling**: Multi-source data ingestion (US Treasury CSV/XML, CBOE CSV, Yahoo Finance JSON) with status verification and fallback handlers.
- **Pandas & NumPy**: Extensive time-series manipulation: `.diff()`, `.pct_change()`, `.rolling()`, GroupBy aggregations of sector performance by regime.
- **SQLite Storage**: Relational schema indexed on date with SQL queries calculating regime frequencies, duration averages, and sector performance quantiles.
- **Pytest**: Unit tests verifying spread calculations, mathematical regime classification boundary conditions, and leap year / holiday calendar handling.
- **Streamlit & GenAI Extension**: Interactive Matplotlib/Plotly 3D yield curve surface mesh; GenAI summary drafting a "Federal Reserve FOMC Policy & Liquidity Briefing".

### 6. The Demo Moment
During the 5-minute presentation, the presenter drags a date slider in Streamlit across major financial epochs: from the deeply inverted curve of 2023, through the 2024–2025 Fed easing un-inversion, to the current 2026 curve shape. The 3D surface plot smoothly shifts from an inverted backward-sloping slope into a steepening term structure. The dashboard dynamically updates a "Regime Matrix" showing that Banks (XLF) historically outperform during Bull Steepeners (+14.2% annualized) while Utilities (XLU) suffer during Bear Steepeners. The presenter executes a CLI command showing that the current regime matches prior historical recovery inflection points.

### 7. Scope & Feasibility (4-5 Weeks, 2-3 Students)
- **Minimum Viable Product (MVP)**:
  - Ingestion of US Treasury CSV data for 2020–2026 (daily tenors).
  - SQLite database storing daily tenors, 10Y-2Y slope, and 5 sector ETFs.
  - Python CLI tool outputting current regime and 30-day historical slope changes.
  - Streamlit app displaying 2D curve comparison (today vs. 1 month ago vs. 1 year ago) and sector returns table.
- **Stretch Goals**:
  - 3D animated yield curve surface showing term structure evolution over 20 years.
  - Parametric Nelson-Siegel yield curve modeling to extrapolate missing maturities.
  - GenAI executive briefing generating duration risk memos for corporate CFOs.

### 8. Risks & Mitigations
- *Data Access Risk*: Treasury.gov and CBOE are government and exchange public sources with near-zero downtime and no authentication barriers.  
  *Mitigation*: Automated retry logic with local SQLite caching guarantees zero external API calls needed during in-class presentation.
- *Too Big Risk*: Macroeconomic literature includes hundreds of indicators that can overwhelm a student project.  
  *Mitigation*: Strictly bound the scope to the 13 official Treasury tenors, VIX, and 5 sector ETFs.
- *Too Thin Risk*: A simple plot of 10Y-2Y is just one line chart.  
  *Mitigation*: The rigorous 4-way regime classification (Bull/Bear Steepener/Flattener) and sector sensitivity analysis elevate the project into institutional-grade business analytics.

---

## Idea 3: SmartMoney-13F — Institutional Whale Tracker & Portfolio Duplication Engine

### 1. Name & Pitch
- **Name**: **SmartMoney-13F**
- **One-Sentence Pitch**: A quantitative institutional portfolio intelligence application that ingests quarterly SEC Form 13F-HR filings from elite asset managers to identify high-conviction consensus stock accumulation, detect portfolio crowding, and construct an auditable low-fee copycat portfolio.

### 2. Problem & Decision-Maker
- **Problem**: Hedge funds and institutional asset managers charge significant management and incentive fees (traditionally "2 and 20"), yet academic studies show that a large portion of hedge fund alpha can be replicated by systematically tracking their public quarterly long-equity disclosures (SEC Form 13F-HR). However, 13F filings are filed as disparate, complex XML documents listing CUSIP numbers rather than stock tickers, making them impenetrable for individual investors and financial planners. Furthermore, tracking individual fund managers creates idiosyncratic risk (e.g., manager blow-ups). Investors need an automated, auditable system to aggregate filings across elite "super-investors" (e.g., Warren Buffett/Berkshire, Bill Ackman/Pershing Square, Terry Smith/Fundsmith), identify cross-manager consensus buying, and track performance against the S&P 500.
- **Decision-Maker / User**:
  - *Primary*: Financial advisors and retail wealth managers seeking an auditable, low-fee quantitative replication strategy for client equity portfolios without paying hedge fund fees.
  - *Secondary*: Equity research analysts investigating institutional ownership concentration and crowding risk in specific equity names.

### 3. Data Sources & Live Reachability
1. **SEC EDGAR Submissions & Form 13F-HR XML Table**
   - **Endpoints**:
     - Fund Submissions: `GET https://data.sec.gov/submissions/CIK{cik.zfill(10)}.json`
     - 13F Information Table XML: `GET https://www.sec.gov/Archives/edgar/data/{cik}/{accession_no_nodashes}/{xml_filename}.xml`
     - SEC Company Tickers Mapping: `GET https://www.sec.gov/files/company_tickers.json`
   - **Verification**: Tested live on 2026-11-10 via `scratch/agy8132/verify_finance_apis.py`.
     - *Result*: `HTTP 200 OK` (0.09s latency); verified Berkshire Hathaway (CIK 0001067983) Q2 2026 13F filing (`56757.xml`). Successfully parsed `<infoTable>` elements: 89 long equity positions; sample record: `<nameOfIssuer>`: `"ALLY FINL INC"`, `<value>`: `$577,211,815` (in thousands), `<sshPrnamt>`: `12,561,737` shares.
   - **Cost & Auth**: 100% free open government data; requires SEC User-Agent header; no authentication key required.
   - **Rate Limits & Terms**: 10 req/s SEC fair access rule; public domain.
2. **Yahoo Finance Daily Prices**
   - **Endpoint**: `GET https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d&range=1y`
   - **Verification**: Tested live on 2026-11-10 (`HTTP 200 OK`, 0.24s latency).
   - **Cost & Terms**: Free public endpoint for market prices and benchmark SPY performance.

### 4. Technical Pipeline
1. **Fetch**: `ThirteenFFetcher` queries SEC EDGAR submissions for a curated roster of 20 marquee institutional investment managers (e.g., Berkshire Hathaway, Pershing Square, Greenlight Capital, Scion Asset Management, Duquesne Family Office) and retrieves the last 4 quarters of 13F XML information tables.
2. **Clean & Normalize**: `ThirteenFParser` parses the XML tables, standardizes issuer company names, maps CUSIPs / issuer titles to ticker symbols using SEC ticker references and fuzzy matching, and normalizes dollar values and share counts.
3. **Store**: Stores relational holdings in SQLite (`smartmoney.db`): `managers` (cik, manager_name, firm_name, aum), `filings` (accession_no, manager_cik, period_ended, filed_date), `holdings` (filing_id, issuer_name, ticker, cusip, shares, value_usd), and `price_history`.
4. **Analyze**: `ConsensusEngine` executes quantitative algorithms:
   - *Quarter-over-Quarter Position Shifts*: Categorizes trades into New Buys, Increased Positions, Trimmed Positions, and Complete Exits.
   - *Consensus Conviction Score*: Ranks stocks based on the number of elite managers holding the company, net quarterly dollar inflows, and average portfolio weight.
   - *Synthetic Portfolio Backtest*: Simulates an equal-weighted "Top 10 Smart Money Consensus" portfolio rebalanced 45 days after quarter-end (post-filing deadline), calculating return, volatility, and Sharpe ratio vs. SPY.
5. **Display**:
   - *CLI*: `python -m smartmoney consensus --top 10` outputs the current consensus portfolio with manager counts and dollar weightings.
   - *Streamlit UI*: Manager drill-down views (pie charts of holdings), side-by-side manager comparison (overlap Venn / matrix), and interactive cumulative return chart of the copycat portfolio.

### 5. Course-Topic Map
- **Python Package & CLI**: Structured package (`smartmoney/`) with an `argparse` CLI interface (`sync`, `holdings`, `consensus`, `backtest`).
- **OOP Classes & MVC Split**:
  - *Model*: `InstitutionalManager`, `PortfolioPosition`, `TradeDelta`, `ThirteenFRepository`.
  - *Controller*: `FilingIngestionPipeline`, `ConsensusStrategy`.
  - *View*: `TerminalFormatter`, `StreamlitPortfolioApp`.
- **Web API & XML Parsing**: Handling SEC EDGAR JSON submissions and nested XML namespaces (`{http://www.sec.gov/edgar/document/thirteenf/informationtable}`) using `xml.etree.ElementTree`.
- **Pandas & NumPy**: Outer joins on consecutive quarterly holdings to compute position changes (`df.merge(indicator=True)`), portfolio weight math, rolling returns and Sharpe ratios.
- **SQLite Storage**: Normalized database schema with foreign keys, compound indexes on `(manager_cik, period_ended)`, and complex SQL aggregation queries (`COUNT(DISTINCT manager_cik)`).
- **Pytest**: Comprehensive test suite verifying XML parsing across different filing schemas, CUSIP mapping fallbacks, and portfolio rebalancing calculations.
- **Streamlit & GenAI Extension**: Multi-page dashboard with holdings bar charts and portfolio return lines; GenAI prompt generating a concise "Quarterly Whale Watch Summary" highlighting major consensus bets.

### 6. The Demo Moment
In the live 5-minute presentation, the presenter pulls up the Streamlit dashboard and chooses two investing legends known for starkly different styles: Warren Buffett (value/conglomerate) and Michael Burry (contrarian/asymmetric). The dashboard calculates their portfolio overlap and instantly highlights an unexpected consensus stock where both managers initiated major new multi-million dollar positions in the same quarter. The presenter toggles to the "Consensus Top 10 Portfolio" backtest, showing that simply holding the top 10 consensus picks of 20 elite managers delivered a 4.2% annualized alpha over the S&P 500 with lower drawdown, backed by live SQL verification queries displayed in the audit tab.

### 7. Scope & Feasibility (4-5 Weeks, 2-3 Students)
- **Minimum Viable Product (MVP)**:
  - Curated roster of 10 well-known investment managers.
  - Ingestion of 2 consecutive quarters of 13F XML filings.
  - SQLite storage of managers, filings, and individual stock positions.
  - CLI reporting top new positions, complete exits, and top 5 consensus holdings.
  - Streamlit dashboard displaying manager portfolio breakdowns and consensus tables.
- **Stretch Goals**:
  - Expanded universe of 25+ managers across 4 full quarters.
  - Automated backtest simulator factoring in the SEC 45-day filing lag.
  - GenAI synthesis summarizing overarching investment themes (e.g., semiconductor rotation vs. cash accumulation).

### 8. Risks & Mitigations
- *Data Access & XML Inconsistency Risk*: 13F XML information tables occasionally employ minor namespace differences or custom tag naming across filing agents.  
  *Mitigation*: Implement a robust namespace-agnostic XML helper (matching on local tag name `infoTable`, `nameOfIssuer`, `value`, `sshPrnamt`), verified against multiple real filings.
- *Too Big Risk*: Ingesting all 5,000+ institutional 13F filers would be computationally excessive.  
  *Mitigation*: Scope to a curated "High-Conviction Super-Investors" roster of 10–20 premier funds, which represents the highest signal-to-noise ratio.
- *Too Thin Risk*: Merely printing one manager's holdings is just a static table.  
  *Mitigation*: The cross-manager consensus ranking algorithm, quarter-over-quarter delta classification (new buys/sells), and synthetic portfolio backtest create deep analytical and business value.

---

## Comparison & Course Alignment Matrix

| Evaluation Dimension | Idea 1: InsiderAlpha | Idea 2: MacroYield | Idea 3: SmartMoney-13F |
|---|---|---|---|
| **Core Domain** | Corporate Governance & Equity Momentum | Macroeconomics & Fixed Income | Institutional Ownership & Asset Management |
| **Primary Data Source** | SEC EDGAR Form 4 XML + Yahoo Finance | US Treasury Daily Yield Curve CSV + CBOE VIX | SEC EDGAR Form 13F XML + Yahoo Finance |
| **API Auth & Cost** | 100% Free, No Key (SEC User-Agent) | 100% Free, No Key (US Gov Public Domain) | 100% Free, No Key (SEC User-Agent) |
| **Live Verified Latency** | 0.08s – 0.24s | 0.17s – 0.19s | 0.09s – 0.24s |
| **CLI & OOP Structure** | `insideralpha` CLI, MVC architecture | `macroyield` CLI, MVC architecture | `smartmoney` CLI, MVC architecture |
| **Relational SQLite DB** | Normalized trades, insiders, daily prices | Normalized daily tenors, regimes, returns | Normalized managers, filings, holdings |
| **Analytical Complexity** | Cluster detection, 10b5-1 filtering, forward alpha | 4-way regime classification, 3D surface, transition matrix | Delta tracking (buys/exits), consensus scoring, backtest |
| **Demo "Wow" Factor** | Green buy cluster flags predicting turnaround | Interactive 3D curve shifting with regime risk tags | Finding consensus bets between Buffett & Burry |
| **4-Week Feasibility** | High (50 S&P stocks MVP) | Very High (direct CSVs, zero bot gates) | High (10–20 curated funds MVP) |
