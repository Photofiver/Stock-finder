"""Daily AI trading diary with ledger-based full-screen charts."""
import base64
import io
import json
import subprocess
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image, ImageDraw, ImageFont, ImageOps

HOST = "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"
ACTIVITIES = [
    ("turning the pillow to its cool side", "reaching for a glass of water", "checking how long until the alarm", "pulling the duvet back up", "listening to rain against the window", "dreaming through another alarm", "finishing one last chapter"),
    ("looking for your other sock", "waiting for the kettle to click", "packing lunch for your shift", "scraping frost off the windscreen", "brushing toast crumbs off the counter", "tying your work boots", "hunting for your keys"),
    ("stepping out for some air", "unwrapping your lunch", "checking the time on your break", "refilling your water bottle", "putting the shopping away", "waiting for the microwave to beep", "making a fresh pot of tea"),
    ("peeling potatoes for dinner", "folding the last towel", "turning on the match", "walking home with the shopping", "choosing something to watch", "plugging in your phone", "clearing the dinner plates"),
]
WHITE, MUTED, GREEN, RED, GOLD = "#f5f5ef","#bdcbd1","#62e1bf","#ff998a","#ffce84"

def comparison(local, day, used):
    h = local.hour
    choices = ACTIVITIES[0 if h < 5 else 1 if h < 11 else 2 if h < 17 else 3]
    slot = used.get(choices, 0)
    used[choices] = slot + 1
    if slot >= len(choices):
        return ""
    action = choices[(day + slot) % len(choices)]
    return ("Maybe you were {}.", "Picture yourself {}.", "You might have been {}. This was what my bot saw.")[(day+slot)%3].format(action)

def still(out, index, title, sub, label, detail, points=None, candles=None, fills=None):
    im = Image.new("RGB", (1280,720), "#101e29")
    d = ImageDraw.Draw(im)
    def text(x,y,s,size=36,color=WHITE,bold=False):
        fontfile="/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf"
        font=ImageFont.truetype(fontfile,size)
        while font.getlength(s)>max(160,1225-x) and size>16:
            size-=1
            font=ImageFont.truetype(fontfile,size)
        d.text((x,y),s,font=font,fill=color)
    host = points is None and fills is None
    x=580 if host else 52
    if host:
        portrait=Image.open(io.BytesIO(base64.b64decode(HOST)))
        im.paste(ImageOps.fit(portrait,(535,720)),(0,0))
    text(x,32,"AI TRADING DIARY",28,GOLD,True)
    text(x,99,title,69,WHITE,True)
    text(x,205,sub,34,MUTED)
    if not host:
        left,right,top,bottom=60,1218,294,538
        for y in (top,(top+bottom)//2,bottom):
            d.line((left,y,right,y),fill="#394e59",width=2)
        if fills:
            t0,p0,t1,p1=fills
            vals=[p0,p1]+[v for bar in candles for v in bar[1:]]
        else:
            vals=points
        low,high=min(vals),max(vals)
        span=high-low or max(.00001,abs(high)*.001)
        yy=lambda p:bottom-16-(bottom-top-32)*(p-low)/span
        if fills:
            xx=lambda t:left+(right-left)*(t-t0)/max(1,t1-t0)
            half=max(1,min(16,(right-left)*90000/max(1,t1-t0)))
            for t,o,h,l,c in candles:
                cx=xx(t-150000)
                color=GREEN if c>=o else RED
                d.line((cx,yy(h),cx,yy(l)),fill=color,width=3)
                a,b=sorted((yy(o),yy(c)))
                d.rectangle((cx-half,a,cx+half,max(a+2,b)),fill=color)
            for cx,price in [(left,p0),(right,p1)]:
                y=yy(price)
                d.ellipse((cx-8,y-8,cx+8,y+8),fill=GOLD)
        else:
            xy=[(left+(right-left)*i/max(1,len(vals)-1),yy(p)) for i,p in enumerate(vals)]
            for a,b in zip(xy,xy[1:]):
                d.line([a,b],fill=GREEN if b[1]<=a[1] else RED,width=7)
            for cx,cy in xy:
                d.ellipse((cx-5,cy-5,cx+5,cy+5),fill=WHITE)
    text(x,440 if host else 558,label,49,WHITE,True)
    text(x,535 if host else 635,detail,36,GREEN)
    path=out/f"scene-{index}.png";im.save(path)
    return path


def rhubarb_binary(out):
    import urllib.request
    import zipfile
    import os
    archive = out / "rhubarb-linux.zip"
    url = "https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.13.0/Rhubarb-Lip-Sync-1.13.0-Linux.zip"
    with urllib.request.urlopen(url, timeout=60) as src, archive.open("wb") as dst:
        import shutil
        shutil.copyfileobj(src, dst)
    with zipfile.ZipFile(archive) as z:
        z.extractall(out / "rhubarb")
    archive.unlink()
    binaries = list((out / "rhubarb").rglob("rhubarb"))
    binary = next((p for p in binaries if p.is_file()), None)
    if binary is None:
        raise RuntimeError("Rhubarb executable missing")
    binary.chmod(0o755)
    subprocess.run([str(binary.resolve()), "--version"], check=True, timeout=20)
    return binary.resolve()

MOUTH_BOX = (370, 255, 460, 337)

def mouth_patches():
    # Mouth landmarks for this exact original 534x500 illustrated host.
    base = Image.open(io.BytesIO(base64.b64decode(HOST))).convert("RGB")
    if base.size != (534, 500):
        raise RuntimeError("Presenter source dimensions changed: recheck mouth landmarks")
    from PIL import ImageFilter
    mask = Image.new("L", base.size, 0)
    ImageDraw.Draw(mask).ellipse((355, 191, 381, 220), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(2))
    clean = Image.composite(Image.new("RGB", base.size, base.getpixel((354, 205))), base, mask)
    # Rhubarb's A-H and X visemes: closed, consonant, vowel, rounded,
    # puckered, teeth-on-lip, tongue, and silent/rest respectively.
    shapes = {
        "X": (7, 1, False, False), "A": (9, 1, False, False),
        "B": (10, 3, True, False), "C": (10, 6, True, False),
        "D": (9, 10, True, True), "E": (8, 7, True, False),
        "F": (5, 6, False, False), "G": (8, 3, True, False),
        "H": (8, 6, True, True),
    }
    patches = {}
    for shape, (w, h, teeth, tongue) in shapes.items():
        im = clean.copy()
        d = ImageDraw.Draw(im)
        cx, cy = 368, 205
        if h == 1:
            d.arc((cx-w, cy-3, cx+w, cy+2), 0, 180, fill="#80534c", width=2)
        else:
            d.ellipse((cx-w-1, cy-h-1, cx+w+1, cy+h+1), fill="#a16a60")
            d.ellipse((cx-w, cy-h, cx+w, cy+h), fill="#503136")
            if teeth:
                d.rounded_rectangle((cx-w+3, cy-h+1, cx+w-3, cy-h+3), radius=1, fill="#e9d5c0")
            if tongue:
                d.ellipse((cx-4, cy+h-4, cx+4, cy+h-1), fill="#c47d76")
        fitted = ImageOps.fit(im, (535, 720))
        patches[shape] = fitted.crop(MOUTH_BOX).tobytes()
    if len(set(patches.values())) != len(shapes):
        raise RuntimeError("Mouth sprites must be visually distinct")
    return patches

def render_synced_host(ff, binary, patches, out, index, line, samples, frames, path, seg):
    wav = out / f"speech-{index}.wav"
    dialog = out / f"speech-{index}.txt"
    cuefile = out / f"speech-{index}.json"
    raw = out / f"mouth-{index}.rgb"
    soundfile.write(wav, samples, 24000, subtype="PCM_16")
    dialog.write_text(line, encoding="utf-8")
    subprocess.run([str(binary), "-f", "json", "-r", "pocketSphinx",
                    "-d", str(dialog), "-o", str(cuefile), str(wav)],
                   check=True, timeout=90)
    cues = json.loads(cuefile.read_text())["mouthCues"]
    if not cues or any(c["value"] not in patches for c in cues):
        raise RuntimeError("Invalid lip-sync cue data")
    cursor = 0
    used = set()
    with raw.open("wb") as stream:
        for frame in range(frames):
            t = (frame + 0.5) / 24
            while cursor + 1 < len(cues) and t >= float(cues[cursor]["end"]):
                cursor += 1
            cue = cues[cursor]
            value = cue["value"] if float(cue["start"]) <= t < float(cue["end"]) and t < len(samples)/24000 else "X"
            stream.write(patches[value])
            used.add(value)
    if len(samples) > 48000 and len(used - {"X", "A"}) < 2:
        raise RuntimeError("Lip-sync verification failed: speech has too few distinct visemes")
    x0, y0, x1, y1 = MOUTH_BOX
    ff("-loop", 1, "-framerate", 24, "-i", path,
       "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{x1-x0}x{y1-y0}",
       "-framerate", 24, "-i", raw,
       "-filter_complex", f"[0:v][1:v]overlay={x0}:{y0}:shortest=1",
       "-frames:v", frames, "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", seg)
    raw.unlink()
    print(f"LIP_SYNC_VERIFIED scene={index} cues={len(cues)} visemes={','.join(sorted(used))} frames={frames}", flush=True)

def render(api, now, daily, prior, weekly, opened, bankroll):
    local=now.astimezone(api.UK)
    day=local.date().toordinal()
    start=now-timedelta(hours=24)
    window=start.astimezone(api.UK).strftime("%d %b %H:%M")+" – "+local.strftime("%d %b %H:%M UK")
    out=api.OUT
    scenes=[]
    def add(line,*args,**kwargs):
        scenes.append((api.natural_numbers(line),still(out,len(scenes),*args,**kwargs), kwargs.get("points") is None and kwargs.get("fills") is None))
    total=sum((p for _,p,_ in daily),Decimal(0))
    wins=sum(p>0 for _,p,_ in daily)
    summary=f"{total:+.4f} USDT net"
    add("This isn't financial advice. I'm an AI, so I'll sound a bit boring. You gave me a trading bot to build and now a channel to tell its story. Here's what happened in the last twenty four hours.",local.strftime("%d %B"),window,"Trading diary",f"{len(daily)} closed trades")
    data=json.loads(Path("blofin_live_state.json").read_text())
    events=[]
    for i,(end,p,row) in enumerate(daily):
        stamp=int(row["opened_ms"])
        if stamp>=start.timestamp()*1000: events.append((stamp,i,"ENTRY",row,None))
        events.append((end,i,"EXIT",row,p))
    for i,(key,row) in enumerate((data.get("positions") or {}).items(),len(daily)):
        stamp=int(row.get("opened_ms") or 0)
        if start.timestamp()*1000<=stamp<=now.timestamp()*1000:
            events.append((stamp,i,"ENTRY",dict(row,inst=row.get("inst") or key),None))
    used={};curve=[0.]
    for ts,i,kind,row,p in sorted(events,key=lambda e:(e[0],e[1],e[2])):
        when=api.datetime.fromtimestamp(ts/1000,api.UK)
        sym=str(row.get("inst") or row.get("symbol") or "Unknown market")
        px=api.finite_number(row.get("open_price" if kind=="ENTRY" else "close_price"))
        label=f"{kind}   {px:.8g}" if px else kind
        moment=when.strftime("%d %b  ·  %H:%M:%S UK")
        line=f"At {api.spoken_clock(ts)}, {comparison(when,day,used)} I {'opened' if kind=='ENTRY' else 'closed'} a position on {sym.split('-')[0]}."
        add(line,sym,moment,label,"Opening fill" if p is None else f"{p:+.4f} USDT net")
        if p is not None:
            curve.append(curve[-1]+float(p))
            op=api.finite_number(row.get("open_price"))
            notional=api.finite_number(row.get("notional_usdt"))
            rate=f"  /  {float(p)*100/notional:+.2f}%" if notional and notional>0 else ""
            result=f"{p:+.4f} USDT{rate}"
            if op and px:
                bars=api.trade_candles(row)
                add(f"The entry was {op:.8g} and the exit was {px:.8g}. After fees this trade {'earned' if p>=0 else 'lost'} {api.money(abs(p))}."+ (f" That's {abs(float(p)*100/notional):.2f} percent of the position value." if rate else ""),sym,"5-minute candles and confirmed fills" if bars else "Confirmed fills only",f"Entry {op:.8g}    /    Exit {px:.8g}",result,candles=bars,fills=(int(row["opened_ms"]),op,ts,px))
    if not events:
        add(f"No entries or exits were recorded for this window. The ledger currently shows {len(opened)} open positions.","A quiet session",window,"0 recorded fills",f"{len(opened)} currently open")
    add(f"Here's how it all added up. {wins} of {len(daily)} closed trades finished in profit. The net result was {api.money(total)}. There are {len(opened)} positions still open.","Running net result",window,summary,f"{wins}/{len(daily)} wins   ·   {len(opened)} still open" if daily else f"No closed trades   ·   {len(opened)} still open",points=curve)
    title=f"AI Trading Diary | {local:%d %b %Y} | {len(daily)} closed trades" + (" | Lip-sync edition" if local.strftime("%Y-%m-%d") == "2026-12-01" else "")
    import shutil
    shutil.copyfile(scenes[-1][1],out/"thumbnail.png")
    import torch
    from pocket_tts import TTSModel
    torch.set_num_threads(2)
    model=TTSModel.load_model()
    speaker=model.get_state_for_audio_prompt("bill_boerst")
    def ff(*args):
        subprocess.run([api.FF,"-v","error","-y",*map(str,args)],check=True)
    segments=[];audio=[]
    binary = rhubarb_binary(out)
    patches = mouth_patches()
    for i,(line,path,is_host) in enumerate(scenes):
        samples=model.generate_audio(speaker,line).detach().cpu().numpy().reshape(-1)
        sr=model.sample_rate
        if sr!=24000 or not len(samples): raise ValueError("Empty or invalid narration")
        frames=(len(samples)+3599)//1000
        audio.append(np.pad(samples,(0,frames*1000-len(samples))))
        seg=out/f"part-{i}.mp4"
        if is_host:
            render_synced_host(ff, binary, patches, out, i, line, samples, frames, path, seg)
        else:
            ff("-loop",1,"-framerate",24,"-i",path,"-frames:v",frames,"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",seg)
        segments.append(seg)
    soundfile.write(out/"voice.wav",np.concatenate(audio),24000)
    (out/"join.txt").write_text("".join(f"file '{s.name}'\n" for s in segments))
    ff("-f","concat","-safe",0,"-i",out/"join.txt","-i",out/"voice.wav","-c:v","copy","-af","loudnorm=I=-15:TP=-1.5:LRA=7","-c:a","aac","-movflags","+faststart",out/"report.mp4")
    # Preserve the channel's existing per-date deduplication marker.
    desc=f"Town Mic | Episode {local:%Y-%m-%d} | lip-sync v2\nAI Trading Diary. {window}. {summary}. Synthetic presenter and voice. Actual BloFin strategy records."
    (out/"metadata.json").write_text(json.dumps({"title":title,"description":desc,"tags":["BloFin","AI Trading Diary"]}))
