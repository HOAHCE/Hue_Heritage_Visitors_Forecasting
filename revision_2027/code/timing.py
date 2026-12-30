# Wall-clock cost on one CPU thread, 181 origins, 30-day path (or h=1,7,30 models for direct RF). Site: Imperial City; global TFT covers three sites.
import sys,time,json,glob,platform,os,warnings; warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
sys.argv=["x","work/units","none"]; sys.path.insert(0,".")
import rf_run as rr
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.exponential_smoothing.ets import ETSModel
R=[]; d=rr.G["IC"]; y=np.log1p(d.visitors.values.astype(float)); ot=np.arange(1183,1364); EX=d[["holiday","is_weekend","days_to_holiday","weekday","month"]].values.astype(float)
def add(n,fit,inf,calls): R.append(dict(model=n,fit_s=fit,infer_total_s=inf,per_origin_ms=1000*inf/181,forecast_calls=calls)); print(R[-1],flush=True)
def med(f,k=3):
    t=[]
    for _ in range(k): a=time.perf_counter(); r=f(); t.append(time.perf_counter()-a)
    return np.median(t),r
o,x,Y=rr.XY(d,1,1393); tv=o<=1182
ft,m=med(lambda: rr.mk(42,**rr.P0).fit(x[tv],Y[tv]))
def loop(n):
    for t in ot[:n]: rr.recursive(m,d,np.array([t]))
t,_=med(lambda:loop(20),1); add("RF recursive, one row per call",ft,t*181/20,181*30)
t,_=med(lambda:rr.recursive(m,d,ot)); add("RF recursive, batched by step",ft,t,30)
F=P=0
for h in (1,7,30):
    o,x,Y=rr.XY(d,h,1393); tv=o+h-1<=1182; te=(o>=1183)&(o<=1363); f,mm=med(lambda: rr.mk(42,**rr.P0).fit(x[tv],Y[tv])); p,_=med(lambda:mm.predict(x[te])); F+=f; P+=p
add("RF direct, three horizons",F,P,3)
from statsmodels.tsa.holtwinters import ExponentialSmoothing
hw=lambda n: ExponentialSmoothing(y[:n],trend="add",seasonal="add",seasonal_periods=7).fit()
ff,_=med(lambda:hw(1183)); a=time.perf_counter(); [hw(t).forecast(30) for t in ot]; add("ETS, refitted at each origin",ff,time.perf_counter()-a,181)
SX=lambda n,ex,**kw: SARIMAX(y[:n],exog=EX[:n] if ex else None,order=(2,1,1),enforce_stationarity=False,enforce_invertibility=False,**kw)
ff,e=med(lambda: SX(1183,0,seasonal_order=(1,0,1,7)).fit(disp=False),1); a=time.perf_counter(); [e.apply(y[:t]).forecast(30) for t in ot]; add("SARIMAX, fixed parameters",ff,time.perf_counter()-a,181)
ff,e=med(lambda: SX(1183,1).fit(disp=False),1); a=time.perf_counter(); [SX(t,1).fit(disp=False).forecast(30,exog=EX[t:t+30]) for t in ot[::9]]; add("ARIMAX, refitted at each origin",ff,(time.perf_counter()-a)*181/len(ot[::9]),181)
import tft_run as tr
for c,n in (("IC","TFT local"),("GL","TFT global (three sites)")):
    p=min((json.load(open(f)) for f in glob.glob(f"work/units/main_tune_{c}_*.json")),key=lambda q:q["val_loss"])["params"]; ep=int(pd.read_csv(f"work/units/main_seed_{c}_42.csv").epoch.iloc[0])
    df,tro,full,va,aa,v=tr.prep("main",c); a=time.perf_counter(); net,_,_=tr.fit(full,None,ep,42,p,"t"); b=time.perf_counter(); tr.pred(net,full,df,v+1,"t",42); add(f"{n}, {ep} epochs",b-a,time.perf_counter()-b,1)
pd.DataFrame(R).to_csv("work/res/timing.csv",index=False)
cpu=[l.split(":")[1].strip() for l in open("/proc/cpuinfo") if "model name" in l]; print(cpu[:1],len(cpu),platform.python_version())
