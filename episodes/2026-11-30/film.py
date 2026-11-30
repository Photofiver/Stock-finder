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
reviews = Path("blofin_fast_scan_events/trade_reviews")
trades = sorted((trade for date in ("2026-11-29", "2026-11-30")
                 for line in (reviews / f"{date}.jsonl").read_text().splitlines()
                 if (trade := json.loads(line)) and
                 "2026-11-29T08:00" <= trade["closed_uk"] < "2026-11-30T08:00"),
                key=lambda trade: trade["closed_ms"])
assert [t["history_id"] for t in trades] == ["120344922","120331745","120366362","120366616","120376263"]
rsi = [89.43, 89.59, 94.94, 95.09, 93.11]
narrator, gran, post = "bm_george", "bf_emma", "bf_isabella"
beats = [
    (3, narrator, "This isn't financial advice. Gran put five buttons on my kitchen table. Four pale ones and a black one. Four winning trades and one losing trade. She covered the money column with her hand. Did you actually earn anything? I reached for my pencil. That was the first sensible thing I had done all morning."),
    ("sum", narrator, "These are the five positions that closed between eight yesterday morning and eight this morning, Belfast time. Each dot adds one closed trade after fees. Follow the line from left to right. The steepest step goes down. The last step goes up. Whether that last step was enough is the question on the table."),
    (4, gran, "Start where you actually had to make a decision. No telling me a price looked obvious after you'd already seen the rest of the page. Show me what your machine saw when it opened the first one."),
    ("0e", narrator, "Here's Melania on the entry chart. Sunday, one minute past one in the afternoon. The bot watches five minute candles and measures how strongly prices have been rising relative to their recent falls. Its entry rule looks for RSI reaching eighty nine from below. On this trade the saved reading was eighty nine point four three. Just over the line."),
    ("0e", narrator, "A short means the position benefits if the closing price comes in below the entry. The exchange recorded an opening price of zero point zero four eight six four. The trade was worth about eight dollars and eighty seven cents in USDT. That's the size of this particular position. The other money in the strategy didn't all go into this coin."),
    ("0x", narrator, "Look at the two marked prices now. The short opened a little before lunch was cleared away and closed at four minutes past eight that evening. Just over seven hours for a drop of about two point six percent. After trading costs, the bot kept just under twenty two cents. I put the first pale button beside the sugar bowl."),
    (7, gran, "Seven hours for one button. All right. What was it doing with the other hand while it waited? Because the next line in this book looks as though you wrote it before breakfast."),
    ("1e", narrator, "She was right. Rave was already open when Melania started. The Rave entry was six minutes past three on Sunday morning. Its saved RSI was eighty nine point five nine. Its opening price was zero point one one four nine. If I put the positions in closing order, Rave comes second. Put them in opening order and it comes first."),
    ("1x", narrator, "Rave finally closed at seven minutes past eleven on Sunday night. Roughly twenty hours after entry. The exit price was zero point one one one seven. A small difference when you read it aloud. On the position that difference produced about twenty four cents after fees. The first two closed trades together had earned just over forty five cents."),
    ("sum2", narrator, "Here's where those first two buttons sit on the running result. Two steps up, close in height, very different in time. One took seven hours and one took twenty. If I'd told Gran we made two quick trades because they closed three hours apart, she'd have taken the pencil off me."),
    (0, narrator, "After midnight the henhouse latch lifted. Step. Scrape. Step. Scrape. I took a lantern to the door. My phone lit up before I reached the gate, and this time the trade was moving faster than the person in the yard."),
    ("2e", narrator, "Euler, eleven minutes past midnight. This signal came in considerably higher than the first two. The recorded RSI was ninety four point nine four. The short opened at zero point seven six four nine. The position was about eleven and a half USDT. I set the phone beside the lantern and watched the entry marker."),
    ("2x", narrator, "At quarter past midnight the exchange recorded a close at zero point seven four four two. Just under four minutes. Gross profit was about thirty one cents. After fees the account kept almost thirty. Put that beside the two earlier winners and the running result was about seventy five cents in profit. That's exactly where the short version of my story went wrong."),
    (4, gran, "You told me what happened at quarter past. There's another line starting one minute later. Same spelling. Same coin. Did you copy it twice, or did your machine actually go back in?"),
    ("3e", narrator, "It went back in. A fresh position on Euler at sixteen minutes past midnight. The entry was zero point seven five four, above the price where the previous position had closed. RSI was ninety five point zero nine. A higher reading than on the winning trade. I laid the two entry records side by side so Gran could see the difference."),
    ("3e", narrator, "This time the position was worth eleven point six one USDT. The saved stop level was zero point eight zero seven six. On a short, that protective level sits above the opening price. The close itself is what the exchange actually gave us. The two numbers matter separately. On this trade there was a gap between them."),
    ("3x", narrator, "The closing fill was zero point eight one three nine at thirty two minutes past midnight. Price had moved almost eight percent against the position. The record confirms an external close. It doesn't identify the exact trigger, so I can't tell Gran which order closed it. I can show her what came out of the account. Just under ninety four cents, including fees."),
    ("sum4", narrator, "There goes the black button. Three winners on the left, a losing trade on the right, and the running result drops below zero. About nineteen cents down at this point. Gran pushed the three pale buttons together. That's what she had wanted to see. One bigger loss could swallow all three and still leave something owing."),
    (18, narrator, "By daylight I found half a boot heel by the well. Our postwoman was sitting on the wall in one stocking foot with my flour parcel on her lap. I lent her the lantern to see the loose nail. At four minutes to seven my phone lit up again."),
    ("4e", narrator, "Swarms. A new coin, a new position. RSI was ninety three point one one. The opening fill was roughly zero point zero zero eight one eight USDT. Those leading zeros can make this trade look tiny. The exposure was actually eleven point two nine USDT, close to the size of both Euler positions."),
    ("4x", narrator, "One minute and thirty nine seconds later it closed. The fill was zero point zero zero seven eight four eight. That works out to about four percent in the short's favour before fees. The candle archive for this position is incomplete, so the fill prices are the reliable landmarks here. The account gained forty four cents after fees."),
    ("sum", narrator, "Now uncover the last dot. Minus nineteen cents after the second Euler trade. Plus forty four on Swarms. The day finished a little over twenty five cents in profit. The unrounded total is on screen. Four wins in five closes gives an eighty percent win rate. A glance at those four pale buttons alone would never have told us how close that result was."),
    (22, post, "I've got two boots and only one broken heel. You'd give me a lovely score on the boots, but I still couldn't get the flour down the lane. Pass me the hammer."),
    ("sum", narrator, "I wrote one more thing in the margin. The fastest winner took less than two minutes. The slowest took twenty hours. The same coin gave us a win and the largest loss, within half an hour. Tomorrow I'll look at the next actual fills before I decide what sort of day we had. Gran has already hidden the buttons."),
]
extra_sheet = Image.open('episodes/2026-11-30/full-story.jpg').convert('RGB')
fonts = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
def font(size, bold=False):
    return ImageFont.truetype(fonts + ("-Bold" if bold else "") + ".ttf", size)
def still(scene):
    if isinstance(scene, str):
        im = Image.new("RGB", (1280,720), "#12202b")
        d = ImageDraw.Draw(im)
        if scene.startswith("sum"):
            count = int(scene[3:] or len(trades))
            d.text((52,30),"RUNNING NET RESULT  /  USDT",font=font(38,True),fill="#f4dfaa")
            d.text((52,91),"29 Nov 08:00 to 30 Nov 08:00  •  UK time  •  closed positions",font=font(25),fill="white")
            val = 0
            point = (96,440)
            d.line((65,440,1200,440),fill="#8996a3",width=2)
            d.text((52,455),"0",font=font(22),fill="white")
            for i,t in enumerate(trades[:count]):
                val += t["net_usdt"]
                new=(220+210*i,440-round(val*300))
                color="#6dd5ae" if t["net_usdt"]>0 else "#ff826d"
                d.line((point,new),fill=color,width=6)
                d.ellipse((new[0]-8,new[1]-8,new[0]+8,new[1]+8),fill=color)
                d.text((new[0],new[1]-35),f"{val:+.3f}",anchor="mm",font=font(26,True),fill="white")
                d.text((new[0],560),t["instrument"].split("-")[0],anchor="mm",font=font(24),fill="white")
                point=new
            d.text((52,640),f"After {count} closes    {val:+.5f} USDT net",font=font(35,True),fill="#f4dfaa")
            return im
        index = int(scene[0])
        trade = trades[index]
        entry = scene.endswith("e")
        chart = Image.open(trade["entry_chart" if entry else "exit_chart"]).convert("RGB")
        chart = ImageOps.contain(chart,(1180,510),method=Image.Resampling.LANCZOS)
        im.paste(chart, ((1280-chart.width)//2,78+(510-chart.height)//2))
        d.text((48,20),f'{trade["instrument"]}    /    SHORT    /    {"ENTRY" if entry else "EXIT"}',font=font(30,True),fill="white")
        stamp=trade["opened_uk" if entry else "closed_uk"]
        info = (f'Entry {trade["entry_price"]:.6g}   |   RSI {rsi[index]:.2f}' if entry else
                f'Exit {trade["exit_price"]:.6g}   |   {trade["net_usdt"]:+.4f} USDT net')
        d.text((48,635),f'{stamp[8:10]} Nov   {stamp[11:19]} UK    /    {info}',font=font(31),fill="#f4dfaa")
        return im
    art, grid, index = (extra_sheet, 4, scene-9) if scene >= 9 else (sheet, 3, scene)
    row, col = divmod(index, grid)
    w,h = art.size
    bounds=(round(col*w/grid)+3,round(row*h/grid)+3,round((col+1)*w/grid)-3,round((row+1)*h/grid)-3)
    return ImageOps.fit(art.crop(bounds), (1280,720), method=Image.Resampling.LANCZOS)
def run(*args):
    subprocess.run([ff,"-hide_banner","-loglevel","error","-y",*args], check=True)
segments=[]
speech=[]
for i,(scene,speaker,line) in enumerate(beats):
    audio, sr = voice.create(line, voice=speaker, speed=1, lang="en-gb", trim=True)
    assert sr == 24000 and len(audio) and np.isfinite(audio).all()
    frames=math.ceil((len(audio)+4800)/1000)
    speech.append(np.pad(audio,(0,frames*1000-len(audio))))
total_samples = sum(map(len, speech))
duration = 480
tempo = total_samples / (24000 * duration)
if not 0.85 <= tempo <= 1.16:
    raise RuntimeError(f"Narration pace needs editorial correction: {tempo}")
previous_frame = 0
cumulative = 0
for i,(scene,_,_) in enumerate(beats):
    cumulative += len(speech[i])
    end_frame = round(cumulative / total_samples * duration * 24)
    frames = end_frame - previous_frame
    previous_frame = end_frame
    img=OUT/f"{i}.png"
    still(scene).save(img)
    seg=OUT/f"{i}.mp4"
    scale="scale=1280:720" if isinstance(scene,str) else f"scale=1920:1080,zoompan=z='1.025+0.045*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1280x720:fps=24"
    run("-loop","1","-framerate","24","-i",str(img),"-vf",scale,"-frames:v",str(frames),"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(seg))
    segments.append(seg)
sf.write(OUT/"voice.wav",np.concatenate(speech),24000)
(OUT/"list.txt").write_text("".join(f"file '{seg.name}'\n" for seg in segments))
movie=OUT/"episode.mp4"
run("-f","concat","-safe","0","-i",str(OUT/"list.txt"),"-i",str(OUT/"voice.wav"),"-map","0:v:0","-map","1:a:0","-af",f"atempo={tempo:.9f},loudnorm=I=-15:TP=-1.5:LRA=7,apad","-c:a","aac","-b:a","192k","-c:v","copy","-t",str(duration),"-movflags","+faststart",str(movie))
run("-i",str(movie),"-f","null","-")
probe=subprocess.run([ff,"-i",str(movie)],capture_output=True,text=True)
if "Duration: 00:08:00." not in probe.stderr or "Audio:" not in probe.stderr:
    raise RuntimeError("Final MP4 did not verify as eight minutes with audio")
print("Verified picture and sound: 8:00",flush=True)
creds=Credentials(None,refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],token_uri="https://oauth2.googleapis.com/token",client_id=os.environ["YOUTUBE_CLIENT_ID"],client_secret=os.environ["YOUTUBE_CLIENT_SECRET"])
yt=build("youtube","v3",credentials=creds,cache_discovery=False)
channel,=yt.channels().list(part="contentDetails",mine=True).execute()["items"]
assert channel["id"]=="UCzcQGgJtUl7LWv0ktffMnFg"
title="Four Wins, One Loss: What Was Left? | The Village Trader"
recent=yt.playlistItems().list(part="snippet,contentDetails",playlistId=channel["contentDetails"]["relatedPlaylists"]["uploads"],maxResults=50).execute()["items"]
existing=next((v["contentDetails"]["videoId"] for v in recent if v["snippet"]["title"]==title),None)
if not existing:
    body={"snippet":{"title":title,"description":"Five exchange-confirmed closes in the 24 hours to 08:00 UK on 30 November. MELANIA, RAVE, two EUL shorts and SWARMS, with entry and exit charts and cumulative net results. Fictional village dialogue. AI-generated stills and character voices. Trading figures are historical.","categoryId":"22","defaultLanguage":"en"},"status":{"privacyStatus":"unlisted","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True}}
    req=yt.videos().insert(part="snippet,status",body=body,media_body=MediaFileUpload(str(movie),mimetype="video/mp4",resumable=True))
    response=None
    while response is None:
        _,response=req.next_chunk(num_retries=2)
    existing=response["id"]
print("Film link: https://youtu.be/"+existing,flush=True)
