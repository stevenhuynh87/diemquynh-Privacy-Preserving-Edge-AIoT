"""Import Quynh's 2026-12-25 E0 Colab evidence. Run from phykd_fall."""
from pathlib import Path
from statistics import median
import argparse
import hashlib
import io
import json
import math
import os
import tempfile
import zipfile

EXPECTED = "9f21d8808da2cb642066a99b8492b8f3101b33d767abbba1e8fb9a6e1bdc4539"
BASE = Path("reports/e0_l2_colab_extra/20261225T023429591185Z")
PREV = Path("reports/e0_ntu_radar_compare/20261224T071104948461Z")
AUDIT = Path("reports/e0_shared_surface/20261224T064342543670Z/audit.json")
HDM = Path("reports/rfgen_gpu_review/hdm05_run_01/report.md")
DOC = Path("pilot_benchmark.md")
MARK = "<!-- e0-ntu-colab-20261225 -->"


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    paths = [path] if path else (Path.home()/"Downloads").glob("e0_l2_colab_extra*.zip")
    for p in paths:
        if not p.is_file():
            continue
        raw = p.read_bytes()
        if sha(raw) != EXPECTED:
            continue
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            check(sorted(z.namelist()) == ["report.md", "summary.json"] and z.testzip() is None, "ZIP entries/CRC")
            return {k: z.read(k) for k in z.namelist()}
    raise ValueError("No matching ZIP. Check Downloads or use --zip FULL_PATH. Nothing written.")


def total(rows, frames):
    check(len(rows) == 3, "Expected 3 runs")
    for row in rows:
        check(row.keys() == frames.keys() and all(math.isfinite(x) and x > 0 for x in row.values()), "Clip timings")
    return median(sum(r.values()) for r in rows)


def validate(files):
    s = json.loads(files["summary.json"])
    m = s["meta"]
    for key, p in [("prior_summary_sha256", PREV/"summary.json"), ("audit_sha256", AUDIT),
                   ("input_sha256", BASE/"local_only/l2_private.npz")]:
        check(sha(p.read_bytes()) == m[key], "Different file: " + str(p))
    old = json.loads((PREV/"summary.json").read_bytes())
    frames = old["frames"]
    check(m["frames"] == frames and len(frames)==5 and sum(frames.values())==379, "Frames")
    check(m["radar_sha256"] == old["radar_sim_sha256"] == json.loads(AUDIT.read_bytes())["radar_sim_sha256"], "L2 version")
    check(s["output_array_bytes"] == old["l2_array_bytes"] == 379*240*4*4, "L2 payload")
    check((s["assumed_fps"], s["warmups"], s["repeats"]) == (30,1,3), "Protocol")
    check("Tesla T4" in s["device"] and s["cuda"]["peak_torch_MiB"]>0, "GPU")
    check(math.isclose(m["l1"], old["trace"]["total_s"]+old["mimo"]["total_s"]), "L1 time")
    check(math.isclose(total(old["l2_cpu_seconds_by_run"],frames),m["local"])
          and math.isclose(old["l2_median_total_s"],m["local"]), "Laptop time")
    limits = [s["atol_xyz_m"],s["atol_vr_mps"]]
    check(limits == [1e-5,1e-4], "Tolerance")
    for key in ["cpu","cuda"]:
        r = s[key]
        sec = total(r["seconds_by_clip"], frames)
        check(math.isclose(sec,r["median_total_s"]) and math.isclose(1000*sec/379,r["ms_per_source_frame"]), key+" statistics")
        errors = r["max_abs_xyz_m_vr_mps"]
        check(errors.keys()==frames.keys() and all(len(v)==2 and all(0<=x<=b for x,b in zip(v,limits))
                                                   for v in errors.values()), key+" errors")
        print(key, "max abs XYZ (m), vr (m/s):", *map(max, zip(*errors.values())))
    check((PREV/"report.md").is_file(), "Missing prior report")
    print("PASS: ZIP SHA-256 + CRC, input hashes, 5 clips, 379 frames, timings and logged tolerances")
    return s, old


def update(raw, s, old):
    text = raw.decode("utf-8-sig")
    if MARK in text:
        return raw
    nl = "\r\n" if "\r\n" in text else "\n"
    text = text.replace("\r\n","\n")
    head, sep, body = text.partition("## Phạm vi và nguồn")
    check(sep and head.startswith("# E0 pilot benchmark") and "RadarSimL2" in head, "Unexpected pilot_benchmark.md header")
    lines = head.splitlines()[1:]
    known = ("> **Cập nhật Colab:**", "**Cập nhật L1:**", "**Chọn L2 làm mức radar chính", "Trạng thái:")
    check(all(not x.strip() or x.startswith(known) for x in lines), "Unexpected header notes; review first")
    if "hdm05_run_01" in head:
        check(HDM.is_file(), "Missing HDM05 report")
    cpu, gpu, m = s["cpu"],s["cuda"],s["meta"]
    link = (BASE/"colab_result").as_posix()
    intro = f"""# E0 pilot benchmark — radar L1 và L2

{MARK}
## Kết quả radar trên 5 clip NTU · 25/12/2026

**Đề xuất theo Plan B:** dùng L2 NumPy trên CPU cho pilot và giữ L1 cho các phép đối chiếu nhỏ.
Cả hai dùng cùng 379 frame nguồn (2 clip ngã, 3 ADL) và hình học từ L2. L1 dùng lưới mở nối các vòng điểm L2.

| Phép đo | Tổng (s) | ms/frame nguồn L2 | Đỉnh PyTorch (MiB) |
|---|---:|---:|---:|
| L1 RF-Genesis điều chỉnh · Colab T4 | {m['l1']:.6f} | — | {old['torch_peak_MiB']:.3f} (MIMO) |
| L2 NumPy · CPU laptop | {m['local']:.6f} | {m['local']*1000/379:.6f} | — |
| L2 NumPy · CPU Colab | {cpu['median_total_s']:.6f} | {cpu['ms_per_source_frame']:.6f} | — |
| L2 PyTorch CUDA · Colab T4 | {gpu['median_total_s']:.6f} | {gpu['ms_per_source_frame']:.6f} | {gpu['peak_torch_MiB']:.3f} |

L1: một lượt sau khởi động, trace 379 frame ({old['trace']['total_s']:.6f} s) và MIMO 123 frame ở 10 Hz ({old['mimo']['total_s']:.6f} s), chưa tính tạo lưới.
L2: trung vị tổng ba lượt sau một lượt khởi động, chỉ đo mô phỏng radar. Hai phép đo Colab L2 là thử nghiệm bổ sung do trợ lý đề xuất.
Trong phiên L2 Colab, PyTorch CUDA mất {gpu['median_total_s']/cpu['median_total_s']:.2f} lần thời gian NumPy CPU. Khác thư viện và thiết bị nên chưa tách được ảnh hưởng của phần cứng.
Đỉnh PyTorch chỉ tính bộ nhớ do PyTorch cấp phát. Không suy ra độ chính xác RF hoặc độ trễ phát hiện từ thời gian mô phỏng.

[Đối chiếu L1 và L2 laptop]({PREV.as_posix()}/report.md) · [L2 Colab]({link}/report.md) · [Số liệu ba lượt]({link}/summary.json)"""
    if HDM.is_file():
        intro += " · [Thử nghiệm HDM05 riêng]("+HDM.as_posix()+")"
    intro += "\n\n## Lịch sử đo E0 trên laptop\n\nCác nhận xét bên dưới về tình trạng chưa chạy L1 phản ánh thời điểm đo cũ, trước thử nghiệm Colab.\n\n"
    prefix = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    return prefix+(intro+sep+body).replace("\n",nl).encode()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--zip",type=Path)
    files=load(parser.parse_args().zip)
    s,old=validate(files)
    before=DOC.read_bytes()
    after=update(before,s,old)
    target=BASE/"colab_result"
    target.mkdir(exist_ok=True)
    for name,data in files.items():
        path=target/name
        if path.exists():
            check(path.read_bytes()==data,"Existing output differs: "+name)
        else:
            with path.open("xb") as f:
                f.write(data)
    if before!=after:
        local=BASE/"local_only"
        check((local/".gitignore").is_file(),"Missing private folder ignore rules")
        backup=local/("pilot_before_"+sha(before)[:12]+".md")
        if not backup.exists():
            with backup.open("xb") as f:
                f.write(before)
        check(backup.read_bytes()==before,"Backup mismatch")
        with tempfile.NamedTemporaryFile(dir=DOC.parent,delete=False) as f:
            f.write(after)
        tmp=Path(f.name)
        try:
            check(DOC.read_bytes()==before,"Benchmark changed during import")
            os.replace(tmp,DOC)
        finally:
            tmp.unlink(missing_ok=True)
        print("Backup:",backup)
    print("Verified:",target)
    print("Updated:" if before!=after else "Already updated:", DOC)


if __name__=="__main__":
    main()
