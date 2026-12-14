# Báo cáo cá nhân — NguyenThanhThan-2A202603202

## 1. Thông tin thành viên

- **Họ tên:** Nguyễn Thanh Thản
- **MSSV:** 2A202603202
- **Email:** -
- **Bí danh & vai trò trong nhóm:** `P2` — Người chạy lệnh & kỹ thuật (chạy `check_setup.py`, `labkit`, `fusion_checks_l2.py`, triển khai 5 luật Nhánh B/C và công cụ cộng điểm `fusion_doctor.py`, quản lý Git/tag `lock-d27`; phụ trách CVAT `sequence_02`).

## 2. Phần việc phụ trách và đóng góp cụ thể

- **Ngưỡng đã đề xuất và con số làm căn cứ:**
  - Đề xuất các ngưỡng cho 5 luật mở rộng Nhánh B/C trong `thresholds.yaml`: `cusum_k_px: 4.5` và `cusum_h_px: 12.0` tính từ đoạn sạch `sequence_02` (`mean = 2.27 px`, `std = 0.75 px`, `k = μ + 3σ ≈ 4.5 px`), giúp bắt chính xác frame đổi `f8` của `seq01 cam03` (`S_max = 167.4 px`) với `0` báo sai trên 11 cặp camera×seq sạch.
  - Đề xuất `min_fill_ratio: 0.85` (38/40 track đủ điểm (loại T90) có độ phủ LiDAR tối thiểu dọc chiều dài `>= 0.95`, chỉ `seq01 T3 = 0.80` và `seq04 T5 = 0.50`) và `max_accel_ms2: 100.0` (nhiễu vị trí tự nhiên `<= 25.8 m/s²`, ID swap `T4/T6` đạt `844–850 m/s²`).
- **Một cờ đã xem (`seq / frame / track / camera`, đúng hay sai, vì sao):**
  - `sequence_02 / frame 1 / track_id=2 (xe đỗ) và track_id=7 (xe chạy) / cam03` — cờ thử nghiệm **`moving_only`** (`moving-static = 4.1 px` ở vòng ngưỡng chặt `moving_px=3.5, calib_min_frames=2`): **SAI (`0/1`)**. Khi kiểm tra chi tiết, `T2` lệch `3.6 px` (`IoU = 0.96`), `T7` lệch `8.1 px` (`IoU = 0.91`), cả hai cuboid đều ôm khít thân xe và khớp điểm LiDAR (`357` và `580` điểm) — xác nhận đây là nhiễu ngẫu nhiên trên sequence sạch, là cơ sở để nâng ngưỡng lên `moving_px=6.0` và `calib_min_frames=3`.
- **Một lần đổi ý khi thấy số liệu mới:**
  - Ban đầu tôi định viết luật vật lý chồng lấn BEV (`BEV IoU > 0.2`) và gia tốc `> 10 m/s²` như gợi ý tổng quát cho Nhánh B. Khi chạy thử trên `sequence_02` sạch, tôi phát hiện dữ liệu mô phỏng có nhiễu định vị tự nhiên tạo gia tốc biểu kiến lên tới `25.8 m/s²` và hai xe làn gần nhau (`T7 & T9`) có `BEV IoU` lên tới `0.37`. Nhờ tuân thủ nguyên tắc "luật mới phải đạt 0 cờ sai trên sequence sạch", tôi đổi ý loại bỏ luật BEV overlap thô, điều chỉnh `max_accel_ms2: 100.0` và thay bằng `lidar_fill_ratio` + `iou_2d3d_low` với `0` cờ trên `sequence_02`. Không tính precision riêng cho sequence này vì mẫu số bằng 0.
- **Dấu hiệu tin nhất để phân biệt calibration và đồng bộ:**
  - **Cặp chữ ký toán học CUSUM tĩnh + Hồi quy vận tốc:** Calibration làm CUSUM của nhóm xe đỗ bùng phát ngay tại frame đổi (`seq01 cam03`: `f8`, `S_max = 167.4 px`) với hệ số góc `a ≈ 0` (`-0.10`); ngược lại đồng bộ thời gian giữ CUSUM xe đỗ bằng `0.0 px` nhưng hệ số góc hồi quy dương rõ rệt (`seq03 cam05`: `a = +1.981 px/(m/s)`, ước lượng trễ `Δt = +179.4 ms`).

## 3. Bằng chứng

- Bổ sung 5 luật Nhánh B/C (`calib_cusum`, `sync_vel_reg`, `lidar_fill_ratio`, `iou_2d3d_low`, `phys_accel_jump`) trong [scripts/fusion_checks_l2.py](../../scripts/fusion_checks_l2.py).
- Xuất toàn bộ `ket-qua/track_health_01..04.csv`, [ket-qua/flags_01.csv](../../ket-qua/flags_01.csv)–[flags_04.csv](../../ket-qua/flags_04.csv), và chuẩn bị [ket-qua/flags_holdout.csv](../../ket-qua/flags_holdout.csv).
- Kiểm chứng 4 lượt mở ảnh trên `sequence_02` (dòng 8–11 trong [ket-qua/audit_log.csv](../../ket-qua/audit_log.csv)).
- Thiết kế và triển khai công cụ cộng điểm **`Fusion Doctor`** tại [ket-qua/tinh-nang/fusion_doctor.py](../../ket-qua/tinh-nang/fusion_doctor.py), báo cáo kết quả tại [ket-qua/cvat_features.md](../../ket-qua/cvat_features.md).

## 4. Exit ticket (3 câu)

1. **Xe đỗ khớp ảnh nhưng xe chạy lệch 10 px. Lỗi nhiều khả năng ở đâu, mã nguyên nhân gì?**
   - **Trả lời:** Lỗi nằm ở **đồng bộ thời gian (time-sync)** giữa khung hình camera và đám mây điểm LiDAR/cuboid. Mã nguyên nhân là **`SNS`** (đồng hồ cảm biến lệch pha) hoặc **`PRC`** (pipeline ghép frame theo timestamp bị lệch). Xe đỗ có vận tốc `v ≈ 0` nên độ dịch `v · Δt = 0` và vẫn khớp, trong khi xe chạy có `v > 0` nên sinh độ lệch tỷ lệ thuận với vận tốc.
2. **Vì sao phải khóa ngưỡng trước khi chạy sequence 05?**
   - **Trả lời:** Khóa ngưỡng bằng tag `lock-d27` đảm bảo tính khách quan của phép kiểm chứng hold-out. Nếu sửa ngưỡng sau khi nhìn cờ của `sequence_05`, ta đang vô tình "chỉnh bài theo đáp án" (overfitting/leakage), khiến đánh giá độ tin cậy của bộ auto-QC bị thổi phồng và không còn đáng tin khi áp dụng lên lô dữ liệu mới ngoài thực tế.
3. **Cờ `implied_speed` báo 80 m/s ở một xe con. Hai nguyên nhân có thể, và một lượt mở ảnh để phân biệt.**
   - **Trả lời:** Hai nguyên nhân có thể là: (1) **Đổi ID (ID switch/swap)** giữa hai xe khác nhau ở hai frame liên tiếp (mỗi box vẫn khớp một xe thật có điểm LiDAR, chỉ sai nhãn track ID); và (2) **Lỗi nối track qua khoảng mất dữ liệu hoặc lỗi gán tọa độ box bị nhảy sai chỗ** (cuboid nhảy ra vị trí không có xe thật hoặc nhảy qua khoảng trống thời gian bị thiếu frame). Một lượt mở ảnh tại frame bước nhảy giúp phân biệt ngay: nếu vị trí mới của cuboid ôm khít một chiếc xe thật khác (thường trùng với một track thứ hai cũng nhảy ngược lại) thì là **ID swap**; nếu cuboid nằm lạc vào nền trống/lệch hẳn khỏi mọi xe thì là **lỗi đặt sai box**.
