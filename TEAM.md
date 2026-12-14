# Team · Day 27

## Thông tin nhóm

- Tên nhóm (mã nhóm): Nhom53
- Lớp / Level: K5-L2A
- Nhánh thực hiện: C (gồm các luật nhánh B, CUSUM, hồi quy và Xưởng tính năng CVAT)
- Repo nhóm: `K5-L2A-DAY27-Nhom53-FusionAudit`

## Thành viên

Nhóm có 4 thành viên. Dùng cột `Bí danh` (`P1` … `P4`) khi ghi cột `reviewer` trong `ket-qua/audit_log.csv`.

| STT | Họ tên | MSSV | Email | Bí danh | Vai trò |
| --: | ------ | ---- | ----- | ------- | ------- |
|   1 | Phan Thanh Hào | 2A202603165 | - | P1 | Trưởng guideline (chốt ngưỡng `thresholds.yaml`, ghi lý do từ phân bố; phụ trách CVAT `sequence_01`) |
|   2 | Nguyễn Thanh Thản | 2A202603202 | - | P2 | Người chạy lệnh & kỹ thuật (`labkit`, `fusion_checks_l2.py`, luật mở rộng nhánh B/C, giữ tên tệp & tag `lock-d27`; phụ trách CVAT `sequence_02`) |
|   3 | Đào Quang Tuấn | 2A202603194 | - | P3 | Trưởng nhật ký kiêm Điều phối (`audit_log.csv`, giữ quỹ 30 lượt, `check_report.md`, `group_report.md`, 5 slide `present.pdf`; phụ trách CVAT `sequence_03`) |
|   4 | Nguyễn Đại | 2A202603072 | - | P4 | Trưởng QC (`qc6.csv`, `decision.md`, phân biệt calibration/đồng bộ, kiểm mỗi nhận định có một con số; phụ trách CVAT `sequence_04`) |

Chia sequence 01–04 cho các máy: `sequence_01` (P1), `sequence_02` (P2), `sequence_03` (P3), `sequence_04` (P4). Trưởng nhật ký (P3) là người duy nhất ghi `ket-qua/audit_log.csv` để quỹ 30 lượt không bị đếm trùng (01–04 dùng 24 lượt. P1 xem thêm 6 lượt trên 05. Tổng theo P1–P4 lần lượt là 12, 4, 8 và 6 lượt, đã dùng 30/30).

## Ghi nhận T1 · Ba nhân chứng (frame 0, sequence 01)

- Xe đỗ track: `track_id=4` (tốc độ trung vị `0.36 m/s`, `l=4.35 m`, `372` điểm LiDAR trong cuboid; độ lệch hình chiếu frame 0: `cam01=1.57 px`, `cam03=1.27 px`, `cam05=2.94 px`).
- Xe chạy track: `track_id=7` (tốc độ trung vị `13.05 m/s`, `l=4.78 m`, `380` điểm LiDAR trong cuboid; độ lệch hình chiếu frame 0: `cam01=0.78 px`, `cam03=2.95 px`, `cam05=2.27 px`).
- Nhân chứng đang bất đồng (nếu có): Không có bất đồng ở frame 0 của `sequence_01` — cả 3 nhân chứng (điểm LiDAR, ảnh `cam01/cam03/cam05`, cuboid 3D) đều khớp nhau (mọi track đều lệch < `3.5 px` / < `0.20°`). Bất đồng trên `sequence_01` chỉ bắt đầu xuất hiện về sau ở `cam03` từ frame 8 (lệch calibration `1.10°` ≈ `19.2 px`) và ở `track_id=3` từ frame 10 (`size_drift` +25%).

## Cá nhân

Báo cáo cá nhân và Exit ticket của bốn thành viên

- `report/team/2A202603165_PhanThanhHao.md`
- `report/team/2A202603202_NguyenThanhThan.md`
- `report/team/2A202603194_DaoQuangTuan.md`
- `report/team/2A202603072_NguyenDai.md`
