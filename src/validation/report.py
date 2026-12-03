from pathlib import Path
import pandas as pd

def build_validation_summary(
    rule_results: dict,
    total_records: int
) -> pd.DataFrame:
    #Build a summary table for all validation rules
    #Each rule has its own result DataFrame
    
    summary_rows = []
    
    #Duyệt qua từng ruls và kết quả tương ứng
    for rule_name, violations in rule_results.items():
        
        # Đếm số bản ghi bị rule phát hiện    
        finding_count = len(violations)
        
        # Có kết quả thì đánh dấu REVIEW
        # Không có thì PASS
        status = "REVIEW" if finding_count>0 else "PASS"
        
        summary_rows.append({
            "rule_name": rule_name,
            "total_input_records": total_records,
            "finding_count": finding_count,
            "status": status
        })
    return pd.DataFrame(summary_rows)

def print_validation_report(
    summary: pd.DataFrame,
    rule_results: dict,
    sample_size: int=10
) -> None:
    """
    Display summary and samples in the terminal.
    """    
    print("\n========== VALIDATION SUMMARY ==========")

    print(summary.to_string(index=False))

    print("\n========== VALIDATION SAMPLES ==========")

    # Hiển thị mẫu kết quả của từng rule.
    for rule_name, violations in rule_results.items():

        print(f"\n--- {rule_name} ---")

        if violations.empty:
            print("No findings.")
            continue

        # Lấy tối đa sample_size bản ghi.
        sample = violations.sample(
            n=min(sample_size, len(violations)),
            random_state=42
        )

        print(sample.to_string(index=False))
        
def save_validation_details(
    summary: pd.DataFrame,
    rule_results: dict,
    output_dir: Path
) -> None:
    """
    Save summary and detailed violations into separate CSV files.
    """

    # Tạo thư mục nếu chưa tồn tại.
    output_dir.mkdir(parents=True, exist_ok=True)

    # Lưu báo cáo tổng hợp.
    summary.to_csv(
        output_dir / "summary.csv",
        index=False
    )

    # Lưu danh sách vi phạm riêng cho từng rule.
    for rule_name, violations in rule_results.items():

        output_file = output_dir / f"{rule_name}.csv"

        violations.to_csv(
            output_file,
            index=False
        )

    print(f"\nReports saved to: {output_dir.resolve()}")
    
def count_unique_failed_records(rule_masks: dict[str, pd.Series], index: pd.Index) -> int:
    """
    Tính số bản ghi duy nhất vi phạm ít nhất 1 rule từ các boolean mask.
    """
    any_failed = pd.Series(False, index=index)

    for mask in rule_masks.values():
        if not mask.index.equals(index):
            raise ValueError("Rule mask index does not match input index")
        any_failed = any_failed | mask

    return int(any_failed.sum())

    