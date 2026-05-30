import tempfile
import unittest
from pathlib import Path

import pandas as pd


class TestAgentReport(unittest.TestCase):
    def test_recommend_action_returns_grade_specific_actions(self):
        from agent_report import recommend_action

        self.assertEqual(recommend_action("Low"), "일반 모니터링 유지")
        self.assertEqual(recommend_action("Medium"), "추가 서류 확인, 상환능력 점검")
        self.assertEqual(recommend_action("High"), "현장 점검, 한도 재검토, 조기 상환계획 확인")

    def test_build_ai_interpretation_uses_natural_language(self):
        from agent_report import build_ai_interpretation

        explanation = build_ai_interpretation(
            company_name="ACME",
            probability=0.91,
            factors=[
                ("Term", 2.1),
                ("ApprovalFY", 1.7),
                ("SBA_Appv", 0.8),
            ],
        )

        self.assertIn("ACME", explanation)
        self.assertIn("91.0%", explanation)
        self.assertIn("대출 기간", explanation)
        self.assertIn("대출 승인 연도", explanation)
        self.assertIn("SBA 보증 승인 금액", explanation)
        self.assertNotIn("Term", explanation)
        self.assertNotIn("수이", explanation)
        self.assertNotIn("수을", explanation)
        self.assertIn("부실위험 상승에 영향을 준 주요 특성은", explanation)

    def test_generate_agent_report_contains_required_sections_and_twenty_high_risk_cases(self):
        from agent_report import generate_agent_report

        ranking = pd.DataFrame(
            [
                {
                    "LoanNr_ChkDgt": index,
                    "Name": f"COMPANY {index}",
                    "default_probability": 0.99 - index / 1000,
                    "risk_grade": "High",
                }
                for index in range(1, 26)
            ]
        )
        shap_cases = pd.DataFrame(
            [
                {
                    "risk_rank": index,
                    "LoanNr_ChkDgt": index,
                    "Name": f"COMPANY {index}",
                    "default_probability": 0.99 - index / 1000,
                    "risk_grade": "High",
                    "risk_factor_1": "Term",
                    "shap_value_1": 2.0,
                    "risk_factor_2": "ApprovalFY",
                    "shap_value_2": 1.0,
                    "risk_factor_3": "SBA_Appv",
                    "shap_value_3": 0.8,
                    "risk_factor_4": "NoEmp",
                    "shap_value_4": 0.5,
                    "risk_factor_5": "RevLineCr_Y",
                    "shap_value_5": 0.3,
                }
                for index in range(1, 21)
            ]
        )
        feature_importance = pd.DataFrame(
            [
                {"feature": "Term", "importance": 3337.0},
                {"feature": "ApprovalFY", "importance": 562.0},
            ]
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "agent_report.md"
            generate_agent_report(ranking, shap_cases, feature_importance, output_path)
            report = output_path.read_text(encoding="utf-8")

        self.assertIn("# AI 기반 기업 대출 부실위험 평가 리포트", report)
        self.assertIn("Accuracy | 0.9538", report)
        self.assertIn("현재 모델의 한계", report)
        self.assertIn("월별 상환 이력", report)
        self.assertIn("현장 점검, 한도 재검토, 조기 상환계획 확인", report)
        self.assertEqual(report.count("### "), 20)


if __name__ == "__main__":
    unittest.main()
