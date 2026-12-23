"""Exploratory HDM05 h/h_stand. Run alongside review_hdm05_windows.py.

Advisor: use normalized mocap lying heights separately from NTU negatives.
Project pilot: SMPL+H mapping, no DMPL, Z up, standing mesh minimum proxy.
Assistant-proposed implementation: median standing interval per actor as
in NTU, full precision floor checked against the rounded screening CSV,
unique actor/frame observations, descriptive frame percentiles only.
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
import sys
import tempfile

import numpy as np
import review_hdm05_windows as review

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
EXPECTED_EXTRACTOR = "1a2c2f02c3d65cd6ed6a3d9562f0cd923f0d22086663fd947790b3111130a2e2"


def unique(records):
    labels = {}
    for r in records:
        for f in range(r["start"], r["end"] + 1):
            key = r["actor"], f
            if labels.setdefault(key, r["label"]) != r["label"]:
                raise ValueError(f"Conflicting labels: {key}")
    return labels


def ntu(j):
    # Zero-based, approximate mapping from supplied HDM05 pilot.
    if j.shape[1:] != (52, 3) or not np.isfinite(j).all():
        raise ValueError("Invalid SMPL+H joints")
    pose = np.repeat(j[:, :1], 25, axis=1)
    mapping = {0:0, 1:6, 2:12, 3:15, 4:16, 5:18, 6:20,
               8:17, 9:19, 10:21, 12:1, 13:4, 14:7, 15:10,
               16:2, 17:5, 18:8, 19:11}
    for dst, src in mapping.items():
        pose[:, dst] = j[:, src]
    pose[:, 7] = j[:, [24, 27, 30, 33, 36]].mean(axis=1)
    pose[:, 11] = j[:, [39, 42, 45, 48, 51]].mean(axis=1)
    return pose.astype(float)


def decode(body, path, frames, anchor):
    import torch
    with np.load(path, allow_pickle=False) as d:
        p, t, b = [d[k].astype(np.float32) for k in ("poses", "trans", "betas")]
    chunks = []
    floor = None
    with torch.no_grad():
        for start in range(0, len(frames), 32):
            batch = frames[start:start + 32]
            ids = np.asarray(batch) - 1
            q = torch.from_numpy(p[ids])
            result = body(root_orient=q[:, :3].contiguous(),
                          pose_body=q[:, 3:66].contiguous(),
                          pose_hand=q[:, 66:156].contiguous(),
                          trans=torch.from_numpy(t[ids]),
                          betas=torch.from_numpy(np.repeat(b.reshape(1, 16), len(ids), axis=0)))
            chunks.append(result.Jtr[:, :52].cpu().numpy().copy())
            if anchor in batch:
                floor = float(result.v[batch.index(anchor), :, 2].min().item())
    return ntu(np.concatenate(chunks)), floor


def normalize(pose, floor, names, estimator):
    pose[:, :, 2] -= floor
    h = estimator(pose)["com_m"][:, 2]
    ref = float(np.median(h[names == "standing"]))
    if not np.isfinite(h).all() or not np.isfinite(ref) or ref <= 0:
        raise ValueError("Invalid heights or standing reference")
    return h, ref, h / ref


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--amass", type=Path, required=True)
    root = parser.parse_args().amass
    out = REPORTS / "hdm05_normalized_review"
    if out.exists():
        raise FileExistsError(f"Existing output; no overwrite: {out}")
    source = REPORTS / "hdm05_manual_windows.json"
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    records = data["records"]
    windows, files, model, meta = review.sources(root)
    if data["metadata"] != meta:
        raise ValueError("Review inputs changed; check review script, screening CSV, model and motions")
    review.check(records, windows)
    if len(records) != len(windows):
        raise ValueError("Incomplete review")
    labels = unique(records)
    duplicates = sum(r["end"] - r["start"] + 1 for r in records) - len(labels)
    sys.path.insert(0, str(ROOT))
    extractor = ROOT / "physics/extractor.py"
    sha = review.digest(extractor)
    if sha != EXPECTED_EXTRACTOR:
        raise ValueError(f"Extractor differs from NTU recheck: {sha}")
    from physics import extractor as ex
    if Path(ex.__file__).resolve() != extractor:
        raise ValueError("Unexpected extractor path")
    from human_body_prior.body_model.body_model import BodyModel
    body = BodyModel(bm_fname=str(model), num_betas=16).eval()
    with (root / "review/hdm05_com_candidate_screen.csv").open(encoding="utf-8-sig", newline="") as f:
        anchors = [r for r in csv.DictReader(f) if r["group_screening"] == "standing"]
    rows, stats = [], {}
    print("Verified inputs. Unique:", dict(Counter(labels.values())), "duplicates removed:", duplicates)
    for actor, path in files.items():
        anchor_row, = [r for r in anchors if r["actor"] == actor]
        anchor = int(anchor_row["frame"])
        if labels.get((actor, anchor)) != "standing":
            raise ValueError(f"Floor anchor not reviewed as standing: {actor}")
        frames = sorted(f for (a, f), v in labels.items() if a == actor and v in ("standing", "lying"))
        names = np.array([labels[actor, f] for f in frames])
        pose, floor = decode(body, path, frames, anchor)
        if round(floor, 4) != float(anchor_row["standing_mesh_floor_proxy_z_m"]):
            raise ValueError(f"Floor mismatch: {actor} {floor}")
        if pose[frames.index(anchor), 3, 2] <= pose[frames.index(anchor), 0, 2]:
            raise ValueError(f"Standing Z direction check failed: {actor}")
        h, ref, ratio = normalize(pose, floor, names, ex.estimate_ntu_com_winter14)
        rows.extend((actor, path.name, f, name, floor, x, ref, y)
                    for f, name, x, y in zip(frames, names, h, ratio))
        stats[actor] = dict(floor_frame=anchor, floor_proxy_m=floor, h_stand_proxy_m=ref,
                            standing=int(sum(names == "standing")), lying=int(sum(names == "lying")))
        print(actor, stats[actor], flush=True)
    lying = [r[-1] for r in rows if r[3] == "lying"]
    if not lying:
        raise ValueError("No reviewed lying frames")
    pct = np.percentile(lying, [0, 5, 50, 95, 100]).tolist()
    info = dict(review_inputs=meta, labels_sha256=review.digest(source),
                extractor_sha256=sha, analysis_sha256=review.digest(Path(__file__)),
                unique_counts=dict(Counter(labels.values())), duplicate_frames_removed=duplicates,
                actors=stats, lying_min_p05_median_p95_max=pct, h_thr_selected=False,
                method=__doc__, limitations=[
                    "Only standing and lying included. Uncertain and other retained in original review.",
                    "Pilot-selected windows; correlated frames are not independent samples.",
                    "Assumed Z up; mesh floor and SMPL+H to NTU joint mapping are proxies.",
                    "Manual labels from projected skeletons; AI-assisted guidance, not independent validation."])
    with tempfile.TemporaryDirectory(dir=REPORTS) as temp:
        stage = Path(temp) / out.name
        stage.mkdir()
        with (stage / "frames.csv").open("x", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow("actor,motion,frame_1based,posture,floor_proxy_m,h_proxy_m,h_stand_proxy_m,h_normalized".split(","))
            w.writerows(rows)
        info["frames_sha256"] = review.digest(stage / "frames.csv")
        (stage / "metadata.json").write_text(json.dumps(info, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        stage.rename(out)
    print("Lying min/P05/median/P95/max:", np.round(pct, 6))
    print("Saved:", out, "| No threshold selected.")


if __name__ == "__main__":
    main()
