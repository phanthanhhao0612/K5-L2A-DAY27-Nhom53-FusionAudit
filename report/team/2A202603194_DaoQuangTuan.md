# Báo cáo cá nhân — DaoQuangTuan-2A202603194

## 1. Thông tin thành viên

- **Họ tên:** Đào Quang Tuấn
- **MSSV:** 2A202603194
- **Email:** -
- **Bí danh & vai trò trong nhóm:** `P3` — Trưởng nhật ký kiêm Điều phối (quản lý độc quyền `ket-qua/audit_log.csv` giữ quỹ ≤ 30 lượt, lập bảng precision `ket-qua/check_report.md`, tổng hợp `report/team/group_report.md` và thiết kế 5 slide `ket-qua/present.pdf` cùng slide demo `ket-qua/tinh-nang/demo_fusion_doctor.pdf`; phụ trách CVAT `sequence_03`).

## 2. Phần việc phụ trách và đóng góp cụ thể

- **Ngưỡng đã đề xuất và con số làm căn cứ:**
  - Đề xuất `yaw_jump_deg: 120` và `v_max_car_ms: 50`: trên toàn bộ 41 track ở `track_health_01..04.csv`, `40/41` track có `max_yaw_jump_deg = 0.0°` (duy nhất `seq03 T2` nhảy `180.0°` tại `f5->6` và `f9->10`), và tốc độ bước hợp lệ lớn nhất của xe thật chỉ `14.1 m/s` trong khi cặp hoán đổi ID `seq03 T4 & T6` nhảy tới `84.4–84.5 m/s` tại `f11->12`.
  - Quản lý ngân sách mở ảnh ở mức **`24 / 30` lượt** cho 4 sequence thực hành (tối đa `2/3` lượt mỗi track, `8/10` lượt mỗi sequence), dành **6 lượt** cho hold-out `sequence_05`. P1 đã dùng đủ 6 lượt này, nâng tổng số lên **30/30**.
- **Một cờ đã xem (`seq / frame / track / camera`, đúng hay sai, vì sao):**
  - `sequence_03 / frame 3 / track_id=1 (xe đỗ) và track_id=10 (xe chạy) / cam05` — cờ **`moving_only`** (`moving-static = 9.7 px`) & **`sync_vel_reg`** (`a = +1.98 px/(m/s)`): **ĐÚNG (`1/1`)**. Xe đỗ `T1` (`0.54 m/s`) khớp rất sát (`3.1 px`, `IoU = 0.97`), còn xe chạy `T10` (`12.88 m/s`) có IoU thấp (0.35), tương tự T8 ở f14 (0.42). Hai khoảng cách 92.3 và 98.3 px đo đến detection gần nhất có dấu hiệu ghép nhầm nên bị loại khi ước lượng độ trễ (mục 3.3 của báo cáo kiểm tra). Đề xuất kiểm tra lại đồng bộ `cam05` trên cả chuỗi `f0–19` (`Δt ≈ +179.4 ms`).
- **Một lần đổi ý khi thấy số liệu mới:**
  - Ban đầu khi chỉ nhìn cờ mặc định `moving_only`, tôi tưởng lỗi đồng bộ ở `sequence_03 cam05` chỉ xảy ra ở nửa đầu chuỗi (`frame 0–9`) rồi tự hết ở `frame 10–19`. Nhưng khi xem số liệu hồi quy vận tốc tách hai nửa (`f0–9: a = +2.17`, `f10–19: a = +1.74`) và mở kiểm `T8` ở `f14` (IoU thấp, có thể ghép nhầm detection), tôi nhận ra độ lệch px trung vị giảm ở nửa sau nhưng vẫn có tín hiệu đồng bộ ở cả hai nửa, với `Δt ≈ +179 ms` ước lượng trên toàn chuỗi — từ đó điều chỉnh phạm vi Rework từ `f0–9` thành `f0–19`.
- **Dấu hiệu tin nhất để phân biệt calibration và đồng bộ:**
  - Kiểm tra **cặp đối chứng 1 xe đỗ + 1 xe chạy ngay trên cùng 1 frame và cùng 1 camera**: ở `seq03 cam05 f3`, xe đỗ `T1` lệch chỉ `3.1 px` trong khi xe chạy T10 có IoU 0.35. Để kiểm tra chẩn đoán đồng bộ, nhóm dùng thêm hệ số hồi quy dương và trung vị độ trễ +180 ms trên 33 mẫu sau lọc.

## 3. Bằng chứng

- Ghi và kiểm soát 24 dòng thực hành 01–04 trong [ket-qua/audit_log.csv](../../ket-qua/audit_log.csv) (trong đó trực tiếp kiểm 8 lượt cho `sequence_03`, dòng 12–19) và xác nhận 9/9 cờ trong [ket-qua/flags_03.csv](../../ket-qua/flags_03.csv).
- Lập bảng Precision, nhật ký chỉnh ngưỡng trên `sequence_02` và bảng Nhánh B/C trong [ket-qua/check_report.md](../../ket-qua/check_report.md).
- Biên soạn [report/team/group_report.md](group_report.md) 5 slide trình bày [ket-qua/present.pdf](../../ket-qua/present.pdf) và slide demo [demo_fusion_doctor.pdf](../../ket-qua/tinh-nang/demo_fusion_doctor.pdf).

## 4. Exit ticket (3 câu)

1. **Xe đỗ khớp ảnh nhưng xe chạy lệch 10 px. Lỗi nhiều khả năng ở đâu, mã nguyên nhân gì?**
   - **Trả lời:** Khả năng cao nhất là **lệch đồng bộ thời gian** giữa timestamp camera và LiDAR, mã nguyên nhân **`SNS`** (cảm biến/hệ đồng bộ thời gian) hoặc **`PRC`** (quy trình đồng bộ/gán nhãn thời gian dữ liệu). Nếu là lỗi calibration thì góc xoay camera sẽ làm cả xe đỗ lẫn xe chạy lệch cùng một mức, chứ không thể để xe đỗ khớp sát trong khi xe chạy lệch 10 px.
2. **Vì sao phải khóa ngưỡng trước khi chạy sequence 05?**
   - **Trả lời:** Vì `sequence_05` là tập kiểm chứng độc lập (hold-out) dùng để đo khả năng tổng quát hóa thật sự của bộ ngưỡng và bộ luật trên dữ liệu chưa nhìn thấy. Nếu không khóa trước bằng tag `lock-d27` mà điều chỉnh sau khi xem kết quả, độ chính xác báo cáo sẽ bị thiên lệch (data leakage) và không đánh giá được rủi ro bỏ sót hay báo sai trên các lô dữ liệu tiếp theo.
3. **Cờ `implied_speed` báo 80 m/s ở một xe con. Hai nguyên nhân có thể, và một lượt mở ảnh để phân biệt.**
   - **Trả lời:** Hai nguyên nhân chính: (1) **Hoán đổi ID (ID swap)** giữa hai xe đứng gần nhau trong cùng frame (như `T4` và `T6` ở `seq03 f11->12` cách nhau `8.44 m` trong `0.1 s`); hoặc (2) **Lỗi kéo nhầm / dịch chuyển đột ngột cuboid (bad box / lỗi tracking qua khoảng mất khung hình)** làm hộp 3D nhảy tới một vị trí không phải xe ban đầu. Dùng **1 lượt mở ảnh** ở frame ngay sau bước nhảy: quan sát xem cuboid mới có ôm sát một xe thật khác ở cạnh đó (ID swap) hay đang rơi lệch khỏi xe/vào khoảng trống (bad box).
