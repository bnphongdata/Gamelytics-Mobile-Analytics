"""Generate concise Vietnamese executive DOCX report for Gamelytics A/B test.

Author: Bùi Nhất Phong (bnphongdata)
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


def _set_cell_bg(cell: Any, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell: Any, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110) -> None:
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

    # Header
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

    # Body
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


def _add_callout(doc: Document, title: str, body: str, bg_hex: str = "EFF6FF", accent: RGBColor = NAVY) -> None:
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
    doc.core_properties.title = "Báo Cáo Phân Tích Thử Nghiệm A/B — Gamelytics Mobile Analytics"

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
        hr = header_p.add_run("Gamelytics Mobile Analytics | Đánh giá A/B Test | Tác giả: Bùi Nhất Phong")
        hr.font.size = Pt(8.5)
        hr.font.color.rgb = MUTED_TEXT

        footer_p = section.footer.paragraphs[0]
        footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fr = footer_p.add_run("Bùi Nhất Phong (bnphongdata) — Phân tích dữ liệu & Kiểm định thống kê")
        fr.font.size = Pt(8.5)
        fr.font.color.rgb = MUTED_TEXT

    # Title block
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_after = Pt(2)
    rt = p_title.add_run("BÁO CÁO PHÂN TÍCH THỬ NGHIỆM A/B — GAMELYTICS MOBILE ANALYTICS")
    rt.bold = True
    rt.font.size = Pt(15)
    rt.font.color.rgb = NAVY

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_after = Pt(10)
    rs = p_sub.add_run(
        "Quy mô: 404.770 người dùng (Nhóm A: 202.103 | Nhóm B: 202.667)  •  Tác giả: Bùi Nhất Phong (bnphongdata)"
    )
    rs.font.size = Pt(10)
    rs.font.color.rgb = MUTED_TEXT

    kpis = summary["kpis"]
    ga = kpis["group_a"]
    gb = kpis["group_b"]
    ht_cr = summary["hypothesis_tests"]["conversion_rate"]
    ht_arpu = summary["hypothesis_tests"]["arpu_all_users"]
    ht_arppu = summary["hypothesis_tests"]["arppu_payers_only"]
    sens = summary["sensitivity"]
    no_w = sens["without_a_whales"]
    bridge = sens["whale_sensitivity_bridge"]

    # 1. Executive Summary
    _add_heading(doc, "1. Tóm Tắt Điều Hành (Executive Summary)", level=1)
    _add_callout(
        doc,
        "KHUYẾN NGHỊ CHÍNH: CHƯA TRIỂN KHAI ĐẠI TRÀ PHƯƠNG ÁN B — CẦN KIỂM TRA 123 TÀI KHOẢN VIP Ở NHÓM A",
        (
            f"Nhìn bề mặt, Nhóm B mang lại tổng doanh thu cao hơn ({gb['total_revenue']:,.0f} so với {ga['total_revenue']:,.0f}, "
            f"+{ht_arpu['welch_t']['rel_lift_pct']:.2f}% ARPU), nhưng mức chênh lệch này KHÔNG có ý nghĩa thống kê "
            f"(Welch p = {ht_arpu['welch_t']['p_value']:.3f}; Bootstrap 95% CI: [{ht_arpu['bootstrap_5000_mean_diff']['ci_low']:+.2f}; "
            f"{ht_arpu['bootstrap_5000_mean_diff']['ci_high']:+.2f}]). Ngược lại, tỷ lệ chuyển đổi trả phí của Nhóm B giảm "
            f"{abs(ht_cr['diff_pp']):.3f} điểm % (p = {ht_cr['p_value']:.3f}).\n\n"
            f"Nguyên nhân gốc rễ nằm ở cấu trúc chi tiêu cực đoan của Nhóm A: chỉ 123 tài khoản VIP (0,06% người dùng nhóm A) "
            f"chi từ 37.293–37.433 đã tạo tới 89,4% tổng doanh thu Nhóm A (4,59M). Trong khi đó, Nhóm B có đúng 1.805 người trả phí "
            f"chi tiêu đều trong khung 2.000–4.000 (gấp ~10 lần nhóm phổ thông A nhưng hoàn toàn vắng bóng nhóm 37k). "
            f"Chỉ cần nhóm A phát sinh thêm {bridge['break_even_whales_to_flip_result']} tài khoản VIP là toàn bộ lợi thế "
            f"+{bridge['net_total_rev_diff_b_minus_a']:,.0f} của Nhóm B sẽ bị xóa sạch."
        ),
        bg_hex="FEF2F2",
        accent=CRIMSON,
    )

    # 2. Data Quality & Experiment Validity
    _add_heading(doc, "2. Kiểm Tra Độ Tin Cậy Dữ Liệu & Thiết Kế Thí Nghiệm", level=1)
    srm = summary["experiment_validity"]["srm_50_50"]
    audit = summary["data_audit"]
    doc.add_paragraph(
        f"Tập dữ liệu ab_test.csv gồm {audit['raw_rows']:,} dòng tương ứng đúng {audit['unique_users']:,} người dùng duy nhất "
        f"(user_id liên tục từ {audit['user_id_min']:,} đến {audit['user_id_max']:,}), không có giá trị trống, không trùng lặp ID, "
        f"không có người dùng bị gán chéo nhóm và không có doanh thu âm. Tổng doanh thu trước và sau kiểm tra khớp tuyệt đối ở mức "
        f"{audit['total_revenue_clean']:,.0f}."
    )
    _add_styled_table(
        doc,
        ["Kiểm tra hợp lệ thí nghiệm", "Kết quả đo được", "Ngưỡng chuẩn", "Đánh giá"],
        [
            [
                "Sample Ratio Mismatch (SRM 50/50)",
                f"A: {ga['users']:,} (49,93%) | B: {gb['users']:,} (50,07%), p = {srm['p_value']:.3f}",
                "p > 0,01",
                "ĐẠT — Chia lưu lượng cân bằng",
            ],
            [
                "Phân bổ đều theo 10 phân vị user_id",
                f"Chi-square = {summary['experiment_validity']['decile_traffic_balance_chi2']:.2f}, p = {summary['experiment_validity']['decile_traffic_balance_p_value']:.3f}",
                "p > 0,05",
                "ĐẠT — Không bị lệch theo thứ tự ID",
            ],
            [
                "Phân bổ 123 VIP Nhóm A qua 10 phân vị ID",
                f"Rải từ 4–21 VIP/phân vị, p = {summary['experiment_validity']['whale_decile_uniformity_p_value']:.3f}",
                "p > 0,05",
                "ĐẠT — VIP xuất hiện rải rác, không phải lỗi 1 cụm ID",
            ],
        ],
    )

    # 3. Core Metrics & Hypothesis Tests
    _add_heading(doc, "3. So Sánh Chỉ Số Chính & Kiểm Định Thống Kê", level=1)
    _add_styled_table(
        doc,
        ["Chỉ số", "Nhóm A (Đối chứng)", "Nhóm B (Thử nghiệm)", "Chênh lệch (B - A)", "Kiểm định & Độ lớn tác động"],
        [
            [
                "Số người dùng",
                f"{ga['users']:,}",
                f"{gb['users']:,}",
                f"+{gb['users'] - ga['users']:,}",
                "SRM p = 0,375 (cân bằng)",
            ],
            [
                "Số người trả phí",
                f"{ga['payers']:,}",
                f"{gb['payers']:,}",
                f"{gb['payers'] - ga['payers']:,}",
                "A gồm 1.805 phổ thông + 123 VIP",
            ],
            [
                "Tỷ lệ chuyển đổi (CR)",
                f"{ga['conversion_rate_pct']:.3f}%",
                f"{gb['conversion_rate_pct']:.3f}%",
                f"{ht_cr['diff_pp']:+.3f} đ% ({ht_cr['relative_lift_pct']:+.2f}%)",
                f"z = {ht_cr['z_statistic']:.2f}, p = {ht_cr['p_value']:.3f} (Có ý nghĩa)",
            ],
            [
                "Tổng doanh thu",
                f"{ga['total_revenue']:,.0f}",
                f"{gb['total_revenue']:,.0f}",
                f"+{bridge['net_total_rev_diff_b_minus_a']:,.0f} (+5,56%)",
                "Chưa đủ tin cậy thống kê",
            ],
            [
                "ARPU (Doanh thu / người dùng)",
                f"{ga['arpu']:.2f} (SD: {summary['distributions']['all_users_a']['std']:.1f})",
                f"{gb['arpu']:.2f} (SD: {summary['distributions']['all_users_b']['std']:.1f})",
                f"{ht_arpu['welch_t']['diff_b_minus_a']:+.2f} ({ht_arpu['welch_t']['rel_lift_pct']:+.2f}%)",
                f"Welch p = {ht_arpu['welch_t']['p_value']:.3f}; Boot 95% CI [{ht_arpu['bootstrap_5000_mean_diff']['ci_low']:+.2f}; {ht_arpu['bootstrap_5000_mean_diff']['ci_high']:+.2f}]",
            ],
            [
                "ARPPU Trung bình (người trả phí)",
                f"{ga['arppu']:,.2f}",
                f"{gb['arppu']:,.2f}",
                f"{ht_arppu['welch_t']['diff_b_minus_a']:+,.2f} (+{ht_arppu['welch_t']['rel_lift_pct']:.2f}%)",
                f"Welch p = {ht_arppu['welch_t']['p_value']:.3f}; Boot 95% CI [{ht_arppu['bootstrap_5000_mean_diff']['ci_low']:+,.1f}; {ht_arppu['bootstrap_5000_mean_diff']['ci_high']:+,.1f}]",
            ],
            [
                "ARPPU Trung vị & IQR",
                f"{summary['distributions']['payers_a']['median']:,.0f} (IQR: {summary['distributions']['payers_a']['iqr']:,.0f})",
                f"{summary['distributions']['payers_b']['median']:,.0f} (IQR: {summary['distributions']['payers_b']['iqr']:,.0f})",
                f"+{ht_arppu['bootstrap_5000_median_diff']['observed_diff_b_minus_a']:,.0f}",
                f"Mann-Whitney p < 0,001; Cliff's |δ| = {abs(ht_arppu['mann_whitney']['cliffs_delta']):.3f} (Lớn)",
            ],
        ],
    )
    _add_figure(
        doc,
        figures_dir / "fig1_kpi_and_conversion.png",
        "Hình 1: So sánh ARPU (trái) và tỷ lệ chuyển đổi trả phí kèm khoảng tin cậy Wilson 95% (phải).",
    )

    # 4. Bimodal Forensics & Sensitivity
    _add_heading(doc, "4. Phân Tích Cấu Trúc Ẩn, Rủi Ro Tập Trung & Độ Nhạy", level=1)
    doc.add_paragraph(
        "Điểm bất thường lớn nhất chỉ lộ ra khi kiểm tra phân phối chi tiêu của người trả phí thay vì chỉ nhìn số trung bình:"
    )
    pa_std = summary["distributions"]["payers_a_standard"]
    pa_whl = summary["distributions"]["payers_a_whale"]
    pb_dist = summary["distributions"]["payers_b"]
    bullets = [
        (
            f"Nhóm A bị tách thành 2 nhóm hoàn toàn rời rạc: {ga['standard_payers_count']:,} người trả phí phổ thông "
            f"chi từ {pa_std['min']:,.0f}–{pa_std['max']:,.0f} (trung vị {pa_std['median']:,.0f}; tổng {ga['standard_payers_revenue']:,.0f} "
            f"— chỉ chiếm {ga['standard_payers_rev_share_pct']:.1f}% doanh thu A) và {ga['whale_payers_count']:,} tài khoản VIP "
            f"chi từ {pa_whl['min']:,.0f}–{pa_whl['max']:,.0f} (trung vị {pa_whl['median']:,.0f}; tổng {ga['whale_payers_revenue']:,.0f} "
            f"— chiếm tới {ga['whale_payers_rev_share_pct']:.1f}% doanh thu A). Không có bất kỳ ai ở Nhóm A chi từ 401 đến 37.292."
        ),
        (
            f"Nhóm B có đúng {gb['payers']:,} người trả phí, toàn bộ chi tiêu đều đặn trong vùng "
            f"{pb_dist['min']:,.0f}–{pb_dist['max']:,.0f} (trung vị {pb_dist['median']:,.0f}; "
            f"hệ số Gini = {pb_dist['gini']:.3f} so với {summary['distributions']['payers_a']['gini']:.3f} ở Nhóm A). "
            f"Mức chi tiêu nhóm phổ thông tăng ~10 lần, nhưng không có bất kỳ giao dịch nào vượt quá {pb_dist['max']:,.0f}."
        ),
        (
            f"Đảo chiều kết luận khi kiểm tra độ nhạy: Nếu 123 tài khoản VIP ở Nhóm A là dữ liệu lỗi/bất thường trước thử nghiệm "
            f"và được loại bỏ, tỷ lệ chuyển đổi hai nhóm gần như bằng nhau ({no_w['conversion_test']['rate_a']*100:.3f}% vs "
            f"{no_w['conversion_test']['rate_b']*100:.3f}%, p = {no_w['conversion_test']['p_value']:.3f}), còn ARPU của Nhóm B "
            f"vượt trội +{no_w['arpu_welch']['rel_lift_pct']:.1f}% ({gb['arpu']:.2f} vs {no_w['arpu_a_remaining']:.2f}, p < 1e-300). "
            f"Ngược lại, nếu 123 VIP là khách chi thật, phương án B đã làm mất 4,59M từ tệp VIP và chỉ bù lại được 4,88M từ tệp phổ thông."
        ),
    ]
    for b in bullets:
        p = doc.add_paragraph(b, style="List Bullet")
        p.paragraph_format.space_after = Pt(3)

    _add_figure(
        doc,
        figures_dir / "fig2_payer_bimodal_chasm.png",
        "Hình 2: Khoảng trống chi tiêu tuyệt đối (401–37.292) ở Nhóm A và sự dịch chuyển phân khúc sang 2.000–4.000 ở Nhóm B.",
    )
    _add_figure(
        doc,
        figures_dir / "fig3_lorenz_and_revenue_mix.png",
        "Hình 3: Đường cong Lorenz (trái) và tỷ trọng đóng góp doanh thu (phải) cho thấy 89,4% doanh thu Nhóm A phụ thuộc vào 123 VIP.",
    )
    _add_figure(
        doc,
        figures_dir / "fig4_sensitivity_and_deciles.png",
        "Hình 4: So sánh ARPU trước/sau khi loại 123 VIP (trái) và kiểm tra phân bố lưu lượng + VIP qua 10 phân vị user_id (phải).",
    )

    # 5. Conclusion & What to Do Next
    _add_heading(doc, "5. Kết Luận & Những Việc Cần Làm (Conclusion & What to Do Next)", level=1)
    actions = [
        (
            "1. Kiểm tra gấp nguồn gốc 123 tài khoản VIP (37.293–37.433) ở Nhóm A: "
            "Đối chiếu với hệ thống thanh toán (IAP / billing logs) xem đây là giao dịch thật của khách hàng lớn, "
            "hay là lỗi ghi nhận đơn vị tiền tệ / đơn hàng cũ / tài khoản kiểm thử chỉ lọt vào Nhóm A."
        ),
        (
            "2. Nếu 123 VIP là lỗi dữ liệu (hoặc bất thường kỹ thuật): "
            "Phương án B là lựa chọn thắng tuyệt đối (+889,7% ARPU trên nhóm phổ thông, tỷ lệ chuyển đổi tương đương 0,891% vs 0,894%). "
            "Sửa lỗi ghi nhận ở Nhóm A và triển khai Nhóm B."
        ),
        (
            "3. Nếu 123 VIP là khách chi tiền thật: "
            "KHÔNG triển khai đại trà Nhóm B. Cần kiểm tra xem giao diện/bảng giá mới của Nhóm B có vô tình ẩn hoặc giới hạn các gói nạp cao (>4.000) hay không. "
            "Khôi phục gói VIP cho tệp chi tiêu cao, đồng thời giữ cấu trúc giá 2.000–4.000 cho người dùng phổ thông và kiểm chứng bằng thử nghiệm giữ lại 10–15% (randomized holdout) trước khi mở 100%."
        ),
    ]
    for act in actions:
        p = doc.add_paragraph(act)
        p.paragraph_format.space_after = Pt(4)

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
    summary_path = root / "reports" / "outputs" / "ab_test_summary.json"
    summary_data = json.loads(summary_path.read_text(encoding="utf-8"))
    saved = build_vietnamese_docx(
        summary_data,
        root / "reports" / "figures",
        root / "reports" / "Bao_Cao_Phan_Tich_AB_Test_Gamelytics_VI.docx",
    )
    print(f"Saved report: {saved}")
