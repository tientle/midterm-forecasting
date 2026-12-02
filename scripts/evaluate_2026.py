
"""Evaluate frozen 2026 Senate forecasts against Polymarket."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs/evaluation"
OUTPUT.mkdir(parents=True, exist_ok=True)

# 1. Verify that frozen modeling artifacts have not changed
with open(ROOT / "outputs/audit/frozen_forecast_integrity.json") as f:
    hashes = json.load(f)

for filename, expected in hashes.items():
    actual = hashlib.sha256(
        (ROOT / filename).read_bytes()
    ).hexdigest()

    assert actual == expected, f"File changed: {filename}"

print("Frozen artifact integrity: PASSED")

# 2. Load data
master = pd.read_csv(ROOT / "data/processed/master.csv")

predictions = pd.read_csv(
    ROOT / "outputs/predictions/senate_2026_probabilities.csv"
)

ap = pd.read_csv(
    ROOT / "data/manual/ap_2026_outcomes.csv"
)

# Preserve the original test cohort
test = master.loc[master["split"] == "test"].copy()

assert len(test) == 27
assert test["race_id"].is_unique
assert predictions["race_id"].is_unique
assert ap["state"].is_unique
assert set(test["race_id"]) == set(predictions["race_id"])

# 3. Merge frozen predictions and supplemental results
test = test.merge(
    predictions.drop(columns=["forecast_cutoff"]),
    on="race_id",
    how="left",
    validate="one_to_one"
)

ap = ap.rename(columns={
    "democratic_win": "ap_democratic_win",
    "winner": "ap_winner"
})

test = test.merge(
    ap,
    on="state",
    how="left",
    validate="one_to_one"
)

# 4. Construct independent evaluation labels
# Preserve official final labels where available.
test["actual_outcome"] = test["democratic_win"]
test["evaluation_status"] = "official_final"

for i, row in test.iterrows():
    if pd.notna(row["democratic_win"]):
        continue

    if pd.notna(row["provisional_democratic_win"]):
        # Provisional labels must agree with AP.
        assert pd.notna(row["ap_democratic_win"])
        assert (
            row["provisional_democratic_win"]
            == row["ap_democratic_win"]
        ), f"Outcome conflict: {row['state']}"

        test.loc[i, "actual_outcome"] = (
            row["provisional_democratic_win"]
        )
        test.loc[i, "evaluation_status"] = (
            "official_provisional_ap_confirmed"
        )

    elif pd.notna(row["ap_democratic_win"]):
        test.loc[i, "actual_outcome"] = (
            row["ap_democratic_win"]
        )
        test.loc[i, "evaluation_status"] = "ap_called"

# Ensure all 27 races have valid binary outcomes.
assert test["actual_outcome"].notna().all()
assert test["actual_outcome"].isin([0, 1]).all()

test["actual_outcome"] = test["actual_outcome"].astype(int)

# 5. Define models
models = {
    "Model A": "model_A_probability",
    "Model B": "fundamentals_probability",
    "Polymarket": "market_probability"
}

for column in models.values():
    assert test[column].notna().all()
    assert test[column].between(0, 1).all()

# 6. Define evaluation metrics
def evaluate(y, p):
    """Calculate probability and classification metrics."""

    # Prevent log(0) when calculating log loss.
    clipped = np.clip(p, 1e-15, 1 - 1e-15)

    return {
        "n_races": len(y),
        "brier_score": np.mean((p - y) ** 2),
        "log_loss": -np.mean(
            y * np.log(clipped)
            + (1 - y) * np.log(1 - clipped)
        ),
        "accuracy": np.mean((p >= 0.5).astype(int) == y)
    }

# 7. Evaluate the full cohort and sensitivity subsets
subsets = {
    "all_races": test,

    # Restrict to previously verified final labels.
    "official_final_only": test[
        test["evaluation_status"] == "official_final"
    ],

    # Restrict to races considered competitive by the market.
    "competitive_races": test[
        test["market_probability"].between(0.10, 0.90)
    ]
}

results = []

for subset_name, subset in subsets.items():
    if subset.empty:
        continue

    for model_name, column in models.items():
        metrics = evaluate(
            subset["actual_outcome"].to_numpy(),
            subset[column].to_numpy()
        )

        results.append({
            "subset": subset_name,
            "model": model_name,
            **metrics
        })

metrics_df = pd.DataFrame(results)

# 8. Calculate race-level prediction errors
for model_name, column in models.items():
    label = model_name.lower().replace(" ", "_")

    test[f"{label}_brier"] = (
        test[column] - test["actual_outcome"]
    ) ** 2

    test[f"{label}_correct"] = (
        (test[column] >= 0.5).astype(int)
        == test["actual_outcome"]
    )

# Positive improvement means Model B beat Polymarket.
test["brier_improvement"] = (
    test["polymarket_brier"] - test["model_b_brier"]
)

# Positive gap means Model B was more optimistic
# about a Democratic victory than Polymarket.
test["probability_gap"] = (
    test["fundamentals_probability"]
    - test["market_probability"]
)

# 9. Save results without overwriting original datasets
metrics_df.to_csv(
    OUTPUT / "metrics.csv",
    index=False
)

test.to_csv(
    OUTPUT / "race_comparison.csv",
    index=False
)

# 10. Display results
print("\n--- Outcome Verification ---")
print(test["evaluation_status"].value_counts())

print("\n--- Evaluation Metrics ---")
print(metrics_df.round(4).to_string(index=False))

display_columns = [
    "state",
    "actual_outcome",
    "fundamentals_probability",
    "market_probability",
    "brier_improvement"
]

print("\n--- Biggest Model B Improvements ---")
print(
    test.nlargest(5, "brier_improvement")[display_columns]
    .round(4).to_string(index=False)
)

print("\n--- Biggest Model B Underperformance ---")
print(
    test.nsmallest(5, "brier_improvement")[display_columns]
    .round(4).to_string(index=False)
)

print("\nEvaluation outputs saved to:", OUTPUT)
