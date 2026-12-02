# Beyond the Odds data preparation

Retrospective comparison of state fundamentals and Polymarket forecasts for eligible 2026 U.S. Senate races. Collection and transformation only; no models, scores or website have been created.

Start with [the dataset review](docs/dataset_review.md) and [methodology](docs/methodology.md). The frozen design is `config/research_design.json`. All CSV files use headers and UTF-8; read FIPS and market/token identifiers as strings.

## Rebuild from the preserved local cache

Python 3.11 or newer with IANA timezone data is required. Only the official-source extraction script requires the two packages in `requirements.txt`. The local environment is `.venv`; pandas was used for exploratory inspection but is not required by the pipeline.

```sh
python3 scripts/prepare_sources.py
python3 scripts/audit_markets.py
.venv/bin/python scripts/official_outcomes.py
python3 scripts/transform.py
python3 scripts/validate.py
python3 scripts/report_dataset.py
```

`python3 scripts/validate.py --require-final-test` deliberately exits 2 until all 27 eligible test outcomes have final official publication evidence. This prevents silently evaluating a convenient subset. A missing final outcome is a pending record, not a new eligibility exclusion.

## Retrieve inputs on another machine

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
python3 scripts/collect.py elections
python3 scripts/collect.py batch config/market_sources.json
```

`collect.py` reuses cached bytes and records URLs, UTC retrieval times and SHA256 hashes. Several official sites reject direct HTTP requests. The reviewed outcome CSV and BLS web captures are preserved under `data/manual`; these are explicit research inputs, not hidden edits. Official PDF/HTML extraction additionally uses the successful request inventories in `config/official_sources*.json`, `config/official_versioned_sources.json` and `config/official_browser_discovered.json`. Some requests failed or were superseded; see `docs/source_manifest.json` rather than treating every discovery URL as an input.

New downloads alone do not reproduce an old web snapshot. Preserve `outputs/source_snapshot.tar.gz` alongside the submission; it contains the frozen raw cache needed for this build. Extract it at the project root before rebuilding. Raw downloads and the archive are ignored by Git to avoid bloating the repository. The compact reviewed inputs, scripts, processed CSVs, reports and provenance manifest remain trackable. Original source redistribution terms apply; the archive is a local reproducibility artifact.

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
