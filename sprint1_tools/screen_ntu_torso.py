"""Calibration tracking screen only; no RGB labels or threshold."""
import csv
import json
from pathlib import Path
from zipfile import ZipFile

from physics.ntu_quality import COM_JOINTS, TORSO_JOINTS
from sprint1_tools.audit_ntu_com_tracking import ARCHIVE
from sprint1_tools.normalize_ntu_com import read_actor


def main():
    reports = Path(__file__).resolve().parents[1] / "reports"
    review = json.loads((reports / "ntu_s001_c001_body_review.json").read_text(encoding="utf-8-sig"))
    actors = {c["clip"]: c["actor_body_id"] for c in review["clips"]}
    rows = []
    baseline = 0
    with ZipFile(ARCHIVE) as z:
        members = z.namelist()
        for p in range(1, 5):
            for r in (1, 2):
                clip = f"S001C001P{p:03}R{r:03}A043"
                member, = [m for m in members if Path(m).name == clip + ".skeleton"]
                _, states, actor = read_actor(z.read(member), actors.get(clip))
                com = states[:, COM_JOINTS]
                torso = (states[:, TORSO_JOINTS] == 2).all(axis=1)
                strict = (com == 2).all(axis=1)
                baseline += int(strict.sum())
                for i, s in enumerate(com):
                    rows.append((clip, i+1, actor, int(torso[i]), int(strict[i]),
                                 int((s==2).sum()), int((s==1).sum()), int((s==0).sum())))
                print(clip, "torso:", int(torso.sum()), "new:", int((torso & ~strict).sum()))
    if baseline != 211:
        raise ValueError(f"17/17 baseline mismatch: {baseline} vs 211")
    dest = reports / "ntu_s001_c001_a043_torso_tracking.csv"
    with dest.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("clip","frame_1based","actor_body_id","torso_tracked","com17_tracked",
                         "n_com_tracked","n_com_inferred","n_com_untracked"))
        writer.writerows(rows)
    print("Baseline:", baseline, "Torso:", sum(row[3] for row in rows),
          "New RGB frames:", sum(row[3] and not row[4] for row in rows))
    print(dest)


if __name__ == "__main__":
    main()
