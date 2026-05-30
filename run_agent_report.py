from pathlib import Path

import pandas as pd

from agent_report import generate_agent_report


OUTPUT_DIR = Path("outputs_national")


def main() -> None:
    ranking = pd.read_csv(OUTPUT_DIR / "risk_ranking.csv", encoding="utf-8-sig")
    shap_cases = pd.read_csv(OUTPUT_DIR / "shap_top_cases.csv", encoding="utf-8-sig")
    feature_importance = pd.read_csv(OUTPUT_DIR / "feature_importance.csv", encoding="utf-8-sig")

    output_path = generate_agent_report(
        ranking=ranking,
        shap_cases=shap_cases,
        feature_importance=feature_importance,
        output_path=OUTPUT_DIR / "agent_report.md",
    )

    print("=== AI Credit Assessment Report ===")
    print(f"report_path: {output_path}")
    print(f"high_risk_cases: {len(shap_cases[shap_cases['risk_grade'] == 'High'].head(20))}")


if __name__ == "__main__":
    main()
