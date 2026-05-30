from pathlib import Path

from sba_default_ai import DEFAULT_DATA_PATH, train_default_model


def main() -> None:
    data_path = Path("dataset") / "SBAnational.csv"
    model_type = "lightgbm"
    output_dir = "outputs_national"
    if not data_path.exists():
        data_path = DEFAULT_DATA_PATH
        model_type = "xgboost"
        output_dir = "outputs"

    result = train_default_model(data_path, output_dir=output_dir, model_type=model_type)

    print("=== Model Performance ===")
    for metric, value in result["metrics"].items():
        print(f"{metric}: {value:.4f}")

    print("\n=== Top 10 Feature Importance ===")
    for feature, importance in result["feature_importance"][:10]:
        print(f"{feature}: {importance:.4f}")

    print("\n=== Example Company Prediction ===")
    example_company = {
        "Selected": 0,
        "City": "ANAHEIM",
        "State": "CA",
        "Zip": 92801,
        "Bank": "CALIFORNIA BANK & TRUST",
        "BankState": "CA",
        "NAICS": 532420,
        "ApprovalDate": 15074,
        "ApprovalFY": 2001,
        "Term": 36,
        "NoEmp": 1,
        "NewExist": 1,
        "CreateJob": 0,
        "RetainedJob": 0,
        "FranchiseCode": 1,
        "UrbanRural": 0,
        "RevLineCr": "Y",
        "LowDoc": "N",
        "DisbursementDate": 15095,
        "DisbursementGross": 32812,
        "BalanceGross": 0,
        "GrAppv": 30000,
        "SBA_Appv": 15000,
        "New": 0,
        "RealEstate": 0,
        "Portion": 0.5,
        "Recession": 0,
        "daysterm": 1080,
        "xx": 16175,
    }

    prediction = result["agent"].predict_company(example_company)
    print(f"default_probability: {prediction['default_probability']:.4f}")
    print(f"risk_grade: {prediction['risk_grade']}")
    print(f"explanation: {prediction['explanation']}")

    print("\n=== Saved Outputs ===")
    for key in ("model_path", "importance_csv", "importance_png", "ranking_csv"):
        print(f"{key}: {Path(result[key])}")


if __name__ == "__main__":
    main()
