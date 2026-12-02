# Data feasibility assessment — Beyond the Odds

Assessment date: December 1, 2026 (America/New_York). Scope: feasibility only. No modeling, feature engineering pipeline, website, or dependencies were implemented.

## Decision

**Conditionally feasible with public data.** The central access hurdle is cleared: actual pre-election Polymarket price histories were recovered for all 35 candidate 2026 Senate races. This is an access count, not a final eligible evaluation sample. Contract review, nominee mapping, official-result verification, and race exclusions remain necessary.

Recommend Polymarket as the single benchmark, a small regularized logistic regression, and five core predictors. Defer same-seat Senate margin, income, hybrid modeling, and swing analysis. The defensible question is: **“How did a simple state-fundamentals model compare with Polymarket's probabilities for eligible 2026 Senate races?”** A standalone fundamentals model cannot establish that adding fundamentals to market information improves forecasting.

## What was actually verified

| Item | Verified finding | Remaining qualification |
| --- | --- | --- |
| Historical Senate returns | MIT/Harvard Dataverse v8, 1976–2024; file downloaded and parsed, 3,945 candidate records | Not all records are eligible races; no cleaning completed |
| 2010–2024 Senate counts | 37, 33, 36, 34, 35, 35, 35, 35 general-election groups by cycle: **280 total** | Groups use state, year, district, special status; seat/date audit and runoff handling required |
| Historical presidential returns | Dataverse v10 metadata identifies `1976-2024-president.csv`, file 13887042 | Full presidential file not downloaded in this assessment |
| 2026 election universe | 33 Class II seats plus Florida/Ohio specials: **35 candidate races** | Final eligibility and certification not audited across all states |
| Polymarket 2026 histories | **35/35 candidate races have returned in-window prices**; selected observations 36–40 seconds before cutoff | 34 party contracts plus Alaska's Mary Peltola candidate contract; full rule equivalence review pending |
| Final matched sample | **Not yet established** | 35 is the upper bound, not a verified model-ready count |
| Kalshi | NC contract metadata and 137 one-minute candles recovered in the checked 24-hour window | Statewide coverage not enumerated; NC rules concern being sworn in, rather than simply winning |
| 2026 official results | NC certified results inspected; Alaska's official-result access point identified | Only NC's Senate totals inspected; no national certified-results dataset assembled |
| Unemployment | BLS September 2026 archived release readable via web; all states and year-over-year comparisons | Direct BLS HTTP request returned 403; FRED requests timed out |
| Education | ACS schema verified; direct data query returned a “Missing Key” HTML page | Free Census API key or official bulk download needed |
| Income | BEA annual real-income release identified | Attempted SARPI ZIP returned HTML, not data; omit from MVP |

The historical count normalizes `gen`/`GEN` and groups by `(state_po, district, special)` within year. It excludes runoff rows and the calendar-year 2021 Georgia runoff records; later processing must map runoffs to their originating election cycle. It is not a claim of 280 independent, usable observations. Expect roughly 250–275 eligible historical observations as a planning estimate only, depending on exclusions. There are just eight even-year national cycles, limiting independent information about national conditions.

## Sources, exact access routes, and limitations

### Historical Senate results — MIT Election Data and Science Lab

- Catalog: https://electionlab.mit.edu/data (its visible Senate title still says 1976–2020).
- Canonical dataset: https://doi.org/10.7910/DVN/PEJ5QU
- Metadata: `GET https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:10.7910/DVN/PEJ5QU`
- Verified download: https://dataverse.harvard.edu/api/access/datafile/13887039?format=original
- Codebook: https://dataverse.harvard.edu/api/access/datafile/6708560
- Coverage/granularity: 1976–2024, statewide candidate returns; also includes 2021 runoff records. Version 8 released May 11, 2026.
- Observed columns: `year, state, state_po, state_fips, state_cen, state_ic, office, district, stage, special, candidate, party_detailed, writein, mode, candidatevotes, totalvotes, unofficial, version, party_simplified`.
- Joins: padded state FIPS, cycle, manually verified Senate class/seat, stage and special status. **Seat class, exact election date and incumbency are absent.** `district=statewide` is not a seat identifier.
- Quality/missingness: official-source compilation; reconcile fusion-party lines, vote modes, uncontested placeholders, independent candidates and runoff stages. Codebook prose still references older coverage, so use file/schema/version evidence together.
- Timing: historical outcome data are usable for later cycles; never use the concurrent presidential result or post-cutoff runoff in a predictor.
- Rights/access: metadata confirms CC0 1.0; attribute MEDSL. Initial requests returned 403/robot challenge; subsequent API access succeeded with a descriptive User-Agent. Access is intermittent.
- Complexity: low for returns, medium for seat and incumbency enrichment.

### Presidential results — MEDSL; FEC cross-check

- Dataset: https://doi.org/10.7910/DVN/42MVDX
- Metadata: `GET https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:10.7910/DVN/42MVDX`
- Metadata-identified download: https://dataverse.harvard.edu/api/access/datafile/13887042?format=original
- Statewide candidate returns, 1976–2024; metadata confirms CC0 1.0. Expected fields include year, state/FIPS, candidate, party, candidate votes and total votes; inspect actual CSV before implementing transformations.
- FEC results index: https://www.fec.gov/introduction-campaign-finance/election-results-and-voting-information/
- FEC 2024 presidential spreadsheet linked by that index: https://www.fec.gov/documents/5645/2024presgeresults.xlsx
- FEC 2022 workbook download succeeded (3,179,722 bytes): https://www.fec.gov/resources/cms-content/documents/federalelections2022.xlsx
- FEC supplies certified historical results, with publication lag. Its index currently lists full compilations through 2022 and separate 2024 presidential results; do not assume an available 2026 national workbook. A guessed 2024 full-compilation PDF URL returned 403.
- Join by state and latest **completed, known** presidential election before cutoff: e.g. 2020 Senate uses 2016 presidential returns; 2026 Senate uses 2024. Data from at least 2008 are needed for 2010 predictors.
- FEC federal publications are publicly accessible; retain attribution. Candidate naming/fusion lines need reconciliation; the full presidential missingness audit is pending. Complexity: low.

### 2026 results, election structure, and incumbency — official authorities

- Senate Class II roster: https://www.senate.gov/senators/Class_II.htm
- NC downloads/index: https://www.ncsbe.gov/results-data/election-results/historical-election-results-data
- NC result ZIP: https://s3.amazonaws.com/dl.ncsbe.gov/ENRS/2026_11_03/results_pct_20261103.zip
- NC certified results by contest: https://s3.amazonaws.com/dl.ncsbe.gov/State_Board_Meeting_Docs/2026-11-24/Canvass/State_Composite_Abstract_Report-Contest-redacted_NCH62_DA21_w.pdf
- Alaska access point: https://www.elections.alaska.gov/election-results/ ; official general-election page: https://www.elections.alaska.gov/election-results/e/
- NC certification dated November 24, 2026: Roy Cooper (DEM) 2,480,649; Michael Whatley (REP) 1,648,867; Michael Dublin (GRE) 36,713; Shannon Bray (LIB) 56,085. This verifies one Democratic pickup, not the size of a national wave or market underestimation.
- NC schema includes election date, contest, candidate/choice, party, total votes and voting-method counts. ZIP is precinct-level and needs aggregation. Use certified contest totals as the cross-check; NC warns its separate precinct-sorted files have statistical noise and are not official-result totals.
- State sources differ in formats, certification dates, runoff and RCV reporting. Record `result_status`, certification date, source URL and retrieval date separately for every race. Do not equate market settlement with official certification.
- Historical and 2026 incumbency need a small **as-of-cutoff** manifest from official Senate/state records: state, class, incumbent, party, candidate/nominee, incumbent running, source and effective date. Current rosters alone cannot establish historical status. Treat appointees and retirements explicitly.
- Join by state, class, election cycle/date and special flag. Public access verified for sample sources; state-specific reuse terms were not comprehensively reviewed. Avoid assuming a uniform license across states. Complexity: medium, likely the largest remaining manual task.

### Prediction markets — Polymarket (recommended)

- Official research guide: https://institute.polymarket.com/data
- Metadata discovery: `GET https://gamma-api.polymarket.com/events?slug={event_slug}`; search fallback: `GET https://gamma-api.polymarket.com/public-search?q=Alabama%20Senate&keep_closed_markets=1&limit_per_type=10`.
- Verified history: `GET https://clob.polymarket.com/prices-history?market={YES_TOKEN_ID}&startTs=1793030400&endTs=1793116800&fidelity=1`
- Docs: https://docs.polymarket.com/api-reference/markets/get-prices-history
- Needed metadata: event/market IDs, question, description/rules, `conditionId`, `outcomes`, `clobTokenIds`, status, resolution status, dates and volume. Token arrays are JSON strings: align token to **Yes** by `outcomes`, never by an undocumented position assumption. History returns `history: [{t, p}]` with Unix seconds and a probability-scale price.
- Proposed cutoff: **October 27, 2026, noon EDT = 16:00 UTC**, exactly seven days before Election Day at the same local time. Maximum observation age: **24 hours**. Apply the analogous rule to each historical election. These are proposed design choices, not a claim that the specification was preregistered.
- Verified access: all 35 candidate races returned histories; each selected observation lies 36–40 seconds before cutoff. `market_coverage.csv` contains exact IDs, request URLs, timestamps and prices. North Carolina market 630883: `p=0.97`, `t=1793116760` (15:59:20 UTC). Alabama market 630627 has alternate event slug `alabama-senate-election-winner-154`. Alaska's recovered contract is “Will Mary Peltola win …”; nominee and RCV equivalence still need review.
- Price semantics: label these **historical API price observations**, not verified last trades or executable quotes. The history endpoint does not specify midpoint versus last-trade construction. Polymarket's [display-price guidance](https://help.polymarket.com/en/articles/13364488-how-are-prices-calculated) describes midpoint with a last-trade fallback when spreads exceed $0.10, but does not prove the history endpoint applies that exact rule. Confirm construction or disclose ambiguity. A recent sampling timestamp does not establish a recent underlying trade; 24-hour staleness currently refers to the observation.
- Scope/quality: primary party-contract rules inspected for NC explicitly exclude independents from party options and include runoffs; resolution uses agreement among AP/Fox/NBC or official certification. Review each contract and clarification before inclusion. No chamber-control contracts, primaries, margin contracts or settlement prices belong in the race comparison. Current volume is lifetime volume, not volume known at cutoff.
- Alternative official API: https://docs.polymarket.com/api-reference/markets/get-a-tokens-price-history documents `/v2/prices-history`, permanent coarse history back to November 18, 2022 and shorter fine-resolution retention. It also warns of synthetic settlement points (`resolution_seconds=0`), potentially clamped to an explicit window end: timestamp filtering alone is insufficient. Exclude those points and validate measurement construction if using that route. It was not used for the 35-race count.
- Rights/access: the tested Gamma/CLOB read endpoints required no credentials. Public API access does not establish an unrestricted data redistribution license; platform terms apply. Prefer reproducible requests and a small attributed derived table, pending terms review for bulk republication. No trading/account actions were performed. Complexity: low–medium.

### Prediction markets — Kalshi (fallback)

- API base: `https://external-api.kalshi.com/trade-api/v2`
- Verified: `/series?category=Elections`, `/markets?series_ticker=SENATENC&limit=100`, `/historical/cutoff`.
- Verified NC candles: `/series/SENATENC/markets/SENATENC-26-D/candlesticks?start_ts=1793030400&end_ts=1793116800&period_interval=1`.
- Docs: https://docs.kalshi.com/api-reference/historical/get-historical-markets and https://docs.kalshi.com/api-reference/historical/get-historical-market-candlesticks
- Archived routes: `/historical/markets?series_ticker={series}&limit=1000` (paginate cursor), `/historical/markets/{ticker}/candlesticks`; historical trades are also documented. The live/archive split must follow returned cutoff metadata. On this check the settlement archive boundary was October 2, 2026, so November-settled NC remained in the main market API.
- Fields observed: market/event tickers, rules, result, yes bid/ask closes in dollars, traded-price fields, candle end timestamp, volume and open interest. NC returned 137 candles in the requested window; do not assume every minute has a row or trade. Last candle had zero volume, a carried prior price, and usable bid/ask fields.
- Definition problem: NC resolves on a party representative being **sworn in** for the 2027 term. This differs from the Democratic nominee winning the election. Do not silently treat the two events as identical.
- Joins: explicitly reviewed market-to-state/class mapping, not title/ticker guessing. Coverage across all 2026 states not checked. Market metadata supports multiple election years under a series.
- Read endpoints worked without credentials in this test; platform terms apply and redistribution rights have not been cleared. Complexity: medium. Use only if Polymarket fails final checks; do not combine venues initially.

### Unemployment — BLS LAUS; FRED fallback

- Bulk access instructions: https://www.bls.gov/lau/lausad.htm ; flat files: https://download.bls.gov/pub/time.series/la/
- API: `POST https://api.bls.gov/publicAPI/v2/timeseries/data/` with series IDs and year range. Example state seasonally adjusted unemployment rate series: `LASST370000000000003` (NC); verify mappings against `la.series` rather than assuming identifiers.
- Verified release archive: https://www.bls.gov/news.release/archives/laus_10202026.htm ; archive index: https://www.bls.gov/bls/news-release/laus.htm
- Coverage: monthly state rates from 1976 onward; archived statewide tables provide all states. Relevant fields: state, reference month/year, rate, seasonal-adjustment status, release date and vintage. Join by state FIPS and latest release at/before cutoff.
- September 2026 rates were published October 20 at 10 a.m. ET. October rates were scheduled for November 20 and are ineligible. Use the September release's September 2026 and September 2025 rates to calculate percentage-point year-over-year change within the same vintage.
- FRED NC series: https://fred.stlouisfed.org/series/NCUR ; attempted CSV: `https://fred.stlouisfed.org/graph/fredgraph.csv?id=NCUR&cosd=2025-09-01&coed=2026-09-30` timed out. Do not call this verified downloadable in this environment.
- Quality: distinguish reference month from release date; revised history creates hindsight. Prefer one archived pre-cutoff BLS release per election cycle, checking each release date individually. If using current revised historical rates, describe the analysis as a retrospective exercise with revised covariates. Missingness across all cycle/state pairs not audited.
- Federal BLS data are public-use with attribution; FRED also carries source-specific terms. Direct BLS HTTP access returned 403 while web retrieval succeeded. Complexity: medium for vintage consistency; low for current revised values.

### Education — Census ACS (optional sixth predictor)

- Use detailed table B15003, universe age 25+: `100*(B15003_022E+B15003_023E+B15003_024E+B15003_025E)/B15003_001E` (bachelor's, master's, professional, doctorate / total).
- Schema: https://api.census.gov/data/2024/acs/acs1/groups/B15003.html ; related subject schema inspected: https://api.census.gov/data/2024/acs/acs1/subject/groups/S1501.html
- Request template: `https://api.census.gov/data/2024/acs/acs1?get=NAME,B15003_001E,B15003_022E,B15003_023E,B15003_024E,B15003_025E&for=state:*&key={CENSUS_API_KEY}`.
- Data: annual state estimates, 2005 onward except standard 2020 1-year estimates were not released. Join by state FIPS and most recent eligible release, not survey year alone. Restrict to 50 states.
- Critical 2026 timing: [2025 ACS release](https://www.census.gov/programs-surveys/acs/news/data-releases/2025/release.html) was October 29, 2026, **after** proposed cutoff. Use 2024 ACS for 2026. Check historical publication dates separately; late releases can require older years.
- Access: direct query returned HTML “Missing Key”; do not parse HTTP 200 as data success. Census's [June 2026 notice](https://content.govdelivery.com/accounts/USCENSUS/bulletins/41aaf23) confirms data-query keys are now required while metadata remain keyless. Obtain a free key or use official downloads; never commit the key.
- Quality/missingness: survey uncertainty, suppression/sentinel values and possible table changes; state completeness not yet downloaded. Do not mix 1-year and 5-year products opportunistically or substitute experimental 2020 data as if comparable. [2020 guidance](https://www.census.gov/programs-surveys/acs/technical-documentation/table-and-geography-changes/2020/1-year.html).
- Federal public-use estimates with attribution. Complexity: low with a key, medium if bulk-file parsing required. Omit if access delays the project.

### Real personal income — BEA (defer)

- Official [2024 real personal income release](https://www.bea.gov/news/2026/real-personal-consumption-expenditures-state-and-real-personal-income-state-2024) identifies SARPI; regional interactive tables/downloads are the intended access route.
- Fields needed: state/GeoFIPS, table/line, year, units, real income or growth, release date/vintage. Join by state and most recent pre-cutoff published observation. Historical coverage of the exact selected real-income series was not verified.
- Do not substitute nominal quarterly income growth for real annual income growth. The [quarterly personal-income page](https://www.bea.gov/data/income-saving/personal-income-by-state) describes another product.
- Attempted `https://apps.bea.gov/regional/zip/SARPI.zip` returned a general HTML page, not a ZIP; **not a verified download**. Missingness and vintage reproducibility remain unchecked. BEA federal statistics are public-use with attribution, but access validation is incomplete. Complexity: medium; unnecessary for MVP.

## Required joins and eligibility

1. Construct a small race manifest keyed by `(state_fips, election_cycle, senate_class, special, election_date)` and derive a stable `race_id`. Retain stage separately; map runoff outcomes to the originating race.
2. Attach candidate/party totals and actual winner. Candidate winner must use all eligible candidates; a Democratic two-party majority is not sufficient if an independent wins. Aggregate fusion endorsements correctly. Distinguish all-candidate totals from D+R denominator.
3. As-of join presidential margin, incumbency and each predictor by **publication/effective date <= cutoff**. National party and midterm flags join by cycle.
4. Map one market event/YES token to one race and target. Filter valid historical observations to cutoff and maximum age, retaining rules and measurement type. Candidate contracts need a separate nominee check.
5. Compare all models on the exact same eligible intersection. Report initial 35, exclusions with reasons, final sample and competitive subset. Missing markets or incompatible election systems must not be assigned fabricated probabilities.

For the simplest initial scope, recommend excluding specials, multi-stage/runoff and RCV races unless a consistent outcome and lag definition are straightforward. Decide this from rules, before comparing model errors. That would reduce both samples; the exact reduction has not been computed. Excluding Alaska is acceptable but would remove an interesting case, so report it transparently. Independent winners are not automatically Democrats because they caucus with Democrats; Nebraska and other independent-heavy races require particular care.

## Minimum viable specification — proposal for discussion

Five core predictors:

| Predictor | Definition and motivation | Feasibility/limitation |
| --- | --- | --- |
| Prior presidential margin | `100*(D-R)/(D+R)` from last completed presidential election; partisan lean | Easy, no simultaneous results |
| Signed incumbent-candidate indicator | +1 Democratic incumbent running, −1 Republican incumbent running, 0 neither; candidate advantage | Small manual dated manifest; appointment/independent policy needed |
| President's party | Fixed pre-cutoff national context | Easy; only eight historical cycles |
| Midterm indicator | Distinguishes national election environments | Easy; avoid overinterpreting cycle-level coefficients |
| Unemployment change | Latest pre-cutoff state rate minus same month one year earlier, percentage points; economic conditions | Prefer archived releases; an unsigned effect need not capture incumbent-party accountability |

If education access is quick, add it as a sixth predictor, chosen using historical validation. Demographic coverage is optional for the minimum viable analysis. If encoding economic accountability, predefine an interaction with president's party and count it in model complexity; do not choose direction from 2026 outcomes. Defer previous same-seat Senate margin because class mapping, specials, independents and runoffs impose disproportionate work; it can be restored if the basic dataset is completed easily.

Use a one-feature logistic regression on prior presidential margin as the baseline and L2-regularized logistic regression for fundamentals. Fit preprocessing only on training data. Preserve proposed 2010–2020 training / 2022–2024 validation / 2026 test split; freeze feature/rule choices before scoring 2026, then optionally refit on all pre-2026 data. Use Brier score primarily, paired race-level squared-error differences secondarily; log loss is optional. Avoid a fitted calibration curve or strong significance claims from at most 35 correlated races. A predeclared market-probability range of 0.10–0.90 can define a descriptive competitive subset.

This tests quantitative description, benchmark comparison and out-of-sample evaluation from the course workflow. It is a retrospective backtest: research was initiated after the election and a sample result has been inspected to verify availability. Do not describe it as a blind or prospective forecast. No conclusions about overall market accuracy, causal demographic effects or trading profitability follow from this feasibility work.

## Remaining gates before implementation

1. Agree on five versus six predictors and treatment of specials/RCV/runoffs/independents.
2. Review all 35 market definitions and nominee mappings; resolve or disclose history-price construction and observation-vs-trade staleness.
3. Verify official 2026 outcomes/certification for the eligible races and complete the dated incumbency/seat manifest.
4. Confirm archive access for each historical unemployment release; use disclosed revised data only if necessary. Obtain Census key only if education retained.
5. Freeze the comparison question and eligibility/cutoff rules. Only then build the dataset; modeling and website work remain unstarted.

No change of election year or benchmark is necessary based on current access findings. If final market checks fail, stop and discuss a narrower forecasting comparison with the historical-voting baseline; do not silently relabel it prediction-market research.

## Audit files and reproduction

`market_coverage.csv` is a feasibility inventory, **not a processed research dataset**. `feasibility_checks.json`, `feasibility_followup.json`, and `feasibility_alabama.json` retain source URLs, metadata, errors and representative observations; bulk responses were compacted, with hashes for compacted follow-up price responses. There are no credentials. Probe code is retained alongside these files, requires only Python's standard library, and documents requests rather than implementing a research pipeline. Network permissions and intermittent source restrictions affect reruns.
