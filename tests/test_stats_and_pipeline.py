"""Unit and reconciliation tests for Gamelytics A/B test analytics.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from gamelytics_ab.analysis import load_and_audit_data
from gamelytics_ab.stats_helpers import (
    gini_coefficient,
    mann_whitney_with_effect,
    robust_summary,
    srm_chi_square,
    two_proportion_test,
    welch_t_with_effect,
    wilson_ci,
)


def test_wilson_ci_bounds() -> None:
    rate, lo, hi = wilson_ci(50, 1000)
    assert rate == pytest.approx(0.05)
    assert 0.0 < lo < rate < hi < 1.0


def test_srm_chi_square_balanced_vs_imbalanced() -> None:
    res_ok = srm_chi_square([5000, 5020], [0.5, 0.5])
    assert res_ok["srm_passed"] is True
    res_bad = srm_chi_square([5500, 4500], [0.5, 0.5])
    assert res_bad["srm_passed"] is False


def test_gini_coefficient_extremes() -> None:
    assert gini_coefficient([100, 100, 100, 100]) == pytest.approx(0.0, abs=1e-9)
    assert gini_coefficient([0, 0, 0, 1000]) == pytest.approx(0.75, abs=1e-9)


def test_robust_summary_and_welch() -> None:
    a = np.array([10.0, 20.0, 30.0, 40.0, 50.0])
    b = np.array([110.0, 120.0, 130.0, 140.0, 150.0])
    rs = robust_summary(a)
    assert rs["median"] == pytest.approx(30.0)
    assert rs["iqr"] == pytest.approx(20.0)
    wt = welch_t_with_effect(a, b)
    assert wt["diff_b_minus_a"] == pytest.approx(100.0)
    assert wt["p_value"] < 0.001
    mw = mann_whitney_with_effect(a, b)
    assert mw["cliffs_delta"] == pytest.approx(-1.0)


def test_two_proportion_test() -> None:
    res = two_proportion_test(100, 10000, 150, 10000)
    assert res["diff_pp"] == pytest.approx(0.5)
    assert res["p_value"] < 0.01


def test_dataset_audit_reconciliation() -> None:
    csv_path = Path(__file__).resolve().parents[1] / "ab_test.csv"
    if not csv_path.exists():
        pytest.skip("ab_test.csv not present in workspace")
    df, audit = load_and_audit_data(csv_path)
    assert audit["reconciliation_passed"] is True
    assert audit["raw_rows"] == 404770
    assert audit["unique_users"] == 404770
    assert audit["duplicate_user_ids"] == 0
    assert audit["cross_group_users"] == 0
    assert float(df["revenue"].sum()) == pytest.approx(10557792.0)
