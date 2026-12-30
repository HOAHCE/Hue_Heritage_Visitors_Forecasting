import sys,time,json,glob,platform,warnings; warnings.filterwarnings("ignore")
import pandas as pd
sys.argv=["x","work/units",""]; sys.path.insert(0,"."); R=[]
import builtins
def add(n,fit,inf,calls): R.append(dict(model=n,fit_s=fit,infer_total_s=inf,per_origin_ms=1000*inf/181,forecast_calls=calls)); print(R[-1],flush=True)
import tft_lib as tr
for c,n in (("IC","TFT local"),("GL","TFT global (three sites)")):
    p=min((json.load(open(f)) for f in glob.glob(f"work/units/main_tune_{c}_*.json")),key=lambda q:q["val_loss"])["params"]; ep=int(pd.read_csv(f"work/units/main_seed_{c}_42.csv").epoch.iloc[0])
    df,tro,full,va,aa,v=tr.prep("main",c); a=time.perf_counter(); net,_,_=tr.fit(full,None,ep,42,p,"t"); b=time.perf_counter(); tr.pred(net,full,df,v+1,"t",42); add(f"{n}, {ep} epochs",b-a,time.perf_counter()-b,1)
pd.DataFrame(R).to_csv("work/res/timing_cpu2.csv",index=False)
cpu=[l.split(":")[1].strip() for l in open("/proc/cpuinfo") if "model name" in l]; print(cpu[:1],len(cpu),platform.python_version())
