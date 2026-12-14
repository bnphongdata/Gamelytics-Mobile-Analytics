# Tài Liệu Yêu Cầu Nghiệp Vụ & Khung Quyết Định (BRD)

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**Lĩnh vực:** Gaming & Mobile App Monetization  
**Nguồn dữ liệu:** `ab_test.csv` (`404.770` người dùng duy nhất)

## 1. Bối Cảnh & Vấn Đề Kinh Doanh

Đội ngũ sản phẩm game di động vừa kết thúc một thử nghiệm A/B chia đôi lưu lượng người dùng giữa hai phương án thương mại hóa:

- **Nhóm A (Đối chứng):** Cấu trúc gói mua hiện hành.
- **Nhóm B (Thử nghiệm):** Cấu trúc giá hoặc ưu đãi mới.

Nhìn qua tổng doanh thu thô, nhóm B cao hơn nhóm A (`5.421.603` so với `5.136.189` đơn vị doanh thu), nhưng tỷ lệ người dùng trả phí lại có dấu hiệu giảm (`0,891%` so với `0,954%`). Ban lãnh đạo cần một đánh giá thống kê chặt chẽ để quyết định có nên triển khai phương án B cho toàn bộ người dùng hay không.

## 2. Chủ Sở Hữu Quyết Định & Các Phương Án

- **Người ra quyết định:** Giám đốc Sản phẩm (Head of Product) và Trưởng bộ phận Kinh doanh / Monetization.
- **Các phương án xem xét:**
  1. **Triển khai Nhóm B cho 100% người dùng** nếu phương án B tăng doanh thu bình quân trên mỗi người dùng (ARPU) thực chất mà không làm suy giảm hệ sinh thái người trả phí.
  2. **Giữ nguyên Nhóm A (Hiện trạng)** nếu lợi thế của Nhóm B chỉ là nhiễu thống kê hoặc làm tổn hại tỷ lệ chuyển đổi.
  3. **Tạm hoãn & Kiểm tra phân khúc chi tiêu lớn (VIP)** nếu kết quả bị chi phối bởi một nhóm nhỏ ngoại lai hoặc cấu trúc gói nạp khác biệt.

## 3. Giả Thuyết Đặt Trước & Chỉ Số Đánh Giá

### Giả thuyết kiểm định (`alpha = 0,05`)
- **H1 (Phân bổ mẫu):** Tỷ lệ chia người dùng giữa A và B đạt cân bằng `50/50` (không mắc lỗi Sample Ratio Mismatch ở ngưỡng `p > 0,01`).
- **H2 (Doanh thu trên mỗi người dùng — ARPU):** Nhóm B mang lại ARPU khác biệt có ý nghĩa thống kê so với Nhóm A (`Welch t-test` và `Bootstrap` `5.000` lần).
- **H3 (Tỷ lệ chuyển đổi trả phí — Guardrail):** Tỷ lệ chuyển đổi trả phí của Nhóm B không thấp hơn có ý nghĩa so với Nhóm A (`Two-proportion z-test`).

*Lưu ý:* Mọi phép cắt lát phát sinh thêm sau khi quan sát phân phối chi tiêu (như tách nhóm chi tiêu phổ thông và nhóm VIP trên `1.000`) được phân loại là **phân tích khám phá (Exploratory)** và dùng để đánh giá độ nhạy trước khi ra quyết định.

### Chỉ số chính, chỉ số rào chắn & chi phí sai lầm

| Nhóm chỉ số | Định nghĩa chuẩn | Vai trò |
|---|---|---|
| **ARPU** (Chỉ số mục tiêu) | `SUM(revenue) / COUNT(user_id)` | Đo hiệu quả doanh thu trên toàn bộ tệp người dùng |
| **Conversion Rate** (Rào chắn) | `COUNT(payer) / COUNT(user_id)` | Ngăn tình trạng ép giá quá cao làm giảm số người mua |
| **ARPPU** (Bổ trợ) | `SUM(revenue) / COUNT(payer)` | Đo sức chi tiêu bình quân trên mỗi người trả phí |
| **Gini / Top Share** (Rủi ro) | Mức độ tập trung doanh thu theo người mua | Phát hiện doanh thu phụ thuộc vào một nhóm rất nhỏ VIP |

- **Chi phí sai lầm loại I (Triển khai nhầm Nhóm B):** Nếu `123` tài khoản VIP ở Nhóm A (`4.590.252` doanh thu) là khách hàng thật bị mất khi chuyển sang B, doanh nghiệp đối mặt rủi ro hụt dòng tiền VIP.
- **Chi phí sai lầm loại II (Bỏ lỡ Nhóm B):** Nếu `123` tài khoản VIP ở Nhóm A là lỗi dữ liệu kỹ thuật, việc giữ Nhóm A sẽ bỏ lỡ mức tăng chi tiêu gấp nhiều lần ở tệp người dùng phổ thông.

## 4. Giả Định & Phạm Vi

- Tập dữ liệu `ab_test.csv` không ghi nhận ký hiệu tiền tệ cụ thể nên toàn bộ giá trị `revenue` được báo cáo theo **đơn vị doanh thu quy ước** của hệ thống game.
- Dữ liệu là ảnh chụp ngang theo từng người dùng (1 dòng = 1 `user_id` duy nhất), không có cột thời gian hoặc thuộc tính nhân khẩu học.
