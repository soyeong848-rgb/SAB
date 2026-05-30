from __future__ import annotations

from pathlib import Path
from typing import Sequence

import pandas as pd


MODEL_METRICS = {
    "Accuracy": 0.9538,
    "Precision": 0.8946,
    "Recall": 0.8352,
    "F1-score": 0.8639,
    "ROC-AUC": 0.9818,
}

RISK_ACTIONS = {
    "Low": "일반 모니터링 유지",
    "Medium": "추가 서류 확인, 상환능력 점검",
    "High": "현장 점검, 한도 재검토, 조기 상환계획 확인",
}

FEATURE_LABELS = {
    "Term": "대출 기간",
    "ApprovalFY": "대출 승인 연도",
    "ApprovalDate_year": "대출 승인 시점",
    "SBA_Appv": "SBA 보증 승인 금액",
    "GrAppv": "총 승인 대출 금액",
    "DisbursementGross": "실제 대출 지급 금액",
    "DisbursementDate_year": "대출 지급 시점",
    "NoEmp": "기업 직원 수",
    "CreateJob": "신규 고용 규모",
    "RetainedJob": "유지 고용 규모",
    "FranchiseCode": "프랜차이즈 관련 특성",
    "NAICS": "업종 특성",
    "Zip": "지역 특성",
    "RevLineCr_Y": "회전한도 대출 이용 여부",
    "Bank_infrequent_sklearn": "은행 관련 희소 범주 특성",
}


def recommend_action(risk_grade: str) -> str:
    try:
        return RISK_ACTIONS[risk_grade]
    except KeyError as exc:
        raise ValueError(f"Unsupported risk grade: {risk_grade}") from exc


def humanize_feature(feature_name: str) -> str:
    if feature_name in FEATURE_LABELS:
        return FEATURE_LABELS[feature_name]

    if feature_name.startswith("BankState_"):
        return f"은행 소재 지역({feature_name.removeprefix('BankState_')})"
    if feature_name.startswith("Bank_"):
        return f"거래 은행 특성({feature_name.removeprefix('Bank_')})"
    if feature_name.startswith("RevLineCr_"):
        return f"회전한도 대출 유형({feature_name.removeprefix('RevLineCr_')})"

    return feature_name.replace("_", " ")


def build_ai_interpretation(
    company_name: str,
    probability: float,
    factors: Sequence[tuple[str, float]],
) -> str:
    descriptions = [humanize_feature(feature) for feature, _ in factors]
    if descriptions:
        reason_text = ", ".join(descriptions[:-1])
        if len(descriptions) > 1:
            reason_text = f"{reason_text}, 그리고 {descriptions[-1]}"
        else:
            reason_text = descriptions[0]
    else:
        reason_text = "복수의 대출 및 기업 특성"

    return (
        f"{company_name}의 예상 부실확률은 {probability:.1%}입니다. "
        f"AI 모델이 확인한 부실위험 상승에 영향을 준 주요 특성은 {reason_text}입니다. "
        "이 결과는 자동 거절 판단이 아니라 담당자의 우선 검토를 지원하기 위한 참고 정보입니다."
    )


def generate_agent_report(
    ranking: pd.DataFrame,
    shap_cases: pd.DataFrame,
    feature_importance: pd.DataFrame,
    output_path: str | Path,
) -> Path:
    high_risk_ranking = ranking[ranking["risk_grade"] == "High"].head(20)
    cases = shap_cases[shap_cases["risk_grade"] == "High"].head(20).copy()
    _validate_inputs(high_risk_ranking, cases)

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "# AI 기반 기업 대출 부실위험 평가 리포트",
        "",
        "## 리포트 목적",
        "",
        "본 리포트는 SBA National 기반 LightGBM 모델과 SHAP 설명값을 활용해 부실위험이 높은 기업 대출을 우선적으로 검토하기 위한 자료입니다. "
        "AI 결과는 심사역의 판단을 대체하지 않으며, 추가 확인이 필요한 대출을 빠르게 선별하는 보조 지표로 사용합니다.",
        "",
        "## 모델 성능 요약",
        "",
        "| 지표 | 값 |",
        "| --- | ---: |",
    ]

    for metric, value in MODEL_METRICS.items():
        lines.append(f"| {metric} | {value:.4f} |")

    lines.extend(
        [
            "",
            "## 전체 주요 영향 변수",
            "",
            "전체 Feature Importance 기준으로 모델 판단에 크게 기여한 변수는 다음과 같습니다.",
            "",
            "| 순위 | 변수 | 해석 | 중요도 |",
            "| ---: | --- | --- | ---: |",
        ]
    )

    for rank, row in enumerate(feature_importance.head(10).itertuples(index=False), start=1):
        lines.append(
            f"| {rank} | `{row.feature}` | {humanize_feature(str(row.feature))} | {float(row.importance):.4f} |"
        )

    lines.extend(
        [
            "",
            "## High Risk 상위 20건",
            "",
            "아래 대출은 모델이 산출한 부실확률이 높은 순서대로 정렬했습니다. "
            "각 위험요인은 해당 대출의 부실위험을 높이는 방향으로 작용한 양의 SHAP 값 Top 5입니다.",
            "",
        ]
    )

    for row in cases.itertuples(index=False):
        factors = _extract_factors(row)
        lines.extend(_render_case(row, factors))

    lines.extend(
        [
            "## 위험등급별 권고 액션",
            "",
            "| 위험등급 | 권고 액션 |",
            "| --- | --- |",
            "| Low | 일반 모니터링 유지 |",
            "| Medium | 추가 서류 확인, 상환능력 점검 |",
            "| High | 현장 점검, 한도 재검토, 조기 상환계획 확인 |",
            "",
            "## 현재 모델의 한계",
            "",
            "현재 모델은 정적 대출 데이터 기반 부실위험 랭킹 MVP입니다. "
            "따라서 특정 시점의 대출 및 기업 특성에 기반해 우선 검토 대상을 제시하지만, 기업 상태가 시간에 따라 악화되는 과정을 직접 감지하지는 못합니다.",
            "",
            "실제 신용 감시 에이전트로 확장하려면 월별 상환 이력, 매출, 현금흐름, 뉴스 및 상거래 데이터가 필요합니다. "
            "향후에는 이러한 시계열 신호를 결합해 위험점수 급등, 연체 징후, 현금흐름 악화를 탐지하고 담당자에게 조기 알림을 제공해야 합니다.",
            "",
            "## 해석 시 유의사항",
            "",
            "SHAP 값은 모델 예측에 대한 설명값입니다. 개별 기업의 실제 부실 원인을 확정하거나 대출 거절을 자동화하는 근거로 단독 사용해서는 안 됩니다.",
            "",
        ]
    )

    output.write_text("\n".join(lines), encoding="utf-8")
    return output


def _extract_factors(row) -> list[tuple[str, float]]:
    factors = []
    for index in range(1, 6):
        feature = getattr(row, f"risk_factor_{index}")
        value = getattr(row, f"shap_value_{index}")
        if pd.notna(feature) and str(feature).strip() and pd.notna(value):
            factors.append((str(feature), float(value)))
    return factors


def _render_case(row, factors: Sequence[tuple[str, float]]) -> list[str]:
    probability = float(row.default_probability)
    risk_grade = str(row.risk_grade)
    company_name = str(row.Name)
    action = recommend_action(risk_grade)
    explanation = build_ai_interpretation(company_name, probability, factors)

    lines = [
        f"### {int(row.risk_rank)}. {company_name}",
        "",
        f"- **대출 ID:** `{row.LoanNr_ChkDgt}`",
        f"- **예상 부실확률:** {probability:.2%}",
        f"- **위험등급:** {risk_grade}",
        "- **주요 위험요인 Top 5:**",
    ]

    for index, (feature, shap_value) in enumerate(factors, start=1):
        lines.append(
            f"  {index}. {humanize_feature(feature)} (`{feature}`, SHAP 영향도 {shap_value:.4f})"
        )

    lines.extend(
        [
            f"- **AI 해석:** {explanation}",
            f"- **담당자 권고 액션:** {action}",
            "",
        ]
    )
    return lines


def _validate_inputs(ranking: pd.DataFrame, shap_cases: pd.DataFrame) -> None:
    if len(ranking) < 20:
        raise ValueError("risk_ranking.csv must contain at least 20 High Risk cases.")
    if len(shap_cases) < 20:
        raise ValueError("shap_top_cases.csv must contain at least 20 High Risk cases.")

    ranked_ids = ranking["LoanNr_ChkDgt"].head(20).astype(str).tolist()
    shap_ids = shap_cases["LoanNr_ChkDgt"].head(20).astype(str).tolist()
    if ranked_ids != shap_ids:
        raise ValueError("SHAP cases do not match the top 20 High Risk ranking rows.")
