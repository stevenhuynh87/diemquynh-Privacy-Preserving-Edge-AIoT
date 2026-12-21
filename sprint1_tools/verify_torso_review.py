"""Rebuild only the S001/C001 calibration RGB report, from recorded observations."""
import csv
import json
import hashlib
from itertools import groupby
from pathlib import Path
from statistics import median

root = Path(__file__).resolve().parents[1] / "reports"
prefix = "ntu_s001_c001_a043_"
tracking = root / (prefix + "torso_tracking.csv")

out = root / (prefix + "torso_review.md")


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def ranges(nums):
    parts = []
    for _, group in groupby(enumerate(sorted(nums)), lambda t: t[1] - t[0]):
        span = [x for _, x in group]
        parts.append(str(span[0]) if len(span) == 1 else f"{span[0]}-{span[-1]}")
    return ", ".join(parts) or "—"


seen = {}
# Qualitative ChatGPT observations, transcribed from the prior RGB review.
# No height-based or automatic posture classifier.
observations = [
    {
        "clip": "S001C001P001R001A043",
        "first_frame": "1",
        "last_frame": "85",
        "observation": "no_confirmed_lying",
        "source": "assistant_RGB_contact_sheet_review"
    },
    {
        "clip": "S001C001P001R002A043",
        "first_frame": "1",
        "last_frame": "78",
        "observation": "no_confirmed_lying",
        "source": "assistant_RGB_contact_sheet_review"
    },
    {
        "clip": "S001C001P002R001A043",
        "first_frame": "1",
        "last_frame": "84",
        "observation": "no_confirmed_lying",
        "source": "assistant_RGB_contact_sheet_review"
    },
    {
        "clip": "S001C001P002R002A043",
        "first_frame": "1",
        "last_frame": "64",
        "observation": "no_confirmed_lying",
        "source": "assistant_RGB_contact_sheet_review"
    },
    {
        "clip": "S001C001P003R001A043",
        "first_frame": "1",
        "last_frame": "71",
        "observation": "no_confirmed_lying",
        "source": "assistant_RGB_contact_sheet_review"
    },
    {
        "clip": "S001C001P003R002A043",
        "first_frame": "1",
        "last_frame": "88",
        "observation": "no_confirmed_lying",
        "source": "assistant_RGB_contact_sheet_review"
    },
    {
        "clip": "S001C001P004R001A043",
        "first_frame": "1",
        "last_frame": "82",
        "observation": "no_confirmed_lying",
        "source": "assistant_RGB_contact_sheet_review"
    },
    {
        "clip": "S001C001P004R002A043",
        "first_frame": "1",
        "last_frame": "83",
        "observation": "no_confirmed_lying",
        "source": "assistant_RGB_contact_sheet_review"
    }
]
video_sha = {
    "S001C001P001R001A043": "7656ab3030faaed89fc11bae60899ab83d52395f33edebdd144d56a03fa5b47e",
    "S001C001P001R002A043": "324feb1b895f484ff3c3e5d1fa2256e5639844bbb1d8b9c78099227e876f3c9b",
    "S001C001P002R001A043": "c6d7967e7277798861ccb680e8e1254daacd6f3334e2948534be76b60fdcc7fd",
    "S001C001P002R002A043": "ad2a6b11124ef0298ed4acbe57734d4b3505c56d291d3d63af26cf2a7ec068d7",
    "S001C001P003R001A043": "bbf2cb176afa381b06b861ff85283d3633c451bbbc7de2da85198cdd15807c83",
    "S001C001P003R002A043": "0836abbc7a4afea5762368a131aae1d3c7817b17c4af38952f73af6374cca2f6",
    "S001C001P004R001A043": "a36388d7e51bc136bda9d085fe6bd6bf29460e7423c7dc463e97dbe957e07973",
    "S001C001P004R002A043": "9fc81e346338a7a862969e70cafccf0a6e393da34f511dcbbe815945934208d8"
}
for row in observations:
    first, last = int(row["first_frame"]), int(row["last_frame"])
    status = row["observation"]
    if first < 1 or last < first or status not in {"no_confirmed_lying", "confirmed_lying"}:
        raise ValueError(row)
    for frame in range(first, last + 1):
        key = row["clip"], frame
        if key in seen:
            raise ValueError(f"Overlapping RGB intervals: {key}")
        seen[key] = status

rows = {}
for row in records(tracking):
    key = row["clip"], int(row["frame_1based"])
    t, i, u, strict, torso = (int(row[k]) for k in
        ("n_com_tracked", "n_com_inferred", "n_com_untracked", "com17_tracked", "torso_tracked"))
    if key in rows or min(t, i, u) < 0 or t+i+u != 17 or strict != (t == 17) or torso not in (0, 1):
        raise ValueError(f"Inconsistent tracking: {key}")
    rows[key] = strict, torso, i, u
if not rows or seen.keys() != rows.keys():
    raise ValueError("RGB and tracking frame identifiers do not match exactly")
clips = sorted({c for c, f in rows})
if clips != [f"S001C001P{p:03}R{r:03}A043" for p in range(1, 5) for r in (1, 2)]:
    raise ValueError("Unexpected calibration clips")
strict = [k for k,v in rows.items() if v[0]]
torso = [k for k,v in rows.items() if v[1]]
new = [k for k in torso if not rows[k][0]]
def lying(keys):
    return sum(seen[k] == "confirmed_lying" for k in keys)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if digest(tracking) != "46fbd6aadf67bf8c33302f2b9b2c9fdfe0c911b1657986170eb335a44533cd4c":
    raise ValueError("Tracking source changed; review required")
pages = 0
entries = records(tracking)
for c in clips:
    folder = root / "ntu_torso_rgb_review" / c
    m = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))
    expected = [(int(r["frame_1based"]), str(r["actor_body_id"]), int(r["n_com_inferred"]),
                 int(r["n_com_untracked"])) for r in entries if r["clip"] == c
                and (c, int(r["frame_1based"])) in new]
    if (m["clip"] != c or m["tracking_csv_sha256"].lower() != digest(tracking)
            or m["rgb_video_sha256"].lower() != video_sha[c]
            or m["torso_joint_ids_1based"] != [3, 13, 17]
            or m["decoded_frames"] != sum(k[0] == c for k in rows)
            or m["selected_frames"] != len(expected)):
        raise ValueError("Manifest mismatch: " + c)
    actual = []
    for page in m["pages"]:
        path = folder / page["file"]
        if path.parent != folder or digest(path) != page["sha256"].lower():
            raise ValueError("Page mismatch: " + str(path))
        pages += 1
        for f in page["frames"]:
            actual.append((f["frame_1based"], str(f["actor_body_id"]),
                           f["n_com_inferred"], f["n_com_untracked"]))
    if actual != expected:
        raise ValueError("Frame/actor/tracking mismatch: " + c)
    print("PASS:", c, len(actual))

lines = ["# S001/C001 A043 — rà RGB nhóm hiệu chuẩn", "",
         "Báo cáo sinh bằng `python sprint1_tools/verify_torso_review.py`. Frame đánh số từ 1.",
         "Tracking lấy từ skeleton; tư thế lấy từ quan sát ảnh ghép RGB của trợ lý. Không suy nhãn từ COM.",
         "", "| Clip | Frame đủ 17/17 | Số frame 17/17 | Đủ tracking thân | Bổ sung | Xác nhận nằm (nhóm thân) |",
         "|---|---|---:|---:|---:|---:|"]
for c in clips:
    s = [f for clip, f in strict if clip == c]
    group = [k for k in torso if k[0] == c]
    lines.append(f"| {c} | {ranges(s)} | {len(s)} | {len(group)} | {sum(k[0]==c for k in new)} | {lying(group)} |")
lines += ["", f"Xác nhận nằm trên RGB: {lying(strict)}/{len(strict)} frame đủ 17/17; "
          f"{lying(torso)}/{len(torso)} frame đủ tracking thân (trong đó {lying(new)}/{len(new)} frame bổ sung)."]
if new:
    inf = [rows[k][2] for k in new]
    lines.append(f"Trong nhóm bổ sung: inferred từ {min(inf)} đến {max(inf)} khớp COM/frame, "
                 f"trung vị {median(inf):g}; tổng {sum(inf)} lượt khớp inferred và "
                 f"{sum(rows[k][3] for k in new)} lượt khớp untracked.")
lines += ["", "Chưa chọn h_thr. Phạm vi chỉ gồm P001–P004; giữ P005–P008 để đánh giá.",
          "Quan sát RGB không kiểm chứng mặt sàn.", "", "Nguồn đầu vào (SHA-256):"]
lines += [f"- Tracking: `{digest(tracking)}`",
          f"- Đối chiếu {len(clips)} manifest và SHA-256 của {pages} trang ảnh lưu local.",
          "", "Khớp thân: ID 3, 13, 17 (1-based), đều có state 2. Không lọc theo độ cao.",
          "Quan sát định tính của ChatGPT trên ảnh ghép RGB thu nhỏ từ video đã cung cấp.",
          "Các khoảng quan sát và SHA-256 video nằm trong script; script không tự nhận diện tư thế.",
          "Không xác nhận nằm không có nghĩa là đã loại trừ tư thế nằm ở mọi frame.",
          "Số frame khớp không chứng minh đồng bộ RGB và skeleton hay độ chính xác COM.",
          "Chi tiết số khớp inferred từng frame: cột n_com_inferred trong CSV tracking."]
with out.open("x", encoding="utf-8", newline="\n") as stream:
    stream.write("\n".join(lines) + "\n")
print("PASS:", pages, "pages;", len(new), "additional frames")
print(out)
