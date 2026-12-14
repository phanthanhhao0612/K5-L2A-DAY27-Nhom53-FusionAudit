# Xưởng tính năng CVAT · Nhóm 53 (Day 27)

Tài liệu dựa trên [ngay-27/nang-cao-cvat.md](../ngay-27/nang-cao-cvat.md) và `RULES.md`: chỉ ghi số tổng hợp, không dán ảnh dữ liệu, ảnh chụp màn hình CVAT hay nhãn gốc.

## Các thao tác tốn thời gian khi dùng CVAT Community

Số click và thời gian là ước tính của nhóm. Mỗi sequence có 60 góc nhìn tiềm năng. Lượt mở ảnh thực tế được tính theo nhật ký.

| # | Đang làm gì | Tốn bao nhiêu (click / giây / frame phải lướt) | Mong CVAT làm gì | Bản trả phí có chưa? |
| --- | --- | --- | --- | --- |
| 1 | Tìm frame bắt đầu lệch calibration trên 3 camera (`cam01/03/05`) × 20 frame | Phải lướt qua 20 frame × 3 camera = 60 góc nhìn mỗi sequence (~120 click chuyển frame/cam, ~90 giây/seq) mới dò được bước nhảy ở `seq01 cam03 f8` | Hiện thanh **Đèn tín hiệu độ lệch (xanh/vàng/đỏ)** theo từng frame × camera ngay trên timeline và tự nhảy tới frame đổi | Chưa có (bản trả phí chỉ có QA cơ bản cho 2D, chưa có biểu đồ residual 3D–2D) |
| 2 | Phân biệt lỗi calibration vs lệch đồng bộ bằng mắt trên `seq01 cam03` và `seq03 cam05` | Tốn 2–3 lượt mở ảnh/camera để đối chiếu xe đỗ vs xe chạy (~45 giây/lượt + tính tay px) | Tự tách nhóm xe đỗ / xe chạy, hiện chẩn đoán gợi ý (`Calibration` kèm góc bù ° hoặc `Đồng bộ` kèm độ trễ ms) ngay trong panel sidecar | Chưa có |
| 3 | Kiểm tra độ khớp chiều dài cuboid với điểm LiDAR (`seq01 T3`, `seq04 T5`) và box ma (`seq04 T90`) | Phải xoay camera 3D nhiều góc cho từng track ở từng frame (~15 giây/track) mới thấy nửa sau cuboid `T5` (9.50 m) trống rỗng và `T90` có 0 điểm | Hiện cảnh báo tự động ngay trên thanh thuộc tính Track khi `points_in_box < 10`, `fill_ratio < 0.85`, hoặc `yaw` nhảy ~180° kèm nút "Áp dụng sửa gợi ý" | Không có (CVAT không có bộ kiểm tra vật lý & độ phủ LiDAR ở cả bản trả phí) |
| 4 | Chọn thứ tự mở ảnh trong ngân sách 30 lượt | Phải đối chiếu thủ công 4 file `flags_0N.csv` với `audit_log.csv` để không vượt 3 lượt/track và 10 lượt/sequence (~5 phút rà bảng) | Có **Bộ định tuyến lượt mở ảnh** tự xếp hạng Top `(frame, cam, track)` đáng mở nhất kèm bộ đếm quỹ lượt tự động | Không có |

---

## Thẻ 1 · Đèn tín hiệu Camera & Bác sĩ Calibration / Đồng bộ (Tự hiệu chỉnh góc + Ước lượng độ trễ)

| Mục | Nội dung |
| --- | --- |
| Nguồn | Lỗi nhãn/cảm biến thật + chỗ đau số 1 & 2 trong nhật ký |
| Lỗi thật hoặc chỗ đau hôm nay | `seq01 · cam03 · f8–19` (xe đỗ lệch `18.71 px`, xe chạy `20.53 px`, góc xoay `+0.90°`) và `seq03 · cam05 · f0–19` (xe đỗ `2.08 px`, xe chạy `9.59 px`, độ trễ `Δt ≈ +179.4 ms`); duyệt tay tốn tới 60 góc nhìn/sequence |
| Họ lỗi | Calibration (`SNS`) & Đồng bộ thời gian (`SNS`/`PRC`) |
| Người gán nhãn đang khổ ở đâu | Người gán nhãn thấy cuboid chiếu lệch trên ảnh nhưng không biết đó là lỗi nhãn của mình, lỗi xoay camera hay lỗi trễ timestamp, dễ sửa nhầm cuboid 3D vốn đang khớp điểm LiDAR. |
| Hành vi mong muốn trong CVAT | Khi mở task 3D có sidecar calibration, CVAT hiển thị lưới đèn tín hiệu `frame × camera` (xanh/vàng/đỏ), tự chạy CUSUM tìm frame đổi và hồi quy vận tốc để kết luận `Calibration (kèm góc bù °)` hay `Đồng bộ (kèm độ trễ ms)`, để người gán nhãn khóa quyền sửa cuboid và báo đúng đội cảm biến. |
| CVAT hiện có | Từ v2.84.0 đã chiếu cuboid 3D lên ảnh ngữ cảnh bằng `cvat-image-meta`. |
| Còn thiếu | Chưa hỗ trợ gán nhãn/kiểm định đa camera theo calibration ([cvat#11396](https://github.com/cvat-ai/cvat/issues/11396)), chưa có dashboard residual theo timeline và chưa tách được lỗi cảm biến khỏi lỗi nhãn. |
| Tier | ⭐⭐⭐ (ghép ⭐ Đèn tín hiệu + ⭐⭐ Bác sĩ xe đỗ/xe chạy + ⭐⭐⭐ Tự hiệu chỉnh góc & Ước lượng độ trễ) |

---

## Thẻ 2 · Khóa kích thước, Chống lật hướng & Máy dò bóng ma LiDAR

| Mục | Nội dung |
| --- | --- |
| Nguồn | Lỗi nhãn thật + chỗ đau số 3 trong nhật ký |
| Lỗi thật hoặc chỗ đau hôm nay | `seq01 · T3 · f10–19` (`l` phình `+25%` từ `4.35 -> 5.44 m`, `fill_ratio=0.80`); `seq03 · T2 · f6–9` (`yaw` lật `180.0°`); `seq04 · T5 · f0–19` (`l=9.50 m` nhưng LiDAR chỉ `4.77 m`, `fill_ratio=0.50`); `seq04 · T90 · f4–11` (`0` điểm LiDAR, `IoU=0.04`). |
| Họ lỗi | Size drift, Size plausible, Yaw flip, Ghost (`LBL`/`MDL`) |
| Người gán nhãn đang khổ ở đâu | Khi nội suy track 3D dài, người gán nhãn dễ vô tình kéo lệch 1 cạnh cuboid, xoay ngược đầu xe 180°, hoặc bỏ sót box ma từ mô hình pre-label mà CVAT không hề cảnh báo. |
| Hành vi mong muốn trong CVAT | Khi người gán nhãn chỉnh hoặc lưu một track 3D, CVAT tự kiểm tra độ phủ điểm LiDAR (`fill_ratio`), đếm điểm trong box (`min_points`) và kiểm bước nhảy góc `yaw` > 120°, để cảnh báo tức thời và gợi ý nút "Khóa kích thước theo LiDAR / Đảo 180° / Xóa box ma". |
| CVAT hiện có | Có nội suy track 3D giữa các keyframe trong workspace Standard 3D. |
| Còn thiếu | Không có bộ kiểm tra hình học/vật lý tự động cho cuboid 3D và chưa liên kết đồng thuận 2D–3D ([cvat#6417](https://github.com/cvat-ai/cvat/issues/6417)); Honeypot chỉ hỗ trợ task 2D. |
| Tier | ⭐⭐ (ghép ⭐ Khóa kích thước + ⭐ Chống lật hướng + ⭐⭐ Máy dò bóng ma) |

---

## Thẻ 3 · Ưu tiên lượt mở ảnh theo ngân sách QC

| Mục | Nội dung |
| --- | --- |
| Nguồn | Chỗ đau số 4 trong nhật ký + yêu cầu kiểm soát ngân sách 30 lượt |
| Lỗi thật hoặc chỗ đau hôm nay | Trong 240 cặp camera–frame nhóm đã dùng `24/30` lượt mở ảnh để xác nhận `7/7` lỗi trên `seq 01–04` (hiệu suất `0.29` lỗi/lượt). |
| Họ lỗi | Thao tác QC / Tiết kiệm mắt người (mọi họ lỗi) |
| Người gán nhãn đang khổ ở đâu | Người duyệt QC mất thời gian nhảy qua lại giữa nhiều frame/camera lặp lại cùng một lỗi và khó kiểm soát giới hạn tối đa 3 lượt/track, 10 lượt/sequence. |
| Hành vi mong muốn trong CVAT | Khi người duyệt bật chế độ QC Audit, CVAT xếp hạng danh sách rút gọn các điểm `(frame, camera, track)` có thông tin cao nhất (ưu tiên đúng frame chuyển trạng thái + cặp đối chứng xe đỗ/xe chạy) và tự ghi nhật ký lượt mở, để xác nhận đủ 100% lỗi với ít hơn nửa số lượt mở ảnh. |
| CVAT hiện có | Có danh sách Objects và tab Issues (nhưng tab Issues chỉ hiển thị ở job ảnh 2D, chưa hiển thị ở job 3D Standard). |
| Còn thiếu | Chưa có hàng đợi kiểm duyệt ưu tiên theo mức độ bất thường 3D và thiếu nhiều khung nhìn tham chiếu đồng bộ ([cvat#5227](https://github.com/cvat-ai/cvat/issues/5227)). |
| Tier | ⭐⭐ |

---

## Fusion Doctor chạy trên 01–04

Công cụ ghép ba thẻ thành một báo cáo HTML độc lập. Nó đọc số liệu hình học, các phát hiện 2D, điểm LiDAR, ngưỡng và nhật ký. Nó không mở ảnh, sửa nhãn hoặc ghi thêm lượt xem. Chạy từ thư mục gốc với NumPy và PyYAML đã cài.

```sh
python ket-qua/tinh-nang/fusion_doctor.py
```

Mở [báo cáo Fusion Doctor](tinh-nang/fusion_doctor_report.html). Mỗi sequence có bảng độ lệch từng frame, chẩn đoán camera và danh sách track cần xem. Bảng cuối đối chiếu các đề xuất với [nhật ký](audit_log.csv).

### Đo trước và sau khi bù góc

Cách kiểm cũ của nhóm đo sai lệch từ phép chiếu với ngoại tham số ban đầu. Fusion Doctor thử 81 góc yaw từ −2° đến +2°, bước 0.05°, rồi chọn góc làm nhỏ nhất trung vị khoảng cách tới tâm detection gần nhất. Phép thử giữ nguyên 4 xe đỗ T2, T4, T5, T6 trên 12 frame f8–19 của 01/cam03.

| Chỉ số trên 48 quan sát xe–frame | Trước khi bù | Mô phỏng bù −0.90° |
| --- | ---: | ---: |
| Độ lệch trung vị | 18.71 px | 2.24 px |
| Số quan sát dưới 0.5° (8.73 px với fx = 1000 px) | 0/48 | 48/48 |

Độ lệch trung vị giảm **16.47 px**, khoảng **88%**. Đây là kết quả trên chính mẫu dùng để chọn góc. Phép mô phỏng chưa chứng minh camera thực tế đã được hiệu chuẩn hoặc đủ điều kiện Release. Với 03/cam05, công cụ ước lượng Δt = +179.4 ms, khoảng tứ phân vị [+136.7, +207.1] ms. Cần kiểm tra quy ước timestamp trước khi bù.

### Đối chiếu số lượt xem

Công cụ chọn mẫu theo hình học trước khi đọc nhật ký. Với calibration, chọn xe đỗ đại diện và xe chạy lệch nhiều nhất ở điểm đổi. Với đồng bộ, tìm frame có chênh lệch trung vị xe chạy và xe đỗ lớn nhất. Với cờ nhãn, chọn mốc bắt đầu lỗi hoặc frame ngay sau bước nhảy ID. Nếu không có cờ, chọn hai mẫu ở giữa chuỗi.

| Sequence | Lượt đã ghi | Lượt đề xuất | Khớp chính xác / đề xuất |
| --- | ---: | ---: | ---: |
| 01 | 6 | 3 | 3/3 |
| 02 | 4 | 2 | 1/2 |
| 03 | 8 | 5 | 5/5 |
| 04 | 6 | 2 | 2/2 |
| **Tổng** | **24** | **12** | **11/12** |

Khớp khi trùng cả sequence, frame, camera và track. Tại 02/cam01 f10, thuật toán chọn T4, nhóm đã xem T6. Danh sách đề xuất ngắn hơn 12/24 lượt (50%). Chưa có lần kiểm độc lập chứng minh chỉ cần 12 lượt để xác nhận đủ 7 lỗi. Quỹ thực tế trên 01–04 là **24 lượt**. 6 lượt còn lại được dùng để xác nhận hold-out 05, tổng **30/30**.

### Giới hạn và cách kiểm chứng

- Chỉ quét trục yaw. Cần xe đỗ và detection 2D đáng tin cậy. Sai lệch pitch, roll hoặc dịch chuyển chưa được mô hình hóa.
- Ước lượng thời gian bỏ qua vận tốc ảnh dưới 5 px/s. Hồi quy toàn chuỗi có thể che khuất lỗi chỉ kéo dài vài frame.
- Gợi ý sửa nhãn cần người kiểm lại, nhất là khi vật bị che khuất. Công cụ chỉ nhận sequence 01–04, không xử lý hold-out.
- **AI** hỗ trợ viết và rà soát mã, báo cáo, slide từ số liệu tổng hợp. Đối chiếu bằng cách chạy lại 01–04, so từng cờ với CSV, so đề xuất với nhật ký và tính lại độ lệch trước/sau. Không đưa ảnh camera vào AI.

## Kịch bản demo 2 phút · [slide demo](tinh-nang/demo_fusion_doctor.pdf)

- **0–20 giây** — Giới thiệu 01/cam03 f8 và câu hỏi nên sửa cuboid hay hiệu chuẩn camera.
- **20–80 giây** — Chạy lệnh trên. Mở báo cáo, chỉ điểm đổi CUSUM f8, kết quả thử bù yaw và độ trễ của 03/cam05.
- **80–105 giây** — Đối chiếu 0/48 với 48/48. Mở bảng cuối, chỉ ra lựa chọn T4 khác T6 trong nhật ký và giải thích vì sao để dành 6 lượt cho hold-out.
- **105–120 giây** — Nêu giới hạn của quét một trục và nhu cầu kiểm tra độc lập trước khi áp dụng.
