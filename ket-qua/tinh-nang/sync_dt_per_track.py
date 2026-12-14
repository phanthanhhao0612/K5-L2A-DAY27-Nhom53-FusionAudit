"""Ước lượng độ trễ đồng bộ Δt theo từng xe chạy và từng frame (Nhóm 53, Day 27).

Chạy từ gốc repo:  python ket-qua/tinh-nang/sync_dt_per_track.py sequence_03 cam05
Chỉ đọc labels.json, calib_log.json và detections_2d.json; không mở ảnh, không đổi ngưỡng.

Δt = (offset · v_img) / |v_img|^2, với offset = tâm detection 2D gần nhất − tâm cuboid chiếu,
v_img = vận tốc ảnh của tâm cuboid (px/frame, 1 frame = 100 ms).
Chỉ giữ quan sát có |v_img| >= 3 px/frame và detection cách tâm chiếu < 30 px
(bỏ các ca ghép nhầm detection ở mép ảnh hoặc khi xe chạy rất nhanh qua khung hình).
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from day27_geometry import project_box, velo_to_cam  # noqa: E402

MIN_IMG_SPEED = 3.0
MAX_MATCH_PX = 30.0
MIN_TRACK_SPEED = 1.0  # m/s, giống moving_speed_ms đã khóa


def main(seq, cam):
    d = ROOT / "data" / seq
    labels = json.loads((d / "labels.json").read_text(encoding="utf-8"))["frames"]
    calib = json.loads((d / "calib_log.json").read_text(encoding="utf-8"))
    dets = {f["frame"]: f["cameras"] for f in json.loads((d / "detections_2d.json").read_text(encoding="utf-8"))["frames"]}
    K, size = calib["intrinsic"][cam], calib["image_size"]

    tracks = {}
    for fr in labels:
        for o in fr["objects"]:
            tracks.setdefault(o["track_id"], {})[fr["frame"]] = {**o, "t": fr["timestamp"]}
    speed = {}
    for tid, fs in tracks.items():
        ks = sorted(fs)
        steps = [np.hypot(fs[b]["x"] - fs[a]["x"], fs[b]["y"] - fs[a]["y"]) / max(fs[b]["t"] - fs[a]["t"], 1e-6)
                 for a, b in zip(ks, ks[1:]) if b == a + 1]
        speed[tid] = float(np.median(steps)) if steps else 0.0

    def centre(obj, f):
        box = project_box(obj, K, velo_to_cam(calib["cam_to_velo_by_frame"][cam][f]), size)
        return None if box is None else np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])

    table = {}
    for f in range(len(labels)):
        arr = np.array(dets[f].get(cam) or np.zeros((0, 4)))
        if not len(arr):
            continue
        dc = (arr[:, :2] + arr[:, 2:]) / 2
        for tid, fs in tracks.items():
            if speed[tid] <= MIN_TRACK_SPEED or f not in fs:
                continue
            g = f + 1 if f + 1 in fs else (f - 1 if f - 1 in fs else None)
            if g is None:
                continue
            c, c2 = centre(fs[f], f), centre(fs[g], g)
            if c is None or c2 is None or not (0 <= c[0] <= size[0] and 0 <= c[1] <= size[1]):
                continue
            v = (c2 - c) * (1 if g > f else -1)
            if np.linalg.norm(v) < MIN_IMG_SPEED:
                continue
            dist = np.linalg.norm(dc - c, axis=1)
            j = int(dist.argmin())
            if dist[j] > MAX_MATCH_PX:
                continue
            table.setdefault(tid, {})[f] = float((dc[j] - c) @ v / (v @ v)) * 100.0

    print(f"{seq} {cam}: Δt (ms) theo xe chạy, frame")
    alls = []
    for tid in sorted(table):
        row = table[tid]
        alls += list(row.values())
        cells = " ".join(f"f{f}:{row[f]:+.0f}" for f in sorted(row))
        print(f"  T{tid} ({speed[tid]:.1f} m/s, n={len(row)}, trung vị {np.median(list(row.values())):+.0f} ms): {cells}")
    if alls:
        first = [v for t in table.values() for f, v in t.items() if f <= 9]
        second = [v for t in table.values() for f, v in t.items() if f >= 10]
        fmt = lambda xs: f"{np.median(xs):+.0f} ms (n={len(xs)})" if xs else "không có mẫu"
        print(f"  Trung vị chung: {fmt(alls)} | f0–9: {fmt(first)} | f10–19: {fmt(second)}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Cách dùng: python ket-qua/tinh-nang/sync_dt_per_track.py sequence_03 cam05")
    main(sys.argv[1], sys.argv[2])
