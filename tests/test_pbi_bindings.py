"""Offline validation tests for Power BI Gold Star Schema & PBIR TMDL bindings.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from gamelytics_ab.validate_pbi import _parse_tmdl_symbols, _walk_bindings


def test_pbi_gold_star_schema_reconciliation() -> None:
    pbi_dir = Path(__file__).resolve().parents[1] / "bi" / "powerbi_project"
    data_dir = pbi_dir / "data"
    if not data_dir.exists():
        pytest.skip("Power BI Gold CSVs not exported")

    dim_grp = pd.read_csv(data_dir / "dim_testgroup.csv")
    dim_seg = pd.read_csv(data_dir / "dim_payer_segment.csv")
    dim_dec = pd.read_csv(data_dir / "dim_user_decile.csv")
    fact = pd.read_csv(data_dir / "fact_ab_experiment.csv")

    assert len(fact) == 404770
    assert fact["user_id"].is_unique
    assert fact["revenue"].sum() == 10557792
    assert set(fact["group_sk"]).issubset(set(dim_grp["group_sk"]))
    assert set(fact["segment_sk"]).issubset(set(dim_seg["segment_sk"]))
    assert set(fact["decile_sk"]).issubset(set(dim_dec["decile_sk"]))
    assert fact["is_whale"].sum() == 123
    assert fact["is_payer"].sum() == 3733


def test_pbir_visual_bindings_match_tmdl() -> None:
    pbi_dir = Path(__file__).resolve().parents[1] / "bi" / "powerbi_project"
    tmdl_tables = pbi_dir / "GamelyticsAB.SemanticModel" / "definition" / "tables"
    pages_dir = pbi_dir / "GamelyticsAB.Report" / "definition" / "pages"
    valid_cols, valid_msrs = _parse_tmdl_symbols(tmdl_tables)

    assert len(valid_cols) == 23
    assert len(valid_msrs) == 25

    visual_files = list(pages_dir.rglob("visual.json"))
    mobile_files = list(pages_dir.rglob("mobile.json"))
    assert len(visual_files) == 49
    assert len(mobile_files) == 49

    for mf in mobile_files:
        mdata = json.loads(mf.read_text(encoding="utf-8"))
        assert mdata["position"]["width"] <= 308
        assert mdata["position"]["x"] >= 0

    for vf in visual_files:
        data = json.loads(vf.read_text(encoding="utf-8"))
        assert "$schema" not in data.get("visual", {})
        shadows = data.get("visual", {}).get("visualContainerObjects", {}).get("dropShadow", [])
        if shadows:
            assert shadows[0]["properties"]["preset"]["expr"]["Literal"]["Value"] == "'BottomRight'"
        cols: set[tuple[str, str]] = set()
        msrs: set[tuple[str, str]] = set()
        _walk_bindings(data, cols, msrs)
        for c in cols:
            assert c in valid_cols, f"Missing Column {c} in {vf}"
        for m in msrs:
            assert m in valid_msrs, f"Missing Measure {m} in {vf}"
