import numpy as np, pandas as pd, glob, sys, json, os
from arch.bootstrap import MCS
from scipy import stats
blk=sys.argv[1]; OLD=sys.argv[2]; OUT=sys.argv[3]; os.makedirs(OUT,exist_ok=True)
CUTS={"main":(974,1182,1363),"bt2":(766,974,1153)}; a,v,last=CUTS[blk]; L=np.log1p
SITE={"IC":"Imperial City","MM":"Minh Mang Tomb","KD":"Khai Dinh Tomb"}; S=list(SITE)
D=pd.read_pickle("work/data.pkl")
T=pd.concat([pd.read_csv(f) for f in glob.glob(f"work/units/{blk}_seed_*.csv")]); T["kind"]=np.where(T.cfg=="GL","global","local")
print("seeds per config",T.groupby("cfg").seed.nunique().to_dict())
t=T[T.tag.isin(["refit","trainonly"])&T.origin.between(v+1,last)].copy(); t["model"]="TFT_"+t.kind+np.where(t.tag=="refit","","_trainonly"); t["pred"]=t["q0.5"]
P=[pd.read_csv(f"work/rf_{blk}.csv"),t[["model","s","h","seed","origin","y","pred"]]]
if blk=="main":
    o=pd.read_csv(OLD); o["s"]=o.destination.map({"Đại Nội":"IC","Lăng vua Minh Mạng":"MM","Lăng vua Khải Định":"KD"}); o=o.rename(columns={"horizon":"h","y_true":"y","y_pred":"pred"})
    o=o[o.model.isin(["ETS","SARIMAX","ARIMAX","LSTM","DLM"])&(o.origin<=last)]; P.append(o[["model","s","h","seed","origin","y","pred"]])
P=pd.concat(P); P=P[P.origin.between(v+1,last)]
assert P.groupby(["model","s","h","seed"]).origin.nunique().eq(last-v).all(), "origins differ"
P.to_csv(f"{OUT}/predictions_{blk}.csv.gz",index=False)
P["ae"]=(P.pred-P.y).abs(); P["se"]=(P.pred-P.y)**2; P["ape"]=P.ae/P.y.where(P.y>0)
g=P.groupby(["model","s","h","seed"]).agg(MAE=("ae","mean"),MSE=("se","mean"),MAPE=("ape","mean")).reset_index(); g["RMSE"]=g.MSE**.5; g["MAPE"]*=100
A=g.groupby(["model","s","h"]).agg(MAE_mean=("MAE","mean"),MAE_sd=("MAE","std"),RMSE_mean=("RMSE","mean"),MAPE_mean=("MAPE","mean"),runs=("seed","nunique")).reset_index()
E=P.groupby(["model","s","h","origin"]).agg(y=("y","first"),pred=("pred","mean")).reset_index(); E["ae"]=(E.pred-E.y).abs(); E["se"]=(E.pred-E.y)**2; E["target"]=E.origin+E.h-1
E=E.merge(D[["s","time_idx","holiday"]].rename(columns={"time_idx":"target"}),on=["s","target"])
sc={}
for s in S: x=D[(D.s==s)&(D.time_idx<=v)].sort_values("time_idx").visitors.values.astype(float); sc[s]=np.abs(x[7:]-x[:-7]).mean()
rows=[]
for (m,s,h),d in E.groupby(["model","s","h"]):
    pk=d.y>=d.y.quantile(.9); e=d.y-d.pred
    r=dict(model=m,s=s,h=h,N=len(d),N_pos=int((d.y>0).sum()),MAE_ens=d.ae.mean(),RMSE_ens=d.se.mean()**.5,MASE_ens=d.ae.mean()/sc[s],bias_pct=100*(d.pred-d.y).mean()/d.y.mean(),MAE_peak=d.ae[pk].mean(),n_peak=int(pk.sum()),MAE_holiday=d.ae[d.holiday==1].mean(),n_holiday=int((d.holiday==1).sum()))
    for k in (1,2,4): r[f"cost_{k}to1"]=(np.where(e>0,k*e,-e)).mean()
    rows.append(r)
M=A.merge(pd.DataFrame(rows),on=["model","s","h"]); M.to_csv(f"{OUT}/metrics_{blk}.csv",index=False)
def dm(d,h):
    n=len(d);e=d-d.mean();B=max(h-1,int(4*(n/100)**(2/9)));w=(e@e)/n+2*sum((1-k/(B+1))*(e[k:]@e[:-k])/n for k in range(1,B+1));q=d.mean()/np.sqrt(w/n);return q,2*stats.t.sf(abs(q),n-1)
pairs=[("RF_recursive","TFT_local"),("RF_recursive","TFT_global"),("RF_direct","TFT_local"),("RF_direct","TFT_global"),("RF_direct_tuned","TFT_global"),("RF_direct_tuned","TFT_local"),("RF_direct","RF_recursive"),("TFT_global","TFT_local"),("RF_pooled","TFT_global")]
rng=np.random.default_rng(0); dr=[]
for h in (1,7,30):
    W={l:{s:E[(E.h==h)&(E.s==s)].pivot(index="origin",columns="model",values=l) for s in S} for l in ("ae","se")}
    n=last-v;b=max(h,14); ix=((rng.integers(0,n,(5000,int(np.ceil(n/b))))[:,:,None]+np.arange(b))%n).reshape(5000,-1)[:,:n]
    for x,y in pairs:
        if h==1 and "RF_recursive" in (x,y): continue  # identical to RF_direct at h=1
        for s in S:
            d=(W["ae"][s][x]-W["ae"][s][y]).values; q=(W["se"][s][x]-W["se"][s][y]).values; lo,hi=np.percentile(d[ix].mean(1),[2.5,97.5]); ta,pa=dm(d,h); ts,ps=dm(q,h)
            dr.append(dict(h=h,s=s,A=x,B=y,dMAE=d.mean(),ci_lo=lo,ci_hi=hi,DM_abs=ta,p_abs=pa,DM_sq=ts,p_sq=ps))
dr=pd.DataFrame(dr)
def holm(p): o=np.argsort(p); r=np.empty(len(p)); r[o]=np.minimum(1,np.maximum.accumulate(p[o]*(len(p)-np.arange(len(p))))); return r
dr["p_abs_holm"]=holm(dr.p_abs.values); dr["p_sq_holm"]=holm(dr.p_sq.values); dr.to_csv(f"{OUT}/pairwise_{blk}.csv",index=False)
skip=[m for m in E.model.unique() if "dropzeros" in m or "trainonly" in m]; mc=[]
for h in (1,7,30):
    for s in S:
        w=E[(E.h==h)&(E.s==s)&~E.model.isin(skip)].pivot(index="origin",columns="model",values="ae")
        full=w; keep=[k for i,k in enumerate(w.columns) if not any(np.allclose(w[k],w[j]) for j in w.columns[:i])]; twin={k:next(j for j in keep if np.allclose(w[k],w[j])) for k in w.columns}; w=w[keep]
        m=MCS(w,size=.1,reps=1000,block_size=max(h,10),method="R",seed=42); m.compute()
        pv={(i if isinstance(i,str) else w.columns[i]):float(r.iloc[0]) for i,r in m.pvalues.iterrows()}
        for k in full.columns: mc.append(dict(h=h,s=s,model=k,p=pv[twin[k]]))
mc=pd.DataFrame(mc); mc["in_MCS90"]=mc.p>.1; mc.to_csv(f"{OUT}/mcs_{blk}.csv",index=False)
# intervals
qc=[f"q{q}" for q in (0.02,0.1,0.25,0.5,0.75,0.9,0.98)]; ca=[]
Z=T.groupby(["kind","tag","s","h","origin"])[qc+["y"]].mean().reset_index()
def sco(y,l,u,al): return dict(cov=100*((y>=l)&(y<=u)).mean(),width=(u-l).mean(),IS=((u-l)+2/al*np.clip(l-y,0,None)+2/al*np.clip(y-u,0,None)).mean())
for k in ("local","global"):
    for s in S:
        for h in (1,7,30):
            c=Z[(Z.kind==k)&(Z.tag=="VAL")&(Z.s==s)&(Z.h==h)&(Z.origin+h-1<=v)]
            for lo,hi,al in (("q0.1","q0.9",.2),("q0.02","q0.98",.04)):
                r=np.maximum(L(c[lo])-L(c.y),L(c.y)-L(c[hi])); n=len(r); qh=np.sort(r)[min(n,int(np.ceil((1-al)*(n+1))))-1]
                rx=r[c.y.values>0] if not hasattr(r,"loc") else r[(c.y>0).values]; nx=len(rx); qx=np.sort(rx)[min(nx,int(np.ceil((1-al)*(nx+1))))-1]
                for tag in ("refit","trainonly"):
                    d=Z[(Z.kind==k)&(Z.tag==tag)&(Z.s==s)&(Z.h==h)&Z.origin.between(v+1,last)]
                    for nm,q in (("raw",0),("cqr",qh),("cqr_open",qx)): ca.append(dict(kind=k,tag=tag,s=s,h=h,nominal=round(100*(1-al)),method=nm,n_cal=n,**sco(d.y,np.expm1(L(d[lo])-q).clip(lower=0),np.expm1(L(d[hi])+q),al)))
ca=pd.DataFrame(ca); ca.to_csv(f"{OUT}/intervals_{blk}.csv",index=False)
if "cross" in T: print("crossing share",T[T.tag=="refit"].groupby("kind").cross.mean().round(4).to_dict())
pd.set_option("display.width",220)
print(M.pivot(index="model",columns=["s","h"],values="MAE_ens")[S].round(1).to_string()); print(M.pivot(index="model",columns=["s","h"],values="MAE_mean")[S].round(1).to_string())
print(mc[mc.in_MCS90].groupby(["h","s"]).model.apply(list).to_string())
print(dr.round(3).to_string()); print(ca[ca.tag=="refit"].pivot(index=["kind","s","h"],columns=["nominal","method"],values=["cov","IS"]).round(1).to_string())
