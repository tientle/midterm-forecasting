# Beyond the Odds: Forecasting the 2026 Senate Elections

**Draft — outcome-source verification remains outstanding.** All 2026 results below are conditional on the labels in the project repository.

## Abstract

This retrospective forecasting study examines whether state-level political and economic fundamentals can improve forecasts of U.S. Senate elections and outperform prediction-market probabilities. Using 241 historical races from 2010–2024, I compare a partisan-lean logistic regression with a regularized six-feature model and an interaction specification. Chronological validation selects the six-feature model. On 27 eligible 2026 races, the fundamentals model reduces Brier score from 0.2090 to 0.1731 relative to the partisan baseline, while Polymarket achieves 0.0863. The largest relative errors arise in races labeled as unexpected Democratic victories. The results illustrate the limitations of historical fundamentals and the potential value of information aggregation in prediction markets. The analysis is retrospective, uses a small test cohort, and remains conditional on outcome-source verification.

## 1. Introduction

Prediction markets transform expectations about future events into observable prices. A binary election contract pays according to whether a specified candidate or party wins. Its price, expressed on a zero-to-one scale, can be interpreted as a market-implied probability, subject to trading frictions, liquidity and participant behavior. Unlike a fixed statistical specification, a market can potentially incorporate new information from polling, campaigns and political developments.

The research question is: **Could a simple statistical model using state-level political and economic fundamentals have produced more accurate forecasts than prediction markets in the 2026 U.S. Senate elections?**

Two comparisons distinguish the value of a richer statistical specification from the value of the market benchmark. First, does a fundamentals model improve on historical partisan lean? Second, does it outperform contemporaneous Polymarket prices? The objective is probability forecasting rather than trading profitability.

## 2. Analytical framework

The project follows a target-question, quantitative-description, modeling and evaluation workflow. The binary target is whether the Democratic nominee wins a regularly scheduled Senate general election. Historical partisan alignment supplies a natural baseline because voting patterns exhibit persistence. Incumbency may capture candidate recognition and electoral advantages. Presidential party and election-cycle status represent national political context. Changes in unemployment provide a measurable indicator of state economic conditions.

An interaction between presidential party and midterm status is also considered because midterm effects may depend on which party controls the presidency. Its theoretical plausibility does not guarantee predictive improvement, so it is evaluated against the simpler additive specification.

These variables are predictive proxies, not identified causal mechanisms. Polling, campaign spending, candidate quality and changing national sentiment are not included. Prediction markets may incorporate such information, but the study does not observe or identify the information used by traders.

## 3. Data and feature engineering

The unit of observation is a state–Senate race–year. The dataset contains 268 eligible races: 182 training observations (2010–2020), 59 validation observations (2022–2024), and 27 test observations (2026). The target equals one for a Democratic victory and zero otherwise.

The historical election data come from MIT Election Data and Science Lab Senate and presidential returns. Incumbency is reconstructed using the Congress legislators roster and candidate records. State unemployment rates come from archived Bureau of Labor Statistics releases. Polymarket historical YES-token prices supply the market benchmark.

Eligibility requires one Democratic and one Republican nominee in a regular general election. Special elections, incompatible runoff and ranked-choice systems, and races without both major-party nominees are excluded. The eight 2026 exclusions are Alaska, Maine, Florida, Ohio, Georgia, Idaho, Nebraska and South Dakota. These rules define a restricted population, not the entire Senate election.

| Predictor | Operational definition |
|---|---|
| Prior presidential lean | Democratic two-party margin in percentage points, from the most recent presidential election strictly before the Senate election year |
| Democratic incumbent | 1 if the serving Democratic senator is running; otherwise 0 |
| Republican incumbent | 1 if the serving Republican senator is running; otherwise 0 |
| Presidential party | 1 for a sitting Democratic president; otherwise 0 |
| Midterm | 1 for a midterm election; otherwise 0 |
| Unemployment change | September state unemployment rate minus the previous September rate, in percentage points, from the same archived October release |

Both incumbent indicators are zero when neither major-party incumbent is running. Prior presidential lean is calculated as 100 × (D − R)/(D + R). The interaction specification additionally includes presidential party multiplied by midterm status.

### Information timing

Each race uses a cutoff of noon Eastern time seven calendar days before Election Day. For 2026 this is October 27, 16:00 UTC. Current-election returns, concurrent presidential results and later economic releases are excluded from predictors. The market benchmark is the last available historical price at or before the cutoff, within a maximum age of 24 hours. All 27 recorded market observations fall 36–40 seconds before the cutoff. This does not establish when the underlying trade occurred or whether the price was executable.

Candidate and incumbent records are retrospectively compiled rather than fully archived at each cutoff. Market rules were retrieved after the election. These limitations prevent describing the exercise as a fully point-in-time or live forecasting experiment.

## 4. Predictive modeling

Logistic regression maps a linear predictor to a probability between zero and one. For predictors x and coefficients β, the model is

$$p(x)=\frac{1}{1+\exp[-(\beta_0+x^T\beta)]}.$$

Model A is an unpenalized logistic regression using prior presidential lean only. Model B uses all six predictors with L2 regularization (C = 1). Model C adds the presidential-party-by-midterm interaction while retaining both main effects. Continuous predictors are standardized using the original training observations; binary predictors are not standardized. No hyperparameter search is conducted.

Models are fitted on 2010–2020 and compared on 2022–2024. Model C is retained only if it improves pooled Brier score by at least 0.002 without worsening either validation cycle. This is a complexity preference, not a statistical significance threshold. After selection, A and B are refitted on all 241 historical observations, retaining the original training-only scaler. The model specification and test forecasts are frozen and hashed before test scoring. Outcomes were already visible during retrospective collection, so this procedure is not preregistration.

### Evaluation metrics

The primary metric is Brier score, the mean squared difference between predicted probability and binary outcome:

$$BS=\frac{1}{n}\sum_{i=1}^n(p_i-y_i)^2.$$

Log loss is the negative mean Bernoulli log likelihood, penalizing confident incorrect forecasts especially strongly. Accuracy measures the proportion of correct classifications using a probability threshold of 0.5. Lower Brier score and log loss are preferable; higher accuracy is preferable. Probability scores are central because a market expresses degrees of confidence rather than merely selecting winners.

## 5. Historical validation

Historical exploratory analysis examines partisan lean, incumbency, economic conditions and election-cycle differences. Partisan lean and incumbency exhibit strong associations with outcomes; unemployment distributions overlap across outcomes. National context variables have few independent election cycles, despite the larger number of state-level observations.

![Historical partisan lean](../outputs/figures/01_historical_partisan_lean.png)

| Model | Brier | Log loss | Accuracy |
|---|---:|---:|---:|
| A | 0.05583 | 0.20570 | 93.22% |
| B | 0.04956 | 0.17074 | 91.53% |
| C | 0.05492 | 0.18388 | 94.92% |

![Historical model validation](../outputs/figures/05_historical_model_validation.png)

Model B reduces pooled Brier score by approximately 11.2% relative to A. Its advantage is not uniform: B improves on A in 2022 but underperforms in 2024. Model C worsens Brier relative to B in both cycles and is rejected despite higher classification accuracy. Model B is therefore selected for the 2026 comparison.

In the final refitted B, a ten-percentage-point increase in prior presidential Democratic margin is associated with approximately 3.29 times the odds of a Democratic Senate victory, holding other inputs fixed. Democratic incumbency is associated with 4.94 times the odds relative to neither major-party incumbent running; Republican incumbency with 0.20 times the odds. These are conditional associations, not causal estimates. The A–B comparison changes both predictors and regularization, so it cannot isolate the effect of any individual feature.

## 6. Retrospective 2026 evaluation

The evaluation uses the 27 frozen forecasts and matching Polymarket probabilities. The repository contains 17 official-final labels, seven provisional official labels recorded as AP-corroborated, and three AP-only labels. The latter ten are supplemental evaluation inputs, not certified results. Their original source evidence must be checked before publication; the following findings are conditional on the recorded labels.

| Model | Brier | Log loss | Accuracy | Correct winners |
|---|---:|---:|---:|---:|
| A | 0.2090 | 0.6691 | 74.07% | 20/27 |
| B | 0.1731 | 0.5971 | 81.48% | 22/27 |
| Polymarket | 0.0863 | 0.2536 | 85.19% | 23/27 |

Model B improves on A by approximately 17.2% in Brier score. Polymarket reduces Brier score by approximately 50.2% relative to B. Although the market classifies only one additional winner correctly, its probability loss is substantially lower.

Summing probabilities gives expected Democratic victories of 9.97 for A, 11.91 for B and 14.36 for Polymarket, compared with 18 Democratic victories in the recorded labels. This expectation calculation does not require independence across races. It describes the eligible cohort, not nationwide Senate control.

### Race-level errors

| State | Recorded outcome | Model B | Polymarket |
|---|---|---:|---:|
| Kansas | Democratic win | 4.05% | 38.5% |
| Texas | Democratic win | 21.79% | 67.5% |
| South Carolina | Democratic win | 3.78% | 22.0% |
| Iowa | Democratic win | 23.68% | 41.5% |
| North Carolina | Democratic win | 52.49% | 97.0% |

These five races account for approximately 78.1% of the net aggregate Brier loss gap between B and the market. Model B has lower individual squared error than Polymarket in six of 27 races. The market does not necessarily identify every winner correctly, but its probabilities are less dismissive of several outcomes that the fundamentals model treats as unlikely.

### Sensitivity analysis

| Subset | n | A Brier | B Brier | Market Brier |
|---|---:|---:|---:|---:|
| All eligible races | 27 | 0.2090 | 0.1731 | 0.0863 |
| Existing official-final labels | 17 | 0.2696 | 0.2370 | 0.1305 |
| Market probability 10–90% inclusive | 7 | 0.6733 | 0.6134 | 0.3290 |

The ranking persists in both sensitivity subsets. The official-final subset is not necessarily representative, and the competitive subset is very small. These are descriptive robustness checks rather than independent hypothesis tests.

## 7. Discussion and limitations

The findings suggest that a compact fundamentals model can improve on a partisan baseline while remaining vulnerable to electoral surprises. Model B's test Brier score is roughly 3.5 times its historical validation score. This is consistent with a possible shift in electoral patterns, but differing race composition and the limited number of cycles prevent identifying distribution shift conclusively.

Information aggregation offers one plausible explanation for the market advantage. Traders may respond to polling, candidate-specific information and national developments absent from the statistical model. The study does not establish that any particular information caused the advantage, nor that prediction markets are generally superior across election cycles.

Other limitations include the retrospective design, incomplete archival provenance, small and correlated test sample, exclusion of incompatible election systems, and lack of an ablation study. Market prices are not necessarily executable probabilities; transaction costs, spreads and liquidity are not evaluated. No trading strategy or realized profitability is tested. The outcome verification hierarchy was relaxed after model freezing but before test scoring, and the resulting supplemental labels require original-source review. The original frozen files remain unchanged.

Future work could add cutoff-aligned polling averages, candidate-specific variables and national sentiment indicators, compare a market-plus-fundamentals model, and evaluate across additional cycles with archived market histories. A prospective experiment would fix eligibility, predictors and evaluation rules before outcomes become known.

## 8. Conclusion

In the recorded test cohort, the six-feature fundamentals model improves on a simple partisan baseline, but does not outperform Polymarket. The largest differences are concentrated in several races labeled as Democratic victories despite low historical-model probabilities. The analysis illustrates both the value of structured political and economic predictors and the limits of extrapolating historical relationships. Subject to verification of the outcome labels, it provides a benchmark-based case study of the potential value of prediction-market information aggregation.

## Sources and reproducibility

- MIT Election Data and Science Lab, Senate returns: https://doi.org/10.7910/DVN/PEJ5QU
- MIT Election Data and Science Lab, presidential returns: https://doi.org/10.7910/DVN/42MVDX
- Congress legislators roster: https://github.com/unitedstates/congress-legislators
- BLS archived October 2026 release: https://www.bls.gov/news.release/archives/laus_10202026.htm
- Polymarket historical prices documentation: https://docs.polymarket.com/api-reference/markets/get-prices-history
- Repository source manifests, `docs/methodology.md`, `docs/historical_analysis.md`, and `data/manual/ap_2026_outcomes.csv`. The AP supplement requires original-source citations and verification of recorded call dates before submission.

Run `python scripts/evaluate_2026.py` from the repository root to reproduce the evaluation tables. The frozen-artifact hash check passed when rerun on the uploaded repository. Raw source archives are not included in the uploaded ZIP, limiting end-to-end source reproduction.

## Appendix: AI assistance

Codex assisted with project planning, data collection and transformation, eligibility auditing, feature engineering, historical exploratory analysis, logistic regression implementation, model freezing and documentation. ChatGPT assisted with evaluation code, interpretation, report drafting and reproducibility checks. The student should review source claims, methodology choices and all final prose. The project records substantive AI decisions in `docs/ai_usage.md`.

**Before submission:** attach the complete required AI prompt/response records and insert the actual conversation links. No conversation URL has been supplied for this draft. Verify original election sources and remove the draft qualification only when justified.
