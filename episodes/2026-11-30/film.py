"""Render the village diary short using the original scene artwork and the verified EUL trade."""
import json
import math
import os
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from PIL import Image, ImageDraw, ImageFont, ImageOps
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

OUT = Path("village_cut")
OUT.mkdir(exist_ok=True)
ff = imageio_ffmpeg.get_ffmpeg_exe()
voice = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
sheet = Image.open("episodes/2026-11-30/storyboard.jpg").convert("RGB")
records = Path("blofin_fast_scan_events/trade_reviews/2026-11-30.jsonl")
trade = next(t for t in map(json.loads, records.read_text().splitlines()) if t["history_id"] == "120366362")
assert trade["side"] == "SHORT" and trade["instrument"] == "EUL-USDT" and trade["result"] == "WIN"
narrator, gran, post = "bm_george", "bf_emma", "bf_isabella"
# Each change of speaker cuts to the relevant object or character.
beats = [
    (0, narrator, "This isn't financial advice. Somebody was in my henhouse. I could hear one boot. Step. Scrape. Step. Scrape."),
    (1, narrator, "Yesterday the mayor built this place without buying a single hen. Now there was an egg on the shelf. Still warm. Underneath it, half a heel print."),
    (2, narrator, "I lifted the lamp. Whoever it was had reached the gate. I pulled on my coat to follow. My phone lit up in the pocket."),
    (3, narrator, "Eleven minutes past midnight. My bot had just opened a short on Euler. I pencilled the time on the back of an envelope and went out in one slipper."),
    ("chart", narrator, "By quarter past, the trade was closed. About two point six percent after fees. My other slipper was still in the kitchen."),
    (4, gran, "You stood out in the rain for four minutes to find out whether a chicken wears shoes?"),
    (4, narrator, "Gran turned the egg over. There was a little blue cross on the shell. She put the frying pan back in the cupboard."),
    (5, gran, "That's Elsie's mark. She counts her deliveries in eggs. Get my hammer. And take a pair this time."),
    (6, narrator, "I found our postwoman sitting on the wall by the well, one stocking foot tucked under her coat. Half her heel had come off. The rest was hanging by a nail."),
    (6, post, "I left the egg where you'd see it. Nobody answers your door when that little telephone rings."),
    (7, narrator, "I held the heel flat. Gran passed me two nails across the kitchen table. Elsie tried the boot on. This time we heard two proper footsteps."),
    (8, narrator, "Elsie put another egg in the pan. One for the repair, she said. One for breakfast. Gran slid the larger egg onto my plate."),
    (8, gran, "Tomorrow, put a bell on the door. I'm not feeding you an egg every time the post comes."),
]
fonts = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
def font(size, bold=False):
    return ImageFont.truetype(fonts + ("-Bold" if bold else "") + ".ttf", size)
def still(scene):
    if scene == "chart":
        im = Image.new("RGB", (1280,720), "#17202a")
        chart = Image.open(trade["exit_chart"]).convert("RGB")
        chart.thumbnail((1192,530), Image.Resampling.LANCZOS)
        im.paste(chart, ((1280-chart.width)//2,72+(530-chart.height)//2))
        d = ImageDraw.Draw(im)
        d.text((48,22), "EUL / USDT    •    SHORT    /    30 NOVEMBER", font=font(24,True), fill="#efede7")
        info = f"00:11   {trade['entry_price']:.4f}     →     00:15   {trade['exit_price']:.4f}      |      +{trade['net_return_on_notional_pct']:.2f}% after fees"
        d.text((48,634), info, font=font(32), fill="#f4dfaa")
        return im
    row, col = divmod(scene, 3)
    w,h = sheet.size
    bounds=(round(col*w/3)+3,round(row*h/3)+3,round((col+1)*w/3)-3,round((row+1)*h/3)-3)
    return ImageOps.fit(sheet.crop(bounds), (1280,720), method=Image.Resampling.LANCZOS)
def run(*args):
    subprocess.run([ff,"-hide_banner","-loglevel","error","-y",*args], check=True)
segments=[]
speech=[]
for i,(scene,speaker,line) in enumerate(beats):
    audio, sr = voice.create(line, voice=speaker, speed=1, lang="en-gb", trim=True)
    assert sr == 24000 and len(audio) and np.isfinite(audio).all()
    frames=math.ceil((len(audio)+4800)/1000)
    speech.append(np.pad(audio,(0,frames*1000-len(audio))))
    img=OUT/f"{i}.png"
    still(scene).save(img)
    seg=OUT/f"{i}.mp4"
    scale="scale=1280:720" if scene=="chart" else f"scale=1920:1080,zoompan=z='1.025+0.045*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1280x720:fps=24"
    run("-loop","1","-framerate","24","-i",str(img),"-vf",scale,"-frames:v",str(frames),"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(seg))
    segments.append(seg)
sf.write(OUT/"voice.wav",np.concatenate(speech),24000)
(OUT/"list.txt").write_text("".join(f"file '{seg.name}'\n" for seg in segments))
movie=OUT/"episode.mp4"
run("-f","concat","-safe","0","-i",str(OUT/"list.txt"),"-i",str(OUT/"voice.wav"),"-map","0:v:0","-map","1:a:0","-af","loudnorm=I=-15:TP=-1.5:LRA=7","-c:a","aac","-b:a","192k","-c:v","copy","-movflags","+faststart",str(movie))
run("-i",str(movie),"-f","null","-")
print("Verified picture and sound:",sum(map(len,speech))/24000,"seconds",flush=True)
creds=Credentials(None,refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],token_uri="https://oauth2.googleapis.com/token",client_id=os.environ["YOUTUBE_CLIENT_ID"],client_secret=os.environ["YOUTUBE_CLIENT_SECRET"])
yt=build("youtube","v3",credentials=creds,cache_discovery=False)
channel,=yt.channels().list(part="contentDetails",mine=True).execute()["items"]
assert channel["id"]=="UCzcQGgJtUl7LWv0ktffMnFg"
title="One Boot in the Henhouse | The Village Trader"
recent=yt.playlistItems().list(part="snippet,contentDetails",playlistId=channel["contentDetails"]["relatedPlaylists"]["uploads"],maxResults=50).execute()["items"]
existing=next((v["contentDetails"]["videoId"] for v in recent if v["snippet"]["title"]==title),None)
if not existing:
    body={"snippet":{"title":title,"description":"A warm egg, one muddy footprint, and a missing heel. A fictional village diary set around the verified EUL short of 30 November 2026. AI-generated stills and character voices. Trading figures are historical.","categoryId":"22","defaultLanguage":"en"},"status":{"privacyStatus":"unlisted","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True}}
    req=yt.videos().insert(part="snippet,status",body=body,media_body=MediaFileUpload(str(movie),mimetype="video/mp4",resumable=True))
    response=None
    while response is None:
        _,response=req.next_chunk(num_retries=2)
    existing=response["id"]
print("Film link: https://youtu.be/"+existing,flush=True)
