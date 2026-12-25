"""Generate the HDM05 supplement from local JSON. Run from the repo root."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def once(path, data):
    if path.exists():
        check(path.read_bytes() == data, f"Different file exists: {path}")
    else:
        with path.open("xb") as f:
            f.write(data)


def archive_notebook(src):
    notebook = load(src)
    cells = ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]
    for token in ("rfgen_hdm05_trace_", "rfgen_hdm05_mimo_", "frameMIMO(",
                  "rfgen_output_audit_"):
        check(any(token in c for c in cells), f"Missing notebook code: {token}")
    dest = Path("sprint1_tools/S02_Radar_L1_RFGenesis_HDM05_run01.ipynb")
    once(dest, src.read_bytes())
    print("Notebook: required code found, copy SHA-256:", digest(dest))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--notebook", type=Path)
    parser.add_argument("--link", action="store_true", help="Add a dated notice after pilot title")
    args = parser.parse_args()
    root = Path("reports/rfgen_gpu_review/hdm05_run_01")
    bp, = root.rglob("benchmark.json")
    tp, = root.rglob("metadata.json")
    ap, = root.glob("rfgen_output_audit_*.json")
    b, t, a = map(load, (bp, tp, ap))
    check(a["benchmark_sha256"] == digest(bp), "Benchmark hash mismatch")
    check(a["trace_sha256"] == b["trace_sha256"] == t["trace_sha256"], "Trace mismatch")
    check(b["passed"] and t["passed"] and a["integrity_checks_passed"], "Failed run")
    check(b["commit"] == t["commit"] and b["gpu"] == t["gpu"], "Run mismatch")
    rows = b["records"]
    n = len(rows)
    check(n == a["verified_files"] == b["radar_frames"] == 20, "Radar count")
    check([r["radar_frame"] for r in rows] == list(range(n)), "Radar indices")
    check(len(set(r["sha256"] for r in rows)) == a["distinct_hashes"], "File hashes")
    size = sum(r["bytes"] for r in rows)
    check(size == b["output_bytes"] == a["total_bytes"], "File sizes")
    m = t["frames"]
    check(len(m) == t["frame_count"] == b["motion_frames"] == 61, "Mesh count")
    check([r["frame_1based"] for r in m] == list(range(9783, 10024, 4)), "Mesh indices")
    check(t["fps"] == b["motion_fps"] == 30 and b["radar_fps"] == 10, "FPS")
    seconds = (len(m)-1)/b["motion_fps"]
    check(seconds == b["duration_s"] == n/b["radar_fps"], "Duration")
    s = np.array([r["mimo_elapsed_s"] for r in rows])
    rt = np.array([r["elapsed_s"] for r in m])
    check(np.all(s > 0) and np.all(rt > 0), "Timing")
    for actual, recorded in [
        (s.sum(), b["mimo_total_s"]), (s.mean()*1000, b["mimo_mean_ms"]),
        (np.median(s)*1000, b["mimo_median_ms"]), (np.percentile(s,95)*1000, b["mimo_p95_ms"]),
        (rt.sum(), t["trace_total_s"]), (np.median(rt)*1000, t["trace_median_ms"])
    ]:
        check(math.isclose(actual, recorded, rel_tol=1e-8), "Timing mismatch")
    cfg = b["config"]
    points = [r["reflection_points"] for r in m]
    report = root / "report.md"
    doc = f"""# RF-Genesis trên Colab — thử nghiệm chuyển động HDM05

Thời điểm ghi log: {b['timestamp_utc']}. Mã RF-Genesis: `{b['commit']}`.
GPU {b['gpu']}; Python {b['python']}; PyTorch {b['torch']}; CUDA theo PyTorch {b['cuda']}; Mitsuba {t['mitsuba']}.
Cấu hình mẫu TI1843: {cfg['fc']/1e9:g} GHz, {cfg['num_tx']} TX, {cfg['num_rx']} RX, {cfg['chirp_per_frame']} chirp/frame, {cfg['adc_samples']} mẫu ADC/chirp. Chưa xác minh chirp IWR6843 của Taramasco/MM-Fi.

## Phạm vi

Một đoạn HDM05 mm 04-01_01, frame {m[0]['frame_1based']}–{m[-1]['frame_1based']} (từ 1), lấy mỗi 4 frame ở 120 Hz, khoảng thời gian {seconds:g} s. Không gán nhãn ngã cho đoạn này.
Tích hợp do trợ lý đề xuất: cập nhật đỉnh SMPL+H trực tiếp, không DMPL; quay (x,y,z) thành (x,z,−y), không hiệu chỉnh sàn.
Đọc khoảng cách ở kênh 0, cường độ ở kênh 1. Chuyển điểm về hệ sensor, nội suy tuyến tính ở pixel hợp lệ chung giữa hai frame. Pixel cùng vị trí chưa chắc là cùng điểm vật chất. Nguồn sáng và tâm sensor khác vị trí.

| Công đoạn | Frame | Hz | Tổng (s) | Trung vị (ms/frame) |
|---|---:|---:|---:|---:|
| Cập nhật mesh và ray tracing | {len(m)} | {t['fps']:g} | {rt.sum():.6f} | {np.median(rt)*1000:.3f} |
| Sinh tín hiệu MIMO | {n} | {b['radar_fps']:g} | {s.sum():.6f} | {np.median(s)*1000:.3f} |

Điểm phản xạ/frame mesh (min / trung vị / max): {min(points)} / {np.median(points):g} / {max(points)}.
MIMO: {b['warmup_frames']} frame khởi động, một lượt đo; trung bình {s.mean()*1000:.3f} ms/frame, P95 {np.percentile(s,95)*1000:.3f} ms/frame.
Riêng MIMO mất {s.sum()/seconds:.2f} lần thời lượng đoạn, không gồm ray tracing, chuẩn bị đầu vào, chuyển về CPU và ghi file.
Đỉnh bộ nhớ PyTorch cấp phát trong bước MIMO: {b['peak_torch_allocated_MiB']:.3f} MiB; chưa đo toàn bộ VRAM. Dung lượng {n} file NPY: {size} byte, gồm header.

## Diễn giải

Giữ L2 cho pilot NTU theo Plan B của S02; dùng L1 cho thử nghiệm nhỏ. Đây là đề xuất tạm thời dựa trên chi phí MIMO của một đoạn. Chưa so sánh L1/L2 cùng 5 clip × 1 cảnh E0; không suy ra hệ số nhanh/chậm giữa hai mức.
Chưa xác thực Doppler, độ chính xác vật lý hay độ trễ toàn hệ thống. Cảnh báo Dr.Jit khi thoát tiến trình chưa được điều tra.

## Bằng chứng

Sinh bằng `python sprint1_tools/report_rfgen_hdm05.py`. Kiểm tra file tín hiệu trên Colab: {a['verified_files']} file, {a['distinct_hashes']} SHA-256 khác nhau. Script local chỉ đối chiếu JSON và tính lại thống kê, không đọc lại tín hiệu.
"""
    for p in (bp, tp, ap):
        doc += f"\n- [{p.name}]({p.relative_to(root).as_posix()}) — SHA-256: `{digest(p)}`"
    if args.notebook:
        archive_notebook(args.notebook)
    once(report, (doc+"\n").encode())
    print("PASS: JSON checks and timing statistics.", report)
    if args.link:
        pilot = Path("pilot_benchmark.md")
        raw = pilot.read_bytes()
        title, sep, rest = raw.partition(b"\n")
        check(sep and b"E0" in title, "Unexpected pilot heading")
        nl = b"\r\n" if title.endswith(b"\r") else b"\n"
        notice = (f"> **Cập nhật Colab:** [RF-Genesis trên HDM05]({report.as_posix()}). "
                  "Các ghi chú L1 chưa chạy bên dưới mô tả thời điểm đo L2 trên máy local. "
                  "Chưa benchmark L1 trên cùng 5 clip NTU.").encode()
        if notice not in raw:
            check(report.as_posix().encode() not in raw, "Review existing link")
            import tempfile
            with tempfile.NamedTemporaryFile(dir=pilot.parent, delete=False) as f:
                f.write(title+sep+nl+notice+nl+rest)
            Path(f.name).replace(pilot)
        print("Report linked:", pilot)


if __name__ == "__main__":
    main()
