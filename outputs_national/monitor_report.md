# Credit Monitoring Agent MVP 리포트

## 리포트 범위

이 리포트는 전체 포트폴리오 분포 보고서가 아닙니다. 현재 입력 파일 `risk_ranking.csv`는 **상위 위험 대출 1,000건 알림 대상 리스트**이며, 아래 집계와 알림은 이 입력 파일에 포함된 대출만을 기준으로 생성했습니다.

## 위험등급별 건수

**현재 리포트 입력 파일 기준**

| 위험등급 | 건수 |
| --- | ---: |
| High Risk | 1000건 |
| Medium Risk | 0건 |
| Low Risk | 0건 |

| 구분 | 상태 |
| --- | --- |
| 전체 포트폴리오 기준 위험등급 분포 | 별도 산출 완료 |
| 전체 예측 범위 | 전체 학습 가능 데이터 897,167건 |
| 전체 예측 결과 | `full_predictions.csv` |
| 등급별 요약 | `portfolio_summary.csv`, `portfolio_summary.md` |


## 전체 포트폴리오 기준 분포

별도 생성한 `full_predictions.csv` 기준으로 전체 학습 가능 데이터 897,167건의 위험등급 분포를 산출했습니다.

| 위험등급 | 건수 | 비율 |
| --- | ---: | ---: |
| Low | 701899건 | 78.24% |
| Medium | 48273건 | 5.38% |
| High | 146995건 | 16.38% |

상세 파일은 `portfolio_summary.csv`와 `portfolio_summary.md`에서 확인할 수 있습니다.

## 위험등급별 모니터링 정책

| 위험등급 | 모니터링 정책 |
| --- | --- |
| High Risk | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| Medium Risk | 추가 재무자료 요청, 월간 모니터링 |
| Low Risk | 정기 모니터링 유지 |

## 상위 위험 대출

현재 보고서는 High Risk 알림 중심으로 생성했습니다.

| 순위 | 대출 ID | 기업명 | 부실확률 | 위험등급 | 권고 액션 |
| ---: | --- | --- | ---: | --- | --- |
| 1 | `8924731010` | JUDD CONSTRUCTION INC | 99.78% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 2 | `1230893008` | HARPER GAS & OIL COMPANY A PAR | 99.75% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 3 | `8740411003` | SUPREME RACQUET BALL CLUB | 99.71% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 4 | `1038183007` | REPUBLIC LUMBER CO. | 99.71% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 5 | `2844863009` | AUSTIN CONSIGNMENT CENTER | 99.70% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 6 | `1668502005` | J. B.'S COUNTRY STORE | 99.70% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 7 | `8420021005` | CALDWELL PORT ELEVATOR, INC. | 99.70% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 8 | `2799053002` | COMMERCIAL FURNITURE DISTRIBUT | 99.68% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 9 | `1425143006` | HAROLD & DOROTHY BOSCHMA | 99.68% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 10 | `2666993009` | SOUTHWEST BUSINESS SYSTEMS | 99.68% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 11 | `1862423005` | CARPET MAX OF TEXAS, INC. | 99.67% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 12 | `1366553010` | WESLEY STREET CLINIC/FRAME SHO | 99.67% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 13 | `2174293004` | OPTICAL COMMUNICATIONS INC | 99.67% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 14 | `1376273002` | LONE STAR SATELLITE CORP. | 99.66% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 15 | `4105052001` | NORTH VALLEY BUILDING CENTER | 99.65% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 16 | `8872671002` | TRI-PORK INC | 99.65% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 17 | `2137673001` | BAXTER BROTHERS, INC. | 99.64% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 18 | `2600333007` | MEATBALLS, INC. | 99.64% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 19 | `4045422002` | FRANKLIN PORK INC | 99.64% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |
| 20 | `1096413002` | ASPHALT PLANING & SURFACE RECY | 99.63% | High | 즉시 점검, 현장 실사 검토, 한도 재검토 |

## High Risk 개별 알림

```text
[ALERT]
Loan ID: 8924731010
Company: JUDD CONSTRUCTION INC

Risk Level: High

Default Probability: 99.8%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 1230893008
Company: HARPER GAS & OIL COMPANY A PAR

Risk Level: High

Default Probability: 99.8%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 8740411003
Company: SUPREME RACQUET BALL CLUB

Risk Level: High

Default Probability: 99.7%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 1038183007
Company: REPUBLIC LUMBER CO.

Risk Level: High

Default Probability: 99.7%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 2844863009
Company: AUSTIN CONSIGNMENT CENTER

Risk Level: High

Default Probability: 99.7%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 1668502005
Company: J. B.'S COUNTRY STORE

Risk Level: High

Default Probability: 99.7%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 8420021005
Company: CALDWELL PORT ELEVATOR, INC.

Risk Level: High

Default Probability: 99.7%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 2799053002
Company: COMMERCIAL FURNITURE DISTRIBUT

Risk Level: High

Default Probability: 99.7%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 1425143006
Company: HAROLD & DOROTHY BOSCHMA

Risk Level: High

Default Probability: 99.7%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 2666993009
Company: SOUTHWEST BUSINESS SYSTEMS

Risk Level: High

Default Probability: 99.7%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 1862423005
Company: CARPET MAX OF TEXAS, INC.

Risk Level: High

Default Probability: 99.7%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 1366553010
Company: WESLEY STREET CLINIC/FRAME SHO

Risk Level: High

Default Probability: 99.7%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 2174293004
Company: OPTICAL COMMUNICATIONS INC

Risk Level: High

Default Probability: 99.7%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 1376273002
Company: LONE STAR SATELLITE CORP.

Risk Level: High

Default Probability: 99.7%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 4105052001
Company: NORTH VALLEY BUILDING CENTER

Risk Level: High

Default Probability: 99.6%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 8872671002
Company: TRI-PORK INC

Risk Level: High

Default Probability: 99.6%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 2137673001
Company: BAXTER BROTHERS, INC.

Risk Level: High

Default Probability: 99.6%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 2600333007
Company: MEATBALLS, INC.

Risk Level: High

Default Probability: 99.6%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 4045422002
Company: FRANKLIN PORK INC

Risk Level: High

Default Probability: 99.6%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

```text
[ALERT]
Loan ID: 1096413002
Company: ASPHALT PLANING & SURFACE RECY

Risk Level: High

Default Probability: 99.6%

Reason:
High Risk 등급으로 분류됨

Recommended Action:
즉시 점검, 현장 실사 검토, 한도 재검토
```

## 현재 한계

- 현재 `risk_ranking.csv`는 상위 위험 대출 1,000건만 포함합니다.
- 따라서 이 리포트의 등급별 건수는 전체 포트폴리오 분포가 아닙니다.
- 전체 위험등급 분포는 별도 생성한 `full_predictions.csv`에서 확인할 수 있습니다.
- 현재 데이터는 정적 대출 정보이므로 실시간 뉴스, 월별 상환 이력, 매출, 현금흐름 변화를 감지하지 않습니다.
