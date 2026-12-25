"""Proposed compute-only E0 control, not an anatomical or RF validation.
Run from project root: python -m sprint1_tools.prepare_e0_shared_surface --samples <physics_samples>
Local-only vertex files; do not commit the meshes or original NTU data.
"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sim import radar_sim

# From the user's five verified E0 inputs. No labels are inferred.
INPUTS = {
    "S001C001P001R001A043": (85, "7dff3d5549af934ae262be772eee56672ec999c2f90e8274d10748061a879dbf"),
    "S001C001P008R001A043": (63, "9cefea93c14170d1e9c531d02c6df8481992c415bc190be22f8577fc7287c88f"),
    "S001C001P008R001A006": (83, "d7c77a8e28c8db10914ea28789d21aa679f574d18d5043b8b56ae29fd694b8ce"),
    "S001C001P008R001A008": (85, "0bb9591a7bcdddcf3b33ad98f7712a277ae76d2331bd56f103e91b0a8b9aa84f"),
    "S001C001P008R001A009": (63, "f9d105a448d806d3fcdda386357aef83991f3c404f0491ee206517f9e5fb5526"),
}
L2_DIR = Path("reports/e0_pilot_l2_cylinder_029ead1_run1/run_01")
FPS = 30.0


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def topology(radar):
    if (len(radar.BONES),radar.points_per_bone,radar.points_per_ring)!=(20,3,4):
        raise ValueError("Expected 20 bones x 3 rings x 4 vertices")
    idx = np.arange(240,dtype=np.int32).reshape(20,3,4)
    faces = []
    for rings in idx:
        for lo,hi in zip(rings[:-1],rings[1:]):
            for k in range(4):
                j = (k+1)%4
                faces.extend([(lo[k],lo[j],hi[k]),(lo[j],hi[j],hi[k])])
    return np.array(faces,dtype=np.int32)


def validate(radar, pose, cloud, faces):
    # The L2 vertices are used without changing coordinates, radii or time samples.
    n = len(pose)
    if cloud.shape!=(n,240,4) or not np.isfinite(cloud).all():
        raise ValueError("Invalid radar_points")
    xyz = np.ascontiguousarray(cloud[:,:,:3])
    rings = xyz.astype(float).reshape(n,20,3,4,3)
    a,b = np.asarray(radar.BONES).T
    starts,ends = pose[:,a].astype(float),pose[:,b].astype(float)
    centers = np.stack([starts,(starts+ends)/2,ends],axis=2)
    center_error = float(np.abs(rings.mean(axis=3)-centers).max())
    offset = rings-centers[:,:,:,None,:]
    radius_error = float(np.abs(np.linalg.norm(offset,axis=-1)-radar.surface_radius_m).max())
    # Float32 roundoff allowance for indexing checks, not a physical acceptance threshold.
    tol = 16*np.finfo(np.float32).eps*max(1.,float(np.abs(xyz).max()))
    if max(center_error,radius_error)>tol:
        raise ValueError("Point order or radius does not match L2 geometry")
    tri = xyz.astype(float)[:,faces]
    normal = np.cross(tri[:,:,1]-tri[:,:,0],tri[:,:,2]-tri[:,:,0])
    bone_mid = np.repeat(centers[:,:,1],16,axis=1)
    outward = np.sum(normal*(tri.mean(axis=2)-bone_mid),axis=2)
    bad = (outward<=0) | (np.linalg.norm(normal,axis=2)==0)
    depth = xyz[:,:,2].astype(float)
    if depth.min()<=0:
        raise ValueError("Nonpositive camera depth")
    # Geometric inclusion only, square perspective 60 degree FOV from RF-Genesis.
    inside = np.max(np.abs(xyz[:,:,:2]),axis=2)<=depth*np.tan(np.deg2rad(30))
    info = dict(ring_center_max_component_error_m=center_error, radius_max_abs_error_m=radius_error,
                numerical_tolerance_m=float(tol), depth_min_max_m=[float(depth.min()),float(depth.max())],
                nonoutward_or_degenerate_triangles=int(bad.sum()),
                bad_frames_1based=(np.flatnonzero(bad.any(axis=1))+1).tolist(),
                frames_fully_inside_60deg=int(inside.all(axis=1).sum()),
                outside_frames_1based=(np.flatnonzero(~inside.all(axis=1))+1).tolist())
    return xyz,info


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--samples",type=Path,required=True)
    parser.add_argument("--l2",type=Path,default=L2_DIR)
    args=parser.parse_args()
    radar=radar_sim.RadarSimL2(sensor_origin=(0.,0.,0.))
    faces=topology(radar)
    if radar.surface_radius_m!=0.05:
        raise ValueError("Unexpected pilot radius")
    vertex_arrays={}
    clips={}
    for clip,(n,expected) in INPUTS.items():
        src=args.samples/(clip+".npz")
        old=args.l2/(clip+".npz")
        if sha(src)!=expected:
            raise ValueError("Input hash mismatch: "+clip)
        with np.load(src,allow_pickle=False) as f:
            pose=f["joints_camera_m"]
            state=f["tracking_state"]
        if (pose.shape!=(n,25,3) or state.shape!=(n,25) or not np.isfinite(pose).all()
                or not np.isin(state,[1,2]).all()):
            raise ValueError("Unexpected E0 input: "+clip)
        with np.load(old,allow_pickle=False) as f:
            cloud=f["radar_points"]
        if not np.array_equal(radar.simulate(pose,FPS),cloud):
            raise ValueError("Saved L2 mismatch: "+clip)
        xyz,info=validate(radar,pose,cloud,faces)
        vertex_arrays[clip]=xyz
        clips[clip]=dict(frames=n,source_sha256=expected,l2_npz_sha256=sha(old),
                         inferred_joint_frames=int((state==1).sum()),**info)
        print(clip, "| frames:",n, "| bad triangles:",info["nonoutward_or_degenerate_triangles"],
              "| FOV:",info["frames_fully_inside_60deg"],"/",n)
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest=Path("reports/e0_shared_surface")/stamp
    dest.mkdir(parents=True,exist_ok=False)
    valid=all(not c["bad_frames_1based"] for c in clips.values())
    meta=dict(method="Assistant-proposed E0 compute control. Connect adjacent L2 rings with outward lateral triangles, no caps, no inter-bone bridges; no SMPL fitting.",
              limitations="Four points per ring produce square cross sections. Overlap and open ends possible. Includes inferred joints. FOV does not establish visibility, anatomy, or signal accuracy. No L1 run or timing.",
              script_sha256=sha(__file__),radar_sim_sha256=sha(radar_sim.__file__),numpy=np.__version__,
              camera_coordinates="NTU XYZ m, sensor at origin, positive Z depth, no conversion applied",
              assumed_source_fps=FPS,radius_m=radar.surface_radius_m,vertices_per_frame=240,
              triangles_per_frame=len(faces),total_frames=sum(c["frames"] for c in clips.values()),
              geometry_checks_passed=valid,clips=clips)
    if valid:
        local=dest/"local_only"
        local.mkdir()
        (local/".gitignore").write_text("*\n",encoding="ascii")
        mesh=local/"surface.npz"
        np.savez_compressed(mesh,faces=faces,**vertex_arrays)
        with np.load(mesh,allow_pickle=False) as f:
            if not np.array_equal(f["faces"],faces) or any(
                    not np.array_equal(f[k],v) for k,v in vertex_arrays.items()):
                raise ValueError("Mesh round trip mismatch")
        meta["mesh_sha256"]=sha(mesh)
    (dest/"audit.json").write_text(json.dumps(meta,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("Total frames:",meta["total_frames"],"| vertices:",240,"| faces:",len(faces))
    print("Geometry checks:",valid,"| L1 not run")
    print("Saved:",dest)
    if not valid:
        raise SystemExit("See audit.json: invalid triangles; mesh not exported.")


if __name__=="__main__":
    main()
