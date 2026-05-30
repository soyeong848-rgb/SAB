from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from agent_report import build_ai_interpretation, humanize_feature, recommend_action


OUTPUT_DIR = Path("outputs_national")
GRADE_ORDER = ["Low", "Medium", "High"]
GRADE_COLORS = {"Low": "#2f855a", "Medium": "#d69e2e", "High": "#c53030"}
MODEL_METRICS = {
    "Accuracy": 0.9538,
    "Precision": 0.8946,
    "Recall": 0.8352,
    "F1-score": 0.8639,
    "ROC-AUC": 0.9818,
}


def load_dashboard_data(output_dir: str | Path = OUTPUT_DIR) -> dict[str, Any]:
    base_path = Path(output_dir)
    return {
        "full_predictions": pd.read_csv(base_path / "full_predictions.csv", encoding="utf-8-sig"),
        "portfolio_summary": pd.read_csv(base_path / "portfolio_summary.csv", encoding="utf-8-sig"),
        "risk_ranking": pd.read_csv(base_path / "risk_ranking.csv", encoding="utf-8-sig"),
        "shap_top_cases": pd.read_csv(base_path / "shap_top_cases.csv", encoding="utf-8-sig"),
        "feature_importance": pd.read_csv(base_path / "feature_importance.csv", encoding="utf-8-sig"),
        "agent_report": (base_path / "agent_report.md").read_text(encoding="utf-8"),
        "monitor_report": (base_path / "monitor_report.md").read_text(encoding="utf-8"),
    }


def calculate_risk_distribution(predictions: pd.DataFrame) -> pd.DataFrame:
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


def search_loan(predictions: pd.DataFrame, query: str) -> dict[str, Any] | None:
    normalized = str(query).strip()
    if not normalized:
        return None

    loan_ids = predictions["LoanNr_ChkDgt"].astype(str)
    id_matches = predictions[loan_ids == normalized]
    if not id_matches.empty:
        return id_matches.iloc[0].to_dict()

    names = predictions["Name"].astype(str).str.strip().str.casefold()
    name_matches = predictions[names == normalized.casefold()]
    if not name_matches.empty:
        return name_matches.iloc[0].to_dict()

    return None


def get_local_shap_factors(shap_cases: pd.DataFrame, loan_id: Any) -> list[tuple[str, float]]:
    matches = shap_cases[shap_cases["LoanNr_ChkDgt"].astype(str) == str(loan_id)]
    if matches.empty:
        return []

    row = matches.iloc[0]
    factors = []
    for index in range(1, 6):
        feature = row.get(f"risk_factor_{index}")
        value = row.get(f"shap_value_{index}")
        if pd.notna(feature) and str(feature).strip() and pd.notna(value):
            factors.append((str(feature), float(value)))
    return factors


def render_dashboard() -> None:
    import streamlit as st

    st.set_page_config(
        page_title="SBA AI Credit Risk Monitor",
        page_icon="",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _apply_styles(st)

    @st.cache_data(show_spinner=False)
    def cached_load_dashboard_data() -> dict[str, Any]:
        return load_dashboard_data()

    data = cached_load_dashboard_data()
    full_predictions = data["full_predictions"]
    distribution = calculate_risk_distribution(full_predictions)

    st.title("SBA AI Credit Risk Monitor")
    st.caption("SBA National 기반 기업 대출 부실위험 평가 및 모니터링 대시보드")

    st.sidebar.header("Dashboard")
    st.sidebar.info(
        "정적 대출 데이터 기반 MVP입니다. "
        "실시간 뉴스, 월별 상환 이력, 매출, 현금흐름은 아직 반영하지 않습니다."
    )
    st.sidebar.markdown("**Data scope**")
    st.sidebar.write(f"전체 예측: {len(full_predictions):,}건")
    st.sidebar.write(f"알림 랭킹: {len(data['risk_ranking']):,}건")
    st.sidebar.write(f"Local SHAP: {len(data['shap_top_cases']):,}건")

    overview_tab, distribution_tab, ranking_tab, search_tab, reports_tab = st.tabs(
        [
            "Overview",
            "Portfolio Risk Distribution",
            "High Risk Ranking",
            "Loan Search",
            "Reports",
        ]
    )

    with overview_tab:
        _render_overview(st, distribution, len(full_predictions), data["feature_importance"])

    with distribution_tab:
        _render_distribution(st, distribution)

    with ranking_tab:
        _render_ranking(st, data["risk_ranking"])

    with search_tab:
        _render_search(st, full_predictions, data["shap_top_cases"])

    with reports_tab:
        _render_reports(st, data["agent_report"], data["monitor_report"])


def _render_overview(st, distribution: pd.DataFrame, total_rows: int, feature_importance: pd.DataFrame) -> None:
    st.subheader("Portfolio Overview")
    metric_columns = st.columns(4)
    metric_columns[0].metric("전체 포트폴리오", f"{total_rows:,}건")
    for index, grade in enumerate(GRADE_ORDER, start=1):
        row = distribution[distribution["risk_grade"] == grade].iloc[0]
        metric_columns[index].metric(
            f"{grade} Risk",
            f"{int(row['count']):,}건",
            f"{float(row['ratio']):.2%}",
        )

    st.subheader("Model Performance")
    performance_columns = st.columns(5)
    for column, (metric, value) in zip(performance_columns, MODEL_METRICS.items()):
        column.metric(metric, f"{value:.4f}")

    st.subheader("Top Feature Importance")
    importance = feature_importance.head(10).copy().set_index("feature")
    st.bar_chart(importance["importance"], color="#315a7d", horizontal=True)


def _render_distribution(st, distribution: pd.DataFrame) -> None:
    st.subheader("Portfolio Risk Distribution")
    display = distribution.copy()
    display["count"] = display["count"].map(lambda value: f"{int(value):,}")
    display["ratio"] = display["ratio"].map(lambda value: f"{float(value):.2%}")
    display = display.rename(
        columns={"risk_grade": "위험등급", "count": "건수", "ratio": "비율"}
    )
    st.dataframe(display, hide_index=True, width="stretch")

    chart_data = distribution.set_index("risk_grade")["count"]
    st.bar_chart(chart_data, color="#426b8f")
    st.caption("전체 학습 가능 데이터 897,167건에 저장된 National LightGBM 모델을 적용한 분포입니다.")


def _render_ranking(st, ranking: pd.DataFrame) -> None:
    st.subheader("High Risk Ranking")
    st.caption("리스크 담당자가 우선 확인할 상위 위험 대출 1,000건입니다.")
    ranking_table = ranking[
        ["Name", "LoanNr_ChkDgt", "default_probability", "risk_grade"]
    ].copy()
    ranking_table = ranking_table.sort_values("default_probability", ascending=False)
    ranking_table["default_probability"] = ranking_table["default_probability"].map(
        lambda value: f"{float(value):.2%}"
    )
    ranking_table = ranking_table.rename(
        columns={
            "Name": "기업명",
            "LoanNr_ChkDgt": "대출 ID",
            "default_probability": "부실확률",
            "risk_grade": "위험등급",
        }
    )
    st.dataframe(ranking_table, hide_index=True, width="stretch", height=620)


def _render_search(st, predictions: pd.DataFrame, shap_cases: pd.DataFrame) -> None:
    st.subheader("Loan Search / Chatbot View")
    st.caption("대출 ID 또는 기업명을 입력하면 모델 결과와 권고 액션을 조회합니다.")
    query = st.text_input("Loan ID 또는 기업명", placeholder="예: 8924731010")

    if not query:
        st.info("조회할 대출 ID 또는 기업명을 입력해주세요.")
        return

    loan = search_loan(predictions, query)
    if loan is None:
        st.warning("조회 결과가 없습니다. 대출 ID 또는 기업명을 다시 확인해주세요.")
        return

    probability = float(loan["default_probability"])
    risk_grade = str(loan["risk_grade"])
    company_name = str(loan["Name"])
    loan_id = loan["LoanNr_ChkDgt"]
    factors = get_local_shap_factors(shap_cases, loan_id)

    header_columns = st.columns(4)
    header_columns[0].metric("기업명", company_name)
    header_columns[1].metric("대출 ID", str(loan_id))
    header_columns[2].metric("부실확률", f"{probability:.2%}")
    header_columns[3].metric("위험등급", risk_grade)

    st.markdown("#### 주요 위험요인")
    if factors:
        factor_table = pd.DataFrame(
            [
                {
                    "순위": index,
                    "위험요인": humanize_feature(feature),
                    "원본 변수": feature,
                    "SHAP 영향도": f"{shap_value:.4f}",
                }
                for index, (feature, shap_value) in enumerate(factors, start=1)
            ]
        )
        st.dataframe(factor_table, hide_index=True, width="stretch")
        explanation = build_ai_interpretation(company_name, probability, factors)
    else:
        st.info("개별 SHAP 상세 설명은 High Risk 상위 20건에 제공됨")
        explanation = (
            f"{company_name}의 예상 부실확률은 {probability:.1%}이며 위험등급은 {risk_grade}입니다. "
            "현재 데모에서는 High Risk 상위 20건에 대해서만 개별 SHAP 상세 설명을 제공합니다."
        )

    st.markdown("#### AI 해석")
    st.write(explanation)
    st.markdown("#### 권고 액션")
    st.warning(recommend_action(risk_grade))


def _render_reports(st, agent_report: str, monitor_report: str) -> None:
    st.subheader("Reports")
    report_choice = st.radio(
        "리포트 선택",
        ["AI 신용평가 리포트", "Credit Monitoring Agent 리포트"],
        horizontal=True,
    )
    if report_choice == "AI 신용평가 리포트":
        st.markdown(agent_report)
    else:
        st.markdown(monitor_report)


def _apply_styles(st) -> None:
    st.markdown(
        """
        <style>
        .block-container {padding-top: 1.6rem; padding-bottom: 2rem;}
        [data-testid="stMetric"] {
            border: 1px solid #d7dee7;
            border-radius: 6px;
            padding: 0.8rem 0.9rem;
            background: #ffffff;
        }
        [data-testid="stSidebar"] {background: #f5f7fa;}
        h1, h2, h3 {letter-spacing: 0;}
        </style>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    render_dashboard()
