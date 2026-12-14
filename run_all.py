"""Pipeline tái lập phân tích thử nghiệm A/B cho Gamelytics Mobile Analytics.

Tác giả: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from gamelytics_ab.analysis import load_and_audit_data, run_analysis
from gamelytics_ab.charts import generate_all_charts
from gamelytics_ab.report_docx import build_vietnamese_docx


def main() -> None:
    root = Path(__file__).resolve().parent
    csv_path = root / "ab_test.csv"
    outputs_dir = root / "reports" / "outputs"
    figures_dir = root / "reports" / "figures"
    processed_dir = root / "data" / "processed"

    summary = run_analysis(csv_path, outputs_dir, processed_dir=processed_dir, n_boot=5000, seed=42)
    df, _ = load_and_audit_data(csv_path)
    deciles_df = pd.read_csv(outputs_dir / "uid_decile_diagnostics.csv")
    charts = generate_all_charts(df, summary, deciles_df, figures_dir)
    docx_path = build_vietnamese_docx(
        summary,
        figures_dir,
        root / "reports" / "Bao_Cao_Phan_Tich_AB_Test_Gamelytics_VI.docx",
    )

    print("Hoàn tất chạy pipeline. Các tệp đầu ra:")
    print(f" - {processed_dir / 'ab_test_clean.parquet'}")
    print(f" - {outputs_dir / 'metrics_summary.json'}")
    print(f" - {outputs_dir / 'data_quality_audit.json'}")
    print(f" - {outputs_dir / 'segment_summary.csv'}")
    print(f" - {outputs_dir / 'uid_decile_diagnostics.csv'}")
    for c in charts:
        print(f" - {c}")
    print(f" - {docx_path}")


if __name__ == "__main__":
    main()
