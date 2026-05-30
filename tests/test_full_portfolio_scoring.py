import tempfile
import unittest
from pathlib import Path

import pandas as pd


class DummyPipeline:
    def predict_proba(self, rows):
        return [[0.9, 0.1], [0.6, 0.4], [0.2, 0.8]]


class TestFullPortfolioScoring(unittest.TestCase):
    def test_score_full_portfolio_adds_required_columns_and_risk_grades(self):
        from full_portfolio_scoring import score_full_portfolio

        source = pd.DataFrame(
            [
                {"LoanNr_ChkDgt": 1001, "Name": "LOW COMPANY", "Term": 240},
                {"LoanNr_ChkDgt": 1002, "Name": "MEDIUM COMPANY", "Term": 84},
                {"LoanNr_ChkDgt": 1003, "Name": "HIGH COMPANY", "Term": 36},
            ]
        )

        scored = score_full_portfolio(source, source[["Term"]], DummyPipeline())

        self.assertEqual(
            scored.columns.tolist(),
            ["LoanNr_ChkDgt", "Name", "default_probability", "risk_grade"],
        )
        self.assertEqual(scored["risk_grade"].tolist(), ["Low", "Medium", "High"])

    def test_summarize_portfolio_returns_counts_and_ratios(self):
        from full_portfolio_scoring import summarize_portfolio

        predictions = pd.DataFrame({"risk_grade": ["Low", "Low", "Medium", "High"]})

        summary = summarize_portfolio(predictions)

        self.assertEqual(summary["risk_grade"].tolist(), ["Low", "Medium", "High"])
        self.assertEqual(summary["count"].tolist(), [2, 1, 1])
        self.assertEqual(summary["ratio"].tolist(), [0.5, 0.25, 0.25])

    def test_write_portfolio_summary_markdown_contains_scope_and_distribution(self):
        from full_portfolio_scoring import write_portfolio_summary_markdown

        summary = pd.DataFrame(
            {
                "risk_grade": ["Low", "Medium", "High"],
                "count": [2, 1, 1],
                "ratio": [0.5, 0.25, 0.25],
            }
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "portfolio_summary.md"
            write_portfolio_summary_markdown(summary, output_path, total_rows=4)
            report = output_path.read_text(encoding="utf-8")

        self.assertIn("전체 학습 가능 데이터 기준", report)
        self.assertIn("| Low | 2건 | 50.00% |", report)
        self.assertIn("| High | 1건 | 25.00% |", report)

    def test_update_monitor_report_replaces_unavailable_distribution_notice(self):
        from full_portfolio_scoring import update_monitor_report

        original = "\n".join(
            [
                "| 전체 포트폴리오 기준 위험등급 분포 | 미산출 |",
                "| 산출을 위해 필요한 데이터 | 전체 예측 결과 파일 필요 |",
                "- 전체 위험등급 분포를 보려면 전체 테스트셋 또는 전체 데이터셋에 대한 예측 결과 파일이 필요합니다.",
            ]
        )
        summary = pd.DataFrame(
            {
                "risk_grade": ["Low", "Medium", "High"],
                "count": [2, 1, 1],
                "ratio": [0.5, 0.25, 0.25],
            }
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            report_path = Path(temp_dir) / "monitor_report.md"
            report_path.write_text(original, encoding="utf-8")
            update_monitor_report(report_path, summary, total_rows=4)
            updated = report_path.read_text(encoding="utf-8")

        self.assertIn("별도 산출 완료", updated)
        self.assertIn("`full_predictions.csv`", updated)
        self.assertIn("`portfolio_summary.csv`", updated)
        self.assertIn("전체 포트폴리오 기준 분포", updated)
        self.assertIn("별도 생성한 `full_predictions.csv`에서 확인할 수 있습니다", updated)
        self.assertNotIn("예측 결과 파일이 필요합니다", updated)


if __name__ == "__main__":
    unittest.main()
