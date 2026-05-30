import unittest

import pandas as pd


def build_demo():
    from chatbot_demo import ChatbotDemo

    ranking = pd.DataFrame(
        [
            {
                "LoanNr_ChkDgt": 1001,
                "Name": "ACME COMPANY",
                "default_probability": 0.91,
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
    shap_cases = pd.DataFrame(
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
    )
    return ChatbotDemo(ranking=ranking, shap_cases=shap_cases)


class TestChatbotDemo(unittest.TestCase):
    def test_find_loan_supports_loan_id(self):
        demo = build_demo()

        result = demo.find_loan("1001")

        self.assertEqual(result["Name"], "ACME COMPANY")

    def test_find_loan_supports_case_insensitive_company_name(self):
        demo = build_demo()

        result = demo.find_loan("acme company")

        self.assertEqual(result["LoanNr_ChkDgt"], 1001)

    def test_answer_contains_required_credit_assessment_fields(self):
        demo = build_demo()

        answer = demo.answer("1001")

        self.assertIn("부실확률", answer)
        self.assertIn("위험등급", answer)
        self.assertIn("주요 위험요인 Top 5", answer)
        self.assertIn("AI 해석", answer)
        self.assertIn("권고 액션", answer)
        self.assertIn("현장 점검, 한도 재검토, 조기 상환계획 확인", answer)
        self.assertIn("대출 기간", answer)

    def test_answer_explains_when_local_shap_is_not_available(self):
        demo = build_demo()

        answer = demo.answer("1002")

        self.assertIn("Medium", answer)
        self.assertIn("개별 SHAP 설명은 아직 생성되지 않았습니다", answer)
        self.assertIn("추가 서류 확인, 상환능력 점검", answer)

    def test_answer_handles_unknown_query(self):
        demo = build_demo()

        answer = demo.answer("UNKNOWN COMPANY")

        self.assertIn("조회 결과가 없습니다", answer)


if __name__ == "__main__":
    unittest.main()
