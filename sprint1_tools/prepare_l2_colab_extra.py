"""From C:/phykd_fall: python -m sprint1_tools.prepare_l2_colab_extra"""
import json
from datetime import datetime, timezone
from pathlib import Path
import argparse
import numpy as np
from sprint1_tools.compare_e0_ntu_radar import FRAMES, OLD, REPORTS, SHARED, sha, require

LOAD = """
from google.colab import files
import io, os, platform, sys, subprocess, tempfile, hashlib, json, time, torch
from datetime import datetime, timezone
from pathlib import Path
if not torch.cuda.is_available():
    raise RuntimeError("Chọn GPU trong Thời gian chạy, rồi chạy lại ô này.")
gpu = torch.cuda.get_device_name()
print("GPU:", gpu, "| Torch:", torch.__version__, "| NumPy:", np.__version__)
work = Path(tempfile.mkdtemp(prefix="l2_extra_"))
cwd = Path.cwd()
try:
    os.chdir(work)
    uploaded = files.upload()
finally:
    os.chdir(cwd)
if len(uploaded)!=1:
    raise ValueError("Chọn đúng một file l2_private.npz")
raw = next(iter(uploaded.values()))
if hashlib.sha256(raw).hexdigest()!=meta['input_sha256']:
    raise ValueError("Sai gói dữ liệu hoặc khác lần xuất notebook")
with np.load(io.BytesIO(raw),allow_pickle=False) as f:
    poses = {k:f[k] for k in meta['frames']}
    refs = {k:f['ref_'+k] for k in poses}
print("SHA-256 PASS | 5 clips | 379 frames")
"""

PORT = """
def torch_l2(pose):
    # Port of the E0 defaults only, with the same transported ring normals.
    x=pose.double()
    kw=dict(dtype=x.dtype,device=x.device)
    a,b=torch.tensor(RadarSimL2.BONES,device=x.device).T
    axis=x[:,b]-x[:,a]
    norm=lambda y: torch.linalg.vector_norm(y,dim=-1,keepdim=True)
    length=norm(axis)
    z=torch.tensor([0.,0.,1.],**kw)
    u=torch.where(length>0,axis/torch.where(length>0,length,1.),z)
    ref=torch.where(u[...,2:3].abs()>0.9,torch.tensor([0.,1.,0.],**kw),z)
    fallback=torch.linalg.cross(u,ref)
    fallback=fallback/norm(fallback)
    normals=[fallback[0]]
    for j in range(1,len(x)):
        v=normals[-1]
        p=v-(v*u[j]).sum(-1,keepdim=True)*u[j]
        size=norm(p)
        normals.append(torch.where(size>1e-8,p/size.clamp_min(1e-8),fallback[j]))
    n=torch.stack(normals)
    m=torch.linalg.cross(u,n)
    w=torch.linspace(0,1,3,**kw)[None,None,:,None]
    center=(1-w)*x[:,a,None,:]+w*x[:,b,None,:]
    angle=2*torch.pi*torch.arange(4,**kw)/4
    delta=.05*(n[:,:,None,None,:]*angle.cos()[:,None]+m[:,:,None,None,:]*angle.sin()[:,None])
    points=(center[:,:,:,None,:]+delta).reshape(len(x),240,3)
    velocity=torch.gradient(points,spacing=(1/30,),dim=(0,))[0]
    radius=norm(points)
    radial=(velocity*(points/torch.where(radius>0,radius,1.))).sum(-1,keepdim=True)
    return torch.cat((points,radial),dim=-1).float()
"""

MEASURE = """
@torch.inference_mode()
def measure(cuda):
    model=RadarSimL2()
    inputs={k:torch.from_numpy(x).cuda() if cuda else x for k,x in poses.items()}
    sync=torch.cuda.synchronize if cuda else lambda:None
    runs=[]
    errors={}
    for rep in range(4):
        if rep==1 and cuda:
            sync()
            baseline=torch.cuda.memory_allocated()
            torch.cuda.reset_peak_memory_stats()
        row={}
        for k,x in inputs.items():
            sync()
            start=time.perf_counter_ns()
            y=torch_l2(x) if cuda else model.simulate(x,30.)
            sync()
            row[k]=(time.perf_counter_ns()-start)/1e9
            arr=y.cpu().numpy() if cuda else y
            if arr.shape!=refs[k].shape or not np.isfinite(arr).all():
                raise ValueError(k+" invalid output")
            err=np.abs(arr-refs[k])
            diff=[float(err[:,:,:3].max()),float(err[:,:,3].max())]
            errors[k]=[max(a,b) for a,b in zip(errors.get(k,[0,0]),diff)]
            if diff[0]>1e-5 or diff[1]>1e-4:
                raise ValueError(f"{k}: max XYZ m / vr m/s {diff} exceeds tolerance")
            del y,arr
        if rep: runs.append(row)
    total=float(np.median([sum(r.values()) for r in runs]))
    return dict(seconds_by_clip=runs,median_total_s=total,ms_per_source_frame=total*1000/379,
                max_abs_xyz_m_vr_mps=errors,peak_torch_MiB=torch.cuda.max_memory_allocated()/2**20 if cuda else None,
                baseline_torch_MiB=baseline/2**20 if cuda else None)
cpu=measure(False)
print("CPU NumPy PASS:",cpu['ms_per_source_frame'],"ms/frame")
cuda=measure(True)
print("CUDA PyTorch PASS:",cuda['ms_per_source_frame'],"ms/frame | Peak PyTorch MiB:",cuda['peak_torch_MiB'])
"""

SAVE = r'''
import zipfile
stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
device=subprocess.check_output(["nvidia-smi","--query-gpu=name,driver_version,memory.total","--format=csv"],text=True)
processor=next((s.split(':',1)[1].strip() for s in Path('/proc/cpuinfo').read_text().splitlines() if s.startswith('model name')),'unknown')
summary=dict(meta=meta,utc=stamp,device=device,processor=processor,platform=platform.platform(),
             python=sys.version,numpy=np.__version__,torch=str(torch.__version__),cuda_build=torch.version.cuda,
             cpu=cpu,cuda=cuda,output_array_bytes=sum(r.nbytes for r in refs.values()),
             warmups=1,repeats=3,assumed_fps=30,atol_xyz_m=1e-5,atol_vr_mps=1e-4)
md=f"""# E0 — L2 bổ sung trên Colab

5 clip NTU, 379 frame, 30 Hz giả định. Giữ khớp inferred. Mỗi frame có 240 điểm XYZ và vận tốc hướng tâm.
CPU: {processor}. GPU: {gpu}. PyTorch {torch.__version__}; NumPy {np.__version__}.

| Phép đo | Tổng trung vị (s) | ms/frame nguồn | Đỉnh PyTorch (MiB) |
|---|---:|---:|---:|
| L1 RF-Genesis điều chỉnh, T4, lần trước (1 lượt) | {meta['l1']:.6f} | — | — |
| L2 NumPy laptop, lần trước | {meta['local']:.6f} | {meta['local']*1000/379:.6f} | — |
| L2 NumPy CPU Colab | {cpu['median_total_s']:.6f} | {cpu['ms_per_source_frame']:.6f} | — |
| L2 PyTorch CUDA Colab | {cuda['median_total_s']:.6f} | {cuda['ms_per_source_frame']:.6f} | {cuda['peak_torch_MiB']:.3f} |

Bổ sung do trợ lý đề xuất, không thay kết quả trước. L2: 1 lượt làm nóng, 3 lượt đo, trung vị tổng 5 clip. Không tính đọc, kiểm tra, truyền pose/kết quả giữa máy chủ và GPU, thermal và ghi file. CUDA đồng bộ trước và sau mỗi clip. Đỉnh cấp phát PyTorch gồm đầu vào đã nạp, không phải toàn VRAM.
Sai lệch tối đa cho phép so với L2 laptop: 1e-5 m mỗi tọa độ, 1e-4 m/s vận tốc (đề xuất kiểm tra số học, không phải sai số cảm biến). Dung lượng mảng mỗi bản L2: {summary['output_array_bytes']} byte.
L1 lần trước gồm trace 379 frame và MIMO 123 frame ở 10 Hz, chưa tính tạo lưới. Không giả định cùng phiên máy. Khác đầu ra và phạm vi tính giờ; không suy ra hệ số tăng tốc thuần phần cứng hay độ chính xác RF.
"""
md=md.replace("Tổng trung vị (s)","Tổng thời gian (s)")
dest=work/("e0_l2_colab_extra_"+stamp+".zip")
with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
    z.writestr("summary.json",json.dumps(summary,indent=2,allow_nan=False))
    z.writestr("report.md",md)
print(md)
print("ZIP SHA-256:",hashlib.sha256(dest.read_bytes()).hexdigest())
files.download(str(dest))
'''


def export(samples):
    src = Path("sim/radar_sim.py").read_bytes()
    audit = json.loads((SHARED/"audit.json").read_bytes())
    previous = REPORTS/"e0_ntu_radar_compare/20261224T071104948461Z/summary.json"
    summary = json.loads(previous.read_bytes())
    require(sha(src)==audit["radar_sim_sha256"]==summary["radar_sim_sha256"], "L2 source mismatch")
    require(audit["geometry_checks_passed"] and summary["frames"]==FRAMES, "Wrong run")
    data = {}
    for k,n in FRAMES.items():
        c = audit["clips"][k]
        pose, ref = samples/(k+".npz"), OLD/(k+".npz")
        require(sha(pose.read_bytes())==c["source_sha256"] and sha(ref.read_bytes())==c["l2_npz_sha256"], k)
        with np.load(pose,allow_pickle=False) as f, np.load(ref,allow_pickle=False) as g:
            x,y = f["joints_camera_m"],g["radar_points"]
        require(x.shape==(n,25,3) and y.shape==(n,240,4) and np.isfinite(x).all() and np.isfinite(y).all(), k)
        data[k],data["ref_"+k]=x,y
    folder=REPORTS/"e0_l2_colab_extra"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    local=folder/"local_only"
    local.mkdir(parents=True)
    (local/".gitignore").write_text("*\n",encoding="ascii")
    pack=local/"l2_private.npz"
    np.savez_compressed(pack,**data)
    meta=dict(frames=FRAMES,input_sha256=sha(pack.read_bytes()),radar_sha256=sha(src),
              prior_summary_sha256=sha(previous.read_bytes()),audit_sha256=sha((SHARED/"audit.json").read_bytes()),
              export_sha256=sha(Path(__file__).read_bytes()),local=summary["l2_median_total_s"],
              l1=summary["trace"]["total_s"]+summary["mimo"]["total_s"])
    cells=[]
    for title,code in [
        ("1 · L2 bổ sung — kiểm tra GPU và chọn l2_private.npz trong phiên riêng được phép xử lý NTU. Không chia sẻ gói này.",src.decode("utf-8-sig")+"\nmeta="+repr(meta)+"\n"+LOAD),
        ("2 · Đo NumPy CPU và bản chuyển PyTorch CUDA. Dừng nếu sai lệch vượt ngưỡng kiểm tra.",PORT+MEASURE),
        ("3 · Tải báo cáo và JSON, không kèm dữ liệu NTU.",SAVE)]:
        compile(code,title,"exec")
        cells.extend([dict(cell_type="markdown",metadata={},source=["## "+title]),
                      dict(cell_type="code",metadata={},execution_count=None,outputs=[],source=code.splitlines(True))])
    notebook=folder/"S02_L2_Colab_extra.ipynb"
    notebook.write_text(json.dumps(dict(nbformat=4,nbformat_minor=4,cells=cells,
        metadata=dict(accelerator="GPU",kernelspec=dict(name="python3",display_name="Python 3"))),
        ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
    print("PASS: inputs verified | 5 clips | 379 frames")
    print("Notebook:",notebook.resolve())
    print("Private input:",pack.resolve())


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--samples",type=Path,default=Path(r"C:\Q\NCKH\Privacy-Preserving Edge AIoT Fall Detection via Cross-Modal Knowledge Distillation from RGB to Low-Resolution\phykd_datasets\NTU_RGBD_120\physics_samples"))
    export(parser.parse_args().samples)
