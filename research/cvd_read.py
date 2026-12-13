"""Read-only, public Binance USD-M archives. Output only public market candles."""
import csv,datetime as dt,io,json,zipfile,urllib.request,concurrent.futures,hashlib,time
trades=sorted([x for x in json.load(open('blofin_live_state.json'))['trade_history'] if x['closed_ms']<=1797173048770],key=lambda x:x['closed_ms'])[-100:]
M=60000
def fetch(url):
    with urllib.request.urlopen(url,timeout=15) as response:
        return response.read(2000000)
def sample(item):
    idx,x=item
    sym=x['inst'].replace('-','')
    end=int(x['signal_close_ms'])
    keys=range(end-65*M,end+2*M,M)
    data={}
    failures=[]
    for date in sorted({dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).date().isoformat() for t in keys}):
        url=f'https://data.binance.vision/data/futures/um/daily/klines/{sym}/1m/{sym}-1m-{date}.zip'
        try:
            raw=fetch(url)
            if hashlib.sha256(raw).hexdigest()!=fetch(url+'.CHECKSUM').decode().split()[0]:raise ValueError('checksum')
            z=zipfile.ZipFile(io.BytesIO(raw))
            for row in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
                if row[0].isdigit() and int(row[0]) in keys:
                    data[int(row[0])]=[float(row[k]) for k in (1,2,3,4,5,9)]
        except Exception as e: failures.append(str(e)[:90])
    if len(data)<len(keys):
        try:
            url=f'https://fapi.binance.com/fapi/v1/klines?symbol={sym}&interval=1m&startTime={keys.start}&endTime={keys.stop-1}&limit=67'
            rows=json.loads(fetch(url))
            for row in rows:
                if int(row[0]) in keys:data[int(row[0])]=[float(row[k]) for k in (1,2,3,4,5,9)]
        except Exception as e: failures.append(str(e)[:90])
    if len(data)!=len(keys):return [idx,None,failures]
    return [idx,[data[t] for t in keys],failures]
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        results=list(pool.map(sample,enumerate(trades)))
    print('Coverage',sum(x[1] is not None for x in results),len(trades))
    json.dump(results,open('public_bars.json','w'))
    for idx,bars,errors in results:
        if not bars:
            print('MISSING',idx,errors)
            continue
        # Compare the high of the five-minute signal to the highest previous
        # five-minute high over 1 hour. Use CVD at the close of each bar.
        high=[max(b[1] for b in bars[i:i+5]) for i in range(0,65,5)]
        delta=[2*b[5]-b[4] for b in bars]
        flags=[]
        for lookback in [12,6,3]:
            k=max(range(12-lookback,12),key=high.__getitem__)
            flags.append(int(high[12]>high[k] and sum(delta[(k+1)*5:65])<=0))
        print('AUDIT',idx,*flags,int(max(delta[65:67])<0),int(max(delta[63:65])<0),bars[64][3])
