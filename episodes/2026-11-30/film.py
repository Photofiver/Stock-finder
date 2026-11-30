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
    (0, narrator, "This isn't financial advice. At eleven minutes past midnight my henhouse door opened by itself. I know the time because my phone lit up just as the latch lifted. Yesterday we built that house for chickens we don't own. Tonight somebody inside it was trying very hard to be quiet."),
    (9, narrator, "The latch came down again. I heard a step, a scrape, a step, a scrape. My first thought was a fox. My second was that a fox clever enough to work a latch could probably afford to buy its own supper. I took the lantern off its hook."),
    (10, narrator, "There are six stones between my kitchen and the gate. I made it to the third before I discovered I was wearing just one slipper. The other foot had gone straight into a puddle. I considered going back. Then something white rolled off the shelf inside the coop."),
    (1, narrator, "I caught it against the toe of my slipper. An egg. Warm enough to fog the glass when I held it near my lantern. Somebody had drawn a little blue cross on the shell. Beside it, pressed into the wet dust, was the front half of a boot print. The heel was missing."),
    (2, narrator, "At the far end of the lane a figure turned sideways to get through the gate. I called out that they'd dropped something. They waved. I waved the egg back. It was a perfectly polite exchange between two people who couldn't see each other and had absolutely no idea what was going on."),
    (11, narrator, "Something dark was hanging from the fence. I thought it was a coat. It was a sack, caught on a bent nail. Inside was a little brown parcel tied up with blue string. In our village you can leave an egg on a shelf. You can't leave a parcel in the rain."),
    (12, narrator, "I tucked it under my jacket. It smelled distinctly of flour. There were pencil marks on the paper, but the wet had blurred them into blue rivers. I put the parcel on the dry side of the kitchen table and wrote down the few things I actually knew."),
    (3, narrator, "One egg. One parcel. One person walking badly. Also, because I had the notebook open, one trade. The bot had opened a short on Euler at eleven minutes past midnight. That's what the light in my pocket had been. The person at the gate hadn't seen it. They'd waved at the lantern."),
    ("entry", narrator, "Here's the actual entry in the bot's record. The price on the screen is the price it got. With a short, a lower closing price works in your favour. I could leave the bot to look after that. I had a wet foot, a dry parcel and a fairly urgent appointment with a towel."),
    ("chart", narrator, "At quarter past midnight the position closed. Just under four minutes, from start to finish. After fees, about two point six percent on that position. I put a line under the figures. Next to them I wrote a question. Who delivers flour to a building that hasn't even got a house number?"),
    (4, gran, "Read me the address then."),
    (13, narrator, "Gran was leaning against the kitchen door. I said the rain had washed it off. She ran her thumb along the back of the parcel. The front was wet, she said, but pencil leaves a dent. She put the paper sideways to the lamp. A row of little shadows came up."),
    (14, gran, "That says number six. I know the six because she starts it from the bottom. Show me the egg. Yes, there's her cross. That's Elsie. Now what on earth is the postwoman doing at our place in the middle of the night?"),
    (15, narrator, "It occurred to me that Gran had just identified a woman from one number and an egg, while I had spent four minutes deciding which slipper was wet. I thought it best to contribute something practical. I put the kettle on. Gran went looking for the other slipper."),
    (16, gran, "Number six is the baker. Oven goes on before first light. If that flour stays on this table until breakfast, there won't be a breakfast. Hand me the dry wrapping. And stop holding the egg like it's going to answer questions."),
    (17, narrator, "We walked down to the well when the sky went grey. By daylight the tracks were easy to read. A whole boot, then half a boot, then a long line where something had dragged. They ended at a puddle. A triangular piece of black leather was floating against the rim."),
    (18, narrator, "I fished it out with a twig. Two bent nails were still in it. Across the lane, someone sneezed behind the wall. I held the piece up over the stones. A hand reached up and snatched it out of mine. Then the hand came back and gave it back to me."),
    (6, post, "Sorry. Thought you were offering to fix it."),
    (19, narrator, "Elsie was sitting on a folded mail sack, her bare stocking foot tucked inside her coat. She'd been to the mill for flour. On the way back, her heel had caught between two stones. She'd hopped as far as the new henhouse because the roof was the only dry one with an open door."),
    (1, post, "I left you an egg for knocking you up. Then I remembered I hadn't actually knocked. By then you'd come outside and waved it at me. I thought that meant you'd understood. I must say you looked remarkably confident for a man with one shoe."),
    (20, narrator, "But why hadn't she come in? She pulled the blue corner of another parcel from under her coat. This one had an address I could read. It was for us. Gran had ordered something without telling me. Elsie said she wasn't getting off that wall until I promised to keep the wrapping dry."),
    (4, gran, "Give me the flour. You take Elsie and that mysterious parcel home. I'll go wake the baker. If he asks why I'm early, tell him I've already had a longer morning than he has."),
    (21, narrator, "Inside the parcel was a cobbler's tin. It used to belong to my grandfather. Gran had sent the tools away to have the edges sharpened. There was his old hammer, the handle worn smooth on one side, and a little paper envelope of nails. I hadn't held that hammer since I was a boy."),
    (7, post, "He used to make me stand on the doorstep after every repair. Walk up. Walk back. Then he'd close his eyes and make me do it again. Said you could hear a bad heel before you could feel one. Go on then. Let's see what you remember."),
    (22, narrator, "I dried the leather by the stove and pressed the broken edges together. On the first try they rocked. I'd put the piece on backwards. Elsie pretended to study the ceiling. On the second try the seam lay flat. Three taps to start each nail. Two to bring it home."),
    (23, narrator, "She walked to the gate and back. I shut my eyes. Left, right. Left, right. Both sounded alike. Then came a scrape and my stomach dropped. I opened my eyes. Elsie was grinning. She'd dragged the toe of her good boot just to see what face I'd make."),
    (8, narrator, "Gran came back with a loaf so hot she carried it in her apron. Elsie produced another egg. We fried them in the same pan and divided the bread three ways. Nobody mentioned that we'd spent the better part of a night delivering enough ingredients for one breakfast."),
    (24, gran, "Before you go back to bed, there's one more thing in that tin. Your grandfather's shop bell. Hang it where a visitor can reach it. Next time the post comes, I'd quite like to know before somebody starts following footprints across my kitchen."),
    (0, narrator, "I tied the bell to the door with the blue string from the flour. Elsie gave it a tug on her way out. One clean note. From inside the henhouse came an answering cluck. The three of us stopped chewing. So did the mayor, halfway over my fence, with a second hen under his arm."),
]
extra_sheet = Image.open('episodes/2026-11-30/full-story.jpg').convert('RGB')
fonts = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
def font(size, bold=False):
    return ImageFont.truetype(fonts + ("-Bold" if bold else "") + ".ttf", size)
def still(scene):
    if scene in ("chart", "entry"):
        im = Image.new("RGB", (1280,720), "#17202a")
        chart = Image.open(trade["entry_chart" if scene == "entry" else "exit_chart"]).convert("RGB")
        chart.thumbnail((1192,530), Image.Resampling.LANCZOS)
        im.paste(chart, ((1280-chart.width)//2,72+(530-chart.height)//2))
        d = ImageDraw.Draw(im)
        d.text((48,22), "EUL / USDT    •    SHORT    /    30 NOVEMBER", font=font(24,True), fill="#efede7")
        info = f"00:11   {trade['entry_price']:.4f}     →     00:15   {trade['exit_price']:.4f}      |      +{trade['net_return_on_notional_pct']:.2f}% after fees"
        if scene == "entry":
            info = f"00:11 UK    |    Entry   {trade['entry_price']:.4f} USDT"
        d.text((48,634), info, font=font(32), fill="#f4dfaa")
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
    scale="scale=1280:720" if scene in ("entry", "chart") else f"scale=1920:1080,zoompan=z='1.025+0.045*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1280x720:fps=24"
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
title="One Boot in the Henhouse | Full Episode | The Village Trader"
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
