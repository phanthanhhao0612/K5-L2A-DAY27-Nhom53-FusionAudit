# Bảng đúng/sai của bộ kiểm tra · Day 27 (Nhóm 53 — Nhánh C)

## 1. Bảng Precision theo từng luật (kết quả thực hành trước hold-out)

Quỹ lượt mở ảnh đã sử dụng: **24 lượt** cho thực hành `sequence_01..04` và **6 lượt** cho hold-out `sequence_05`, tổng **30 / 30 lượt**. Mọi luật phát sinh cờ trên `sequence_01..04` đều đã được kiểm chứng toàn bộ (`19/19` cờ, đạt yêu cầu ≥ 3 cờ hoặc tất cả nếu ít hơn).

| Luật | Nhóm | Sequence | Cờ báo | Đã xem | Đúng | Sai | Precision (đúng/đã xem) | Ghi chú |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| `calib_step` | Gốc | `sequence_01` | 1 | 1 | 1 | 0 | `1/1` | `cam03` f8–19, lệch `1.10 deg` (`19.2 px`), xác nhận `SNS` |
| `moving_only` | Gốc | `sequence_03` | 1 | 1 | 1 | 0 | `1/1` | `cam05` f0–9, `moving-static = 9.7 px`, xác nhận `SNS/PRC` |
| `size_plausible` | Gốc | `sequence_04` | 1 | 1 | 1 | 0 | `1/1` | `T5` f0–19, `l=9.50 m` (LiDAR thật `4.77 m`), xác nhận `LBL` |
| `size_drift` | Gốc | `sequence_01` | 1 | 1 | 1 | 0 | `1/1` | `T3` f10–19, `l` tăng `+25%` (`4.35 -> 5.44 m`), xác nhận `LBL` |
| `yaw_flip` *(trong `size_drift`)* | Gốc | `sequence_03` | 1 | 1 | 1 | 0 | `1/1` | `T2` f6–9, nhảy `180.0 deg` tại f5→6 và f9→10, xác nhận `LBL` |
| `implied_speed` | Gốc | `sequence_03` | 2 | 2 | 2 | 0 | `2/2` | `T4` & `T6` f11–12 (`84 m/s`), hoán đổi ID, xác nhận `LBL` |
| `no_support` | Gốc | `sequence_04` | 1 | 1 | 1 | 0 | `1/1` | `T90` f4–11 (`0` điểm LiDAR), box ma, xác nhận `MDL/LBL` |
| `calib_cusum` | Nhánh C | `sequence_01` | 1 | 1 | 1 | 0 | `1/1` | CUSUM tĩnh (`k=4.5, h=12.0`) báo đúng điểm đổi `cam03` f8 (`S_max=167.4 px`) |
| `sync_vel_reg` | Nhánh C | `sequence_03` | 1 | 1 | 1 | 0 | `1/1` | Hồi quy `px = a*v + b` báo `cam05` suốt f0–19 (`a=+1.98 px/(m/s), b=1.3 px, r=0.49`) |
| `lidar_fill_ratio` | Nhánh B | `sequence_01`, `sequence_04` | 2 | 2 | 2 | 0 | `2/2` | `seq01 T3` (`fill=0.80`) và `seq04 T5` (`fill=0.50`), tách hộp phình dài khỏi xe dài thật |
| `iou_2d3d_low` | Nhánh B | `sequence_01`, `03`, `04` | 5 | 5 | 5 | 0 | `5/5` | `seq01 cam03 T7` (0.44), `seq03 cam05 T8/T10` (0.42/0.35), `seq04 T90 cam01/05` (0.04) |
| `phys_accel_jump` | Nhánh B/C | `sequence_03` | 2 | 2 | 2 | 0 | `2/2` | `T4` (`850 m/s^2`) & `T6` (`844 m/s^2`) tại f11–12, xác nhận vật lý ID swap |
| **Tổng (01–04)** | **11 luật** | **`01..04`** | **19** | **19** | **19** | **0** | **`19/19`** | **0 cờ trên `sequence_02`** |

---

### Cách đối chiếu

- Bật **11 luật**. Luật `size_drift` còn xuất loại cờ `yaw_flip`, nên bảng có 12 dòng chi tiết. Một lỗi có thể sinh nhiều cờ. Ví dụ, hoán đổi T4–T6 tạo 2 cờ tốc độ và 2 cờ gia tốc.
- Nhật ký có 6, 4, 8 và 6 lượt cho 01–04. Tối đa 2 lượt/track và 8 lượt/sequence. Đối chiếu từng cờ với lượt xem cùng sequence, trong khoảng frame, đúng camera và track nếu cờ có chỉ định.
- Mẫu đối chứng cảm biến gồm 4 × 3 × 20 = 240 cặp camera–frame, trừ 12 cặp ở 01/cam03 f8–19 và 20 cặp ở 03/cam05 f0–19. Trong 208 cặp còn lại, trung vị độ lệch lớn nhất là 4.43 px. Đây là mẫu chọn sau khi phân tích, không phải tập kiểm tra độc lập.

## 2. Sequence sạch (`sequence_02`) và nhật ký điều chỉnh ngưỡng (cờ sai thực tế trước khi tinh chỉnh)

- **`sequence_02` là sequence sạch:** Tất cả 10/10 track đều có `size_cv = 0.0000`, `max_yaw_jump_deg = 0.0 deg`, `l ∈ [4.21, 4.63] m`, số điểm LiDAR ≥ `336` điểm/frame, và độ lệch trung vị toàn chuỗi trên cả 3 camera chỉ nằm trong khoảng `1.60–3.06 px` (`≤ 0.24 deg`, thấp hơn xa tiêu chí `0.5 deg ≈ 9 px`). Nhóm đã mở kiểm chéo 4 lượt trên `sequence_02` (`audit_log.csv` dòng 8–11) và không phát hiện thêm lỗi trong mẫu đã xem.
- **Điều chỉnh ngưỡng vì gặp cờ sai trên `sequence_02`:**
  - *Thử nghiệm vòng 1 (quá chặt):* Khi đặt thử `moving_px: 3.5` và `calib_min_frames: 2`, luật `moving_only` phát sinh **1 cờ sai** trên `sequence_02`, `cam03`, `f1..2` với `value = moving-static 4.1 px` (`f1: gap=+4.5 px`, `f2: gap=+3.7 px`). Khi mở kiểm (`audit_log.csv` dòng 8–9), xe đỗ `T2` (`3.6 px, IoU=0.96`) và xe chạy `T7` (`8.1 px, IoU=0.91`) đều ôm khít thân xe → xác nhận **cờ sai (0/1)** do dao động ngẫu nhiên ở 2 frame liên tiếp.
  - *Điều chỉnh vòng 2 (ngưỡng đề xuất để khóa):* Trên toàn bộ 208 cặp camera–frame đối chứng ở `seq 01–04`, `moving-static gap` có `p95 = 2.30 px` và `max = 4.48 px`. Nhóm nâng `moving_px: 3.5 -> 6.0` và `calib_min_frames: 2 -> 3`. Kết quả: cờ sai trên `sequence_02` giảm về **`0` cờ** (không tính precision khi mẫu số bằng 0), đồng thời vẫn bắt gọn lỗi đồng bộ thật ở `sequence_03 cam05` (`gap = 6.3–13.8 px` suốt `f0..9`).
  - *Kiểm tra chống quá lỏng cho `size_cv`:* Nhóm giữ `size_cv: 0.05` (tức `2 * size_cv = 10%`) thay vì hạ xuống `0.015`, vì hai track bị ID swap (`seq03 T4/T6`) có `size_cv = 0.0208–0.0210` (chỉ đổi kích thước nhẹ `~4%` giữa hai xe) — đặt `0.05` giữ cho `size_drift` chỉ bắt đúng lỗi phình kích thước thật (`seq01 T3`, `+25%`, `size_cv = 0.1111`), còn ID swap giao cho `implied_speed` và `phys_accel_jump`.

---

## 3. Phân biệt Calibration và Đồng bộ thời gian (Nhánh B & Nhánh C)

### 3.1 Hai ca đối chứng
- **Calibration (`sequence_01`, `cam03`, từ frame 8–19):** Xe đỗ (`T2, T4, T5, T6`) có độ lệch trung vị nhảy từ **`1.37 px`** (f0–7) lên **`18.71 px`** (f8–19); xe chạy (`T7, T8, T9, T10`) cũng nhảy tương ứng từ **`2.89 px`** lên **`20.53 px`** (chênh lệch moving–static chỉ `+1.82 px`). Cụ thể ở frame 8: xe đỗ `T4` lệch `19.0 px`, xe chạy `T7` lệch `23.6 px`. Hồi quy tuyến tính trên f8–19 cho độ dốc **`a = -0.100 px/(m/s) ≈ 0`** và hệ số chặn nhảy vọt **`b = +20.70 px`** (từ `1.86 px`). CUSUM tĩnh báo đúng điểm đổi tại **frame 8**. Quét góc xoay trên xe đỗ cho thấy camera xoay lệch **`+0.90°`** (bù `-0.90°` đưa độ lệch trung vị từ `18.71 px` về `2.24 px`). Kết luận: **Lỗi Calibration (`SNS`)**.
- **Đồng bộ thời gian (`sequence_03`, `cam05`, suốt frame 0–19):** Xe đỗ (`T1, T3, T4, T5, T6`) khớp sát suốt chuỗi với trung vị **`2.08 px`** (f0–9: `1.93 px`; f10–19: `2.13 px`); trong khi xe chạy (`T7, T8, T9, T10`) lệch trung vị **`9.59 px`** toàn chuỗi (**`12.48 px`** ở f0–9; hai mẫu T10 f3 và T8 f14 có dấu hiệu ghép nhầm detection, xem mục 3.3). Hồi quy toàn chuỗi cho độ dốc dương rõ rệt **`a = +1.981 px/(m/s)`** (`r = +0.494`), hệ số chặn nhỏ **`b = +1.28 px`** (nằm trong mức nhiễu nền ~2 px), và CUSUM tĩnh bằng **`0.0 px`**. Ước lượng độ trễ hình ảnh `Δt = (err · v_img) / ||v_img||²` cho **`Δt ≈ +179.4 ms`** (IQR `[+136.7, +207.1] ms`, xấp xỉ `0.18–0.20 s`). Kết luận: **Lỗi đồng bộ thời gian (`SNS` / `PRC`)**.

Hai đại lượng góc có ý nghĩa khác nhau. `calib_step` quy đổi độ lệch hình chiếu sang góc tương đương bằng `atan(px/fx)`, cho **1.10°**. Quét yaw từ −2° đến +2° theo bước 0.05° trên xe đỗ cho góc bù **−0.90°**. Chỉ số thứ hai dùng để đề xuất hiệu chỉnh. Cần kiểm lại trên dữ liệu độc lập trước khi áp dụng.

**Phạm vi hồi quy.** Bảng dưới tách 01/cam03 tại f8 để so trước và sau điểm đổi. [Fusion Doctor](tinh-nang/fusion_doctor_report.html) dùng cả f0–19, cho `a = −0.127` và `b = 13.21 px` trên camera đó. Các chênh lệch được tính trước khi làm tròn.

### 3.2 Bảng độ lệch trung vị xe đỗ / xe chạy, CUSUM và Hồi quy theo từng camera × sequence (Nhánh B & C)

| Sequence | Camera | Trung vị xe đỗ (px) | Trung vị xe chạy (px) | Chênh lệch M−S (px) | CUSUM tĩnh max / Frame đổi | Hồi quy `a` (px/(m/s)) | Hồi quy `b` (px) | Chẩn đoán |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| `sequence_01` | `cam01` | 2.41 | 2.01 | −0.40 | `0.0` / — | −0.005 | +2.82 | Sạch |
| `sequence_01` | `cam03` *(f0–7)* | 1.37 | 2.89 | +1.52 | `0.0` / — | +0.091 | +1.86 | Sạch trước f8 |
| `sequence_01` | `cam03` *(f8–19)* | **18.71** | **20.53** | +1.82 | **`167.4` / f8** | **−0.100** | **+20.70** | **Calibration (`SNS`)** |
| `sequence_01` | `cam05` | 2.44 | 2.15 | −0.29 | `0.0` / — | +0.003 | +2.71 | Sạch |
| `sequence_02` | `cam01` | 1.70 | 2.31 | +0.61 | `0.0` / — | +0.061 | +2.10 | Sạch |
| `sequence_02` | `cam03` | 1.60 | 3.06 | +1.46 | `0.0` / — | +0.111 | +2.06 | Sạch |
| `sequence_02` | `cam05` | 2.07 | 2.50 | +0.43 | `0.0` / — | +0.032 | +2.50 | Sạch |
| `sequence_03` | `cam01` | 2.19 | 1.71 | −0.48 | `0.0` / — | −0.041 | +2.81 | Sạch |
| `sequence_03` | `cam03` | 2.05 | 2.23 | +0.17 | `0.0` / — | +0.042 | +2.16 | Sạch |
| `sequence_03` | `cam05` *(f0–19)* | **2.08** | **9.59** | **+7.51** | `0.0` / — | **+1.981** | **+1.28** | **Đồng bộ (`SNS`/`PRC`), Δt ≈ +179 ms** |
| `sequence_04` | `cam01` | 2.58 | 2.09 | −0.50 | `2.4` / — | −0.084 | +4.10 | Sạch (cảm biến; có lỗi nhãn `T5`, `T90`) |
| `sequence_04` | `cam03` | 1.79 | 2.92 | +1.12 | `0.0` / — | +0.089 | +2.34 | Sạch |
| `sequence_04` | `cam05` | 3.08 | 2.31 | −0.78 | `0.8` / — | −0.115 | +4.03 | Sạch (cảm biến; có lỗi nhãn `T5`, `T90`) |

### 3.3 Kiểm chứng phạm vi đồng bộ `sequence_03 cam05` theo từng xe (f0–19 hay chỉ f0–9?)

Luật `moving_only` chỉ báo f0–9, khi chênh lệch giữa hai nhóm xe vượt ngưỡng. Ở nửa sau, ít mẫu xe chạy hơn vượt qua bộ lọc ghép 2D khi ước lượng độ trễ. Để biết lỗi có kéo dài sang f10–19 không, nhóm ước lượng độ trễ theo **từng xe chạy, từng frame**: `Δt = (offset · v_img) / |v_img|²`. Phép tính chỉ giữ quan sát có vận tốc ảnh ≥ 3 px/frame và detection cách tâm chiếu < 30 px. Lệnh chạy lại:

```text
python ket-qua/tinh-nang/sync_dt_per_track.py sequence_03 cam05
```

| Camera | Trung vị Δt toàn chuỗi | f0–9 | f10–19 | Ghi chú |
| --- | ---: | ---: | ---: | --- |
| `03/cam05` | **+180 ms** (n=33) | +186 ms (n=25) | **+133 ms** (n=8) | T7 giữ ổn định: f10 +172, f11 +164, f13 +168, f15 +113, f18 +153 ms |
| `03/cam01` (đối chứng) | +4 ms (n=48) | +7 ms | +4 ms | Cùng xe T7–T10, cùng thời điểm |
| `03/cam03` (đối chứng) | +11 ms (n=55) | +12 ms | +4 ms | |
| `02/cam05` (sequence sạch) | +4 ms (n=53) | +5 ms | +4 ms | Dao động từng mẫu trong khoảng ±60 ms |
| `01/cam03` (ca calibration) | −3 ms (n=52) | +4 ms | −61 ms | Sau f8, giá trị nhảy dấu, từ −641 đến +27 ms: mô hình trễ không khớp, đúng với lỗi xoay camera |

T7 có 16 mẫu hợp lệ với trung vị +170 ms trên cam05. Nửa sau còn 8 mẫu ở tất cả các xe, trung vị +133 ms so với +4 ms trên cam01. Dữ liệu ủng hộ kiểm tra đồng bộ cả hai nửa nên nhóm giữ phạm vi Rework **cam05 f0–19**. Chưa đủ mẫu để khẳng định độ trễ ở từng frame.

**Đính chính hai con số trong nhật ký.** Ở các dòng `audit_log.csv` về `T10 f3` (92.3 px) và `T8 f14` (98.3 px), đó là khoảng cách tới detection *gần nhất*. Tại đó vận tốc ảnh của xe lên tới 56–69 px/frame và xe ở sát mép ảnh, nên detection được ghép không phải của chính xe đó. Phép ước lượng trên cho các mẫu này Δt âm (−98 và −19 ms), ngược hướng với các mẫu còn lại, nên chúng đã bị loại khỏi phép tính. Hai lượt xem vẫn hợp lệ, vì xe chạy lệch còn xe đỗ khớp. Tuy nhiên độ lớn lỗi đồng bộ nên đọc theo trung vị **9.59 px** và **Δt ≈ +180 ms**, không theo 92–98 px. Nhật ký thuộc commit `lock-d27` nên được giữ nguyên, phần đính chính ghi tại đây.

---

## 4. Ước lượng Recall (Nhánh C)

- **Nhánh C — Recall = `7 / 7`** (mẫu số = 7 lỗi độc lập mà nhóm đã xác nhận bằng rà soát toàn bộ `track_health_01..04.csv`, điểm LiDAR, hình chiếu 2D–3D và 24 lượt kiểm chứng: ① `seq01 cam03 f8–19` calib, ② `seq01 T3 f10–19` size drift, ③ `seq03 cam05 f0–19` đồng bộ, ④ `seq03 T2 f6–9` yaw flip, ⑤ `seq03 T4↔T6 f11–12` ID swap, ⑥ `seq04 T5 f0–19` size quá khổ, ⑦ `seq04 T90 f4–11` box ma; **lưu ý đây là ước lượng recall dựa trên tập lỗi nhóm tìm được, không có nhãn chuẩn golden**).
- Riêng trên `sequence_03 cam05`, luật gốc `moving_only` chỉ gắn cờ `f0–9` (chênh lệch ở f10–19 nằm trong khoảng `1.37–5.82 px`, dưới ngưỡng `6.0 px`), còn luật mở rộng Nhánh C `sync_vel_reg` gắn cờ trên cửa sổ hồi quy `f0–19`. Hệ số dốc ở hai nửa lần lượt là `+2.17` và `+1.74 px/(m/s)`. Cả hai đều vượt 0.5. Chọn kiểm lại toàn chuỗi, không suy ra độ trễ ở từng frame từ hồi quy chung.

## 5. Hold-out · Sequence 05

### 5.1 Mốc chạy và đầu ra

Chạy **một lần** lúc 11:18:11 ngày 14/12/2026 (GMT+7), sau tag `lock-d27` tại `3b23e40`. Khi chạy, HEAD là `91021cd`. Đã đối chiếu mã kiểm tra, mã hình học và ngưỡng với tag, không có thay đổi. Lệnh đã thực hiện được ghi để truy vết. **Không chạy lại trên 05.**

```text
python scripts/fusion_checks_l2.py --seq data/sequence_05 --thresholds ket-qua/thresholds.yaml --out ket-qua/flags_holdout.csv
```

Nhật ký lần chạy, chép từ `local/holdout-run.txt` (thư mục `local/` không được commit):

```text
Start 2026-12-14T11:18:11.8298971+07:00
tag 3b23e40b5d5b6b178c2308f52821f76c6b271d07
HEAD 91021cdacb7b3140a25bb55549639d6787ddaa9e
SHA256 thresholds 5654AD3FAB4E45B7EB95DA1FEE9A2D024E869002AFD17219A500ADAA796945C5
SHA256 checker 7CF706A0C6681D414B196E84247A2655E59C46627592E87191DEC467C6FD1657
SHA256 zip 21804093BEEA0E147C4A07A706CA7F20BAE288DD4D7FA575ED76DE1833C0792D
sequence_05: 6 flags -> ket-qua/flags_holdout.csv
Exit 0
SHA256 result 43052C7ACBB08F77F9A1C797076C1B855161A7A068F3E1E8A5040A667A16C3D1
```

Coach có thể kiểm `thresholds.yaml` và `scripts/fusion_checks_l2.py` tại tag bằng `git diff lock-d27 -- ket-qua/thresholds.yaml scripts/` (kết quả rỗng).

Mã thoát 0. SHA-256 của CSV gốc (bản sao chưa điền cột kiểm ảnh: `local/flags_holdout.raw.csv`) ngay sau khi chạy, theo định dạng xuống dòng CRLF, là `43052c7acbb08f77f9a1c797076c1b855161a7a068f3e1e8a5040a667a16c3d1`.

| Dòng CSV | Luật | Đối tượng | Frame báo | Giá trị |
| --- | --- | --- | --- | --- |
| 2 | `calib_step` | cam01 | 12–19 | 0.75° |
| 3–4 | `implied_speed` | T3 / T8 | 14–15 | 95 / 91 m/s |
| 5 | `calib_cusum` | cam01 | 13–19 | Đỉnh 74.5 px, trung vị 13.5 px |
| 6–7 | `phys_accel_jump` | T3 / T8 | 14–15 | 947 / 943 m/s² |

### 5.2 Vì sao chọn f12 cho cam01?

Tại f12, ma trận ngoại tham số của cam01 thay đổi tương ứng góc xoay +0.70°. Trung vị độ lệch chung tăng từ 2.82 px ở f11 lên 12.37 px ở f12, vượt mốc 8.73 px. Cờ `calib_step` ghi 0.75° là góc tương đương từ độ lệch hình chiếu trên đoạn lỗi. CUSUM tích lũy trên xe đỗ đạt khoảng 8.96 px ở f12, vượt ngưỡng 12 px ở f13. Độ trễ một frame của CUSUM giải thích vì sao hai cờ cùng trỏ về một lỗi.

Để tránh gán nhầm trạng thái đỗ/chạy sau đổi ID, bảng đối chứng dưới đây loại riêng T3 và T8. Các track còn lại được chia theo tốc độ trung vị với mốc 1 m/s. Số trong ngoặc là số quan sát track–frame có hình chiếu ghép được với detection 2D. Đây là phép đối chiếu sau chạy, không thay đổi đầu ra hoặc ngưỡng.

| Camera | Frame | Xe đỗ, px (n) | Xe chạy, px (n) |
| --- | --- | ---: | ---: |
| cam01 | 0–11 | 2.31 (60) | 2.27 (33) |
| cam01 | 12–19 | 13.78 (40) | 11.64 (16) |
| cam03 | 0–19 | 2.28 (80) | 2.63 (49) |
| cam05 | 0–19 | 2.28 (80) | 2.09 (43) |

Cả hai nhóm xe cùng lệch mạnh tại cam01. Không có cờ đồng bộ ở cả ba camera. Đề xuất sửa calibration cam01 từ f12, mã `SNS`.

### 5.3 Vì sao bốn cờ nhãn chỉ cần một lần sửa ID?

Khoảng thời gian f14→15 là 0.1 s. Nếu giữ ID, T3 và T8 đi 9.46 m và 9.09 m. Từ T3 ở f14 đến T8 ở f15 là 0.038 m. Từ T8 ở f14 đến T3 ở f15 là 0.654 m. Hai chiều dài 4.402 m và 4.312 m cũng đổi chỗ. Tại f15, hộp T3 và T8 vẫn chứa 382 và 367 điểm LiDAR sau lọc nền. Trên cam05, độ lệch hình chiếu của hai hộp ở f15 là 4.41 và 1.06 px. Các số đo ủng hộ lỗi hoán đổi ID `LBL`. Giữ f14 làm mốc, trả ID từ f15 đến f19.

### 5.4 Đối chiếu 6 lượt xem ảnh với số liệu

Sau lần chạy duy nhất, nhóm dùng 6 lượt còn lại của quỹ (dòng 26–31 trong [nhật ký](audit_log.csv), người xem P1). Không chạy lại bộ kiểm tra và không đổi ngưỡng. Các lượt xem được chọn trước, dựa trên số liệu hình học: trước và sau điểm đổi cho xe đỗ, một xe chạy để so, và trước và sau bước nhảy ID.

| Lượt | Frame / track / camera | Người xem thấy | Cờ được xác nhận |
| --: | --- | --- | --- |
| 1 | f11 · T5 (đỗ) · cam01 | Khít | Mốc sạch trước f12 |
| 2 | f12 · T5 (đỗ) · cam01 | **Lệch** | `calib_step` tại f12 |
| 3 | f12 · T9 (chạy) · cam01 | **Lệch**, cùng kiểu xe đỗ | Calibration, không phải đồng bộ |
| 4 | f14 · T3 · cam05 | Khít | Mốc trước bước nhảy |
| 5 | f15 · T3 · cam05 | Khít một xe thật | `implied_speed`, `phys_accel_jump` (T3) |
| 6 | f15 · T8 · cam05 | Khít một xe thật | `implied_speed`, `phys_accel_jump` (T8) |

Nhóm đánh giá **6/6 cờ đúng** khi kết hợp ảnh với dữ liệu hình học. Năm cờ có lượt xem đúng camera hoặc track trong khoảng frame báo. Riêng `calib_cusum` báo f13–19, nhóm kiểm bằng chuỗi số liệu ở mục 5.2. Ảnh cam01 dừng ở f12. Trên cam05, T8 tại f14 chỉ được đối chiếu bằng số liệu. Xe đỗ và xe chạy cùng lệch từ f12, đúng dấu hiệu calibration (`SNS`). Ở lượt 5–6, hai cuboid vẫn khít xe thật. Kết quả này cùng với phép nối chéo ở mục 5.3 củng cố kết luận đổi ID (`LBL`). Sáu cờ này không gộp vào precision 19/19 và recall 7/7 của 01–04. Coach chấm độ chính xác theo đáp án hold-out.
