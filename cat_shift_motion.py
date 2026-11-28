import re
import textwrap
import hashlib
import json
import math
import subprocess
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from kokoro_onnx import Kokoro
from youtube_daily_render import OUT, FF, UK, START, trade_candles, natural_numbers

clips = [
    ("Cat playing with a round track toy.webm", "Clément Bucco-Lechat", "3.0"),
    ("Cat playing with a laser pointer.webm", "Clément Bucco-Lechat", "3.0"),
    ("Cat and kittens.webm", "Catfan", "3.0"),
    ("2 year old cat playing with stick 1 2016-10-27.webm", "FASTILY", "4.0"),
]
credits = []
for index,(title, author, license_version) in enumerate(clips):
    name = title.replace(" ", "_")
    h = hashlib.md5(name.encode()).hexdigest()
    url = f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{quote(name)}"
    subprocess.run(["curl","-fsSL","--retry","3","--max-time","180",url,"-o",f"clip{index}.webm"],check=True)
    credits.append(f"{title} — {author}, CC BY-SA {license_version}. https://commons.wikimedia.org/wiki/File:{quote(name)}")

def state(name):
    return json.loads(Path(name).read_text())
end = int(Path("report_window_end.txt").read_text()) * 1000
rows = [r for r in state("blofin_live_state.json")["trade_history"] if end-86400000 <= int(r.get("closed_ms") or 0) <= end and r.get("signal_snapshot",{}).get("rsi89_short_entry") and str(r.get("side")).upper()=="SHORT"]
rows.sort(key=lambda r:int(r["opened_ms"]))
assert len(rows)==7 and len({r["history_id"] for r in rows})==7
old = state("starting_bankroll_state.json")
D=lambda x:Decimal(str(x))
bank=max(D(0),min(D(70),D(old["bankroll_start_usdt"])+D(old["realized_pnl_usdt"])-D(old["bankroll_pnl_baseline_usdt"])+D(old.get("bankroll_streak_bonus_usdt",0))))
net=sum(D(r["net_pnl_usdt"]) for r in rows)
pct=net*100/bank
wins=sum(D(r["net_pnl_usdt"])>0 for r in rows)
assert round(pct,2)==D("-0.66")
clock=lambda ms:datetime.fromtimestamp(int(ms)/1000,UK).strftime("%H:%M")
fontdir="/usr/share/fonts/truetype/dejavu/"
def font(size,bold=False):
    return ImageFont.truetype(fontdir+"DejaVuSans"+("-Bold" if bold else "")+".ttf",size)
def label(d,x,y,s,size,bold=False,color="#ffffff"):
    d.text((x,y),s,font=font(size,bold),fill=color,stroke_width=1,stroke_fill="#192128")

import io
import wave
from PIL import ImageOps

# Each source offset was chosen by looking at the footage. Each record is one sentence.
cat_beats=[
 (0,3,"One paw goes into the red wheel."),
 (0,19,"He leans over the rim for a closer look."),
 (1,1,"This cat has spotted something on the white door."),
 (2,25,"The little one peers over the edge of the wooden step."),
 (3,10,"A fluffy cat waits at the doorway with its tail up."),
 (0,44,"The tabby has worked his way around to the other side of the toy."),
 (3,32,"At the doorframe, the fluffy cat spins around."),
 (2,175,"A black kitten comes right up to the camera."),
 (0,75,"The tabby is still trying to crack that red wheel.")
]
def usd(v):
    return format(D(v).normalize(),'f')
beats=[]
def cat(index):
    clip,offset,line=cat_beats[index]
    beats.append(("cat",line,(clip,offset)))
cat(0)
for index,row in enumerate(rows):
    if index: cat(index)
    symbol=row["inst"].split("-")[0]
    entry,exitprice=D(row["open_price"]),D(row["close_price"])
    change=(exitprice/entry-1)*100
    move="fell" if change<0 else "rose"
    spoken_time=datetime.fromtimestamp(int(row["opened_ms"])/1000,UK).strftime("%H:%M")
    short= "won" if D(row["net_pnl_usdt"])>0 else "lost"
    beats.append(("entry",f"The {symbol} short opened at {spoken_time} UK time at {usd(entry)} USDT.",row))
    beats.append(("result",f"By the close the price had {move} {abs(change):.2f} percent, so this short {short} after fees.",row))
cat(7)
beats.append(("summary",f"Over twenty-four hours, {wins} winning trades and {7-wins} losing trades left the account down {abs(pct):.2f} percent after fees.",None))
cat(8)
voice=Kokoro("kokoro-v1.0.onnx","voices-v1.0.bin")
frame_rate=24
rate=24000
def footer(im,line):
    draw=ImageDraw.Draw(im)
    lines=textwrap.wrap(line,57)
    top=694-46*len(lines)
    for i,line in enumerate(lines):
        f=font(32,True)
        x=(1280-draw.textlength(line,font=f))/2
        y=top+i*46
        draw.rounded_rectangle((x-14,y-4,1280-x+14,y+39),radius=8,fill=(8,13,20,225))
        draw.text((x,y),line,font=f,fill="white",stroke_width=1,stroke_fill="#101820")
def graph_frame(mode,row,frame,total):
    im=Image.new("RGB",(1280,720),"#101a24");d=ImageDraw.Draw(im)
    k=min(1,(frame+1)/max(total*.76,1))
    if mode=="summary":
        label(d,62,53,"24 HOURS   /   28 NOV 2026",24,True,"#a8c3ca")
        label(d,59,110,"After the last close",54,True)
        ordered=sorted(rows,key=lambda r:int(r["closed_ms"]))
        values=[0.0]
        for r in ordered:values.append(values[-1]+float(D(r["net_pnl_usdt"])*100/bank))
        def coord(i):return (76+i*108,440-(values[i]-min(values))/max(max(values)-min(values),.0001)*190)
        n=round(k*7)
        if n: d.line([coord(i) for i in range(n+1)],fill="#6bdaca",width=5)
        for i in range(n+1):
            x,y=coord(i);d.ellipse((x-6,y-6,x+6,y+6),fill="#effaf8")
        label(d,858,260,f"{pct:+.2f}%",65,True,"#ffa386")
        label(d,862,350,f"{wins} wins   {7-wins} losses",25)
        label(d,74,490,"Cumulative net return after each closed trade",24)
    else:
        sym=row["inst"].split("-")[0];entry=float(row["open_price"]);ex=float(row["close_price"])
        bars=trade_candles(row);lo=min([entry,ex]+[b[3] for b in bars]);hi=max([entry,ex]+[b[2] for b in bars])
        label(d,62,39,sym+"   /   SHORT",46,True)
        label(d,65,112,("Entry  "+clock(row["opened_ms"]) if mode=="entry" else "Exit  "+clock(row["closed_ms"]))+" UK",30,True,"#a6d9d2")
        label(d,65,191,usd(row["open_price"] if mode=="entry" else row["close_price"])+" USDT",55,True)
        if mode=="entry":
            label(d,67,292,"Recorded entry fill",25)
            x=80+k*670
            d.line((80,395,x,395),fill="#69dbcc",width=4)
            d.ellipse((x-10,385,x+10,405),fill="#84f4d6")
            label(d,67,470,"UK local time   /   5-minute strategy",23)
        else:
            label(d,65,287,f"Price move {(ex/entry-1)*100:+.2f}%",30,True)
            label(d,66,342,f"Net {D(row['net_pnl_usdt']):+.4f} USDT after fees",24)
            if bars:
                y=lambda q:460-(q-lo)/max(hi-lo,1e-12)*238
                step=540/len(bars)
                for j,(_,o,h,l,c) in enumerate(bars[:max(1,math.ceil(k*len(bars)))]):
                    x=655+(j+.5)*step;col="#78e5bf" if c>=o else "#ff997e";w=min(11,max(2,step*.55))
                    d.line((x,y(h),x,y(l)),fill=col,width=2)
                    d.rectangle((x-w/2,min(y(o),y(c)),x+w/2,max(y(o),y(c))+1),fill=col)
                label(d,650,475,f"Observed low {lo:.7g}  /  high {hi:.7g}",22)
            else:
                label(d,653,247,"Intratrade range",26,True)
                label(d,654,303,"Full candle data unavailable",23)
    return im
segments=[]; texts=[]; proofs=[]; audio_parts=[]
for i,(mode,line,target) in enumerate(beats):
    text=natural_numbers(line.replace("USDT","U S D T"))
    if mode=="entry":
        from youtube_daily_render import spoken_clock
        text=natural_numbers(line.replace(clock(target["opened_ms"])+" UK time",spoken_clock(int(target["opened_ms"]))+" UK time").replace("USDT","U S D T"))
    arr,sr=voice.create(text,voice="bm_george",speed=1,lang="en-gb",trim=True)
    assert sr==rate
    samples=math.ceil((len(arr)+rate*.10)/(rate//frame_rate))*(rate//frame_rate)
    frames=samples//(rate//frame_rate)
    audio_parts.append(np.pad(arr,(0,samples-len(arr))))
    segment=OUT/f"sentence-{i:02}.mp4"
    caption=Image.new("RGBA",(1280,720));footer(caption,line)
    if i==0:label(ImageDraw.Draw(caption),38,35,"THE CAT SHIFT   /   NOT FINANCIAL ADVICE",22,True)
    if mode=="cat":
        clip,off=target
        cap=OUT/f"cap-{i}.png";caption.save(cap)
        subprocess.run([FF,"-y","-v","error","-ss",str(off),"-i",f"clip{clip}.webm","-i",str(cap),"-filter_complex","[0:v]fps=24,scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,setsar=1[v];[v][1:v]overlay,format=yuv420p","-an","-frames:v",str(frames),"-c:v","libx264","-preset","veryfast","-crf","22",str(segment)],check=True)
    else:
        cmd=[FF,"-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","24","-i","-","-an","-c:v","libx264","-threads","3","-preset","veryfast","-crf","22","-pix_fmt","yuv420p",str(segment)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for f in range(frames):
            im=graph_frame(mode,target,f,frames)
            im.paste(caption,(0,0),caption)
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError("Chart render failed")
    segments.append(segment);texts.append(line);proofs.append((i+1,mode,frames,line))
assert len(beats)==24 and len(audio_parts)==len(segments)
manifest=OUT/"cuts.txt";manifest.write_text("".join(f"file '{f.name}'\n" for f in segments))
sf.write(OUT/"voice.wav",np.concatenate(audio_parts),rate)
subprocess.run([FF,"-y","-v","error","-f","concat","-safe","0","-i",str(manifest),"-i",str(OUT/"voice.wav"),"-map","0:v","-map","1:a","-c:v","copy","-af","loudnorm=I=-14:LRA=7:TP=-1.5","-ar","48000","-c:a","aac","-movflags","+faststart",str(OUT/"report.mp4")],check=True)
(OUT/"The_Cat_Shift_Transcript.txt").write_text("\n\n".join(texts)+"\n\nFootage credits\n"+"\n".join(credits)+"\nAdaptation CC BY-SA 4.0.\n")
print("Sentence timeline:",json.dumps(proofs),flush=True)
description="BloFin Bot Replay | Episode 2026-11-28\nThe Cat Shift. Seven real shorts and the 24-hour result. Recorded 5-minute candles and fills; times are UK local. Not financial advice.\n\nFootage edited, cropped, muted and overlaid with original narration and charts. Adaptation CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/\n"+"\n".join(credits)+"\nhttps://creativecommons.org/licenses/by-sa/3.0/"
(OUT/"metadata.json").write_text(json.dumps({"title":"The Cat Shift | Seven Trades and One Very Busy Paw","description":description,"tags":["cats","trading diary"]}))
