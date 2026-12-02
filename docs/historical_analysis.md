# Historical exploratory analysis and model development

Model B, the six-predictor regularized logistic regression, is selected for the 2026 fundamentals forecast. Its pooled historical validation Brier score is 0.04956, compared with 0.05583 for the partisan-lean logistic baseline and 0.05492 with the interaction. The improvement over the baseline is modest and varies by cycle. The frozen model has produced 27 probabilities, but no 2026 performance metrics have been calculated.

## Reproducible checkpoint and eligibility review

Commit `b17ff22` preserves the original data engineering work. Before any model fit, an independent restatement of eligibility found an implementation error: Louisiana 2010 used a party-primary general election, unlike its 2011–2024 jungle system. The [official FEC 2010 Senate results, page 11](https://www.fec.gov/resources/cms-content/documents/2010senate.pdf#page=11) document the separate August primaries and November general. Restoring that race applies the existing substantive criteria consistently; it does not introduce a performance-based exception.

The corrected inventory reconciles as follows. Reason counts overlap; excluded races below are unique.

| Cycle | Inventoried | Excluded | Eligible | Democratic wins |
|---|---:|---:|---:|---:|
| 2010 | 37 | 6 | 31 | 10 |
| 2012 | 33 | 1 | 32 | 23 |
| 2014 | 36 | 7 | 29 | 11 |
| 2016 | 34 | 3 | 31 | 11 |
| 2018 | 35 | 5 | 30 | 20 |
| 2020 | 35 | 6 | 29 | 12 |
| 2022 | 35 | 6 | 29 | 13 |
| 2024 | 35 | 5 | 30 | 17 |
| Historical total | 280 | 39 | 241 | 117 |
| 2026 frozen cohort | 35 | 8 | 27 | Not used |

Training has 182 races (87 Democratic wins); validation has 59 (30 Democratic wins). The full master has 268 rows. Historical exclusion-reason occurrences are 15 specials, six general-runoff-system records, four jungle-system records, four ranked-choice records and 17 records without exactly one candidate from each major party. These sum to more than 39 because some races fail several criteria. The machine-readable [eligibility manifest](../outputs/audit/race_eligibility_manifest.csv) retains every race and reason.

The 27 test identifiers and all seven available feature columns were hashed and frozen before the historical correction. The new build matches that snapshot exactly. The eight 2026 exclusions remain unchanged. Outcome verification can update final-label status without changing eligibility, features or the forecast specification.

## Information available at each cutoff

Every historical forecast uses the same rule as 2026: noon Eastern seven days before Election Day. All 241 historical rows pass the [timing audit](../outputs/audit/historical_information_cutoffs.csv).

| Input | Check and evidence | Remaining qualification |
|---|---|---|
| Previous presidential margin | Strictly earlier presidential election; conservative availability bound precedes cutoff | Counts are a retrospective academic compilation; the bound is not an observed publication date |
| D/R incumbent running | Serving term contains cutoff; general-ballot candidate identity matches | Roster and candidacy are retrospectively reconstructed; individual pre-cutoff publication archives remain incomplete |
| Sitting president's party | Uses the incumbent president in that year | Never uses the winner of a concurrent presidential election |
| Midterm status | Fixed calendar indicator | Different seat classes appear in different cycles |
| Unemployment change | Both September rates from the same archived BLS release, issued before cutoff | Earlier rate may include revisions already public in that release; no later revised series is joined |

The BLS release dates and sources remain in the master and methodology. Thus the quantitative date checks pass, and the economic feature uses archived vintages. A perfectly archived real-time reconstruction of every candidate/incumbent record has **not** been established. This limitation is preserved rather than relabeling retrospective records as contemporaneous archives. No current-election outcome is a feature.

## Exploratory analysis using history only

All four EDA figures and their data tables use 2010–2024 only. Training and validation observations are pooled for descriptive EDA; this means validation is a development sample, not an untouched final test. The approved features were kept fixed. No transformations or new predictors were selected from the EDA.

![Historical partisan lean](../outputs/figures/01_historical_partisan_lean.png)

Previous presidential margins span −51.4 to +46.0 percentage points, with median +0.64 and middle half −18.2 to +15.3. Democrats won 3/87 races where prior presidential lean was at least 10 points Republican, 9/29 between −10 and 0, 30/45 between 0 and +10, and 75/80 above +10. This motivates a continuous lean predictor and a logistic probability curve rather than a hard partisan cutoff. Even a 37/37 observed bin is not evidence of certainty about future elections.

![Historical fundamentals](../outputs/figures/02_historical_fundamentals.png)

Democrats won 91/105 races with a Democratic incumbent running, 21/53 with neither major-party incumbent running, and 5/83 with a Republican incumbent running. These groups differ in underlying partisan lean and candidate selection. Their unadjusted rates are associations, not estimates of an incumbency treatment effect; the two separate indicators preserve the approved third category.

Unemployment changes overlap heavily across outcomes. Medians are −0.40 percentage points for Democratic wins and −0.15 for other wins; means are nearly identical (+0.036 and +0.020). The range reaches +7 points, largely reflecting the unusual 2020 environment. Those observations are retained, not trimmed because of their influence. The unsigned unemployment feature is as approved; it does not explicitly model economic attribution to the president's party.

![Historical cycles](../outputs/figures/03_historical_cycles.png)

Eligible cycle sizes range from 29 to 32, while Democratic win rates range from 32.3% to 71.9%. Pooled presidential cycles have 63/122 Democratic wins versus 54/119 in midterms. This is not a clean comparison of national sentiment because the states, incumbents and Senate classes differ. Only 2020 supplies the Republican-presidential cell and only 2018 the Republican-midterm cell; the other two context cells each have three cycles. Many race rows therefore do not provide many independent observations of national context.

![Historical predictor correlations](../outputs/figures/04_historical_correlations.png)

Partisan lean correlates with Democratic incumbency at +0.52 and Republican incumbency at −0.53. The two incumbent indicators correlate at −0.64 partly because they are mutually exclusive. Unemployment change correlates with president's party at −0.55 and midterm status at −0.40, reflecting shared cycle variation, including 2020. No pair has an absolute correlation above 0.64. These correlations motivate coefficient shrinkage and caution about interpreting individual coefficients; they do not justify merging the approved incumbency indicators or claiming that all confounding is controlled.

Wilson intervals in the descriptive figures assume binomial observations and do not account for repeated states or common national shocks. They illustrate finite-sample uncertainty, not formal clustered significance tests.

## Three simple historical model specifications

The logistic model converts a linear predictor into a probability: `p = 1 / (1 + exp(−z))`. A coefficient is a change in log odds, not a percentage-point change in probability. This suits the binary outcome and keeps predictions between zero and one.

| Model | Features | Penalty |
|---|---|---|
| A | Previous presidential Democratic two-party margin | None |
| B | All six approved features | L2, C=1 |
| C | B plus president's party × midterm | Same L2, C=1; both main effects retained |

The latest user specification replaces the earlier proposed unfitted presidential vote-share proxy with **Model A logistic regression**. Only these three specifications were compared. [The modeling plan](../config/modeling_plan.json) was saved before the first fit: no penalty search, feature search, calibration search, class balancing or accuracy-threshold optimization. The solver is deterministic LBFGS with a strict convergence tolerance, and every fit converged.

Only partisan margin and unemployment change are standardized. Means and population standard deviations are fit on the 182 training rows. Binary indicators stay 0/1. Standardization gives the L2 penalty a sensible scale for the two continuous variables; it does not make all coefficients directly comparable measures of importance. The same training transformations are applied to validation. This follows the [scikit-learn guidance on avoiding preprocessing leakage](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage). The current [logistic regression implementation](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) uses `l1_ratio=0, C=1` for L2 and `C=inf` for no penalty.

Coefficients were initially fit on 2010–2020 and evaluated on 2022–2024. Brier score is mean `(p−y)^2`, on the binary 0–1 scale. Log loss uses natural logs; accuracy uses `p >= 0.5`. Both probability losses should be lower; accuracy should be higher. There is no 2026 market comparison in this stage.

## Historical validation and selection

| Model | Pooled Brier | Log loss | Accuracy | 2022 Brier | 2024 Brier |
|---|---:|---:|---:|---:|---:|
| A | 0.05583 | 0.20570 | 93.22% (55/59) | 0.05476 | **0.05687** |
| B | **0.04956** | **0.17074** | 91.53% (54/59) | **0.03176** | 0.06676 |
| C | 0.05492 | 0.18388 | **94.92% (56/59)** | 0.04141 | 0.06798 |

![Historical model validation](../outputs/figures/05_historical_model_validation.png)

Model B improves pooled Brier over A by 0.00628, approximately 11.2%, and log loss by about 17.0%. It loses one additional classification at the 0.5 threshold. Probability scores reward the full confidence assessment, so the accuracy ordering does not reverse the selection. B improves on A in 2022 by 0.02300 Brier but is worse in 2024 by 0.00989. This is useful evidence for the operational fundamentals specification, not proof of a stable improvement across elections.

The A–B contrast changes both the predictor set and regularization, so it does not isolate the contribution of each added feature or show that unemployment independently improves forecasts. No ablation study was performed. The validation sample contains only two national cycles, and it was used for selection; the winning validation score is not an unbiased final test estimate. No significance or causal claim follows from these differences.

The pre-fit rule retained C only if it improved pooled Brier by at least 0.002 and did not worsen either validation cycle. That threshold is a transparent complexity preference, not a statistical significance cutoff. C instead worsens Brier relative to B by 0.00537 overall and in **both** years. C's slightly lower training Brier (0.05823 versus B's 0.06180) fails to translate into validation improvement. The interaction has a theoretical rationale but insufficient predictive support here, so **Model B is selected**.

## Interpreting the coefficients

After selection, A and B coefficients were refit on all 241 eligible 2010–2024 races. The scaler remains fit exclusively on the original training period. The following table is the **final refitted B**, exported back to original feature units; it is not the fit used to calculate the validation scores.

| Contrast, holding the other inputs fixed | Log-odds coefficient | Multiplier on Democratic win odds |
|---|---:|---:|
| Prior presidential margin increases 10 pp toward Democrats | 0.11915 per pp | 3.29 |
| Democratic incumbent running versus neither major-party incumbent | 1.59807 | 4.94 |
| Republican incumbent running versus neither major-party incumbent | −1.60340 | 0.20 |
| Democratic president versus Republican president | −1.56828 | 0.21 |
| Midterm versus presidential election | −1.01419 | 0.36 |
| Unemployment change increases 1 pp | −0.18715 | 0.83 |

For example, the lean coefficient associates a 10-point move toward Democrats with roughly 3.3 times the odds of a Democratic Senate win, holding the included covariates fixed. It does **not** mean the probability increases by 33 points; the probability change depends on the starting probability. The incumbency coefficients compare each party's incumbent with the neither-incumbent category, not with one another.

The negative national-context and unemployment coefficients describe this dataset under the additive specification. They do not establish that a Democratic presidency, a midterm, or rising unemployment causes a particular result. The midterm effect is constrained to be the same under either president's party in B; it should not be described as a universal presidential-party midterm penalty. Few independent cycles, correlated inputs, omitted candidate quality and the unusual 2020 context limit interpretation. L2 shrinkage biases coefficients toward zero in exchange for more stable prediction, and no conventional unpenalized p-values are reported.

For transparency, the rejected training-only C interaction coefficient is −1.35461. Its conditional midterm coefficients are −0.30482 under a Republican president and −1.65942 under a Democratic president (the main effect plus interaction). This illustrates how the theory was encoded, but its validation losses are why it is not in the final model. All training/refit coefficients and odds-ratio contrasts are preserved in [coefficients.csv](../outputs/models/coefficients.csv).

## Frozen 2026 predictions and separate outcome verification

The portable [frozen model specification](../outputs/models/frozen_model_specification.json) records the exact features, coefficients, preprocessing statistics, training years, selection rule, library versions, historical-data hash and test-cohort hash. It was saved before generating the future probabilities; differing specifications cannot silently overwrite it. Both the refitted A and B probabilities are in [the 27-row prediction CSV](../outputs/predictions/senate_2026_probabilities.csv), which has no outcome, market price or error columns. Each prediction identifies the exact frozen model hash.

Separately, the [South Carolina SEC announcement](https://scvotes.gov/state-election-commission-certifies-2026-statewide-general-election/) confirms certification on November 11 (announcement November 12). Its official result feed matches the state index, raising final official publication evidence to 17/27. Ten final labels remain pending: AR, CO, IL, KY, NJ, OR, RI, TX, VA and WV. Kentucky's newly accessible official summary contains D/R counts but explicitly says unofficial; the full table timed out. Other unresolved publications and access issues are logged separately. No secondary call or market settlement fills a final label.

Updating South Carolina's outcome status and rerunning the model pipeline reproduced the identical frozen model and prediction hash. All metric rows remain historical. The strict final-test completeness check still blocks evaluation. Even if verification finishes, this phase remains configured not to calculate 2026 performance. Website work has not begun.

## Connection to IDS 598

Following the course workflow described in the project brief: the target question defines the binary event; the political/economic framework supplies measurable features; EDA examines relationships and uncertainty; A establishes the simple benchmark; B/C test additional quantitative structure; chronological validation separates estimation from assessment; proper probability losses evaluate confidence; and coefficient interpretation connects results back to the problem without causal overreach.

This draws directly on the brief's benchmark-first soccer example, qualitative-to-quantitative feature engineering in the movie/presidential examples, and the inflation example's distinction between theoretical relationships and empirical support. It does not claim access to additional lecture notes. The prediction-market question remains open until the frozen probabilities can be compared with Polymarket on the full verified 2026 cohort. Better historical probability scores alone do not establish market outperformance or profitable trading.
