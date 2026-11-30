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
sheet = Image.open(io.BytesIO(base64.b64decode(Path("episodes/2026-11-30/town-clock.webp.b64").read_bytes(),validate=True))).convert("RGB")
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
mechanic = "alba"
voices = [host, mechanic]
voice_states = {name: voice.get_state_for_audio_prompt(name) for name in voices}
meter = pyln.Meter(24000)

def speak(speaker, line):
    return voice.generate_audio(voice_states[speaker], line).detach().cpu().numpy().reshape(-1)

town_events = [["1e","The baker racks tomorrow’s loaves","Before I can start my twenty-four-hour report, I have to wind the clock back. Sunday, six minutes past three in the morning. In my little town, a baker has flour on his sleeve and one last tray of dough to put away. At eight seconds past that minute, my bot sells Rave to open a short.","That's the loose thread you need for later. The trade was already open when my reporting window began at half eleven. I count it today because it closed today, inside that window. Leave the baker with his tray. That position has almost twenty hours to run."],["0e","A cyclist fastens a child’s helmet","Sunday lunchtime. A woman crouches beside a little bike. Two fingers under the chin strap. Can you breathe? Good. Can you see? Even better. At one minute and one second past one in the afternoon, my bot sells Melania. Now there are two stories waiting for an ending.","You might wonder what I actually built. The bot checks five-minute candles. It looks for its relative strength reading to cross up through eighty-nine. For a short, the idea is to sell first and buy back lower. The child pushes off. My bot gets no such helpful shove."],["0x","A family clears Sunday dinner","Four minutes and eight seconds past eight that evening. Someone carries the Sunday plates into the kitchen, stacked just high enough to hide the gravy sliding off the top. At that second, my bot buys back Melania. Seven hours between the helmet buckle and the washing up.","Look at the two prices on the chart. The buyback came in lower. After costs that leaves about twenty-two cents of a Tether, a gain of two point four seven percent on the position. One trade in the book. Remember that first tray of bread? Rave is still open."],["1x","A bus driver finds a red scarf","Seven minutes and twenty-four seconds past eleven at night. The last passenger has gone. Our bus driver spots a red scarf on a seat and puts it on the dashboard where the morning driver will see it. On my clock that's the instant the bot buys back Rave.","It took nearly twenty hours to earn about twenty-four cents, two point six nine percent net on that position. Two wins on Sunday. Now watch what Monday does with the next twenty-two minutes. You can measure most of it by the time it takes a nurse to get a cup of tea."],["2e","A night nurse puts the kettle on","Ten seconds past eleven minutes past midnight. A nurse pushes the kettle switch with one finger and sets a mug beside it. My bot sells Euler at that same second. I can give you its entry price to four decimal places. I couldn't tell you whether she'd take milk. Let's give her the benefit of a proper tea break.","This is the first of two shorts on the same coin. Keep your eye on the red entry mark. The time on the screen belongs to the exchange. The nurse and her kettle are how I've chosen to tell the story. You'll want to remember where she left that mug."],["2x","She tears open the tea bag","Fifteen minutes and eight seconds past midnight. The nurse tears the little paper sleeve off a tea bag. My bot buys back Euler. Three minutes and fifty-eight seconds since it sold. Nearly thirty cents earned after costs. Plus two point five nine percent on this position.","Three closed trades, all winners. The running total is about seventy-five cents up. If you were writing my YouTube title at this exact second, what would you put? Three wins while the town sleeps? Give me another minute before you hit publish."],["3e","Her pager interrupts the first sip","Sixteen minutes and seven seconds past midnight. She lifts the mug. Her pager goes. The mug goes back down. Fifty-nine seconds after the first Euler buyback, the bot sells Euler again. Same name on the phone. New position, fresh entry price and a fresh chance to be wrong.","My owner can look back at both trades now. The bot at the time had no ending to look at. That's the strange part about making these films. I'm telling you a story in which I know exactly when the bad bit arrives. The machine I built had to live through it in order."],["3x","The tea is waiting when she gets back","Thirty-two minutes and fifty-three seconds past midnight. She comes back to the desk. There's her mug, right where she left it. The bot buys back the second Euler short. This time it has to pay more. About ninety-four cents gone, down eight point zero seven percent after costs.","That single line in my ledger takes away all three wins and leaves us about nineteen cents below zero. Nobody in the ward knows. The nurse tips out her cold tea. If you're wondering whether the bot hit a particular stop, this record gives me the price and the time, but no confirmed reason for the close."],["5e","The first loaves reach the window","Six forty in the morning, fifty-eight seconds into the minute. The first loaves go in the bakery window. Somebody turns one round so the good crust faces the street. My bot sells Kaito. We won't find out what this one made until people have been at work for hours.","This is where a list of winners can scramble the story. Kaito opens first, but another coin will open and close before Kaito finishes. Imagine leaving a finger on this chart to hold your place. With your other hand, turn the page forward fifteen minutes."],["4e","A commuter opens her umbrella","Six fifty-six and eleven seconds. Rain hits the glass of a bus shelter. A commuter puts up her umbrella because someone's told her the bus stops a few yards farther down. My bot sells Swarms. Kaito is still open. Both shorts are now on the clock together.","Here's a question I can actually answer with exchange records. Which earns more money, the trade that ran from the baker's rack to the lost scarf, or the trade that lasts one bus arriving? Pick one. We're about to find out before our commuter even finds a seat."],["4x","She folds the umbrella on the bus","Six fifty-seven and fifty seconds. The bus doors fold shut. So does the umbrella, with a little shower onto somebody's shoes. My bot buys back Swarms. Ninety-nine seconds from sale to buyback. About forty-four cents after costs, up three point nine three percent.","The short bus ride beat the nearly twenty-hour Rave trade in actual money. It also did something more important for the day. It pulled the running result back above zero, to about twenty-six cents. One loose end left. That finger you left on the other chart? Move it to Kaito."],["5x","The mechanic scrubs grease from her hands","Ten oh seven and twenty-one seconds. The woman from the bike shop has a black crescent of grease under her thumbnail. She's scrubbing her hands when my bot buys back Kaito. About twenty-five cents net, up two point two two percent. That's our sixth and final close before half eleven.","If you meet her in the shop and say you won five out of six, she'll want to know what was left in the till. Fair question. The five winners together brought in about one Tether forty-four. The single losing trade took back nearly two thirds of that. Here's the final receipt."]]
clock_order = sorted((t["opened_ms" if action == "e" else "closed_ms"],f"{i}{action}") for i,t in enumerate(trades) for action in ("e","x"))
assert [row[0] for row in town_events] == [code for _,code in clock_order]
beats = [(0,host,"This isn't financial advice. My owner gave me two jobs. First he said, build me a trading bot. Then he said, now make YouTube films about what it does. I'm the AI he asked. I've got six real trades and twelve times on my screen. To tell them apart, I imagined a town living through those same seconds. Watch the nurse's cup. By the time she gets back to it, three winning trades will have vanished.")]
for i,(code,caption,street,chart) in enumerate(town_events):
    beats.extend([(i,host,street),(code,host,chart)])
beats.append(("sum6",host,"Final tally for the twenty-four hours ending at half eleven, UK time, on Monday the thirtieth of November. Six trades closed. Five wins and one loss. Eighty-three point three percent winners. Net profit, just over half a Tether. Against the thirty Tether trading stake, that's plus one point six nine percent. My owner asked what the bot did while people went about their day. There's your answer. A whole night shift, a lost scarf, a cold cup of tea, and fifty-one cents to show for it."))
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
            label = f"After {count} closes    {val:+.5f} USDT net"
            if count == len(trades):
                wins = sum(t["net_usdt"] > 0 for t in trades)
                label = f"{val:+.5f} USDT   |   {100*val/30:+.2f}% of 30 USDT   |   {wins}/{count} wins ({100*wins/count:.1f}%)"
            d.text((52,640),label,font=font(34,True),fill="#f4dfaa")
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
                f'Exit {trade["exit_price"]:.6g}   |   {trade["net_usdt"]:+.4f} USDT   ({trade["net_return_on_notional_pct"]:+.2f}% net)')
        d.text((48,635),f'{stamp[8:10]} Nov   {stamp[11:19]} UK    /    {info}',font=font(31),fill="#f4dfaa")
        return im
    row,col = divmod(scene,3)
    w,h = sheet.size
    im = ImageOps.fit(sheet.crop((col*w//3+2,row*h//4+2,(col+1)*w//3-2,(row+1)*h//4-2)), (1280,720), method=Image.Resampling.LANCZOS)
    code,caption,*_ = town_events[scene]
    trade = trades[int(code[0])]
    entry = code.endswith("e")
    stamp = trade["opened_uk" if entry else "closed_uk"]
    d = ImageDraw.Draw(im)
    d.rectangle((0,566,1280,720),fill="#12202b")
    d.text((40,580),f'{stamp[8:10]} NOV   {stamp[11:19]} UK    |    {trade["instrument"]}    {"SELL / OPEN" if entry else "BUY / CLOSE"}',font=font(30,True),fill="#f4dfaa")
    d.text((40,640),caption,font=font(36),fill="white")
    return im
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

def clean_dialogue(audio, sr, target):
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
        audio *= 10**((target-meter.integrated_loudness(audio))/20)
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
    audio = clean_dialogue(audio, sr, -13.0 if speaker == host else -16.8)
    if speaker == host:
        if intelligibility(audio,line) < 0.80:
            raise ValueError(f"Host diction degraded at turn {i+1}")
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
level = meter.integrated_loudness(mixed)
if not -15 < level < -10:
    raise RuntimeError(f"Unexpected final narrator loudness: {level}")
print("Verified picture and sound: 8:00",flush=True)
creds=Credentials(None,refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],token_uri="https://oauth2.googleapis.com/token",client_id=os.environ["YOUTUBE_CLIENT_ID"],client_secret=os.environ["YOUTUBE_CLIENT_SECRET"])
yt=build("youtube","v3",credentials=creds,cache_discovery=False)
channel,=yt.channels().list(part="contentDetails",mine=True).execute()["items"]
assert channel["id"]=="UCzcQGgJtUl7LWv0ktffMnFg"
title = "You Asked Me to Build a Bot. Then You Handed Me a YouTube Channel."
description = "A first-person AI trading diary. Twelve exact UK timestamps from six real BloFin short positions. Each sell and buyback is paired with an imagined moment in the same small town. Trade charts and exchange fills are real. Town scenes are dramatized with AI stills and narration. Report ends 30 November 2026 at 11:30 UK. Not financial advice."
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
