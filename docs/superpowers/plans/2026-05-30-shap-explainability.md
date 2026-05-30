# SHAP Explainability Implementation Plan

**Goal:** Add post-training SHAP artifacts for the saved SBA National LightGBM model without changing model training or the saved model file.

**Architecture:** Keep training untouched. Add a focused `shap_analysis.py` module for sampling, validation, SHAP calculation, and artifact export, plus a thin `run_shap_analysis.py` entry point.

**Tech Stack:** Python, pandas, scikit-learn, LightGBM, SHAP, matplotlib, unittest

---

### Task 1: Test explainability helpers

- Add tests for deterministic stratified sampling.
- Add tests for positive SHAP Top 5 extraction.
- Add tests that reject leakage columns.

### Task 2: Implement SHAP artifact generation

- Load the existing `outputs_national/sba_default_model.joblib`.
- Reuse `load_dataset()` and `preprocess_dataset()` from `sba_default_ai.py`.
- Build a stratified 10,000-row global sample with `random_state=42`.
- Calculate exact local SHAP values for the first 20 `High` rows in `risk_ranking.csv`.
- Save `shap_summary.png` and `shap_top_cases.csv`.

### Task 3: Document and verify

- Add SHAP dependency and README instructions.
- Run unit tests.
- Run the standalone SHAP script.
- Confirm the existing saved model checksum is unchanged.
