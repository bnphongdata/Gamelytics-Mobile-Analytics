"""Publication-grade 200-DPI visual grammar charts for Gamelytics A/B analysis.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

from gamelytics_ab.analysis import WHALE_THRESHOLD

NAVY = "#1E3A5F"
SLATE_BLUE = "#4B7BEC"
TEAL = "#0F766E"
CRIMSON = "#B91C1C"
GRAY_MUTED = "#64748B"
GRID_COLOR = "#E2E8F0"


def _fmt_vi(val: float, decimals: int = 2) -> str:
    """Format number using Vietnamese separators (dot thousands, comma decimals)."""
    s = f"{val:,.{decimals}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def _configure_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.8,
            "axes.titlesize": 12.0,
            "axes.titleweight": "bold",
            "axes.labelsize": 10.5,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.dpi": 200,
            "savefig.bbox": "tight",
        }
    )


def _despine(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def plot_kpi_and_conversion(summary: dict[str, Any], out_path: Path) -> None:
    """Fig 1: ARPU (with Bootstrap 95% CI) vs Paying Conversion Rate (with Wilson 95% CI)."""
    _configure_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.2))
    fig.subplots_adjust(wspace=0.28, top=0.80)

    kpis = summary["kpis"]
    arpu_a = kpis["group_a"]["arpu"]
    arpu_b = kpis["group_b"]["arpu"]
    rev_a = kpis["group_a"]["total_revenue"]
    rev_b = kpis["group_b"]["total_revenue"]
    ht_arpu = summary["hypothesis_tests"]["arpu_all_users"]
    welch_p = ht_arpu["welch_t"]["p_value"]
    boot_lo = ht_arpu["bootstrap_5000_mean_diff"]["ci_low"]
    boot_hi = ht_arpu["bootstrap_5000_mean_diff"]["ci_high"]

    bars1 = ax1.bar(
        [
            f"Nhóm A (Đối chứng)\nn = {_fmt_vi(kpis['group_a']['users'], 0)}",
            f"Nhóm B (Thử nghiệm)\nn = {_fmt_vi(kpis['group_b']['users'], 0)}",
        ],
        [arpu_a, arpu_b],
        color=[NAVY, TEAL],
        width=0.52,
        edgecolor="none",
        zorder=3,
    )
    ax1.grid(axis="y", color=GRID_COLOR, linestyle="--", linewidth=0.7, zorder=0)
    ax1.set_ylim(0, 40)
    ax1.set_ylabel("Doanh thu TB / người dùng (ARPU)")
    ax1.set_title("ARPU Nhóm B cao hơn +5,26% nhưng chưa có ý nghĩa thống kê", pad=10)
    _despine(ax1)

    for bar, arpu_val, tot_rev in zip(bars1, [arpu_a, arpu_b], [rev_a, rev_b], strict=True):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            arpu_val + 0.7,
            f"ARPU: {_fmt_vi(arpu_val, 2)}\n(Tổng: {_fmt_vi(tot_rev / 1e6, 2)} triệu)",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#0F172A",
        )

    ax1.text(
        0.5,
        0.96,
        f"Welch t-test: p = {_fmt_vi(welch_p, 3)} (không ý nghĩa)\n"
        f"Bootstrap 95% CI (B - A): [{_fmt_vi(boot_lo, 2)}; +{_fmt_vi(boot_hi, 2)}]",
        transform=ax1.transAxes,
        ha="center",
        va="top",
        fontsize=9,
        bbox={"boxstyle": "round,pad=0.4", "facecolor": "#F8FAFC", "edgecolor": "#CBD5E1"},
    )

    cr_ht = summary["hypothesis_tests"]["conversion_rate"]
    cr_a = cr_ht["rate_a"] * 100.0
    cr_b = cr_ht["rate_b"] * 100.0
    err_a = [[cr_a - cr_ht["rate_a_ci_low"] * 100.0], [cr_ht["rate_a_ci_high"] * 100.0 - cr_a]]
    err_b = [[cr_b - cr_ht["rate_b_ci_low"] * 100.0], [cr_ht["rate_b_ci_high"] * 100.0 - cr_b]]

    x_pos = np.array([0, 1])
    bars2 = ax2.bar(x_pos, [cr_a, cr_b], color=[NAVY, TEAL], width=0.52, zorder=3)
    ax2.errorbar([0], [cr_a], yerr=err_a, fmt="none", ecolor="#0F172A", elinewidth=1.6, capsize=6, zorder=4)
    ax2.errorbar([1], [cr_b], yerr=err_b, fmt="none", ecolor="#0F172A", elinewidth=1.6, capsize=6, zorder=4)
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(
        [
            f"Nhóm A (Đối chứng)\n{_fmt_vi(kpis['group_a']['payers'], 0)} người trả phí",
            f"Nhóm B (Thử nghiệm)\n{_fmt_vi(kpis['group_b']['payers'], 0)} người trả phí",
        ]
    )
    ax2.grid(axis="y", color=GRID_COLOR, linestyle="--", linewidth=0.7, zorder=0)
    ax2.set_ylim(0, 1.42)
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{_fmt_vi(v, 2)}%"))
    ax2.set_ylabel("Tỷ lệ chuyển đổi trả phí (%)")
    ax2.set_title("Tỷ lệ chuyển đổi Nhóm B giảm -0,063 điểm % (p = 0,035)", pad=10)
    _despine(ax2)

    for bar, cr_val, hi_val in zip(
        bars2,
        [cr_a, cr_b],
        [cr_ht["rate_a_ci_high"] * 100.0, cr_ht["rate_b_ci_high"] * 100.0],
        strict=True,
    ):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            hi_val + 0.025,
            f"{_fmt_vi(cr_val, 3)}%",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#0F172A",
        )

    ax2.text(
        0.5,
        0.96,
        f"Chênh lệch: {_fmt_vi(cr_ht['diff_pp'], 3)} điểm % ({_fmt_vi(cr_ht['relative_lift_pct'], 2)}% tương đối)\n"
        f"z = {_fmt_vi(cr_ht['z_statistic'], 2)}, p = {_fmt_vi(cr_ht['p_value'], 3)} (Wilson 95% CI)",
        transform=ax2.transAxes,
        ha="center",
        va="top",
        fontsize=9,
        bbox={"boxstyle": "round,pad=0.4", "facecolor": "#FEF2F2", "edgecolor": "#FECACA"},
    )

    fig.suptitle(
        "Tổng quan A/B Test (n = 404.770): Doanh thu Nhóm B nhỉnh hơn nhưng chưa đủ tin cậy, còn tỷ lệ chuyển đổi giảm",
        fontsize=13.0,
        fontweight="bold",
        y=0.96,
    )
    fig.savefig(out_path)
    plt.close(fig)


def plot_payer_bimodal_chasm(df: pd.DataFrame, out_path: Path) -> None:
    """Fig 2: Reveal the 3-regime structure among paying users across log-bins."""
    _configure_style()
    fig, (ax_top, ax_bot) = plt.subplots(
        2, 1, figsize=(12.2, 6.4), sharex=True, gridspec_kw={"height_ratios": [1, 1], "hspace": 0.22}
    )

    a_pay = df[(df["testgroup"] == "a") & (df["revenue"] > 0)]["revenue"].to_numpy()
    b_pay = df[(df["testgroup"] == "b") & (df["revenue"] > 0)]["revenue"].to_numpy()
    a_std = a_pay[a_pay <= WHALE_THRESHOLD]
    a_whale = a_pay[a_pay > WHALE_THRESHOLD]

    bins = np.logspace(np.log10(150), np.log10(50000), 55)

    ax_top.hist(a_std, bins=bins, color=SLATE_BLUE, alpha=0.9, label="Nhóm A: Phổ thông (200 - 400): 1.805 người")
    ax_top.hist(a_whale, bins=bins, color=CRIMSON, alpha=0.95, label="Nhóm A: VIP (37.293 - 37.433): 123 người")
    ax_top.set_xscale("log")
    ax_top.set_ylabel("Số người trả phí\n(Nhóm A)")
    ax_top.set_ylim(0, 560)
    ax_top.grid(axis="y", color=GRID_COLOR, linestyle="--", linewidth=0.7)
    _despine(ax_top)
    ax_top.legend(loc="upper left", frameon=True, facecolor="#F8FAFC", edgecolor="#CBD5E1", fontsize=9.2)

    ax_top.axvspan(400, 37293, color="#F1F5F9", alpha=0.8, zorder=0)
    ax_top.text(
        np.sqrt(400 * 37293),
        220,
        "KHOẢNG TRỐNG TUYỆT ĐỐI (401 - 37.292)\n0 người dùng Nhóm A chi tiêu trong vùng này",
        ha="center",
        va="center",
        fontsize=9.5,
        color=GRAY_MUTED,
        fontweight="bold",
    )
    ax_top.annotate(
        "123 VIP chiếm 89,4%\ntổng doanh thu Nhóm A\n(4,59 triệu / 5,14 triệu)",
        xy=(37320, 128),
        xytext=(19500, 360),
        arrowprops={"arrowstyle": "->", "color": CRIMSON, "lw": 1.6},
        fontsize=9.5,
        fontweight="bold",
        color=CRIMSON,
        ha="center",
    )

    ax_bot.hist(b_pay, bins=bins, color=TEAL, alpha=0.9, label="Nhóm B: Toàn bộ người trả phí (2.000 - 4.000): 1.805 người")
    ax_bot.set_xscale("log")
    ax_bot.set_ylabel("Số người trả phí\n(Nhóm B)")
    ax_bot.set_xlabel("Mức chi tiêu của người trả phí (thang logarit)")
    ax_bot.set_ylim(0, 480)
    ax_bot.grid(axis="y", color=GRID_COLOR, linestyle="--", linewidth=0.7)
    _despine(ax_bot)
    ax_bot.legend(loc="upper left", frameon=True, facecolor="#F8FAFC", edgecolor="#CBD5E1", fontsize=9.5)

    ax_bot.annotate(
        "Nhóm B có đúng 1.805 người trả phí,\nchi tiêu đều từ 2.000 - 4.000 (Trung vị = 3.022)\nGấp ~10x nhóm A Phổ thông, nhưng 0 VIP 37k",
        xy=(3000, 260),
        xytext=(12000, 320),
        arrowprops={"arrowstyle": "->", "color": TEAL, "lw": 1.6},
        fontsize=9.5,
        fontweight="bold",
        color=TEAL,
        ha="center",
    )

    ticks = [200, 400, 1000, 2000, 4000, 10000, 37300]
    ax_bot.set_xticks(ticks)
    ax_bot.set_xticklabels([_fmt_vi(t, 0) for t in ticks])
    ax_bot.xaxis.set_minor_formatter(mticker.NullFormatter())

    fig.suptitle(
        "Phát hiện cốt lõi: Nhóm A bị phân cực thành 2 thái cực, còn Nhóm B tập trung hoàn toàn ở phân khúc trung-cao",
        fontsize=12.8,
        fontweight="bold",
        y=0.96,
    )
    fig.savefig(out_path)
    plt.close(fig)


def plot_lorenz_and_revenue_mix(df: pd.DataFrame, summary: dict[str, Any], out_path: Path) -> None:
    """Fig 3: Lorenz Inequality Curve (Gini) + Revenue Contribution Breakdown."""
    _configure_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.3))
    fig.subplots_adjust(wspace=0.28, top=0.81)

    a_pay = np.sort(df[(df["testgroup"] == "a") & (df["revenue"] > 0)]["revenue"].to_numpy())
    b_pay = np.sort(df[(df["testgroup"] == "b") & (df["revenue"] > 0)]["revenue"].to_numpy())

    def lorenz(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        cum_rev = np.cumsum(arr) / np.sum(arr)
        x = np.linspace(0, 1, arr.size + 1)
        y = np.concatenate([[0.0], cum_rev])
        return x * 100.0, y * 100.0

    xa, ya = lorenz(a_pay)
    xb, yb = lorenz(b_pay)
    gini_a = summary["distributions"]["payers_a"]["gini"]
    gini_b = summary["distributions"]["payers_b"]["gini"]

    ax1.plot([0, 100], [0, 100], "--", color=GRAY_MUTED, lw=1.2, label="Phân phối đều tuyệt đối (Gini = 0)")
    ax1.plot(xb, yb, color=TEAL, lw=2.4, label=f"Nhóm B (Gini = {_fmt_vi(gini_b, 3)}: rất đồng đều)")
    ax1.plot(xa, ya, color=CRIMSON, lw=2.4, label=f"Nhóm A (Gini = {_fmt_vi(gini_a, 3)}: phụ thuộc cực độ)")
    yb_interp = np.interp(xa, xb, yb)
    ax1.fill_between(xa, ya, yb_interp, color="#FEE2E2", alpha=0.45)
    ax1.set_xlim(0, 100)
    ax1.set_ylim(0, 100)
    ax1.set_xlabel("% Tích lũy số người trả phí (từ thấp đến cao)")
    ax1.set_ylabel("% Tích lũy tổng doanh thu")
    ax1.set_title("Đường cong Lorenz: Rủi ro tập trung doanh thu", pad=10)
    ax1.grid(color=GRID_COLOR, linestyle="--", linewidth=0.7)
    _despine(ax1)
    ax1.legend(loc="upper left", fontsize=9, frameon=True, facecolor="white")

    ax1.annotate(
        "93,6% người trả phí Nhóm A\nchỉ tạo 10,6% doanh thu",
        xy=(93.62, 10.63),
        xytext=(48, 22),
        arrowprops={"arrowstyle": "->", "color": CRIMSON, "lw": 1.4},
        fontsize=9,
        fontweight="bold",
        color=CRIMSON,
    )

    kpis = summary["kpis"]
    rev_a_std = kpis["group_a"]["standard_payers_revenue"] / 1e6
    rev_a_whale = kpis["group_a"]["whale_payers_revenue"] / 1e6
    rev_b_tot = kpis["group_b"]["total_revenue"] / 1e6

    x = np.array([0, 1])
    ax2.bar(x[0], rev_a_std, width=0.5, color=SLATE_BLUE, label="A: Phổ thông (1.805 người: 200-400)", zorder=3)
    ax2.bar(
        x[0],
        rev_a_whale,
        bottom=rev_a_std,
        width=0.5,
        color=CRIMSON,
        label="A: VIP (123 người: 37,3k-37,4k)",
        zorder=3,
    )
    ax2.bar(x[1], rev_b_tot, width=0.5, color=TEAL, label="B: Trung-cao (1.805 người: 2.000-4.000)", zorder=3)

    ax2.set_xticks(x)
    ax2.set_xticklabels(["Nhóm A (Tổng: 5,14 triệu)", "Nhóm B (Tổng: 5,42 triệu)"])
    ax2.set_ylabel("Tổng doanh thu (Triệu đơn vị)")
    ax2.set_ylim(0, 7.3)
    ax2.grid(axis="y", color=GRID_COLOR, linestyle="--", linewidth=0.7, zorder=0)
    ax2.set_title("Cấu trúc doanh thu theo phân khúc người trả phí", pad=10)
    _despine(ax2)
    ax2.legend(loc="upper left", fontsize=8.5, frameon=True, facecolor="#F8FAFC")

    ax2.text(
        0,
        rev_a_std / 2,
        f"{_fmt_vi(rev_a_std, 2)} tr (10,6%)",
        ha="center",
        va="center",
        color="white",
        fontweight="bold",
        fontsize=8.8,
    )
    ax2.text(
        0,
        rev_a_std + rev_a_whale / 2,
        f"{_fmt_vi(rev_a_whale, 2)} triệu\n(89,4%)\nchỉ từ 123 VIP",
        ha="center",
        va="center",
        color="white",
        fontweight="bold",
        fontsize=9.5,
    )
    ax2.text(
        1,
        rev_b_tot / 2,
        f"{_fmt_vi(rev_b_tot, 2)} triệu\n(100%)\ntừ 1.805 người",
        ha="center",
        va="center",
        color="white",
        fontweight="bold",
        fontsize=9.5,
    )

    fig.suptitle(
        "Rủi ro tập trung: 89,4% doanh thu Nhóm A nằm ở 123 tài khoản VIP (Gini = 0,841 so với 0,110 ở Nhóm B)",
        fontsize=12.8,
        fontweight="bold",
        y=0.96,
    )
    fig.savefig(out_path)
    plt.close(fig)


def plot_sensitivity_and_deciles(
    summary: dict[str, Any], deciles_df: pd.DataFrame, out_path: Path
) -> None:
    """Fig 4: Sensitivity With vs Without Whales + Randomization Decile Check."""
    _configure_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.2))
    fig.subplots_adjust(wspace=0.28, top=0.80)

    arpu_a_with = summary["kpis"]["group_a"]["arpu"]
    arpu_b = summary["kpis"]["group_b"]["arpu"]
    arpu_a_no_whale = summary["sensitivity"]["without_a_whales"]["arpu_a_remaining"]

    x = np.arange(2)
    w = 0.34
    bars_a = ax1.bar(x - w / 2, [arpu_a_with, arpu_a_no_whale], width=w, color=[NAVY, SLATE_BLUE], label="Nhóm A", zorder=3)
    bars_b = ax1.bar(x + w / 2, [arpu_b, arpu_b], width=w, color=TEAL, label="Nhóm B", zorder=3)

    ax1.set_xticks(x)
    ax1.set_xticklabels(["Toàn bộ dữ liệu\n(Gồm 123 VIP ở A)", "Loại trừ 123 VIP ở A\n(Chỉ so nhóm phổ thông)"])
    ax1.set_ylabel("Doanh thu TB / người dùng (ARPU)")
    ax1.set_ylim(0, 40)
    ax1.grid(axis="y", color=GRID_COLOR, linestyle="--", linewidth=0.7, zorder=0)
    ax1.set_title("Độ nhạy kết luận: Đảo chiều mạnh nếu loại 123 VIP", pad=10)
    _despine(ax1)
    ax1.legend(loc="upper center", ncol=2, fontsize=9.5, frameon=True, facecolor="#F8FAFC")

    for b in bars_a:
        val = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, val + 0.6, _fmt_vi(val, 2), ha="center", va="bottom", fontweight="bold", fontsize=9.5)
    for b in bars_b:
        val = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, val + 0.6, _fmt_vi(val, 2), ha="center", va="bottom", fontweight="bold", fontsize=9.5)

    ax1.text(0, 30.8, "+5,26%\n(p = 0,533)", ha="center", fontsize=8.8, color=GRAY_MUTED, fontweight="bold")
    ax1.text(1, 30.8, "+889,7%\n(p < 0,001)", ha="center", fontsize=8.8, color=TEAL, fontweight="bold")

    idx = np.arange(len(deciles_df))
    ax2_twin = ax2.twinx()

    bar_w = ax2.bar(idx, deciles_df["a_whales"], color=CRIMSON, alpha=0.8, width=0.55, label="Số VIP A (cột trái)", zorder=2)
    line_b = ax2_twin.plot(idx, deciles_df["share_b_pct"], color=NAVY, marker="o", lw=2, label="% Traffic B (trục phải)", zorder=4)
    ax2_twin.axhline(50.0, color=GRAY_MUTED, linestyle="--", lw=1.2)

    ax2.set_xticks(idx)
    ax2.set_xticklabels(deciles_df["decile"])
    ax2.set_xlabel("Phân vị theo user_id (D1: ID nhỏ nhất -> D10: ID lớn nhất)")
    ax2.set_ylabel("Số lượng VIP Nhóm A mỗi phân vị", color=CRIMSON)
    ax2_twin.set_ylabel("Tỷ lệ phân bổ Nhóm B (%)", color=NAVY)
    ax2.set_ylim(0, 30)
    ax2_twin.set_ylim(47.5, 52.8)
    ax2.grid(axis="y", color=GRID_COLOR, linestyle="--", linewidth=0.7, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2_twin.spines["top"].set_visible(False)
    ax2.set_title("Kiểm tra ngẫu nhiên hóa và phân bố VIP theo user_id", pad=10)

    handles = [bar_w, line_b[0]]
    labels = ["Số VIP (>37k) ở Nhóm A", "Tỷ lệ phân bổ vào Nhóm B (%)"]
    ax2.legend(handles, labels, loc="upper left", ncol=2, fontsize=8.2, frameon=True, facecolor="#F8FAFC")

    whale_p = summary["experiment_validity"]["whale_decile_uniformity_p_value"]
    bal_p = summary["experiment_validity"]["decile_traffic_balance_p_value"]
    ax2.text(
        0.5,
        0.85,
        f"Lưu lượng 50/50 cân bằng (p = {_fmt_vi(bal_p, 3)}) | 123 VIP rải đều D1-D10 (p = {_fmt_vi(whale_p, 3)})",
        transform=ax2.transAxes,
        ha="center",
        va="top",
        fontsize=8.4,
        bbox={"boxstyle": "round,pad=0.32", "facecolor": "#F8FAFC", "edgecolor": "#CBD5E1"},
    )

    fig.suptitle(
        "Phân tích độ nhạy và ngẫu nhiên hóa: Chỉ cần 8 VIP ở Nhóm A là đủ xóa sạch chênh lệch 285.414",
        fontsize=12.8,
        fontweight="bold",
        y=0.96,
    )
    fig.savefig(out_path)
    plt.close(fig)


def generate_all_charts(
    df: pd.DataFrame, summary: dict[str, Any], deciles_df: pd.DataFrame, figures_dir: Path
) -> list[Path]:
    """Generate all 4 publication-ready charts at 200 DPI."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    p1 = figures_dir / "fig1_kpi_and_conversion.png"
    p2 = figures_dir / "fig2_payer_bimodal_chasm.png"
    p3 = figures_dir / "fig3_lorenz_and_revenue_mix.png"
    p4 = figures_dir / "fig4_sensitivity_and_deciles.png"

    plot_kpi_and_conversion(summary, p1)
    plot_payer_bimodal_chasm(df, p2)
    plot_lorenz_and_revenue_mix(df, summary, p3)
    plot_sensitivity_and_deciles(summary, deciles_df, p4)
    return [p1, p2, p3, p4]
