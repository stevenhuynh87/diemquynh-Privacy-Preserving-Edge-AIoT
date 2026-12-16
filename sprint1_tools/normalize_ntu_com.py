"""Export exploratory normalized COM and tracking quality for S001/C001."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from physics.extractor import estimate_ntu_com_winter14

COM_IDS = [4] + list(range(5, 21))
COM_INDEX = np.array(COM_IDS) - 1


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_actor(raw, selected_id):
    """Require selected actor in every frame; never choose largest motion."""
    stream = io.StringIO(raw.decode("utf-8-sig"))

    def line():
        text = stream.readline()
        if not text.strip():
            raise ValueError("Unexpected empty line or end of skeleton")
        return text.split()

    total = int(line()[0])
    if total < 1:
        raise ValueError("Empty skeleton")
    poses, states, actor_ids = [], [], []

    for frame in range(1, total + 1):
        count = int(line()[0])
        if count < 1:
            raise ValueError(f"Frame {frame}: no body")
        if selected_id is None and count != 1:
            raise ValueError(f"Frame {frame}: multiple bodies need RGB review")
        found = []
        seen = set()
        for _ in range(count):
            body_id = line()[0]
            if body_id in seen:
                raise ValueError(f"Frame {frame}: duplicate body ID")
            seen.add(body_id)
            if int(line()[0]) != 25:
                raise ValueError("Expected 25 joints")
            xyz, tracking = [], []
            for _ in range(25):
                values = line()
                if len(values) != 12:
                    raise ValueError("Expected 12 joint fields")
                xyz.append([float(v) for v in values[:3]])
                state = int(values[11])
                if state not in (0, 1, 2):
                    raise ValueError("Invalid tracking state")
                tracking.append(state)
            if selected_id is None or body_id == selected_id:
                found.append((body_id, xyz, tracking))

        if len(found) != 1:
            raise ValueError(f"Frame {frame}: selected actor missing/ambiguous")
        body_id, xyz, tracking = found[0]
        actor_ids.append(body_id)
        poses.append(xyz)
        states.append(tracking)

    if len(set(actor_ids)) != 1:
        raise ValueError("Actor ID changes across frames")
    if stream.read().strip():
        raise ValueError("Unexpected trailing skeleton content")
    pose = np.asarray(poses, dtype=float)
    if not np.isfinite(pose).all():
        raise ValueError("Nonfinite actor coordinates; review required")
    return pose, np.asarray(states), actor_ids[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path,
                        help="NTU skeleton ZIP containing the 64 S001/C001 clips")
    parser.add_argument("--reports-dir", type=Path, default=REPO / "reports",
                        help="Directory with plane, body review and standing JSONs")
    parser.add_argument("--output-dir", type=Path,
                        help="New output directory; existing directories are rejected")
    args = parser.parse_args()
    reports = args.reports_dir
    output = args.output_dir or reports / "ntu_s001_c001_normalized_com"
    if not args.archive.is_file():
        raise FileNotFoundError(f"Skeleton archive not found: {args.archive}")
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")

    plane_path = reports / "ntu_s001_c001_floor_candidate.json"
    plane_bytes = plane_path.read_bytes()
    plane = json.loads(plane_bytes)
    if (plane["setup"], plane["camera"]) != ("S001", "C001"):
        raise ValueError("Wrong plane setup/camera")
    normal = np.asarray(plane["floor_normal_camera"], dtype=float)
    offset = float(plane["floor_offset_m"])
    if (
        normal.shape != (3,) or not np.isfinite(normal).all()
        or not np.isfinite(offset)
        or not np.isclose(np.linalg.norm(normal), 1, rtol=0, atol=1e-6)
    ):
        raise ValueError("Invalid plane")
    calibration = set(plane["calibration_subjects"])
    evaluation = set(plane["evaluation_subjects"])
    if calibration != {"001", "002", "003", "004"} or evaluation != {
        "005", "006", "007", "008"
    }:
        raise ValueError("Subject split differs from the fixed split")

    review_bytes = (reports / "ntu_s001_c001_body_review.json").read_bytes()
    reviewed = json.loads(review_bytes)["clips"]
    actors = {r["clip"]: str(r["actor_body_id"]) for r in reviewed}
    if len(actors) != 5 or len(reviewed) != 5:
        raise ValueError("Expected five unique reviewed clips")

    references, reference_hashes = {}, {}
    for i in range(1, 9):
        subject = f"P{i:03d}"
        path = reports / f"ntu_s001_c001_standing_{subject}.json"
        raw = path.read_bytes()
        record = json.loads(raw)
        if (
            record["subject"] != subject
            or record["setup"] != "S001" or record["camera"] != "C001"
            or record["plane_config_sha256"] != digest(plane_bytes)
        ):
            raise ValueError(f"{subject}: reference provenance mismatch")
        count = record["frame_end_1based"] - record["frame_start_1based"] + 1
        if count < 1 or record["all_com_joints_tracked_frames"] != count:
            raise ValueError(f"{subject}: incomplete standing tracking")
        value = float(record["h_stand_proxy_m"])
        if not np.isfinite(value) or value <= 0:
            raise ValueError(f"{subject}: invalid reference")
        references[subject] = value
        reference_hashes[path.name] = digest(raw)

    expected = {
        f"S001C001P{p:03d}R{r:03d}A{a:03d}"
        for p in range(1, 9) for r in (1, 2) for a in (6, 8, 9, 43)
    }
    rows, summaries, source_hashes = [], [], {}
    with zipfile.ZipFile(args.archive) as archive:
        members = {}
        for member in archive.namelist():
            name = Path(member).name
            stem = Path(name).stem
            if name.endswith(".skeleton") and stem in expected:
                if stem in members:
                    raise ValueError(f"Duplicate clip: {stem}")
                members[stem] = member
        if set(members) != expected:
            raise ValueError(f"Missing clips: {sorted(expected - set(members))}")
        if not set(actors).issubset(expected):
            raise ValueError("Unexpected reviewed clip")

        print(f"Processing {len(members)} clips...", flush=True)
        for index, clip in enumerate(sorted(members), 1):
            raw = archive.read(members[clip])
            pose, states, body_id = read_actor(raw, actors.get(clip))
            subject, action = clip[8:12], clip[16:20]
            split = "calibration" if subject[1:] in calibration else "evaluation"
            com = estimate_ntu_com_winter14(pose)["com_m"]
            height = com @ normal + offset
            ratio = height / references[subject]
            if not np.isfinite(ratio).all():
                raise ValueError(f"{clip}: invalid normalized COM")
            counts = (states[:, COM_INDEX] == 2).sum(axis=1)
            valid = counts == len(COM_IDS)

            for t in range(len(pose)):
                rows.append({
                    "clip": clip, "subject": subject, "action": action,
                    "split": split, "frame_1based": t + 1,
                    "actor_body_id": body_id,
                    "body_selection": (
                        "reviewed_body_id" if clip in actors else "single_stable_body"
                    ),
                    "com_tracked_joint_count": int(counts[t]),
                    "com_all_17_tracked": int(valid[t]),
                    "h_proxy_m": float(height[t]),
                    "h_stand_proxy_m": references[subject],
                    "h_normalized": float(ratio[t]),
                })
            summaries.append({
                "clip": clip, "subject": subject, "action": action,
                "split": split, "frames": len(pose),
                "all_17_tracked_frames": int(valid.sum()),
                "tracked_h_normalized_min": (
                    float(ratio[valid].min()) if valid.any() else ""
                ),
                "tracked_h_normalized_max": (
                    float(ratio[valid].max()) if valid.any() else ""
                ),
            })
            source_hashes[clip] = digest(raw)
            if index % 8 == 0:
                print(f"Processed {index}/{len(members)} clips", flush=True)

    metadata = {
        "status": "exploratory_normalized_COM_not_threshold_validation",
        "method": "h_proxy = COM dot normal + offset; h_normalized = h_proxy / h_stand_proxy",
        "implementation_origin": "Assistant-proposed implementation of requested normalization",
        "com_joint_ids": COM_IDS,
        "plane_sha256": digest(plane_bytes),
        "body_review_sha256": digest(review_bytes),
        "standing_reference_sha256": reference_hashes,
        "skeleton_member_sha256": source_hashes,
        "script_sha256": digest(Path(__file__).read_bytes()),
        "extractor_sha256": digest((REPO / "physics/extractor.py").read_bytes()),
        "calibration_subjects": sorted(calibration),
        "evaluation_subjects": sorted(evaluation),
        "clip_count": len(summaries),
        "frame_count": len(rows),
        "limitations": [
            "Plane is a foot-joint proxy, not an independently measured floor.",
            "Tracking state 2 does not guarantee coordinate accuracy.",
            "All frames retained; summaries use all-17-tracked frames only.",
            "No interpolation or tracking-error correction.",
            "Reviewed actor correspondence covers only the listed RGB frames.",
            "No lying intervals assigned; A043 is not a per-frame lying label.",
            "All subjects previously inspected exploratorily; evaluation is not untouched.",
            "No threshold selected."
        ]
    }
    output.mkdir(parents=True)
    for name, records in (
        ("frames.csv", rows), ("clip_summary.csv", summaries)
    ):
        with (output / name).open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    with (output / "metadata.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(metadata, stream, indent=2, allow_nan=False)
        stream.write("\n")

    print(f"Clips: {len(summaries)}; frames: {len(rows)}")
    for subject in references:
        selected = [s for s in summaries if s["subject"] == subject]
        total = sum(s["frames"] for s in selected)
        tracked = sum(s["all_17_tracked_frames"] for s in selected)
        print(f"{subject}: {len(selected)} clips; COM tracked={tracked}/{total}")
    print("Saved:", output)
    print("No lying labels or threshold selected; raw data unchanged.")


if __name__ == "__main__":
    main()
