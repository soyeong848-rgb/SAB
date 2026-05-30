from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import warnings

import pandas as pd
from joblib import load

from sba_default_ai import classify_risk, load_dataset, preprocess_dataset


OUTPUT_DIR = Path("outputs_national")
DEFAULT_DATA_PATH = Path("dataset") / "SBAnational.csv"
DEFAULT_MODEL_PATH = OUTPUT_DIR / "sba_default_model.joblib"
DEFAULT_FULL_PREDICTIONS_PATH = OUTPUT_DIR / "full_predictions.csv"
DEFAULT_PORTFOLIO_SUMMARY_PATH = OUTPUT_DIR / "portfolio_summary.csv"
DEFAULT_PORTFOLIO_SUMMARY_MD_PATH = OUTPUT_DIR / "portfolio_summary.md"
DEFAULT_MONITOR_REPORT_PATH = OUTPUT_DIR / "monitor_report.md"

GRADE_ORDER = ["Low", "Medium", "High"]


def score_full_portfolio(source: pd.DataFrame, features: pd.DataFrame, pipeline) -> pd.DataFrame:
    with _suppress_lgbm_feature_name_warning():
        probabilities = [float(pair[1]) for pair in pipeline.predict_proba(features)]
    scored = pd.DataFrame(
        {
            "LoanNr_ChkDgt": source["LoanNr_ChkDgt"].tolist(),
            "Name": source["Name"].tolist(),
            "default_probability": probabilities,
            "risk_grade": [classify_risk(probability) for probability in probabilities],
        }
    )
    return scored


def summarize_portfolio(predictions: pd.DataFrame) -> pd.DataFrame:
    counts = predictions["risk_grade"].value_counts().to_dict()
    total = len(predictions)
    return pd.DataFrame(
        [
            {
                "risk_grade": grade,
                "count": int(counts.get(grade, 0)),
                "ratio": float(counts.get(grade, 0) / total) if total else 0.0,
            }
            for grade in GRADE_ORDER
        ]
    )


def write_portfolio_summary_markdown(
    summary: pd.DataFrame,
    output_path: str | Path,
    total_rows: int,
) -> Path:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "# 전체 포트폴리오 위험등급 분포",
        "",
        "## 산출 범위",
        "",
        f"이 문서는 SBA National의 **전체 학습 가능 데이터 기준** 위험등급 분포입니다. 총 {total_rows:,}건에 대해 저장된 LightGBM 모델로 부실확률을 예측했습니다.",
        "",
        "기존 `risk_ranking.csv`는 상위 위험 대출 1,000건 알림 대상 리스트이며, 이 문서의 분포는 별도 파일 `full_predictions.csv`를 기준으로 계산했습니다.",
        "",
        "## 위험등급별 분포",
        "",
        "| 위험등급 | 건수 | 비율 |",
        "| --- | ---: | ---: |",
    ]

    for row in summary.itertuples(index=False):
        lines.append(f"| {row.risk_grade} | {int(row.count)}건 | {float(row.ratio):.2%} |")

    lines.extend(
        [
            "",
            "## 활용 방법",
            "",
            "- `full_predictions.csv`: 전체 학습 가능 데이터의 대출별 부실확률 및 위험등급",
            "- `portfolio_summary.csv`: Low / Medium / High 건수와 비율",
            "- `risk_ranking.csv`: 리스크 담당자가 우선 확인할 상위 위험 대출 1,000건",
            "",
            "## 유의사항",
            "",
            "이 결과는 정적 대출 데이터 기반 분포입니다. 실시간 뉴스, 월별 상환 이력, 매출, 현금흐름 변화는 아직 반영하지 않습니다.",
            "",
        ]
    )

    output.write_text("\n".join(lines), encoding="utf-8")
    return output


def update_monitor_report(
    monitor_report_path: str | Path,
    summary: pd.DataFrame,
    total_rows: int,
) -> Path:
    report_path = Path(monitor_report_path)
    report = report_path.read_text(encoding="utf-8")
    old_block = "\n".join(
        [
            "| 전체 포트폴리오 기준 위험등급 분포 | 미산출 |",
            "| 산출을 위해 필요한 데이터 | 전체 예측 결과 파일 필요 |",
        ]
    )
    new_block = "\n".join(
        [
            "| 전체 포트폴리오 기준 위험등급 분포 | 별도 산출 완료 |",
            f"| 전체 예측 범위 | 전체 학습 가능 데이터 {total_rows:,}건 |",
            "| 전체 예측 결과 | `full_predictions.csv` |",
            "| 등급별 요약 | `portfolio_summary.csv`, `portfolio_summary.md` |",
        ]
    )
    if old_block in report:
        report = report.replace(old_block, new_block)
    report = report.replace(
        "- 전체 위험등급 분포를 보려면 전체 테스트셋 또는 전체 데이터셋에 대한 예측 결과 파일이 필요합니다.",
        "- 전체 위험등급 분포는 별도 생성한 `full_predictions.csv`에서 확인할 수 있습니다.",
    )

    distribution_lines = [
        "",
        "## 전체 포트폴리오 기준 분포",
        "",
        f"별도 생성한 `full_predictions.csv` 기준으로 전체 학습 가능 데이터 {total_rows:,}건의 위험등급 분포를 산출했습니다.",
        "",
        "| 위험등급 | 건수 | 비율 |",
        "| --- | ---: | ---: |",
    ]
    for row in summary.itertuples(index=False):
        distribution_lines.append(
            f"| {row.risk_grade} | {int(row.count)}건 | {float(row.ratio):.2%} |"
        )
    distribution_lines.extend(
        [
            "",
            "상세 파일은 `portfolio_summary.csv`와 `portfolio_summary.md`에서 확인할 수 있습니다.",
            "",
        ]
    )

    marker = "## 위험등급별 모니터링 정책"
    if "## 전체 포트폴리오 기준 분포" not in report and marker in report:
        report = report.replace(marker, "\n".join(distribution_lines) + "\n" + marker)
    elif "## 전체 포트폴리오 기준 분포" not in report:
        report = report.rstrip() + "\n" + "\n".join(distribution_lines)

    report_path.write_text(report, encoding="utf-8")
    return report_path


def generate_full_portfolio_artifacts(
    data_path: str | Path = DEFAULT_DATA_PATH,
    model_path: str | Path = DEFAULT_MODEL_PATH,
    output_dir: str | Path = OUTPUT_DIR,
    monitor_report_path: str | Path = DEFAULT_MONITOR_REPORT_PATH,
) -> dict[str, object]:
    dataframe = load_dataset(data_path)
    features, _ = preprocess_dataset(dataframe)
    source = dataframe.loc[features.index]
    pipeline = load(model_path)

    preprocessor = pipeline.named_steps["preprocessor"]
    model_columns = list(preprocessor.feature_names_in_)
    predictions = score_full_portfolio(source, features.reindex(columns=model_columns), pipeline)
    summary = summarize_portfolio(predictions)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    full_predictions_path = output_path / "full_predictions.csv"
    summary_csv_path = output_path / "portfolio_summary.csv"
    summary_md_path = output_path / "portfolio_summary.md"

    predictions.to_csv(full_predictions_path, index=False, encoding="utf-8-sig")
    summary.to_csv(summary_csv_path, index=False, encoding="utf-8-sig")
    write_portfolio_summary_markdown(summary, summary_md_path, total_rows=len(predictions))
    update_monitor_report(monitor_report_path, summary, total_rows=len(predictions))

    return {
        "full_predictions_path": full_predictions_path,
        "summary_csv_path": summary_csv_path,
        "summary_md_path": summary_md_path,
        "monitor_report_path": Path(monitor_report_path),
        "total_rows": len(predictions),
        "summary": summary,
    }


def main() -> None:
    result = generate_full_portfolio_artifacts()

    print("=== Full Portfolio Risk Distribution ===")
    print(f"total_rows: {result['total_rows']}")
    for row in result["summary"].itertuples(index=False):
        print(f"{row.risk_grade}: {int(row.count)} ({float(row.ratio):.2%})")
    print(f"full_predictions: {result['full_predictions_path']}")
    print(f"portfolio_summary_csv: {result['summary_csv_path']}")
    print(f"portfolio_summary_md: {result['summary_md_path']}")
    print(f"monitor_report_updated: {result['monitor_report_path']}")


@contextmanager
def _suppress_lgbm_feature_name_warning():
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message="X does not have valid feature names.*",
            category=UserWarning,
        )
        yield


if __name__ == "__main__":
    main()
