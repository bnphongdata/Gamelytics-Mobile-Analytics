"""Generate .pbip, .pbism, and 3-page Deep Navy & Ice-Blue Bento PBIR 2.0.0 Report.

Matches the reference Sales Performance Dashboard (Deep Navy #0F325C header &
data bars, clean #FFFFFF Bento cards on #EDF2F9 ice canvas, BottomRight dropShadow,
and short, scannable labels with zero verbose clutter).

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any


def _lit(val: str) -> dict[str, Any]:
    return {"expr": {"Literal": {"Value": f"'{val}'"}}}


def _num(val: int | float) -> dict[str, Any]:
    return {"expr": {"Literal": {"Value": f"{val}D"}}}


def _int_lit(val: int) -> dict[str, Any]:
    return {"expr": {"Literal": {"Value": f"{val}L"}}}


def _bool(val: bool) -> dict[str, Any]:
    return {"expr": {"Literal": {"Value": "true" if val else "false"}}}


def _solid(hex_color: str) -> dict[str, Any]:
    return {"solid": {"color": _lit(hex_color)}}


def _column(entity: str, prop: str) -> dict[str, Any]:
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def _measure(entity: str, prop: str) -> dict[str, Any]:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def _proj_col(entity: str, prop: str, display: str | None = None) -> dict[str, Any]:
    p: dict[str, Any] = {
        "field": _column(entity, prop),
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": display or prop,
    }
    if display:
        p["displayName"] = display
    return p


def _proj_msr(entity: str, prop: str, display: str | None = None) -> dict[str, Any]:
    p: dict[str, Any] = {
        "field": _measure(entity, prop),
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": display or prop,
    }
    if display:
        p["displayName"] = display
    return p


def _bottom_right_shadow() -> list[dict[str, Any]]:
    return [
        {
            "properties": {
                "show": _bool(True),
                "color": _solid("#0F172A"),
                "preset": _lit("BottomRight"),
                "position": _lit("Outer"),
                "transparency": _num(86),
            }
        }
    ]


def _container_chrome(
    title: str | None = None,
    subtitle: str | None = None,
    title_color: str = "#0F325C",
    title_align: str = "center",
    title_size: float = 10.0,
    card_bg: str = "#FFFFFF",
    border_color: str = "#D4E1F0",
) -> dict[str, Any]:
    vco: dict[str, Any] = {
        "background": [{"properties": {"show": _bool(True), "color": _solid(card_bg), "transparency": _num(0)}}],
        "border": [
            {
                "properties": {
                    "show": _bool(True),
                    "color": _solid(border_color),
                    "radius": _num(16),
                    "width": _num(1),
                }
            }
        ],
        "dropShadow": _bottom_right_shadow(),
    }
    if title:
        vco["title"] = [
            {
                "properties": {
                    "show": _bool(True),
                    "text": _lit(title),
                    "fontColor": _solid(title_color),
                    "fontSize": _num(title_size),
                    "bold": _bool(True),
                    "fontFamily": _lit("Segoe UI Semibold"),
                    "alignment": _lit(title_align),
                }
            }
        ]
    if subtitle:
        vco["subTitle"] = [
            {
                "properties": {
                    "show": _bool(True),
                    "text": _lit(subtitle),
                    "fontColor": _solid("#64748B"),
                    "fontSize": _num(8.5),
                    "fontFamily": _lit("Segoe UI"),
                    "alignment": _lit(title_align),
                }
            }
        ]
    return vco


def _visual_shell(
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    tab_order: int,
    visual_body: dict[str, Any],
) -> dict[str, Any]:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": name,
        "position": {
            "x": x,
            "y": y,
            "z": z,
            "height": h,
            "width": w,
            "tabOrder": tab_order,
        },
        "visual": visual_body,
    }


def make_banner(
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    tab_order: int,
    title: str,
) -> dict[str, Any]:
    """Centered Deep Navy banner matching the top header of the reference dashboard."""
    return _visual_shell(
        name,
        x,
        y,
        w,
        h,
        z,
        tab_order,
        {
            "visualType": "textbox",
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {
                                    "horizontalTextAlignment": "center",
                                    "textRuns": [
                                        {
                                            "value": title,
                                            "textStyle": {
                                                "fontWeight": "bold",
                                                "fontSize": "15pt",
                                                "color": "#FFFFFF",
                                                "fontFamily": "Segoe UI Semibold",
                                            },
                                        }
                                    ],
                                }
                            ]
                        }
                    }
                ]
            },
            "visualContainerObjects": _container_chrome(
                card_bg="#0F325C",
                border_color="#0F325C",
            ),
        },
    )


def make_kpi_card(
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    tab_order: int,
    title: str,
    subtitle: str | None,
    entity: str,
    measure_name: str,
    value_size: float = 20.0,
) -> dict[str, Any]:
    proj = _proj_msr(entity, measure_name)
    proj["active"] = True
    return _visual_shell(
        name,
        x,
        y,
        w,
        h,
        z,
        tab_order,
        {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [proj]}}},
            "objects": {
                "labels": [
                    {
                        "properties": {
                            "color": _solid("#0F325C"),
                            "fontSize": _num(value_size),
                            "fontFamily": _lit("Segoe UI Semibold"),
                            "bold": _bool(True),
                            "labelDisplayUnits": _num(1),
                        }
                    }
                ],
                "categoryLabels": [{"properties": {"show": _bool(False)}}],
            },
            "visualContainerObjects": _container_chrome(
                title=title,
                subtitle=subtitle,
                title_color="#1E293B",
                title_align="center",
                title_size=9.5,
            ),
            "drillFilterOtherVisuals": True,
        },
    )


def make_slicer(
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    tab_order: int,
    title: str,
    entity: str,
    column_name: str,
) -> dict[str, Any]:
    proj = _proj_col(entity, column_name)
    proj["active"] = True
    return _visual_shell(
        name,
        x,
        y,
        w,
        h,
        z,
        tab_order,
        {
            "visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [proj]}}},
            "objects": {
                "data": [{"properties": {"mode": _lit("Dropdown")}}],
                "header": [{"properties": {"show": _bool(False)}}],
                "selection": [
                    {
                        "properties": {
                            "selectAllCheckboxEnabled": _bool(True),
                            "singleSelect": _bool(False),
                        }
                    }
                ],
                "items": [
                    {
                        "properties": {
                            "background": _solid("#EDF4FC"),
                            "fontColor": _solid("#0F325C"),
                            "fontSize": _num(9.5),
                            "fontFamily": _lit("Segoe UI Semibold"),
                        }
                    }
                ],
            },
            "visualContainerObjects": _container_chrome(
                title=title,
                title_color="#0F325C",
                title_align="left",
                title_size=9.5,
            ),
            "drillFilterOtherVisuals": True,
        },
    )


def make_chart(
    name: str,
    visual_type: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    tab_order: int,
    title: str,
    category_field: tuple[str, str, str],
    y_fields: list[tuple[str, str, str]],
    series_field: tuple[str, str, str] | None = None,
    show_legend: bool = False,
    legend_pos: str = "RightCenter",
    show_labels: bool = True,
) -> dict[str, Any]:
    cat_proj = _proj_col(category_field[0], category_field[1], category_field[2])
    cat_proj["active"] = True
    y_projs = [_proj_msr(e, m, d) for e, m, d in y_fields]
    for p in y_projs:
        p["active"] = True

    query_state: dict[str, Any] = {
        "Category": {"projections": [cat_proj]},
        "Y": {"projections": y_projs},
    }
    if series_field:
        s_proj = _proj_col(series_field[0], series_field[1], series_field[2])
        s_proj["active"] = True
        query_state["Series"] = {"projections": [s_proj]}

    objects: dict[str, Any] = {
        "labels": [
            {
                "properties": {
                    "show": _bool(show_labels),
                    "color": _solid("#1E293B"),
                    "fontSize": _num(8.5),
                    "fontFamily": _lit("Segoe UI Semibold"),
                    **(
                        {"labelPosition": _lit("OutsideEnd")}
                        if visual_type in {"clusteredBarChart", "clusteredColumnChart"}
                        else {}
                    ),
                }
            }
        ],
        "legend": [
            {
                "properties": {
                    "show": _bool(show_legend),
                    "position": _lit(legend_pos),
                    "fontSize": _num(8.5),
                    "labelColor": _solid("#334155"),
                }
            }
        ],
    }

    if visual_type in {"clusteredColumnChart", "clusteredBarChart", "lineChart"}:
        objects["categoryAxis"] = [
            {
                "properties": {
                    "showAxisTitle": _bool(False),
                    "labelColor": _solid("#475569"),
                    "fontSize": _num(8.5),
                }
            }
        ]
        objects["valueAxis"] = [
            {
                "properties": {
                    "showAxisTitle": _bool(False),
                    "gridlineShow": _bool(True),
                    "gridlineColor": _solid("#E2E8F0"),
                    "gridlineStyle": _lit("dashed"),
                    "labelColor": _solid("#64748B"),
                    "fontSize": _num(8.5),
                }
            }
        ]

    return _visual_shell(
        name,
        x,
        y,
        w,
        h,
        z,
        tab_order,
        {
            "visualType": visual_type,
            "query": {"queryState": query_state},
            "objects": objects,
            "visualContainerObjects": _container_chrome(
                title=title,
                title_color="#0F325C",
                title_align="center",
                title_size=10.0,
            ),
            "drillFilterOtherVisuals": True,
        },
    )


def make_table(
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    tab_order: int,
    title: str,
    columns: list[tuple[str, str, str]],
    measures: list[tuple[str, str, str]],
) -> dict[str, Any]:
    projs: list[dict[str, Any]] = []
    for e, c, d in columns:
        p = _proj_col(e, c, d)
        p["active"] = True
        projs.append(p)
    for e, m, d in measures:
        p = _proj_msr(e, m, d)
        p["active"] = True
        projs.append(p)

    return _visual_shell(
        name,
        x,
        y,
        w,
        h,
        z,
        tab_order,
        {
            "visualType": "tableEx",
            "query": {"queryState": {"Values": {"projections": projs}}},
            "objects": {
                "columnHeaders": [
                    {
                        "properties": {
                            "backColor": _solid("#FFFFFF"),
                            "fontColor": _solid("#0F325C"),
                            "fontSize": _num(9.5),
                            "fontFamily": _lit("Segoe UI Semibold"),
                        }
                    }
                ],
                "values": [
                    {
                        "properties": {
                            "fontColorPrimary": _solid("#1E293B"),
                            "backColorPrimary": _solid("#EDF4FC"),
                            "backColorSecondary": _solid("#DCE9F8"),
                            "fontSize": _num(8.5),
                        }
                    }
                ],
                "grid": [
                    {
                        "properties": {
                            "gridHorizontal": _bool(True),
                            "gridHorizontalColor": _solid("#FFFFFF"),
                            "gridVertical": _bool(True),
                            "gridVerticalColor": _solid("#FFFFFF"),
                            "rowPadding": _int_lit(4),
                        }
                    }
                ],
            },
            "visualContainerObjects": _container_chrome(
                title=title,
                title_color="#0F325C",
                title_align="center",
                title_size=10.0,
            ),
            "drillFilterOtherVisuals": True,
        },
    )


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def build_pbip_project(project_root: Path) -> Path:
    """Build full .pbip + .SemanticModel/definition.pbism + 3-page Deep Navy Bento PBIR."""
    pbi_dir = project_root / "bi" / "powerbi_project"
    report_dir = pbi_dir / "GamelyticsAB.Report"

    if report_dir.exists():
        shutil.rmtree(report_dir)

    _write_json(
        pbi_dir / "GamelyticsAB.pbip",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": "GamelyticsAB.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    _write_json(
        pbi_dir / "GamelyticsAB.SemanticModel" / "definition.pbism",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "4.2",
            "settings": {},
        },
    )
    _write_json(
        report_dir / "definition.pbir",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../GamelyticsAB.SemanticModel"}},
        },
    )

    # Deep Navy & Ice-Blue Bento Theme (matching reference image + BottomRight shadow)
    theme = {
        "name": "NavyIceBentoTheme",
        "dataColors": [
            "#0F325C",
            "#2E75B6",
            "#5B9BD5",
            "#9DC3E6",
            "#BDD7EE",
            "#64748B",
            "#1E4E8C",
            "#D97706",
        ],
        "background": "#EDF2F9",
        "foreground": "#1E293B",
        "tableAccent": "#2E75B6",
        "good": "#1A946F",
        "neutral": "#D97706",
        "bad": "#D3785D",
        "textClasses": {
            "title": {"fontFace": "Segoe UI Semibold", "color": "#0F325C", "fontSize": 10.0},
            "header": {"fontFace": "Segoe UI Semibold", "color": "#0F325C", "fontSize": 10.0},
            "label": {"fontFace": "Segoe UI", "color": "#64748B", "fontSize": 8.5},
            "callout": {"fontFace": "Segoe UI Semibold", "color": "#0F325C", "fontSize": 20},
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                    "border": [{"show": True, "color": {"solid": {"color": "#D4E1F0"}}, "radius": 16}],
                    "dropShadow": [
                        {
                            "show": True,
                            "color": {"solid": {"color": "#0F172A"}},
                            "preset": "BottomRight",
                            "position": "Outer",
                            "transparency": 86,
                        }
                    ],
                }
            }
        },
    }
    _write_json(
        report_dir / "StaticResources" / "RegisteredResources" / "NavyIceBentoTheme.json",
        theme,
    )

    def_dir = report_dir / "definition"
    _write_json(
        def_dir / "version.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
            "version": "2.0.0",
        },
    )
    _write_json(
        def_dir / "report.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/2.0.0/schema.json",
            "themeCollection": {
                "baseTheme": {
                    "name": "CY24SU10",
                    "reportVersionAtImport": "5.59",
                    "type": "SharedResources",
                },
                "customTheme": {
                    "name": "NavyIceBentoTheme.json",
                    "reportVersionAtImport": "5.59",
                    "type": "RegisteredResources",
                },
            },
            "resourcePackages": [
                {
                    "name": "SharedResources",
                    "type": "SharedResources",
                    "items": [
                        {
                            "name": "CY24SU10",
                            "path": "BaseThemes/CY24SU10.json",
                            "type": "BaseTheme",
                        }
                    ],
                },
                {
                    "name": "RegisteredResources",
                    "type": "RegisteredResources",
                    "items": [
                        {
                            "name": "NavyIceBentoTheme.json",
                            "path": "NavyIceBentoTheme.json",
                            "type": "CustomTheme",
                        }
                    ],
                },
            ],
            "settings": {"useStylableVisualContainerHeader": True},
        },
    )

    page_ids = ["pageOverview", "pageSensitivity", "pageScorecard", "pageMobile"]
    _write_json(
        def_dir / "pages" / "pages.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
            "pageOrder": page_ids,
            "activePageName": "pageOverview",
        },
    )

    def write_page(
        page_id: str,
        display_name: str,
        visuals: list[dict[str, Any]],
        mobile_positions: dict[str, dict[str, Any]] | None = None,
        width: int = 1280,
        height: int = 720,
        display_option: str = "FitToPage",
    ) -> None:
        p_dir = def_dir / "pages" / page_id
        _write_json(
            p_dir / "page.json",
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
                "name": page_id,
                "displayName": display_name,
                "displayOption": display_option,
                "height": height,
                "width": width,
                "objects": {
                    "background": [
                        {"properties": {"color": _solid("#EDF2F9"), "transparency": _num(0)}}
                    ]
                },
            },
        )
        for v in visuals:
            v_dir = p_dir / "visuals" / v["name"]
            _write_json(v_dir / "visual.json", v)
            if mobile_positions and v["name"] in mobile_positions:
                _write_json(
                    v_dir / "mobile.json",
                    {
                        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainerMobileState/2.0.0/schema.json",
                        "position": mobile_positions[v["name"]],
                    },
                )

    # =========================================================================
    # PAGE 1: TỔNG QUAN A/B TEST (Matches Reference Deep Navy Bento Grid + 3 Slicers)
    # =========================================================================
    p1_visuals = [
        # Top Header Row: Left Navy Banner + 3 Right Dropdown Slicers (y=12, h=60)
        make_banner(
            "p1_banner",
            x=16,
            y=12,
            w=660,
            h=60,
            z=100,
            tab_order=100,
            title="GAMELYTICS A/B TEST DASHBOARD",
        ),
        make_slicer(
            "p1_slicer_group",
            x=688,
            y=12,
            w=184,
            h=60,
            z=110,
            tab_order=110,
            title="Nhóm thử nghiệm",
            entity="dim_testgroup",
            column_name="group_name",
        ),
        make_slicer(
            "p1_slicer_segment",
            x=884,
            y=12,
            w=184,
            h=60,
            z=120,
            tab_order=120,
            title="Phân khúc",
            entity="dim_payer_segment",
            column_name="segment_short",
        ),
        make_slicer(
            "p1_slicer_decile",
            x=1080,
            y=12,
            w=184,
            h=60,
            z=130,
            tab_order=130,
            title="Phân vị ID",
            entity="dim_user_decile",
            column_name="decile_code",
        ),
        # Row 1: 4 Top KPI Cards (y=80, h=84, w=300 each, gutter=16)
        make_kpi_card(
            "p1_kpi_revenue",
            x=16,
            y=80,
            w=300,
            h=84,
            z=200,
            tab_order=200,
            title="TỔNG DOANH THU",
            subtitle="Nhóm A + Nhóm B",
            entity="fact_ab_experiment",
            measure_name="Total Revenue",
        ),
        make_kpi_card(
            "p1_kpi_payers",
            x=332,
            y=80,
            w=300,
            h=84,
            z=300,
            tab_order=300,
            title="NGƯỜI TRẢ PHÍ",
            subtitle="Tổng giao dịch mua",
            entity="fact_ab_experiment",
            measure_name="Paying Users",
        ),
        make_kpi_card(
            "p1_kpi_arpu",
            x=648,
            y=80,
            w=300,
            h=84,
            z=400,
            tab_order=400,
            title="ARPU TRUNG BÌNH",
            subtitle="Doanh thu / người dùng",
            entity="fact_ab_experiment",
            measure_name="ARPU",
        ),
        make_kpi_card(
            "p1_kpi_cr",
            x=964,
            y=80,
            w=300,
            h=84,
            z=500,
            tab_order=500,
            title="TỶ LỆ CHUYỂN ĐỔI",
            subtitle="Tỷ lệ trả phí",
            entity="fact_ab_experiment",
            measure_name="Conversion Rate",
        ),
        # Row 2: Middle 3 Charts (y=172, h=204, 3-col across 1248px)
        make_chart(
            "p1_chart_rev_deciles",
            "clusteredColumnChart",
            x=16,
            y=172,
            w=405,
            h=204,
            z=600,
            tab_order=600,
            title="DOANH THU THEO PHÂN VỊ ID",
            category_field=("dim_user_decile", "decile_code", "Phân vị"),
            y_fields=[("fact_ab_experiment", "Total Revenue", "Doanh thu")],
            show_legend=False,
            show_labels=False,
        ),
        make_chart(
            "p1_chart_cr_deciles",
            "lineChart",
            x=437,
            y=172,
            w=406,
            h=204,
            z=700,
            tab_order=700,
            title="CHUYỂN ĐỔI THEO PHÂN VỊ ID",
            category_field=("dim_user_decile", "decile_code", "Phân vị"),
            y_fields=[("fact_ab_experiment", "Conversion Rate", "Chuyển đổi")],
            series_field=("dim_testgroup", "group_name", "Nhóm"),
            show_legend=True,
            legend_pos="Top",
            show_labels=False,
        ),
        make_chart(
            "p1_chart_rev_donut",
            "donutChart",
            x=859,
            y=172,
            w=405,
            h=204,
            z=800,
            tab_order=800,
            title="TỶ TRỌNG DOANH THU",
            category_field=("dim_payer_segment", "segment_short", "Phân khúc"),
            y_fields=[("fact_ab_experiment", "Payer Tier Revenue", "Doanh thu")],
            show_legend=True,
            legend_pos="RightCenter",
            show_labels=True,
        ),
        # Row 3: Bottom 3 Visuals (y=384, h=212, 3-col across 1248px)
        make_chart(
            "p1_chart_payers_bar",
            "clusteredBarChart",
            x=16,
            y=384,
            w=398,
            h=212,
            z=900,
            tab_order=900,
            title="NGƯỜI TRẢ PHÍ THEO PHÂN KHÚC",
            category_field=("dim_payer_segment", "segment_short", "Phân khúc"),
            y_fields=[("fact_ab_experiment", "Payer Tier Users", "Người trả phí")],
            show_legend=False,
            show_labels=True,
        ),
        make_chart(
            "p1_chart_rev_segment",
            "clusteredColumnChart",
            x=428,
            y=384,
            w=398,
            h=212,
            z=1000,
            tab_order=1000,
            title="DOANH THU THEO PHÂN KHÚC",
            category_field=("dim_payer_segment", "segment_short", "Phân khúc"),
            y_fields=[("fact_ab_experiment", "Payer Tier Revenue", "Doanh thu")],
            show_legend=False,
            show_labels=True,
        ),
        make_table(
            "p1_table_segments",
            x=840,
            y=384,
            w=424,
            h=212,
            z=1100,
            tab_order=1100,
            title="CHI TIẾT PHÂN KHÚC",
            columns=[("dim_payer_segment", "segment_short", "Phân khúc")],
            measures=[
                ("fact_ab_experiment", "Total Users", "Users"),
                ("fact_ab_experiment", "Total Revenue", "Doanh thu"),
                ("fact_ab_experiment", "ARPU", "ARPU"),
            ],
        ),
        # Row 4: Bottom 5 Mini KPI Strip (y=604, h=100, w=240 each, gutter=12)
        make_kpi_card(
            "p1_foot_users",
            x=16,
            y=604,
            w=240,
            h=100,
            z=1200,
            tab_order=1200,
            title="TỔNG NGƯỜI DÙNG",
            subtitle="50/50 SRM đạt",
            entity="fact_ab_experiment",
            measure_name="Total Users",
            value_size=16.5,
        ),
        make_kpi_card(
            "p1_foot_whales",
            x=268,
            y=604,
            w=240,
            h=100,
            z=1300,
            tab_order=1300,
            title="TÀI KHOẢN VIP (>37K)",
            subtitle="89,4% doanh thu A",
            entity="fact_ab_experiment",
            measure_name="Whale Users",
            value_size=16.5,
        ),
        make_kpi_card(
            "p1_foot_arpu_nowhale",
            x=520,
            y=604,
            w=240,
            h=100,
            z=1400,
            tab_order=1400,
            title="ARPU (LOẠI VIP)",
            subtitle="Không tính 123 VIP",
            entity="fact_ab_experiment",
            measure_name="ARPU (Excl. Whales)",
            value_size=16.5,
        ),
        make_kpi_card(
            "p1_foot_arppu",
            x=772,
            y=604,
            w=240,
            h=100,
            z=1500,
            tab_order=1500,
            title="ARPPU TRUNG BÌNH",
            subtitle="Chi tiêu / người mua",
            entity="fact_ab_experiment",
            measure_name="ARPPU",
            value_size=16.5,
        ),
        make_kpi_card(
            "p1_foot_b_arpu",
            x=1024,
            y=604,
            w=240,
            h=100,
            z=1600,
            tab_order=1600,
            title="ARPU NHÓM B",
            subtitle="Nhóm thử nghiệm",
            entity="fact_ab_experiment",
            measure_name="Group B ARPU",
            value_size=16.5,
        ),
    ]
    p1_mobile = {
        "p1_banner": {"x": 8, "y": 8, "w": 308, "h": 48, "z": 100, "tabOrder": 100},
        "p1_slicer_group": {"x": 8, "y": 64, "w": 150, "h": 58, "z": 110, "tabOrder": 110},
        "p1_slicer_segment": {"x": 166, "y": 64, "w": 150, "h": 58, "z": 120, "tabOrder": 120},
        "p1_slicer_decile": {"x": 8, "y": 130, "w": 308, "h": 56, "z": 130, "tabOrder": 130},
        "p1_kpi_revenue": {"x": 8, "y": 194, "w": 308, "h": 76, "z": 200, "tabOrder": 200},
        "p1_kpi_payers": {"x": 8, "y": 278, "w": 150, "h": 76, "z": 300, "tabOrder": 300},
        "p1_kpi_cr": {"x": 166, "y": 278, "w": 150, "h": 76, "z": 400, "tabOrder": 400},
        "p1_kpi_arpu": {"x": 8, "y": 362, "w": 150, "h": 76, "z": 500, "tabOrder": 500},
        "p1_foot_whales": {"x": 166, "y": 362, "w": 150, "h": 76, "z": 600, "tabOrder": 600},
        "p1_chart_rev_segment": {"x": 8, "y": 446, "w": 308, "h": 190, "z": 700, "tabOrder": 700},
        "p1_chart_rev_donut": {"x": 8, "y": 644, "w": 308, "h": 190, "z": 800, "tabOrder": 800},
        "p1_chart_payers_bar": {"x": 8, "y": 842, "w": 308, "h": 180, "z": 900, "tabOrder": 900},
        "p1_chart_rev_deciles": {"x": 8, "y": 1030, "w": 308, "h": 180, "z": 1000, "tabOrder": 1000},
        "p1_chart_cr_deciles": {"x": 8, "y": 1218, "w": 308, "h": 180, "z": 1100, "tabOrder": 1100},
        "p1_table_segments": {"x": 8, "y": 1406, "w": 308, "h": 190, "z": 1200, "tabOrder": 1200},
        "p1_foot_users": {"x": 8, "y": 1604, "w": 150, "h": 72, "z": 1300, "tabOrder": 1300},
        "p1_foot_arpu_nowhale": {"x": 166, "y": 1604, "w": 150, "h": 72, "z": 1400, "tabOrder": 1400},
        "p1_foot_arppu": {"x": 8, "y": 1684, "w": 150, "h": 72, "z": 1500, "tabOrder": 1500},
        "p1_foot_b_arpu": {"x": 166, "y": 1684, "w": 150, "h": 72, "z": 1600, "tabOrder": 1600},
    }
    # Normalize w/h keys to width/height for schema
    p1_mobile_pos = {
        k: {
            "x": v["x"],
            "y": v["y"],
            "width": v["w"],
            "height": v["h"],
            "z": v["z"],
            "tabOrder": v["tabOrder"],
        }
        for k, v in p1_mobile.items()
    }
    write_page("pageOverview", "Tổng quan A/B Test", p1_visuals, mobile_positions=p1_mobile_pos)

    # =========================================================================
    # PAGE 2: PHÂN TÍCH VIP & ĐỘ NHẠY (Clean Navy Bento, Zero Verbose Text)
    # =========================================================================
    p2_visuals = [
        make_banner(
            "p2_banner",
            x=16,
            y=12,
            w=696,
            h=58,
            z=100,
            tab_order=100,
            title="PHÂN TÍCH VIP & ĐỘ NHẠY",
        ),
        make_slicer(
            "p2_slicer_group",
            x=724,
            y=12,
            w=172,
            h=58,
            z=200,
            tab_order=200,
            title="Nhóm",
            entity="dim_testgroup",
            column_name="group_name",
        ),
        make_slicer(
            "p2_slicer_segment",
            x=908,
            y=12,
            w=172,
            h=58,
            z=300,
            tab_order=300,
            title="Phân khúc",
            entity="dim_payer_segment",
            column_name="segment_short",
        ),
        make_slicer(
            "p2_slicer_decile",
            x=1092,
            y=12,
            w=172,
            h=58,
            z=400,
            tab_order=400,
            title="Phân vị ID",
            entity="dim_user_decile",
            column_name="decile_code",
        ),
        make_kpi_card(
            "p2_kpi_lift",
            x=16,
            y=82,
            w=300,
            h=88,
            z=500,
            tab_order=500,
            title="CHÊNH LỆCH ARPU (B VS A)",
            subtitle="Welch p = 0,533",
            entity="fact_ab_experiment",
            measure_name="ARPU Lift B vs A",
        ),
        make_kpi_card(
            "p2_kpi_arpu_a",
            x=332,
            y=82,
            w=300,
            h=88,
            z=600,
            tab_order=600,
            title="ARPU NHÓM A",
            subtitle="Gồm 123 VIP",
            entity="fact_ab_experiment",
            measure_name="Group A ARPU",
        ),
        make_kpi_card(
            "p2_kpi_arpu_nowhale",
            x=648,
            y=82,
            w=300,
            h=88,
            z=700,
            tab_order=700,
            title="ARPU (LOẠI 123 VIP)",
            subtitle="Nhóm phổ thông",
            entity="fact_ab_experiment",
            measure_name="ARPU (Excl. Whales)",
        ),
        make_kpi_card(
            "p2_kpi_arppu_nowhale",
            x=964,
            y=82,
            w=300,
            h=88,
            z=800,
            tab_order=800,
            title="ARPPU (LOẠI 123 VIP)",
            subtitle="B cao gấp 9,9x A",
            entity="fact_ab_experiment",
            measure_name="ARPPU (Excl. Whales)",
        ),
        make_chart(
            "p2_chart_arpu_sens",
            "clusteredBarChart",
            x=16,
            y=182,
            w=616,
            h=252,
            z=900,
            tab_order=900,
            title="ARPU: TOÀN MẪU VS LOẠI 123 VIP",
            category_field=("dim_testgroup", "group_name", "Nhóm"),
            y_fields=[
                ("fact_ab_experiment", "ARPU", "Toàn mẫu"),
                ("fact_ab_experiment", "ARPU (Excl. Whales)", "Loại 123 VIP"),
            ],
            show_legend=True,
            legend_pos="Top",
        ),
        make_chart(
            "p2_chart_arppu_sens",
            "clusteredColumnChart",
            x=648,
            y=182,
            w=616,
            h=252,
            z=1000,
            tab_order=1000,
            title="ARPPU: TOÀN MẪU VS LOẠI 123 VIP",
            category_field=("dim_testgroup", "group_name", "Nhóm"),
            y_fields=[
                ("fact_ab_experiment", "ARPPU", "Toàn mẫu"),
                ("fact_ab_experiment", "ARPPU (Excl. Whales)", "Loại 123 VIP"),
            ],
            show_legend=True,
            legend_pos="Top",
        ),
        make_chart(
            "p2_chart_rev_deciles_ab",
            "lineChart",
            x=16,
            y=446,
            w=1248,
            h=258,
            z=1100,
            tab_order=1100,
            title="DOANH THU NHÓM A VS NHÓM B QUA 10 PHÂN VỊ ID",
            category_field=("dim_user_decile", "decile_code", "Phân vị ID"),
            y_fields=[("fact_ab_experiment", "Total Revenue", "Doanh thu")],
            series_field=("dim_testgroup", "group_name", "Nhóm"),
            show_legend=True,
            legend_pos="Top",
            show_labels=False,
        ),
    ]
    p2_mobile_pos = {
        "p2_banner": {"x": 8, "y": 8, "width": 308, "height": 48, "z": 100, "tabOrder": 100},
        "p2_slicer_group": {"x": 8, "y": 64, "width": 150, "height": 58, "z": 200, "tabOrder": 200},
        "p2_slicer_segment": {"x": 166, "y": 64, "width": 150, "height": 58, "z": 300, "tabOrder": 300},
        "p2_slicer_decile": {"x": 8, "y": 130, "width": 308, "height": 56, "z": 400, "tabOrder": 400},
        "p2_kpi_lift": {"x": 8, "y": 194, "width": 150, "height": 76, "z": 500, "tabOrder": 500},
        "p2_kpi_arpu_a": {"x": 166, "y": 194, "width": 150, "height": 76, "z": 600, "tabOrder": 600},
        "p2_kpi_arpu_nowhale": {"x": 8, "y": 278, "width": 150, "height": 76, "z": 700, "tabOrder": 700},
        "p2_kpi_arppu_nowhale": {"x": 166, "y": 278, "width": 150, "height": 76, "z": 800, "tabOrder": 800},
        "p2_chart_arpu_sens": {"x": 8, "y": 362, "width": 308, "height": 210, "z": 900, "tabOrder": 900},
        "p2_chart_arppu_sens": {"x": 8, "y": 580, "width": 308, "height": 210, "z": 1000, "tabOrder": 1000},
        "p2_chart_rev_deciles_ab": {"x": 8, "y": 798, "width": 308, "height": 210, "z": 1100, "tabOrder": 1100},
    }
    write_page("pageSensitivity", "Phân tích VIP & Độ nhạy", p2_visuals, mobile_positions=p2_mobile_pos)

    # =========================================================================
    # PAGE 3: BẢNG CHI TIẾT & KIỂM ĐỊNH (Exploration Bowl)
    # =========================================================================
    p3_visuals = [
        make_banner(
            "p3_banner",
            x=16,
            y=12,
            w=696,
            h=58,
            z=100,
            tab_order=100,
            title="BẢNG ĐỐI SOÁT CHI TIẾT",
        ),
        make_slicer(
            "p3_slicer_group",
            x=724,
            y=12,
            w=172,
            h=58,
            z=200,
            tab_order=200,
            title="Nhóm",
            entity="dim_testgroup",
            column_name="group_name",
        ),
        make_slicer(
            "p3_slicer_segment",
            x=908,
            y=12,
            w=172,
            h=58,
            z=300,
            tab_order=300,
            title="Phân khúc",
            entity="dim_payer_segment",
            column_name="segment_short",
        ),
        make_slicer(
            "p3_slicer_decile",
            x=1092,
            y=12,
            w=172,
            h=58,
            z=400,
            tab_order=400,
            title="Phân vị ID",
            entity="dim_user_decile",
            column_name="decile_code",
        ),
        make_table(
            "p3_table_segments",
            x=16,
            y=82,
            w=1248,
            h=276,
            z=500,
            tab_order=500,
            title="TỔNG HỢP THEO NHÓM & PHÂN KHÚC",
            columns=[
                ("dim_testgroup", "group_name", "Nhóm"),
                ("dim_payer_segment", "segment_name", "Phân khúc"),
            ],
            measures=[
                ("fact_ab_experiment", "Total Users", "Người dùng"),
                ("fact_ab_experiment", "Paying Users", "Trả phí"),
                ("fact_ab_experiment", "Conversion Rate", "Tỷ lệ CĐ"),
                ("fact_ab_experiment", "Total Revenue", "Tổng doanh thu"),
                ("fact_ab_experiment", "Revenue Share %", "Tỷ trọng DT"),
                ("fact_ab_experiment", "ARPU", "ARPU"),
                ("fact_ab_experiment", "ARPPU", "ARPPU"),
                ("fact_ab_experiment", "Sample Guardrail", "Cỡ mẫu"),
            ],
        ),
        make_table(
            "p3_table_deciles",
            x=16,
            y=370,
            w=1248,
            h=334,
            z=600,
            tab_order=600,
            title="KIỂM TRA NGẪU NHIÊN HÓA THEO 10 PHÂN VỊ ID (D01–D10)",
            columns=[
                ("dim_user_decile", "decile_code", "Phân vị"),
                ("dim_user_decile", "uid_range", "Dải user_id"),
                ("dim_testgroup", "group_name", "Nhóm"),
            ],
            measures=[
                ("fact_ab_experiment", "Total Users", "Người dùng"),
                ("fact_ab_experiment", "Paying Users", "Trả phí"),
                ("fact_ab_experiment", "Whale Users", "Số VIP"),
                ("fact_ab_experiment", "Conversion Rate", "Tỷ lệ CĐ"),
                ("fact_ab_experiment", "Total Revenue", "Doanh thu"),
                ("fact_ab_experiment", "ARPU", "ARPU"),
                ("fact_ab_experiment", "Sample Guardrail", "Cỡ mẫu"),
            ],
        ),
    ]
    p3_mobile_pos = {
        "p3_banner": {"x": 8, "y": 8, "width": 308, "height": 48, "z": 100, "tabOrder": 100},
        "p3_slicer_group": {"x": 8, "y": 64, "width": 150, "height": 58, "z": 200, "tabOrder": 200},
        "p3_slicer_segment": {"x": 166, "y": 64, "width": 150, "height": 58, "z": 300, "tabOrder": 300},
        "p3_slicer_decile": {"x": 8, "y": 130, "width": 308, "height": 56, "z": 400, "tabOrder": 400},
        "p3_table_segments": {"x": 8, "y": 194, "width": 308, "height": 260, "z": 500, "tabOrder": 500},
        "p3_table_deciles": {"x": 8, "y": 462, "width": 308, "height": 320, "z": 600, "tabOrder": 600},
    }
    write_page("pageScorecard", "Bảng chi tiết & Kiểm định", p3_visuals, mobile_positions=p3_mobile_pos)

    # =========================================================================
    # PAGE 4: GIAO DIỆN MOBILE (Dedicated Portrait 390x1180 Phone Page)
    # =========================================================================
    p4_visuals = [
        make_banner(
            "m_banner",
            x=12,
            y=12,
            w=366,
            h=48,
            z=100,
            tab_order=100,
            title="GAMELYTICS MOBILE",
        ),
        make_slicer(
            "m_slicer_group",
            x=12,
            y=68,
            w=179,
            h=58,
            z=200,
            tab_order=200,
            title="Nhóm thử nghiệm",
            entity="dim_testgroup",
            column_name="group_name",
        ),
        make_slicer(
            "m_slicer_segment",
            x=199,
            y=68,
            w=179,
            h=58,
            z=300,
            tab_order=300,
            title="Phân khúc",
            entity="dim_payer_segment",
            column_name="segment_short",
        ),
        make_slicer(
            "m_slicer_decile",
            x=12,
            y=134,
            w=366,
            h=56,
            z=400,
            tab_order=400,
            title="Phân vị user_id",
            entity="dim_user_decile",
            column_name="decile_code",
        ),
        make_kpi_card(
            "m_kpi_revenue",
            x=12,
            y=198,
            w=366,
            h=78,
            z=500,
            tab_order=500,
            title="TỔNG DOANH THU",
            subtitle="Nhóm A + Nhóm B",
            entity="fact_ab_experiment",
            measure_name="Total Revenue",
            value_size=18.0,
        ),
        make_kpi_card(
            "m_kpi_cr",
            x=12,
            y=284,
            w=179,
            h=78,
            z=600,
            tab_order=600,
            title="TỶ LỆ CHUYỂN ĐỔI",
            subtitle="Tỷ lệ trả phí",
            entity="fact_ab_experiment",
            measure_name="Conversion Rate",
            value_size=17.0,
        ),
        make_kpi_card(
            "m_kpi_arpu",
            x=199,
            y=284,
            w=179,
            h=78,
            z=700,
            tab_order=700,
            title="ARPU TRUNG BÌNH",
            subtitle="Doanh thu / user",
            entity="fact_ab_experiment",
            measure_name="ARPU",
            value_size=17.0,
        ),
        make_kpi_card(
            "m_kpi_payers",
            x=12,
            y=370,
            w=179,
            h=78,
            z=800,
            tab_order=800,
            title="NGƯỜI TRẢ PHÍ",
            subtitle="Tổng giao dịch",
            entity="fact_ab_experiment",
            measure_name="Paying Users",
            value_size=17.0,
        ),
        make_kpi_card(
            "m_kpi_whales",
            x=199,
            y=370,
            w=179,
            h=78,
            z=900,
            tab_order=900,
            title="TÀI KHOẢN VIP",
            subtitle=">37k (89,4% A)",
            entity="fact_ab_experiment",
            measure_name="Whale Users",
            value_size=17.0,
        ),
        make_chart(
            "m_chart_rev_segment",
            "clusteredColumnChart",
            x=12,
            y=456,
            w=366,
            h=190,
            z=1000,
            tab_order=1000,
            title="DOANH THU THEO PHÂN KHÚC",
            category_field=("dim_payer_segment", "segment_short", "Phân khúc"),
            y_fields=[("fact_ab_experiment", "Payer Tier Revenue", "Doanh thu")],
            show_legend=False,
            show_labels=True,
        ),
        make_chart(
            "m_chart_rev_donut",
            "donutChart",
            x=12,
            y=654,
            w=366,
            h=190,
            z=1100,
            tab_order=1100,
            title="TỶ TRỌNG DOANH THU",
            category_field=("dim_payer_segment", "segment_short", "Phân khúc"),
            y_fields=[("fact_ab_experiment", "Payer Tier Revenue", "Doanh thu")],
            show_legend=True,
            legend_pos="Bottom",
            show_labels=True,
        ),
        make_chart(
            "m_chart_cr_deciles",
            "lineChart",
            x=12,
            y=852,
            w=366,
            h=190,
            z=1200,
            tab_order=1200,
            title="CHUYỂN ĐỔI THEO PHÂN VỊ ID",
            category_field=("dim_user_decile", "decile_code", "Phân vị"),
            y_fields=[("fact_ab_experiment", "Conversion Rate", "Chuyển đổi")],
            series_field=("dim_testgroup", "group_name", "Nhóm"),
            show_legend=True,
            legend_pos="Top",
            show_labels=False,
        ),
        make_table(
            "m_table_segments",
            x=12,
            y=1050,
            w=366,
            h=200,
            z=1300,
            tab_order=1300,
            title="CHI TIẾT PHÂN KHÚC",
            columns=[("dim_payer_segment", "segment_short", "Phân khúc")],
            measures=[
                ("fact_ab_experiment", "Total Users", "Users"),
                ("fact_ab_experiment", "Total Revenue", "Doanh thu"),
                ("fact_ab_experiment", "ARPU", "ARPU"),
            ],
        ),
    ]
    p4_mobile_pos = {
        "m_banner": {"x": 8, "y": 8, "width": 308, "height": 48, "z": 100, "tabOrder": 100},
        "m_slicer_group": {"x": 8, "y": 64, "width": 150, "height": 58, "z": 200, "tabOrder": 200},
        "m_slicer_segment": {"x": 166, "y": 64, "width": 150, "height": 58, "z": 300, "tabOrder": 300},
        "m_slicer_decile": {"x": 8, "y": 130, "width": 308, "height": 56, "z": 400, "tabOrder": 400},
        "m_kpi_revenue": {"x": 8, "y": 194, "width": 308, "height": 76, "z": 500, "tabOrder": 500},
        "m_kpi_cr": {"x": 8, "y": 278, "width": 150, "height": 76, "z": 600, "tabOrder": 600},
        "m_kpi_arpu": {"x": 166, "y": 278, "width": 150, "height": 76, "z": 700, "tabOrder": 700},
        "m_kpi_payers": {"x": 8, "y": 362, "width": 150, "height": 76, "z": 800, "tabOrder": 800},
        "m_kpi_whales": {"x": 166, "y": 362, "width": 150, "height": 76, "z": 900, "tabOrder": 900},
        "m_chart_rev_segment": {"x": 8, "y": 446, "width": 308, "height": 190, "z": 1000, "tabOrder": 1000},
        "m_chart_rev_donut": {"x": 8, "y": 644, "width": 308, "height": 190, "z": 1100, "tabOrder": 1100},
        "m_chart_cr_deciles": {"x": 8, "y": 842, "width": 308, "height": 190, "z": 1200, "tabOrder": 1200},
        "m_table_segments": {"x": 8, "y": 1040, "width": 308, "height": 200, "z": 1300, "tabOrder": 1300},
    }
    write_page(
        "pageMobile",
        "Giao diện Mobile",
        p4_visuals,
        mobile_positions=p4_mobile_pos,
        width=390,
        height=1262,
        display_option="FitToWidth",
    )

    return pbi_dir / "GamelyticsAB.pbip"


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    pbip_path = build_pbip_project(root)
    print(f"Built Power BI Project: {pbip_path}")
