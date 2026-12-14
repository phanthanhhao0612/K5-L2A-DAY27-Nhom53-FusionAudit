# Báo cáo cá nhân — PhanThanhHao-2A202603165

## 1. Thông tin thành viên

- **Họ tên:** Phan Thanh Hào
- **MSSV:** 2A202603165
- **Email:** -
- **Bí danh & vai trò trong nhóm:** `P1` — Trưởng guideline (chốt ngưỡng `ket-qua/thresholds.yaml`, ghi lý do từ phân bố `track_health_01..04.csv`; phụ trách CVAT & xác nhận cờ `sequence_01`).

## 2. Phần việc phụ trách và đóng góp cụ thể

- **Ngưỡng đã đề xuất và con số làm căn cứ:**
  - Đề xuất `size_cv: 0.05` (ngưỡng lệch tương đối `2 * size_cv = 10%`): trên `track_health_01..04.csv`, `38/41` track có `size_cv = 0.0000`, 2 track bị đổi ID (`seq03 T4/T6`) có `size_cv = 0.0208–0.0210`, còn lỗi phình kích thước thật (`seq01 T3`) có `size_cv = 0.1111` (`+25%`). Đặt `0.05` tách sạch lỗi trôi kích thước mà không báo chồng lấn với ID swap.
  - Đề xuất giữ nguyên `calib_deg: 0.5` theo tiêu chí lô và chốt `calib_min_frames: 3`, `moving_px: 6.0` sau khi đo 208 cặp camera–frame đối chứng (`max = 4.43 px`, `gap max = 4.48 px`).
- **Một cờ đã xem (`seq / frame / track / camera`, đúng hay sai, vì sao):**
  - `sequence_01 / frame 8 / track_id=4 (xe đỗ) và track_id=7 (xe chạy) / cam03` — cờ **`calib_step`** (`1.10 deg`) & **`calib_cusum`** (`S_max = 167.4 px`): **ĐÚNG (`1/1`)**. Tại frame 7 xe đỗ `T4` chỉ lệch `1.2 px` (`IoU = 0.96`), nhưng sang frame 8 nhảy vọt lên `19.0 px` (`IoU = 0.71`), đồng thời xe chạy `T7` lệch `23.6 px` trong khi điểm LiDAR bên trong cuboid vẫn ôm khít (`379` và `374` điểm). Cả hai nhóm xe cùng lệch từ frame 8, phù hợp với lỗi calibration của `cam03` (`SNS`).
- **Một lần đổi ý khi thấy số liệu mới:**
  - Ban đầu ở vòng thử 1, tôi đề xuất đặt `moving_px: 3.5` và `calib_min_frames: 2` để tăng độ nhạy cho luật đồng bộ. Tuy nhiên khi chạy trên `sequence_02` (sạch), bộ kiểm tra báo 1 cờ sai tại `cam03 f1–2` (`moving-static = 4.1 px`, kiểm tra `T2` & `T7` đều khớp với `IoU >= 0.91`). Nhìn phân bố 208 cặp camera–frame đối chứng có `gap max = 4.48 px`, tôi đổi ý nâng lên `moving_px: 6.0` và `calib_min_frames: 3`, đưa `sequence_02` về `0` cờ sai.
- **Dấu hiệu tin nhất để phân biệt calibration và đồng bộ:**
  - So sánh **trung vị độ lệch của xe đỗ với xe chạy trên cùng camera** kết hợp hệ số chặn `b` và độ dốc `a` của hồi quy theo vận tốc: nếu xe đỗ cũng lệch mạnh tương đương xe chạy (`18.71 px` vs `20.53 px`, `a ≈ 0`, `b = +20.70 px`) và xuất hiện bước nhảy bậc thang ở CUSUM thì nghiêng về **calibration (`SNS`)**; ngược lại xe đỗ khớp (`2.08 px`) còn xe chạy lệch tăng theo vận tốc (`a = +1.98 px/(m/s)`) là **đồng bộ (`SNS`/`PRC`)**.

## 3. Bằng chứng

- Trực tiếp biên soạn và chốt 6 ngưỡng bắt buộc và các ngưỡng mở rộng có `# lý do:` trong [ket-qua/thresholds.yaml](../../ket-qua/thresholds.yaml).
- Ghi nhận T1 (ba nhân chứng frame 0 `sequence_01`) trong [TEAM.md](../../TEAM.md).
- Phụ trách xác nhận 6 lượt mở ảnh cho `sequence_01` (dòng 2–7 trong [ket-qua/audit_log.csv](../../ket-qua/audit_log.csv)) và xác nhận 5/5 cờ trong [ket-qua/flags_01.csv](../../ket-qua/flags_01.csv).

## 4. Exit ticket (3 câu)

1. **Xe đỗ khớp ảnh nhưng xe chạy lệch 10 px. Lỗi nhiều khả năng ở đâu, mã nguyên nhân gì?**
   - **Trả lời:** Nhiều khả năng là **lỗi lệch đồng bộ thời gian (time-sync offset)** giữa camera và LiDAR/nhãn, mã nguyên nhân là **`SNS`** (cảm biến/đồng hồ đồng bộ) hoặc **`PRC`** (quy trình ghép timestamp dữ liệu). Vì xe đỗ đứng yên nên dù ảnh chụp sớm/trễ một khoảng `Δt`, vị trí vật không đổi và vẫn khớp cuboid; còn xe chạy đã di chuyển được một đoạn `v · Δt` theo hướng chuyển động nên hình chiếu trượt khỏi thân xe khoảng `10 px`.
2. **Vì sao phải khóa ngưỡng trước khi chạy sequence 05?**
   - **Trả lời:** Để tránh hiện tượng **rò rỉ dữ liệu / quá khớp (data leakage / overfitting)** khi đánh giá trên tập kiểm tra độc lập (`hold-out`). Nếu nhìn kết quả `sequence_05` rồi mới chỉnh ngưỡng hoặc sửa luật, chỉ số bắt lỗi và số cờ sai không còn phản ánh năng lực tổng quát thực tế của bộ QC trên dữ liệu chưa từng thấy trong vận hành thật.
3. **Cờ `implied_speed` báo 80 m/s ở một xe con. Hai nguyên nhân có thể, và một lượt mở ảnh để phân biệt.**
   - **Trả lời:** Hai nguyên nhân phổ biến nhất là: (1) **Hoán đổi ID (ID swap)** giữa hai xe ở gần nhau giữa hai frame liền kề (cả hai cuboid đều nằm đúng trên hai chiếc xe thật có điểm LiDAR, chỉ bị tráo `track_id` như cặp `T4–T6` ở `sequence_03 f11->12`); hoặc (2) **Lỗi đặt sai vị trí cuboid / nhảy hộp đột biến (bad box / teleport)** khiến một cuboid bị kéo văng ra khoảng trống hoặc vị trí sai hoàn toàn. Chỉ cần **1 lượt mở ảnh** tại frame xảy ra bước nhảy (xem cuboid chiếu lên ảnh camera và đối chiếu vị trí/kích thước hai xe lân cận): nếu cuboid vẫn ôm khít một chiếc xe thật khác cạnh đó (thường kèm thay đổi nhẹ kích thước `l, w, h`) thì là **ID swap**, còn nếu cuboid rơi ra chỗ không có xe hoặc lệch hẳn khỏi thân xe thì là **bad box / kéo nhầm tọa độ**.
