"""Kiểm labkit và push_cvat_labels trên hồ sơ giả trong thư mục tạm. Chạy: python tests/test_labkit.py"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from labkit.__main__ import check_submission  # noqa: E402
from push_cvat_labels import build_tracks_payload  # noqa: E402


def fill(root):
    out = root / "ket-qua"
    out.mkdir(parents=True, exist_ok=True)
    (root / "TEAM.md").write_text(
        "# Team\n\n- Tên nhóm: N01\n- Repo nhóm: `K5-L3-DAY27-N01-FusionAudit`\n\n"
        "| STT | Họ tên | MSSV | Bí danh | Vai trò |\n"
        "| --: | ------ | ---- | ------- | ------- |\n"
        "| 1 | Nguyen Van An | 2A20260001 | P1 | Trưởng guideline |\n"
        "| 2 | Tran Thi Binh | 2A20260002 | P2 | Người chạy lệnh |\n"
        "| 3 | Le Van Cuong | 2A20260003 | P3 | Trưởng nhật ký |\n"
        "| 4 | Pham Thi Dung | 2A20260004 | P4 | Trưởng QC |\n",
        encoding="utf-8",
    )
    for name in ("check_report.md", "decision.md", "present.pdf"):
        (out / name).write_text("x\n", encoding="utf-8")
    th = (ROOT / "templates/thresholds.yaml").read_text(encoding="utf-8")
    (out / "thresholds.yaml").write_text(th.replace("# lý do:", "# lý do: phân bố bốn sequence"), encoding="utf-8")
    flags = (ROOT / "templates/flags.csv").read_text(encoding="utf-8")
    for i in range(1, 5):
        (out / f"track_health_0{i}.csv").write_text("seq,track_id\n", encoding="utf-8")
        (out / f"flags_0{i}.csv").write_text(flags, encoding="utf-8")
    (out / "flags_holdout.csv").write_text(flags, encoding="utf-8")
    audit = (ROOT / "templates/audit_log.csv").read_text(encoding="utf-8")
    (out / "audit_log.csv").write_text(audit + "sequence_01,8,3,cam03,P3,calib_step,lệch 20px\n", encoding="utf-8")
    qc = (ROOT / "templates/qc6.csv").read_text(encoding="utf-8").splitlines()[0]
    (out / "qc6.csv").write_text(
        qc + "\nsequence_01,cam03,8,khong,3,1,SNS,Hold,hiệu chuẩn lại cam03\n"
             "sequence_04,cam01,,chua_kiem,0,0,,Hold,cần kiểm thêm sau buổi\n",
        encoding="utf-8",
    )
    team_dir = root / "report/team"
    team_dir.mkdir(parents=True, exist_ok=True)
    (team_dir / "group_report.md").write_text("# Báo cáo nhóm\nĐủ số liệu.\n", encoding="utf-8")
    for mssv, ten in (
        ("2A20260001", "NguyenVanAn"),
        ("2A20260002", "TranThiBinh"),
        ("2A20260003", "LeVanCuong"),
        ("2A20260004", "PhamThiDung"),
    ):
        (team_dir / f"{mssv}_{ten}.md").write_text(f"# Báo cáo cá nhân — {ten}-{mssv}\nĐã trả lời exit ticket.\n", encoding="utf-8")
    return out


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        out = root / "ket-qua"
        out.mkdir()
        assert any("TEAM.md" in p for p in check_submission(out, "team", root=root))
        fill(root)
        # Keep the synthetic roster for tests that refer to fixed names and MSSVs.
        fixture_team = (root / "TEAM.md").read_text(encoding="utf-8")
        # Real starter TEAM.md filled (keeping bottom ## Cá nhân section) must PASS
        real_team = (
            (ROOT / "TEAM.md").read_text(encoding="utf-8")
            .replace("- Tên nhóm (mã nhóm):", "- Tên nhóm (mã nhóm): N01")
            .replace("- Lớp / Level:", "- Lớp / Level: L3")
            .replace("K5-<Level>-DAY27-<TenNhom>-FusionAudit", "K5-L3-DAY27-N01-FusionAudit")
            .replace("|   1 | ...    | ...  | ...   | P1      |", "|   1 | Nguyen Van An | 2A20260001 | a@vinuni.edu.vn | P1 |")
            .replace("|   2 | ...    | ...  | ...   | P2      |", "|   2 | Tran Thi Binh | 2A20260002 | b@vinuni.edu.vn | P2 |")
            .replace("|   3 | ...    | ...  | ...   | P3      |", "|   3 | Le Van Cuong | 2A20260003 | c@vinuni.edu.vn | P3 |")
            .replace("|   4 | ...    | ...  | ...   | P4      |", "|   4 | Pham Thi Dung | 2A20260004 | d@vinuni.edu.vn | P4 |")
            .replace(": ...", ": đã kiểm ở frame 0")
        )
        (root / "TEAM.md").write_text(real_team, encoding="utf-8")
        assert not [p for p in check_submission(out, "team", root=root) if "commit" not in p]

        # TEAM.md leaving '...' in Họ tên must FAIL
        assert "Nguyen Van An" in fixture_team
        (root / "TEAM.md").write_text(fixture_team.replace("Nguyen Van An", "..."), encoding="utf-8")
        assert any("TEAM.md" in p for p in check_submission(out, "team", root=root))
        (root / "TEAM.md").write_text(fixture_team, encoding="utf-8")

        # Valid submit (includes chua_kiem + Hold with empty main_root_cause)
        problems = check_submission(out, "submit", root=root)
        assert not [p for p in problems if "commit" not in p], problems

        # Missing flags_01 must produce only 1 error (no duplicate OS FileNotFoundError)
        (out / "flags_01.csv").unlink()
        mf = [p for p in check_submission(out, "flags", root=root) if "flags_01" in p]
        assert len(mf) == 1, mf
        (out / "flags_01.csv").write_text((ROOT / "templates/flags.csv").read_text(encoding="utf-8"), encoding="utf-8")

        # Empty finding in audit_log must fail
        audit = out / "audit_log.csv"
        orig_audit = audit.read_text(encoding="utf-8")
        audit.write_text(orig_audit + "sequence_01,9,4,cam03,P3,check,\n", encoding="utf-8")
        assert any("finding" in p for p in check_submission(out, "flags", root=root))
        # Over per-track budget (>3) must fail
        audit.write_text(orig_audit + "sequence_01,9,3,cam03,P3,x,y\n" * 3, encoding="utf-8")
        assert any("track 3" in p for p in check_submission(out, "flags", root=root))
        audit.write_text(orig_audit, encoding="utf-8")

        # Invalid checked/correct in flags_holdout must fail
        ho = out / "flags_holdout.csv"
        orig_ho = ho.read_text(encoding="utf-8")
        ho.write_text(orig_ho + "sequence_05,calib,cam01,,12,19,calib_step,0.7 deg,MAYBE,NOPE\n", encoding="utf-8")
        assert any("flags_holdout.csv" in p for p in check_submission(out, "holdout", root=root))
        ho.write_text(orig_ho, encoding="utf-8")

        # Rework without root cause must fail
        qc = out / "qc6.csv"
        orig_qc = qc.read_text(encoding="utf-8")
        qc.write_text(orig_qc + "sequence_03,cam05,,co,2,0,,Rework,sua dong bo\n", encoding="utf-8")
        assert any("main_root_cause" in p for p in check_submission(out, "submit", root=root))
        qc.write_text(orig_qc, encoding="utf-8")

        # Missing individual report must fail
        ind = root / "report/team/2A20260004_PhamThiDung.md"
        ind.unlink()
        assert any("2A20260004" in p for p in check_submission(out, "submit", root=root))
        ind.write_text("# Báo cáo cá nhân — PhamThiDung-2A20260004\nOK\n", encoding="utf-8")

        # Changed calib_deg must fail
        th = out / "thresholds.yaml"
        th.write_text(th.read_text(encoding="utf-8").replace("calib_deg: 0.5", "calib_deg: 0.8"), encoding="utf-8")
        assert any("calib_deg" in p for p in check_submission(out, "thresholds", root=root))

        # Unit test push_cvat_labels.build_tracks_payload()
        lbl = root / "labels.json"
        lbl.write_text(json.dumps({
            "frames": [
                {"frame": 0, "timestamp": 0.0, "objects": [{"track_id": 1, "cls": "Car", "x": 10, "y": 2, "z": -1, "l": 4.5, "w": 1.8, "h": 1.5, "yaw": 0.1}]},
                {"frame": 1, "timestamp": 0.1, "objects": [{"track_id": 1, "cls": "Car", "x": 11, "y": 2, "z": -1, "l": 4.5, "w": 1.8, "h": 1.5, "yaw": 0.1}]},
                {"frame": 3, "timestamp": 0.3, "objects": [{"track_id": 1, "cls": "Car", "x": 13, "y": 2, "z": -1, "l": 4.5, "w": 1.8, "h": 1.5, "yaw": 0.1}]},
            ]
        }), encoding="utf-8")
        tracks = build_tracks_payload(lbl, {0: 0, 1: 1, 2: 2, 3: 3}, label_id=7, track_id_spec_id=99)
        assert len(tracks) == 1
        assert tracks[0]["attributes"] == [{"spec_id": 99, "value": "1"}]
        assert [(s["frame"], s["outside"]) for s in tracks[0]["shapes"]] == [(0, False), (1, False), (2, True), (3, False)]
        assert len(tracks[0]["shapes"][0]["points"]) == 16

    r = subprocess.run([sys.executable, "-m", "labkit", "--help"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    print("test_labkit: OK")


if __name__ == "__main__":
    main()
