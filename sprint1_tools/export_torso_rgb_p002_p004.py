"""Assistant-proposed RGB review export. Run as a module from repo root."""
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decode(path):
    try:
        import cv2
    except ImportError:
        exe = shutil.which("ffmpeg")
        if not exe:
            import imageio_ffmpeg
            exe = imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run([exe, "-v", "error", "-xerror", "-i", str(path),
                        "-vsync", "0", "-vf", "scale=480:270",
                        str(path.parent / "%06d.png")], check=True)
        for frame in sorted(path.parent.glob("*.png")):
            with Image.open(frame) as im:
                yield im.convert("RGB")
        return
    cap = cv2.VideoCapture(str(path))
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            small = cv2.resize(frame, (480, 270), interpolation=cv2.INTER_AREA)
            yield Image.fromarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
    finally:
        cap.release()


def run(archive):
    reports = Path(__file__).resolve().parents[1] / "reports"
    src = reports / "ntu_s001_c001_a043_torso_tracking.csv"
    digest = sha(src)
    if digest != "46fbd6aadf67bf8c33302f2b9b2c9fdfe0c911b1657986170eb335a44533cd4c":
        raise ValueError("Tracking CSV differs from verified P001 source")
    with src.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    root = reports / "ntu_torso_rgb_review"
    root.mkdir(exist_ok=True)
    try:
        font = ImageFont.truetype("arial.ttf", 17)
    except OSError:
        font = ImageFont.load_default()
    total = 0
    with ZipFile(archive) as z:
        for p in (2, 3, 4):
            for r in (1, 2):
                clip = f"S001C001P{p:03}R{r:03}A043"
                group = [x for x in rows if x["clip"] == clip]
                if sorted(int(x["frame_1based"]) for x in group) != list(range(1, len(group)+1)):
                    raise ValueError(clip)
                selected = {int(x["frame_1based"]): x for x in group
                            if x["torso_tracked"] == "1" and x["com17_tracked"] == "0"}
                member, = [m for m in z.namelist() if Path(m).name == clip + "_rgb.avi"]
                print("Checking", clip, flush=True)
                dest = root / clip
                with tempfile.TemporaryDirectory(dir=root) as tmp:
                    tmp = Path(tmp)
                    video = tmp / "rgb.avi"
                    with z.open(member) as f, video.open("wb") as v:
                        shutil.copyfileobj(f, v)
                    video_sha = sha(video)
                    if dest.exists():
                        old = json.loads((dest / "manifest.json").read_text(encoding="utf-8-sig"))
                        ids = [x["frame_1based"] for pg in old["pages"] for x in pg["frames"]]
                        if (old["clip"] != clip or old["tracking_csv_sha256"] != digest
                                or old["rgb_video_sha256"] != video_sha or ids != sorted(selected)
                                or old["decoded_frames"] != len(group)
                                or any(sha(dest / pg["file"]) != pg["sha256"] for pg in old["pages"])):
                            raise ValueError(f"Existing export differs: {dest}")
                        print("Verified existing:", len(ids))
                        total += len(ids)
                        continue
                    stage = tmp / "pages"
                    stage.mkdir()
                    pages, entries = [], []
                    count = done = 0
                    for count, im in enumerate(decode(video), 1):
                        if count not in selected:
                            continue
                        row = selected[count]
                        if not entries:
                            sheet = Image.new("RGB", (1920, 1800))
                        x, y = len(entries) % 4 * 480, len(entries) // 4 * 300
                        sheet.paste(im, (x, y+30))
                        ImageDraw.Draw(sheet).text((x+6, y+4), f"{clip} | frame {count}", font=font, fill="white")
                        entries.append(dict(frame_1based=count, actor_body_id=row["actor_body_id"],
                                            n_com_inferred=int(row["n_com_inferred"]),
                                            n_com_untracked=int(row["n_com_untracked"])))
                        done += 1
                        if len(entries) == 24 or done == len(selected):
                            page = stage / f"page_{len(pages)+1:02}.png"
                            sheet.crop((0, 0, 1920, 300*((len(entries)+3)//4))).save(page)
                            pages.append(dict(file=page.name, sha256=sha(page), frames=entries))
                            entries = []
                    if count != len(group) or done != len(selected) or not done:
                        raise ValueError(f"{clip}: decoded {count}/{len(group)}, selected {done}/{len(selected)}")
                    data = dict(clip=clip, method_origin="Assistant-proposed RGB review export",
                                selection="torso_tracked=1 and com17_tracked=0; no height filter",
                                torso_joint_ids_1based=[3, 13, 17], tracking_csv_sha256=digest,
                                rgb_member=member, rgb_video_sha256=video_sha, decoded_frames=count,
                                selected_frames=done, pages=pages, posture_labels_assigned=False,
                                limitations=["Resized previews; inspect ambiguous frames at original size.",
                                             "Frame counts do not prove synchronization or COM accuracy."])
                    (stage / "manifest.json").write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")
                    stage.rename(dest)
                    print("Exported:", done, "of", count, flush=True)
                    total += done
    print("P002-P004 selected:", total, "| No posture labels or threshold assigned.")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        from sprint1_tools.audit_ntu_com_tracking import ARCHIVE
        run(ARCHIVE.parent / "nturgbd_rgb_s001.zip")
    else:
        run(Path(sys.argv[1]))
