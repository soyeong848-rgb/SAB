import tempfile
import unittest
from pathlib import Path

import pandas as pd


class TestCreditMonitorAgent(unittest.TestCase):
    def test_monitoring_policy_supports_all_risk_levels(self):
        from credit_monitor_agent import get_monitoring_policy

        self.assertEqual(
            get_monitoring_policy("High"),
            ["즉시 점검", "현장 실사 검토", "한도 재검토"],
        )
        self.assertEqual(
            get_monitoring_policy("Medium"),
            ["추가 재무자료 요청", "월간 모니터링"],
        )
        self.assertEqual(get_monitoring_policy("Low"), ["정기 모니터링 유지"])

    def test_build_alert_contains_required_fields(self):
        from credit_monitor_agent import build_alert

        alert = build_alert(
            {
                "LoanNr_ChkDgt": 1001,
                "Name": "ACME COMPANY",
                "default_probability": 0.974,
                "risk_grade": "High",
            }
        )

        self.assertIn("[ALERT]", alert)
        self.assertIn("Loan ID: 1001", alert)
        self.assertIn("Risk Level: High", alert)
        self.assertIn("Default Probability: 97.4%", alert)
        self.assertIn("High Risk 등급으로 분류됨", alert)
        self.assertIn("즉시 점검", alert)
        self.assertIn("현장 실사 검토", alert)
        self.assertIn("한도 재검토", alert)

    def test_generate_monitor_report_labels_list_counts_as_input_file_scope(self):
        from credit_monitor_agent import generate_monitor_report

        ranking = pd.DataFrame(
            [
                {
                    "LoanNr_ChkDgt": 1001,
                    "Name": "ACME COMPANY",
                    "default_probability": 0.974,
                    "risk_grade": "High",
                },
                {
                    "LoanNr_ChkDgt": 1002,
                    "Name": "BETA STORE",
                    "default_probability": 0.62,
                    "risk_grade": "High",
                },
            ]
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "monitor_report.md"
            generate_monitor_report(ranking, output_path, top_n=2)
            report = output_path.read_text(encoding="utf-8")

        self.assertIn("상위 위험 대출 1,000건 알림 대상 리스트", report)
        self.assertIn("현재 리포트 입력 파일 기준", report)
        self.assertIn("High Risk | 2건", report)
        self.assertIn("전체 포트폴리오 기준 위험등급 분포 | 미산출", report)
        self.assertIn("전체 예측 결과 파일 필요", report)
        self.assertIn("전체 포트폴리오 분포가 아닙니다", report)

    def test_generate_monitor_report_focuses_alerts_on_high_risk_cases(self):
        from credit_monitor_agent import generate_monitor_report

        ranking = pd.DataFrame(
            [
                {
                    "LoanNr_ChkDgt": 1001,
                    "Name": "ACME COMPANY",
                    "default_probability": 0.974,
                    "risk_grade": "High",
                },
                {
                    "LoanNr_ChkDgt": 1002,
                    "Name": "BETA STORE",
                    "default_probability": 0.35,
                    "risk_grade": "Medium",
                },
            ]
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "monitor_report.md"
            generate_monitor_report(ranking, output_path, top_n=10)
            report = output_path.read_text(encoding="utf-8")

        self.assertIn("Loan ID: 1001", report)
        self.assertNotIn("Loan ID: 1002", report)


if __name__ == "__main__":
    unittest.main()
