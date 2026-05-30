from shap_analysis import generate_shap_artifacts


def main() -> None:
    result = generate_shap_artifacts(
        summary_sample_size=10_000,
        local_case_count=20,
        random_state=42,
    )

    print("=== SHAP Explainability Artifacts ===")
    print(f"summary_sample_size: {result['summary_sample_size']}")
    print(f"summary_target_counts: {result['summary_target_counts']}")
    print(f"local_case_count: {result['local_case_count']}")
    print(f"summary_png: {result['summary_png']}")
    print(f"top_cases_csv: {result['top_cases_csv']}")


if __name__ == "__main__":
    main()
