"""Tạo báo cáo Word (.docx) phân tích thử nghiệm A/B cho lãnh đạo và đội sản phẩm.

Tác giả: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

NAVY = RGBColor(30, 58, 95)
TEAL = RGBColor(15, 118, 110)
CRIMSON = RGBColor(185, 28, 28)
DARK_TEXT = RGBColor(15, 23, 42)
MUTED_TEXT = RGBColor(100, 116, 139)


def _fmt_vi(val: float, decimals: int = 2, signed: bool = False) -> str:
    """Format numeric value using Vietnamese separators (dot thousands, comma decimals)."""
    prefix = "+" if signed and val > 0 else ""
    s = f"{val:,.{decimals}f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{prefix}{s}"


def _set_cell_bg(cell: Any, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(
    cell: Any, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110
) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def _add_styled_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]
        _set_cell_bg(cell, "1E3A5F")
        _set_cell_margins(cell)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(255, 255, 255)

    for i, row_vals in enumerate(rows):
        bg = "F8FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row_vals):
            cell = table.rows[i + 1].cells[j]
            _set_cell_bg(cell, bg)
            _set_cell_margins(cell)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            run = p.add_run(val)
            run.font.size = Pt(9.5)
            run.font.color.rgb = DARK_TEXT
            if j == 0:
                run.bold = True

    p_spacer = doc.add_paragraph()
    p_spacer.paragraph_format.space_after = Pt(4)


def _add_heading(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_heading(text, level=level)
    for run in p.runs:
        run.font.name = "Calibri"
        run.font.color.rgb = NAVY if level == 1 else DARK_TEXT
    p.paragraph_format.space_before = Pt(10 if level == 1 else 6)
    p.paragraph_format.space_after = Pt(4)


def _add_callout(
    doc: Document, title: str, body: str, bg_hex: str = "EFF6FF", accent: RGBColor = NAVY
) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    _set_cell_bg(cell, bg_hex)
    _set_cell_margins(cell, top=110, bottom=110, left=150, right=150)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    r_title = p.add_run(title + "\n")
    r_title.bold = True
    r_title.font.size = Pt(10.5)
    r_title.font.color.rgb = accent
    r_body = p.add_run(body)
    r_body.font.size = Pt(10)
    r_body.font.color.rgb = DARK_TEXT
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def _add_figure(doc: Document, img_path: Path, caption: str) -> None:
    if not img_path.exists():
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    run = p_img.add_run()
    run.add_picture(str(img_path), width=Inches(6.4))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    r_cap = p_cap.add_run(caption)
    r_cap.italic = True
    r_cap.font.size = Pt(9)
    r_cap.font.color.rgb = MUTED_TEXT


def build_vietnamese_docx(summary: dict[str, Any], figures_dir: Path, out_path: Path) -> Path:
    """Create executive-ready Vietnamese DOCX report."""
    doc = Document()
    doc.core_properties.author = "Bùi Nhất Phong (bnphongdata)"
    doc.core_properties.title = "Báo Cáo Phân Tích Thử Nghiệm A/B Gamelytics Mobile Analytics"

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10.5)
    normal_style.font.color.rgb = DARK_TEXT

    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

        header_p = section.header.paragraphs[0]
        header_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = header_p.add_run(
            "Gamelytics Mobile Analytics | Đánh giá thử nghiệm A/B | Tác giả: Bùi Nhất Phong"
        )
        hr.font.size = Pt(8.5)
        hr.font.color.rgb = MUTED_TEXT

        footer_p = section.footer.paragraphs[0]
        footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fr = footer_p.add_run("Bùi Nhất Phong (bnphongdata)")
        fr.font.size = Pt(8.5)
        fr.font.color.rgb = MUTED_TEXT

    kpis = summary["kpis"]
    ga = kpis["group_a"]
    gb = kpis["group_b"]
    ht_cr = summary["hypothesis_tests"]["conversion_rate"]
    ht_arpu = summary["hypothesis_tests"]["arpu_all_users"]
    ht_arppu = summary["hypothesis_tests"]["arppu_payers_only"]
    sens = summary["sensitivity"]
    no_w = sens["without_a_whales"]
    p99_w = sens["winsorize_p99_payers"]
    split_h = sens["split_half_uid_parity"]
    bridge = sens["whale_sensitivity_bridge"]
    pa_std = summary["distributions"]["payers_a_standard"]
    pa_whl = summary["distributions"]["payers_a_whale"]
    pb_dist = summary["distributions"]["payers_b"]
    srm = summary["experiment_validity"]["srm_50_50"]
    audit = summary["data_audit"]

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_after = Pt(2)
    rt = p_title.add_run("BÁO CÁO PHÂN TÍCH THỬ NGHIỆM A/B: GAMELYTICS MOBILE ANALYTICS")
    rt.bold = True
    rt.font.size = Pt(15)
    rt.font.color.rgb = NAVY

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_after = Pt(10)
    rs = p_sub.add_run(
        f"Quy mô: {_fmt_vi(audit['raw_rows'], 0)} người dùng "
        f"(Nhóm A: {_fmt_vi(ga['users'], 0)} | Nhóm B: {_fmt_vi(gb['users'], 0)})  |  "
        "Tác giả: Bùi Nhất Phong (bnphongdata)"
    )
    rs.font.size = Pt(10)
    rs.font.color.rgb = MUTED_TEXT

    # 1. Tóm tắt kết quả & Khuyến nghị chính
    _add_heading(doc, "1. Tóm Tắt Kết Quả & Khuyến Nghị Chính", level=1)
    _add_callout(
        doc,
        "KHUYẾN NGHỊ: TẠM HOÃN TRIỂN KHAI ĐẠI TRÀ NHÓM B, XÁC MINH GẤP 123 TÀI KHOẢN VIP Ở NHÓM A",
        (
            f"Nhóm B có tổng doanh thu cao hơn Nhóm A ({_fmt_vi(gb['total_revenue'], 0)} so với "
            f"{_fmt_vi(ga['total_revenue'], 0)}, ARPU tăng {_fmt_vi(ht_arpu['welch_t']['rel_lift_pct'], 2, True)}%), "
            f"nhưng mức chênh lệch này chưa có ý nghĩa thống kê (Welch p = {_fmt_vi(ht_arpu['welch_t']['p_value'], 3)}; "
            f"Bootstrap 95% CI: [{_fmt_vi(ht_arpu['bootstrap_5000_mean_diff']['ci_low'], 2)}; "
            f"{_fmt_vi(ht_arpu['bootstrap_5000_mean_diff']['ci_high'], 2, True)}]). "
            f"Ở chiều ngược lại, tỷ lệ chuyển đổi trả phí ở Nhóm B giảm {_fmt_vi(abs(ht_cr['diff_pp']), 3)} điểm % "
            f"(p = {_fmt_vi(ht_cr['p_value'], 3)}).\n\n"
            f"Nguyên nhân nằm ở cấu trúc chi tiêu cực đoan tại Nhóm A: chỉ {_fmt_vi(ga['whale_payers_count'], 0)} tài khoản VIP "
            f"({_fmt_vi(ga['whale_payers_user_share_pct'], 2)}% người dùng A) chi từ {_fmt_vi(pa_whl['min'], 0)} đến "
            f"{_fmt_vi(pa_whl['max'], 0)} đã tạo tới {_fmt_vi(ga['whale_payers_rev_share_pct'], 1)}% tổng doanh thu Nhóm A "
            f"({_fmt_vi(ga['whale_payers_revenue'], 0)}). Trong khi đó, Nhóm B có {_fmt_vi(gb['payers'], 0)} người trả phí "
            f"chi tiêu đều trong dải {_fmt_vi(pb_dist['min'], 0)}-{_fmt_vi(pb_dist['max'], 0)} (gấp gần 10 lần nhóm phổ thông A), "
            f"nhưng hoàn toàn vắng bóng giao dịch trên {_fmt_vi(pb_dist['max'], 0)}. "
            f"Chỉ cần Nhóm A phát sinh thêm {bridge['break_even_whales_to_flip_result']} tài khoản VIP là toàn bộ lợi thế "
            f"{_fmt_vi(bridge['net_total_rev_diff_b_minus_a'], 0, True)} của Nhóm B bị xóa sạch."
        ),
        bg_hex="FEF2F2",
        accent=CRIMSON,
    )

    # 2. Chất lượng dữ liệu & Thiết kế thí nghiệm
    _add_heading(doc, "2. Chất Lượng Dữ Liệu & Tính Hợp Lệ Thí Nghiệm", level=1)
    doc.add_paragraph(
        f"Tệp ab_test.csv chứa {_fmt_vi(audit['raw_rows'], 0)} dòng tương ứng {_fmt_vi(audit['unique_users'], 0)} người dùng duy nhất "
        f"(user_id liên tục từ {_fmt_vi(audit['user_id_min'], 0)} đến {_fmt_vi(audit['user_id_max'], 0)}). "
        f"Dữ liệu không có giá trị trống, không trùng lặp ID, không có người dùng ở cả hai nhóm và không có giao dịch âm. "
        f"Tổng doanh thu khớp tuyệt đối trước và sau chuẩn hóa bằng cả Python lẫn DuckDB SQL ở mức "
        f"{_fmt_vi(audit['total_revenue_clean'], 0)} đơn vị."
    )
    _add_styled_table(
        doc,
        ["Hạng mục kiểm tra", "Kết quả đo được", "Ngưỡng chuẩn", "Đánh giá"],
        [
            [
                "Kiểm tra SRM (tỷ lệ chia 50/50)",
                f"A: {_fmt_vi(ga['users'], 0)} (49,93%) | B: {_fmt_vi(gb['users'], 0)} (50,07%), p = {_fmt_vi(srm['p_value'], 3)}",
                "p > 0,01",
                "Đạt, chia lưu lượng cân bằng",
            ],
            [
                "Cân bằng theo 10 phân vị ID",
                f"Chi-square = {_fmt_vi(summary['experiment_validity']['decile_traffic_balance_chi2'], 2)}, "
                f"p = {_fmt_vi(summary['experiment_validity']['decile_traffic_balance_p_value'], 3)}",
                "p > 0,05",
                "Đạt, không lệch theo dải ID",
            ],
            [
                "Phân bố 123 VIP qua 10 phân vị ID",
                f"Rải từ 4 đến 21 VIP mỗi phân vị, p = {_fmt_vi(summary['experiment_validity']['whale_decile_uniformity_p_value'], 3)}",
                "p > 0,05",
                "Đạt, không phải lỗi 1 cụm ID",
            ],
            [
                "Đối chiếu chéo DuckDB SQL vs Python",
                f"Chênh lệch tối đa = {_fmt_vi(summary['sql_cross_validation']['max_numeric_diff'], 1)}",
                "Sai lệch = 0",
                "Đạt, khớp tuyệt đối",
            ],
        ],
    )

    # 3. Kết quả kiểm định chỉ số chính
    _add_heading(doc, "3. So Sánh Chỉ Số Chính & Kiểm Định Thống Kê", level=1)
    _add_styled_table(
        doc,
        ["Chỉ số", "Nhóm A (Đối chứng)", "Nhóm B (Thử nghiệm)", "Chênh lệch (B - A)", "Kiểm định & Độ lớn tác động"],
        [
            [
                "Số người dùng",
                _fmt_vi(ga["users"], 0),
                _fmt_vi(gb["users"], 0),
                _fmt_vi(gb["users"] - ga["users"], 0, True),
                f"SRM p = {_fmt_vi(srm['p_value'], 3)}",
            ],
            [
                "Số người trả phí",
                _fmt_vi(ga["payers"], 0),
                _fmt_vi(gb["payers"], 0),
                _fmt_vi(gb["payers"] - ga["payers"], 0),
                f"A gồm {_fmt_vi(ga['standard_payers_count'], 0)} phổ thông + {_fmt_vi(ga['whale_payers_count'], 0)} VIP",
            ],
            [
                "Tỷ lệ chuyển đổi (CR)",
                f"{_fmt_vi(ga['conversion_rate_pct'], 3)}%",
                f"{_fmt_vi(gb['conversion_rate_pct'], 3)}%",
                f"{_fmt_vi(ht_cr['diff_pp'], 3, True)} điểm % ({_fmt_vi(ht_cr['relative_lift_pct'], 2)}%)",
                f"z = {_fmt_vi(ht_cr['z_statistic'], 2)}, p = {_fmt_vi(ht_cr['p_value'], 3)} (Có ý nghĩa)",
            ],
            [
                "Tổng doanh thu",
                _fmt_vi(ga["total_revenue"], 0),
                _fmt_vi(gb["total_revenue"], 0),
                f"{_fmt_vi(bridge['net_total_rev_diff_b_minus_a'], 0, True)} (+5,56%)",
                "Chưa đủ tin cậy thống kê",
            ],
            [
                "ARPU (Doanh thu / người dùng)",
                f"{_fmt_vi(ga['arpu'], 2)} (SD: {_fmt_vi(summary['distributions']['all_users_a']['std'], 1)})",
                f"{_fmt_vi(gb['arpu'], 2)} (SD: {_fmt_vi(summary['distributions']['all_users_b']['std'], 1)})",
                f"{_fmt_vi(ht_arpu['welch_t']['diff_b_minus_a'], 2, True)} ({_fmt_vi(ht_arpu['welch_t']['rel_lift_pct'], 2, True)}%)",
                f"Welch p = {_fmt_vi(ht_arpu['welch_t']['p_value'], 3)}; Boot CI [{_fmt_vi(ht_arpu['bootstrap_5000_mean_diff']['ci_low'], 2)}; {_fmt_vi(ht_arpu['bootstrap_5000_mean_diff']['ci_high'], 2, True)}]",
            ],
            [
                "ARPPU Trung bình (người trả phí)",
                _fmt_vi(ga["arppu"], 2),
                _fmt_vi(gb["arppu"], 2),
                f"{_fmt_vi(ht_arppu['welch_t']['diff_b_minus_a'], 2, True)} (+{_fmt_vi(ht_arppu['welch_t']['rel_lift_pct'], 2)}%)",
                f"Welch p = {_fmt_vi(ht_arppu['welch_t']['p_value'], 3)}; Boot CI [{_fmt_vi(ht_arppu['bootstrap_5000_mean_diff']['ci_low'], 1)}; {_fmt_vi(ht_arppu['bootstrap_5000_mean_diff']['ci_high'], 1, True)}]",
            ],
            [
                "ARPPU Trung vị & IQR",
                f"{_fmt_vi(summary['distributions']['payers_a']['median'], 0)} (IQR: {_fmt_vi(summary['distributions']['payers_a']['iqr'], 0)})",
                f"{_fmt_vi(summary['distributions']['payers_b']['median'], 0)} (IQR: {_fmt_vi(summary['distributions']['payers_b']['iqr'], 0)})",
                _fmt_vi(ht_arppu["bootstrap_5000_median_diff"]["observed_diff_b_minus_a"], 0, True),
                f"Mann-Whitney p < 0,001; Cliff |delta| = {_fmt_vi(abs(ht_arppu['mann_whitney']['cliffs_delta']), 3)} (Lớn)",
            ],
        ],
    )
    _add_figure(
        doc,
        figures_dir / "fig1_kpi_and_conversion.png",
        "Hình 1: So sánh ARPU (trái) và tỷ lệ chuyển đổi trả phí kèm khoảng tin cậy Wilson 95% (phải).",
    )

    # 4. Cấu trúc phân phối & Kiểm chứng độ nhạy
    _add_heading(doc, "4. Phân Tích Phân Phối Ẩn, Rủi Ro Tập Trung & Độ Nhạy", level=1)
    doc.add_paragraph(
        f"Trong Nhóm A, toàn bộ {_fmt_vi(ga['payers'], 0)} người trả phí bị chia thành hai vùng rời rạc với khoảng trống tuyệt đối "
        f"từ {_fmt_vi(pa_std['max'], 0)} đến {_fmt_vi(pa_whl['min'], 0)}: {_fmt_vi(ga['standard_payers_count'], 0)} người phổ thông "
        f"chi từ {_fmt_vi(pa_std['min'], 0)} đến {_fmt_vi(pa_std['max'], 0)} (trung vị {_fmt_vi(pa_std['median'], 0)}, tổng "
        f"{_fmt_vi(ga['standard_payers_revenue'], 0)} hay {_fmt_vi(ga['standard_payers_rev_share_pct'], 1)}% doanh thu A) và "
        f"{_fmt_vi(ga['whale_payers_count'], 0)} VIP chi {_fmt_vi(pa_whl['min'], 0)} đến {_fmt_vi(pa_whl['max'], 0)} (trung vị "
        f"{_fmt_vi(pa_whl['median'], 0)}, tổng {_fmt_vi(ga['whale_payers_revenue'], 0)} hay {_fmt_vi(ga['whale_payers_rev_share_pct'], 1)}% "
        f"doanh thu A). Hệ số bất bình đẳng Gini trong nhóm trả phí A lên tới {_fmt_vi(summary['distributions']['payers_a']['gini'], 3)}, "
        f"so với mức đồng đều {_fmt_vi(pb_dist['gini'], 3)} ở Nhóm B."
    )
    _add_styled_table(
        doc,
        ["Kịch bản độ nhạy", "ARPU A", "ARPU B", "Chênh lệch (B - A)", "p-value & Kết luận"],
        [
            [
                "Toàn bộ dữ liệu (Gốc)",
                _fmt_vi(ga["arpu"], 2),
                _fmt_vi(gb["arpu"], 2),
                f"{_fmt_vi(ht_arpu['welch_t']['diff_b_minus_a'], 2, True)} ({_fmt_vi(ht_arpu['welch_t']['rel_lift_pct'], 2, True)}%)",
                f"p = {_fmt_vi(ht_arpu['welch_t']['p_value'], 3)} (Chưa đủ tin cậy)",
            ],
            [
                "Loại trừ 123 VIP ở Nhóm A",
                _fmt_vi(no_w["arpu_a_remaining"], 2),
                _fmt_vi(gb["arpu"], 2),
                f"{_fmt_vi(no_w['arpu_welch']['diff_b_minus_a'], 2, True)} ({_fmt_vi(no_w['arpu_welch']['rel_lift_pct'], 1, True)}%)",
                "p < 0,001 (B thắng áp đảo; CR hòa 0,894% vs 0,891%)",
            ],
            [
                "Chặn trần P99 người trả phí",
                _fmt_vi(p99_w["arpu_welch"]["mean_a"], 2),
                _fmt_vi(p99_w["arpu_welch"]["mean_b"], 2),
                f"{_fmt_vi(p99_w['arpu_welch']['diff_b_minus_a'], 2, True)} ({_fmt_vi(p99_w['arpu_welch']['rel_lift_pct'], 2, True)}%)",
                f"p = {_fmt_vi(p99_w['arpu_welch']['p_value'], 3)} (Chặn P99 không xóa được cụm 6,4% VIP)",
            ],
            [
                "Chẻ đôi user_id lẻ / chẵn",
                f"{_fmt_vi(split_h['odd_uid_arpu_a'], 2)} / {_fmt_vi(split_h['even_uid_arpu_a'], 2)}",
                f"{_fmt_vi(split_h['odd_uid_arpu_b'], 2)} / {_fmt_vi(split_h['even_uid_arpu_b'], 2)}",
                "Nhất quán cả 2 nửa mẫu",
                f"p = {_fmt_vi(split_h['odd_uid_welch_p'], 3)} và {_fmt_vi(split_h['even_uid_welch_p'], 3)}",
            ],
        ],
    )

    _add_figure(
        doc,
        figures_dir / "fig2_payer_bimodal_chasm.png",
        "Hình 2: Khoảng trống chi tiêu tuyệt đối (401 - 37.292) ở Nhóm A và sự dịch chuyển phân khúc sang 2.000 - 4.000 ở Nhóm B.",
    )
    _add_figure(
        doc,
        figures_dir / "fig3_lorenz_and_revenue_mix.png",
        "Hình 3: Đường cong Lorenz (trái) và tỷ trọng đóng góp doanh thu (phải) phản ánh 89,4% doanh thu Nhóm A phụ thuộc 123 VIP.",
    )
    _add_figure(
        doc,
        figures_dir / "fig4_sensitivity_and_deciles.png",
        "Hình 4: Độ nhạy ARPU khi loại 123 VIP (trái) và kiểm tra tính ngẫu nhiên hóa qua 10 phân vị ID (phải).",
    )

    # 5. Kết luận & Những việc cần làm
    _add_heading(doc, "5. Kết Luận & Những Việc Cần Làm", level=1)
    _add_styled_table(
        doc,
        ["Hành động ưu tiên", "Người phụ trách", "Thời hạn", "Kết quả mong đợi / Tiêu chí chốt"],
        [
            [
                "1. Kiểm tra log thanh toán (IAP/Billing) của 123 user_id VIP vùng 37.293-37.433 ở Nhóm A",
                "Data Engineering & Payment Ops",
                "Trong 48 giờ tới",
                "Xác định 123 VIP là đơn hàng thật hay lỗi ghi nhận/tiền tệ",
            ],
            [
                "2. Kiểm tra giao diện cửa hàng Nhóm B xem có vô tình ẩn hoặc giới hạn gói nạp > 4.000 hay không",
                "Product Manager & Client Dev",
                "Trong 3 ngày tới",
                "Đảm bảo người chi tiêu lớn vẫn có gói nạp phù hợp ở cấu trúc giá B",
            ],
            [
                "3. Triển khai giữ lại có kiểm soát (Holdout 10-15%) sau khi xử lý xong gói VIP",
                "Growth & Product Analytics",
                "Chu kỳ 1-2 tuần tiếp theo",
                "Đo nhân quả sạch cả hai mục tiêu: giữ doanh thu VIP và nâng ARPU phổ thông",
            ],
        ],
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        doc.save(out_path)
        return out_path
    except PermissionError:
        alt_path = out_path.with_name(out_path.stem + "_v2" + out_path.suffix)
        doc.save(alt_path)
        return alt_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    summary_path = root / "reports" / "outputs" / "metrics_summary.json"
    summary_data = json.loads(summary_path.read_text(encoding="utf-8"))
    saved = build_vietnamese_docx(
        summary_data,
        root / "reports" / "figures",
        root / "reports" / "Bao_Cao_Phan_Tich_AB_Test_Gamelytics_VI.docx",
    )
    print(f"Saved report: {saved}")
