"""Read local names only; generate evidence supplement, not capture settings."""
import argparse
import hashlib
import re
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = "https://papers.nips.cc/paper_files/paper/2023/file/3baf7a39d07e9f4f1e258a412df94521-"
FILTER = r"\.(cfg|ini|yaml|yml|json|xml|txt|pdf|conf|config|cli|lua)$|chirp|profilecfg|framecfg|mmwaveconfig"
MATCH = re.compile(FILTER, re.I)


def inventory(names):
    count = hits = 0
    sample = []
    for name in names:
        count += 1
        if MATCH.search(name):
            hits += 1
            if len(sample) < 10:
                sample.append(name)
    return count, hits, sample


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mmfi", type=Path, required=True)
    args = parser.parse_args()
    dest = ROOT / "reports/chirp_local_audit.md"
    if dest.exists():
        raise FileExistsError(f"Existing report: {dest}")
    tar = ROOT / "data/Taramasco"
    if not tar.is_dir():
        raise FileNotFoundError(tar)
    names = [p.relative_to(tar).as_posix() for p in tar.rglob("*") if p.is_file()]
    if not names:
        raise ValueError("Empty Taramasco directory")
    results = {"data/Taramasco": inventory(names)}
    for name in ("filtered_mmwave.zip", "MMFi_Dataset.zip"):
        print("Checking:", name, flush=True)
        with zipfile.ZipFile(args.mmfi / name) as archive:
            results[name] = inventory(i.filename for i in archive.infolist() if not i.is_dir())
    lines = [
        "# Bổ sung kiểm tra nguồn chirp — Planning 7.1",
        "", "Bổ sung cho [báo cáo trước](chirp_source_audit.md).",
        "Lệnh từ gốc dự án: `python sprint1_tools/audit_radar_sources.py --mmfi <thư_mục_chứa_hai_ZIP>`.",
        "", "## Kiểm kê tự động", "",
        "Chỉ tìm theo đường dẫn tương đối hoặc tên thành viên ZIP, không phân biệt hoa thường.",
        "Không đọc nội dung CSV/BIN, không mở ZIP lồng nhau, không quét thư mục MM-Fi đã giải nén.",
        "Bộ lọc do trợ lý đề xuất: `" + FILTER + "`.",
        "Đuôi file Taramasco: " + str(dict(sorted(Counter(Path(n).suffix.lower() for n in names).items()))),
        "", "| Nguồn | Số file | Khớp bộ lọc |", "|---|---:|---:|"]
    for name, (count, hits, _) in results.items():
        print(name, "files:", count, "candidates:", hits)
        lines.append(f"| {name} | {count} | {hits} |")
    lines.append("")
    for name, (_, _, sample) in results.items():
        if sample:
            lines.append(f"Ví dụ cần kiểm tra ({name}, tối đa 10):")
            lines.extend(f"- `{v}`" for v in sample)
    lines.extend([
        "", "Tên file không xác nhận hay loại trừ việc có cấu hình thu.",
        "", "## Đối chiếu tài liệu (trợ lý tra cứu, script không tự tải tài liệu)", "",
        "- [Taramasco, Materials and Methods](https://peerj.com/articles/19004/): IWR6843AOP, 8,3 Hz (120 ms).",
        "- [MM-Fi, phụ lục tr. 7](" + PAPER + "Supplemental-Datasets_and_Benchmarks.pdf): IWR6843AOP, 3 TX/4 RX, 60–64 GHz, tối đa 30 FPS. Không xác nhận số antenna kích hoạt.",
        "- [MM-Fi, bài chính tr. 5](" + PAPER + "Paper-Datasets_and_Benchmarks.pdf): mốc đồng bộ 10 Hz không xác định tốc độ chirp.",
        "", "Chưa xác minh được cấu hình thu cụ thể từ các phần đã đọc. Không suy ra băng thông quét từ băng chip. Giữ TBD cho các tham số chirp chưa xác minh.",
        "Cần đối chiếu profileCfg, chirpCfg, frameCfg của lần thu hoặc xác nhận tương đương từ tác giả.",
        "", "Script SHA-256: `" + hashlib.sha256(Path(__file__).read_bytes()).hexdigest() + "`."
    ])
    with dest.open("x", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("Saved:", dest)


if __name__ == "__main__":
    main()
