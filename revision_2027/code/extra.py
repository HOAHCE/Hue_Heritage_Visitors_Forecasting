# Common-target-date check, zero days in the second backtest, tuning summary
import pandas as pd,numpy as np,glob,json,os,sys
O="work/res"
def ens(b):
    P=pd.read_csv(f"{O}/predictions_{b}.csv.gz"); P["t"]=P.origin+P.h-1
    return P.groupby(["model","s","h","t"]).agg(y=("y","first"),p=("pred","mean")).reset_index().assign(ae=lambda d:(d.p-d.y).abs())
E=ens("main"); lo,hi=1212,1363; Q=E[E.t.between(lo,hi)]; print("common targets",Q.t.nunique())
w=Q.pivot_table(index="model",columns=["s","h"],values="ae").round(1); print(w.to_string()); w.to_csv(f"{O}/common_targets_main.csv")
if os.path.exists(f"{O}/predictions_bt2.csv.gz"):
    B=ens("bt2"); z=B[B.y==0]; print("zero targets",z.groupby(["s","h"]).t.nunique().to_dict()); print(z.pivot_table(index="model",columns=["s","h"],values="ae").round(0).to_string())
    nz=B[B.y>0]; print("bt2 MAE without zero days"); print(nz.pivot_table(index="model",columns=["s","h"],values="ae").round(1).to_string())
for f in sorted(glob.glob("work/units/*_tune_*.json")):
    pass
for b in("main","bt2"):
    for c in("GL","IC","MM","KD"):
        t=[json.load(open(f)) for f in glob.glob(f"work/units/{b}_tune_{c}_*.json")]
        if t: m=min(t,key=lambda q:q["val_loss"]); print(b,c,len(t),m)
