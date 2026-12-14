# Tài Liệu Thiết Kế Dashboard Power BI (`.pbip`)

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**Tệp dự án Power BI:** `bi/powerbi_project/GamelyticsAB.pbip`

## 1. Mô Hình Dữ Liệu (Star Schema & TMDL)

Mô hình được lưu dưới dạng TMDL chuẩn trong `bi/powerbi_project/GamelyticsAB.SemanticModel/definition/`, sử dụng tham số Power Query `DataFolder` với văn hóa `en-US` để Power BI Desktop nạp lại dữ liệu CSV ổn định trên mọi máy Windows:

- **Bảng dữ kiện (`fact_ab_experiment` — `404.770` dòng):** 1 dòng tương ứng 1 `user_id`, chứa khóa ngoại `group_sk`, `segment_sk`, `decile_sk` và các trường đo `revenue`, `revenue_excl_whale`, `is_payer`, `is_whale`.
- **Các bảng kích thước (`dim_*`, kèm dòng `-1` Unknown):**
  - `dim_testgroup` (`3` dòng): Nhóm A (Đối chứng) và Nhóm B (Thử nghiệm).
  - `dim_payer_segment` (`5` dòng): Không trả phí (`0`), A Phổ thông (`200–400`), A VIP (`37k+`), B Trung-cao (`2k–4k`).
  - `dim_user_decile` (`11` dòng): `10` phân vị `D01`–`D10` theo thứ tự tăng dần của `user_id`.
- **Quan hệ & Quy chuẩn DAX:** Toàn bộ `3` quan hệ thiết lập một chiều `dim [1] -> [*] fact`, tắt Auto Date/Time, tắt implicit measures và dùng `DIVIDE(num, den, 0)` cho mọi phép chia ở `25` explicit DAX measures.

## 2. Cấu Trúc 4 Trang & Giao Diện Mobile

Dashboard dùng theme `NavyIceBentoTheme` (nền `#EDF2F9`, thẻ trắng bo góc `16px`, đổ bóng `BottomRight`, dải màu Deep Navy `#0F325C` đến Ice-Blue `#9DC3E6`):

1. **Trang 1 (`Tổng quan A/B Test` — `1280×720`):** Tiêu đề + `3` bộ lọc dropdown (`Nhóm thử nghiệm`, `Phân khúc`, `Phân vị ID`), `4` thẻ KPI chính, `3` biểu đồ giữa (`Doanh thu theo phân vị ID`, `Chuyển đổi theo phân vị ID`, `Tỷ trọng doanh thu`), `3` khối dưới (`Người trả phí theo phân khúc`, `Doanh thu theo phân khúc`, bảng `Chi tiết phân khúc`) và dải `5` chỉ số tóm tắt chân trang.
2. **Trang 2 (`Phân tích VIP & Độ nhạy` — `1280×720`):** So sánh trực diện ARPU và ARPPU trước/sau khi loại trừ `123` tài khoản VIP ở Nhóm A kèm đường biến động doanh thu qua `10` phân vị ID.
3. **Trang 3 (`Bảng chi tiết & Kiểm định` — `1280×720`):** Hai bảng đối soát chi tiết theo từng phân khúc và từng phân vị `D01`–`D10`, kèm cột cảnh báo cỡ mẫu (`n < 30`).
4. **Trang 4 (`Giao diện Mobile` — `390×1262`, `FitToWidth`) & Native `mobile.json`:** Bố cục dọc dành cho màn hình điện thoại kèm `49` tệp `mobile.json` (`324px` canvas) gắn trên toàn bộ visual để xem trực tiếp trong **View -> Mobile layout** của Power BI Desktop hoặc Power BI Mobile App.
