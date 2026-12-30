import numpy as np, pandas as pd, sys, time
from sklearn.ensemble import RandomForestRegressor as RF
D=pd.read_pickle("work/data.pkl"); G={s:D[D.s==s].sort_values("time_idx").reset_index(drop=True) for s in ["IC","MM","KD"]}
LAG=[1,2,3,4,5,6,7,14,21,28]; CAL=["weekday","month","day","dayofyear","is_weekend","holiday","days_to_holiday"]
CUTS={"main":(974,1182,1392),"bt2":(766,974,1182)}; SEEDS=[42,7,123,2024,1,99,256,512,77,2025]
def XY(d,h,n):
    y=np.log1p(d.visitors.values[:n].astype(float)); o=np.arange(28,n-h+1)
    return o,np.column_stack([y[o-L] for L in LAG]+[d[c].values[o+h-1] for c in CAL]),y[o+h-1]
rng=np.random.default_rng(42)
T=[dict(max_depth=[None,6,10,14,20][rng.integers(5)],min_samples_leaf=int(rng.choice([1,2,5,10])),max_features=float(rng.choice([.33,.5,.75,1.]))) for _ in range(10)]
def mk(seed,n_jobs=1,**p): return RF(300,random_state=seed,n_jobs=n_jobs,**p)
P0=dict(max_depth=14)
def recursive(m,d,origins):
    y=np.log1p(d.visitors.values.astype(float)); buf=np.stack([y[o-28:o] for o in origins]); C=d[CAL].values; out=[]
    for k in range(30):
        x=np.column_stack([buf[:,-L] for L in LAG]+[C[origins+k]]); f=m.predict(x); out.append(f); buf=np.column_stack([buf,f])
    return np.array(out).T
if __name__=="__main__":
    blk=sys.argv[1]; a,v,e=CUTS[blk]; R=[]; tuned=[]
    ot=np.arange(v+1,e-28); 
    def add(tag,s,h,seed,o,f,Y): R.extend(zip([tag]*len(o),[s]*len(o),[h]*len(o),[seed]*len(o),o,np.expm1(Y),np.clip(np.expm1(f),0,None)))
    for h in (1,7,30):
        X={s:XY(d,h,e+1) for s,d in G.items()}
        best={}
        for s,(o,x,Y) in X.items():
            tr=o+h-1<=a; va=(o>a)&(o+h-1<=v); sc=[np.abs(mk(42,**p).fit(x[tr],Y[tr]).predict(x[va])-Y[va]).mean() for p in T]
            best[s]=T[int(np.argmin(sc))]; tuned.append((blk,s,h,best[s],min(sc)))
        for seed in SEEDS:
            for s,(o,x,Y) in X.items():
                tv=o+h-1<=v; te=(o>=ot[0])&(o<=ot[-1])
                for tag,p in (("RF_direct",P0),("RF_direct_tuned",best[s])): add(tag,s,h,seed,o[te],mk(seed,**p).fit(x[tv],Y[tv]).predict(x[te]),Y[te])
            ids={s:i for i,s in enumerate(X)}; tv={s:X[s][0]+h-1<=v for s in X}
            m=mk(seed,**P0).fit(np.vstack([np.c_[X[s][1][tv[s]],np.full(tv[s].sum(),ids[s])] for s in X]),np.concatenate([X[s][2][tv[s]] for s in X]))
            for s,(o,x,Y) in X.items(): te=(o>=ot[0])&(o<=ot[-1]); add("RF_pooled",s,h,seed,o[te],m.predict(np.c_[x[te],np.full(te.sum(),ids[s])]),Y[te])
        # sensitivity: drop the leading zero run of Nov 2022 from training
        for s,(o,x,Y) in X.items():
            z=int(np.argmax(G[s].visitors.values>0)); tv=(o+h-1<=v)&(o-28>=z); te=(o>=ot[0])&(o<=ot[-1])
            for seed in SEEDS[:3]: add("RF_direct_dropzeros",s,h,seed,o[te],mk(seed,**P0).fit(x[tv],Y[tv]).predict(x[te]),Y[te])
        print(blk,h,flush=True)
    for s,d in G.items():
        o,x,Y=XY(d,1,e+1); tv=o<=v; y=np.log1p(d.visitors.values.astype(float))
        for seed in SEEDS:
            F=recursive(mk(seed,**P0).fit(x[tv],Y[tv]),d,ot)
            for h in (1,7,30): add("RF_recursive",s,h,seed,ot,F[:,h-1],y[ot+h-1])
        for h in (1,7,30): add("Persistence",s,h,0,ot,y[ot-1],y[ot+h-1]); add("SeasonalNaive7",s,h,0,ot,y[ot+h-1-7*int(np.ceil(h/7))],y[ot+h-1])
    pd.DataFrame(R,columns=["model","s","h","seed","origin","y","pred"]).to_csv(f"work/rf_{blk}.csv",index=False); pd.DataFrame(tuned,columns=["block","s","h","params","val"]).to_csv(f"work/rf_tuned_{blk}.csv",index=False)
