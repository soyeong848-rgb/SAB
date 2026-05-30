import unittest


class TestSBADefaultAI(unittest.TestCase):
    def test_leakage_and_identifier_columns_are_removed(self):
        from sba_default_ai import build_feature_columns

        columns = [
            "Default",
            "LoanNr_ChkDgt",
            "Name",
            "MIS_Status",
            "ChgOffDate",
            "ChgOffPrinGr",
            "Bank",
            "Term",
            "RevLineCr",
        ]

        self.assertEqual(build_feature_columns(columns), ["Bank", "Term", "RevLineCr"])

    def test_risk_grade_thresholds(self):
        from sba_default_ai import classify_risk

        self.assertEqual(classify_risk(0.19), "Low")
        self.assertEqual(classify_risk(0.20), "Medium")
        self.assertEqual(classify_risk(0.49), "Medium")
        self.assertEqual(classify_risk(0.50), "High")

    def test_explanation_mentions_top_reasons_and_direction(self):
        from sba_default_ai import generate_risk_explanation

        row = {
            "Term": 36,
            "Recession": 1,
            "RealEstate": 0,
            "BankState": "NC",
            "GrAppv": 60000,
        }
        explanation = generate_risk_explanation(
            row,
            probability=0.72,
            grade="High",
            top_features=["Term", "Recession", "RealEstate"],
        )

        self.assertIn("부실 위험이 높습니다", explanation)
        self.assertIn("Term", explanation)
        self.assertIn("Recession", explanation)
        self.assertIn("RealEstate", explanation)

    def test_predict_company_uses_model_probability_and_grade(self):
        from sba_default_ai import DefaultRiskAgent

        class DummyPipeline:
            feature_names = ["Term", "Recession"]

            def predict_proba(self, rows):
                self.rows = rows
                return [[0.35, 0.65]]

        agent = DefaultRiskAgent(DummyPipeline(), top_features=["Term", "Recession"])
        result = agent.predict_company({"Term": 36, "Recession": 1})

        self.assertAlmostEqual(result["default_probability"], 0.65)
        self.assertEqual(result["risk_grade"], "High")
        self.assertIn("explanation", result)

    def test_predict_company_passes_dataframe_to_column_based_pipeline(self):
        from sba_default_ai import DefaultRiskAgent

        class ColumnBasedPipeline:
            def predict_proba(self, rows):
                self.rows = rows
                if not hasattr(rows, "columns"):
                    raise AssertionError("Expected a pandas DataFrame with named columns")
                return [[0.8, 0.2]]

        pipeline = ColumnBasedPipeline()
        agent = DefaultRiskAgent(pipeline, top_features=["Term"])

        result = agent.predict_company({"Term": 240})

        self.assertEqual(list(pipeline.rows.columns), ["Term"])
        self.assertEqual(result["risk_grade"], "Medium")

    def test_predict_company_aligns_to_training_feature_columns(self):
        from sba_default_ai import DefaultRiskAgent

        class ColumnBasedPipeline:
            def predict_proba(self, rows):
                self.rows = rows
                return [[0.7, 0.3]]

        pipeline = ColumnBasedPipeline()
        agent = DefaultRiskAgent(
            pipeline,
            top_features=["ApprovalDate_year"],
            feature_columns=["Term", "ApprovalDate_year"],
        )

        result = agent.predict_company({"Term": 84})

        self.assertEqual(list(pipeline.rows.columns), ["Term", "ApprovalDate_year"])
        self.assertTrue(pipeline.rows["ApprovalDate_year"].isna().iloc[0])
        self.assertEqual(result["risk_grade"], "Medium")

    def test_score_portfolio_returns_ranked_default_probabilities(self):
        import pandas as pd

        from sba_default_ai import DefaultRiskAgent, score_portfolio

        class RankingPipeline:
            def predict_proba(self, rows):
                return [[0.9, 0.1], [0.25, 0.75], [0.6, 0.4]]

        dataframe = pd.DataFrame(
            [
                {"LoanNr_ChkDgt": 1, "Name": "A", "Term": 240},
                {"LoanNr_ChkDgt": 2, "Name": "B", "Term": 36},
                {"LoanNr_ChkDgt": 3, "Name": "C", "Term": 84},
            ]
        )
        agent = DefaultRiskAgent(RankingPipeline(), top_features=["Term"])

        ranked = score_portfolio(dataframe, agent)

        self.assertEqual(ranked.iloc[0]["LoanNr_ChkDgt"], 2)
        self.assertAlmostEqual(ranked.iloc[0]["default_probability"], 0.75)
        self.assertEqual(ranked.iloc[0]["risk_grade"], "High")
        self.assertIn("explanation", ranked.columns)

    def test_score_portfolio_can_limit_ranking_rows(self):
        import pandas as pd

        from sba_default_ai import DefaultRiskAgent, score_portfolio

        class RankingPipeline:
            def predict_proba(self, rows):
                return [[0.9, 0.1], [0.25, 0.75], [0.6, 0.4]]

        dataframe = pd.DataFrame([{"Term": 240}, {"Term": 36}, {"Term": 84}])
        agent = DefaultRiskAgent(RankingPipeline(), top_features=["Term"])

        ranked = score_portfolio(dataframe, agent, top_n=2)

        self.assertEqual(len(ranked), 2)
        self.assertEqual(ranked["default_probability"].tolist(), [0.75, 0.4])

    def test_prepare_target_derives_default_from_mis_status(self):
        import pandas as pd

        from sba_default_ai import prepare_target

        dataframe = pd.DataFrame({"MIS_Status": ["P I F", "CHGOFF", "P I F"]})

        prepared = prepare_target(dataframe)

        self.assertEqual(prepared["Default"].tolist(), [0, 1, 0])

    def test_preprocess_dataset_drops_rows_without_known_target(self):
        import pandas as pd

        from sba_default_ai import preprocess_dataset

        dataframe = pd.DataFrame(
            {
                "MIS_Status": ["P I F", "CHGOFF", None],
                "Term": [84, 60, 12],
            }
        )

        x, y = preprocess_dataset(dataframe)

        self.assertEqual(len(x), 2)
        self.assertEqual(y.tolist(), [0, 1])

    def test_clean_raw_sba_columns_parses_currency_and_dates(self):
        import pandas as pd

        from sba_default_ai import clean_raw_sba_columns

        dataframe = pd.DataFrame(
            {
                "ApprovalDate": ["28-Feb-97"],
                "DisbursementDate": ["31-May-97"],
                "DisbursementGross": ["$60,000.00 "],
                "BalanceGross": ["$0.00 "],
                "GrAppv": ["$60,000.00 "],
                "SBA_Appv": ["$48,000.00 "],
            }
        )

        cleaned = clean_raw_sba_columns(dataframe)

        self.assertEqual(cleaned.loc[0, "DisbursementGross"], 60000.0)
        self.assertEqual(cleaned.loc[0, "GrAppv"], 60000.0)
        self.assertIn("ApprovalDate_year", cleaned.columns)
        self.assertIn("DisbursementDate_month", cleaned.columns)


if __name__ == "__main__":
    unittest.main()
