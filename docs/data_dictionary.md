# Từ Điển Dữ Liệu (Data Dictionary)

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**Bảng gốc:** `ab_test.csv` (`404.770` dòng, phân tách bằng `;`, mã hóa `utf-8-sig`)  
**Bảng sau xử lý:** `data/processed/ab_test_clean.parquet`

## 1. Bảng Dữ Liệu Gốc (`ab_test.csv`)

| Tên cột | Kiểu dữ liệu | Cho phép Null | Khóa | Ví dụ | Mô tả kỹ thuật | Ý nghĩa nghiệp vụ |
|---|---|---|---|---|---|---|
| `user_id` | `int64` | Không | PK | `1`, `404770` | Mã định danh duy nhất liên tục từ `1` đến `404.770` | Đại diện cho từng người dùng tham gia thử nghiệm |
| `revenue` | `float64` / `int64` | Không | — | `0`, `311`, `37311` | Doanh thu phát sinh gắn với người dùng (`>= 0`) | Tổng giá trị chi tiêu trong kỳ thử nghiệm (đơn vị quy ước) |
| `testgroup` | `string` | Không | — | `a`, `b` | Nhãn phân nhóm thử nghiệm (`a`: đối chứng, `b`: thử nghiệm) | Xác định người dùng nhận trải nghiệm giá hiện hành hay mới |

## 2. Biến Dẫn Xuất Trong Phân Tích & Mô Hình BI

| Tên cột | Kiểu dữ liệu | Công thức / Quy tắc tạo | Ví dụ | Ý nghĩa phân tích |
|---|---|---|---|---|
| `is_payer` | `int64` / `bool` | `revenue > 0` (`1` nếu trả phí, `0` nếu miễn phí) | `0`, `1` | Cờ xác định người dùng chuyển đổi trả phí |
| `is_whale` | `int64` / `bool` | `testgroup = 'a' AND revenue > 1000` | `0`, `1` | Cờ gắn riêng cho `123` tài khoản chi tiêu vùng `37.293–37.433` ở Nhóm A |
| `revenue_excl_whale` | `int64` | `0` nếu `is_whale = 1`, ngược lại giữ nguyên `revenue` | `0`, `3022` | Doanh thu sau khi tách riêng nhóm VIP để chạy kịch bản độ nhạy |
| `payer_segment` | `string` | `a_non_payer`, `b_non_payer`, `a_standard_payer`, `a_whale`, `b_payer` | `a_whale` | Phân loại cấu trúc chi tiêu theo nhóm thử nghiệm |
| `uid_decile` | `int64` / `string` | Chia đều `user_id` thành `10` phân vị (`D1`–`D10`) | `D01`..`D10` | Kiểm tra tính đồng đều ngẫu nhiên hóa theo dải ID |

## 3. Bảng Kích Thước Trong Mô Hình Power BI (`bi/powerbi_project/data/`)

| Bảng | Grain (Mức chi tiết) | Số dòng | Khóa chính | Liên kết |
|---|---|---|---|---|
| `fact_ab_experiment` | 1 dòng = 1 `user_id` | `404.770` | `user_id` | Liên kết nhiều-một tới 3 bảng `dim_*` |
| `dim_testgroup` | 1 dòng = 1 nhóm thử nghiệm (kèm `-1`) | `3` | `group_sk` | Lọc theo `group_name`, `group_role` |
| `dim_payer_segment` | 1 dòng = 1 phân khúc chi tiêu (kèm `-1`) | `5` | `segment_sk` | Lọc theo `segment_short`, `payer_flag` |
| `dim_user_decile` | 1 dòng = 1 phân vị `user_id` (kèm `-1`) | `11` | `decile_sk` | Lọc và kiểm tra ổn định theo `D01`–`D10` |
