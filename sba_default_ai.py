from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence
import warnings


TARGET_COLUMN = "Default"

IDENTIFIER_COLUMNS = {
    "LoanNr_ChkDgt",
    "Name",
}

LEAKAGE_COLUMNS = {
    "MIS_Status",
    "ChgOffDate",
    "ChgOffPrinGr",
}

DEFAULT_DATA_PATH = Path("dataset") / "SBAcase.11.13.17.csv"

MONEY_COLUMNS = {
    "DisbursementGross",
    "BalanceGross",
    "ChgOffPrinGr",
    "GrAppv",
    "SBA_Appv",
}

DATE_COLUMNS = {
    "ApprovalDate",
    "DisbursementDate",
}


def build_feature_columns(columns: Sequence[str]) -> list[str]:
    excluded = {TARGET_COLUMN, *IDENTIFIER_COLUMNS, *LEAKAGE_COLUMNS}
    return [column for column in columns if column not in excluded]


def prepare_target(dataframe):
    pd = _import_pandas()
    prepared = dataframe.copy()
    if TARGET_COLUMN in prepared.columns:
        prepared[TARGET_COLUMN] = pd.to_numeric(prepared[TARGET_COLUMN], errors="coerce")
        return prepared

    if "MIS_Status" not in prepared.columns:
        raise ValueError("Default 컬럼이 없고 MIS_Status에서도 타깃을 만들 수 없습니다.")

    status = prepared["MIS_Status"].astype("string").str.strip().str.upper()
    prepared[TARGET_COLUMN] = status.map({"P I F": 0, "CHGOFF": 1})
    return prepared


def clean_raw_sba_columns(dataframe):
    pd = _import_pandas()
    cleaned = dataframe.copy()

    for column in MONEY_COLUMNS:
        if column in cleaned.columns:
            cleaned[column] = (
                cleaned[column]
                .astype("string")
                .str.replace("$", "", regex=False)
                .str.replace(",", "", regex=False)
                .str.strip()
            )
            cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")

    if "ApprovalFY" in cleaned.columns:
        cleaned["ApprovalFY"] = pd.to_numeric(
            cleaned["ApprovalFY"].astype("string").str.extract(r"(\d{4})")[0],
            errors="coerce",
        )

    for column in DATE_COLUMNS:
        if column in cleaned.columns:
            parsed = pd.to_datetime(cleaned[column], errors="coerce", format="mixed")
            cleaned[f"{column}_year"] = parsed.dt.year
            cleaned[f"{column}_month"] = parsed.dt.month
            cleaned[f"{column}_quarter"] = parsed.dt.quarter
            cleaned = cleaned.drop(columns=[column])

    return cleaned


def classify_risk(probability: float) -> str:
    if probability >= 0.50:
        return "High"
    if probability >= 0.20:
        return "Medium"
    return "Low"


def generate_risk_explanation(
    company_info: Mapping[str, Any],
    probability: float,
    grade: str,
    top_features: Sequence[str],
) -> str:
    direction = {
        "High": "부실 위험이 높습니다",
        "Medium": "부실 위험이 중간 수준입니다",
        "Low": "부실 위험이 낮습니다",
    }.get(grade, "부실 위험을 확인했습니다")

    reason_parts = []
    for feature in top_features[:3]:
        display_feature = _clean_feature_name(feature)
        feature_label, value = _describe_feature_value(company_info, display_feature)
        if value is None:
            reason_parts.append(f"{feature_label} 요인이 모델 판단에 중요하게 작용했습니다")
        else:
            reason_parts.append(f"{feature_label} 값({value})이 모델 판단에 중요하게 작용했습니다")

    if reason_parts:
        reasons = "; ".join(reason_parts)
    else:
        reasons = "특정 단일 요인보다 여러 기업/대출 특성이 함께 반영되었습니다"

    return (
        f"예상 부실 확률은 {probability:.1%}이며 위험 등급은 {grade}입니다. "
        f"이 기업의 {direction}. 주요 근거는 {reasons}."
    )


@dataclass
class DefaultRiskAgent:
    pipeline: Any
    top_features: Sequence[str]
    feature_columns: Sequence[str] | None = None

    def predict_company(self, company_info: Mapping[str, Any]) -> dict[str, Any]:
        pd = _import_pandas()
        company_frame = clean_raw_sba_columns(pd.DataFrame([dict(company_info)]))
        if self.feature_columns is not None:
            for column in self.feature_columns:
                if column not in company_frame.columns:
                    company_frame[column] = pd.NA
            company_frame = company_frame[list(self.feature_columns)]
        probability = float(_predict_proba(self.pipeline, company_frame)[0][1])
        grade = classify_risk(probability)
        return {
            "default_probability": probability,
            "risk_grade": grade,
            "top_features": list(self.top_features[:3]),
            "explanation": generate_risk_explanation(
                company_info,
                probability=probability,
                grade=grade,
                top_features=self.top_features,
            ),
        }


def score_portfolio(dataframe, agent: DefaultRiskAgent, top_n: int | None = None):
    scored = dataframe.copy()
    probabilities = [float(pair[1]) for pair in _predict_proba(agent.pipeline, scored)]
    scored["default_probability"] = probabilities
    scored["risk_grade"] = [classify_risk(float(probability)) for probability in probabilities]
    scored["top_risk_factors"] = ", ".join(agent.top_features[:3])
    scored = scored.sort_values("default_probability", ascending=False).reset_index(drop=True)
    if top_n is not None:
        scored = scored.head(top_n).copy()
    scored["explanation"] = [
        generate_risk_explanation(
            row.to_dict(),
            probability=float(probability),
            grade=grade,
            top_features=agent.top_features,
        )
        for (_, row), probability, grade in zip(
            scored.iterrows(),
            probabilities,
            scored["risk_grade"],
        )
    ]

    return scored


def load_dataset(data_path: str | Path = DEFAULT_DATA_PATH):
    pd = _import_pandas()
    path = Path(data_path)
    if path.suffix.lower() in {".xlsx", ".xls"}:
        dataframe = pd.read_excel(path)
    else:
        dataframe = pd.read_csv(path, low_memory=False)
    return prepare_target(clean_raw_sba_columns(dataframe))


def preprocess_dataset(dataframe):
    dataframe = prepare_target(clean_raw_sba_columns(dataframe))
    dataframe = dataframe[dataframe[TARGET_COLUMN].notna()].copy()
    feature_columns = build_feature_columns(list(dataframe.columns))
    x = dataframe[feature_columns].copy()
    y = dataframe[TARGET_COLUMN].astype(int)

    for column in x.columns:
        if x[column].dtype == "object":
            x[column] = x[column].astype("string")

    return x, y


def train_default_model(
    data_path: str | Path = DEFAULT_DATA_PATH,
    output_dir: str | Path = "outputs",
    model_type: str = "xgboost",
    random_state: int = 42,
    ranking_top_n: int | None = 1000,
) -> dict[str, Any]:
    pd = _import_pandas()
    plt = _import_matplotlib()
    joblib = _import_joblib()

    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.metrics import (
        accuracy_score,
        f1_score,
        precision_score,
        recall_score,
        roc_auc_score,
    )
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder

    dataframe = load_dataset(data_path)
    x, y = preprocess_dataset(dataframe)

    numeric_features = x.select_dtypes(include=["number", "bool"]).columns.tolist()
    categorical_features = [column for column in x.columns if column not in numeric_features]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", SimpleImputer(strategy="median"), numeric_features),
            (
                "cat",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        (
                            "encoder",
                            OneHotEncoder(
                                handle_unknown="ignore",
                                max_categories=50,
                                sparse_output=True,
                            ),
                        ),
                    ]
                ),
                categorical_features,
            ),
        ]
    )

    model = _build_model(model_type=model_type, random_state=random_state)
    pipeline = Pipeline(steps=[("preprocessor", preprocessor), ("model", model)])

    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.2,
        random_state=random_state,
        stratify=y,
    )

    pipeline.fit(x_train, y_train)

    with _suppress_lgbm_feature_name_warning():
        y_pred = pipeline.predict(x_test)
    y_probability = _predict_proba(pipeline, x_test)[:, 1]

    metrics = {
        "accuracy": accuracy_score(y_test, y_pred),
        "precision": precision_score(y_test, y_pred, zero_division=0),
        "recall": recall_score(y_test, y_pred, zero_division=0),
        "f1_score": f1_score(y_test, y_pred, zero_division=0),
        "roc_auc": roc_auc_score(y_test, y_probability),
    }

    importances = extract_feature_importance(pipeline)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    importance_csv = output_path / "feature_importance.csv"
    importance_png = output_path / "feature_importance.png"
    model_path = output_path / "sba_default_model.joblib"
    ranking_csv = output_path / "risk_ranking.csv"

    pd.DataFrame(importances, columns=["feature", "importance"]).to_csv(
        importance_csv,
        index=False,
        encoding="utf-8-sig",
    )
    plot_feature_importance(importances[:20], importance_png, plt)
    joblib.dump(pipeline, model_path)

    agent = DefaultRiskAgent(
        pipeline=pipeline,
        top_features=[feature for feature, _ in importances[:3]],
        feature_columns=list(x.columns),
    )
    ranking = score_portfolio(dataframe, agent, top_n=ranking_top_n)
    ranking_columns = [
        column
        for column in [
            "LoanNr_ChkDgt",
            "Name",
            "City",
            "State",
            "Bank",
            "ApprovalFY",
            "Term",
            "GrAppv",
            "SBA_Appv",
            "default_probability",
            "risk_grade",
            "top_risk_factors",
            "explanation",
        ]
        if column in ranking.columns
    ]
    ranking[ranking_columns].to_csv(ranking_csv, index=False, encoding="utf-8-sig")

    return {
        "metrics": metrics,
        "feature_importance": importances,
        "agent": agent,
        "model_path": model_path,
        "importance_csv": importance_csv,
        "importance_png": importance_png,
        "ranking_csv": ranking_csv,
        "feature_columns": list(x.columns),
    }


def extract_feature_importance(pipeline) -> list[tuple[str, float]]:
    preprocessor = pipeline.named_steps["preprocessor"]
    model = pipeline.named_steps["model"]

    feature_names = preprocessor.get_feature_names_out()
    readable_names = [_clean_feature_name(name) for name in feature_names]

    if hasattr(model, "feature_importances_"):
        importances = model.feature_importances_
    else:
        raise ValueError("The selected model does not expose feature_importances_.")

    ranked = sorted(
        zip(readable_names, [float(value) for value in importances]),
        key=lambda item: item[1],
        reverse=True,
    )
    return ranked


def plot_feature_importance(importances: Sequence[tuple[str, float]], output_path: Path, plt) -> None:
    features = [feature for feature, _ in reversed(importances)]
    scores = [importance for _, importance in reversed(importances)]

    plt.figure(figsize=(10, 7))
    plt.barh(features, scores, color="#2563eb")
    plt.xlabel("Importance")
    plt.title("Top Feature Importance for SBA Default Prediction")
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()


def load_agent(model_path: str | Path, top_features: Sequence[str]) -> DefaultRiskAgent:
    joblib = _import_joblib()
    pipeline = joblib.load(model_path)
    return DefaultRiskAgent(pipeline=pipeline, top_features=top_features)


def _build_model(model_type: str, random_state: int):
    normalized = model_type.lower()
    if normalized == "xgboost":
        try:
            from xgboost import XGBClassifier
        except ImportError as exc:
            raise ImportError(
                "xgboost가 설치되어 있지 않습니다. `pip install -r requirements.txt`를 실행하세요."
            ) from exc

        return XGBClassifier(
            n_estimators=300,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            eval_metric="logloss",
            random_state=random_state,
        )

    if normalized == "lightgbm":
        try:
            from lightgbm import LGBMClassifier
        except ImportError as exc:
            raise ImportError(
                "lightgbm이 설치되어 있지 않습니다. `pip install -r requirements.txt`를 실행하세요."
            ) from exc

        return LGBMClassifier(
            n_estimators=300,
            learning_rate=0.05,
            num_leaves=31,
            random_state=random_state,
        )

    raise ValueError("model_type은 'xgboost' 또는 'lightgbm'만 지원합니다.")


def _predict_proba(pipeline, rows):
    with _suppress_lgbm_feature_name_warning():
        return pipeline.predict_proba(rows)


@contextmanager
def _suppress_lgbm_feature_name_warning():
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message="X does not have valid feature names.*",
            category=UserWarning,
        )
        yield


def _clean_feature_name(feature_name: str) -> str:
    cleaned = feature_name
    for prefix in ("num__", "cat__"):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix) :]
    return cleaned


def _describe_feature_value(company_info: Mapping[str, Any], feature_name: str):
    if feature_name in company_info:
        return feature_name, company_info[feature_name]

    if "_" in feature_name:
        base_name, category = feature_name.rsplit("_", 1)
        if base_name in company_info:
            return base_name, f"실제값 {company_info[base_name]}, 모델 중요 범주 {category}"

    return feature_name, None


def _import_pandas():
    try:
        import pandas as pd
    except ImportError as exc:
        raise ImportError(
            "pandas가 설치되어 있지 않습니다. `pip install -r requirements.txt`를 실행하세요."
        ) from exc
    return pd


def _import_matplotlib():
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise ImportError(
            "matplotlib가 설치되어 있지 않습니다. `pip install -r requirements.txt`를 실행하세요."
        ) from exc
    return plt


def _import_joblib():
    try:
        import joblib
    except ImportError as exc:
        raise ImportError(
            "joblib가 설치되어 있지 않습니다. `pip install -r requirements.txt`를 실행하세요."
        ) from exc
    return joblib
