from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


OUTPUT_DIR = Path("outputs_national")
DEFAULT_RANKING_PATH = OUTPUT_DIR / "risk_ranking.csv"
DEFAULT_REPORT_PATH = OUTPUT_DIR / "monitor_report.md"

MONITORING_POLICIES = {
    "High": ["즉시 점검", "현장 실사 검토", "한도 재검토"],
    "Medium": ["추가 재무자료 요청", "월간 모니터링"],
    "Low": ["정기 모니터링 유지"],
}


def get_monitoring_policy(risk_grade: str) -> list[str]:
    try:
        return list(MONITORING_POLICIES[risk_grade])
    except KeyError as exc:
        raise ValueError(f"Unsupported risk grade: {risk_grade}") from exc


def build_alert(loan: dict[str, Any]) -> str:
    loan_id = loan["LoanNr_ChkDgt"]
    company_name = loan.get("Name", "")
    probability = float(loan["default_probability"])
    risk_grade = str(loan["risk_grade"])
    actions = get_monitoring_policy(risk_grade)

    return "\n".join(
        [
            "[ALERT]",
            f"Loan ID: {loan_id}",
            f"Company: {company_name}",
            "",
            f"Risk Level: {risk_grade}",
            "",
            f"Default Probability: {probability:.1%}",
            "",
            "Reason:",
            f"{risk_grade} Risk 등급으로 분류됨",
            "",
            "Recommended Action:",
            ", ".join(actions),
        ]
    )


def generate_monitor_report(
    ranking: pd.DataFrame,
    output_path: str | Path = DEFAULT_REPORT_PATH,
    top_n: int = 20,
) -> Path:
    required_columns = {"LoanNr_ChkDgt", "Name", "default_probability", "risk_grade"}
    missing_columns = sorted(required_columns - set(ranking.columns))
    if missing_columns:
        raise ValueError(f"risk_ranking.csv is missing columns: {', '.join(missing_columns)}")

    counts = ranking["risk_grade"].value_counts().to_dict()
    high_risk_loans = ranking[ranking["risk_grade"] == "High"].sort_values(
        "default_probability",
        ascending=False,
    )
    top_high_risk_loans = high_risk_loans.head(top_n)

    lines = [
        "# Credit Monitoring Agent MVP 리포트",
        "",
        "## 리포트 범위",
        "",
        "이 리포트는 전체 포트폴리오 분포 보고서가 아닙니다. "
        "현재 입력 파일 `risk_ranking.csv`는 **상위 위험 대출 1,000건 알림 대상 리스트**이며, "
        "아래 집계와 알림은 이 입력 파일에 포함된 대출만을 기준으로 생성했습니다.",
        "",
        "## 위험등급별 건수",
        "",
        "**현재 리포트 입력 파일 기준**",
        "",
        "| 위험등급 | 건수 |",
        "| --- | ---: |",
        f"| High Risk | {int(counts.get('High', 0))}건 |",
        f"| Medium Risk | {int(counts.get('Medium', 0))}건 |",
        f"| Low Risk | {int(counts.get('Low', 0))}건 |",
        "",
        "| 구분 | 상태 |",
        "| --- | --- |",
        "| 전체 포트폴리오 기준 위험등급 분포 | 미산출 |",
        "| 산출을 위해 필요한 데이터 | 전체 예측 결과 파일 필요 |",
        "",
        "## 위험등급별 모니터링 정책",
        "",
        "| 위험등급 | 모니터링 정책 |",
        "| --- | --- |",
        "| High Risk | 즉시 점검, 현장 실사 검토, 한도 재검토 |",
        "| Medium Risk | 추가 재무자료 요청, 월간 모니터링 |",
        "| Low Risk | 정기 모니터링 유지 |",
        "",
        "## 상위 위험 대출",
        "",
        "현재 보고서는 High Risk 알림 중심으로 생성했습니다.",
        "",
        "| 순위 | 대출 ID | 기업명 | 부실확률 | 위험등급 | 권고 액션 |",
        "| ---: | --- | --- | ---: | --- | --- |",
    ]

    for rank, row in enumerate(top_high_risk_loans.itertuples(index=False), start=1):
        actions = ", ".join(get_monitoring_policy(str(row.risk_grade)))
        lines.append(
            f"| {rank} | `{row.LoanNr_ChkDgt}` | {row.Name} | "
            f"{float(row.default_probability):.2%} | {row.risk_grade} | {actions} |"
        )

    lines.extend(
        [
            "",
            "## High Risk 개별 알림",
            "",
        ]
    )

    for row in top_high_risk_loans.itertuples(index=False):
        lines.extend(["```text", build_alert(row._asdict()), "```", ""])

    lines.extend(
        [
            "## 현재 한계",
            "",
            "- 현재 `risk_ranking.csv`는 상위 위험 대출 1,000건만 포함합니다.",
            "- 따라서 이 리포트의 등급별 건수는 전체 포트폴리오 분포가 아닙니다.",
            "- 전체 위험등급 분포를 보려면 전체 테스트셋 또는 전체 데이터셋에 대한 예측 결과 파일이 필요합니다.",
            "- 현재 데이터는 정적 대출 정보이므로 실시간 뉴스, 월별 상환 이력, 매출, 현금흐름 변화를 감지하지 않습니다.",
            "",
        ]
    )

    report_path = Path(output_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


def main() -> None:
    ranking = pd.read_csv(DEFAULT_RANKING_PATH, encoding="utf-8-sig")
    report_path = generate_monitor_report(ranking, DEFAULT_REPORT_PATH, top_n=20)
    counts = ranking["risk_grade"].value_counts().to_dict()

    print("=== Credit Monitoring Agent MVP ===")
    print(f"input_scope: top-risk alert list ({len(ranking)} rows)")
    print(f"report_path: {report_path}")
    print(f"high_risk: {int(counts.get('High', 0))}")
    print(f"medium_risk: {int(counts.get('Medium', 0))}")
    print(f"low_risk: {int(counts.get('Low', 0))}")
    print("portfolio_distribution: not calculated (full prediction file required)")


if __name__ == "__main__":
    main()
