import tempfile
import unittest
from pathlib import Path

import pandas as pd


def write_dashboard_fixture(base_path: Path) -> None:
    pd.DataFrame(
        [
            {"LoanNr_ChkDgt": 1001, "Name": "ACME COMPANY", "default_probability": 0.91, "risk_grade": "High"},
            {"LoanNr_ChkDgt": 1002, "Name": "BETA STORE", "default_probability": 0.35, "risk_grade": "Medium"},
            {"LoanNr_ChkDgt": 1003, "Name": "CALM SHOP", "default_probability": 0.10, "risk_grade": "Low"},
        ]
    ).to_csv(base_path / "full_predictions.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(
        [
            {"risk_grade": "Low", "count": 1, "ratio": 1 / 3},
            {"risk_grade": "Medium", "count": 1, "ratio": 1 / 3},
            {"risk_grade": "High", "count": 1, "ratio": 1 / 3},
        ]
    ).to_csv(base_path / "portfolio_summary.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(
        [
            {"LoanNr_ChkDgt": 1001, "Name": "ACME COMPANY", "default_probability": 0.91, "risk_grade": "High"},
            {"LoanNr_ChkDgt": 1002, "Name": "BETA STORE", "default_probability": 0.35, "risk_grade": "Medium"},
        ]
    ).to_csv(base_path / "risk_ranking.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(
        [
            {
                "LoanNr_ChkDgt": 1001,
                "Name": "ACME COMPANY",
                "default_probability": 0.91,
                "risk_grade": "High",
                "risk_factor_1": "Term",
                "shap_value_1": 2.1,
                "risk_factor_2": "ApprovalFY",
                "shap_value_2": 1.7,
                "risk_factor_3": "SBA_Appv",
                "shap_value_3": 0.8,
                "risk_factor_4": "NoEmp",
                "shap_value_4": 0.5,
                "risk_factor_5": "RevLineCr_Y",
                "shap_value_5": 0.3,
            }
        ]
    ).to_csv(base_path / "shap_top_cases.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame([{"feature": "Term", "importance": 3337.0}]).to_csv(
        base_path / "feature_importance.csv",
        index=False,
        encoding="utf-8-sig",
    )
    (base_path / "agent_report.md").write_text("# Agent Report", encoding="utf-8")
    (base_path / "monitor_report.md").write_text("# Monitor Report", encoding="utf-8")


class TestDashboardHelpers(unittest.TestCase):
    def test_load_dashboard_data_reads_required_files(self):
        from app import load_dashboard_data

        with tempfile.TemporaryDirectory() as temp_dir:
            base_path = Path(temp_dir)
            write_dashboard_fixture(base_path)

            data = load_dashboard_data(base_path)

        self.assertEqual(len(data["full_predictions"]), 3)
        self.assertEqual(len(data["portfolio_summary"]), 3)
        self.assertEqual(data["agent_report"], "# Agent Report")
        self.assertEqual(data["monitor_report"], "# Monitor Report")

    def test_calculate_risk_distribution_orders_low_medium_high(self):
        from app import calculate_risk_distribution

        predictions = pd.DataFrame({"risk_grade": ["High", "Low", "Low", "Medium"]})

        distribution = calculate_risk_distribution(predictions)

        self.assertEqual(distribution["risk_grade"].tolist(), ["Low", "Medium", "High"])
        self.assertEqual(distribution["count"].tolist(), [2, 1, 1])
        self.assertEqual(distribution["ratio"].tolist(), [0.5, 0.25, 0.25])

    def test_search_loan_supports_id_and_case_insensitive_company_name(self):
        from app import search_loan

        predictions = pd.DataFrame(
            [
                {"LoanNr_ChkDgt": 1001, "Name": "ACME COMPANY", "default_probability": 0.91, "risk_grade": "High"},
            ]
        )

        by_id = search_loan(predictions, "1001")
        by_name = search_loan(predictions, "acme company")

        self.assertEqual(by_id["Name"], "ACME COMPANY")
        self.assertEqual(by_name["LoanNr_ChkDgt"], 1001)

    def test_get_local_shap_factors_returns_top_five_for_matching_loan(self):
        from app import get_local_shap_factors

        shap_cases = pd.DataFrame(
            [
                {
                    "LoanNr_ChkDgt": 1001,
                    "risk_factor_1": "Term",
                    "shap_value_1": 2.1,
                    "risk_factor_2": "ApprovalFY",
                    "shap_value_2": 1.7,
                    "risk_factor_3": "SBA_Appv",
                    "shap_value_3": 0.8,
                    "risk_factor_4": "NoEmp",
                    "shap_value_4": 0.5,
                    "risk_factor_5": "RevLineCr_Y",
                    "shap_value_5": 0.3,
                }
            ]
        )

        factors = get_local_shap_factors(shap_cases, 1001)

        self.assertEqual(len(factors), 5)
        self.assertEqual(factors[0], ("Term", 2.1))


if __name__ == "__main__":
    unittest.main()
