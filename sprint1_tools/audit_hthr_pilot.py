"""Generate the S001/C001 and HDM05 calibration report. No model changes."""
import csv
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path
import tempfile
import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "reports"
FILES = ["ntu_s001_c001_normalized_com_recheck/frames.csv",
         "ntu_s001_c001_adl17_manual_labels.csv", "ntu_s001_c001_a043_manual_labels.csv",
         "ntu_s001_c001_a043_torso_tracking.csv", "hdm05_normalized_review/frames.csv",
         "hdm05_normalized_review/metadata.json", "hdm05_manual_windows.json"]
ADL, FALL, HDM = "NTU ADL 17/17", "NTU A043", "HDM05"
POSES = ("đứng", "ngồi", "cúi", "quỳ", "nằm")


def check(cond, message):
    if not cond:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def table(data, fields):
    out = {}
    for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))):
        key = tuple(row[k] for k in fields)
        check(all(key) and key not in out, str(key))
        out[key] = row
    return out


def ratio(r):
    x, h, ref = (float(r[k]) for k in ("h_normalized", "h_proxy_m", "h_stand_proxy_m"))
    check(np.isfinite([x,h,ref]).all() and ref > 0 and
          np.isclose(x, h/ref, atol=1e-8, rtol=1e-7), "Invalid normalized height")
    return x


def load(raw):
    c, a, f, t, h, meta, windows = raw
    m = json.loads(meta)
    check(sha(c) == "5dfd8aace353ef94e24823ce1973ff8b4acfa79c2442c9c798c6c52d4ef4f3e7",
          "NTU recheck CSV changed")
    check(sha(t) == "46fbd6aadf67bf8c33302f2b9b2c9fdfe0c911b1657986170eb335a44533cd4c",
          "Tracking CSV changed")
    check(sha(h) == m["frames_sha256"] and sha(windows) == m["labels_sha256"],
          "HDM05 inputs changed")
    fields = ("clip", "frame_1based", "actor_body_id")
    com, adl, fall, track = [table(d, fields) for d in (c,a,f,t)]
    valid = {k for k,r in com.items() if r["subject"] in ("P001","P002","P003","P004")
             and r["split"] == "calibration" and k[0].startswith("S001C001")}
    expected = {k for k in valid if k[0][-4:] in ("A006","A008","A009")
                and com[k]["com_all_17_tracked"] == "1"}
    check(set(adl) == expected and len(adl) == 483, "ADL coverage mismatch")
    check(set(fall) == set(track) == {k for k in valid if k[0].endswith("A043")}
          and len(fall) == 635, "A043 coverage mismatch")
    groups = defaultdict(list)
    excluded = {}
    for source, labels in [(ADL, adl), (FALL, fall)]:
        excluded[source] = 0
        for k,r in labels.items():
            check(r["reviewed"] == "1" and r["uncertain"] in ("0","1"), str(k))
            if r["uncertain"] == "1":
                excluded[source] += 1
                continue
            posture = r["posture"]
            check(posture in POSES, str(k))
            row = com[k]
            n = int(row["com_tracked_joint_count"])
            inf = 0
            if source == FALL:
                tr = track[k]
                inf = int(tr["n_com_inferred"])
                check(tr["torso_tracked"] == "1" and int(tr["n_com_untracked"]) == 0
                      and int(tr["n_com_tracked"]) == n, str(k))
            check(0 <= inf <= 17 and n + inf == 17, str(k))
            groups[source, posture].append((row["subject"],ratio(row),inf))
    hd = table(h, ("actor","frame_1based"))
    for (actor,_),r in hd.items():
        check(r["posture"] in ("standing","lying"), "Unexpected HDM05 posture")
        if r["posture"] == "lying":
            groups[HDM,"nằm"].append((actor,ratio(r),None))
    check(len(groups[HDM,"nằm"]) == m["unique_counts"]["lying"], "Lying count mismatch")
    excluded[HDM] = m["unique_counts"].get("uncertain",0)
    return groups, excluded


def summarize(groups):
    lying = [x for _,x,_ in groups[HDM,"nằm"]]
    negatives = [x for (s,p),rows in groups.items() if s == ADL and p in POSES[:4]
                 for _,x,_ in rows]
    sitting = [x for _,x,_ in groups[ADL,"ngồi"]]
    check(lying and sitting, "Missing lying or seated reference")
    high, low = max(lying), min(negatives)
    threshold = (high + low)/2 if high < low else None
    margin = min(sitting)-threshold if threshold is not None else None
    summary = []
    for (s,p),rows in sorted(groups.items()):
        values = np.array([x for _,x,_ in rows])
        inferred = [i for _,_,i in rows if i is not None]
        summary.append(dict(source=s, posture=p, subjects=len({a for a,_,_ in rows}),
                            frames=len(rows), negative=int(sum(values < 0)),
                            below=int(sum(values < threshold)) if threshold is not None else None,
                            min_p05_median_p95_max=np.percentile(values,[0,5,50,95,100]).tolist(),
                            inferred_min_median_max=np.percentile(inferred,[0,50,100]).tolist() if inferred else None))
    return dict(max_lying=high,min_adl=low,candidate_ratio=threshold,
                min_sitting_margin=margin, groups=summary)


def main():
    out = ROOT / "hthr_pilot_review"
    if out.exists():
        raise FileExistsError(f"Refusing overwrite: {out}")
    raw = [(ROOT/f).read_bytes() for f in FILES]
    groups, excluded = load(raw)
    result = summarize(groups)
    result.update(uncertain_excluded=excluded, input_sha256=dict(zip(FILES,map(sha,raw))),
                  script_sha256=sha(Path(__file__).read_bytes()), status="exploratory_only")
    lines = ["# Kiểm tra ngưỡng chiều cao chuẩn hóa — pilot",
             "", "Lệnh: `python sprint1_tools/audit_hthr_pilot.py`. Đơn vị: h/h_stand (không thứ nguyên).",
             "Theo hướng dẫn của cố vấn: đối chiếu nằm HDM05 với tư thế không nằm NTU.",
             "Quy tắc thăm dò do trợ lý đề xuất sau khi xem thống kê: lấy trung điểm giữa max nằm HDM05 và min không nằm ADL 17/17 nếu có khoảng trống. Nhạy với cực trị.",
             "Chỉ S001/C001 P001–P004, ADL A006/A008/A009. A043 là clip ngã, chỉ đối chiếu riêng; không dùng để chọn ngưỡng. P005–P008 không tham gia.",
             "Nhãn do người thực hiện rà RGB hoặc hình chiếu skeleton, có trợ lý hỗ trợ diễn giải một số ảnh. Không coi là xác nhận độc lập.",
             "Loại nhãn chưa chắc khỏi thống kê: " + str(excluded) + ".",
             "", f"Max nằm: {result['max_lying']:.8f}; min ADL: {result['min_adl']:.8f}."]
    if result["candidate_ratio"] is not None:
        lines.append(f"Ngưỡng thử: {result['candidate_ratio']:.8f}; lề min ngồi ADL trừ ngưỡng: {result['min_sitting_margin']:.8f}.")
    else:
        lines.append("Không có khoảng phân tách; chưa chọn ngưỡng.")
    lines += ["", "| Nguồn | Nhãn | Người | Frame | Min/P05/Median/P95/Max | Inferred min/median/max | h < 0 | Dưới ngưỡng |",
              "|---|---|---:|---:|---|---|---:|---:|"]
    for g in result["groups"]:
        pct = " / ".join(f"{v:.6f}" for v in g["min_p05_median_p95_max"])
        inf = g["inferred_min_median_max"] or "—"
        count = g["below"] if g["below"] is not None else "—"
        lines.append(f"| {g['source']} | {g['posture']} | {g['subjects']} | {g['frames']} | {pct} | {inf} | {g['negative']} | {count} |")
    lines += ["", "Đếm theo frame với h/h_stand < ngưỡng thử, giữ cả giá trị âm. Giá trị âm là COM dưới sàn ước lượng, chưa xác định nguyên nhân.",
              "Thiếu nhóm quỳ đủ 17/17 trong ADL." if not groups.get((ADL,"quỳ")) else "",
              "HDM05 dùng các đoạn đã sàng lọc, gộp trùng theo người và frame. Z-up giả định, sàn và ánh xạ khớp xấp xỉ. Hai nguồn khác hệ đo.",
              "Frame liên tiếp không độc lập. Đây là số đếm trên dữ liệu hiệu chuẩn, chưa đánh giá độc lập, không phải báo động giả/24 giờ. Không đổi ngưỡng theo mét trong extractor.",
              "SHA-256 và số liệu đầy đủ: `summary.json`."]
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        stage = Path(tmp)/out.name
        stage.mkdir()
        (stage/"summary.json").write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
        (stage/"report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
        stage.rename(out)
    print("Candidate ratio:", result["candidate_ratio"], "Sitting margin:", result["min_sitting_margin"])
    for g in result["groups"]:
        print(g["source"],g["posture"],"below:",g["below"],"/",g["frames"],"negative:",g["negative"])
    print("Saved:",out)


if __name__ == "__main__":
    main()
