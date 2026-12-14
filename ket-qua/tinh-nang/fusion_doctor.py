#!/usr/bin/env python3
"""Fusion Doctor — Công cụ tổng hợp Xưởng tính năng CVAT (Nhóm 53, Day 27).

Ghép 4 ý tưởng từ thực đơn CVAT Features vào một lệnh duy nhất (không dùng ảnh gốc,
chỉ xử lý số liệu hình học/LiDAR/2D detection -> 0 lượt mở ảnh):
  1. Đèn tín hiệu camera (⭐): lưới frame x camera tô màu xanh/vàng/đỏ theo độ lệch.
  2. Bác sĩ xe đỗ/xe chạy + Ước lượng góc bù + Ước lượng độ trễ (⭐⭐ + ⭐⭐⭐):
     tách calibration vs đồng bộ, CUSUM điểm đổi, quét yaw ±2° trên xe đỗ, ước lượng Δt (ms).
  3. Khóa kích thước + Chống lật hướng + Máy dò bóng ma (⭐ + ⭐⭐):
     đề xuất kích thước/yaw sửa tự động và cảnh báo track 0 điểm LiDAR.
  4. Bộ định tuyến lượt mở ảnh (⭐⭐): xếp hạng các cặp (seq, frame, cam, track)
     nên mở trong CVAT để tối đa hóa số lỗi xác nhận trên mỗi lượt mở ảnh.

Chạy lại (1 dòng lệnh từ gốc repo):
  python ket-qua/tinh-nang/fusion_doctor.py --data data --thresholds ket-qua/thresholds.yaml --out ket-qua/tinh-nang/fusion_doctor_report.html
"""
import argparse
import html
import csv
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import fusion_checks_l2 as fc  # noqa: E402
from day27_geometry import (  # noqa: E402
    euler_xyz,
    project_box,
    read_pcd_xyz,
    rotate_camera,
    velo_to_cam,
)


def sweep_yaw_correction(ctx, cam, frame_from):
    """Quét góc xoay yaw [-2.0, +2.0] deg trên xe đỗ để ước lượng độ lệch calibration."""
    K = ctx["calib"]["intrinsic"][cam]
    sz = ctx["calib"]["image_size"]
    best_deg, best_med = 0.0, 999.0
    base_med = None
    limit = K[0][0] * np.tan(np.deg2rad(ctx["th"]["calib_deg"]))
    before = after = None
    for deg in np.linspace(-2.0, 2.0, 81):  # bước 0.05 deg
        errs = []
        for fr in ctx["labels"]:
            if fr["frame"] < frame_from:
                continue
            m = rotate_camera(ctx["calib"]["cam_to_velo_by_frame"][cam][fr["frame"]], float(deg))
            ext = velo_to_cam(m)
            dets = np.array(ctx["dets"][fr["frame"]].get(cam) or np.zeros((0, 4)))
            if not len(dets):
                continue
            ctrs = (dets[:, :2] + dets[:, 2:]) / 2
            for obj in fr["objects"]:
                if ctx["speeds"][obj["track_id"]] > ctx["th"]["moving_speed_ms"]:
                    continue
                box = project_box(obj, K, ext, sz)
                if box is None:
                    continue
                c = np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])
                if 0 <= c[0] <= sz[0] and 0 <= c[1] <= sz[1]:
                    errs.append(float(np.linalg.norm(ctrs - c, axis=1).min()))
        if not errs:
            continue
        med = float(np.median(errs))
        if abs(deg) < 1e-9:
            base_med = med
            before = (sum(e < limit for e in errs), len(errs))
        if med < best_med:
            best_med, best_deg = med, float(deg)
            after = (sum(e < limit for e in errs), len(errs))
    if before is None:
        return None
    return best_deg, base_med, best_med, before, after


def estimate_sync_delay_ms(ctx, cam):
    """Ước lượng độ trễ thời gian Δt (ms) từ vận tốc ảnh v_img và vector độ lệch."""
    K = ctx["calib"]["intrinsic"][cam]
    sz = ctx["calib"]["image_size"]
    dts = []
    for tid, rows in ctx["tracks"].items():
        if ctx["speeds"][tid] <= ctx["th"]["moving_speed_ms"]:
            continue
        for a, b in zip(rows, rows[1:]):
            if b["frame"] != a["frame"] + 1:
                continue
            idx = a["frame"]
            ext = velo_to_cam(ctx["calib"]["cam_to_velo_by_frame"][cam][idx])
            ba = project_box(a, K, ext, sz)
            bb = project_box(b, K, ext, sz)
            if ba is None or bb is None:
                continue
            ca = np.array([(ba[0] + ba[2]) / 2, (ba[1] + ba[3]) / 2])
            cb = np.array([(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2])
            if not (0 <= ca[0] <= sz[0] and 0 <= ca[1] <= sz[1]):
                continue
            v_img = (cb - ca) / max(b["t"] - a["t"], 1e-6)
            if np.linalg.norm(v_img) < 5.0:
                continue
            dets = np.array(ctx["dets"][idx].get(cam) or np.zeros((0, 4)))
            if not len(dets):
                continue
            ctrs = (dets[:, :2] + dets[:, 2:]) / 2
            di = int(np.argmin(np.linalg.norm(ctrs - ca, axis=1)))
            err_vec = ctrs[di] - ca
            dt_ms = float(np.dot(err_vec, v_img) / np.dot(v_img, v_img)) * 1000.0
            dts.append(dt_ms)
    if not dts:
        return None, None, None
    return (
        round(float(np.median(dts)), 1),
        round(float(np.percentile(dts, 25)), 1),
        round(float(np.percentile(dts, 75)), 1),
    )


def analyze_sequence(seq_dir, th):
    ctx = fc.load_context(seq_dir, th)
    cams = sorted(ctx["calib"]["intrinsic"])
    flags = [f for name in th["rules_on"] for f in fc.RULES[name](ctx)]

    # 1. Traffic light grid: cam -> frame -> median_px
    grid = {c: {} for c in cams}
    cam_diag = []
    k_ref, h_lim = float(th.get("cusum_k_px", 4.5)), float(th.get("cusum_h_px", 12.0))
    for cam in cams:
        st_all, mv_all = [], []
        s_val, change_frame, peak_s = 0.0, None, 0.0
        for fr in sorted(frame["frame"] for frame in ctx["labels"]):
            rows = [r for r in ctx["residuals"] if r["cam"] == cam and r["frame"] == fr]
            if not rows:
                grid[cam][fr] = None
                continue
            med = float(np.median([r["px"] for r in rows]))
            grid[cam][fr] = round(med, 1)
            st = [r["px"] for r in rows if not r["moving"]]
            mv = [r["px"] for r in rows if r["moving"]]
            st_all.extend(st)
            mv_all.extend(mv)
            if st:
                s_val = max(0.0, s_val + (float(np.median(st)) - k_ref))
                peak_s = max(peak_s, s_val)
                if change_frame is None and s_val > h_lim:
                    change_frame = fr
        xs = np.array([ctx["speeds"][r["track_id"]] for r in ctx["residuals"] if r["cam"] == cam], float)
        ys = np.array([r["px"] for r in ctx["residuals"] if r["cam"] == cam], float)
        slope, intercept = np.polyfit(xs, ys, 1) if len(xs) >= 2 and xs.std() > 0 else (0.0, 0.0)
        corr = float(np.corrcoef(xs, ys)[0, 1]) if len(xs) >= 2 and xs.std() > 0 and ys.std() > 0 else 0.0

        verdict = "Sạch"
        fix_hint = "Không cần can thiệp"
        if change_frame is not None:
            result = sweep_yaw_correction(ctx, cam, change_frame)
            verdict = f"Calibration (SNS) từ f{change_frame}"
            fix_hint = "Thiếu xe đỗ để quét góc"
            if result is not None:
                deg_fix, before_px, after_px, before, after = result
                fix_hint = (f"Thử bù yaw {deg_fix:+.2f}° · trung vị xe đỗ {before_px:.2f} → {after_px:.2f} px. "
                            f"Dưới {th['calib_deg']}°: {before[0]}/{before[1]} → {after[0]}/{after[1]} "
                            "trên mẫu dùng để chọn góc.")
        elif any(f["rule"] == "sync_vel_reg" and f["cam"] == cam for f in flags):
            dt_med, dt_q1, dt_q3 = estimate_sync_delay_ms(ctx, cam)
            verdict = "Đồng bộ thời gian (SNS/PRC)"
            fix_hint = ("Thiếu mẫu để ước lượng độ trễ" if dt_med is None else
                        f"Δt ≈ {dt_med:+.1f} ms (IQR [{dt_q1:+.1f}, {dt_q3:+.1f}] ms)")

        cam_diag.append({
            "cam": cam,
            "static_med": round(float(np.median(st_all)), 2) if st_all else 0.0,
            "moving_med": round(float(np.median(mv_all)), 2) if mv_all else 0.0,
            "cusum_max": round(peak_s, 1),
            "change_frame": change_frame,
            "slope": round(float(slope), 3),
            "intercept": round(float(intercept), 2),
            "corr": round(corr, 2),
            "verdict": verdict,
            "fix_hint": fix_hint,
        })

    # Build suggestions from the same sustained events as the main checker.
    track_fixes = []
    clouds = {}
    for event in flags:
        rule = event["rule"]
        if rule not in {"no_support", "lidar_fill_ratio", "yaw_flip", "implied_speed"}:
            continue
        tid = int(event["track_id"])
        start, end = int(event["frame_from"]), int(event["frame_to"])
        rows = ctx["tracks"][tid]
        frame_range = f"{start}..{end}"
        metric = event["value"]
        if rule == "no_support":
            issue = "Thiếu điểm LiDAR"
            suggestion = f"Kiểm tra ảnh và che khuất trước khi xóa T{tid} trong f{start}–{end}"
        elif rule == "lidar_fill_ratio":
            lengths = []
            for row in rows:
                f = row["frame"]
                if not start <= f <= end:
                    continue
                if f not in clouds:
                    clouds[f] = read_pcd_xyz(seq_dir / f"lidar/{f:06d}.pcd")
                points = clouds[f]
                above = points[points[:, 2] > row["z"] - row["h"] / 2 + 0.2]
                center = np.array([row[k] for k in ("x", "y", "z")])
                local = (above - center) @ euler_xyz(0, 0, row["yaw"])
                limits = np.array([row[k] for k in ("l", "w", "h")]) / 2 + 0.1
                inside = local[(np.abs(local) <= limits).all(axis=1)]
                if len(inside) >= th["min_points"]:
                    lengths.append(np.ptp(inside[:, 0]))
            issue = "Cuboid dư chiều dài"
            suggestion = (f"Đối chiếu chiều dài với LiDAR, khoảng {np.median(lengths):.2f} m"
                          if lengths else "Kiểm tra lại độ phủ LiDAR")
        elif rule == "yaw_flip":
            issue = "Đổi hướng đột ngột"
            suggestion = f"Đối chiếu hướng T{tid} với frame trước khi sửa yaw"
        else:
            issue = "Nghi đổi ID"
            frame_range = f"{start}→{end}"
            suggestion = f"Kiểm tra cặp ID từ f{end} trước khi nối lại T{tid}"
        track_fixes.append(dict(track_id=tid, issue=issue, frames=frame_range,
                                metric=metric, suggestion=suggestion,
                                review_frame=end if rule == "implied_speed" else start))

    # Choose candidate views from geometry alone, before consulting the audit log.
    router = []
    def candidates(cam, frame, moving):
        return [r for r in ctx["residuals"] if r["cam"] == cam
                and r["frame"] == frame and r["moving"] == moving]

    def typical(rows):
        # Use the lower median for even samples so the choice is an actual observation.
        return sorted(rows, key=lambda r: (r["px"], r["track_id"]))[(len(rows) - 1) // 2]

    def propose(priority, row, reason):
        router.append((priority, ctx["seq"], row["frame"], row["cam"], row["track_id"], reason))

    for cd in cam_diag:
        cam = cd["cam"]
        cf = cd["change_frame"]
        if cf is not None:
            parked, moving = candidates(cam, cf, False), candidates(cam, cf, True)
            if parked:
                propose(100, typical(parked), "Xe đỗ đại diện tại điểm đổi CUSUM")
            if moving:
                propose(95, max(moving, key=lambda r: r["px"]), "Đối chiếu xe chạy lệch nhiều nhất")
        elif "Đồng bộ" in cd["verdict"]:
            gaps = {}
            for f in grid[cam]:
                parked, moving = candidates(cam, f, False), candidates(cam, f, True)
                if parked and moving:
                    gaps[f] = np.median([r["px"] for r in moving]) - np.median([r["px"] for r in parked])
            if gaps:
                peak = max(gaps, key=gaps.get)
                propose(98, min(candidates(cam, peak, False), key=lambda r: r["track_id"]),
                        "Xe đỗ đối chứng tại frame có chênh lệch lớn nhất")
                propose(97, max(candidates(cam, peak, True), key=lambda r: r["px"]),
                        "Xe chạy lệch nhiều nhất cùng frame")
    for tf in track_fixes:
        tid, f = tf["track_id"], tf["review_frame"]
        visible = [r["cam"] for r in ctx["residuals"] if r["track_id"] == tid and r["frame"] == f]
        # Ghost tracks can lack a matched detection. Use a projected low-IoU flag.
        visible += [ev["cam"] for ev in flags if ev["rule"] == "iou_2d3d_low"
                    and int(ev["track_id"]) == tid and int(ev["frame_from"]) <= f <= int(ev["frame_to"])]
        if visible:
            router.append((90, ctx["seq"], f, min(visible), tid, tf["issue"] + " · " + tf["metric"]))
    if not flags and ctx["labels"]:
        mid = ctx["labels"][len(ctx["labels"]) // 2]["frame"]
        for moving in (False, True):
            for cam in (reversed(cams) if moving else cams):
                sample = candidates(cam, mid, moving)
                if sample:
                    propose(49 if moving else 50, typical(sample),
                            "Kiểm mẫu giữa chuỗi · " + ("xe chạy" if moving else "xe đỗ"))
                    break

    return {
        "seq": ctx["seq"],
        "n_flags": len(flags),
        "cams": cams,
        "grid": grid,
        "cam_diag": cam_diag,
        "track_fixes": track_fixes,
        "router": router,
    }


def audit_comparison(reports, path):
    names = {r["seq"] for r in reports}
    with path.open(encoding="utf-8-sig", newline="") as src:
        logged = [(r["seq"], int(r["frame"]), r["cam"], int(r["track_id"]))
                  for r in csv.DictReader(src) if r["seq"] in names]
    picks = sorted((item for rep in reports for item in rep["router"]),
                   key=lambda x: (-x[0], x[1], x[2]))
    return picks, logged


def render_html(reports, all_router, logged):
    def cell_color(val):
        if val is None:
            return "#e5e7eb", "—"
        if val >= 9.0:
            return "#fee2e2;color:#991b1b;font-weight:700", f"{val:.1f}"
        if val >= 4.5:
            return "#fef3c7;color:#92400e;font-weight:600", f"{val:.1f}"
        return "#dcfce7;color:#166534", f"{val:.1f}"

    matches = sum(item[1:5] in logged for item in all_router)
    sections = []
    for rep in reports:
        # Traffic-light table
        frames = sorted(rep["grid"][rep["cams"][0]])
        th_frames = "".join(f"<th>{f:02d}</th>" for f in frames)
        tl_rows = []
        for cam in rep["cams"]:
            tds = []
            for f in frames:
                bg, txt = cell_color(rep["grid"][cam].get(f))
                tds.append(f'<td style="background:{bg};text-align:center;font-size:11px">{txt}</td>')
            tl_rows.append(f"<tr><td><b>{cam}</b></td>{''.join(tds)}</tr>")

        diag_rows = []
        for d in rep["cam_diag"]:
            badge = "#dcfce7;color:#166534" if d["verdict"] == "Sạch" else "#fee2e2;color:#991b1b"
            diag_rows.append(
                f"<tr><td><b>{d['cam']}</b></td><td>{d['static_med']:.2f}</td><td>{d['moving_med']:.2f}</td>"
                f"<td>{d['cusum_max']:.1f} / {d['change_frame'] if d['change_frame'] is not None else '—'}</td>"
                f"<td>a={d['slope']:+.3f}, b={d['intercept']:+.2f}</td>"
                f"<td><span style='padding:2px 8px;border-radius:99px;background:{badge}'>{html.escape(d['verdict'])}</span></td>"
                f"<td>{html.escape(d['fix_hint'])}</td></tr>"
            )

        fix_rows = []
        for tf in rep["track_fixes"]:
            fix_rows.append(
                f"<tr><td><b>T{tf['track_id']}</b></td><td>{html.escape(tf['issue'])}</td>"
                f"<td>{html.escape(tf['frames'])}</td><td>{html.escape(tf['metric'])}</td>"
                f"<td>{html.escape(tf['suggestion'])}</td></tr>"
            )
        if not fix_rows:
            fix_rows.append("<tr><td colspan='5' style='color:#166534'>Không có đề xuất sửa track 3D.</td></tr>")

        sections.append(f"""
        <section class="card">
          <h2>{html.escape(rep['seq'])} <span class="sub">({rep['n_flags']} cờ tự động)</span></h2>
          <h3>1. Đèn tín hiệu độ lệch hình chiếu (px trung vị · xanh &lt;4.5 · vàng 4.5–9 · đỏ ≥9 px ≈ 0.5°)</h3>
          <div class="scroll"><table><tr><th>Cam \\ Frame</th>{th_frames}</tr>{''.join(tl_rows)}</table></div>
          <h3>2. Bác sĩ xe đỗ / xe chạy · CUSUM · Ước lượng góc bù &amp; Ước lượng độ trễ</h3>
          <table><tr><th>Cam</th><th>Xe đỗ (px)</th><th>Xe chạy (px)</th><th>CUSUM max / Frame đổi</th><th>Hồi quy toàn chuỗi</th><th>Chẩn đoán</th><th>Đề xuất sửa</th></tr>{''.join(diag_rows)}</table>
          <h3>3. Khóa kích thước · Chống lật hướng · Máy dò bóng ma</h3>
          <table><tr><th>Track</th><th>Họ lỗi</th><th>Đoạn frame</th><th>Số đo</th><th>Gợi ý cần kiểm tra</th></tr>{''.join(fix_rows)}</table>
        </section>""")

    router_rows = []
    for idx, (prio, seq, frame, cam, tid, reason) in enumerate(all_router, 1):
        status = "Đã ghi" if (seq, frame, cam, tid) in logged else "Chưa ghi"
        router_rows.append(
            f"<tr><td>{idx}</td><td><b>{prio}</b></td><td>{seq}</td><td>f{frame:02d}</td>"
            f"<td>{cam}</td><td>T{tid}</td><td>{html.escape(reason)}</td><td>{status}</td></tr>"
        )

    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>Fusion Doctor · Nhóm 53 · Day 27</title>
<style>
  .card {{ overflow-x: auto; }}
  body {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 0; background: #f4f7fc; color: #1f2937; }}
  header {{ background: #1a3355; color: #fff; padding: 24px 32px; border-bottom: 5px solid #c83538; }}
  header h1 {{ margin: 0 0 6px; font-size: 24px; }}
  header p {{ margin: 0; opacity: .9; font-size: 14px; }}
  main {{ max-width: 1180px; margin: 20px auto 48px; padding: 0 16px; }}
  .card {{ background: #fff; border: 1px solid #d5deec; border-radius: 12px; padding: 18px 22px; margin-bottom: 20px; }}
  h2 {{ margin: 0 0 10px; color: #1a3355; font-size: 20px; }}
  h2 .sub {{ font-size: 14px; font-weight: 500; color: #64748b; }}
  h3 {{ margin: 14px 0 8px; color: #2e548a; font-size: 15px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ border: 1px solid #d5deec; padding: 6px 8px; text-align: left; }}
  th {{ background: #dce6f5; color: #1a3355; }}
  .scroll {{ overflow-x: auto; }}
  .kpi {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 18px; }}
  .kpi div {{ background: #fff; border: 1px solid #d5deec; border-radius: 10px; padding: 14px 16px; }}
  .kpi b {{ display: block; font-size: 24px; color: #1a3355; }}
  .kpi span {{ font-size: 12.5px; color: #64748b; }}
</style></head><body>
<header>
  <h1>Fusion Doctor · Xưởng tính năng CVAT (Nhóm 53 — Day 27)</h1>
  <p>Đèn tín hiệu camera + Bác sĩ xe đỗ/xe chạy + Ước lượng góc bù &amp; độ trễ + Đề xuất sửa 3D + Bộ định tuyến lượt mở ảnh (0 ảnh gốc, 100% số tổng hợp)</p>
</header>
<main>
  <div class="kpi">
    <div><b>{len(reports)}</b><span>Sequence thực hành</span></div>
    <div><b>{sum(r['n_flags'] for r in reports)}</b><span>Cờ tự động</span></div>
    <div><b>{len(all_router)} / {len(logged)}</b><span>Đề xuất / lượt đã ghi</span></div>
    <div><b>{matches} / {len(all_router)}</b><span>Đề xuất khớp nhật ký</span></div>
  </div>
  {''.join(sections)}
  <section class="card">
    <h2>Đối chiếu {len(all_router)} đề xuất với {len(logged)} lượt đã ghi</h2>
    <p>So khớp theo sequence, frame, camera và track. Đây là phân tích hồi cứu. Công cụ không mở ảnh hoặc ghi thêm lượt vào nhật ký.</p>
    <table><tr><th>#</th><th>Điểm ưu tiên</th><th>Sequence</th><th>Frame</th><th>Camera</th><th>Track</th><th>Lý do mở ảnh trong CVAT</th><th>Nhật ký</th></tr>{''.join(router_rows)}</table>
  </section>
</main></body></html>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, default=ROOT / "data")
    ap.add_argument("--thresholds", type=Path, default=ROOT / "ket-qua/thresholds.yaml")
    practice = [f"sequence_{i:02d}" for i in range(1, 5)]
    ap.add_argument("--seqs", nargs="+", choices=practice, default=practice)
    ap.add_argument("--audit", type=Path, default=ROOT / "ket-qua/audit_log.csv")
    ap.add_argument("--out", type=Path, default=ROOT / "ket-qua/tinh-nang/fusion_doctor_report.html")
    args = ap.parse_args()

    if args.out.suffix.lower() != ".html":
        ap.error("Đầu ra phải là tệp HTML.")
    if len(set(args.seqs)) != len(args.seqs):
        ap.error("Mỗi sequence chỉ được chọn một lần.")
    th = {**fc.DEFAULTS, **(yaml.safe_load(args.thresholds.read_text(encoding="utf-8")) or {})}
    reports = [analyze_sequence(args.data / s, th) for s in args.seqs]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    picks, logged = audit_comparison(reports, args.audit)
    args.out.write_text(render_html(reports, picks, logged), encoding="utf-8")

    matches = sum(item[1:5] in logged for item in picks)
    print(f"Fusion Doctor xong {len(reports)} sequence -> {args.out}")
    print(f"Đề xuất {len(picks)} lượt, khớp {matches}/{len(picks)} với {len(logged)} lượt trong nhật ký.")
    for rep in reports:
        issues = [f"{d['cam']}:{d['verdict']} ({d['fix_hint']})" for d in rep["cam_diag"] if d["verdict"] != "Sạch"]
        tfixes = [f"T{t['track_id']}:{t['issue']}->{t['suggestion']}" for t in rep["track_fixes"]]
        print(f"  {rep['seq']}: router={len(rep['router'])} lượt | cam={issues or ['Sạch']} | track={tfixes or ['Sạch']}")


if __name__ == "__main__":
    main()
