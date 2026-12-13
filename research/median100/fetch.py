import datetime as dt,urllib.request,urllib.parse,time,json,random,gzip,sys,concurrent.futures,threading
from pathlib import Path
F=300000
def ts(d):return int(dt.datetime.fromisoformat(d+'T00:00:00+00:00').timestamp()*1000)
start=ts('2026-09-02');end=ts('2026-12-13')
lock=threading.Lock();last=0
def get(path,**kw):
 global last
 for attempt in range(5):
  with lock:
   time.sleep(max(0,last+.27-time.monotonic()));last=time.monotonic()
  try:
   url='https://openapi.blofin.com/api/v1/market/'+path+'?'+urllib.parse.urlencode(kw)
   with urllib.request.urlopen(url,timeout=22) as r:o=json.load(r)
   if str(o['code'])=='0':return o['data']
   raise ValueError(str(o)[:90])
  except Exception as e:
   if attempt==4:raise
   print('retry',path,str(e)[:120],flush=True);time.sleep(2**attempt+random.random())
def fetch(sym):
 cursor=end;rows={}
 try:
  for j in range(26):
   raw=get('candles',instId=sym,bar='5m',after=cursor,limit=1440)
   if not raw:break
   for a in raw:
    t=int(a[0])
    if start<=t<end and t%F==0 and a[8]=='1':rows[t]=a[1:6]
   oldest=min(int(a[0]) for a in raw)
   if oldest>=cursor:raise ValueError('pagination stalled')
   cursor=oldest
   if cursor<=start:break
 except Exception as e: print('error',sym,str(e)[:100])
 if rows:
  with gzip.open('bars/'+sym+'.gz','wt',compresslevel=2) as f:json.dump(rows,f,separators=(',',':'))
 print(sym,len(rows),flush=True)
if __name__=='__main__':
 rows=get('instruments')
 syms=sorted(a['instId'] for a in rows if a.get('state')=='live' and a.get('instType')=='SWAP' and a.get('contractType')=='linear' and a.get('settleCurrency')=='USDT' and str(a.get('assetClass','')).lower()=='crypto' and a.get('apiPermission')=='full' and a['instId'].replace('-','').isalnum())
 print('eligible',len(syms),flush=True);assert len(syms)>=200
 Path('bars').mkdir(exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(fetch,syms[int(sys.argv[1])::6]))
