"""Day 27 Level 2 checker: camera-LiDAR cross-checks and 3D cuboid QC on one sequence.

Usage:
  python fusion_checks_l2.py --seq data_day27/sequence_01 --thresholds thresholds.yaml --out flags_01.csv
  python fusion_checks_l2.py --seq ... --thresholds ... --health track_health_01.csv   # track table only

Branch A: only edit thresholds.yaml. Branch B: copy rule_template() to add rules.
The residual uses the same cuboid projection as CVAT >= v2.84 (see day27_geometry.py), so a
large residual here is what you will see as an offset cuboid outline in CVAT.
"""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
import yaml

from day27_geometry import euler_xyz, points_in_box, project_box, read_pcd_xyz, velo_to_cam

DEFAULTS = {
    "calib_deg": 0.5, "calib_min_frames": 3, "moving_px": 6.0, "moving_speed_ms": 1.0,
    "size_cv": 0.05, "yaw_jump_deg": 120, "v_max_car_ms": 50, "no_support_frames": 3,
    "min_points": 10, "match_gate_px": 120,
    "cusum_k_px": 4.5, "cusum_h_px": 12.0,
    "sync_slope_min": 0.5, "sync_intercept_max": 5.0, "sync_corr_min": 0.3,
    "min_fill_ratio": 0.85, "fill_min_frames": 3,
    "min_iou_2d3d": 0.50, "iou_min_frames": 3,
    "max_accel_ms2": 100.0,
    "car_size_range": {"l": [3.0, 6.0], "w": [1.4, 2.3], "h": [1.2, 2.2]},
    "rules_on": ["calib_step", "moving_only", "size_plausible", "size_drift", "implied_speed", "no_support"],
}
RULES = {}


def rule(name):
    """Register a rule function under `name` so thresholds.yaml can turn it on."""
    def wrap(func):
        RULES[name] = func
        return func
    return wrap


def flag(ctx, kind, rule_name, value, cam="", track_id="", frame_from="", frame_to=""):
    return {"seq": ctx["seq"], "kind": kind, "cam": cam, "track_id": track_id,
            "frame_from": frame_from, "frame_to": frame_to, "rule": rule_name, "value": value,
            "checked": "", "correct": ""}


def runs(frames, min_len=1):
    """Group sorted frame numbers into consecutive runs of at least min_len."""
    out, start, prev = [], None, None
    for frame in sorted(frames):
        if start is None or frame != prev + 1:
            if start is not None and prev - start + 1 >= min_len:
                out.append((start, prev))
            start = frame
        prev = frame
    if start is not None and prev - start + 1 >= min_len:
        out.append((start, prev))
    return out


def load_context(seq_dir, th):
    seq_dir = Path(seq_dir)
    labels = json.loads((seq_dir / "labels.json").read_text(encoding="utf-8"))["frames"]
    calib = json.loads((seq_dir / "calib_log.json").read_text(encoding="utf-8"))
    dets = {f["frame"]: f["cameras"] for f in json.loads((seq_dir / "detections_2d.json").read_text(encoding="utf-8"))["frames"]}
    tracks = {}
    for frame in labels:
        for obj in frame["objects"]:
            tracks.setdefault(obj["track_id"], []).append({**obj, "frame": frame["frame"], "t": frame["timestamp"]})
    speeds = {}
    for tid, rows in tracks.items():
        steps = [math.hypot(b["x"] - a["x"], b["y"] - a["y"]) / max(b["t"] - a["t"], 1e-6)
                 for a, b in zip(rows, rows[1:]) if b["frame"] == a["frame"] + 1]
        speeds[tid] = float(np.median(steps)) if steps else 0.0
    ctx = {"seq": seq_dir.name, "dir": seq_dir, "labels": labels, "calib": calib, "dets": dets,
           "tracks": tracks, "speeds": speeds, "th": th}
    ctx["residuals"] = residuals(ctx)
    return ctx


def residuals(ctx):
    """Per (frame, cam, track): pixel distance between projected cuboid centre and nearest 2D detection."""
    rows, size = [], ctx["calib"]["image_size"]
    for frame in ctx["labels"]:
        idx = frame["frame"]
        for cam, mounts in ctx["calib"]["cam_to_velo_by_frame"].items():
            extrinsic = velo_to_cam(mounts[idx])
            intrinsic = ctx["calib"]["intrinsic"][cam]
            dets = np.array(ctx["dets"][idx].get(cam) or np.zeros((0, 4)))
            centres = (dets[:, :2] + dets[:, 2:]) / 2 if len(dets) else dets
            for obj in frame["objects"]:
                box = project_box(obj, intrinsic, extrinsic, size)
                if box is None:
                    continue
                centre = np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])
                if not (0 <= centre[0] <= size[0] and 0 <= centre[1] <= size[1]) or not len(centres):
                    continue
                dist = np.linalg.norm(centres - centre, axis=1)
                if dist.min() <= ctx["th"]["match_gate_px"]:
                    rows.append({"frame": idx, "cam": cam, "track_id": obj["track_id"], "px": float(dist.min()),
                                 "moving": ctx["speeds"][obj["track_id"]] > ctx["th"]["moving_speed_ms"]})
    return rows


@rule("calib_step")
def calib_step(ctx):
    """A camera whose median residual over all objects exceeds the calibration tolerance for N frames."""
    th, out = ctx["th"], []
    for cam, intrinsic in ctx["calib"]["intrinsic"].items():
        focal = intrinsic[0][0]
        per_frame = {}
        for row in ctx["residuals"]:
            if row["cam"] == cam:
                per_frame.setdefault(row["frame"], []).append(row["px"])
        deg = {f: math.degrees(math.atan(np.median(v) / focal)) for f, v in per_frame.items()}
        bad = [f for f, d in deg.items() if d > th["calib_deg"]]
        for start, end in runs(bad, th["calib_min_frames"]):
            value = np.median([deg[f] for f in range(start, end + 1)])
            out.append(flag(ctx, "calib", "calib_step", f"{value:.2f} deg", cam, "", start, end))
    return out


@rule("moving_only")
def moving_only(ctx):
    """Moving objects offset much more than parked ones on the same camera: time-sync signature."""
    th, out = ctx["th"], []
    for cam in ctx["calib"]["intrinsic"]:
        gaps = {}
        for frame in {r["frame"] for r in ctx["residuals"] if r["cam"] == cam}:
            rows = [r for r in ctx["residuals"] if r["cam"] == cam and r["frame"] == frame]
            moving = [r["px"] for r in rows if r["moving"]]
            static = [r["px"] for r in rows if not r["moving"]]
            if moving and static:
                gaps[frame] = float(np.median(moving) - np.median(static))
        bad = [f for f, g in gaps.items() if g > th["moving_px"]]
        for start, end in runs(bad, th["calib_min_frames"]):
            value = np.median([gaps[f] for f in range(start, end + 1)])
            out.append(flag(ctx, "sync", "moving_only", f"moving-static {value:.1f} px", cam, "", start, end))
    return out


@rule("size_plausible")
def size_plausible(ctx):
    """Cuboid dimensions outside the plausible range for the class."""
    out, ranges = [], ctx["th"]["car_size_range"]
    for tid, rows in ctx["tracks"].items():
        bad = [r["frame"] for r in rows if any(not lo <= r[k] <= hi for k, (lo, hi) in ranges.items())]
        for start, end in runs(bad):
            worst = max((r for r in rows if start <= r["frame"] <= end), key=lambda r: r["l"])
            out.append(flag(ctx, "label", "size_plausible",
                            f"l={worst['l']:.2f} w={worst['w']:.2f} h={worst['h']:.2f}", "", tid, start, end))
    return out


@rule("size_drift")
def size_drift(ctx):
    """Size changing inside a track (vs its first 3 frames) and heading flips between frames."""
    th, out = ctx["th"], []
    for tid, rows in ctx["tracks"].items():
        ref = {k: np.median([r[k] for r in rows[:3]]) for k in ("l", "w", "h")}
        bad = [r["frame"] for r in rows if max(abs(r[k] - ref[k]) / ref[k] for k in ref) > 2 * th["size_cv"]]
        for start, end in runs(bad):
            change = max(abs(r["l"] - ref["l"]) / ref["l"] for r in rows if start <= r["frame"] <= end)
            out.append(flag(ctx, "label", "size_drift", f"{change:.0%} vs first frames", "", tid, start, end))
        flips = []
        for prev, cur in zip(rows, rows[1:]):
            jump = abs((cur["yaw"] - prev["yaw"] + math.pi) % (2 * math.pi) - math.pi)
            if math.degrees(jump) > th["yaw_jump_deg"]:
                flips.append(cur["frame"])
        for prev_flip, next_flip in zip(flips[::2], flips[1::2] + [None]):
            end = next_flip - 1 if next_flip is not None else rows[-1]["frame"]
            out.append(flag(ctx, "label", "yaw_flip", "heading jump > threshold", "", tid, prev_flip, end))
    return out


@rule("implied_speed")
def implied_speed(ctx):
    """Track centre moving faster than a car can between consecutive frames (often an ID switch)."""
    th, out = ctx["th"], []
    for tid, rows in ctx["tracks"].items():
        for prev, cur in zip(rows, rows[1:]):
            dt = max(cur["t"] - prev["t"], 1e-6)
            speed = math.hypot(cur["x"] - prev["x"], cur["y"] - prev["y"]) / dt
            if speed > th["v_max_car_ms"]:
                out.append(flag(ctx, "label", "implied_speed", f"{speed:.0f} m/s", "", tid, prev["frame"], cur["frame"]))
    return out


@rule("no_support")
def no_support(ctx):
    """Cuboid with almost no LiDAR points inside for several consecutive frames."""
    th, out = ctx["th"], []
    clouds = {}
    for tid, rows in ctx["tracks"].items():
        bad = []
        for row in rows:
            if row["frame"] not in clouds:
                clouds[row["frame"]] = read_pcd_xyz(ctx["dir"] / f"lidar/{row['frame']:06d}.pcd")
            cloud = clouds[row["frame"]]
            above_floor = cloud[cloud[:, 2] > row["z"] - row["h"] / 2 + 0.2]  # ignore road points
            if points_in_box(above_floor, row) < th["min_points"]:
                bad.append(row["frame"])
        for start, end in runs(bad, th["no_support_frames"]):
            out.append(flag(ctx, "support", "no_support", f"< {th['min_points']} pts", "", tid, start, end))
    return out


def rule_template(ctx):
    """Copy me (branch B). Rename, add @rule("your_name") above, add the name to rules_on.

    ctx["tracks"][tid] -> list of per-frame dicts (x y z l w h yaw frame t);
    ctx["residuals"] -> list of {frame, cam, track_id, px, moving}; ctx["th"] -> thresholds.
    Return a list of flag(ctx, kind, rule_name, value, cam, track_id, frame_from, frame_to).
    Example idea: cuboid bottom floating > 0.3 m above the ground plane z = -1.8.
    """
    out = []
    for tid, rows in ctx["tracks"].items():
        bad = [r["frame"] for r in rows if (r["z"] - r["h"] / 2) - (-1.8) > 0.3]
        for start, end in runs(bad):
            out.append(flag(ctx, "label", "floating", "bottom > 0.3 m above ground", "", tid, start, end))
    return out


def _iou_2d(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x1 - x0) * max(0.0, y1 - y0)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    return inter / max(area_a + area_b - inter, 1e-9)


@rule("calib_cusum")
def calib_cusum(ctx):
    """Branch C: one-sided CUSUM on per-camera static-object residual to detect calibration step change-point."""
    th, out = ctx["th"], []
    k_ref, h_lim = float(th["cusum_k_px"]), float(th["cusum_h_px"])
    for cam in sorted(ctx["calib"]["intrinsic"]):
        by_frame = {}
        for r in ctx["residuals"]:
            if r["cam"] == cam and not r["moving"]:
                by_frame.setdefault(r["frame"], []).append(r["px"])
        if not by_frame:
            continue
        s_val, start_frame, peak_s = 0.0, None, 0.0
        frames = sorted(by_frame)
        for f in frames:
            med = float(np.median(by_frame[f]))
            s_val = max(0.0, s_val + (med - k_ref))
            peak_s = max(peak_s, s_val)
            if start_frame is None and s_val > h_lim:
                start_frame = f
        if start_frame is not None:
            med_after = float(np.median([np.median(by_frame[f]) for f in frames if f >= start_frame]))
            out.append(flag(ctx, "calib", "calib_cusum",
                            f"cusum={peak_s:.1f}px med={med_after:.1f}px", cam, "", start_frame, frames[-1]))
    return out


@rule("sync_vel_reg")
def sync_vel_reg(ctx):
    """Branch C: linear regression residual_px = a * speed_ms + b per camera to isolate time-sync lag."""
    th, out = ctx["th"], []
    for cam in sorted(ctx["calib"]["intrinsic"]):
        rows = [r for r in ctx["residuals"] if r["cam"] == cam]
        if len(rows) < 10:
            continue
        xs = np.array([ctx["speeds"][r["track_id"]] for r in rows], float)
        ys = np.array([r["px"] for r in rows], float)
        if xs.std() < 1.0 or ys.std() < 1e-6:
            continue
        slope, intercept = np.polyfit(xs, ys, 1)
        corr = float(np.corrcoef(xs, ys)[0, 1])
        if slope > th["sync_slope_min"] and intercept < th["sync_intercept_max"] and corr > th["sync_corr_min"]:
            frames = sorted({r["frame"] for r in rows})
            out.append(flag(ctx, "sync", "sync_vel_reg",
                            f"a={slope:+.2f}px/(m/s) b={intercept:.1f}px r={corr:.2f}",
                            cam, "", frames[0], frames[-1]))
    return out


@rule("lidar_fill_ratio")
def lidar_fill_ratio(ctx):
    """Branch B: longitudinal LiDAR point span covers too little of the cuboid length l (oversized/drifted box)."""
    th, out = ctx["th"], []
    clouds = {}
    for tid, rows in ctx["tracks"].items():
        bad, ratios = [], {}
        for r in rows:
            f = r["frame"]
            if f not in clouds:
                clouds[f] = read_pcd_xyz(ctx["dir"] / f"lidar/{f:06d}.pcd")
            cloud = clouds[f]
            above = cloud[cloud[:, 2] > r["z"] - r["h"] / 2 + 0.2]
            rot = euler_xyz(0.0, 0.0, r["yaw"])
            loc = (above - np.array([r["x"], r["y"], r["z"]])) @ rot
            mask = ((np.abs(loc[:, 0]) <= r["l"] / 2 + 0.1) &
                    (np.abs(loc[:, 1]) <= r["w"] / 2 + 0.1) &
                    (np.abs(loc[:, 2]) <= r["h"] / 2 + 0.1))
            pts_in = loc[mask]
            if len(pts_in) >= th["min_points"]:
                fill = float((pts_in[:, 0].max() - pts_in[:, 0].min()) / max(r["l"], 1e-6))
                if fill < th["min_fill_ratio"]:
                    bad.append(f)
                    ratios[f] = fill
        for start, end in runs(bad, th["fill_min_frames"]):
            med_fill = float(np.median([ratios[f] for f in range(start, end + 1)]))
            out.append(flag(ctx, "label", "lidar_fill_ratio", f"fill={med_fill:.2f}", "", tid, start, end))
    return out


@rule("iou_2d3d_low")
def iou_2d3d_low(ctx):
    """Branch B: 2D-3D consensus IoU between projected cuboid and best 2D detection stays below threshold."""
    th, out = ctx["th"], []
    size = ctx["calib"]["image_size"]
    for cam, mounts in sorted(ctx["calib"]["cam_to_velo_by_frame"].items()):
        intrinsic = ctx["calib"]["intrinsic"][cam]
        for tid, rows in ctx["tracks"].items():
            bad, ious = [], {}
            for r in rows:
                f = r["frame"]
                box = project_box(r, intrinsic, velo_to_cam(mounts[f]), size)
                if box is None:
                    continue
                cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
                if not (0 <= cx <= size[0] and 0 <= cy <= size[1]):
                    continue
                dets = ctx["dets"][f].get(cam) or []
                best_iou = max((_iou_2d(box, d) for d in dets), default=0.0)
                if best_iou < th["min_iou_2d3d"]:
                    bad.append(f)
                    ious[f] = best_iou
            for start, end in runs(bad, th["iou_min_frames"]):
                med_iou = float(np.median([ious[f] for f in range(start, end + 1)]))
                out.append(flag(ctx, "support", "iou_2d3d_low", f"IoU={med_iou:.2f}", cam, tid, start, end))
    return out


@rule("phys_accel_jump")
def phys_accel_jump(ctx):
    """Branch B/C: unphysical acceleration between 3 consecutive frames (catches ID switch / teleport)."""
    th, out = ctx["th"], []
    for tid, rows in ctx["tracks"].items():
        bad, accs = [], {}
        for a, b, c in zip(rows, rows[1:], rows[2:]):
            if b["frame"] != a["frame"] + 1 or c["frame"] != b["frame"] + 1:
                continue
            dt1 = max(b["t"] - a["t"], 1e-6)
            dt2 = max(c["t"] - b["t"], 1e-6)
            vx1, vy1 = (b["x"] - a["x"]) / dt1, (b["y"] - a["y"]) / dt1
            vx2, vy2 = (c["x"] - b["x"]) / dt2, (c["y"] - b["y"]) / dt2
            acc = math.hypot(vx2 - vx1, vy2 - vy1) / ((dt1 + dt2) / 2)
            if acc > th["max_accel_ms2"]:
                bad.append(b["frame"])
                accs[b["frame"]] = acc
        for start, end in runs(bad):
            peak = max(accs[f] for f in range(start, end + 1))
            out.append(flag(ctx, "label", "phys_accel_jump", f"{peak:.0f} m/s^2", "", tid, start, end))
    return out


def track_health(ctx, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["seq", "track_id", "frames", "speed_ms", "l_mean", "size_cv", "max_yaw_jump_deg",
                         "median_residual_px"])
        for tid, rows in sorted(ctx["tracks"].items()):
            dims = np.array([[r["l"], r["w"], r["h"]] for r in rows])
            cv = float((dims.std(0) / dims.mean(0)).max())
            yaw_jumps = [abs((b["yaw"] - a["yaw"] + math.pi) % (2 * math.pi) - math.pi) for a, b in zip(rows, rows[1:])]
            res = [r["px"] for r in ctx["residuals"] if r["track_id"] == tid]
            writer.writerow([ctx["seq"], tid, len(rows), round(ctx["speeds"][tid], 2), round(dims[:, 0].mean(), 2),
                             round(cv, 4), round(math.degrees(max(yaw_jumps, default=0)), 1),
                             round(float(np.median(res)), 1) if res else ""])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seq", required=True)
    parser.add_argument("--thresholds", required=True)
    parser.add_argument("--out")
    parser.add_argument("--health")
    args = parser.parse_args()
    th = {**DEFAULTS, **(yaml.safe_load(Path(args.thresholds).read_text(encoding="utf-8")) or {})}
    ctx = load_context(args.seq, th)
    if args.health:
        track_health(ctx, args.health)
    if args.out:
        unknown = [name for name in th["rules_on"] if name not in RULES]
        if unknown:
            raise SystemExit(f"unknown rules in rules_on: {unknown}; available: {sorted(RULES)}")
        flags = [f for name in th["rules_on"] for f in RULES[name](ctx)]
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        with open(args.out, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(flag(ctx, "", "", "").keys()))
            writer.writeheader()
            writer.writerows(flags)
        print(f"{ctx['seq']}: {len(flags)} flags -> {args.out}")


if __name__ == "__main__":
    main()
