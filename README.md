# Gamelytics Mobile Analytics: Phân Tích Thử Nghiệm A/B & Dashboard Power BI

![Python](https://img.shields.io/badge/Python-3.12%2B-1E3A5F)
![Engine](https://img.shields.io/badge/Engine-DuckDB%20SQL%20%2B%20SciPy-0F766E)
![BI](https://img.shields.io/badge/Power%20BI-PBIP%20%2B%20TMDL%20%2B%20Mobile-2E75B6)
![QA](https://img.shields.io/badge/QA-Ruff%20%2B%20Pytest-4B7BEC)
![License](https://img.shields.io/badge/License-MIT-64748B)
![Author](https://img.shields.io/badge/Author-B%C3%B9i%20Nh%E1%BA%A5t%20Phong-1E3A5F)

> **Tóm tắt:** Dự án đánh giá kết quả thử nghiệm A/B trên `404.770` người dùng game di động (`ab_test.csv`, chia nhóm cân bằng `49,93%` / `50,07%`, kiểm định SRM `p = 0,375`). Dù Nhóm B có ARPU cao hơn `+5,26%` (`26,75` so với `25,41`), chênh lệch này chưa đạt ý nghĩa thống kê (`Welch p = 0,533`, Bootstrap `5.000` lần `[-3,05; +5,42]`) và tỷ lệ chuyển đổi giảm `-0,063` điểm % (`p = 0,035`). Nguyên nhân cốt lõi là `123` tài khoản VIP (`37.293`–`37.433`) tạo ra `89,37%` doanh thu Nhóm A (`4.590.252`), còn Nhóm B nâng chi tiêu tệp phổ thông (`1.805` người) lên gấp gần 10 lần vào vùng `2.000`–`4.000` nhưng không có giao dịch trên `4.000`. Thực hiện bởi **Bùi Nhất Phong (`bnphongdata`)**.

## Mục Lục

- [Tổng Quan Kết Quả & Chỉ Số Chính](#tổng-quan-kết-quả--chỉ-số-chính)
- [Kiến Trúc Xử Lý & Đối Chiếu Số Liệu](#kiến-trúc-xử-lý--đối-chiếu-số-liệu)
- [Kiểm Chứng Dữ Liệu & Độ Nhạy](#kiểm-chứng-dữ-liệu--độ-nhạy)
- [Phát Hiện Trọng Tâm](#phát-hiện-trọng-tâm)
- [Thư Viện Biểu Đồ Phân Tích](#thư-viện-biểu-đồ-phân-tích)
- [Sản Phẩm Bàn Giao & Cấu Trúc Dự Án](#sản-phẩm-bàn-giao--cấu-trúc-dự-án)
- [Hướng Dẫn Chạy Lại](#hướng-dẫn-chạy-lại)
- [Tác Giả & Giấy Phép](#tác-giả--giấy-phép)

## Tổng Quan Kết Quả & Chỉ Số Chính

| Chỉ số / Kiểm định | Nhóm A (Đối chứng) | Nhóm B (Thử nghiệm) | Chênh lệch (`B - A`) | Đánh giá thống kê |
|---|---:|---:|---:|---|
| Người dùng (`n`) | `202.103` (`49,93%`) | `202.667` (`50,07%`) | `+564` | SRM Chi-square `p = 0,375` (Đạt) |
| Người trả phí | `1.928` (`1.805` phổ thông + `123` VIP) | `1.805` (`1.805` phổ thông + `0` VIP) | `-123` | Tệp phổ thông bằng nhau (`1.805`) |
| Tỷ lệ chuyển đổi (CR) | `0,954%` | `0,891%` | `-0,063` điểm % (`-6,64%`) | `z = -2,11`, `p = 0,035` (Giảm có ý nghĩa) |
| Tổng doanh thu | `5.136.189` | `5.421.603` | `+285.414` (`+5,56%`) | Tương đương giá trị của `8` VIP |
| ARPU (Toàn bộ người dùng) | `25,41` (`SD: 920,77`) | `26,75` (`SD: 287,32`) | `+1,34` (`+5,26%`) | Welch `p = 0,533`; Boot CI `[-3,05; +5,42]` |
| ARPPU (Trung bình người mua) | `2.664,00` (`SD: 9.049,04`) | `3.003,66` (`SD: 572,62`) | `+339,66` (`+12,75%`) | Welch `p = 0,100`; Boot CI `[-79,0; +747,7]` |
| ARPPU (Trung vị / IQR) | `311` (`IQR: 104`) | `3.022` (`IQR: 965`) | `+2.711` | Mann-Whitney `p < 0,001`; `|delta| = 0,872` |
| Hệ số Gini (Người trả phí) | `0,841` | `0,110` | `-0,731` | `89,37%` doanh thu A đến từ `6,38%` người mua |

## Kiến Trúc Xử Lý & Đối Chiếu Số Liệu

```mermaid
flowchart LR
    A["Dữ liệu thô ab_test.csv (404.770 dòng)"] --> B["Làm sạch & kiểm tra SQL/Python (DuckDB + Pandas)"]
    B --> C["Phân tích thống kê (Welch, z-test, MWU, 5.000 Bootstrap, FDR)"]
    C --> D["Kiểm chứng chéo & Độ nhạy (Parquet + metrics_summary.json)"]
    D --> E["Biểu đồ 200 DPI, Báo cáo Word/MD & Power BI (.pbip + Mobile)"]
```

| Thành phần | Công nghệ | Lý do lựa chọn |
|---|---|---|
| Làm sạch & Truy vấn SQL | `DuckDB` + `sql/` | Chạy trực tiếp truy vấn SQL trên CSV `404.770` dòng, xuất `ab_test_clean.parquet` và đối chiếu chéo `0` sai lệch với Python |
| Thống kê chuyên sâu | `SciPy` + `NumPy` | Kiểm định SRM, Wilson CI, Welch t-test, Mann-Whitney U, Cliff's Delta, Gini và Bootstrap `5.000` lần |
| Trực quan & Báo cáo | `Matplotlib` + `python-docx` | Xuất biểu đồ `200 DPI` và báo cáo Word tiếng Việt từ cùng nguồn `metrics_summary.json` |
| BI Dashboard | Power BI `.pbip` (TMDL + PBIR) | Mô hình Star Schema `4` bảng, `25` DAX measures và `4` trang Desktop + Mobile |

## Kiểm Chứng Dữ Liệu & Độ Nhạy

Toàn bộ tổng kiểm soát khớp `100%` giữa dữ liệu thô, `data/processed/ab_test_clean.parquet`, DuckDB SQL và Python (`404.770` dòng, `3.733` người trả phí, `10.557.792` tổng doanh thu, sai lệch giữa SQL và Python bằng `0,0`). Chi tiết tài liệu kỹ thuật:

- Yêu cầu nghiệp vụ & giả thuyết: [docs/business_requirements.md](docs/business_requirements.md)
- Từ điển dữ liệu: [docs/data_dictionary.md](docs/data_dictionary.md)
- Báo cáo khám phá dữ liệu (EDA): [docs/eda_report.md](docs/eda_report.md)
- Báo cáo làm sạch & đối chiếu: [docs/data_cleaning_report.md](docs/data_cleaning_report.md)
- Kiểm chứng chéo & độ nhạy: [docs/validation_and_sensitivity.md](docs/validation_and_sensitivity.md)
- Tài liệu thiết kế Power BI: [docs/dashboard_documentation.md](docs/dashboard_documentation.md)

## Phát Hiện Trọng Tâm

1. **Ngẫu nhiên hóa đạt chuẩn trên toàn dải ID:** Tỷ lệ chia nhóm `49,93%` / `50,07%` cân bằng đồng đều qua `10` phân vị `user_id` (`p = 0,374`), không phân vị nào có khác biệt tỷ lệ chuyển đổi có ý nghĩa sau hiệu chỉnh FDR (`q-value` nhỏ nhất `0,579`). Nhóm `123` VIP cũng phân bố rải rác từ `4` đến `21` ca trên cả `10` phân vị (`p = 0,055`).
2. **Khoảng trống chi tiêu tuyệt đối tại Nhóm A:** Nhóm A phân cực thành `1.805` người phổ thông (`200`–`400`, tạo `545.937`) và `123` VIP (`37.293`–`37.433`, tạo `4.590.252`), hoàn toàn không có giao dịch nào từ `401` đến `37.292`.
3. **Đánh đổi giữa phân khúc phổ thông và phân khúc VIP:** Nhóm B giữ nguyên `1.805` người trả phí phổ thông nhưng tăng mức chi tiêu lên `2.000`–`4.000` (`5.421.603`, trung vị `3.022`, `Gini = 0,110`), song không ghi nhận giao dịch nào trên `4.000`.
4. **Kết luận phụ thuộc vào xác minh `123` VIP:** Nếu loại bỏ `123` VIP ở A, tỷ lệ chuyển đổi 2 nhóm hòa nhau (`0,894%` vs `0,891%`, `p = 0,918`) và Nhóm B tăng ARPU tới `+889,7%` (`26,75` so với `2,70`, `p < 0,001`). Ngược lại, nếu `123` VIP là giao dịch thật, triển khai mù quáng Nhóm B tiềm ẩn rủi ro mất nhóm khách chi lớn.

## Thư Viện Biểu Đồ Phân Tích

| Tổng quan ARPU & Tỷ lệ chuyển đổi | Phân cực chi tiêu 2 thái cực ở Nhóm A |
|---|---|
| ![Biểu đồ so sánh ARPU với khoảng tin cậy Bootstrap và tỷ lệ chuyển đổi với khoảng tin cậy Wilson giữa Nhóm A và Nhóm B](reports/figures/fig1_kpi_and_conversion.png) | ![Biểu đồ phân bố chi tiêu người trả phí theo thang logarit cho thấy khoảng trống từ 401 đến 37.292 ở Nhóm A và phân khúc 2.000 đến 4.000 ở Nhóm B](reports/figures/fig2_payer_bimodal_chasm.png) |
| **Đường cong Lorenz & Cơ cấu doanh thu** | **Độ nhạy loại VIP & Phân vị user_id** |
| ![Đường cong Lorenz thể hiện hệ số Gini 0,841 ở Nhóm A so với 0,110 ở Nhóm B kèm biểu đồ đóng góp doanh thu theo phân khúc](reports/figures/fig3_lorenz_and_revenue_mix.png) | ![Biểu đồ so sánh ARPU khi giữ hoặc loại 123 VIP ở Nhóm A và kiểm tra độ cân bằng qua 10 phân vị user_id](reports/figures/fig4_sensitivity_and_deciles.png) |

## Sản Phẩm Bàn Giao & Cấu Trúc Dự Án

- **Dashboard Power BI (Desktop + Mobile):** [GamelyticsAB.pbip](bi/powerbi_project/GamelyticsAB.pbip) (`4` trang, theme `NavyIceBentoTheme`, `49` layout `mobile.json`)
- **Báo cáo phân tích Tiếng Việt:** [Bao_Cao_Phan_Tich_AB_Test_Gamelytics_VI.docx](reports/Bao_Cao_Phan_Tich_AB_Test_Gamelytics_VI.docx) và [Bao_Cao_Phan_Tich_AB_Test_Gamelytics_VI.md](reports/Bao_Cao_Phan_Tich_AB_Test_Gamelytics_VI.md)
- **Số liệu tổng hợp & Dữ liệu sạch:** [metrics_summary.json](reports/outputs/metrics_summary.json), [data_quality_audit.json](reports/outputs/data_quality_audit.json), [segment_summary.csv](reports/outputs/segment_summary.csv), [uid_decile_diagnostics.csv](reports/outputs/uid_decile_diagnostics.csv)
- **Truy vấn SQL chuẩn hóa:** [01_exploration.sql](sql/01_exploration.sql), [02_cleaning.sql](sql/02_cleaning.sql), [03_analysis.sql](sql/03_analysis.sql)

<details>
<summary>Cây thư mục dự án</summary>

```text
├── ab_test.csv
├── bi/
│   └── powerbi_project/
│       ├── data/ (Gold Star Schema CSVs)
│       ├── GamelyticsAB.pbip
│       ├── GamelyticsAB.SemanticModel/ (TMDL)
│       └── GamelyticsAB.Report/ (PBIR 2.0.0 + 49 mobile.json)
├── data/
│   └── processed/
│       └── ab_test_clean.parquet
├── docs/
│   ├── business_requirements.md
│   ├── dashboard_documentation.md
│   ├── data_cleaning_report.md
│   ├── data_dictionary.md
│   ├── eda_report.md
│   └── validation_and_sensitivity.md
├── LICENSE
├── pyproject.toml
├── README.md
├── reports/
│   ├── Bao_Cao_Phan_Tich_AB_Test_Gamelytics_VI.docx
│   ├── Bao_Cao_Phan_Tich_AB_Test_Gamelytics_VI.md
│   ├── figures/
│   │   ├── fig1_kpi_and_conversion.png
│   │   ├── fig2_payer_bimodal_chasm.png
│   │   ├── fig3_lorenz_and_revenue_mix.png
│   │   └── fig4_sensitivity_and_deciles.png
│   └── outputs/
│       ├── data_quality_audit.json
│       ├── metrics_summary.json
│       ├── segment_summary.csv
│       └── uid_decile_diagnostics.csv
├── run_all.py
├── sql/
│   ├── 01_exploration.sql
│   ├── 02_cleaning.sql
│   └── 03_analysis.sql
├── src/
│   └── gamelytics_ab/
│       ├── __init__.py
│       ├── analysis.py
│       ├── build_pbir_report.py
│       ├── charts.py
│       ├── export_pbi_gold.py
│       ├── report_docx.py
│       ├── stats_helpers.py
│       └── validate_pbi.py
└── tests/
    ├── test_pbi_bindings.py
    └── test_stats_and_pipeline.py
```

</details>

## Hướng Dẫn Chạy Lại

```bash
uv sync --dev
uv run python run_all.py
uv run python -m gamelytics_ab.validate_pbi
uv run pytest -v
uv run ruff check src tests run_all.py
```

## Tác Giả & Giấy Phép

- **Tác giả:** **Bùi Nhất Phong** (`@bnphongdata`)
- **Dữ liệu:** Gamelytics Mobile Analytics (`ab_test.csv`, `n = 404.770`)
- **Giấy phép:** [MIT License](LICENSE)
