# Matching Evaluation Report

## Purpose and limits

This report records a deterministic single-feature ablation run against the local synthetic catalog. It tests whether configured inputs affect ranking mechanics when removed. It does not measure accuracy, relevance, fairness, user preference, real creator suitability, or statistical significance.

## Reproduction and configuration

Run from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m scripts.evaluate_matching
```

The run used:

- Dataset: `synthetic-catalog-v1`, seed `202503`.
- Independent synthetic query profile seed: `202504`.
- Matching configuration: `matching-experimental-v1`.
- Selected style: `natural`.
- Candidate count: 100 synthetic tutorials.
- Ablations: all 27 feature identifiers in the active configuration, each made unavailable individually.

## Actual results

The baseline had 100 eligible candidates. Its Top 5, in deterministic order, were:

1. `synthetic-tutorial-021`
2. `synthetic-tutorial-025`
3. `synthetic-tutorial-001`
4. `synthetic-tutorial-005`
5. `synthetic-tutorial-069`

Across the 27 single-feature ablations:

- Every run retained 100 eligible candidates; the eligible-candidate count did not change.
- Top-5 set overlap ranged from **3/5 to 5/5**; Jaccard similarity ranged from **0.4286 to 1.0000**.
- The largest mean absolute score change among recommendations shared by the baseline and an ablation was **0.02330**, when `colors.skin` was removed. This mean is over the shared Top-5 items, not all candidates.
- Removing several geometry/proportion features changed Top-5 membership. Some categorical fallback features had no score effect when their continuous group already had comparable measurements.

These are deterministic properties of this generated dataset and query. They do not predict behavior on real people or creators.

## Interpretation

The observed ranking sensitivity confirms that the implementation uses some configured features and that missing values do not automatically eliminate candidates when remaining features satisfy the configured coverage/quality requirements. The unchanged eligibility count also shows that this specific synthetic fixture did not exercise a threshold boundary for candidate eligibility under single-feature removal.

The run compares feature inclusion versus ablation. It does **not** compare competing calibrated algorithms, establish optimal weights, or validate the experimental tolerances and quality thresholds. Those require a separately designed and authorized evaluation dataset and methodology.

The complete machine-readable output is reproducible from the script; no real-person profile or photo is part of this report.
