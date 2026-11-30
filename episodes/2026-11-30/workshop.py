"""Render the first high-street interview using verified BloFin closes."""
from difflib import SequenceMatcher
from faster_whisper import WhisperModel
from whisper_normalizer.english import EnglishTextNormalizer
import pyloudnorm as pyln
from scipy.signal import resample_poly
import base64
import io
import time
import json
import math
import os
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf
import torch
from pocket_tts import TTSModel
from PIL import Image, ImageDraw, ImageFont, ImageOps
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

OUT = Path("village_cut")
OUT.mkdir(exist_ok=True)
ff = imageio_ffmpeg.get_ffmpeg_exe()
torch.set_num_threads(2)
torch.manual_seed(73)
voice = TTSModel.load_model()
sheet = Image.open(io.BytesIO(base64.b64decode(Path("episodes/2026-11-30/workshop.webp.b64").read_bytes(),validate=True))).convert("RGB")
reviews = Path("blofin_fast_scan_events/trade_reviews")
trades = sorted((trade for date in ("2026-11-29", "2026-11-30")
                 for line in (reviews / f"{date}.jsonl").read_text().splitlines()
                 if (trade := json.loads(line)) and
                 "2026-11-29T11:30" <= trade["closed_uk"] < "2026-11-30T11:30"),
                key=lambda trade: trade["closed_ms"])
assert [t["history_id"] for t in trades] == ["120344922","120331745","120366362","120366616","120376263","120375946"]
recognizer = WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=2)
normalize = EnglishTextNormalizer()
def intelligibility(audio, line):
    segments, _ = recognizer.transcribe(resample_poly(audio, 2, 3).astype(np.float32), language="en", beam_size=3, condition_on_previous_text=False)
    transcript = " ".join(segment.text for segment in segments)
    return SequenceMatcher(None,normalize(line).split(),normalize(transcript).split(),autojunk=False).ratio()

host = "bill_boerst"
voices = [host, "alba"]
voice_states = {name: voice.get_state_for_audio_prompt(name) for name in voices}
meter = pyln.Meter(24000)

def speak(speaker, line):
    return voice.generate_audio(voice_states[speaker], line).detach().cpu().numpy().reshape(-1)

beats = [(scene,voices[who],line) for scene,who,line in [[0,0,"This isn't financial advice. Morning! Can I borrow you till that wheel's straight? I built a trading bot, and I'm doing the rounds with my microphone. Six trades since yesterday. Five of them made money. Go on, have a guess. What do you reckon I took home?"],[1,1,"How long have I got? Because that wheel's meant to be round again by lunch. Go on, then. Five out of six sounds decent. Did it pay for the coffee you're holding?"],[2,0,"The coffee? I wish! Half a Tether, give or take. Here, hold my cup a second. I'll show you how I managed that. From half eleven yesterday morning to half eleven today, six positions closed. By half past midnight three wins had already disappeared into one loss."],[1,1,"Right, now I'm interested. Come inside the doorway before your microphone fills up with rain. What were you actually buying? And if you've built the thing yourself, why did you let it give the money back?"],[2,0,"These were shorts. The bot opened a position that could make money if the price fell. I trade with thirty Tether, so when I say half a Tether I really do mean half. Small enough to show my mistakes in public without pretending I'm running a hedge fund."],[1,1,"Fair enough. I mend bikes for a living. If I sell a wheel and buy it back cheaper, I understand the difference. But what tells your little machine that a price has gone up far enough?"],[2,0,"I gave it one fairly particular rule. It looks at five minute candles. Every time one closes, it checks a number called relative strength. The last reading has to be below eighty nine, and the new one has to reach eighty nine or more. Two readings, in order."],[1,1,"So if it was already at ninety when you switched the thing on, it can't just jump in? Good. My nephew once bought a bike because the advert said it was the last one. It was still the last one six weeks later."],["0e",0,"Still the last one? I think I've met that salesman! Here, look at Melania, the first trade to close. One minute past one yesterday afternoon, at about four point eight six US cents. See the entry candle? That was the price the exchange actually gave us. The bot had to wait seven hours to find out what that signal was worth."],["0x",0,"Just after eight that evening, the exit came in lower, at roughly four point seven four cents. Net result, about twenty-two cents. It looks tiny on your phone, but it's a real closed trade. Now watch what happens when we put another one beside it."],["1e",1,"Hang on. The next line, Rave, starts at six minutes past three in the morning. That's earlier than your first one. You've put them backwards. I'd be looking for a new bookkeeper if my till printed that."],["1x",0,"Ha! I knew you'd catch that. Look at the other column with me. That's the closing time. Rave opened before our twenty four hour window, but it closed inside it, at seven minutes past eleven last night. Nearly twenty hours in the market. The net was about twenty-four cents. That's two finished trades we can actually count."],["sum2",1,"I've got about forty-five cents so far. That's barely enough for a splash of milk. But it is up. Show me the one that got you out of bed, because you didn't come all the way down here to talk about milk."],["2e",0,"Eleven minutes past midnight. Euler, letters E U L on the chart. The first short opened at point seven six four nine. I've put the exchange chart right over our conversation so you can see the price marks yourself. Watch the clock as well as the direction this time."],["2x",0,"Fifteen minutes past. It closed at point seven four four two. Nearly thirty cents net in less than four minutes. Add that to the earlier two and you're around seventy-five cents up. Three in a row! At that point I'd have walked in here feeling rather pleased with myself. Now slide your thumb down one line."],[1,1,"And then you went back to the same one? When a customer's bell stops rattling I tend to leave it alone. Did you push a button because the first trade looked easy, or did it find another signal all by itself?"],["3e",0,"Another trade appeared in the account, on the same instrument, less than a minute after the first one closed. A fresh position, with its own entry at point seven five four. I keep the two exchange records separate. Otherwise the best bit of the story and the worst bit blur together."],["3x",0,"At just after half past midnight it closed at point eight one three nine. The price had climbed nearly eight percent against the short. Net loss, about ninety-four cents. The exchange confirms the closing price. Its record doesn't tell me which exact instruction closed that position."],["sum4",1,"There it is. Three green marks, then one red mark, and the line ends below the place it started. About nineteen cents down. If you'd told me only that three of the first four won, I'd have guessed you were ahead."],[2,0,"That's why I bring the account with me. And I wrote down the rule for adding money before I started this channel. After ten straight wins I add another ten Tether. A loss breaks the streak. Depositing money and earning money go on different lines."],["4e",1,"What's this little one at breakfast time? Swarms. You'd barely have time to unlock the shutters. The first stamp says six fifty six, and the next one says six fifty seven. Is your clock missing a digit?"],["4x",0,"Your clock's fine! A minute and thirty-nine seconds. Could you even get that tyre off and back on in that time? It moved roughly four percent in the short's favour. Forty-four cents net. That single trade brought the running result back above zero, to about twenty-six cents. The chart's minute bars make those seconds easy to overlook."],["5e",1,"Kaito was open while that one happened, wasn't it? Six forty in the morning. So if I follow the list from top to bottom I get the right running total, but I don't get a picture of how many things you had on at once."],["5x",0,"Exactly. Kaito stayed open until seven minutes past ten. Entry, fifteen point four five cents. Exit, fifteen point zero nine. Another quarter of a Tether net. At half eleven I closed the reporting window. Anything after that belongs in tomorrow's conversation."],["sum6",1,"So the answer to your coffee question is five wins, one loss, and just over half a Tether left over. The fast one paid more than the one that took twenty hours. And the same coin gave you both a win and the day's biggest loss."],[3,0,"You've got it! Just over fifty cents after costs. Five wins and I still owe you a coffee. Thanks for the loan of your workbench. You've explained that last chart better than I did. Tomorrow I'll bring a fresh day of trades and see who else around here will give me an honest answer."],[1,1,"Try the baker. He's open when your midnight trades go through. And take that coffee with you. If you leave it on my workbench again you're getting it back with a washer in the bottom."]]]
# Give the running figures room to land in the conversation.
inserts = {
    6: [(1, voices[1], "What do those candles actually measure? Because I'm picturing someone lighting one every time a customer buys something."),
        (2, voices[0], "Think of the last five minutes in your shop. Write down the first price, the last price, and the highest and lowest in between. Those four numbers make one candle. The bot waits until that five minute piece of the picture is finished.")],
    12: [(2, voices[0], "That's also why I'm showing the amount after costs. Imagine counting up the money from six puncture repairs and forgetting what the patches cost. You could count every job correctly and still get the amount in your pocket wrong."),
         (1, voices[1], "And the ones who come back because the patch didn't hold. Those go on a different page in my book. Usually in very large writing.")],
    19: [(1, voices[1], "Can you slide the phone back a second? I want to see where the line crosses zero. There. So you could've come in here before breakfast, told me the bot was down for the day, and that would've been true as well."),
         (2, voices[0], "True at that moment. That's why I put the closing time on the screen. Without the time, two perfectly accurate screenshots could tell you completely different things about the same morning.")],
    24: [(1, voices[1], "If I gave you a pencil and wiped the names off that chart, would you recognise which trade was which?"),
         (2, voices[0], "I'd recognise the shape of the bad one. The rest, probably not. That's half the reason I save the records. After a few days the trades I remember best aren't necessarily the ones that made the biggest difference.")],
}
beats = [turn for i, beat in enumerate(beats) for turn in [beat, *inserts.get(i, [])]]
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
            d.text((52,91),"29 Nov 11:30 to 30 Nov 11:30  •  UK time  •  closed positions",font=font(25),fill="white")
            val = 0
            point = (96,440)
            d.line((65,440,1200,440),fill="#8996a3",width=2)
            d.text((52,455),"0",font=font(22),fill="white")
            for i,t in enumerate(trades[:count]):
                val += t["net_usdt"]
                new=(180+192*i,440-round(val*300))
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
        info = (f'Entry {trade["entry_price"]:.6g}' if entry else
                f'Exit {trade["exit_price"]:.6g}   |   {trade["net_usdt"]:+.4f} USDT net')
        d.text((48,635),f'{stamp[8:10]} Nov   {stamp[11:19]} UK    /    {info}',font=font(31),fill="#f4dfaa")
        return im
    row,col = divmod(scene,2)
    w,h = sheet.size
    return ImageOps.fit(sheet.crop((col*w//2+2,row*h//2+2,(col+1)*w//2-2,(row+1)*h//2-2)), (1280,720), method=Image.Resampling.LANCZOS)
def run(*args):
    subprocess.run([ff,"-hide_banner","-loglevel","error","-y",*args], check=True)
def pitch_range(audio):
    # Compare melodic variation across takes of the same line in the same voice.
    from scipy.signal import find_peaks
    pitches = []
    for start in range(0, len(audio)-960, 720):
        frame = audio[start:start+960:2].astype(np.float64)
        frame -= frame.mean()
        if np.sqrt(np.mean(frame*frame)) < 0.018:
            continue
        corr = np.correlate(frame, frame, mode="full")[len(frame)-1:]
        peaks, _ = find_peaks(corr[40:172])
        if len(peaks):
            lag = peaks[np.argmax(corr[40 + peaks])] + 40
            if corr[lag] > 0.55*corr[0]:
                pitches.append(12000/lag)
    if len(pitches) < 8:
        return 0
    low, high = np.percentile(pitches,[15,85])
    return 12*math.log2(high/low)

def clean_host(audio, sr):
    from scipy.signal import butter, sosfiltfilt, medfilt
    from scipy.ndimage import uniform_filter1d, maximum_filter1d

    def band(signal, cutoff, kind):
        return sosfiltfilt(butter(2, cutoff, btype=kind, fs=sr, output="sos"), signal)

    # Repair isolated mouth clicks while preserving longer consonant onsets.
    middle = medfilt(audio, 5)
    residual = audio-middle
    floor = np.sqrt(np.maximum(uniform_filter1d(residual**2, sr//50), 0))
    clicks = np.abs(residual) > np.maximum(0.018, 6*floor)
    audio = np.where(clicks, middle, audio)
    audio = band(audio, 78, "highpass")
    body = band(audio, [350, 3200], "bandpass")

    def envelope(track):
        return np.sqrt(np.maximum(1e-12, uniform_filter1d(track**2, sr//80)))

    reference = envelope(body)
    for component, ratio, minimum in [(band(audio,200,"lowpass"),1.30,0.44),
                                      (band(audio,4900,"highpass"),0.55,0.46)]:
        level = envelope(component)
        gain = np.clip(((reference*ratio+0.006)/level)**0.8, minimum, 1)
        audio -= component*(1-uniform_filter1d(gain,sr//160))
    # Apply a smooth peak gain envelope instead of reshaping each waveform peak.
    for _ in range(3):
        audio *= 10**((-13-meter.integrated_loudness(audio))/20)
        peak = maximum_filter1d(np.abs(audio), size=sr//60)
        gain = np.minimum(1, 0.86/np.maximum(peak, 1e-6))
        audio *= uniform_filter1d(gain, sr//240)
    return audio.astype(np.float32)

segments=[]
speech=[]
for i,(scene,speaker,line) in enumerate(beats):
    print(f"Recording turn {i+1} of {len(beats)}: {speaker}", flush=True)
    sr = voice.sample_rate
    audio = speak(speaker,line)
    if speaker == host:
        score = intelligibility(audio,line)
        warm_line = "!" in line or "?" in line
        if score < 0.87 or warm_line:
            alternate = speak(speaker,line)
            alt_score = intelligibility(alternate,line)
            if (alt_score > score and score < 0.92) or (warm_line and alt_score >= max(0.92,score-0.03) and pitch_range(alternate) > pitch_range(audio)):
                audio, score = alternate, alt_score
        print(f"Host turn {i+1}, transcript match {score:.3f}",flush=True)
        if score < 0.80:
            raise ValueError(f"Unclear host line {i+1}: {score:.3f}")
    active = np.flatnonzero(np.abs(audio) > 0.004)
    if not active.size:
        raise ValueError(f"Silent dialogue at turn {i+1}")
    audio = audio[max(0,active[0]-360):active[-1]+1200]
    if speaker == host:
        audio = clean_host(audio,sr)
        if intelligibility(audio,line) < 0.80:
            raise ValueError(f"Host diction degraded at turn {i+1}")
    target = -16.8
    for _ in range(3 if speaker != host else 0):
        level = meter.integrated_loudness(audio)
        audio = audio * 10**((target-level)/20)
        # Soften only peaks above -3 dBFS, leaving quiet syllables intact.
        magnitude = np.abs(audio)
        audio = np.sign(audio) * np.where(magnitude <= 0.70, magnitude, 0.70+0.15*np.tanh((magnitude-0.70)/0.15))
    pause = 2900 if line.endswith("?") else 4300
    assert sr == 24000 and len(audio) and np.isfinite(audio).all()
    frames=math.ceil((len(audio)+pause)/1000)
    speech.append(np.pad(audio,(0,frames*1000-len(audio))))
total_samples = sum(map(len, speech))
duration = 480
tempo = total_samples / (24000 * duration)
if not 0.7 <= tempo <= 1.4:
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
run("-f","concat","-safe","0","-i",str(OUT/"list.txt"),"-i",str(OUT/"voice.wav"),"-map","0:v:0","-map","1:a:0","-af",f"atempo={tempo:.9f},alimiter=limit=0.891:level=0:latency=1,apad","-c:a","aac","-b:a","192k","-c:v","copy","-t",str(duration),"-movflags","+faststart",str(movie))
run("-i",str(movie),"-f","null","-")
probe=subprocess.run([ff,"-i",str(movie)],capture_output=True,text=True)
if "Duration: 00:08:00." not in probe.stderr or "Audio:" not in probe.stderr:
    raise RuntimeError("Final MP4 did not verify as eight minutes with audio")
decoded = subprocess.check_output([ff,"-loglevel","error","-i",str(movie),"-vn","-ac","1","-ar","24000","-f","f32le","-"])
mixed = np.frombuffer(decoded,dtype="<f4")
bounds = np.rint(np.cumsum([0]+[len(a) for a in speech])/tempo).astype(int)
levels = {}
for name in voices:
    portions = [mixed[bounds[i]:bounds[i+1]] for i,(_,who,_) in enumerate(beats) if who == name]
    levels[name] = meter.integrated_loudness(np.concatenate(portions))
difference = levels[host]-levels["alba"]
print(f"Final AAC dialogue: host {levels[host]:.1f} LUFS, mechanic {levels['alba']:.1f} LUFS, difference {difference:.1f} LU",flush=True)
if difference < 3.0 or levels[host] < -14.5:
    raise RuntimeError("Host too quiet in encoded mix")
print("Verified picture and sound: 8:00",flush=True)
creds=Credentials(None,refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],token_uri="https://oauth2.googleapis.com/token",client_id=os.environ["YOUTUBE_CLIENT_ID"],client_secret=os.environ["YOUTUBE_CLIENT_SECRET"])
yt=build("youtube","v3",credentials=creds,cache_discovery=False)
channel,=yt.channels().list(part="contentDetails",mine=True).execute()["items"]
assert channel["id"]=="UCzcQGgJtUl7LWv0ktffMnFg"
title = "Six Trades at the Bike Shop | The Village Trader"
description = "Outside a bicycle workshop, a local YouTuber puts six actual BloFin closes to a mechanic. Five wins, one loss, +0.50723 USDT net in the 24 hours ending at 11:30 UK, 30 November 2026. Entry and exit charts and running net results included. The interview is fictional, with generated stills and synthetic dialogue using the Bill Boerst and Alba voice presets. Not financial advice."
recent=yt.playlistItems().list(part="snippet,contentDetails",playlistId=channel["contentDetails"]["relatedPlaylists"]["uploads"],maxResults=50).execute()["items"]
existing=next((v["contentDetails"]["videoId"] for v in recent if v["snippet"]["title"]==title),None)
if not existing:
    body={"snippet":{"title":title,"description":description,"categoryId":"22","defaultLanguage":"en"},"status":{"privacyStatus":"public","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True}}
    req=yt.videos().insert(part="snippet,status",body=body,media_body=MediaFileUpload(str(movie),mimetype="video/mp4",resumable=True))
    response=None
    while response is None:
        _,response=req.next_chunk(num_retries=2)
    existing=response["id"]
print("Film link: https://youtu.be/"+existing,flush=True)

for attempt in range(60):
    item, = yt.videos().list(part="status,processingDetails",id=existing).execute()["items"]
    status = item["status"]
    processing = item.get("processingDetails",{}).get("processingStatus")
    if status.get("uploadStatus") in {"failed","rejected","deleted"} or processing in {"failed","terminated"}:
        raise RuntimeError("YouTube processing failed: "+str(status))
    if status.get("privacyStatus") == "public" and (status.get("uploadStatus") == "processed" or processing == "succeeded"):
        Path("film_link.txt").write_text("https://www.youtube.com/watch?v="+existing)
        break
    time.sleep(10)
else:
    raise RuntimeError("Public processing not confirmed")
