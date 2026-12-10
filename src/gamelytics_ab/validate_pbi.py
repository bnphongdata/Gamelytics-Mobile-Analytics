"""Validate Power BI .pbip / PBIR JSON files against Microsoft schemas & TMDL bindings.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from jsonschema import Draft7Validator, Draft202012Validator, validators
from referencing import Registry, Resource


def _parse_tmdl_symbols(tmdl_tables_dir: Path) -> tuple[set[tuple[str, str]], set[tuple[str, str]]]:
    """Extract (table, column) and (table, measure) sets from exported TMDL files."""
    columns: set[tuple[str, str]] = set()
    measures: set[tuple[str, str]] = set()
    for tmdl_file in tmdl_tables_dir.glob("*.tmdl"):
        table_name = tmdl_file.stem
        for line in tmdl_file.read_text(encoding="utf-8").splitlines():
            m_col = re.match(r"^\tcolumn\s+'?([^'=]+?)'?\s*$", line)
            if m_col:
                columns.add((table_name, m_col.group(1).strip()))
                continue
            m_msr = re.match(r"^\tmeasure\s+'([^']+)'\s*=|^\tmeasure\s+([^\s=]+)\s*=", line)
            if m_msr:
                msr_name = (m_msr.group(1) or m_msr.group(2)).strip()
                measures.add((table_name, msr_name))
    return columns, measures


def _walk_bindings(obj: Any, found_cols: set[tuple[str, str]], found_msrs: set[tuple[str, str]]) -> None:
    if isinstance(obj, dict):
        if "Column" in obj and isinstance(obj["Column"], dict):
            col = obj["Column"]
            entity = col.get("Expression", {}).get("SourceRef", {}).get("Entity")
            prop = col.get("Property")
            if entity and prop:
                found_cols.add((entity, prop))
        if "Measure" in obj and isinstance(obj["Measure"], dict):
            msr = obj["Measure"]
            entity = msr.get("Expression", {}).get("SourceRef", {}).get("Entity")
            prop = msr.get("Property")
            if entity and prop:
                found_msrs.add((entity, prop))
        for v in obj.values():
            _walk_bindings(v, found_cols, found_msrs)
    elif isinstance(obj, list):
        for item in obj:
            _walk_bindings(item, found_cols, found_msrs)


def _fetch_schema_registry() -> tuple[dict[str, dict[str, Any]], Registry]:
    cache: dict[str, dict[str, Any]] = {}

    def retrieve(uri: str) -> Resource[Any]:
        if uri not in cache:
            req = urllib.request.Request(uri, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                cache[uri] = json.loads(resp.read().decode("utf-8"))
        return Resource.from_contents(cache[uri])

    registry: Registry[Any] = Registry(retrieve=retrieve)
    return cache, registry


def validate_pbip_project(pbi_dir: Path) -> dict[str, Any]:
    """Validate all PBIP/PBIR JSON schemas and TMDL Column/Measure bindings."""
    tmdl_tables = pbi_dir / "GamelyticsAB.SemanticModel" / "definition" / "tables"
    valid_cols, valid_msrs = _parse_tmdl_symbols(tmdl_tables)

    report_dir = pbi_dir / "GamelyticsAB.Report"
    json_files: list[Path] = [
        pbi_dir / "GamelyticsAB.pbip",
        pbi_dir / "GamelyticsAB.SemanticModel" / "definition.pbism",
        report_dir / "definition.pbir",
        report_dir / "definition" / "version.json",
        report_dir / "definition" / "report.json",
        report_dir / "definition" / "pages" / "pages.json",
    ]
    for p in (report_dir / "definition" / "pages").rglob("*.json"):
        if ".pbi" not in p.parts:
            json_files.append(p)

    cache, registry = _fetch_schema_registry()
    schema_errors: list[str] = []
    binding_errors: list[str] = []
    checked_files = 0
    checked_visuals = 0

    for jf in json_files:
        data = json.loads(jf.read_text(encoding="utf-8"))
        checked_files += 1
        schema_url = data.get("$schema")
        if not schema_url:
            schema_errors.append(f"{jf}: missing $schema")
            continue
        if schema_url not in cache:
            req = urllib.request.Request(schema_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                cache[schema_url] = json.loads(resp.read().decode("utf-8"))
        schema = cache[schema_url]
        cls = validators.validator_for(schema, default=Draft202012Validator)
        if "$schema" in schema and "draft-07" in schema["$schema"]:
            cls = Draft7Validator
        # Ensure relative $refs resolve against schema_url
        base_reg = registry.with_resource(schema_url, Resource.from_contents(schema))
        validator = cls(schema, registry=base_reg)
        for err in validator.iter_errors(data):
            # Ignore external relative ref lookup failures only if unresolvable, otherwise report
            schema_errors.append(f"{jf.name} ({jf.parent.name}): {err.message} at {list(err.path)}")

        if jf.name == "visual.json":
            checked_visuals += 1
            if "$schema" in data.get("visual", {}):
                schema_errors.append(f"{jf}: nested visual.$schema must not exist")
            cols_used: set[tuple[str, str]] = set()
            msrs_used: set[tuple[str, str]] = set()
            _walk_bindings(data, cols_used, msrs_used)
            for c in sorted(cols_used):
                if c not in valid_cols:
                    binding_errors.append(f"{jf}: missing Column {c[0]}[{c[1]}]")
            for m in sorted(msrs_used):
                if m not in valid_msrs:
                    binding_errors.append(f"{jf}: missing Measure {m[0]}[{m[1]}]")

    # Keep urljoin imported if needed for debugging
    _ = urljoin
    return {
        "checked_files": checked_files,
        "checked_visuals": checked_visuals,
        "tmdl_columns_count": len(valid_cols),
        "tmdl_measures_count": len(valid_msrs),
        "schema_errors": schema_errors,
        "binding_errors": binding_errors,
        "passed": len(schema_errors) == 0 and len(binding_errors) == 0,
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    res = validate_pbip_project(root / "bi" / "powerbi_project")
    print(json.dumps(res, indent=2, ensure_ascii=False))
    if not res["passed"]:
        raise SystemExit(1)
