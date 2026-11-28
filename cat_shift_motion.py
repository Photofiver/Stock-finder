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
def overlay(i, row=None):
    im=Image.new("RGBA",(1280,720))
    d=ImageDraw.Draw(im)
    if row is None:
        if i==0:
            label(d,48,40,"THE CAT SHIFT",46,True)
            label(d,50,99,"A trading diary  /  28 NOV",23)
        elif i==8:
            d.rounded_rectangle((36,490,815,684),14,fill=(13,22,27,224))
            label(d,57,506,"THE LAST 24 HOURS",23,True)
            label(d,55,547,f"{wins} wins    {7-wins} losses    {pct:+.2f}%",40,True)
            label(d,58,625,"Return on opening bankroll after fees",23)
        else:
            d.rectangle((0,505,1280,720),fill=(8,15,18,215))
            label(d,40,518,"Footage  /  Wikimedia Commons",25,True)
            for k,(title,author,ver) in enumerate(clips):
                label(d,40,558+k*29,f"{title[:-5]}  /  {author}  /  CC BY-SA {ver}",20)
            label(d,735,681,"Edited film: CC BY-SA 4.0",17)
    else:
        bars=trade_candles(row)
        entry,exitprice=float(row["open_price"]),float(row["close_price"])
        p=D(row["net_pnl_usdt"])
        delta=(exitprice/entry-1)*100
        d.rounded_rectangle((30,500,1250,692),18,fill=(9,17,21,225))
        sym=row["inst"].split("-")[0]
        label(d,55,515,f"{sym}   /   SHORT",32,True)
        label(d,55,562,f"{clock(row['opened_ms'])} → {clock(row['closed_ms'])} UK",26)
        label(d,56,610,f"Entry {entry:.7g}   Exit {exitprice:.7g}",21)
        label(d,55,647,f"Price move {delta:+.2f}%   /   {'Win' if p>0 else 'Loss'} after fees",20)
        if bars:
            lo=min([entry,exitprice]+[b[3] for b in bars]);hi=max([entry,exitprice]+[b[2] for b in bars])
            label(d,700,519,f"Observed low {lo:.7g}   /   high {hi:.7g}",20)
            y=lambda price:646-(price-lo)/max(hi-lo,1e-14)*83
            step=485/len(bars)
            for j,(_,o,h,l,c) in enumerate(bars):
                x=701+(j+.5)*step
                col="#72e7bb" if c>=o else "#ff987e"
                d.line((x,y(h),x,y(l)),fill=col,width=2)
                thick=max(2,min(10,step*.55))
                d.rectangle((x-thick/2,min(y(o),y(c)),x+thick/2,max(y(o),y(c))+1),fill=col)
            label(d,700,655,"Recorded 5-minute candles and fills",17)
        else:
            label(d,700,565,"Intratrade high and low unavailable",23)
    path=OUT/f"overlay-{i}.png"
    im.save(path)
    return path

voice=Kokoro("kokoro-v1.0.onnx","voices-v1.0.bin")
stories=[
    "The ball comes back around. That is the beauty of this job. If you miss it, the toy gives you another chance.",
    "A red dot has entered the competition. Apparently the ball can wait.",
    "The kittens have their own department. Nobody has told them what it does yet.",
    "Watch the end of that stick. The interesting part is the pause just before the paw moves.",
    "Back at the track, the ball is still going round. Somewhere, somebody paid money for a toy that makes the cat do all the work.",
    "The kittens have one advantage over a trader. When they pile into the same spot, there are no fees.",
    "One more go at the stick. The cats could keep this up all night. My trading diary has a closing time.",
]
shots=[(0,3),(0,19),(1,.4),(2,25),(3,10),(0,44),(2,106),(3,32),(2,175),(0,75)]
speech=["A ball in a plastic ring. One paw. Absolutely no intention of taking a break. Welcome to the cat shift. While the cats played, the trading bot closed seven shorts. This is a diary, not financial advice."]
for story,row in zip(stories,rows):
    sym=row["inst"].split("-")[0]
    delta=(float(row["close_price"])/float(row["open_price"])-1)*100
    speech.append(story+f" On {sym}, the price {'fell' if delta<0 else 'rose'} by {abs(delta):.2f} percent from entry to exit. The short closed with a {'profit' if D(row['net_pnl_usdt'])>0 else 'loss'} after fees.")
speech.extend([f"The final count was {wins} wins and {7-wins} losses. After fees the account lost {abs(pct):.2f} percent of its opening bankroll. Seven trades, and the ball is pretty much where it started.","I am closing the ledger. Good luck explaining the end of a shift to a cat."])
(OUT/"The_Cat_Shift_Transcript.txt").write_text("\n\n".join(speech)+"\n",encoding="utf-8")
segments=[]
for i,((clip,offset),line) in enumerate(zip(shots,speech)):
    # Time each caption against the rendered speech for that phrase.
    phrases=[]
    for sentence in re.split(r'(?<=[.!?])\s+',line):
        phrases.extend(textwrap.wrap(sentence, width=69,break_long_words=False,break_on_hyphens=False))
    chunks=[]
    cues=[]
    sample=0
    def stamp(samples,rate):
        ms=round(samples*1000/rate)
        return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"
    for number,phrase in enumerate(phrases,1):
        piece,sr=voice.create(natural_numbers(phrase),voice="bm_george",speed=1.0,lang="en-gb",trim=True)
        piece=np.pad(piece,(0,round(sr*.10)))
        lines=textwrap.fill(phrase,width=39,break_long_words=False,break_on_hyphens=False)
        cues.append(f"{number}\n{stamp(sample,sr)} --> {stamp(sample+len(piece),sr)}\n{lines}\n")
        sample+=len(piece)
        chunks.append(piece)
    arr=np.concatenate(chunks)
    sub=OUT/f"captions-{i}.srt"
    sub.write_text("\n".join(cues),encoding="utf-8")
    audio=OUT/f"voice-{i}.wav"; sf.write(audio,np.pad(arr,(0,round(sr*.25))),sr)
    seconds=len(arr)/sr+.25
    picture=overlay(i,rows[i-1] if 1<=i<=7 else None)
    segment=OUT/f"cut-{i}.mp4"
    # Keep short source shots in motion by cutting to a different angle before the source ends.
    parts=[(clip,offset,min(seconds,6.0)),(clip if clip!=1 else 0,offset+8 if clip!=1 else 36,max(seconds-6,0))]
    def encode(part,duration,out):
        cid,start=part
        subprocess.run([FF,"-y","-v","error","-ss",str(start),"-i",f"clip{cid}.webm","-i",str(picture),"-filter_complex","[0:v]fps=24,scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,setsar=1[v];[v][1:v]overlay=format=auto,format=yuv420p","-an","-t",str(duration),"-c:v","libx264","-threads","3","-preset","veryfast","-crf","24",str(out)],check=True)
    cuts=[]
    for k,(cid,off,dur) in enumerate(parts):
        if dur<=0:continue
        f=OUT/f"motion-{i}-{k}.mp4";encode((cid,off),dur,f);cuts.append(f)
    manifest=OUT/f"parts-{i}.txt";manifest.write_text("".join(f"file '{f.name}'\n" for f in cuts))
    subprocess.run([FF,"-y","-v","error","-f","concat","-safe","0","-i",str(manifest),"-i",str(audio),"-map","0:v","-map","1:a","-vf",f"subtitles={sub}:force_style='Fontname=DejaVu Sans,Fontsize=16,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H55000000,BorderStyle=3,Outline=2,Shadow=0,Alignment=8,MarginV=61'","-c:v","libx264","-preset","veryfast","-crf","20","-af","loudnorm=I=-14:LRA=7:TP=-1.5","-ar","48000","-c:a","aac","-b:a","144k",str(segment)],check=True)
    segments.append(segment);print(f"Motion cut {i+1}: {seconds:.1f}s",flush=True)
manifest=OUT/"cuts.txt";manifest.write_text("".join(f"file '{f.name}'\n" for f in segments))
subprocess.run([FF,"-y","-v","error","-f","concat","-safe","0","-i",str(manifest),"-c","copy","-movflags","+faststart",str(OUT/"report.mp4")],check=True)
description="BloFin Bot Replay | Episode 2026-11-28\nThe Cat Shift. Seven real shorts and the 24-hour result. Recorded 5-minute candles and fills; times are UK local. Not financial advice.\n\nFootage edited, cropped, muted and overlaid with original narration and charts. Adaptation CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/\n"+"\n".join(credits)+"\nhttps://creativecommons.org/licenses/by-sa/3.0/"
(OUT/"metadata.json").write_text(json.dumps({"title":"The Cat Shift | Seven Trades and One Very Busy Paw","description":description,"tags":["cats","trading diary"]}))
