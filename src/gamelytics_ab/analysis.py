"""End-to-end A/B test statistical analysis, DuckDB SQL cross-validation, and sensitivity checks.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

from gamelytics_ab.stats_helpers import (
    benjamini_hochberg_fdr,
    bootstrap_mean_diff_ci,
    bootstrap_stat_diff_ci,
    gini_coefficient,
    mad_modified_zscore,
    mann_whitney_with_effect,
    robust_summary,
    srm_chi_square,
    top_share,
    two_proportion_test,
    welch_t_with_effect,
)

# Ngưỡng 1.000 tách biệt 2 cụm chi tiêu rời rạc trong Nhóm A (200-400 và 37.293-37.433)
WHALE_THRESHOLD = 1000.0


def load_and_audit_data(csv_path: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Defensively ingest ab_test.csv and compute data quality & schema audit metrics."""
    df = pd.read_csv(csv_path, sep=";", encoding="utf-8-sig")
    expected_cols = ["user_id", "revenue", "testgroup"]
    if list(df.columns) != expected_cols:
        raise ValueError(f"Unexpected schema {list(df.columns)}; expected {expected_cols}")

    raw_rows = int(len(df))
    null_counts = {col: int(df[col].isna().sum()) for col in df.columns}
    dup_rows = int(df.duplicated().sum())
    dup_user_ids = int(df["user_id"].duplicated().sum())
    cross_group_users = int((df.groupby("user_id")["testgroup"].nunique() > 1).sum())
    neg_rev_rows = int((df["revenue"] < 0).sum())
    non_int_rev_rows = int(((df["revenue"] % 1) != 0).sum())
    distinct_groups = sorted(df["testgroup"].astype(str).unique().tolist())

    df["user_id"] = df["user_id"].astype(np.int64)
    df["revenue"] = df["revenue"].astype(np.float64)
    df["testgroup"] = df["testgroup"].astype(str).str.strip().str.lower()
    df["is_payer"] = df["revenue"] > 0
    df["is_whale"] = (df["testgroup"] == "a") & (df["revenue"] > WHALE_THRESHOLD)
    df["revenue_excl_whale"] = np.where(df["is_whale"], 0.0, df["revenue"])

    def assign_segment(row_rev: float, grp: str) -> str:
        if row_rev == 0:
            return f"{grp}_non_payer"
        if grp == "a" and row_rev > WHALE_THRESHOLD:
            return "a_whale"
        if grp == "a":
            return "a_standard_payer"
        return "b_payer"

    df["payer_segment"] = [
        assign_segment(r, g) for r, g in zip(df["revenue"], df["testgroup"], strict=True)
    ]

    audit = {
        "source_file": csv_path.name,
        "delimiter": ";",
        "encoding": "utf-8-sig",
        "raw_rows": raw_rows,
        "clean_rows": int(len(df)),
        "unique_users": int(df["user_id"].nunique()),
        "user_id_min": int(df["user_id"].min()),
        "user_id_max": int(df["user_id"].max()),
        "distinct_groups": distinct_groups,
        "null_counts": null_counts,
        "exact_duplicate_rows": dup_rows,
        "duplicate_user_ids": dup_user_ids,
        "cross_group_users": cross_group_users,
        "negative_revenue_rows": neg_rev_rows,
        "non_integer_revenue_rows": non_int_rev_rows,
        "total_revenue_raw": float(df["revenue"].sum()),
        "total_revenue_clean": float(df["revenue"].sum()),
        "reconciliation_passed": bool(
            raw_rows == int(len(df))
            and sum(null_counts.values()) == 0
            and dup_user_ids == 0
            and cross_group_users == 0
            and neg_rev_rows == 0
        ),
    }
    return df, audit


def compute_decile_diagnostics(df: pd.DataFrame) -> pd.DataFrame:
    """Inspect randomization balance, conversion rate, FDR q-values, and whales across 10 user_id deciles."""
    work = df.copy()
    work["uid_decile"] = pd.qcut(work["user_id"], q=10, labels=[f"D{i}" for i in range(1, 11)])
    records: list[dict[str, Any]] = []
    cr_pvals: list[float] = []
    for decile, grp_df in work.groupby("uid_decile", observed=True):
        a_df = grp_df[grp_df["testgroup"] == "a"]
        b_df = grp_df[grp_df["testgroup"] == "b"]
        a_whales = int((a_df["revenue"] > WHALE_THRESHOLD).sum())
        a_std = int(((a_df["revenue"] > 0) & (a_df["revenue"] <= WHALE_THRESHOLD)).sum())
        b_pay = int((b_df["revenue"] > 0).sum())
        cr_res = two_proportion_test(a_std + a_whales, len(a_df), b_pay, len(b_df))
        cr_pvals.append(cr_res["p_value"])
        records.append(
            {
                "decile": str(decile),
                "uid_min": int(grp_df["user_id"].min()),
                "uid_max": int(grp_df["user_id"].max()),
                "n_a": int(len(a_df)),
                "n_b": int(len(b_df)),
                "share_b_pct": float(len(b_df) / len(grp_df) * 100.0),
                "a_std_payers": a_std,
                "a_whales": a_whales,
                "a_payers_total": a_std + a_whales,
                "b_payers": b_pay,
                "cr_a_pct": float((a_std + a_whales) / len(a_df) * 100.0),
                "cr_b_pct": float(b_pay / len(b_df) * 100.0),
                "cr_diff_pp": float(cr_res["diff_pp"]),
                "cr_p_value": float(cr_res["p_value"]),
                "rev_a": float(a_df["revenue"].sum()),
                "rev_b": float(b_df["revenue"].sum()),
            }
        )
    q_vals, rejected = benjamini_hochberg_fdr(cr_pvals, alpha=0.05)
    for rec, qv, rej in zip(records, q_vals, rejected, strict=True):
        rec["cr_fdr_q_value"] = float(qv)
        rec["cr_fdr_significant"] = bool(rej)
    return pd.DataFrame(records)


def cross_validate_with_duckdb(
    csv_path: Path, processed_dir: Path, py_kpis: dict[str, Any]
) -> dict[str, Any]:
    """Run independent DuckDB SQL aggregation and assert zero discrepancy vs Python."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = processed_dir / "ab_test_clean.parquet"

    con = duckdb.connect(database=":memory:")
    csv_posix = csv_path.resolve().as_posix()
    parquet_posix = parquet_path.resolve().as_posix()

    con.execute(
        f"""
        CREATE TABLE ab_test_clean AS
        WITH typed AS (
            SELECT
                CAST(user_id AS BIGINT) AS user_id,
                CAST(revenue AS BIGINT) AS revenue,
                LOWER(TRIM(CAST(testgroup AS VARCHAR))) AS testgroup
            FROM read_csv('{csv_posix}', delim = ';', header = true, auto_detect = true)
        )
        SELECT
            user_id,
            revenue,
            testgroup,
            CASE WHEN revenue > 0 THEN 1 ELSE 0 END AS is_payer,
            CASE WHEN testgroup = 'a' AND revenue > 1000 THEN 1 ELSE 0 END AS is_whale,
            CASE WHEN testgroup = 'a' AND revenue > 1000 THEN 0 ELSE revenue END AS revenue_excl_whale,
            CASE
                WHEN revenue = 0 THEN testgroup || '_non_payer'
                WHEN testgroup = 'a' AND revenue > 1000 THEN 'a_whale'
                WHEN testgroup = 'a' THEN 'a_standard_payer'
                ELSE 'b_payer'
            END AS payer_segment,
            NTILE(10) OVER (ORDER BY user_id) AS uid_decile
        FROM typed;
        """
    )
    con.execute(f"COPY ab_test_clean TO '{parquet_posix}' (FORMAT PARQUET, COMPRESSION ZSTD);")

    sql_overall = con.execute(
        """
        SELECT
            testgroup,
            COUNT(*) AS users,
            SUM(is_payer) AS payers,
            100.0 * SUM(is_payer) / COUNT(*) AS conversion_rate_pct,
            SUM(revenue) AS total_revenue,
            1.0 * SUM(revenue) / COUNT(*) AS arpu,
            1.0 * SUM(revenue) / SUM(is_payer) AS arppu,
            QUANTILE_CONT(CASE WHEN is_payer = 1 THEN revenue END, 0.50) AS median_arppu,
            SUM(is_whale) AS whales,
            SUM(revenue_excl_whale) AS rev_excl_whales
        FROM ab_test_clean
        GROUP BY testgroup
        ORDER BY testgroup;
        """
    ).fetchdf()
    con.close()

    row_a = sql_overall[sql_overall["testgroup"] == "a"].iloc[0]
    row_b = sql_overall[sql_overall["testgroup"] == "b"].iloc[0]

    checks = {
        "users_a_diff": abs(int(row_a["users"]) - py_kpis["group_a"]["users"]),
        "users_b_diff": abs(int(row_b["users"]) - py_kpis["group_b"]["users"]),
        "payers_a_diff": abs(int(row_a["payers"]) - py_kpis["group_a"]["payers"]),
        "payers_b_diff": abs(int(row_b["payers"]) - py_kpis["group_b"]["payers"]),
        "rev_a_diff": abs(float(row_a["total_revenue"]) - py_kpis["group_a"]["total_revenue"]),
        "rev_b_diff": abs(float(row_b["total_revenue"]) - py_kpis["group_b"]["total_revenue"]),
        "arpu_a_diff": abs(float(row_a["arpu"]) - py_kpis["group_a"]["arpu"]),
        "arpu_b_diff": abs(float(row_b["arpu"]) - py_kpis["group_b"]["arpu"]),
        "whales_a_diff": abs(int(row_a["whales"]) - py_kpis["group_a"]["whale_payers_count"]),
    }
    all_matched = all(v < 1e-6 for v in checks.values())
    if not all_matched:
        raise AssertionError(f"DuckDB SQL vs Python mismatch detected: {checks}")

    return {
        "engine": "DuckDB SQL vs Python/Pandas",
        "processed_parquet": str(parquet_path.name),
        "all_checks_matched": all_matched,
        "max_numeric_diff": float(max(checks.values())),
        "sql_group_a_median_arppu": float(row_a["median_arppu"]),
        "sql_group_b_median_arppu": float(row_b["median_arppu"]),
    }


def run_analysis(
    csv_path: Path,
    outputs_dir: Path,
    processed_dir: Path | None = None,
    n_boot: int = 5000,
    seed: int = 42,
) -> dict[str, Any]:
    """Run full statistical & sensitivity analysis and persist metrics_summary.json."""
    outputs_dir.mkdir(parents=True, exist_ok=True)
    if processed_dir is None:
        processed_dir = csv_path.resolve().parent / "data" / "processed"

    df, audit = load_and_audit_data(csv_path)

    a_all = df[df["testgroup"] == "a"]["revenue"].to_numpy()
    b_all = df[df["testgroup"] == "b"]["revenue"].to_numpy()
    a_pay = a_all[a_all > 0]
    b_pay = b_all[b_all > 0]
    a_std_pay = a_pay[a_pay <= WHALE_THRESHOLD]
    a_whale_pay = a_pay[a_pay > WHALE_THRESHOLD]
    a_no_whale_all = a_all[a_all <= WHALE_THRESHOLD]

    n_a, n_b = int(a_all.size), int(b_all.size)
    k_a, k_b = int(a_pay.size), int(b_pay.size)

    # 1. Kiểm tra thiết kế thí nghiệm (SRM + Cân bằng theo phân vị ID)
    srm = srm_chi_square([n_a, n_b], [0.5, 0.5])
    deciles_df = compute_decile_diagnostics(df)
    decile_ct = deciles_df[["n_a", "n_b"]].to_numpy()
    decile_chi2, decile_p, _, _ = stats.chi2_contingency(decile_ct)
    whale_chi2, whale_p = stats.chisquare(deciles_df["a_whales"].to_numpy())

    # 2. Chỉ số KPI cốt lõi
    rev_a_total = float(np.sum(a_all))
    rev_b_total = float(np.sum(b_all))
    rev_a_std = float(np.sum(a_std_pay))
    rev_a_whale = float(np.sum(a_whale_pay))

    kpis = {
        "group_a": {
            "users": n_a,
            "payers": k_a,
            "conversion_rate_pct": float(k_a / n_a * 100.0),
            "total_revenue": rev_a_total,
            "arpu": float(rev_a_total / n_a),
            "arppu": float(rev_a_total / k_a),
            "standard_payers_count": int(a_std_pay.size),
            "standard_payers_revenue": rev_a_std,
            "standard_payers_rev_share_pct": float(rev_a_std / rev_a_total * 100.0),
            "whale_payers_count": int(a_whale_pay.size),
            "whale_payers_user_share_pct": float(a_whale_pay.size / n_a * 100.0),
            "whale_payers_payer_share_pct": float(a_whale_pay.size / k_a * 100.0),
            "whale_payers_revenue": rev_a_whale,
            "whale_payers_rev_share_pct": float(rev_a_whale / rev_a_total * 100.0),
        },
        "group_b": {
            "users": n_b,
            "payers": k_b,
            "conversion_rate_pct": float(k_b / n_b * 100.0),
            "total_revenue": rev_b_total,
            "arpu": float(rev_b_total / n_b),
            "arppu": float(rev_b_total / k_b),
            "whale_payers_count": 0,
            "whale_payers_revenue": 0.0,
        },
        "overall": {
            "total_users": n_a + n_b,
            "user_diff_b_minus_a": n_b - n_a,
            "total_payers": k_a + k_b,
            "payer_diff_b_minus_a": k_b - k_a,
            "overall_conversion_rate_pct": float((k_a + k_b) / (n_a + n_b) * 100.0),
            "total_revenue": rev_a_total + rev_b_total,
            "overall_arpu": float((rev_a_total + rev_b_total) / (n_a + n_b)),
            "overall_arppu": float((rev_a_total + rev_b_total) / (k_a + k_b)),
        },
        "reconciliation": {
            "a_std_plus_whale_equals_total": bool(
                abs((rev_a_std + rev_a_whale) - rev_a_total) < 1e-6
            ),
            "a_arpu_equals_cr_times_arppu": bool(
                abs((k_a / n_a) * (rev_a_total / k_a) - (rev_a_total / n_a)) < 1e-9
            ),
            "b_arpu_equals_cr_times_arppu": bool(
                abs((k_b / n_b) * (rev_b_total / k_b) - (rev_b_total / n_b)) < 1e-9
            ),
            "total_revenue_all_users": rev_a_total + rev_b_total,
        },
    }

    # 3. Phân tích phân phối & Mức độ tập trung
    _, mad_out_a_pay = mad_modified_zscore(a_pay, threshold=3.5)
    _, mad_out_b_pay = mad_modified_zscore(b_pay, threshold=3.5)

    distributions = {
        "all_users_a": robust_summary(a_all),
        "all_users_b": robust_summary(b_all),
        "payers_a": {
            **robust_summary(a_pay),
            "gini": gini_coefficient(a_pay),
            "top_1pct_rev_share": top_share(a_pay, 0.01),
            "top_5pct_rev_share": top_share(a_pay, 0.05),
            "top_10pct_rev_share": top_share(a_pay, 0.10),
            "mad_outlier_count": int(np.sum(mad_out_a_pay)),
        },
        "payers_b": {
            **robust_summary(b_pay),
            "gini": gini_coefficient(b_pay),
            "top_1pct_rev_share": top_share(b_pay, 0.01),
            "top_5pct_rev_share": top_share(b_pay, 0.05),
            "top_10pct_rev_share": top_share(b_pay, 0.10),
            "mad_outlier_count": int(np.sum(mad_out_b_pay)),
        },
        "payers_a_standard": robust_summary(a_std_pay),
        "payers_a_whale": robust_summary(a_whale_pay),
    }

    # 4. Kiểm định giả thuyết (Toàn mẫu)
    cr_test = two_proportion_test(k_a, n_a, k_b, n_b)
    arpu_welch = welch_t_with_effect(a_all, b_all)
    arpu_boot = bootstrap_mean_diff_ci(a_all, b_all, n_boot=n_boot, seed=seed)
    arpu_mw = mann_whitney_with_effect(a_all, b_all)

    arppu_welch = welch_t_with_effect(a_pay, b_pay)
    arppu_boot_mean = bootstrap_stat_diff_ci(
        a_pay, b_pay, stat_fn=np.mean, n_boot=n_boot, seed=seed
    )
    arppu_boot_median = bootstrap_stat_diff_ci(
        a_pay, b_pay, stat_fn=np.median, n_boot=n_boot, seed=seed
    )
    arppu_mw = mann_whitney_with_effect(a_pay, b_pay)

    # 5. Phân tích độ nhạy đa chiều
    cr_no_whale = two_proportion_test(int(a_std_pay.size), int(a_no_whale_all.size), k_b, n_b)
    arpu_no_whale_welch = welch_t_with_effect(a_no_whale_all, b_all)
    arppu_no_whale_welch = welch_t_with_effect(a_std_pay, b_pay)
    arppu_no_whale_mw = mann_whitney_with_effect(a_std_pay, b_pay)

    # Chặn ngưỡng P99 trong nội bộ người trả phí mỗi nhóm
    p99_a = float(np.percentile(a_pay, 99))
    p99_b = float(np.percentile(b_pay, 99))
    a_all_p99_cap = np.clip(a_all, 0, p99_a)
    b_all_p99_cap = np.clip(b_all, 0, p99_b)
    arpu_p99_cap_welch = welch_t_with_effect(a_all_p99_cap, b_all_p99_cap)

    # Chẻ đôi theo tính chẵn/lẻ của user_id để kiểm chứng độ ổn định mẫu
    odd_df = df[df["user_id"] % 2 == 1]
    even_df = df[df["user_id"] % 2 == 0]
    odd_a = odd_df[odd_df["testgroup"] == "a"]["revenue"].to_numpy()
    odd_b = odd_df[odd_df["testgroup"] == "b"]["revenue"].to_numpy()
    even_a = even_df[even_df["testgroup"] == "a"]["revenue"].to_numpy()
    even_b = even_df[even_df["testgroup"] == "b"]["revenue"].to_numpy()
    odd_welch = welch_t_with_effect(odd_a, odd_b)
    even_welch = welch_t_with_effect(even_a, even_b)

    net_rev_diff_b_minus_a = rev_b_total - rev_a_total
    avg_whale_rev = float(np.mean(a_whale_pay))
    b_gain_over_a_standard = rev_b_total - rev_a_std

    sensitivity = {
        "without_a_whales": {
            "n_a_remaining": int(a_no_whale_all.size),
            "payers_a_remaining": int(a_std_pay.size),
            "rev_a_remaining": rev_a_std,
            "arpu_a_remaining": float(np.mean(a_no_whale_all)),
            "arppu_a_remaining": float(np.mean(a_std_pay)),
            "conversion_test": cr_no_whale,
            "arpu_welch": arpu_no_whale_welch,
            "arppu_welch": arppu_no_whale_welch,
            "arppu_mann_whitney": arppu_no_whale_mw,
        },
        "winsorize_p99_payers": {
            "p99_cap_a": p99_a,
            "p99_cap_b": p99_b,
            "arpu_welch": arpu_p99_cap_welch,
        },
        "split_half_uid_parity": {
            "odd_uid_arpu_a": float(np.mean(odd_a)),
            "odd_uid_arpu_b": float(np.mean(odd_b)),
            "odd_uid_welch_p": float(odd_welch["p_value"]),
            "even_uid_arpu_a": float(np.mean(even_a)),
            "even_uid_arpu_b": float(np.mean(even_b)),
            "even_uid_welch_p": float(even_welch["p_value"]),
        },
        "whale_sensitivity_bridge": {
            "net_total_rev_diff_b_minus_a": net_rev_diff_b_minus_a,
            "b_gain_on_standard_tier_vs_a_standard": b_gain_over_a_standard,
            "a_whale_revenue_offset": rev_a_whale,
            "avg_a_whale_revenue": avg_whale_rev,
            "whale_count_equivalent_of_net_diff": float(net_rev_diff_b_minus_a / avg_whale_rev),
            "break_even_whales_to_flip_result": int(np.ceil(net_rev_diff_b_minus_a / avg_whale_rev)),
        },
    }

    # 6. Kiểm chứng chéo độc lập bằng DuckDB SQL
    sql_cross_check = cross_validate_with_duckdb(csv_path, processed_dir, kpis)

    summary = {
        "author": "Bùi Nhất Phong (bnphongdata)",
        "data_audit": audit,
        "experiment_validity": {
            "srm_50_50": srm,
            "decile_traffic_balance_chi2": float(decile_chi2),
            "decile_traffic_balance_p_value": float(decile_p),
            "whale_decile_uniformity_chi2": float(whale_chi2),
            "whale_decile_uniformity_p_value": float(whale_p),
            "decile_cr_fdr_significant_count": int(deciles_df["cr_fdr_significant"].sum()),
            "decile_cr_min_fdr_q_value": float(deciles_df["cr_fdr_q_value"].min()),
        },
        "kpis": kpis,
        "distributions": distributions,
        "hypothesis_tests": {
            "conversion_rate": cr_test,
            "arpu_all_users": {
                "welch_t": arpu_welch,
                "bootstrap_5000_mean_diff": arpu_boot,
                "mann_whitney": arpu_mw,
            },
            "arppu_payers_only": {
                "welch_t": arppu_welch,
                "bootstrap_5000_mean_diff": arppu_boot_mean,
                "bootstrap_5000_median_diff": arppu_boot_median,
                "mann_whitney": arppu_mw,
            },
        },
        "sensitivity": sensitivity,
        "sql_cross_validation": sql_cross_check,
    }

    # Lưu đồng bộ kết quả phân tích
    with open(outputs_dir / "data_quality_audit.json", "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2, ensure_ascii=False)
    with open(outputs_dir / "metrics_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    deciles_df.to_csv(outputs_dir / "uid_decile_diagnostics.csv", index=False)

    segment_rows = []
    for seg_name, sub in [
        ("Group A - All Users", a_all),
        ("Group B - All Users", b_all),
        ("Group A - All Payers", a_pay),
        ("Group A - Standard Payers (200-400)", a_std_pay),
        ("Group A - Whale Payers (37,293-37,433)", a_whale_pay),
        ("Group B - All Payers (2,000-4,000)", b_pay),
    ]:
        rs = robust_summary(sub)
        rs["segment"] = seg_name
        rs["gini"] = gini_coefficient(sub)
        segment_rows.append(rs)
    pd.DataFrame(segment_rows).to_csv(outputs_dir / "segment_summary.csv", index=False)

    return summary
