# Senate forecasting data methodology

The research question is: Could a simple statistical model using state-level political and economic fundamentals have produced more accurate forecasts than prediction markets in the 2026 U.S. Senate elections? This is a retrospective reconstruction. Outcomes were visible during collection. Eligibility and feature rules were fixed before any forecast errors or Brier scores were computed; the study was not preregistered before the election.

## Eligible races and binary outcome

The unit is a regularly scheduled, statewide U.S. Senate general election in an even year from 2010 through 2026. A race must have exactly one Democratic and one Republican general-election nominee or, in a top-two system, one candidate identifying with each party. Fusion ballot lines for the same person are combined. Named write-ins do not become additional major-party nominees merely because the source gives them a party label. Third-party opposition is allowed. The target is 1 if the Democratic candidate wins and 0 if any other candidate wins; independent caucus membership never changes that target.

All special elections are excluded, including same-day special and regular contests for the same seat. This avoids seat-history and appointment complications within the limited timeline. All Georgia general elections are excluded because their majority/runoff system can require a later decisive election. Louisiana's jungle general elections during 2011–2024 are excluded. Its 2010 party-primary general is eligible: the earlier blanket exclusion was corrected before any model fit, using the FEC 2010 Senate record (page 11). Louisiana 2026 is included because its Senate election uses party primaries followed by a plurality general election; a _primary_ runoff does not make an otherwise compatible November general election ineligible. Regular Mississippi federal general elections also use plurality, unlike its special elections. [Louisiana Secretary of State election information](https://www.sos.la.gov/elections-voting/how-candidates-are-elected) describes the new Senate system; its 2026 U.S. House exception is outside this study.

Maine races from 2018 and Alaska races from 2022 are excluded because they use ranked-choice voting. This rule applies even if a particular winner cleared 50% in the first count. Earlier plurality races in those states remain eligible when the other rules hold. California and Washington top-two general elections can be included if they present exactly one Democrat and one Republican; same-party contests are excluded. [Maine ranked-choice information](https://www.maine.gov/sos/elections-voting/election-results-data/election-results-2018) and [Alaska voting information](https://www.elections.alaska.gov/rcv/) provide the system context.

The 2026 exclusions are Alaska and Maine (ranked choice), Florida and Ohio (specials), Georgia (general runoff), and Idaho, Nebraska and South Dakota (no Democratic nominee). Absence of a Democratic nominee is distinct from absence of an independent challenger. Excluded races remain in the candidate and exclusion audits. Pending results are retained in the eligible master; they do not become exclusions. No rule uses the winner, victory margin, market price, liquidity or forecasting performance.

Historical source party errors corrected with official records are Wyoming 2020's two missing major-party labels, Wisconsin 2010's Ernest Pagels write-in and Arizona 2022's Roxanne Rodriguez write-in. Each correction has its reason and source in `data/manual/party_corrections.csv`. These corrections restore two eligible races; no vote counts or forecast errors determine their inclusion.

## Equivalent information cutoffs

Every observation uses noon in `America/New_York` exactly seven calendar days before its regular November election. The 2026 cutoff is October 27 at noon EDT, or 16:00 UTC. Timezone-aware conversion avoids treating Eastern daylight time as a fixed year-round UTC offset. Current-election returns, concurrent presidential results, post-cutoff economic releases, market settlement values and post-cutoff price observations are forbidden predictors.

Historical Senate and presidential results come from the MIT Election Data and Science Lab state returns: [Senate dataset](https://doi.org/10.7910/DVN/PEJ5QU) and [presidential dataset](https://doi.org/10.7910/DVN/42MVDX). The files were downloaded in December 2026; retrieval dates do not establish historical publication dates. Prior presidential results were public years before the modeled Senate race. `presidential_result_known_by` uses the following January 20 as a conservative availability bound, not a claimed publication date. It is always before the Senate forecast cutoff.

Five eligible historical races carry MEDSL unofficial flags: West Virginia 2018, South Dakota 2020, Missouri 2022, Arizona 2024 and Washington 2024. Their binary winners were cross-checked against FEC/state records or the Arizona certificate of election in the [Congressional Record](https://www.govinfo.gov/content/pkg/CREC-2025-01-03-v171/html/CREC-2025-01-03-pt1-PgS1-4.htm). Original MEDSL vote totals are retained and explicitly labeled provisional where appropriate. Do not use those totals as certified vote-share targets. The binary target is the modeling outcome.

## Feature definitions and publication timing

| Feature                                           | Definition and unit                                                                                                               | Information available at forecast time                                                |
| ------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| Previous presidential Democratic two-party margin | `100 × (D − R) / (D + R)`, percentage points, from the most recent presidential election strictly before the Senate election year | Prior election's result; concurrent presidential returns are excluded                 |
| Democratic incumbent running                      | 1 when the senator serving this seat at the cutoff is a Democrat and appears in the general election; otherwise 0                 | Serving officeholder, party affiliation and general-election candidacy                |
| Republican incumbent running                      | Same rule for a Republican incumbent                                                                                              | Same timing; both incumbent indicators cannot be 1                                    |
| President's party                                 | `president_democrat=1` for a Democratic sitting president; 0 for a Republican                                                     | Sitting president on cutoff date, never president-elect                               |
| Midterm status                                    | 1 for a midterm congressional cycle; 0 for a presidential election cycle                                                          | Fixed election calendar                                                               |
| State unemployment rate change                    | Seasonally adjusted September unemployment rate minus September of the preceding year, percentage points                          | Both values taken from the same archived October BLS release issued before the cutoff |
| Candidate interaction                             | `president_democrat × is_midterm`                                                                                                 | Derived from the two pre-election indicators; usefulness remains untested             |

Incumbency is matched by state, Senate class, term dates covering the cutoff and candidate surname using the [Congress legislators roster](https://github.com/unitedstates/congress-legislators). Both indicators equal 0 for an open seat, a retired/defeated incumbent absent from the general ballot, or an independent incumbent. An appointed incumbent running counts by serving party. A Republican serving incumbent running as a write-in can still trigger the Republican-incumbent indicator. Names, Bioguide identifiers and term boundaries are retained for inspection.

The roster is a retrospective compilation, not an archived pre-cutoff roster. Candidate participation is reconstructed from historical general-election records and 2026 market labels, reconciled with available official returns. The code's name check is a screening check, not proof of an archived nomination list. A complete race-by-race pre-cutoff nomination-publication log has not been assembled. This remaining provenance limitation must accompany claims of a strictly real-time backtest; do not describe every input as independently archived at its historical cutoff.

The archived BLS release dates are October 22 2010; October 19 2012; October 21 2014; October 21 2016; October 19 2018; October 20 2020; October 21 2022; October 22 2024; and October 20 2026. Each is before its cutoff. All nine releases contain all 50 states and the current/prior September rates. The historical comparator is the prior-year rate as revised _by that release_, not a rate revised after the forecast. [The 2026 BLS release](https://www.bls.gov/news.release/archives/laus_10202026.htm) illustrates the source. Web-retrieved table excerpts are preserved because direct BLS downloads returned 403. Their line references and hashes permit extraction checks. Release-day hours are unnecessary for eligibility because every release precedes the cutoff by several days.

ACS education is omitted. The feasibility probe encountered a missing-key response, and consistent release timing adds work. In particular, the 2025 ACS release falls after the 2026 cutoff, so simply joining the latest ACS year would leak information. Same-seat Senate margins, income growth, county data and hybrid forecasts remain out of scope.

## Polymarket outcome and price audit

Only Polymarket is used. For each eligible state the audited contract asks whether the Democrats win that state's 2026 Senate election. The rules define the party through its nominee, include replacement nominees and explicitly exclude independents. Consequently the contract matches the Democratic-candidate-win target, including a third-party winner being 0. These are election-winner contracts, not eventual Senate membership or chamber-control contracts. Alaska's recovered contract targets a named candidate and is separately flagged; Alaska is already excluded by the voting-system rule.

The selected CLOB token is the contract's **Yes** token, mapped by the API's outcome and token arrays rather than by position assumptions. The benchmark is the last API observation at or before the cutoff and at most 24 hours old. All 27 eligible races have an observation 36–40 seconds before the cutoff. IDs, token IDs, timestamps, probabilities, rules hashes and explicit outcome-equivalence checks appear in `market_audit.csv`. The preserved metadata contains the rule text. [Polymarket price-history documentation](https://docs.polymarket.com/api-reference/markets/get-prices-history) describes the historical endpoint.

The API returns a historical price, but the exact midpoint/last-trade construction of those observations is not established here. A recent API timestamp does not prove a recent underlying trade, a narrow spread, liquidity or executable odds. No bid/ask reconstruction is claimed. Rules were retrieved after the election; an independently archived pre-cutoff rule version and every possible resolution clarification have not been established. This limits the strength of the retrospective market reconstruction. Synthetic post-close settlement endpoints and current `outcomePrices` are not used as forecast probabilities.

## Official outcomes and certification

Official state publications provide 24 of 27 statewide result records. Seventeen have final official publication evidence; five have separately verified certification dates. Twelve of those seventeen have no independently verified certification date, which remains blank. A document's update date is not relabeled as its certification date.

Seven records are provisional or have conflicting/unclear final status, and their final targets remain blank. Colorado's portal labels results unofficial despite county canvass information and a mirrored state press release reporting November 27 certification; the final-label gate requires resolving that conflict against the primary certified abstract. Oregon's page is explicitly unofficial and says certification is December 10. Arkansas counts have not been tied to final primary certification evidence; South Carolina certification on November 11 was verified against the SEC announcement; Rhode Island, Texas, Virginia and West Virginia portals say unofficial. Illinois's statewide selector currently stops at the 2026 primary; New Jersey's state page has nomination/audit material but no verified statewide Senate total; Kentucky's parameterized live summary now supplies unofficial D/R counts, but the full statewide table timed out; the record remains pending. County files and secondary winner calls have not been substituted for complete statewide verification.

`data/manual/official_2026.csv` preserves official-source transcriptions with URLs and page/table locations. `provisional_democratic_win` records the leader implied by available counts, including final records; it is never a substitute for a missing `democratic_win`. Certification status is independent of forecast performance. The primary test comparison must wait for all 27 final labels; do not silently evaluate only the 17 currently available.

## Validation and evaluation plan

Training cycles are 2010–2020, validation cycles 2022–2024, and the untouched model-evaluation test cycle is 2026. The 2026 data may be inspected for source correctness and eligibility but not used to tune features, interactions, penalties, calibration or thresholds. Retain the candidate interaction only if it improves historical validation under a rule fixed before test scoring. Historical comparisons and model selection are now complete; see the separate analysis record.

The approved Model A is now an unpenalized logistic regression using previous presidential margin, replacing the earlier proposed unfitted vote-share proxy. Model B uses all six approved features with L2 regularization; Model C adds president-party × midterm with both main effects retained. The pre-fit plan fixes C=1 for B/C and uses no hyperparameter search. Continuous variables are standardized on 2010–2020 only; binary variables remain 0/1. The training scaler is retained even when coefficients are refit on 2010–2024. See `historical_analysis.md` and `config/modeling_plan.json` for completed validation and selection.

Primary evaluation is mean Brier score, `mean((p − y)^2)`, calculated on the same 27 eligible races for every method after final outcomes are available. Repeated states and shared national cycles reduce effective independent information: there are six training cycles, two validation cycles and one test cycle. Report that limitation and avoid treating 267 rows as 267 independent national election environments. Findings will generalize to the stated eligible subset, not every Senate election.

## Supplemental Outcome Verification

**Review date:** December 1, 2026

Because state certification schedules vary, requiring formal certification for every race would delay evaluation beyond the project timeline. The evaluation therefore adopts the following outcome hierarchy:

1. Existing verified official state election results.
2. Provisional official state results corroborated by an Associated Press race call.
3. Associated Press race calls where official statewide results could not be retrieved.

This approach is appropriate because the prediction target is binary (whether the Democratic candidate won), rather than the exact vote count or vote share.

Of the 27 eligible races, 17 have existing final outcome labels, seven have provisional official results requiring independent corroboration, and three require supplemental outcome labels.

The supplemental outcomes are stored separately in `data/manual/ap_2026_outcomes.csv`. AP-called outcomes are not represented as formally certified state results.

This methodological revision was made before calculating 2026 test performance. The frozen model, forecast cutoff, market probabilities and eligible race cohort remain unchanged.

**Source:** Associated Press, “Calling control of Congress in the 2026 midterm elections,” November 5, 2026, updated November 18, 2026.

https://www.ap.org/the-definitive-source/behind-the-news/calling-control-of-congress-in-the-2026-midterm-elections/
