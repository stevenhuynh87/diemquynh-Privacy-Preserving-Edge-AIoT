"""Run from the phykd_fall root. No Colab code is imported from the ZIP."""
import argparse
import csv
import hashlib
import io
import json
import platform
import re
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ZIP_SHA = "276748b90b51b5eb51aac12239a4ea40322ec05f29b73fd5fbf4141c7b8d2513"
RF_COMMIT = "3393af632d3c720949442d7b2e9edb026150a999"
FRAMES = {"S001C001P001R001A043": 85, "S001C001P008R001A043": 63,
          "S001C001P008R001A006": 83, "S001C001P008R001A008": 85,
          "S001C001P008R001A009": 63}
ROOT = Path.cwd()
REPORTS = ROOT / "reports"
SHARED = REPORTS / "e0_shared_surface" / "20261224T064342543670Z"
OLD = REPORTS / "e0_pilot_l2_cylinder_029ead1_run1" / "run_01"
STAGES = ("smoke", "trace", "mimo")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def locate(archive):
    if archive:
        candidates = [archive]
    else:
        candidates = (Path.home() / "Downloads").glob("e0_shared_mimo*.zip")
    for p in candidates:
        if p.is_file() and sha(p.read_bytes()) == ZIP_SHA:
            return p
    raise ValueError("No matching Colab ZIP. Check Downloads or pass --zip FULL_PATH.")


def stats(seconds):
    ms = np.asarray(seconds, dtype=float) * 1000
    require(np.all(np.isfinite(ms) & (ms > 0)), "Missing/invalid time")
    return dict(total_s=sum(seconds), mean_ms=float(ms.mean()),
                median_ms=float(np.median(ms)), p95_ms=float(np.percentile(ms, 95)))


def verify(archive):
    raw = archive.read_bytes()
    require(sha(raw) == ZIP_SHA, "ZIP SHA-256")
    names = {"run_shared.py", "audit.json", "gpu.txt"}
    names.update("reports/" + s + ext for s in STAGES
                 for ext in (".json", "_process.txt", "_device.csv"))
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(len(z.namelist()) == len(names) and set(z.namelist()) == names, "ZIP entries")
        require(z.testzip() is None, "ZIP CRC")
        files = {n: z.read(n) for n in names}
    print("PASS: ZIP SHA-256, CRC, 12 files")
    audit = json.loads(files["audit.json"])
    require(files["audit.json"] == (SHARED / "audit.json").read_bytes(), "Local audit.json differs")
    require(sha((SHARED / "local_only/surface.npz").read_bytes()) == audit["mesh_sha256"], "Mesh SHA")
    require(audit["geometry_checks_passed"] and audit["assumed_source_fps"] == 30
            and {c: v["frames"] for c, v in audit["clips"].items()} == FRAMES, "Clip mismatch")
    reports, peaks = {}, {}
    for stage in STAGES:
        base = "reports/" + stage
        r = json.loads(files[base + ".json"])
        require(r["stage"] == stage and r["passed"] and r["commit"] == RF_COMMIT
                and r["runner_sha256"] == sha(files["run_shared.py"])
                and r["audit_sha256"] == sha(files["audit.json"])
                and r["mesh_sha256"] == audit["mesh_sha256"]
                and r["motion_hz_assumed"] == 30 and r["radar_hz"] == 10
                and r["gpu"] == "Tesla T4", "Provenance: " + stage)
        require(("PASS: " + stage).encode() in files[base + "_process.txt"], "Process: " + stage)
        rows = csv.reader(io.StringIO(files[base + "_device.csv"].decode()))
        peaks[stage] = max((int(x[-1]) for x in rows if len(x) >= 2 and x[-1].strip().isdigit()), default=None)
        reports[stage] = r
    tr, mi = reports["trace"], reports["mimo"]
    require(mi["trace_json_sha256"] == sha(files["reports/trace.json"]), "MIMO -> trace")
    require(tr["config"] == mi["config"] and tr["first_hits"] == reports["smoke"]["first_hits"], "Config/smoke")
    require(all(row["points"] > 0 and (row["frame_1based"] == 1 or row["common_prev"] > 0)
                for row in tr["records"]), "No common returns")
    for r, key, field in [(tr, "frame_1based", "elapsed_s"), (mi, "radar_index_0based", "mimo_s")]:
        want = [(c, i) for c, n in FRAMES.items()
                for i in (range(1, n+1) if r is tr else range((n-1)//3))]
        require([(x["clip"], x[key]) for x in r["records"]] == want, "Frame indices: " + key)
        recalculated = stats([x[field] for x in r["records"]])
        for k, v in recalculated.items():
            require(np.isclose(r["stats"][k], v, rtol=1e-9, atol=1e-10), "Timing: " + k)
    hashes = [x["sha256"] for x in mi["records"]]
    require(all(re.fullmatch("[a-f0-9]{64}", h) for h in hashes)
            and len(set(hashes)) == mi["distinct_hashes"], "NPY manifests")
    require(sum(x["bytes"] for x in mi["records"]) == mi["output_npy_bytes"], "NPY byte sum")
    print("PASS: local mesh, Colab runner, 379 trace + 123 MIMO records and timings")
    print("Device samples (MiB):", peaks, "| Distinct NPY hashes:", len(set(hashes)))
    return audit, tr, mi, peaks


def measure(samples, audit):
    code = ROOT / "sim/radar_sim.py"
    require(sha(code.read_bytes()) == audit["radar_sim_sha256"], "Different sim/radar_sim.py")
    sys.path.insert(0, str(ROOT))
    from sim.radar_sim import RadarSimL2
    radar = RadarSimL2(sensor_origin=(0., 0., 0.))
    poses, refs = {}, {}
    for c, n in FRAMES.items():
        src, old = samples / (c+".npz"), OLD / (c+".npz")
        meta = audit["clips"][c]
        require(sha(src.read_bytes()) == meta["source_sha256"] and
                sha(old.read_bytes()) == meta["l2_npz_sha256"], "Local NPZ hash: " + c)
        with np.load(src, allow_pickle=False) as f:
            poses[c] = f["joints_camera_m"]
        with np.load(old, allow_pickle=False) as f:
            refs[c] = f["radar_points"]
        require(poses[c].shape == (n,25,3) and refs[c].shape == (n,240,4), "Shape: " + c)
    runs = []
    for repeat in range(4):
        row = {}
        for c, pose in poses.items():
            start = time.perf_counter_ns()
            result = radar.simulate(pose, 30.)
            row[c] = (time.perf_counter_ns() - start) / 1e9
            require(np.array_equal(result, refs[c]), "Different L2 output: " + c)
            del result
        if repeat:
            runs.append(row)
            print(f"L2 CPU run {repeat}: {sum(row.values())*1000/379:.6f} ms/source frame")
    print("PASS: all five L2 outputs identical to reference")
    return runs, sum(ref.nbytes for ref in refs.values())


def publish(archive, audit, tr, mi, peaks, runs, payload):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    trace_s, mimo_s = tr["stats"]["total_s"], mi["stats"]["total_s"]
    l2 = float(np.median([sum(row.values()) for row in runs]))
    full_s = sum(n-1 for n in FRAMES.values()) / 30
    covered = len(mi["records"]) / 10
    result = dict(utc=stamp, zip_sha256=ZIP_SHA, script_sha256=sha(Path(__file__).read_bytes()),
                  radar_sim_sha256=audit["radar_sim_sha256"], runner_sha256=tr["runner_sha256"],
                  trace=tr["stats"], mimo=mi["stats"], sampled_device_peak_MiB=peaks,
                  torch_peak_MiB=mi["peak_torch_allocated_MiB"], npy_bytes=mi["output_npy_bytes"],
                  l2_cpu_seconds_by_run=runs, l2_median_total_s=l2, l2_array_bytes=payload,
                  cpu=platform.processor(), os=platform.platform(), python=platform.python_version(),
                  numpy=np.__version__, frames=FRAMES, motion_span_s=full_s, mimo_covered_s=covered)
    lines = [
        "# E0 — Chi phí radar trên 5 clip NTU",
        "",
        "Thử nghiệm do trợ lý đề xuất: so chi phí hai cách tạo dữ liệu trên cùng chuyển động và hình học.",
        "NTU 30 Hz giả định, giữ khớp inferred. Lưới mở từ 240 điểm L2/frame, 320 tam giác, bán kính 0,05 m.",
        "Tâm cảm biến tại gốc, chiều sâu +Z. L1 dùng RF-Genesis đã điều chỉnh, TI1843 mẫu 77 GHz, không SMPL.",
        "",
        "| Clip | Frame NTU | Frame MIMO | Trace (s) | MIMO (s) | L2 CPU trung vị (s) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for c, n in FRAMES.items():
        t = sum(x["elapsed_s"] for x in tr["records"] if x["clip"] == c)
        m = sum(x["mimo_s"] for x in mi["records"] if x["clip"] == c)
        med = np.median([r[c] for r in runs])
        lines.append(f"| {c} | {n} | {(n-1)//3} | {t:.6f} | {m:.6f} | {med:.6f} |")
    lines += [
        "", "## Kết quả", "",
        f"- L1 Tesla T4: trace {trace_s:.6f} s / 379 frame, MIMO {mimo_s:.6f} s / 123 frame radar.",
        f"- Tổng hai bước {trace_s+mimo_s:.6f} s. MIMO 10 Hz chỉ lấy cửa sổ trọn vẹn: {covered:.1f} s trong {full_s:.4f} s chuyển động. Riêng MIMO: {mimo_s/covered:.3f} s tính/s chuyển động.",
        f"- Đỉnh cấp phát PyTorch MIMO {mi['peak_torch_allocated_MiB']:.3f} MiB. Đỉnh lấy mẫu toàn GPU (200 ms, có cả tiến trình khác): trace {peaks['trace']}, MIMO {peaks['mimo']} MiB.",
        f"- L2 CPU {platform.processor()}: trung vị tổng ba lượt {l2:.6f} s / 379 frame, {l2*1000/379:.6f} ms/frame nguồn, {l2/full_s:.6f} s tính/s chuyển động.",
        f"- Dung lượng: L1 {mi['output_npy_bytes']} byte NPY gồm header; L2 {payload} byte mảng radar chưa nén, không header.",
        "", "## Phạm vi", "",
        "L1 một lượt sau khởi động, không tính tạo lưới, lưu file và chuyển tín hiệu MIMO về CPU. Trace có chuyển sang NumPy. Cảnh báo Dr.Jit lúc thoát chưa được điều tra.",
        "L2 đo riêng simulate bằng perf_counter_ns sau một lượt làm nóng, loại đọc, kiểm tra, thermal và ghi nén. Cả 5 đầu ra khớp run_01. Trung vị tổng tính theo lượt.",
        "Máy, đầu ra, tần số, phạm vi tính giờ và số lượt khác nhau. Không suy ra hệ số tăng tốc cùng phần cứng, độ chính xác RF, Doppler, độ trễ phát hiện hay hiệu quả nhận diện ngã.",
        "Đề xuất tạm giữ L2 cho pilot lớn, L1 cho đối chiếu nhỏ. Cấu hình IWR6843 của Taramasco/MM-Fi chưa xác minh.",
        "", f"RF-Genesis: `{RF_COMMIT}`. ZIP SHA-256: `{ZIP_SHA}`.",
        "Đã kiểm tra log và thống kê. Các NPY tín hiệu không nằm trong ZIP, chưa đọc lại trên máy local.",
    ]
    dest = REPORTS / "e0_ntu_radar_compare" / stamp
    dest.mkdir(parents=True, exist_ok=False)
    private = dest / "local_only"
    private.mkdir()
    (private / ".gitignore").write_text("*\n", encoding="ascii")
    raw = archive.read_bytes()
    require(sha(raw) == ZIP_SHA, "Archive changed")
    (private / "evidence.zip").write_bytes(raw)
    (dest / "summary.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    (dest / "report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(f"L1 trace + MIMO: {trace_s+mimo_s:.6f} s | L2 median: {l2:.6f} s")
    print("Saved:", dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", type=Path)
    parser.add_argument("--samples", type=Path, default=Path(
        r"C:\Q\NCKH\Privacy-Preserving Edge AIoT Fall Detection via Cross-Modal Knowledge Distillation from RGB to Low-Resolution\phykd_datasets\NTU_RGBD_120\physics_samples"))
    args = parser.parse_args()
    archive = locate(args.zip)
    audit, tr, mi, peaks = verify(archive)
    runs, payload = measure(args.samples, audit)
    publish(archive, audit, tr, mi, peaks, runs, payload)
