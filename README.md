# SBA Default Prediction AI Project

이 프로젝트는 SBA 기업 대출 데이터를 사용해 부실 위험(`Default`)을 예측하고, 금융기관 리스크 담당자가 우선 확인할 고위험 대출을 추출합니다.

## 주요 기능

- SBA National 데이터에서 `MIS_Status`를 기준으로 `Default` 타깃 생성
- 데이터 누수 컬럼 `MIS_Status`, `ChgOffDate`, `ChgOffPrinGr` 제외
- 식별자 컬럼 `LoanNr_ChkDgt`, `Name` 학습 제외
- 금액 문자열 숫자 변환 및 날짜 파생변수 생성
- 결측치 처리와 범주형 One-Hot Encoding
- National 데이터는 LightGBM, 기존 샘플 데이터는 XGBoost로 학습
- Accuracy, Precision, Recall, F1-score, ROC-AUC 출력
- Feature Importance CSV/PNG 저장
- 고위험 대출 랭킹과 기업별 부실 확률 저장
- SHAP 기반 개별 기업 위험요인 Top 5 추출

## 설치

```powershell
pip install -r requirements.txt
```

## 모델 학습

```powershell
python run_sba_default_project.py
```

`dataset/SBAnational.csv`가 있으면 National 데이터 기준으로 학습하고 `outputs_national/`에 저장합니다. 해당 파일이 없으면 기존 샘플 데이터 기준으로 `outputs/`에 저장합니다.

## SHAP Explainable AI 분석

National LightGBM 모델 학습 후 아래 명령을 실행합니다.

```powershell
python run_shap_analysis.py
```

SHAP 분석은 기존 저장 모델 `outputs_national/sba_default_model.joblib`을 읽기만 하며 모델 학습 결과를 변경하지 않습니다.

- **Global SHAP**: 계산 효율성을 위해 `Default` 비율을 유지한 대표 샘플 10,000건을 사용합니다. `random_state=42`로 재현 가능한 stratified sampling을 적용합니다.
- **Local SHAP**: `risk_ranking.csv`의 고위험 상위 20건 전체를 대상으로 정확한 SHAP 값을 계산하고, 각 대출의 부실 위험을 높인 양의 SHAP 값 Top 5를 저장합니다.

## AI 신용평가 리포트 생성

SHAP 분석 후 아래 명령을 실행합니다.

```powershell
python run_agent_report.py
```

`outputs_national/agent_report.md`는 금융기관 심사역 또는 기업 사용자가 검토할 수 있는 문장형 신용평가 리포트입니다. High Risk 상위 20건에 대해 대출 ID, 기업명, 부실확률, 위험등급, SHAP 기반 주요 위험요인 Top 5, AI 해석 문장, 담당자 권고 액션을 제공합니다.

리포트는 기존 `risk_ranking.csv`, `shap_top_cases.csv`, `feature_importance.csv`를 읽어 생성하며, 저장 모델과 기존 예측 결과를 변경하지 않습니다.

## AI 신용평가 챗봇 MVP

아래 명령으로 규칙 기반 챗봇 데모를 실행합니다.

```powershell
python chatbot_demo.py
```

대출 ID 또는 기업명을 입력하면 부실확률, 위험등급, SHAP 기반 주요 위험요인 Top 5, AI 해석 문장, 담당자 권고 액션을 확인할 수 있습니다. 외부 LLM API는 호출하지 않으며, 기존 `risk_ranking.csv`와 `shap_top_cases.csv`에 저장된 결과만 사용합니다.

현재 Local SHAP 설명은 High Risk 상위 20건에 제공됩니다. 랭킹에는 포함되지만 Local SHAP을 생성하지 않은 대출은 부실확률, 위험등급, 권고 액션과 함께 설명 데이터가 아직 없음을 안내합니다.

발표용 예시 대화는 프로젝트 루트의 `chatbot_demo.md`에서 확인할 수 있습니다.

## Credit Monitoring Agent MVP

아래 명령으로 정적 위험등급 기반 모니터링 리포트를 생성합니다.

```powershell
python credit_monitor_agent.py
```

`outputs_national/monitor_report.md`에는 위험등급별 모니터링 정책, High Risk 상위 대출, 개별 알림 메시지, 권고 액션이 포함됩니다.

현재 `risk_ranking.csv`는 전체 포트폴리오 예측 파일이 아니라 **상위 위험 대출 1,000건 알림 대상 리스트**입니다. 따라서 `monitor_report.md`의 등급별 건수는 현재 입력 파일 기준이며 전체 포트폴리오 분포가 아닙니다. 전체 위험등급 분포를 확인하려면 전체 테스트셋 또는 전체 데이터셋에 대한 예측 결과 파일이 필요합니다.

## 전체 포트폴리오 위험등급 분포

아래 명령으로 저장된 National LightGBM 모델을 사용해 전체 학습 가능 데이터의 부실확률과 위험등급을 별도로 산출합니다.

```powershell
python full_portfolio_scoring.py
```

이 단계는 기존 모델과 `risk_ranking.csv`를 변경하지 않습니다. 전체 분포 확인용 `full_predictions.csv`, `portfolio_summary.csv`, `portfolio_summary.md`를 생성하고, `monitor_report.md`에 전체 포트폴리오 기준 분포 파일이 별도로 생성되었다는 안내와 요약을 추가합니다.

## Streamlit 대시보드 MVP

현재까지 생성한 결과물을 한 화면에서 조회하려면 아래 명령을 실행합니다.

```powershell
streamlit run app.py
```

대시보드는 기존 산출물을 읽기만 하며 모델, CSV, 리포트를 변경하지 않습니다.

- **Overview**: 전체 포트폴리오 건수, 위험등급별 건수와 비율, 모델 성능, 주요 변수
- **Portfolio Risk Distribution**: Low / Medium / High 분포 표와 bar chart
- **High Risk Ranking**: 우선 확인 대상 상위 위험 대출 1,000건
- **Loan Search**: 대출 ID 또는 기업명 검색, 부실확률, 위험등급, SHAP 요인, AI 해석, 권고 액션
- **Reports**: `agent_report.md`, `monitor_report.md` 조회

## National 산출물

`outputs_national/`에 아래 파일이 생성됩니다.

- `sba_default_model.joblib`: 저장된 LightGBM 모델
- `feature_importance.csv`: 전체 Feature Importance
- `feature_importance.png`: 전체 Feature Importance 시각화
- `risk_ranking.csv`: 고위험 대출 상위 1,000건
- `shap_top_cases.csv`: 고위험 대출 상위 20건의 개별 위험요인 Top 5
- `shap_summary.png`: 대표 샘플 10,000건 기준 SHAP summary plot
- `agent_report.md`: 발표 및 심사 검토에 활용할 AI 신용평가 리포트
- `monitor_report.md`: 상위 위험 대출 알림 대상 리스트 기준 Credit Monitoring Agent 리포트
- `full_predictions.csv`: 전체 학습 가능 데이터 기준 대출별 부실확률과 위험등급
- `portfolio_summary.csv`: 전체 포트폴리오 Low / Medium / High 건수와 비율
- `portfolio_summary.md`: 전체 포트폴리오 위험등급 분포 요약 문서
