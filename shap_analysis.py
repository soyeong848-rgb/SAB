from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Sequence
import warnings

import numpy as np
import pandas as pd
from joblib import load
from sklearn.model_selection import train_test_split

from sba_default_ai import LEAKAGE_COLUMNS, classify_risk, load_dataset, preprocess_dataset


DEFAULT_MODEL_PATH = Path("outputs_national") / "sba_default_model.joblib"
DEFAULT_RANKING_PATH = Path("outputs_national") / "risk_ranking.csv"
DEFAULT_OUTPUT_DIR = Path("outputs_national")
DEFAULT_DATA_PATH = Path("dataset") / "SBAnational.csv"


def stratified_sample(
    features: pd.DataFrame,
    target: pd.Series,
    sample_size: int = 10_000,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.Series]:
    if sample_size <= 0:
        raise ValueError("sample_size must be greater than zero.")

    if len(features) != len(target):
        raise ValueError("features and target must contain the same number of rows.")

    if len(features) <= sample_size:
        return features.copy(), target.copy()

    sampled_features, _, sampled_target, _ = train_test_split(
        features,
        target,
        train_size=sample_size,
        random_state=random_state,
        stratify=target,
    )
    return sampled_features, sampled_target


def validate_no_leakage(feature_columns: Sequence[str]) -> None:
    leakage = sorted(set(feature_columns) & LEAKAGE_COLUMNS)
    if leakage:
        raise ValueError(f"Leakage columns are not allowed in SHAP analysis: {', '.join(leakage)}")


def extract_top_positive_factors(
    feature_names: Sequence[str],
    shap_values: Sequence[float],
    top_k: int = 5,
) -> list[tuple[str, float]]:
    positive_factors = [
        (feature, float(value))
        for feature, value in zip(feature_names, shap_values)
        if float(value) > 0
    ]
    return sorted(positive_factors, key=lambda item: item[1], reverse=True)[:top_k]


def generate_shap_artifacts(
    data_path: str | Path = DEFAULT_DATA_PATH,
    model_path: str | Path = DEFAULT_MODEL_PATH,
    ranking_path: str | Path = DEFAULT_RANKING_PATH,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    summary_sample_size: int = 10_000,
    local_case_count: int = 20,
    random_state: int = 42,
) -> dict[str, object]:
    shap = _import_shap()
    import matplotlib.pyplot as plt

    dataframe = load_dataset(data_path)
    features, target = preprocess_dataset(dataframe)
    validate_no_leakage(features.columns)

    pipeline = load(model_path)
    preprocessor = pipeline.named_steps["preprocessor"]
    model = pipeline.named_steps["model"]
    model_columns = list(preprocessor.feature_names_in_)
    feature_names = [_clean_feature_name(name) for name in preprocessor.get_feature_names_out()]

    summary_features, summary_target = stratified_sample(
        features.reindex(columns=model_columns),
        target,
        sample_size=summary_sample_size,
        random_state=random_state,
    )
    summary_matrix = _to_dense(preprocessor.transform(summary_features))

    explainer = shap.TreeExplainer(model)
    with _suppress_expected_warnings():
        summary_shap_values = _normalize_binary_shap_values(explainer.shap_values(summary_matrix))

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    summary_png = output_path / "shap_summary.png"
    top_cases_csv = output_path / "shap_top_cases.csv"

    plt.figure()
    shap.summary_plot(
        summary_shap_values,
        summary_matrix,
        feature_names=feature_names,
        max_display=20,
        show=False,
    )
    plt.tight_layout()
    plt.savefig(summary_png, dpi=160, bbox_inches="tight")
    plt.close()

    ranking = pd.read_csv(ranking_path, encoding="utf-8-sig")
    high_risk_cases = ranking[ranking["risk_grade"] == "High"].head(local_case_count).copy()
    if len(high_risk_cases) < local_case_count:
        raise ValueError(f"Expected {local_case_count} High Risk cases, found {len(high_risk_cases)}.")

    local_source = _select_ranked_source_rows(dataframe, high_risk_cases)
    local_features = local_source.reindex(columns=model_columns)
    validate_no_leakage(local_features.columns)
    local_matrix = _to_dense(preprocessor.transform(local_features))
    with _suppress_expected_warnings():
        local_shap_values = _normalize_binary_shap_values(explainer.shap_values(local_matrix))
        local_probabilities = pipeline.predict_proba(local_features)[:, 1]

    top_cases = []
    for rank, (_, source_row), probability, row_shap_values in zip(
        range(1, local_case_count + 1),
        local_source.iterrows(),
        local_probabilities,
        local_shap_values,
    ):
        factors = extract_top_positive_factors(feature_names, row_shap_values, top_k=5)
        record = {
            "risk_rank": rank,
            "LoanNr_ChkDgt": source_row.get("LoanNr_ChkDgt"),
            "Name": source_row.get("Name"),
            "default_probability": float(probability),
            "risk_grade": classify_risk(float(probability)),
        }
        for index in range(5):
            factor_number = index + 1
            if index < len(factors):
                feature, value = factors[index]
                record[f"risk_factor_{factor_number}"] = feature
                record[f"shap_value_{factor_number}"] = value
            else:
                record[f"risk_factor_{factor_number}"] = ""
                record[f"shap_value_{factor_number}"] = np.nan
        top_cases.append(record)

    pd.DataFrame(top_cases).to_csv(top_cases_csv, index=False, encoding="utf-8-sig")

    return {
        "summary_png": summary_png,
        "top_cases_csv": top_cases_csv,
        "summary_sample_size": len(summary_features),
        "summary_target_counts": summary_target.value_counts().sort_index().to_dict(),
        "local_case_count": len(top_cases),
    }


def _select_ranked_source_rows(dataframe: pd.DataFrame, ranking: pd.DataFrame) -> pd.DataFrame:
    id_column = "LoanNr_ChkDgt"
    if id_column not in dataframe.columns or id_column not in ranking.columns:
        raise ValueError(f"{id_column} is required to match ranked cases to source data.")

    source = dataframe.drop_duplicates(subset=[id_column]).set_index(id_column, drop=False)
    ranked_ids = ranking[id_column].tolist()
    missing_ids = [loan_id for loan_id in ranked_ids if loan_id not in source.index]
    if missing_ids:
        raise ValueError(f"Could not find {len(missing_ids)} ranked loan ids in the source dataset.")

    return source.loc[ranked_ids].reset_index(drop=True)


def _normalize_binary_shap_values(values) -> np.ndarray:
    if isinstance(values, list):
        values = values[-1]

    normalized = np.asarray(getattr(values, "values", values))
    if normalized.ndim == 3:
        normalized = normalized[:, :, -1]
    if normalized.ndim != 2:
        raise ValueError(f"Expected 2D SHAP values, received shape {normalized.shape}.")
    return normalized


def _to_dense(values) -> np.ndarray:
    if hasattr(values, "toarray"):
        values = values.toarray()
    return np.asarray(values)


def _clean_feature_name(feature_name: str) -> str:
    for prefix in ("num__", "cat__"):
        if feature_name.startswith(prefix):
            return feature_name[len(prefix) :]
    return feature_name


def _import_shap():
    try:
        import shap
    except ImportError as exc:
        raise ImportError(
            "shap is not installed. Run `pip install -r requirements.txt` before SHAP analysis."
        ) from exc
    return shap


@contextmanager
def _suppress_expected_warnings():
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message="LightGBM binary classifier with TreeExplainer shap values output has changed.*",
            category=UserWarning,
        )
        warnings.filterwarnings(
            "ignore",
            message="X does not have valid feature names.*",
            category=UserWarning,
        )
        yield
