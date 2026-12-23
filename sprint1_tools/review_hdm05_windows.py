"""Exploratory HDM05 visual review. Run from C:/phykd_fall with preview_env.
Candidate source: local hdm05_com_candidate_screen.csv. BodyModel arguments,
22-joint edges and 120-frame radius follow the supplied pilot scripts.
Extending that radius to all nine centres and manually marking intervals
are assistant-proposed review choices, not validated labels or thresholds.
"""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile

import numpy as np

EDGES = [(0,1),(1,4),(4,7),(7,10),(0,2),(2,5),(5,8),(8,11),
         (0,3),(3,6),(6,9),(9,12),(12,15),(9,13),(13,16),(16,18),
         (18,20),(9,14),(14,17),(17,19),(19,21)]
EXPECTED = {("bk",1),("bk",10515),("mm",7710),("mm",10023),("mm",11822),
            ("dg",6180),("dg",6907),("dg",8179),("dg",8361)}
LABELS = ("standing", "lying", "other", "uncertain")


def digest(path):
    with path.open("rb") as src:
        h = hashlib.sha256()
        for chunk in iter(lambda: src.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sources(root):
    path = root / "review/hdm05_com_candidate_screen.csv"
    data = path.read_bytes()
    rows = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    keys = sorted((r["actor"], int(r["frame"])) for r in rows
                  if r["group_screening"] in ("standing", "lying_candidate"))
    if keys != sorted(EXPECTED):
        raise ValueError("Unexpected pilot centres; check screening CSV")
    files = {a: root / "MPI_HDM05" / a / f"HDM_{a}_04-01_01_120_poses.npz"
             for a in ("bk", "dg", "mm")}
    model = root / "body_models/male/model.npz"
    sizes = {}
    for a, p in files.items():
        with np.load(p, allow_pickle=False) as d:
            if str(d["gender"].item()).lower() != "male" or float(d["mocap_framerate"]) != 120:
                raise ValueError(p)
            n, dim = d["poses"].shape
            if dim != 156 or d["trans"].shape != (n, 3) or d["betas"].size != 16:
                raise ValueError(p)
            sizes[a] = n
    windows = []
    for a, c in keys:
        if not 1 <= c <= sizes[a]:
            raise ValueError((a, c))
        windows.append((a, c, max(1,c-120), min(sizes[a],c+120)))
    meta = dict(screen_sha256=hashlib.sha256(data).hexdigest(),
                script_sha256=digest(Path(__file__)), model_sha256=digest(model),
                motion_sha256={p.name:digest(p) for p in files.values()},
                frame_numbering="1-based inclusive", fps=120, radius_frames=120,
                origin="Manual pose review of pilot candidates; assistant-proposed window protocol",
                limitations="SMPL+H projections only; assumes Z up; not independent validation. Deduplicate overlapping frames before analysis.")
    return windows, files, model, meta


def decode(body, path, lo, hi):
    import torch
    with np.load(path, allow_pickle=False) as data:
        p = data["poses"][lo-1:hi].astype(np.float32)
        t = data["trans"][lo-1:hi].astype(np.float32)
        b = data["betas"].astype(np.float32).reshape(1, 16)
    pieces = []
    with torch.no_grad():
        for i in range(0,len(p),32):
            q = torch.from_numpy(p[i:i+32])
            out = body(root_orient=q[:,:3].contiguous(), pose_body=q[:,3:66].contiguous(),
                       pose_hand=q[:,66:156].contiguous(), trans=torch.from_numpy(t[i:i+32]),
                       betas=torch.from_numpy(np.repeat(b,len(q),axis=0)))
            pieces.append(out.Jtr[:,:22].cpu().numpy().copy())
    j = np.concatenate(pieces)
    if j.shape != (hi-lo+1,22,3) or not np.isfinite(j).all():
        raise ValueError("Invalid joint data")
    j[:,:,:2] -= j[:,0:1,:2].copy()
    return j


def check(records, windows):
    valid = {(a,c):(lo,hi) for a,c,lo,hi in windows}
    seen = set()
    for r in records:
        key = r["actor"],r["center"]
        lo,hi = valid[key]
        if key in seen or r["label"] not in LABELS or not lo <= r["start"] <= r["end"] <= hi:
            raise ValueError(f"Invalid record {key}")
        seen.add(key)


def gui(windows, files, body, meta, dest, records):
    import tkinter as tk
    from tkinter import ttk, messagebox
    root = tk.Tk()
    root.title("HDM05 • Tự rà tư thế • Không hiển thị COM")
    info = ttk.Label(root)
    info.pack(pady=4)
    canvas = tk.Canvas(root,width=820,height=345,bg="white")
    canvas.pack()
    pos = tk.IntVar()
    left, right = tk.StringVar(), tk.StringVar()
    pick = tk.StringVar()
    state = {}
    saved = {(r["actor"],r["center"]):r for r in records}
    pending = lambda: next((i for i,w in enumerate(windows) if w[:2] not in saved), None)

    def draw(*_):
        if "j" not in state:
            return
        a,c,lo,hi = windows[state["i"]]
        n = pos.get()
        if not lo <= n <= hi:
            return
        j = state["j"][n-lo]
        canvas.delete("all")
        for dim,x0,color,caption in [(0,205,"#164998","X–Z"),(1,615,"#ac5115","Y–Z")]:
            canvas.create_text(x0,15,text=caption,fill=color)
            xy = [(x0+state["scale"]*v[dim],182-state["scale"]*(v[2]-state["mid"])) for v in j]
            for u,v in EDGES:
                canvas.create_line(*xy[u],*xy[v],fill=color,width=3)
            x,y=xy[15]
            canvas.create_oval(x-6,y-6,x+6,y+6,fill=color)
        info.config(text=f"{state['i']+1}/9   |   {a}   |   Mốc {c}   |   Frame {n}   |   Phạm vi {lo}–{hi}   |   Đã lưu {len(saved)}/9")

    slider = tk.Scale(root,orient="horizontal",variable=pos,length=780,command=draw)
    slider.pack()
    nav=ttk.Frame(root)
    nav.pack()
    def step(d):
        _,_,lo,hi=windows[state["i"]]
        pos.set(max(lo,min(hi,pos.get()+d)))
        draw()
        return "break"
    for d in (-10,-1,1,10):
        ttk.Button(nav,text=f"{d:+d}",command=lambda d=d:step(d)).pack(side="left")
    for key,d in (("Left",-1),("Right",1)):
        root.bind("<"+key+">",lambda e,d=d:step(d))
    ttk.Label(root,text="Rà đoạn liên tục cùng tư thế. Đặt hai đầu đoạn trước khi lưu. Nếu không rõ, đánh dấu Chưa chắc.").pack(pady=4)
    bar=ttk.Frame(root)
    bar.pack()
    for title,var in (("Đặt đầu",left),("Đặt cuối",right)):
        ttk.Button(bar,text=title,command=lambda v=var:v.set(str(pos.get()))).pack(side="left")
        ttk.Label(bar,textvariable=var,width=8).pack(side="left")
    for title,value in zip(("Đứng","Nằm","Khác","Chưa chắc"),LABELS):
        ttk.Radiobutton(bar,text=title,value=value,variable=pick).pack(side="left",padx=5)

    def load(i):
        if not 0 <= i < len(windows):
            return
        a,c,lo,hi=windows[i]
        info.config(text=f"Đang dựng {a} {lo}–{hi} ...")
        root.update_idletasks()
        try:
            j=decode(body,files[a],lo,hi)
        except Exception as e:
            messagebox.showerror("Lỗi dựng pose",str(e))
            root.destroy()
            return
        z=j[:,:,2]
        state.update(i=i,j=j,mid=(z.min()+z.max())/2,
                     scale=min(155,185/max(.01,float(np.abs(j[:,:,:2]).max())),295/max(.01,float(np.ptp(z)))))
        slider.config(from_=lo,to=hi)
        pos.set(c)
        old=saved.get((a,c),{})
        left.set(str(old.get("start","")))
        right.set(str(old.get("end","")))
        pick.set(old.get("label",""))
        draw()

    def commit():
        a,c,lo,hi=windows[state["i"]]
        if not pick.get():
            return messagebox.showwarning("Thiếu nhãn","Chọn tư thế trước.")
        if not left.get() and not right.get() and pick.get()=="uncertain":
            left.set(str(pos.get()))
            right.set(str(pos.get()))
        if not left.get() or not right.get() or int(left.get())>int(right.get()):
            return messagebox.showwarning("Thiếu khoảng","Đặt đầu và cuối theo thứ tự frame.")
        new=dict(saved)
        new[a,c]=dict(actor=a,center=c,start=int(left.get()),end=int(right.get()),label=pick.get())
        check(new.values(),windows)
        if (a,c) in saved and not messagebox.askyesno("Đã lưu","Cập nhật lựa chọn cũ của mốc này?"):
            return
        try:
            with tempfile.NamedTemporaryFile("w",dir=dest.parent,delete=False,encoding="utf-8") as f:
                json.dump(dict(metadata=meta,records=list(new.values())),f,indent=2)
                f.write("\n")
            os.replace(f.name,dest)
        except OSError as e:
            return messagebox.showerror("Chưa lưu",str(e))
        saved.update(new)
        if pending() is None:
            draw()
            messagebox.showinfo("Đã lưu","Đã rà 9 mốc. Chưa chọn ngưỡng.")
        else:
            load(pending())
    buttons=ttk.Frame(root)
    buttons.pack(pady=7)
    ttk.Button(buttons,text="Lưu và tiếp tục",command=commit).pack(side="left")
    ttk.Button(buttons,text="Xem mốc đã lưu trước",command=lambda:load(state["i"]-1)).pack(side="left")
    ttk.Button(buttons,text="Mốc sau",command=lambda:load(state["i"]+1)).pack(side="left")
    ttk.Label(root,text="Đổi mốc hoặc đóng cửa sổ trước khi bấm Lưu sẽ bỏ lựa chọn chưa lưu.").pack()
    root.after(30,lambda:load(pending() or 0))
    root.mainloop()


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--amass",type=Path,required=True)
    args=p.parse_args()
    dest=Path(__file__).resolve().parents[1]/"reports"/"hdm05_manual_windows.json"
    windows,files,model,meta=sources(args.amass)
    records=[]
    if dest.exists():
        data=json.loads(dest.read_text(encoding="utf-8"))
        if data["metadata"]!=meta:
            raise ValueError("Changed sources or script; refusing to overwrite previous review")
        records=data["records"]
        check(records,windows)
    from human_body_prior.body_model.body_model import BodyModel
    body=BodyModel(bm_fname=str(model),num_betas=16).eval()
    print(f"9 centres | saved {len(records)} | {dest}",flush=True)
    gui(windows,files,body,meta,dest,records)


if __name__=="__main__":
    main()
