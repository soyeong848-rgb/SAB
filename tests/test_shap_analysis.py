import unittest

import pandas as pd


class TestShapAnalysis(unittest.TestCase):
    def test_stratified_sample_is_reproducible(self):
        from shap_analysis import stratified_sample

        features = pd.DataFrame({"feature": range(100)})
        target = pd.Series([0] * 80 + [1] * 20, name="Default")

        first_x, first_y = stratified_sample(features, target, sample_size=20, random_state=42)
        second_x, second_y = stratified_sample(features, target, sample_size=20, random_state=42)

        self.assertEqual(first_x.index.tolist(), second_x.index.tolist())
        self.assertEqual(first_y.index.tolist(), second_y.index.tolist())

    def test_stratified_sample_preserves_both_target_classes(self):
        from shap_analysis import stratified_sample

        features = pd.DataFrame({"feature": range(100)})
        target = pd.Series([0] * 80 + [1] * 20, name="Default")

        _, sampled_target = stratified_sample(features, target, sample_size=20, random_state=42)

        self.assertEqual(sampled_target.value_counts().to_dict(), {0: 16, 1: 4})

    def test_extract_top_positive_factors_returns_top_five_in_descending_order(self):
        from shap_analysis import extract_top_positive_factors

        factors = extract_top_positive_factors(
            ["a", "b", "c", "d", "e", "f", "g"],
            [-1.0, 0.2, 2.0, 0.7, 1.2, 0.1, 0.9],
            top_k=5,
        )

        self.assertEqual(
            factors,
            [("c", 2.0), ("e", 1.2), ("g", 0.9), ("d", 0.7), ("b", 0.2)],
        )

    def test_validate_no_leakage_rejects_post_default_columns(self):
        from shap_analysis import validate_no_leakage

        with self.assertRaisesRegex(ValueError, "MIS_Status"):
            validate_no_leakage(["Term", "MIS_Status", "SBA_Appv"])

    def test_validate_no_leakage_accepts_model_features(self):
        from shap_analysis import validate_no_leakage

        validate_no_leakage(["Term", "ApprovalFY", "SBA_Appv"])


if __name__ == "__main__":
    unittest.main()
