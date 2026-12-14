# Báo Cáo Làm Sạch & Đối Chiếu Dữ Liệu

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**Script SQL:** `sql/02_cleaning.sql`  
**Script Python:** `src/gamelytics_ab/analysis.py`

## 1. Quy Tắc Xử Lý & Bảo Toàn Dữ Liệu Gốc

Tệp nguồn `ab_test.csv` được giữ nguyên ở trạng thái chỉ đọc (`read-only`). Toàn bộ bước làm sạch được thực hiện song song bằng SQL (`DuckDB`) và Python (`pandas`), xuất dữ liệu chuẩn hóa ra `data/processed/ab_test_clean.parquet`:

1. **Chuẩn hóa định dạng đọc:** Đọc bằng dấu phân tách `;`, mã hóa `utf-8-sig`, ép kiểu `user_id` thành `int64`, `revenue` thành `int64`/`float64` và chuẩn hóa chuỗi `testgroup` về chữ thường không khoảng trắng (`a`, `b`).
2. **Bảo toàn 100% bản ghi:** Không xóa bất kỳ dòng nào vì dữ liệu không có `Null`, không trùng lặp `user_id`, không có giao dịch âm và không có người dùng xuất hiện chéo nhóm.
3. **Không xóa ngoại lai (Outliers):** Thay vì cắt bỏ `123` tài khoản chi tiêu `37.293–37.433` ở Nhóm A (được gắn cờ bằng `Modified Z-Score |M| > 3,5`), pipeline giữ nguyên toàn bộ bản ghi và tạo biến cờ `is_whale` cùng biến `revenue_excl_whale` để đối chiếu độ nhạy hai kịch bản.

## 2. Bảng Đối Chiếu Tổng Kiểm Soát (Control-Total Reconciliation)

| Hạng mục kiểm soát | Dữ liệu thô (`ab_test.csv`) | Dữ liệu sạch (`ab_test_clean.parquet`) | Chênh lệch | Trạng thái |
|---|---:|---:|---:|---|
| Tổng số dòng | `404.770` | `404.770` | `0` | Đạt |
| Số `user_id` duy nhất | `404.770` | `404.770` | `0` | Đạt |
| Tổng số người trả phí | `3.733` | `3.733` | `0` | Đạt |
| Tổng doanh thu Nhóm A | `5.136.189` | `5.136.189` | `0` | Đạt |
| Tổng doanh thu Nhóm B | `5.421.603` | `5.421.603` | `0` | Đạt |
| Tổng doanh thu toàn mẫu | `10.557.792` | `10.557.792` | `0` | Đạt |

## 3. Kiểm Tra Đồng Nhất KPI & Bảo Mật Thông Tin

- `Doanh thu A phổ thông (545.937) + Doanh thu A VIP (4.590.252) = 5.136.189` (khớp tuyệt đối tổng doanh thu Nhóm A).
- `ARPU = Tỷ lệ chuyển đổi × ARPPU` đúng tuyệt đối cho cả Nhóm A (`25,41`) và Nhóm B (`26,75`).
- **Quyền riêng tư (PII):** Tập dữ liệu chỉ chứa mã số ẩn danh `user_id` (`1`–`404.770`), không chứa email, số điện thoại, họ tên hay địa chỉ cá nhân.
