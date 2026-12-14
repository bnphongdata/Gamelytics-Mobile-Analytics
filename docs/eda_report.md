# Báo Cáo Khám Phá Dữ Liệu (EDA 4 Lớp)

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**Dữ liệu:** `ab_test.csv` (`404.770` bản ghi)

## 1. Cấu Trúc Dữ Liệu (Structural Discovery)

Tập dữ liệu gồm `3` cột (`user_id`, `revenue`, `testgroup`), dung lượng `4.350.908` byte, phân tách bằng dấu chấm phẩy (`;`). Khóa `user_id` liên tục từ `1` đến `404.770` không bị đứt đoạn, mỗi dòng tương ứng đúng một người dùng duy nhất. Tỷ lệ phân chia hai nhóm là `202.103` người ở Nhóm A (`49,93%`) và `202.667` người ở Nhóm B (`50,07%`).

## 2. Chất Lượng Dữ Liệu (Data Quality Profile)

- **Giá trị thiếu (Null/NaN):** `0` giá trị thiếu trên cả 3 cột.
- **Trùng lặp & Nhiễm chéo:** `0` dòng trùng lặp, `0` `user_id` lặp lại và `0` người dùng xuất hiện ở cả hai nhóm.
- **Giá trị bất thường về dấu/kiểu:** `0` giá trị doanh thu âm, `0` giá trị lẻ thập phân.
- **Tỷ lệ dữ liệu bằng 0 (Zero-inflation):** Khoảng `99,08%` người dùng (`401.037` / `404.770`) có `revenue = 0`, chỉ có `3.733` người trả phí (`0,922%`).

## 3. Thống Kê Mô Tả & Phân Phối (Descriptive Statistics)

Vì `99%` dữ liệu bằng `0` và nhóm người trả phí có độ lệch rất lớn (`Skewness = 40,44` trên toàn Nhóm A và `3,57` trong nhóm trả phí A), việc chỉ đọc giá trị trung bình sẽ che khuất bản chất phân phối. Bảng dưới đây tổng hợp đầy đủ các thước đo bền vững:

| Phân khúc | Số lượng (`n`) | Tổng doanh thu | Trung bình | Độ lệch chuẩn | P25 | Trung vị (P50) | P75 | P90 | P99 | Max | Hệ số Gini |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nhóm A (Toàn bộ) | `202.103` | `5.136.189` | `25,41` | `920,77` | `0` | `0` | `0` | `0` | `0` | `37.433` | — |
| Nhóm B (Toàn bộ) | `202.667` | `5.421.603` | `26,75` | `287,32` | `0` | `0` | `0` | `0` | `0` | `4.000` | — |
| Nhóm A (Trả phí) | `1.928` | `5.136.189` | `2.664,00` | `9.049,04` | `257` | `311` | `361` | `393,3` | `37.340,7` | `37.433` | `0,841` |
| A - Phổ thông (`200`–`400`) | `1.805` | `545.937` | `302,46` | `57,91` | `254` | `305` | `352` | `380` | `398` | `400` | — |
| A - VIP (`37.293`–`37.433`) | `123` | `4.590.252` | `37.319,12` | `25,44` | `37.301` | `37.311` | `37.329` | `37.352,6` | `37.404,1` | `37.433` | — |
| Nhóm B (Trả phí) | `1.805` | `5.421.603` | `3.003,66` | `572,62` | `2.513` | `3.022` | `3.478` | `3.795,8` | `3.981,9` | `4.000` | `0,110` |

## 4. Khám Phá Cấu Trúc & Phân Bố Theo ID (Exploratory Findings)

1. **Khoảng trống chi tiêu tuyệt đối ở Nhóm A:** Giữa mức `400` và `37.293` hoàn toàn không có người dùng nào phát sinh doanh thu. Toàn bộ `1.928` người trả phí Nhóm A tách rời thành `1.805` người phổ thông (`10,63%` doanh thu A) và `123` tài khoản VIP (`89,37%` doanh thu A).
2. **Sự trùng khớp số lượng ở tệp phổ thông:** Nhóm B có chính xác `1.805` người trả phí (bằng đúng số lượng người trả phí phổ thông của Nhóm A), chi tiêu phân bố đều trong dải `2.000`–`4.000` (`Skewness = -0,039`, `Gini = 0,110`) và không có bất kỳ điểm ngoại lai nào theo tiêu chuẩn Modified Z-Score (`0` ca so với `123` ca ở Nhóm A).
3. **Phân bố theo `user_id`:** Khi chia `user_id` thành `10` phân vị (`D1`–`D10`), lưu lượng Nhóm A/B cân bằng quanh `50%` (`Chi-square = 9,72`, `p = 0,374`) và `123` tài khoản VIP của Nhóm A xuất hiện rải rác ở tất cả `10` phân vị (`4` đến `21` VIP mỗi phân vị, `p = 0,055`). Điều này loại trừ giả thuyết `123` VIP bị dồn vào một dải ID lỗi cục bộ.
