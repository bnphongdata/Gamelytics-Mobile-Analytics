# Kiểm Chứng Chéo & Phân Tích Độ Nhạy

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**Nguồn kiểm chứng:** `sql/03_analysis.sql` (DuckDB) đối chiếu với `src/gamelytics_ab/analysis.py` (Python/SciPy)

## 1. Kiểm Chứng Chéo Độc Lập Giữa DuckDB SQL và Python

Toàn bộ các chỉ số chính được tính lại độc lập bằng bộ truy vấn SQL trong `sql/03_analysis.sql` trên bảng sạch `ab_test_clean` và đối chiếu tự động với kết quả Python:

| Chỉ số đối chiếu | Kết quả Python | Kết quả DuckDB SQL | Chênh lệch tuyệt đối |
|---|---:|---:|---:|
| Người dùng Nhóm A / Nhóm B | `202.103` / `202.667` | `202.103` / `202.667` | `0` |
| Người trả phí Nhóm A / Nhóm B | `1.928` / `1.805` | `1.928` / `1.805` | `0` |
| Tổng doanh thu Nhóm A / Nhóm B | `5.136.189` / `5.421.603` | `5.136.189` / `5.421.603` | `0` |
| ARPU Nhóm A / Nhóm B | `25,41` / `26,75` | `25,41` / `26,75` | `0,0` |
| Trung vị người trả phí A / B | `311` / `3.022` | `311` / `3.022` | `0,0` |
| Số VIP (`>1.000`) ở Nhóm A | `123` | `123` | `0` |

## 2. Phân Tích Độ Nhạy Qua Các Kịch Bản Thay Thế

| Kịch bản thử nghiệm | Cơ sở so sánh | Kết quả chính (`B vs A`) | p-value | Kết luận có đổi không? |
|---|---|---|---|---|
| **Gốc (Toàn bộ `404.770` users)** | Giữ nguyên cả `123` VIP ở A | ARPU `+1,34` (`+5,26%`); CR `-0,063 điểm %` | ARPU `p = 0,533`; CR `p = 0,035` | Không đủ cơ sở chọn B |
| **Loại trừ `123` VIP ở Nhóm A** | Chỉ so tệp phổ thông (`1.805` vs `1.805`) | ARPU `+24,05` (`+889,7%`); CR `-0,003 điểm %` | ARPU `p < 0,001`; CR `p = 0,918` | **Đảo chiều:** B thắng áp đảo |
| **Chặn ngưỡng `P99` người trả phí** | Cắt trần ở `37.340,73` (A) và `3.981,92` (B) | ARPU `+1,34` (`+5,27%`) | `p = 0,532` | Không đổi (vì `6,38%` payer A là VIP) |
| **Chẻ đôi theo `user_id` lẻ / chẵn** | Kiểm tra độ ổn định trên 2 nửa mẫu | ID lẻ: `27,10` vs `28,21`; ID chẵn: `23,72` vs `25,30` | `p = 0,724` và `p = 0,590` | Không đổi (nhất quán cả 2 nửa) |

## 3. Hiệu Chỉnh Đa Kiểm Định & Ngưỡng Hòa Vốn

- **Hiệu chỉnh Benjamini-Hochberg FDR qua 10 phân vị ID (`D1`–`D10`):** Khi kiểm định chênh lệch tỷ lệ chuyển đổi ở từng phân vị ID, không có phân vị nào đạt ý nghĩa sau hiệu chỉnh FDR (`0` / `10` phân vị, `q-value` nhỏ nhất là `0,579`). Tác động giảm tỷ lệ chuyển đổi nhẹ của toàn mẫu xuất phát từ sự hiện diện của `123` VIP ở Nhóm A chứ không phải lỗi cục bộ theo dải ID.
- **Ngưỡng hòa vốn VIP:** Chênh lệch tổng doanh thu hiện tại giữa B và A là `+285.414` (`5.421.603 - 5.136.189`), trong khi doanh thu trung bình mỗi VIP ở Nhóm A là `37.319,12`. Chỉ cần nhóm A có thêm **`8` tài khoản VIP** (`285.414 / 37.319,12 = 7,65`) thì toàn bộ lợi thế doanh thu của Nhóm B sẽ bị xóa sạch.

## 4. Giả Định, Giới Hạn & Mức Độ Chắc Chắn

- **Giới hạn dữ liệu:** Không có biến thời gian (`timestamp`), loại thiết bị, quốc gia hay lịch sử giao dịch lặp lại của từng người dùng. Do đó, dữ liệu không cho phép xác minh trực tiếp `123` VIP ở Nhóm A là người dùng nạp gói lớn thật sự hay là lỗi ghi nhận kỹ thuật.
- **Mức độ bằng chứng:** Thử nghiệm có phân bổ ngẫu nhiên đạt chuẩn (`SRM p = 0,375`), nên kết luận về sự khác biệt phân phối chi tiêu giữa hai nhóm là chắc chắn về mặt thống kê, nhưng **quyết định triển khai B** đang ở mức rủi ro cao cho tới khi xác minh được nguồn gốc `123` tài khoản VIP.
