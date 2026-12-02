# Beyond the Odds Senate forecasting research

Retrospective comparison of state fundamentals and Polymarket forecasts for eligible 2026 U.S. Senate races. Historical EDA and three logistic specifications are complete. Model B is selected, refit on pre-2026 data and frozen. Twenty-seven test probabilities are saved; **2026 performance remains unscored** pending complete official outcomes. No website work has begun.

Start with [historical analysis and results](docs/historical_analysis.md), [dataset review](docs/dataset_review.md) and [methodology](docs/methodology.md). The design is `config/research_design.json`; the pre-fit plan is `config/modeling_plan.json`. Read FIPS and market/token identifiers as strings.

## Rebuild from the preserved local cache

The pinned environment requires Python 3.12 or newer and IANA timezone data; this build used Python 3.15.2. Direct dependencies are pinned in `requirements.txt`, with all installed versions in `requirements-lock.txt`. The local environment is `.venv`.

```sh
python3 scripts/prepare_sources.py
python3 scripts/audit_markets.py
.venv/bin/python scripts/official_outcomes.py
python3 scripts/transform.py
python3 scripts/validate.py
python3 scripts/report_dataset.py
python3 scripts/audit_historical_design.py
.venv/bin/python scripts/explore_historical.py
.venv/bin/python scripts/develop_models.py
.venv/bin/python scripts/verify_model_artifacts.py
```

`python3 scripts/validate.py --require-final-test` deliberately exits 2 until all 27 eligible test outcomes have final official publication evidence. This prevents silently evaluating a convenient subset. A missing final outcome is a pending record, not a new eligibility exclusion.

## Retrieve inputs on another machine

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
python3 scripts/collect.py elections
python3 scripts/collect.py batch config/market_sources.json
```

`collect.py` reuses cached bytes and records URLs, UTC retrieval times and SHA256 hashes. Several official sites reject direct HTTP requests. The reviewed outcome CSV and BLS web captures are preserved under `data/manual`; these are explicit research inputs, not hidden edits. Official PDF/HTML extraction additionally uses the successful request inventories in `config/official_sources*.json`, `config/official_versioned_sources.json` and `config/official_browser_discovered.json`. The current official extractor also needs the preserved sources in `config/outcome_verification_followup.json`. Some requests failed or were superseded; see `docs/source_manifest.json` rather than treating every discovery URL as an input.

New downloads alone do not reproduce an old web snapshot. Preserve `outputs/source_snapshot.tar.gz` for checkpoint `b17ff22`; its hash is unchanged. The current build additionally uses `outputs/source_snapshot_modeling.tar.gz`, containing the full current raw cache including the South Carolina certification sources. Use that archive for the current checkout and verify its companion SHA256 before extracting at the project root. Raw downloads and archives are ignored by Git. Compact reviewed inputs, scripts, processed CSVs, reports and provenance hashes remain tracked. Original source redistribution terms apply; archives are local reproducibility artifacts.

## Historical result and frozen predictions

Training uses 182 eligible 2010–2020 races; validation uses 59 races from 2022/2024. The pre-model consistency audit restored Louisiana 2010 because it used a party-primary general election; the original blanket exclusion was incorrect. All 27 existing 2026 feature rows remain unchanged and hash-checked. The complete inventory reconciles to 315 contests, 47 exclusions and 268 eligible rows.

| Specification | Validation Brier | Log loss | Accuracy |
|---|---:|---:|---:|
| A: Lean-only logistic | 0.05583 | 0.20570 | 93.22% |
| B: Six features, L2 C=1 | **0.04956** | **0.17074** | 91.53% |
| C: B plus interaction | 0.05492 | 0.18388 | **94.92%** |

B is selected on the primary probability score; C worsens Brier in both validation years. B's gain over A is concentrated in 2022 and reverses in 2024. This is limited two-cycle evidence, not a significance result or a finding about Polymarket. There was no hyperparameter search. The baseline is now fitted logistic regression, replacing the earlier proposed unfitted presidential-share proxy.

Preprocessing was fit only on 2010–2020. A and B coefficients were subsequently refit on all 241 pre-2026 races while keeping that scaler fixed. `outputs/models/frozen_model_specification.json` is portable JSON with raw-unit coefficients, data/cohort hashes and versions. Re-running with a changed plan or historical dataset refuses to overwrite the frozen specification; preserve it and explicitly version any revision.

`outputs/predictions/senate_2026_probabilities.csv` contains only identifiers, forecast cutoff, frozen-model hash and the two probabilities. It contains no outcomes, market prices or forecasting errors. Seventeen outcomes have final official publication evidence; ten remain pending. Verification is separate from model selection and cannot change the test cohort.

See `outputs/audit/` for eligibility/timing checks, `outputs/eda/` for historical tables, `outputs/figures/` for five PNG/SVG research figures, and `outputs/models/artifact_checks.json` for 29 model-artifact checks. Figures are standalone research outputs, not website development.

## Files

- `data/processed/master.csv`: one eligible race per row, features, labels, prices and provenance.
- `data/processed/features.csv`: explicit six-feature allowlist plus the unselected interaction and identifiers.
- `data/processed/outcomes.csv`: labels and final/provisional status kept separately.
- `data/processed/market_audit.csv`: 35 reviewed contracts, rules checks and price timestamps.
- `data/processed/race_exclusions.csv`: one row per reason; a race can have several reasons.
- `data/processed/candidate_audit.csv`: candidate aggregation underlying eligibility and outcomes.
- `data/processed/unemployment.csv`: 450 state-year records from nine pre-election BLS vintages.
- `data/manual/`: reviewed official totals, nominal candidate list, party corrections, historical outcome checks and BLS captures.
- `outputs/`: machine-readable audit and validation results.

The earlier feasibility notes are dated evidence, not the current specification. See `docs/ai_usage.md` for the academic AI-assistance log. No credentials or API keys are required for this build.
