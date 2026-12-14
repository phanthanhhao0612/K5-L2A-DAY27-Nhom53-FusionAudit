# Báo cáo nhóm · Day 27 (Nhóm 53 — K5-L2A)

## 1. Thông tin nhóm

- **Tên nhóm:** Nhom53
- **Lớp / Level:** K5-L2A
- **Nhánh thực hiện:** C (gồm các luật nhánh B, CUSUM, hồi quy và Xưởng tính năng CVAT)
- **Repo nhóm:** `K5-L2A-DAY27-Nhom53-FusionAudit`
- **Danh sách thành viên, MSSV và phân công vai:** xem [TEAM.md](../../TEAM.md)
  - `P1` — Phan Thanh Hào (`2A202603165`): Trưởng guideline, phụ trách CVAT `sequence_01`.
  - `P2` — Nguyễn Thanh Thản (`2A202603202`): Người chạy lệnh & kỹ thuật (luật Nhánh B/C, `lock-d27`, `fusion_doctor.py`), phụ trách CVAT `sequence_02`.
  - `P3` — Đào Quang Tuấn (`2A202603194`): Trưởng nhật ký kiêm Điều phối (`audit_log.csv`, `check_report.md`, `group_report.md`, `present.pdf`), phụ trách CVAT `sequence_03`.
  - `P4` — Nguyễn Đại (`2A202603072`): Trưởng QC (`qc6.csv`, `decision.md`, phân biệt calibration vs đồng bộ), phụ trách CVAT `sequence_04`.

## 2. Tóm tắt ngưỡng và kết quả kiểm định (`sequence_01..04`)

- **Bảng ngưỡng thực hành 01–04, dùng để tạo mốc `lock-d27`:** xem [ket-qua/thresholds.yaml](../../ket-qua/thresholds.yaml).
  - Giữ nguyên tiêu chí lô `calib_deg: 0.5` (`≈ 9 px` tại tâm ảnh với `fx = 1000 px`).
  - Nhóm chọn 6 ngưỡng bắt buộc và cấu hình thêm 5 luật B/C dựa trên 41 track và 208 cặp camera–frame đối chứng (tinh chỉnh `moving_px: 3.5 -> 6.0` và `calib_min_frames: 2 -> 3` sau khi ghi nhận 1 cờ sai trên `sequence_02 cam03 f1–2` ở vòng thử đầu).
- **Bảng đúng/sai bộ kiểm tra và tách calibration vs đồng bộ:** xem [ket-qua/check_report.md](../../ket-qua/check_report.md).
  - Precision tổng hợp trên 11 luật (6 luật gốc + 5 luật Nhánh B/C): **`19 / 19`** cờ đúng (`0` cờ sai trên `sequence_02` sạch).
  - Ước lượng Recall (Nhánh C): **`7 / 7`** lỗi độc lập nhóm đã xác nhận (mẫu số là tập lỗi nhóm tìm được, không có nhãn chuẩn golden).
  - **Tách Calibration vs Đồng bộ định lượng:**
    - `sequence_01 cam03` (`f8–19`): xe đỗ nhảy `1.37 -> 18.71 px`, xe chạy nhảy `2.89 -> 20.53 px`, CUSUM tĩnh báo đúng điểm đổi **frame 8** (`S_max = 167.4 px`), hồi quy `a = -0.100 ≈ 0`, `b = +20.70 px`, góc xoay sai `+0.90°` → **Calibration (`SNS`)**.
    - `sequence_03 cam05` (`f0–19`): xe đỗ khớp sát (`2.08 px`), xe chạy lệch mạnh (`9.59 px`; `f0–9: 12.48 px`), CUSUM tĩnh = `0.0 px`, hồi quy `a = +1.981 px/(m/s)`, `b = +1.28 px`, độ trễ ước lượng `Δt ≈ +179.4 ms` → **Đồng bộ thời gian (`SNS` / `PRC`)**.
- **Quỹ lượt mở ảnh đã dùng:** **`24 / 30` lượt** (`sequence_01`: 6, `sequence_02`: 4, `sequence_03`: 8, `sequence_04`: 6; tối đa `2/3` lượt mỗi track) cho thực hành, cộng **`6` lượt** cho hold-out `sequence_05`, tổng **`30 / 30`**. Chi tiết trong [ket-qua/audit_log.csv](../../ket-qua/audit_log.csv).

## 3. Kết quả sequence kiểm tra (`sequence_05` hold-out)

Đã chạy **đúng một lần** sau tag `lock-d27` (`3b23e40`) với mã và ngưỡng giữ nguyên. [CSV hold-out](../../ket-qua/flags_holdout.csv) có **6 cờ**, quy về hai vấn đề sau khi [đối chiếu số liệu](../../ket-qua/check_report.md).

| Phạm vi | Kết quả | Quyết định |
| --- | --- | --- |
| cam01 f12–19 | 2 cờ calibration. Ngoại tham số đổi +0.70° tại f12, `calib_step` báo 0.75°, CUSUM vượt ngưỡng ở f13. Loại T3/T8, trung vị xe đỗ tăng 2.31 → 13.78 px, xe chạy tăng 2.27 → 11.64 px. | Rework ngoại tham số từ f12, mã SNS. |
| T3 và T8 ở bước f14→15 | 2 cờ tốc độ (95 / 91 m/s) và 2 cờ gia tốc (947 / 943 m/s²). Ghép chéo ID làm quãng đường giảm từ 9.46 / 9.09 m xuống 0.038 / 0.654 m. | Rework ID f15–19, mã LBL. Giữ hình học hộp. |

Sau lần chạy, nhóm dùng 6 lượt còn lại của quỹ để xem ảnh. Xe đỗ T5 khít ở f11 rồi lệch ở f12. Xe chạy T9 lệch cùng kiểu ở f12, khẳng định đây là calibration. Trên cam05, nhóm xem T3 ở f14 rồi T3 và T8 ở f15. Cả ba hình chiếu đều khít xe thật. Ghép chéo quỹ đạo và đối chiếu kích thước củng cố kết luận đổi ID. Mốc CUSUM ở f13 và vị trí T8 tại f14 được kiểm bằng số liệu. **Nhóm đánh giá 6/6 cờ hold-out đúng** khi kết hợp ảnh và số liệu. Năm cờ có lượt xem trong khoảng frame báo. Cờ CUSUM được kiểm bằng số liệu. Kết quả 19/19 và 7/7 ở mục 2 chỉ áp dụng cho 01–04.

## 4. Quyết định bàn giao và điều kiện

Phiếu QC gắn cờ nhãn 3D với camera dùng để kiểm chứng. Khi mã gốc là LBL hoặc MDL, chỉ sửa track được nêu và giữ cảm biến. Mỗi cờ tính một lần. Tổng hợp quyết định theo đơn vị nhỏ nhất (chi tiết trong [ket-qua/qc6.csv](../../ket-qua/qc6.csv) và [ket-qua/decision.md](../../ket-qua/decision.md)):

- **`sequence_01`:** **Rework** `cam03 f8–19` (`SNS`, hiệu chuẩn lại yaw bù `~ -0.90°` để lệch `< 0.5°`) và **Rework** `track T3 f10–19` (`LBL`, thu gọn `l` từ `5.44 m` về `~4.35 m` khớp cụm LiDAR); **Release** cảm biến `cam01`, `cam05` và đoạn `cam03 f0–7`.
- **`sequence_02`:** **Release** toàn bộ sequence (`cam01/03/05`, `T1..T10`, `0` cờ trên cả 11 luật, đã kiểm mẫu 4 lượt).
- **`sequence_03`:** **Rework** `cam05 f0–19` (`SNS/PRC`, đồng bộ lại timestamp sau khi kiểm tra chiều bù với `Δt ≈ +179.4 ms`, để `abs(a) < 0.5 px/(m/s)`), **Rework** `T2 f6–9` (`LBL`, xoay trả yaw `180°`), và **Rework** cặp `T4–T6 f12–19` (`LBL`, tách hoán đổi ID tại `f11->12`); **Release** cảm biến `cam01`, `cam03`.
- **`sequence_04`:** **Rework** `T5 f0–19` (`LBL`, thu gọn `l` từ `9.50 m` về `~4.77 m` khớp LiDAR) và **Rework** `T90 f4–11` (`MDL/LBL`, xóa box ma `0` điểm LiDAR, `IoU = 0.04`); **Release** cảm biến cả 3 camera (riêng `cam03` sạch hoàn toàn và không chứa `T5`/`T90`).
- **`sequence_05`:** **Rework** cam01 f12–19 và cặp ID T3/T8 f15–19. **Release** cảm biến cam01 f0–11, cam03 và cam05. Dòng cam05 trong QC6 ghi việc sửa nhãn chung vì thấy được cả hai track ở f14 và f15.

## 5. Tổng hợp đóng góp và phần nâng cao

- **Đóng góp cá nhân & Exit ticket (4 thành viên):**
  - [2A202603165_PhanThanhHao.md](2A202603165_PhanThanhHao.md)
  - [2A202603202_NguyenThanhThan.md](2A202603202_NguyenThanhThan.md)
  - [2A202603194_DaoQuangTuan.md](2A202603194_DaoQuangTuan.md)
  - [2A202603072_NguyenDai.md](2A202603072_NguyenDai.md)
- **Xưởng tính năng CVAT** — [Ba thẻ tính năng và cách đo](../../ket-qua/cvat_features.md) được triển khai trong [Fusion Doctor](../../ket-qua/tinh-nang/fusion_doctor.py). Mô phỏng bù yaw −0.90° tại 01/cam03 f8–19 giảm trung vị từ 18.71 xuống 2.24 px. Trên cùng 48 quan sát xe đỗ dùng để chọn góc, số quan sát dưới 0.5° tăng từ 0/48 lên 48/48.
- [Báo cáo HTML](../../ket-qua/tinh-nang/fusion_doctor_report.html) đề xuất 12 lượt, 11/12 khớp nhật ký. Tại 02/cam01 f10, công cụ chọn T4 còn nhóm xem T6. Đây là so sánh hồi cứu. Nhóm thực tế dùng 24 lượt cho 01–04 và 6 lượt cho 05.
- **Trình bày** — [5 slide](../../ket-qua/present.pdf), đúng yêu cầu T6; slide demo Xưởng tính năng tách riêng tại [tinh-nang/demo_fusion_doctor.pdf](../../ket-qua/tinh-nang/demo_fusion_doctor.pdf). Slide 4 trình bày 6 cờ hold-out và slide 5 nêu điều kiện bàn giao.
- **Kiểm tra hỗ trợ AI** — Dùng mã và số liệu để rà soát báo cáo, slide và công cụ. Đã đối chiếu 41 dòng sức khỏe track và 19 cờ với kết quả chạy lại 01–04, kiểm quỹ lượt bằng nhật ký và tính lại góc bù. Trên 05, đối chiếu bước đổi ngoại tham số với độ lệch hai nhóm xe và so quãng đường giữ ID với ghép chéo ID. Kiểm thêm phạm vi đồng bộ 03/cam05 theo từng xe bằng [sync_dt_per_track.py](../../ket-qua/tinh-nang/sync_dt_per_track.py): trung vị Δt là +186 ms ở f0–9 (25 mẫu), +133 ms ở f10–19 (8 mẫu) và +180 ms toàn chuỗi (33 mẫu). Camera đối chứng 03/cam01 có trung vị +4 ms toàn chuỗi ([check_report.md, mục 3.3](../../ket-qua/check_report.md)). Không cung cấp ảnh camera cho AI.
