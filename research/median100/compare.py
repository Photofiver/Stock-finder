from fetch import *
import numpy as np,csv
paths=sorted(Path('bars').glob('*.gz')); names=[p.stem for p in paths]
N=(end-start)//F
data=np.full((5,len(names),N),np.nan)
for i,path in enumerate(paths):
 with gzip.open(path,'rt') as f:rows=json.load(f)
 k=(np.array(list(rows),dtype=np.int64)-start)//F
 data[:,i,k]=np.asarray(list(rows.values()),dtype=float).T
o,h,l,c,v=data
print('DATA',len(names),int(np.isfinite(c).sum()),flush=True)
ranks=np.full(c.shape,-np.inf)
ranks[:,288:]=c[:,288:]/c[:,:-288]
ranks[~np.isfinite(ranks)]=-np.inf
top=np.argpartition(ranks,-200,axis=0)[-200:]
returns=c/o-1
med=np.median(np.take_along_axis(returns,top,axis=0),axis=0)
med[np.isfinite(ranks).sum(axis=0)<200]=np.nan
def rsi(z):
 diff=np.diff(z)
 g=np.maximum(diff,0);loss=np.maximum(-diff,0)
 G=g[:14].mean();L=loss[:14].mean()
 for a,b in zip(g[14:],loss[14:]):G=(13*G+a)/14;L=(13*L+b)/14
 return 100-100/(1+G/L) if L>0 else 100.
# Detect potential signals with running Wilder then check the exact 200 bars.
gain=np.zeros(len(names));loss=gain.copy();streak=gain.copy();signals={}
for t in range(1,N-1):
 diff=c[:,t]-c[:,t-1];ok=np.isfinite(diff)
 gain=np.where(ok,(13*gain+np.maximum(diff,0))/14,0)
 loss=np.where(ok,(13*loss+np.maximum(-diff,0))/14,0)
 streak=np.where(ok,streak+1,0)
 if t<575 or not np.isfinite(med[t]):continue
 ids=top[:,t];possible=ids[(gain[ids]>=8*loss[ids])&(diff[ids]>0)&(streak[ids]>=199)]
 for i in possible:
  if rsi(c[i,t-199:t])<89<=rsi(c[i,t-199:t+1]):
   strength=v[i,t]/max(1.e-15,np.mean(v[i,t-20:t]))
   signals.setdefault(t+1,[]).append((-strength,-ranks[i,t],i))
print('SIGNALS',sum(map(len,signals.values())),flush=True)
out=csv.writer(open('results.csv','w'));out.writerow(['period','filter','pair','entry_ms','median_pct','reason','return_pct','pnl'])
def test(label,a,b,gate,cost,delay):
 opened={};cash=100.;peak=100.;dd=0;profit=[];reasons=collections.Counter();amb=0
 for t in range(a,b):
  for _,_,i in sorted(signals.get(t-delay,[])):
   if gate and med[t-delay-1]<=0:continue
   if i in opened or len(opened)>=4 or not np.isfinite(o[i,t]):continue
   free=cash-sum(q[2] for q in opened.values())
   if free<.1*cash:continue
   opened[i]=(t,o[i,t],min(cash/4,free))
  for i,(u,p,size) in list(opened.items()):
   if not np.isfinite(c[i,t]):reason='gap';ret=-7.1
   elif h[i,t]>=p*1.071:
    amb+=int(l[i,t]<=p*.975);reason='SL';ret=min(-7.1,100*(1-o[i,t]/p))
   elif l[i,t]<=p*.975:reason='TP';ret=2.5
   elif t==u+15 and np.isfinite(c[i,t-199:t+1]).all() and rsi(c[i,t-199:t+1])>=75.37:reason='RSI16';ret=100*(1-c[i,t]/p)
   elif t==b-1:reason='end';ret=100*(1-c[i,t]/p)
   else:continue
   pnl=size*(ret-cost)/100;cash+=pnl;profit.append(pnl);reasons[reason]+=1
   if cost==.32 and delay==0:out.writerow([label,gate,names[i],start+u*F,100*med[u-1],reason,ret-cost,pnl])
   del opened[i]
  mtm=cash+sum(size*(1-c[i,t]/p-cost/100) for i,(u,p,size) in opened.items())
  peak=max(mtm,peak);dd=max(dd,1-mtm/peak)
 print('RESULT',label,gate,cost,delay,len(profit),sum(q>0 for q in profit),round(cash-100,4),round(dd*100,2),dict(reasons),'amb',amb,flush=True)
import collections
for label,a,b in [('100days',576,N),('fresh52',576,(ts('2026-10-26')-start)//F),('rest48',(ts('2026-10-26')-start)//F,N)]:
 print('COVER',label,b-a,np.isfinite(med[a-1:b-1]).sum(),np.isfinite(ranks[:,a-1:b-1]).sum(axis=0).min())
 for cost,delay in [(.32,0),(.52,0),(.32,1)]:
  for gate in [0,1]:test(label,a,b,gate,cost,delay)
