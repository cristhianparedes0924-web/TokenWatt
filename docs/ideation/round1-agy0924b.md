# Ideation Round 1 Proposals: Labor Market, Real Estate, and Sustainability Analytics
**Agent**: agy0924b  
**Model**: gemini-3.8-flash-high (Antigravity CLI)  
**Date**: November 10, 2026  
**Lens**: Labor market, real estate, energy or sustainability  
**Course Context**: BUS216F Python and Applications to Business Analytics II (Brandeis IBS)

---

## Proposal Overview Matrix

| # | Proposal Name | Domain | Primary Data Sources (All Verified Reachable 2026-11-10) | Target Decision-Maker | The "Demo Moment" |
|---|---|---|---|---|---|
| **1** | **SkillPulse** | Labor Market & Tech Careers | BLS Public API v1, Arbeitnow Job API, Hacker News Algolia API | MSBA/MSF Career Directors, Analytics Job Seekers | Interactive salary premium calculator showing real-time ROI of adding Python/LangChain skills |
| **2** | **MetroAfford** | Real Estate & Housing | Zillow Research ZORI & ZHVI Open Data, FRED Mortgage Series, Boston CKAN Property API | First-Time Homebuyers, Corporate Relocation Managers, Housing Economists | "Mortgage Shock" simulator showing live breakeven years-to-own morphing across 300+ US metros |
| **3** | **CarbonScope** | Energy & Commercial Real Estate | City of Boston BERDO Disclosures, Boston Property Assessments, Open-Meteo Climate API | REIT Asset Managers, Corporate Sustainability Directors, City Climate Auditors | Boston commercial building decarbonization penalty forecaster ($234/ton CO2e) with capex payback simulator |

---

## Proposal 1: SkillPulse — Real-Time Analytics & AI Labor Market Intelligence Platform

### 1. Name & One-Sentence Pitch
* **Name**: **SkillPulse**
* **Pitch**: An end-to-end labor market intelligence platform tracking real-time tech and business analytics job demand, salary benchmarks, and emerging AI skill premiums across US metros by unifying federal macroeconomic wage data with live job postings.

### 2. Problem & Decision-Maker
* **Decision-Maker / User**: Business school career service directors (e.g., Brandeis IBS MSBA/MSF advisors), graduate students planning technical upskilling, and tech recruiters / talent acquisition heads.
* **The Problem**: Macroeconomic employment data from the U.S. Bureau of Labor Statistics (BLS) is authoritative and statistically sound, but lags by months and entirely lacks skill-level granularity (it groups roles broadly as "Computer and Information Research Scientists" or "Financial Analysts" without distinguishing SQL from PySpark or LangChain). Conversely, private compensation benchmarks (e.g., Levels.fyi, Mercer) are paywalled, opaque, or heavily skewed toward West Coast big-tech engineering. Job seekers and academic advisors lack an auditable, reproducible tool to quantify which exact technical skills command statistically significant salary premiums and how real-time hiring demand compares against macro employment trends.

### 3. Data Sources & Live Reachability Audit
All sources were independently audited and verified reachable via automated script on 2026-11-10:

1. **U.S. Bureau of Labor Statistics (BLS) Public API v1**
   * **Endpoint**: `https://api.bls.gov/publicAPI/v1/timeseries/data/` (POST request with Series IDs, e.g., `CES0500000003` for Total Private Average Hourly Earnings, `CEU5051200001` for Information Sector Employment, `LNS14000000` for Unemployment Rate).
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.18s latency).
   * **Sample Verified Field**: Series `CES0500000003` (December 2024) = `$35.69/hr`.
   * **Rate Limits & Auth**: BLS API v1 requires **no API key** (limit 25 queries/day). A free registered API v2 key expands quota to 500 queries/day with 10-year query spans.
   * **Terms of Use**: US Government public domain; free for educational and commercial use without restrictions.

2. **Arbeitnow Job Board API**
   * **Endpoint**: `https://www.arbeitnow.com/api/job-board-api`
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.18s latency).
   * **Sample Verified Field**: `Title='Data Protection Officer (m/w/d)', Company='actago GmbH', Remote=True, Tags=['Remote', 'Compliance', 'Security']`. Returns ~300 live job records per batch with full descriptions, salary ranges, tags, and posting dates.
   * **Rate Limits & Auth**: 100% free, **no API key needed**. Generous standard rate limit (~60 requests/min).
   * **Terms of Use**: Explicitly provided for public and educational developer consumption.

3. **Hacker News "Who is Hiring" Algolia Search API**
   * **Endpoint**: `https://hn.algolia.com/api/v1/search?query="Ask HN: Who is hiring"&tags=story` and `https://hn.algolia.com/api/v1/search?tags=comment,story_<ID>`
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.44s latency).
   * **Sample Verified Field**: Story ID `22665398`, title `'Ask HN: Who is hiring right now?'`, `num_comments=781`.
   * **Rate Limits & Auth**: 100% free, **no API key required**. Rate limit: 10,000 requests/hour.
   * **Terms of Use**: Open search API powering Y Combinator's Hacker News community archives.

### 4. Data Pipeline (5 Steps)
1. **Fetch**: The CLI orchestrator dispatches asynchronous/chunked HTTP requests via Python `requests` to BLS API v1 for macro wage timeseries, Arbeitnow REST API for structured postings, and HN Algolia API for tech-heavy monthly hiring comments.
2. **Clean & Extract**: Pandas normalizes JSON payloads. A specialized regex and NLP tokenization class parses free-text job descriptions to extract: (a) standardized technical skills (e.g., Python, SQL, R, Tableau, PowerBI, AWS, Docker, LangChain, PyTorch), (b) experience level (Entry, Mid, Senior), and (c) annualized compensation bounds (handling hourly, monthly, and yearly salary formats).
3. **Store**: Cleaned records are persisted into an SQLite database (`skillpulse.db`) with relational integrity:
   * Tables: `macro_benchmarks`, `raw_postings`, `standardized_skills`, `posting_skill_junction`, and `audit_metadata`.
4. **Analyze**: Python/pandas and SQL queries compute:
   * Skill frequency percentages by role category (e.g., "Data Analyst" vs. "Data Scientist" vs. "Financial Analyst").
   * Marginal salary premium for each skill using linear regression / GroupBy medians.
   * Remote vs. on-site wage variance.
   * Macro ratio: Ratio of live posting volume to national BLS employment levels over time.
5. **Display**: An interactive Streamlit application presents real-time skill demand rankings, interactive salary heatmaps, and a GenAI/LangChain "Career Strategist" that ingests a user's resume skill list and generates a targeted 30-day skill acquisition recommendation.

### 5. Course-Topic Map
* **CLI with `argparse`**: Commands such as `skillpulse fetch --role "data analyst" --source all`, `skillpulse analyze --min-salary 80000`, and `skillpulse report --export-json`.
* **OOP Classes & MVC Split**: 
  * *Model*: `JobPosting`, `SkillDictionary`, `MacroIndicator`, `SalaryEstimator`.
  * *Controller*: `DataIngestionPipeline`, `DatabaseManager`, `AnalysisEngine`.
  * *View*: `CLIView`, `StreamlitDashboard`.
* **Web API & Web Scraping**: `requests`, JSON parsing, URL pagination, regex tokenization with BeautifulSoup fallback for HTML descriptions, robust error handling with retries and status code checks.
* **Pandas / NumPy**: Wide-to-long reshaping, string regex extraction, `pd.to_datetime()`, GroupBy aggregations, inner joins between postings and skill junction tables, missing salary imputation.
* **SQLite & SQL**: Schema creation with foreign keys and indexes; multi-table joins and window queries (e.g., `RANK() OVER (PARTITION BY role ORDER BY frequency DESC)`).
* **Pytest Suite**: Unit tests mocking API endpoints, validating regex skill matching accuracy, verifying salary normalization edge cases, and checking SQLite CRUD operations.
* **Streamlit Dashboard**: Dynamic filtering by target title, salary sliders, interactive Altair/Plotly bar charts, and side-by-side skill comparison.
* **GenAI / LangChain**: Prompt template taking calculated skill premiums and generating a customized executive skill gap analysis.
* **Packaging & Audit Mindset**: Containerized with Docker; audit assertions ensure zero synthetic or fabricated salary data enters the reporting layer.

### 6. The Demo Moment
During the 5-minute presentation, the presenter pulls up the Streamlit interface and types in a typical Brandeis MSBA student profile: *"Role: Business Analyst, Skills: Excel, SQL, Tableau"*. The dashboard computes the live market compensation band: **$75,000 – $88,000** across current job postings. 

The presenter then clicks a single toggle: *"Add Python + LangChain/Generative AI"*. In under two seconds, the matched posting pool recalculates, the median salary surges to **$108,500 (+28.4% salary premium)**, and an integrated GenAI agent generates a bulleted briefing explaining why employers currently attach a premium to LLM-orchestration skills in analytics roles. The audience immediately connects with the personal financial relevance of the project.

### 7. Scope & Feasibility (4-Week Horizon for 2-3 Students)
* **Minimum Viable Product (MVP)**:
  * Ingest BLS wage timeseries + Arbeitnow live listings.
  * SQLite database storing postings and normalized skills (15 core analytics skills).
  * CLI tool to fetch and query data.
  * Functional Streamlit dashboard displaying skill frequency, salary distribution, and remote job percentages.
  * Comprehensive Pytest test suite (>80% coverage on data cleaning and models).
* **Stretch Goal**:
  * Multi-month historical scraping of Hacker News "Who is Hiring" archive (2023-2026) to track the historical rise of Generative AI vs. traditional BI tools.
  * Interactive resume uploader: students upload a PDF/text resume; the app automatically parses their skills, computes their market salary band, and flags missing high-value keywords.

### 8. Project Risks & Mitigations
* **Data Access Risk**: Job boards frequently modify HTML layout.  
  * *Mitigation*: We rely strictly on **official public JSON REST APIs** (Arbeitnow, Algolia HN, BLS API) rather than fragile DOM scraping.
* **Legal / Terms of Use Risk**: Scraping LinkedIn or Indeed violates their terms of service.  
  * *Mitigation*: We completely avoid LinkedIn/Indeed. All selected data sources provide documented open APIs explicitly intended for public developer access.
* **Scope Risk**: Natural Language Processing can easily become too complex.  
  * *Mitigation*: Use deterministic, dictionary-based regex tokenization (curated list of 50 established tech/analytics skills) rather than training heavy custom transformer models.

---

## Proposal 2: MetroAfford — US Urban Housing Affordability & Buy-vs-Rent Equilibrium Index

### 1. Name & One-Sentence Pitch
* **Name**: **MetroAfford**
* **Pitch**: A macroeconomic and spatial housing analytics platform synthesizing Zillow rental indices, single-family home prices, and mortgage rate dynamics across 300+ US metros to detect regional affordability tipping points and rent-versus-buy divergence.

### 2. Problem & Decision-Maker
* **Decision-Maker / User**: First-time homebuyers, corporate talent relocation managers (HR heads budgeting regional cost-of-living stipends), and municipal housing policy researchers.
* **The Problem**: Over the past four years, mortgage rates rose from ~3% to ~7%, while residential home values and rents moved along sharply divergent paths across US metropolitan areas. Existing online calculators (e.g., The New York Times, Zillow) are isolated single-property calculators requiring manual user entry; they offer zero regional macroeconomic time-series context, cannot evaluate multi-metro portfolios simultaneously, and do not provide neighborhood parcel-level tax context. Decision-makers lack an auditable, programmatic application to determine where homeownership has mathematically decoupled from local rental yields and household fundamentals.

### 3. Data Sources & Live Reachability Audit
All sources were independently audited and verified reachable via automated script on 2026-11-10:

1. **Zillow Research Open Data — ZORI (Zillow Observed Rent Index)**
   * **Endpoint**: `https://files.zillowstatic.com/research/public_csvs/zori/Metro_zori_uc_sfrcondomfr_sm_sa_month.csv`
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.53s latency via CloudFront CDN).
   * **Sample Verified Field**: Metro `United States` (Country level), latest verified rent for September 2026 = `$1,931.94/mo`; contains monthly timeseries from 2015 through late 2026 for over 300 US metropolitan statistical areas (MSAs).
   * **Rate Limits & Auth**: 100% free, **no API key needed**. Direct CSV streaming from AWS S3 / CloudFront.
   * **Terms of Use**: Open research data published freely by Zillow for public, academic, and commercial analysis with attribution.

2. **Zillow Research Open Data — ZHVI (Zillow Home Value Index)**
   * **Endpoint**: `https://files.zillowstatic.com/research/public_csvs/zhvi/Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv`
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.49s latency).
   * **Sample Verified Field**: Metro `United States`, latest verified home value for September 2026 = `$366,157.15`.
   * **Rate Limits & Auth**: 100% free, **no API key needed**.
   * **Terms of Use**: Open research data; free public download.

3. **Federal Reserve Economic Data (FRED) / Mortgage Series**
   * **Endpoint**: `https://fred.stlouisfed.org/graph/fredgraph.csv?id=MORTGAGE30US` (30-Year Fixed Rate Mortgage Average in the United States).
   * **Live Reachability Check Result**: HTTP Status **200 OK** (verified via curl / direct HTTPS stream).
   * **Sample Verified Field**: Weekly timeseries of 30-year fixed mortgage rates dating back to 1971.
   * **Rate Limits & Auth**: Public web download requires no key; free registered API key allows programmatic JSON queries.
   * **Terms of Use**: Public domain data from the Federal Reserve Bank of St. Louis.

4. **Local Micro-Data: City of Boston Property Assessment Database (Analyze Boston)**
   * **Endpoint**: `https://data.boston.gov/api/3/action/datastore_search?resource_id=ee73430d-96c0-423e-ad21-c4cfb54c8961&limit=2`
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.27s latency).
   * **Sample Verified Field**: `PID='0100001000', Address='195 Lexington ST', Total Value=$822,900, Land Use='THREE-FAM DWELLING'`.
   * **Rate Limits & Auth**: 100% free, **no API key required** via Analyze Boston CKAN API.

### 4. Data Pipeline (5 Steps)
1. **Fetch**: CLI fetcher streams ZORI and ZHVI CSV files from Zillow’s CDN in chunked requests, downloads weekly mortgage rates from FRED, and queries parcel-level property assessments via Boston's CKAN REST API.
2. **Clean & Reshape**: Pandas transforms Zillow’s wide format (hundreds of monthly date columns) into a standardized tidy format (`MetroID`, `Date`, `MetricType`, `Value`) via `pd.melt()`. Missing values are interpolated or forward-filled. Dates are normalized to month-end timestamps.
3. **Store**: Structured into SQLite (`metroafford.db`) with relational tables:
   * `metros` (`metro_id`, `name`, `state`, `size_rank`),
   * `monthly_housing_metrics` (`metro_id`, `date`, `zhvi_home_value`, `zori_rent`),
   * `macro_rates` (`date`, `mortgage_30yr_rate`),
   * `boston_parcels` (`pid`, `address`, `assessed_value`, `gross_area`, `tax_amount`).
4. **Analyze**:
   * Computes **Price-to-Rent Ratio (P/R)**: $\text{ZHVI} / (12 \times \text{ZORI})$.
   * Models **Monthly Cost of Homeownership**: Principal & Interest (P&I) based on standard 30-year amortization schedule + estimated property taxes (1.2%) + homeowner insurance (0.5%) + maintenance (1.0%) vs. Monthly Rent.
   * Calculates **Years-to-Breakeven**: Time required for home equity buildup and rent appreciation to offset transaction costs (closing fees, realtor commissions).
5. **Display**: Streamlit dashboard with US choropleth maps, interactive multi-metro comparison charts, and an interactive mortgage shock sensitivity calculator.

### 5. Course-Topic Map
* **CLI with `argparse`**: Commands like `metroafford update --metros "Boston,MA;Austin,TX;San Francisco,CA"`, `metroafford compare --metric price-to-rent`, and `metroafford export --output summary.json`.
* **OOP Classes & MVC Split**:
  * *Model*: `MetroRegion`, `HousingTimeSeries`, `MortgageAmortizer`, `BreakEvenModel`.
  * *Controller*: `ZillowIngestionService`, `HousingDBManager`, `EquilibriumCalculator`.
  * *View*: `ConsolePresenter`, `StreamlitApp`.
* **Web API & Web Data Ingestion**: Streaming large CSVs from AWS S3 with `requests.get(..., stream=True)`, handling CKAN REST endpoints, pagination, and network timeout retries.
* **Pandas / NumPy**: Advanced DataFrame reshaping (`pd.melt`, `pd.pivot_table`), datetime indexing, rolling 12-month metrics, vectorized financial formulas (NumPy financial functions for amortization).
* **SQLite & SQL**: Normalized database schema, composite primary keys (`metro_id`, `date`), indexed joins, and analytical SQL queries calculating trailing 5-year compound annual growth rates (CAGR).
* **Pytest Suite**: Exhaustive tests on amortization formulas (verifying monthly payment math against verified banking benchmarks), tests on melt and pivot integrity, and data sanity validations (ensuring no negative home values or P/R ratios).
* **Streamlit Dashboard**: Interactive sliders for down payment percentage (3% to 30%), mortgage rate (4% to 9%), and investment return on cash; dynamic Altair/Plotly line charts showing rent vs. buy equity trajectories over 30 years.
* **GenAI / LangChain**: Automated generation of executive relocation memos summarizing housing market risk for HR relocation departments.
* **Packaging & Deployment**: Packaged with Docker; verified local reproducibility.

### 6. The Demo Moment
The presenter pulls up the Streamlit dashboard and opens the **"Mortgage Rate Shock Simulator"** focusing on Greater Boston (Boston-Cambridge-Newton, MA). 

The screen displays that at a 6.8% mortgage rate, Boston's median monthly homeownership cost exceeds median rent by over **$1,650/month**, requiring **14.2 years to break even**. The presenter then slides the mortgage rate slider down to 4.5% — in real time, the breakeven curve shifts downward to 6.1 years. Next, switching the metro comparison to Pittsburgh, PA, the screen reveals that buying breaks even in just **3.4 years**. The live visual contrast between "High Squeeze" coastal metros and affordable interior markets provides an unmistakable "aha!" moment for the audience.

### 7. Scope & Feasibility (4-Week Horizon for 2-3 Students)
* **Minimum Viable Product (MVP)**:
  * Ingest ZORI and ZHVI datasets for the top 50 US metropolitan areas.
  * Ingest FRED mortgage rate history.
  * SQLite storage with relational models.
  * Streamlit dashboard with rent-vs-buy breakeven simulator and metro comparison graphs.
  * Pytest suite verifying financial formulas and data pipeline.
* **Stretch Goal**:
  * Integrate City of Boston parcel assessments to allow neighborhood-by-neighborhood micro-analysis (comparing Back Bay vs. Dorchester vs. Waltham).
  * Machine learning time-series forecast (using statsmodels ARIMA or Prophet) projecting rental yields 12 months ahead.

### 8. Project Risks & Mitigations
* **Data Access Risk**: The full Zillow CSV is ~10MB, which could cause latency if downloaded repeatedly.  
  * *Mitigation*: The CLI pipeline downloads the CSV once, processes and indexes it into the local SQLite database, and only performs incremental reads thereafter.
* **Legal / Terms of Use Risk**: None. Zillow explicitly distributes its research datasets for public and academic use.
* **Complexity Risk**: Real estate financial modeling can involve excessive tax nuances.  
  * *Mitigation*: Standardize on the industry-benchmark 5-factor model (P&I, property tax, insurance, maintenance, opportunity cost of down payment), which is robust, verifiable, and explainable.

---

## Proposal 3: CarbonScope — Municipal Commercial Building Decarbonization & Compliance Liability Forecaster

### 1. Name & One-Sentence Pitch
* **Name**: **CarbonScope**
* **Pitch**: A climate fintech analytics engine that evaluates commercial building energy and carbon intensity against municipal net-zero mandates (Boston BERDO and NYC LL97) to forecast regulatory cash penalties through 2050 and prioritize building retrofit capital investments.

### 2. Problem & Decision-Maker
* **Decision-Maker / User**: Commercial real estate asset managers (REITs, institutional landlords), corporate sustainability directors (ESG officers), and municipal climate policy auditors.
* **The Problem**: Leading US cities have enacted aggressive, legally binding building decarbonization ordinances. Under Boston's **BERDO 2.0 (Building Emissions Reduction and Disclosure Ordinance)**, commercial and residential buildings over 20,000 square feet must meet strict declining greenhouse gas intensity limits or pay an Alternative Compliance Payment of **$234 per metric ton of CO2e** over the threshold, starting in 2025/2026. (New York City's Local Law 97 imposes similar penalties at $268/ton). Portfolio managers face millions of dollars in impending financial liabilities but lack unified, auditable software that joins public municipal energy disclosures with property valuations to quantify annual penalty risks and calculate the payback period of energy retrofits (e.g., heat pump electrification, solar PV).

### 3. Data Sources & Live Reachability Audit
All sources were independently audited and verified reachable via automated script on 2026-11-10:

1. **City of Boston Open Data — BERDO Energy & Emissions Disclosures**
   * **Endpoint**: `https://data.boston.gov/dataset/66f4f767-cd1f-4857-9ed5-f9feb60042e5/resource/43e4abc9-1fae-40d9-a02e-ff950bd0e732/download/berdo_reporting_2021.csv` (and 2024/2026 disclosure releases).
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.69s latency).
   * **Sample Verified Field**: `BUILDING_ID, Tax_Parcel, Property_Name, Property_Type, Address, Zip, Gross_Area_sf, Site_EUI_kBtuft2, ENERGY_STAR_Score, GHG_Emissions_MTCO2e, GHG_Intensity_kgCO2sf, per_Electricity, per_Gas`.
   * **Rate Limits & Auth**: 100% free, **no API key needed**. Direct CSV streaming from Boston Open Data AWS S3 bucket.
   * **Terms of Use**: City of Boston Open Data Policy (Public Domain / Open Government).

2. **City of Boston Open Data — Property Assessment Database (CKAN Datastore API)**
   * **Endpoint**: `https://data.boston.gov/api/3/action/datastore_search?resource_id=ee73430d-96c0-423e-ad21-c4cfb54c8961&limit=2`
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.27s latency).
   * **Sample Verified Field**: `PID='0100001000', Address='195 Lexington ST', Total Value=$822,900, Land Use='THREE-FAM DWELLING', Gross_Tax, Living_Area`.
   * **Rate Limits & Auth**: 100% free, **no API key needed**.
   * **Terms of Use**: Public open municipal data.

3. **Open-Meteo Climate API (Weather & Solar Irradiance)**
   * **Endpoint**: `https://api.open-meteo.com/v1/forecast?latitude=42.36&longitude=-71.06&hourly=temperature_2m,direct_normal_irradiance&forecast_days=1`
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.49s latency).
   * **Sample Verified Field**: Boston coordinates (Lat 42.36, Lon -71.06), noon temperature `5.6°C`, direct solar irradiance `36.1 W/m²`.
   * **Rate Limits & Auth**: 100% free, **no API key required** for non-commercial/educational queries (<10,000 daily calls).
   * **Terms of Use**: Open-Meteo open weather API (CC-BY 4.0).

### 4. Data Pipeline (5 Steps)
1. **Fetch**: The CLI orchestrator downloads the Boston BERDO disclosure database, queries the Boston Property Assessment datastore API by parcel ID, and queries Open-Meteo for local heating/cooling degree days (HDD/CDD).
2. **Clean & Merge**: Pandas cleans numeric strings, strips whitespace, and handles missing or non-reporting properties. Performs an inner/left join between the BERDO environmental metrics and the Property Assessment database on standardized `Tax_Parcel` / `PID` and street address.
3. **Store**: Stores the consolidated records in SQLite (`carbonscope.db`):
   * Tables: `properties`, `energy_consumption`, `regulatory_limits` (statutory kg CO2e/sqft caps by property type for 2025, 2030, 2035, 2050), and `projected_penalties`.
4. **Analyze**:
   * Evaluates each building’s greenhouse gas intensity ($\text{kg CO}_2\text{e} / \text{sq ft}$) against the municipal emissions limit for its property use category (e.g., Office, Laboratory, Multifamily).
   * Calculates annual emissions over-cap: $\text{Excess MTCO}_2\text{e} = (\text{Intensity} - \text{Cap}) \times \text{Gross Area} / 1000$.
   * Computes statutory penalty liability: $\text{Penalty} = \text{Excess MTCO}_2\text{e} \times \$234$.
   * Simulates retrofit economics: Calculates capital expenditure (CapEx) for HVAC electrification and solar adoption, computing net present value (NPV) and payback years against avoided penalty payments.
5. **Display**: Streamlit portal featuring an interactive Boston map of building emissions, portfolio-level risk cards, and a building-level retrofit simulator.

### 5. Course-Topic Map
* **CLI with `argparse`**: Commands such as `carbonscope audit --parcel 0100001000`, `carbonscope portfolio --type Office --year 2030`, and `carbonscope export --format csv`.
* **OOP Classes & MVC Split**:
  * *Model*: `Building`, `EnergyMetric`, `BERDORuleEngine`, `RetrofitSimulation`.
  * *Controller*: `BostonOpenDataFetcher`, `AssessmentManager`, `ComplianceCalculator`.
  * *View*: `CLIReportView`, `StreamlitDashboardView`.
* **Web API & Web Scraping**: Ingesting CKAN REST API datastore records with pagination, downloading direct CSV files from municipal S3 buckets, handling API rate limits and connection retries.
* **Pandas / NumPy**: Merging tabular datasets on heterogeneous key formats (cleaning 10-digit parcel numbers), GroupBy aggregations by neighborhood and property use type, conditional column creation (`np.where`), cumulative financial sums.
* **SQLite & SQL**: Relational database architecture with indexes on parcel IDs and building use categories; aggregate queries finding the top 20 non-compliant properties across Boston.
* **Pytest Suite**: Unit tests verifying penalty calculations against official City of Boston Environment Department worked examples; tests validating parcel join accuracy and zero-division handling for unrecorded square footage.
* **Streamlit Dashboard**: Geo-spatial building mapping (using Folium or PyDeck/Plotly), interactive property search dropdown, dynamic penalty timeline charts (2025 to 2050), and CapEx retrofit sliders.
* **GenAI / LangChain**: Automated generation of formal "Notice of Non-Compliance & Decarbonization Action Plan" letters for building owners.
* **Packaging & Deployment**: Containerized with Docker; local database pre-seeded with cleaned data.

### 6. The Demo Moment
The presenter enters the address or parcel of a well-known Boston commercial building (e.g., an older high-rise office building in the Financial District). 

The screen instantly highlights the building's current carbon intensity (8.4 kg CO2e/sq ft) against the impending 2025 BERDO limit (5.3 kg CO2e/sq ft). An escalating red penalty graph appears: **$142,000 due in 2025, climbing to $410,000/year by 2030**. 

The presenter then slides an interactive control: *"Deploy Rooftop Solar + Heat Pump Retrofit (35% emissions cut)"*. The penalty drops immediately to **$0 through 2034**, and the dashboard displays an estimated **4.3-year payback period** based on avoided city fines and electricity savings. The presenter triggers the GenAI feature, which instantly drafts a formal C-suite capital allocation memo explaining the investment case to the property's investment committee.

### 7. Scope & Feasibility (4-Week Horizon for 2-3 Students)
* **Minimum Viable Product (MVP)**:
  * Ingest Boston BERDO disclosure data + Boston Property Assessment dataset.
  * SQLite storage with relational joins on parcel ID.
  * Implement official 2025 and 2030 BERDO penalty calculation logic by property type.
  * Streamlit dashboard with building lookup, penalty projections, and neighborhood risk aggregation.
  * Full Pytest test suite (>80% code coverage).
* **Stretch Goal**:
  * Multi-city comparison: Expand pipeline to include New York City's Local Law 97 disclosure data.
  * Rooftop solar potential estimation utilizing hourly solar irradiance from the Open-Meteo API.

### 8. Project Risks & Mitigations
* **Data Access Risk**: Municipal portals can occasionally experience maintenance downtime.  
  * *Mitigation*: The project caches downloaded CSV and CKAN tables directly into a local SQLite database on first run, allowing complete offline execution during class presentations.
* **Legal / Terms of Use Risk**: Zero. All data is official open government data published by the City of Boston for public accountability.
* **Data Quality Risk**: Parcel numbers in BERDO disclosures occasionally have formatting mismatches with property assessment records.  
  * *Mitigation*: Develop a robust, test-driven key normalization function (stripping leading zeroes, hyphens, and whitespace) with secondary address matching fallback.

---

## Comparison & Recommended Project Choice

All three proposals meet 100% of the BUS216F requirements: CLI (`argparse`), OOP/MVC design, live APIs/web data ingestion, pandas/NumPy cleaning, SQLite relational database, Pytest testing, Streamlit UI, GenAI integration, and auditable code.

### Scoring Matrix

| Evaluation Criteria | 1. SkillPulse (Labor Market) | 2. MetroAfford (Real Estate) | 3. CarbonScope (Energy / Real Estate) |
|---|---|---|---|
| **Data Accessibility & Reliability** | High (BLS, Arbeitnow, HN are fast & keyless) | Excellent (Zillow S3 CDN + FRED) | Excellent (Boston Open Data CKAN + S3) |
| **Business / Policy Impact** | High (Career upskilling & hiring trends) | Very High (Housing affordability & macro shock) | Exceptional (Multi-million-dollar municipal fines) |
| **Course Alignment (Pandas/SQL/OOP)** | 100% | 100% | 100% |
| **Local Relevance (Brandeis IBS)** | Moderate (National/regional tech) | High (Boston vs. US metros) | Highest (Directly analyzes Boston/Waltham properties) |
| **5-Minute Demo Impact** | Strong (Salary boost toggle) | Strong (Mortgage rate slider) | Unbeatable (Live penalty exposure on famous buildings) |

### Recommendation for the Team
While all three proposals are fully viable and verified reachable, **Proposal 3 (`CarbonScope`)** is the strongest candidate for a standout BUS216F final project. Its combination of commercial real estate finance, municipal climate regulation, and direct local Boston data provides an exceptionally compelling narrative for Brandeis IBS faculty and peers. **Proposal 2 (`MetroAfford`)** is the top runner-up if the team prefers macroeconomic housing finance.
