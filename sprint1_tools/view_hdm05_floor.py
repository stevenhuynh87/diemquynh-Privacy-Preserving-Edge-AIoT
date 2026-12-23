"""Read-only companion to review_hdm05_windows.py. No annotations or COM.
Uses the actor's standing mesh minimum Z recorded in the pilot CSV.
The dashed line is a proxy, not an independently measured floor.
"""
import argparse
import csv
import math
from pathlib import Path
import numpy as np
from review_hdm05_windows import EDGES, decode, sources


def floors(root):
    with (root / "review/hdm05_com_candidate_screen.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["group_screening"] == "standing"]
    refs = {"bk":1, "mm":7710, "dg":6180}
    if len(rows)!=3 or {r["actor"]:int(r["frame"]) for r in rows} != refs:
        raise ValueError("Unexpected standing references")
    result = {r["actor"]:float(r["standing_mesh_floor_proxy_z_m"]) for r in rows}
    if not all(map(math.isfinite, result.values())):
        raise ValueError("Invalid floor proxy")
    return result


def layout(j, floor):
    z = j[:,:,2]
    low, high = min(float(z.min()),floor), max(float(z.max()),floor)
    scale = min(240, 184/max(.01,float(np.abs(j[:,:,:2]).max())), 267/max(.01,high-low))
    return scale, lambda value: 302 - (value-low)*scale


def main():
    import tkinter as tk
    from tkinter import ttk
    from human_body_prior.body_model.body_model import BodyModel
    p=argparse.ArgumentParser()
    p.add_argument("--amass",type=Path,required=True)
    args=p.parse_args()
    windows, files, model, _ = sources(args.amass)
    levels=floors(args.amass)
    body=BodyModel(bm_fname=str(model),num_betas=16).eval()
    root=tk.Tk()
    root.title("HDM05 • Chỉ xem • Không lưu nhãn")
    select=ttk.Combobox(root,state="readonly",width=50,values=[
        f"{i}/9   |   {a}   |   Mốc {c}   |   {lo}–{hi}"
        for i,(a,c,lo,hi) in enumerate(windows,1)])
    select.pack(pady=5)
    canvas=tk.Canvas(root,width=820,height=340,bg="white")
    canvas.pack()
    state={}
    pos=tk.IntVar()
    def draw(*_):
        if not state:
            return
        lo,hi=state["bounds"]
        n=pos.get()
        if not lo<=n<=hi:
            return
        j=state["j"][n-lo]
        y=state["y"]
        canvas.delete("all")
        for dim,x0,color,title in ((0,205,"#164998","X–Z"),(1,615,"#ac5115","Y–Z")):
            canvas.create_text(x0,15,text=title,fill=color)
            fy=y(state["floor"])
            canvas.create_line(x0-198,fy,x0+198,fy,fill="#bb1544",width=2,dash=(6,4))
            xy=[(x0+state["scale"]*v[dim],y(v[2])) for v in j]
            for u,v in EDGES:
                canvas.create_line(*xy[u],*xy[v],fill=color,width=3)
            for k,r,fill in [(15,6,color),(0,4,"#008458"),(12,4,"#008458")]:
                x,h=xy[k]
                canvas.create_oval(x-r,h-r,x+r,h+r,fill=fill)
        canvas.create_text(410,325,text="Nét đứt đỏ: sàn ước lượng từ mesh lúc đứng   •   Hai chấm xanh lá: hông và cổ",fill="#702039")
    slider=tk.Scale(root,variable=pos,length=790,orient="horizontal",command=draw)
    slider.pack()
    def load(*_):
        a,c,lo,hi=windows[select.current()]
        state.clear()
        j=decode(body,files[a],lo,hi)
        scale,y=layout(j,levels[a])
        state.update(j=j,bounds=(lo,hi),floor=levels[a],y=y,scale=scale)
        slider.configure(from_=lo,to=hi)
        pos.set(c)
        draw()
    select.bind("<<ComboboxSelected>>",load)
    select.current(0)
    load()
    root.mainloop()


if __name__=="__main__":
    main()
