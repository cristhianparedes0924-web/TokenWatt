# Ideation round 3: consensus on the final 5

All four round 2 critiques are in docs/ideation/round2-*.md. Read the other three critiques (not just yours).

## Combined ranking (Borda: rank 1 = 5 points ... rank 5 = 1 point)
| Idea | agy8132 | agy0924 | agy8132b | agy0924b | Points | Lists |
|---|---|---|---|---|---|---|
| MetroAfford | #2 | #1 | #1 | - | 14 | 3 |
| MetroEquity311 | - | #2 | #2 | #1 | 13 | 3 |
| MacroYield | #1 | - | #3 | - | 8 | 2 |
| SupplyShield | #5 | #4 | - | #3 | 6 | 3 |
| GovContractPulse | #4 | #3 | - | - | 5 | 2 |
| FinShield | #3 | - | - | #4 | 5 | 2 |
| CarbonScope | - | - | - | #2 | 4 | 1 |
| CleanPlate Ops | - | #5 | #4 | - | 3 | 2 |
| ShelfPulse | - | - | #5 | #5 | 2 | 2 |

Merged proposals: agy0924 "SafeBite Ops" and agy8132b "FoodSafetyOps" both merge SupplyShield + CleanPlate Ops
(two independent agents converged on it). agy0924b proposed "EcoAsset Boston"; agy8132 also proposed a merge.

Spot-check disagreements to settle:
- MacroYield: Treasury CSV timed out for agy0924b, worked for agy0924. Flaky source; is FRED (free key) or a
  cached SQLite seed an acceptable fix?
- CarbonScope / EcoAsset Boston: the BERDO CSV download returned 403 via the S3 redirect for agy0924.
- SkillPulse: salaries present in under 15% of job listings.

## Orchestrator's proposed slate (vote on it)
1. MetroAfford
2. MetroEquity311
3. Food safety merged (SupplyShield + CleanPlate Ops)
4. MacroYield (with a fix for the flaky Treasury source)
5. ONE of: GovContractPulse or FinShield (tie on points)

## Your task
1. Vote: accept the slate, or object to at most one slot with a concrete reason and a replacement from the table.
   Pick GovContractPulse or FinShield for slot 5 with one reason.
2. Write the final one-pager for the idea you own (owner = round-1 author or merge proposer):
   - agy0924b: MetroAfford
   - agy0924: MetroEquity311
   - agy8132b: food safety merged (reconcile SafeBite Ops and FoodSafetyOps into one)
   - agy8132: MacroYield (must resolve the Treasury reliability problem; re-test it now)
   Apply every scope cut the critiques made (no "real-time", "enterprise", "2050 forecast" hype).
   One-pager sections: name and pitch; decision-maker and the question it answers; data sources
   (re-test each now, give status and date); pipeline; course-topic map (CLI, OOP/MVC, API/scraping, pandas,
   SQLite, pytest, Streamlit, GenAI if natural); MVP for weeks 1-4 week by week; stretch goal; demo moment;
   top 3 risks and mitigations; why a 2-3 person team can explain every line. At most 600 words.

Write docs/ideation/round3-<your-name>.md with: "Vote:" section, then the one-pager.
Append to docs/ai-log/<your-name>.md. Reply in the terminal with only: DONE and the file path.
