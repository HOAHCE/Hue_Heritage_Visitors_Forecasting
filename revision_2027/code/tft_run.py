import warnings, sys, os, time, json, logging, glob
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, torch
import lightning.pytorch as pl
from lightning.pytorch.callbacks import EarlyStopping, ModelCheckpoint
from pytorch_forecasting import TimeSeriesDataSet, TemporalFusionTransformer
from pytorch_forecasting.data import GroupNormalizer
from pytorch_forecasting.metrics import QuantileLoss
logging.getLogger("lightning.pytorch").setLevel(logging.ERROR); torch.set_num_threads(1)
Q=[0.02,0.1,0.25,0.5,0.75,0.9,0.98]; H=30
KNOWN=["time_idx","day","month","year","weekday","dayofyear","weekofyear","is_weekend","holiday","days_to_holiday"]
OUT=sys.argv[1]; BLOCKS=sys.argv[2].split(",")
CUTS={"main":(974,1182,1392),"bt2":(766,974,1182)}
SEEDS=[42,7,123,2024,1,99,256,512,77,2025]
D=pd.read_pickle("work/data.pkl"); D["z"]=np.log1p(D.visitors.astype(float))
rng=np.random.default_rng(42)
TRIALS=[dict(learning_rate=float(10**rng.uniform(-3,-1)),hidden_size=int(rng.choice([16,32,64])),attention_head_size=int(rng.choice([1,2,4])),
  dropout=float(rng.uniform(.1,.3)),hidden_continuous_size=int(rng.choice([8,16,32]))) for _ in range(10)]
for t in TRIALS: t["hidden_continuous_size"]=min(t["hidden_continuous_size"],t["hidden_size"])
def ds(df,cut): return TimeSeriesDataSet(df[df.time_idx<=cut],time_idx="time_idx",target="z",group_ids=["s"],max_encoder_length=30,max_prediction_length=H,
  static_categoricals=["s"],time_varying_known_reals=KNOWN,time_varying_unknown_reals=["z"],target_normalizer=GroupNormalizer(groups=["s"]),
  add_relative_time_idx=True,add_target_scales=True,allow_missing_timesteps=True)
def fit(tr,va,epochs,seed,p,name):
    pl.seed_everything(seed,verbose=False)
    net=TemporalFusionTransformer.from_dataset(tr,loss=QuantileLoss(quantiles=Q),log_interval=0,optimizer="adam",**p); cbs=[]; ck=None
    if va:
        ck=ModelCheckpoint(monitor="val_loss",dirpath=f"work/ck/{name}_{os.getpid()}_{time.time()}"); cbs=[EarlyStopping("val_loss",patience=6),ck]
    t=pl.Trainer(max_epochs=epochs,accelerator="cpu",gradient_clip_val=0.1,enable_progress_bar=False,enable_model_summary=False,logger=False,enable_checkpointing=bool(ck),callbacks=cbs)
    t.fit(net,tr.to_dataloader(train=True,batch_size=128),va.to_dataloader(train=False,batch_size=256) if va else None)
    if not va: return net,epochs,None
    sd=torch.load(ck.best_model_path,weights_only=False); net.load_state_dict(sd["state_dict"]); os.remove(ck.best_model_path)
    return net,sd["epoch"]+1,float(ck.best_model_score)
def pred(net,tr,df,start,tag,seed):
    te=TimeSeriesDataSet.from_dataset(tr,df,predict=False,stop_randomization=True,min_prediction_idx=start)
    o=net.predict(te.to_dataloader(train=False,batch_size=256),mode="quantiles",return_index=True,trainer_kwargs=dict(accelerator="cpu",logger=False))
    raw=o.output.numpy(); qs=np.clip(np.sort(np.expm1(raw),-1),0,None); idx=o.index.reset_index(drop=True); y=df.set_index(["s","time_idx"]).visitors
    return [[tag,seed,r.s,r.time_idx,h,float(y[(r.s,r.time_idx+h-1)]),*qs[i,h-1],bool((np.diff(raw[i,h-1])<0).any())] for i,r in idx.iterrows() for h in (1,7,30)]
CFG={"IC":["IC"],"MM":["MM"],"KD":["KD"],"GL":["IC","MM","KD"]}
def claim(u):
    try: os.close(os.open(f"work/lock_{u}",os.O_CREAT|os.O_EXCL)); return True
    except FileExistsError: return False
def prep(b,c):
    a,v,e=CUTS[b]; df=D[D.s.isin(CFG[c])&(D.time_idx<=e)].reset_index(drop=True); tro=ds(df,a); full=ds(df,v)
    va=TimeSeriesDataSet.from_dataset(tro,df[df.time_idx<=v],stop_randomization=True,min_prediction_idx=a+1); return df,tro,full,va,a,v
def write(path,txt): open(path+".tmp","w").write(txt); os.replace(path+".tmp",path)
for b in BLOCKS:
    order=["GL","IC","MM","KD"]
    for k in range(10):
        for c in order:
            u=f"{b}_tune_{c}_{k}"; f=f"{OUT}/{u}.json"
            if os.path.exists(f) or not claim(u): continue
            df,tro,full,va,a,v=prep(b,c); t0=time.time()
            try: _,ep,sc=fit(tro,va,30,42,TRIALS[k],u)
            except Exception as ex: ep,sc=0,float("inf"); print(u,"FAILED",repr(ex)[:300],flush=True)
            write(f,json.dumps(dict(params=TRIALS[k],epoch=ep,val_loss=sc,sec=time.time()-t0))); print(u,ep,sc,round(time.time()-t0),flush=True)
    for s in SEEDS:
        for c in order:
            u=f"{b}_seed_{c}_{s}"; f=f"{OUT}/{u}.csv"
            if os.path.exists(f): continue
            while len(glob.glob(f"{OUT}/{b}_tune_{c}_*.json"))<10: time.sleep(5)
            if not claim(u): continue
            tr=[json.load(open(f"{OUT}/{b}_tune_{c}_{k}.json")) for k in range(10)]; p=min(tr,key=lambda x:x["val_loss"])["params"]
            df,tro,full,va,a,v=prep(b,c); t0=time.time(); net,ep,sc=fit(tro,va,30,s,p,u); t1=time.time()
            rows=pred(net,tro,df,v+1,"trainonly",s)+pred(net,tro,df[df.time_idx<=v].reset_index(drop=True),a+1,"VAL",s)
            t2=time.time(); net,_,_=fit(full,None,ep,s,p,u); t3=time.time(); r=pred(net,full,df,v+1,"refit",s); t4=time.time()
            x=pd.DataFrame(rows+r,columns=["tag","seed","s","origin","h","y",*[f"q{q}" for q in Q],"cross"]); x["cfg"]=c; x["epoch"]=ep; x["t_select"]=t1-t0; x["t_refit"]=t3-t2; x["t_pred"]=t4-t3
            write(f,x.to_csv(index=False)); print(u,"ep",ep,round(time.time()-t0),flush=True)
