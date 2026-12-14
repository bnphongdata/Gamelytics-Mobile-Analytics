# Báo Cáo Phân Tích Thử Nghiệm A/B: Gamelytics Mobile Analytics

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**Phạm vi dữ liệu:** `404.770` người dùng duy nhất (`ab_test.csv`)

## 1. Tóm Tắt Kết Quả & Khuyến Nghị Chính

**Khuyến nghị chính:** Tạm hoãn triển khai đại trà phương án B cho tới khi xác minh được nguồn gốc của `123` tài khoản chi tiêu lớn (VIP) ở Nhóm A.

Thoạt nhìn tổng doanh thu, Nhóm B vượt Nhóm A (`5.421.603` so với `5.136.189` đơn vị doanh thu, tương ứng ARPU tăng `+5,26%`). Tuy nhiên, mức chênh lệch này chưa đạt ý nghĩa thống kê (`Welch p = 0,533`; khoảng tin cậy Bootstrap `95%` cho `B - A` từ `-3,05` đến `+5,42`), trong khi tỷ lệ chuyển đổi trả phí ở Nhóm B giảm `-0,063` điểm phần trăm (`0,891%` so với `0,954%`, `p = 0,035`).

Khi bóc tách sâu phân phối người trả phí, kết luận bị chi phối bởi một cấu trúc hai thái cực rất rõ ở Nhóm A: chỉ `123` tài khoản VIP (`0,06%` người dùng Nhóm A) chi từ `37.293` đến `37.433` đã tạo ra tới `89,37%` tổng doanh thu Nhóm A (`4.590.252`). Trong khi đó, toàn bộ `1.805` người trả phí ở Nhóm B chi tiêu đều đặn trong vùng `2.000`–`4.000` (gấp gần 10 lần tệp phổ thông A), nhưng không có bất kỳ giao dịch nào vượt ngưỡng `4.000`. Chỉ cần Nhóm A phát sinh thêm `8` tài khoản VIP là lợi thế doanh thu `+285.414` của Nhóm B sẽ biến mất hoàn toàn.

## 2. Chất Lượng Dữ Liệu & Tính Hợp Lệ Thí Nghiệm

- **Tính toàn vẹn:** Toàn bộ `404.770` dòng đều có `user_id` duy nhất từ `1` đến `404.770`, không có giá trị trống, không trùng lặp, không có người dùng ở cả hai nhóm và không có giao dịch âm. Tổng doanh thu trước và sau làm sạch khớp tuyệt đối ở mức `10.557.792`.
- **Cân bằng phân nhóm (SRM):** Nhóm A có `202.103` người (`49,93%`), Nhóm B có `202.667` người (`50,07%`), kiểm định Chi-square đạt `p = 0,375` (cân bằng đạt chuẩn).
- **Cân bằng theo dải `user_id`:** Lưu lượng giữa A và B phân bố đồng đều qua cả `10` phân vị ID (`Chi-square = 9,72`, `p = 0,374`). Các tài khoản VIP ở Nhóm A cũng xuất hiện rải rác ở tất cả `10` phân vị (`4`–`21` VIP mỗi phân vị, `p = 0,055`), loại trừ khả năng lỗi dồn vào một lô ID cụ thể.

## 3. So Sánh Chỉ Số Chính & Kiểm Định Thống Kê

| Chỉ số | Nhóm A (Đối chứng) | Nhóm B (Thử nghiệm) | Chênh lệch (`B - A`) | Kiểm định & Độ lớn tác động |
|---|---:|---:|---:|---|
| Số người dùng | `202.103` | `202.667` | `+564` | SRM `p = 0,375` |
| Số người trả phí | `1.928` | `1.805` | `-123` | A gồm `1.805` phổ thông + `123` VIP |
| Tỷ lệ chuyển đổi | `0,954%` | `0,891%` | `-0,063` điểm % (`-6,64%`) | `z = -2,11`, `p = 0,035`, `Cramér V = 0,0033` |
| Tổng doanh thu | `5.136.189` | `5.421.603` | `+285.414` (`+5,56%`) | Khớp tổng `10.557.792` |
| ARPU | `25,41` (`SD: 920,77`) | `26,75` (`SD: 287,32`) | `+1,34` (`+5,26%`) | Welch `p = 0,533`; Boot CI `[-3,05; +5,42]` |
| ARPPU Trung bình | `2.664,00` | `3.003,66` | `+339,66` (`+12,75%`) | Welch `p = 0,100`; Boot CI `[-79,0; +747,7]` |
| ARPPU Trung vị (IQR) | `311` (`IQR: 104`) | `3.022` (`IQR: 965`) | `+2.711` | Mann-Whitney `p < 0,001`; `|delta| = 0,872` |

## 4. Phân Tích Phân Phối & Kiểm Chứng Độ Nhạy

Toàn bộ kết quả đã được tính lại độc lập trên DuckDB SQL (`sql/03_analysis.sql`) với sai lệch bằng `0` so với Python. Phân tích độ nhạy cho thấy hai hướng rẽ hoàn toàn đối lập:

| Kịch bản kiểm tra | ARPU Nhóm A | ARPU Nhóm B | Chênh lệch (`B - A`) | Kết luận |
|---|---:|---:|---:|---|
| Toàn bộ dữ liệu (gốc) | `25,41` | `26,75` | `+1,34` (`+5,26%`) | `p = 0,533`, chưa đủ tin cậy chọn B |
| Loại trừ `123` VIP ở Nhóm A | `2,70` | `26,75` | `+24,05` (`+889,7%`) | `p < 0,001`, B thắng áp đảo |
| Chặn trần `P99` người trả phí | `25,41` | `26,75` | `+1,34` (`+5,27%`) | `p = 0,532`, không đổi kết quả |
| Chẻ đôi `user_id` lẻ / chẵn | `27,10` / `23,72` | `28,21` / `25,30` | Nhất quán 2 nửa | `p = 0,724` và `p = 0,590` |

## 5. Kết Luận & Những Việc Cần Làm

| Hành động ưu tiên | Người phụ trách | Thời hạn | Tiêu chí hoàn thành |
|---|---|---|---|
| Kiểm tra log thanh toán của `123` `user_id` VIP (`37.293`–`37.433`) ở Nhóm A | Data Engineering & Payment Ops | Trong `48` giờ | Xác nhận giao dịch thật hay lỗi ghi nhận |
| Kiểm tra giao diện cửa hàng Nhóm B có ẩn hoặc giới hạn gói nạp `> 4.000` không | Product Manager & Client Dev | Trong `3` ngày | Đảm bảo không làm mất gói mua giá trị cao |
| Chạy thử nghiệm giữ lại `10`–`15%` (holdout) sau khi mở lại gói VIP cho Nhóm B | Growth & Product Analytics | `1`–`2` tuần tiếp theo | Xác nhận nhân quả tăng ARPU đại trà mà không mất VIP |
