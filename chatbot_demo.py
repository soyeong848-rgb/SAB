from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from agent_report import build_ai_interpretation, humanize_feature, recommend_action


OUTPUT_DIR = Path("outputs_national")


class ChatbotDemo:
    def __init__(self, ranking: pd.DataFrame, shap_cases: pd.DataFrame):
        self.ranking = ranking.copy()
        self.shap_cases = shap_cases.copy()
        self.ranking["_loan_id_text"] = self.ranking["LoanNr_ChkDgt"].astype(str)
        self.ranking["_name_text"] = self.ranking["Name"].astype(str).str.strip().str.casefold()
        self.shap_cases["_loan_id_text"] = self.shap_cases["LoanNr_ChkDgt"].astype(str)

    @classmethod
    def from_output_files(cls, output_dir: str | Path = OUTPUT_DIR) -> "ChatbotDemo":
        output_path = Path(output_dir)
        ranking = pd.read_csv(output_path / "risk_ranking.csv", encoding="utf-8-sig")
        shap_cases = pd.read_csv(output_path / "shap_top_cases.csv", encoding="utf-8-sig")
        return cls(ranking=ranking, shap_cases=shap_cases)

    def find_loan(self, query: str) -> dict[str, Any] | None:
        normalized = str(query).strip()
        if not normalized:
            return None

        id_matches = self.ranking[self.ranking["_loan_id_text"] == normalized]
        if not id_matches.empty:
            return id_matches.iloc[0].drop(labels=["_loan_id_text", "_name_text"]).to_dict()

        name_matches = self.ranking[self.ranking["_name_text"] == normalized.casefold()]
        if not name_matches.empty:
            return name_matches.iloc[0].drop(labels=["_loan_id_text", "_name_text"]).to_dict()

        return None

    def answer(self, query: str) -> str:
        loan = self.find_loan(query)
        if loan is None:
            return (
                "조회 결과가 없습니다. `risk_ranking.csv`에 포함된 대출 ID 또는 기업명을 입력해주세요. "
                "현재 데모는 고위험 대출 랭킹 상위 1,000건을 대상으로 조회합니다."
            )

        loan_id = str(loan["LoanNr_ChkDgt"])
        company_name = str(loan["Name"])
        probability = float(loan["default_probability"])
        risk_grade = str(loan["risk_grade"])
        action = recommend_action(risk_grade)
        shap_case = self._find_shap_case(loan_id)

        lines = [
            f"기업명: {company_name}",
            f"대출 ID: {loan_id}",
            f"부실확률: {probability:.2%}",
            f"위험등급: {risk_grade}",
            "",
            "주요 위험요인 Top 5:",
        ]

        if shap_case is None:
            lines.extend(
                [
                    "- 개별 SHAP 설명은 아직 생성되지 않았습니다.",
                    "",
                    "AI 해석:",
                    (
                        f"{company_name}의 예상 부실확률은 {probability:.1%}이며 위험등급은 {risk_grade}입니다. "
                        "현재 데모에서는 High Risk 상위 20건에 대해서만 개별 SHAP 위험요인을 제공합니다."
                    ),
                ]
            )
        else:
            factors = _extract_factors(shap_case)
            for index, (feature, shap_value) in enumerate(factors, start=1):
                lines.append(
                    f"{index}. {humanize_feature(feature)} (`{feature}`, SHAP 영향도 {shap_value:.4f})"
                )
            lines.extend(
                [
                    "",
                    "AI 해석:",
                    build_ai_interpretation(company_name, probability, factors),
                ]
            )

        lines.extend(["", f"권고 액션: {action}"])
        return "\n".join(lines)

    def _find_shap_case(self, loan_id: str) -> dict[str, Any] | None:
        matches = self.shap_cases[self.shap_cases["_loan_id_text"] == loan_id]
        if matches.empty:
            return None
        return matches.iloc[0].drop(labels=["_loan_id_text"]).to_dict()


def generate_demo_markdown(
    chatbot: ChatbotDemo,
    output_path: str | Path = "chatbot_demo.md",
    example_count: int = 5,
) -> Path:
    examples = chatbot.shap_cases.head(example_count)
    if len(examples) < example_count:
        raise ValueError(f"At least {example_count} SHAP cases are required for demo examples.")

    lines = [
        "# AI 신용평가 챗봇 MVP 데모",
        "",
        "이 데모는 외부 LLM API를 호출하지 않습니다. "
        "`risk_ranking.csv`와 `shap_top_cases.csv`에 저장된 모델 결과를 기반으로 규칙형 응답을 생성합니다.",
        "",
        "## 실행 방법",
        "",
        "```powershell",
        "python chatbot_demo.py",
        "```",
        "",
        "## 예시 대화",
        "",
    ]

    for index, row in enumerate(examples.itertuples(index=False), start=1):
        loan_id = str(row.LoanNr_ChkDgt)
        lines.extend(
            [
                f"### 예시 {index}",
                "",
                f"**사용자:** 대출 ID `{loan_id}`의 신용위험을 설명해줘.",
                "",
                "**챗봇:**",
                "",
                "```text",
                chatbot.answer(loan_id),
                "```",
                "",
            ]
        )

    output = Path(output_path)
    output.write_text("\n".join(lines), encoding="utf-8")
    return output


def _extract_factors(shap_case: dict[str, Any]) -> list[tuple[str, float]]:
    factors = []
    for index in range(1, 6):
        feature = shap_case.get(f"risk_factor_{index}")
        shap_value = shap_case.get(f"shap_value_{index}")
        if pd.notna(feature) and str(feature).strip() and pd.notna(shap_value):
            factors.append((str(feature), float(shap_value)))
    return factors


def main() -> None:
    chatbot = ChatbotDemo.from_output_files()
    generate_demo_markdown(chatbot)

    print("AI 신용평가 챗봇 MVP입니다.")
    print("대출 ID 또는 기업명을 입력하세요. 종료하려면 `exit`를 입력하세요.")

    while True:
        query = input("\n질문> ").strip()
        if query.casefold() in {"exit", "quit", "종료"}:
            print("챗봇 데모를 종료합니다.")
            break
        print()
        print(chatbot.answer(query))


if __name__ == "__main__":
    main()
