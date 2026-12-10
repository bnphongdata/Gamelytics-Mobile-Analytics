"""Export Gold Star Schema CSVs (UTF-8, en-US numeric format) for Power BI Desktop.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from gamelytics_ab.analysis import WHALE_THRESHOLD, load_and_audit_data


def export_gold_star_schema(csv_path: Path, out_data_dir: Path) -> dict[str, int]:
    """Transform ab_test.csv into Kimball Gold Star Schema CSVs for Power BI."""
    out_data_dir.mkdir(parents=True, exist_ok=True)
    df, _ = load_and_audit_data(csv_path)

    # 1. dim_testgroup (includes -1 Unknown row)
    dim_testgroup = pd.DataFrame(
        [
            {"group_sk": -1, "testgroup_code": "unknown", "group_name": "Không xác định", "group_role": "Unknown"},
            {"group_sk": 1, "testgroup_code": "a", "group_name": "Nhóm A (Đối chứng)", "group_role": "Control"},
            {"group_sk": 2, "testgroup_code": "b", "group_name": "Nhóm B (Thử nghiệm)", "group_role": "Treatment"},
        ]
    )

    # 2. dim_payer_segment (includes -1 Unknown row)
    dim_payer_segment = pd.DataFrame(
        [
            {
                "segment_sk": -1,
                "segment_code": "unknown",
                "segment_name": "Không xác định",
                "segment_short": "N/A",
                "payer_flag": 0,
                "whale_flag": 0,
                "sort_order": 99,
            },
            {
                "segment_sk": 1,
                "segment_code": "non_payer",
                "segment_name": "Không trả phí (0)",
                "segment_short": "Không trả phí",
                "payer_flag": 0,
                "whale_flag": 0,
                "sort_order": 4,
            },
            {
                "segment_sk": 2,
                "segment_code": "a_standard",
                "segment_name": "A — Phổ thông (200–400)",
                "segment_short": "A Phổ thông",
                "payer_flag": 1,
                "whale_flag": 0,
                "sort_order": 1,
            },
            {
                "segment_sk": 3,
                "segment_code": "a_whale",
                "segment_name": "A — VIP / Whale (37k+)",
                "segment_short": "A VIP (37k+)",
                "payer_flag": 1,
                "whale_flag": 1,
                "sort_order": 2,
            },
            {
                "segment_sk": 4,
                "segment_code": "b_mid_high",
                "segment_name": "B — Trung-cao (2k–4k)",
                "segment_short": "B Trung-cao",
                "payer_flag": 1,
                "whale_flag": 0,
                "sort_order": 3,
            },
        ]
    )

    # 3. dim_user_decile (includes -1 Unknown row + 10 user_id deciles)
    df["decile_sk"] = pd.qcut(df["user_id"], q=10, labels=list(range(1, 11))).astype(int)
    decile_bounds = (
        df.groupby("decile_sk")["user_id"]
        .agg(["min", "max"])
        .reset_index()
    )
    decile_rows = [
        {"decile_sk": -1, "decile_code": "N/A", "decile_num": 0, "uid_range": "Unknown"}
    ]
    for row in decile_bounds.itertuples(index=False):
        d = int(row.decile_sk)
        decile_rows.append(
            {
                "decile_sk": d,
                "decile_code": f"D{d:02d}",
                "decile_num": d,
                "uid_range": f"{int(row.min):,}–{int(row.max):,}",
            }
        )
    dim_user_decile = pd.DataFrame(decile_rows)

    # 4. fact_ab_experiment (1 row per unique user_id)
    group_sk = np.where(df["testgroup"] == "a", 1, 2)
    rev = df["revenue"].to_numpy()
    is_whale = ((df["testgroup"] == "a") & (rev > WHALE_THRESHOLD)).astype(int)
    is_payer = (rev > 0).astype(int)
    segment_sk = np.select(
        [
            rev == 0,
            (df["testgroup"] == "a") & (rev <= WHALE_THRESHOLD),
            (df["testgroup"] == "a") & (rev > WHALE_THRESHOLD),
            (df["testgroup"] == "b") & (rev > 0),
        ],
        [1, 2, 3, 4],
        default=-1,
    )
    revenue_excl_whale = np.where(is_whale == 1, 0, rev.astype(np.int64))

    fact_ab = pd.DataFrame(
        {
            "user_id": df["user_id"].astype(np.int64),
            "group_sk": group_sk.astype(np.int64),
            "segment_sk": segment_sk.astype(np.int64),
            "decile_sk": df["decile_sk"].astype(np.int64),
            "revenue": rev.astype(np.int64),
            "revenue_excl_whale": revenue_excl_whale.astype(np.int64),
            "is_payer": is_payer.astype(np.int64),
            "is_whale": is_whale.astype(np.int64),
        }
    )

    dim_testgroup.to_csv(out_data_dir / "dim_testgroup.csv", index=False, encoding="utf-8")
    dim_payer_segment.to_csv(out_data_dir / "dim_payer_segment.csv", index=False, encoding="utf-8")
    dim_user_decile.to_csv(out_data_dir / "dim_user_decile.csv", index=False, encoding="utf-8")
    fact_ab.to_csv(out_data_dir / "fact_ab_experiment.csv", index=False, encoding="utf-8")

    return {
        "dim_testgroup": len(dim_testgroup),
        "dim_payer_segment": len(dim_payer_segment),
        "dim_user_decile": len(dim_user_decile),
        "fact_ab_experiment": len(fact_ab),
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    counts = export_gold_star_schema(
        root / "ab_test.csv",
        root / "bi" / "powerbi_project" / "data",
    )
    print("Exported Gold Star Schema CSVs:", counts)
