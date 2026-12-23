"""Human-only posture review, S001/C001 ADL. Adapted from review_rgb_manual.py.
Strict 17/17 subset for exploratory review only; no posture inference. Run from the repository root."""
import csv
import hashlib
import io
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

REPORTS = Path(__file__).resolve().parents[1] / "reports"
SOURCE = REPORTS / "ntu_s001_c001_normalized_com_recheck" / "frames.csv"
OUT = REPORTS / "ntu_s001_c001_adl17_manual_labels.csv"
LABELS = ("đứng", "ngồi", "cúi", "quỳ", "nằm")
FIELDS = ("clip", "frame_1based", "actor_body_id", "posture", "uncertain", "reviewed")


EXPECTED_SHA = "5dfd8aace353ef94e24823ce1973ff8b4acfa79c2442c9c798c6c52d4ef4f3e7"
EXPECTED = {"A006": (679, 203), "A008": (660, 137), "A009": (638, 143)}


def select(records):
    groups = {f"S001C001P{p:03}R{rep:03}{a}": {}
              for p in range(1, 5) for rep in (1, 2) for a in EXPECTED}
    for r in records:
        clip = r["clip"]
        if clip not in groups:
            continue
        n = int(r["frame_1based"])
        if (r["split"] != "calibration" or r["subject"] != clip[8:12]
                or r["action"] != clip[-4:] or not r["actor_body_id"].isdigit()
                or n in groups[clip] or r["com_all_17_tracked"] not in ("0", "1")
                or (int(r["com_tracked_joint_count"]) == 17) != (r["com_all_17_tracked"] == "1")):
            raise ValueError(f"Invalid or duplicate source: {clip} frame {n}")
        groups[clip][n] = r
    rows, counts = [], {}
    for clip, records_by_id in sorted(groups.items()):
        counts[clip] = len(records_by_id)
        if not records_by_id or sorted(records_by_id) != list(range(1, counts[clip]+1)):
            raise ValueError(f"Missing clip or frame: {clip}")
        for n, r in sorted(records_by_id.items()):
            if r["com_all_17_tracked"] == "1":
                rows.append(dict(clip=clip, frame_1based=str(n), actor_body_id=r["actor_body_id"],
                                 posture="", uncertain="", reviewed="0"))
    for action, expected in EXPECTED.items():
        pair = (sum(v for c, v in counts.items() if c.endswith(action)),
                sum(r["clip"].endswith(action) for r in rows))
        if pair != expected:
            raise ValueError(f"{action}: {pair} vs expected {expected}")
    return rows, counts


def table():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != EXPECTED_SHA:
        raise ValueError("Unexpected frames.csv SHA-256; check the COM recheck source.")
    rows, counts = select(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
    if OUT.exists():
        with OUT.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != list(FIELDS):
                raise ValueError("Unexpected manual CSV header")
            old = list(reader)
        for a, b in zip(rows, old, strict=True):
            if any(a[k] != b[k] for k in FIELDS[:3]):
                raise ValueError("Manual CSV frame mismatch")
            if b["reviewed"] == "0" and a == b:
                continue
            if (b["reviewed"] != "1" or b["uncertain"] not in ("0", "1")
                    or not (b["posture"] in LABELS or (b["posture"] == "" and b["uncertain"] == "1"))):
                raise ValueError("Invalid manual record")
        return old, counts
    return rows, counts


def save(rows):
    with tempfile.NamedTemporaryFile("w", dir=OUT.parent, delete=False,
                                     encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    try:
        os.replace(f.name, OUT)
    finally:
        Path(f.name).unlink(missing_ok=True)


def frames(archive, clip, count):
    # Decode one whole clip in presentation order; never seek by approximate timestamp.
    with tempfile.TemporaryDirectory() as folder:
        video = Path(folder) / "video.avi"
        with ZipFile(archive) as z:
            member, = [n for n in z.namelist() if Path(n).name == clip + "_rgb.avi"]
            with z.open(member) as src, video.open("wb") as dst:
                shutil.copyfileobj(src, dst)
        images = []
        try:
            import cv2
        except ImportError:
            exe = shutil.which("ffmpeg")
            if not exe:
                import imageio_ffmpeg
                exe = imageio_ffmpeg.get_ffmpeg_exe()
            subprocess.run([exe, "-v", "error", "-xerror", "-i", str(video), "-vsync", "0",
                            "-vf", "scale=960:540", "-q:v", "2", str(video.parent / "%05d.jpg")],
                           check=True)
            images = [p.read_bytes() for p in sorted(video.parent.glob("*.jpg"))]
        else:
            cap = cv2.VideoCapture(str(video))
            try:
                while True:
                    ok, frame = cap.read()
                    if not ok:
                        break
                    small = cv2.resize(frame, (960, 540), interpolation=cv2.INTER_AREA)
                    ok, encoded = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 95])
                    if not ok:
                        raise ValueError("JPEG conversion failed")
                    images.append(encoded.tobytes())
            finally:
                cap.release()
    if len(images) != count:
        raise ValueError(f"{clip}: RGB {len(images)} vs tracking {count}")
    return images


def main():
    import tkinter as tk
    from tkinter import messagebox, ttk
    from PIL import ImageTk
    from sprint1_tools.audit_ntu_com_tracking import ARCHIVE

    archive = ARCHIVE.parent / "nturgbd_rgb_s001.zip"
    if not archive.is_file():
        raise FileNotFoundError(archive)
    rows, counts = table()
    with ZipFile(archive) as z:
        names = [Path(n).name for n in z.namelist()]
    for clip in counts:
        if names.count(clip + "_rgb.avi") != 1:
            raise ValueError(f"Missing or duplicate RGB: {clip}")
    print(f"ADL: {len(counts)} clips | {sum(counts.values())} frames | "
          f"17/17: {len(rows)} | reviewed: {sum(r['reviewed']=='1' for r in rows)}", flush=True)
    root = tk.Tk()
    root.title("ADL 17/17 • S001/C001 • Tự rà tư thế RGB")
    width = min(960, root.winfo_screenwidth()-60, int((root.winfo_screenheight()-265)*16/9))
    info = ttk.Label(root, font=("Segoe UI", 11))
    info.pack(pady=4)
    picture = ttk.Label(root)
    picture.pack()
    state = ttk.Label(root)
    state.pack(pady=3)
    unsure = tk.BooleanVar(value=False)
    ttk.Checkbutton(root, text="Chưa chắc về nhãn sắp chọn (chọn trước khi bấm 1–5)",
                    variable=unsure).pack()
    buttons = ttk.Frame(root)
    buttons.pack(pady=4)
    nav = ttk.Frame(root)
    nav.pack()
    ttk.Label(root, text="Chọn nhãn để lưu và đi tiếp. ← / → qua mẫu đủ 17/17 (có thể nhảy số). Đóng cửa sổ để nghỉ.").pack(pady=3)
    idx = 0
    current = None
    images = []

    def show(i):
        nonlocal idx, current, images
        i = max(0, min(i, len(rows)-1))
        row = rows[i]
        clip = row["clip"]
        if current != clip:
            try:
                images = frames(archive, clip, counts[clip])
            except Exception as exc:
                messagebox.showerror("Không đọc được RGB", str(exc))
                root.destroy()
                return
            current = clip
        idx = i
        number = int(row["frame_1based"])
        with Image.open(io.BytesIO(images[number-1])) as im:
            im.thumbnail((width, 540))
            picture.image = ImageTk.PhotoImage(im)
        picture.configure(image=picture.image)
        done = sum(x["reviewed"] == "1" for x in rows)
        info.configure(text=f"{clip}   |   Frame {number}/{counts[clip]}   |   Đã lưu {done}/{len(rows)}")
        unsure.set(row["uncertain"] == "1")
        label = row["posture"] or "không rõ"
        state.configure(text="Chưa gán" if row["reviewed"] == "0" else
                        "Bạn đã lưu: " + label + (" • chưa chắc" if unsure.get() else ""))

    def pending():
        return next((i for i, x in enumerate(rows) if x["reviewed"] == "0"), None)

    def mark(label):
        old = rows[idx]
        rows[idx] = dict(old, posture=label, uncertain=str(int(not label or unsure.get())), reviewed="1")
        try:
            save(rows)
        except OSError as exc:
            rows[idx] = old
            messagebox.showerror("Chưa lưu. Đóng CSV trong Excel rồi thử lại.", str(exc))
            return
        nxt = pending()
        if nxt is None and old["reviewed"] == "0":
            show(idx)
            messagebox.showinfo("Đã lưu", f"Đã xem đủ {len(rows)} frame, gồm cả các frame chưa chắc.")
        else:
            show(idx+1 if idx+1 < len(rows) else (idx if nxt is None else nxt))

    for key, label in enumerate(("", *LABELS)):
        ttk.Button(buttons, text=f"{key} • {label or 'Không rõ'}",
                   command=lambda x=label: mark(x)).grid(row=0, column=(key-1) % 6)
        root.bind(str(key), lambda event, x=label: mark(x))
    for key, delta, text in (("Left", -1, "← Trước"), ("Right", 1, "Sau →")):
        root.bind("<"+key+">", lambda event, d=delta: show(idx+d))
        ttk.Button(nav, text=text, command=lambda d=delta: show(idx+d)).pack(side="left")
    ttk.Button(nav, text="Chưa xem đầu tiên",
               command=lambda: show(idx if pending() is None else pending())).pack(side="left")
    print("Lưu sau mỗi lần chọn:", OUT, flush=True)
    show(pending() or 0)
    root.mainloop()


if __name__ == "__main__":
    main()
