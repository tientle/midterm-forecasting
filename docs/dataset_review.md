# Senate dataset review

The master has **268 eligible races** after correcting the Louisiana 2010 election-system classification before any model fit. All six approved predictors and the candidate interaction are populated. All 27 test races have compatible Polymarket snapshots. There are 17 final official outcome publications and 10 pending final labels. See [historical analysis](historical_analysis.md) for completed modeling; 2026 scoring and website development remain disabled.

## Sample and chronological split

| Split | Years | Races |
|---|---|---:|
| train | 2010, 2012, 2014, 2016, 2018, 2020 | 182 |
| validation | 2022, 2024 | 59 |
| test | 2026 | 27 |

By cycle: 2010: 31, 2012: 32, 2014: 29, 2016: 31, 2018: 30, 2020: 29, 2022: 29, 2024: 30, 2026: 27.

## Schema and missingness

The master has 55 columns: identifiers and timing, six features and one candidate interaction, predictor provenance, outcomes/certification, market identifiers and prices, and quality flags. [The full schema](schema.csv) supplies types, roles and units. [Methodology](methodology.md) gives every feature definition, publication timing and leakage concern. `features.csv` is an explicit allowlist; outcomes are also separated into `outcomes.csv`.

| Feature | Definition | Unit | Missing |
|---|---|---|---:|
| `previous_presidential_margin` | 100*(D-R)/(D+R) in latest strictly prior presidential election | percentage points | 0 |
| `democratic_incumbent_running` | Serving Democratic incumbent for this seat is on general ballot at cutoff | 0/1 | 0 |
| `republican_incumbent_running` | Serving Republican incumbent for this seat is on general ballot at cutoff | 0/1 | 0 |
| `president_democrat` | Sitting Democratic president=1; Republican=0 | 0/1 | 0 |
| `is_midterm` | Midterm cycle=1; presidential cycle=0 | 0/1 | 0 |
| `unemployment_rate_change` | September rate minus prior September rate, same archived pre-cutoff release | percentage points | 0 |
| `president_democrat_x_midterm` | Product of president_democrat and is_midterm; historically evaluated and excluded from final Model B | 0/1 | 0 |

Both incumbent indicators equal 0 in 66 races: a substantive third category, not missingness. Education is omitted because consistent ACS retrieval and release timing added work. Historical market fields are intentionally blank. Blank incumbent candidate names mean the incumbent is absent from the general ballot. Unknown certification dates remain blank.

Final test targets are blank for AR, CO, IL, KY, NJ, OR, RI, TX, VA, WV. Available provisional leaders are preserved separately; IL, KY and NJ have no complete statewide count entered. All historical binary targets are present. Five MEDSL unofficial flags were checked against official binary outcomes; original provisional historical vote totals are retained as such and are not certified vote-share targets.

## Race exclusions

The 315-contest inventory has 280 historical general-election groups and 35 market-covered 2026 races. There are 47 excluded races: 39 historical and eight test. The original checkpoint excluded Louisiana 2010 in error; its party-primary general election is eligible under the same substantive rule as 2026. Counts below overlap because a race can fail multiple rules.

| Exclusion reason | Occurrences |
|---|---:|
| special_election | 17 |
| general_runoff_system | 7 |
| requires_one_nominee_each_major_party | 20 |
| jungle_general_system | 4 |
| ranked_choice_system | 6 |

2026 exclusions are AK and ME for ranked choice; FL and OH for special elections; GA for its general runoff system; and ID, NE and SD for no Democratic nominee. Every race/reason is in `race_exclusions.csv`. Rules use election and ballot structure, never forecasting performance. Pending outcomes remain eligible rows.

## Official outcomes and certification

Final official publication is distinct from a known certification date. 5 dates are separately established; other final publications have unknown dates. An unofficial portal stays provisional even when all precincts report. The reviewed CSV contains source URLs and page/table locations.

| State | Final label status | Certification date | Source status |
|---|---|---|---|
| AL | Final official publication | 2026-11-23 | certified |
| AR | Pending final verification | Unknown | official_portal_count_certification_not_verified |
| CO | Pending final verification | Unknown | county_canvassed_portal_unofficial_certification_reported_in_mirror |
| DE | Final official publication | Unknown | official_results_date_not_verified |
| IA | Final official publication | 2026-11-24 | official_certified |
| IL | Pending final verification | Unknown | pending_official_statewide_verification |
| KS | Final official publication | 2026-12-01 | certified |
| KY | Pending final verification | Unknown | pending_official_statewide_verification |
| LA | Final official publication | Unknown | official_results_date_not_verified |
| MA | Final official publication | Unknown | official_state_statistics_date_not_verified |
| MI | Final official publication | Unknown | official_results_date_not_verified |
| MN | Final official publication | Unknown | official_published_certification_date_not_verified |
| MS | Final official publication | Unknown | official_state_canvass_date_not_verified |
| MT | Final official publication | Unknown | official_state_canvass_date_not_verified |
| NC | Final official publication | 2026-11-24 | certified |
| NH | Final official publication | Unknown | official_state_summary_date_not_verified |
| NJ | Pending final verification | Unknown | pending_official_statewide_verification |
| NM | Final official publication | Unknown | official_results_date_not_verified |
| OK | Final official publication | Unknown | official_results_date_not_verified |
| OR | Pending final verification | Unknown | unofficial_certification_scheduled_2026-12-10 |
| RI | Pending final verification | Unknown | unofficial |
| SC | Final official publication | 2026-11-11 | official_certified |
| TN | Final official publication | Unknown | official_state_summary_date_not_verified |
| TX | Pending final verification | Unknown | unofficial |
| VA | Pending final verification | Unknown | unofficial |
| WV | Pending final verification | Unknown | unofficial |
| WY | Final official publication | Unknown | official_state_summary_date_not_verified |

Illinois currently has no statewide general-election selection; New Jersey has nomination/audit material without a verified statewide Senate total; Kentucky now has accessible unofficial D/R summary counts but its complete statewide table timed out. Colorado needs reconciliation of an unofficial portal label with a mirrored certification announcement. Oregon says its unofficial results will be certified December 10. These are data/status blockers, not exclusions.

## Quality checks and remaining limits

All 21 data checks pass: unique identifiers, full cohort accounting, chronology, complete core features, prior presidential timing, pre-cutoff BLS releases, same-vintage unemployment arithmetic, mutually exclusive incumbency, allowlist separation, bounded pre-cutoff market prices, candidate-name reconciliation and blank final targets for provisional records. BLS extraction separately requires 50 states in each of nine releases (450 source rows). See `outputs/quality_checks.json`.

Official FEC records corrected write-ins erroneously labeled Republican nominees in WI 2010 and AZ 2022, restoring two eligible races. Wyoming 2020 party labels were repaired from its official candidate roster. Corrections are cited inputs. Fusion lines are summed; blank/over/undervote buckets cannot select winners. Official 2026 extraction checks all listed candidates, including independents; market settlement never supplies the outcome.

The feature values are complete, but not all information is independently archived at each historical cutoff. Incumbency and candidacy use retrospective rosters/general-ballot records; a complete pre-cutoff candidate-list publication log remains outstanding. Market rules were retrieved after the election. Exact historical CLOB price construction and underlying trade freshness remain unverified. Preserve these limitations in the report.

Model B was selected on historical validation, with the interaction rejected. See the separate analysis record. Brier remains primary. Final comparison must use the same full eligible test cohort after final outcomes are verified; do not silently score just the available subset.
