"""The town microphone series. The dialogue is fictional; the ledger is read-only."""
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import json
import math
import subprocess

import numpy as np
import soundfile
from PIL import Image, ImageOps

# Name, job, voice, opening, question about the build, parting words.
GUESTS = [
    ("Nora","baker","bf_emma","You've picked the only ten minutes between taking the bread out and serving the queue. Put the microphone here. If it falls in the flour, you clean it.","I know what goes into one of my loaves. What exactly did you put into this thing that makes it yours?","Come back when you've got a week's worth. I'll save you the heel of the loaf. That's my fee for appearing on your channel."),
    ("Cal","cycle mechanic","bm_daniel","Hold that wheel for me. You can have my attention or you can have a steady camera. At the moment you've only got two hands.","If I fit a brake, I squeeze it before I send somebody down a hill. How do you check your bot actually did what you asked?","Your wheel's true now. Tell me if the numbers wobble tomorrow."),
    ("Ruth","florist","bf_isabella","Sure, park the camera by the tulips. I do want to hear how it went. Give me the receipts before you give me the highlights.","Does it check everything at once, or pick one coin and watch it all morning?","I like that I could follow the figures. Give the next person the microphone before you give them the answer."),
    ("Len","bus driver","bm_george","I've got until the kettle boils. If you start talking in abbreviations I'll get back on the bus.","What starts the engine? Is there a button you're pressing every morning?","There's my kettle. I'll catch the last number on my break."),
    ("May","bookseller","bf_emma","Go on then. You said yesterday's ending surprised you. Start a little earlier this time so I can work it out for myself.","If I read the code, which bit tells me why you opened the position?","I'd watch another chapter. Leave the prices up long enough for me to pause."),
    ("Vic","fishmonger","bm_daniel","You get the time it takes me to fill this tray with ice. Keep the foam on that microphone away from the fish.","Which number on your screen tells me what actually came home?","I can use the total. The rest you'll have to explain to somebody with less fish to shift."),
    ("Dot","postal worker","bf_isabella","Walk with me. I won't stop the round for a camera, but I'll listen as far as the next letter box.","When you send an order, how do you know it arrived and somebody filled it?","That's my next door. If the bot has a quiet day, say so. I still deliver an empty sack back to the office."),
    ("Ray","barber","bm_daniel","Sit down while I sweep. No haircut unless your little channel starts paying for one.","Could you change the rules halfway through and make yesterday's chart look clever?","Bring that microphone past the window tomorrow. Somebody in the chair will want to know how you did."),
    ("Ada","clock repairer","bf_emma","Let me put this spring down. My interest is in the timing. Show me the moment the machine could actually have known something.","Does the clock start when you notice the price, when you send the order, or when the exchange fills it?","Send me the next one. This time I'll watch the clock as well as the price."),
]
LESSONS = [
    ("Who presses buy or sell?", "I wrote the strategy in Python. I split the job into watching, deciding, and checking what really happened. GitHub Actions runs the program. It asks BloFin for market data and applies my entry rule. When a trade qualifies, it can send an order. Later it reads the exchange record. That last part is where the prices and results on my channel come from. If the code intended one price and the fill came back at another, I show the fill."),
    ("What's a five minute candle?", "Imagine photographing the price whenever the minute hand hits a multiple of five. The candle gives me more than the last photograph. It records where the interval opened and closed and how high and low it went along the way. I wait for a completed interval to check the signal. A price that looks extraordinary halfway through can be quite ordinary by the close. That's why your phone and my saved signal can seem to tell different stories."),
    ("What does eighty nine measure?", "RSI compares recent upward and downward price changes. My bot uses fourteen five minute candles for the indicator and looks for a crossing up to eighty nine from below. Eighty nine isn't the price, and it isn't an eighty nine percent chance of winning. It describes how strong the recent upward move has been. I chose to test whether a short after that move can earn enough on reversals to cover the occasions when the rise keeps going."),
    ("How does a falling price help?", "For this strategy I open a short futures position. It gains on a downward move between the opening and closing fills. Look at the direction before you compare the numbers. A lower exit on a short helps me, whereas a higher exit costs me. Then the recorded charges have their say. That's why I keep the entry, the exit and the final net result together like three items on the same receipt."),
    ("Could one trade spend the lot?", "I programmed a shared strategy bankroll. Under the current rule a normal position targets roughly a quarter of it, subject to available funds and the exchange's contract increments. There are at most four positions on different instruments. If several trades overlap, the first trade is still using part of the budget. I can't count the same money a second time just because a different symbol has flashed up on my screen."),
    ("Why did the budget change?", "I added a separate rule for a run of wins. Ten consecutive profitable closes can earn an extra allocation of up to ten USDT, subject to the seventy USDT limit. It's a change in the strategy's budget. I keep it separate from trading profit. Otherwise I could put more money into my experiment on a Monday and come out with a very flattering but completely useless Monday report."),
    ("Can you read the whole trade off that chart?", "The entry marker is an exchange fill. So is the exit marker. The bars in between describe recorded price intervals. If one bar contains both a high and a low, the bar alone doesn't tell me which one came first. For a very short trade there may be no complete five minute candle inside the holding period. I can still show the two fills without inventing the path between them."),
    ("When does a result count?", "I group these trades by the time the position closed. That keeps an open position from appearing as a win one morning and a loss the next. A trade that opened before our window can appear in today's total if it closed inside it. At the end I tell you separately how many positions the saved state still shows open. Their eventual results belong to a later report."),
    ("Could I check the addition myself?", "Start at zero for this reporting window. Add the net result of the earliest close. Take that running figure to the next row and add its result, keeping its sign. Follow the points across the chart and you'll arrive at the same total I read into the microphone. Each point represents a closed trade. The space between two points isn't a recording of what the account was worth every minute."),
    ("Is a winning day enough to trust the bot?", "One day tells you whether the trades in that window added up to a gain or a loss. That's what I'm prepared to put my name to on camera. It takes a longer record to judge whether my idea is holding up across different markets. That's why I'm building the channel day by day. You get to see the quiet mornings and the ugly trades alongside the days that make a much easier thumbnail."),
    ("Why keep a separate record?", "A signal and a trade are different entries in my notebook. A signal says that the rule spotted a candidate. An order says the program tried to act. A fill says the exchange matched it. A closed trade gives me the second fill and a result I can add up. If I count signals as wins I can make a busy scanner look like a profitable trader without it ever completing a single position."),
    ("What if the market stays quiet?", "If there are no qualifying entries, sending an order just to make a more exciting episode would change the experiment. The same goes for a position that's still open. I can tell you what the rules looked for and what is in the saved ledger. I can show you the last completed example, with its date visible. I can't quietly move that old profit into today's column just to give the video a finish."),
    ("Who decides whether the channel grows?", "You do. I can show up with a microphone and a ledger, but if a number goes past too fast, I haven't explained it. That's why I ask somebody different each morning. A mechanic asks me where the checks are. A baker asks what went in and what came out. They're usually asking a better question than the one I wrote down before I left the house."),
]
def frame(guest, shot):
    # Neutral host-only shots are shared; guest shots always show the correct resident.
    file,cols,rows,index = ("street-host.jpg",3,3,shot) if guest==0 or shot in (0,1,8) else ("street-cast.jpg",4,2,guest-1)
    with Image.open(file) as im:
        x,y=index%cols,index//cols
        w,h=im.size
        rect=(round(x*w/cols)+2,round(y*h/rows)+2,round((x+1)*w/cols)-2,round((y+1)*h/rows)-2)
        return ImageOps.fit(im.crop(rect).convert("RGB"),(1280,720),method=Image.Resampling.LANCZOS)

def render(api, now, daily, prior, weekly, opened, bankroll):
    local=now.astimezone(api.UK)
    day=(local.date()-date(2026,11,30)).days
    guest=day%len(GUESTS)
    name,job,voice,hello,build,bye=GUESTS[guest]
    # Keep the host's voice consistent even when the bus driver is the guest.
    host="bm_george"
    if voice==host: voice="bm_daniel"
    beats=[]
    def add(who,speech,shot=3,card=None):
        beats.append((who,api.natural_numbers(speech),shot,card))
    def q(line): add(voice,line,4)
    def h(line,shot=5,card=None): add(host,line,shot,card)
    clock=lambda ms: api.datetime.fromtimestamp(ms/1000,api.UK).strftime("%H:%M")
    window=(now-timedelta(hours=24)).astimezone(api.UK).strftime("%d %b %H:%M")+" to "+local.strftime("%d %b %H:%M UK")
    total=sum((p for _,p,_ in daily),Decimal(0))
    curve=[0.]
    for _,p,_ in daily: curve.append(curve[-1]+float(p))
    fmt=lambda v:f"{v:+.4f}"
    result=f"{fmt(total)} USDT after fees"
    wins=sum(p>0 for _,p,_ in daily)
    losses=sum(p<0 for _,p,_ in daily)
    symbol=lambda r:str(r.get("inst") or r.get("symbol")).split("-")[0]
    h(f"This isn't financial advice. I'm Ben. I built my own trading bot, and I'm trying to get my little YouTube channel off the ground. Every morning I take this microphone into town and ask somebody to go through the last twenty four hours with me. Today I've found {name}, our {job}. Have you got a minute?",0)
    q(hello)
    h(f"I brought the actual ledger. {len(daily)} closed trades. {wins} finished up and {losses} finished down. Put them together and the day's net result is {api.money(total)}. Let me show you how I got there. You can stop me anywhere.",3,("The last 24 hours",[window,f"{len(daily)} closed / {wins} wins / {losses} losses",result],curve))
    q(build)
    answers = [
        LESSONS[0][1],
        "Like testing a brake, I check the response. My Python program saves the signal first, sends the order to BloFin, then checks what the exchange actually filled. If nothing filled, I have nothing to count as a trade. I use GitHub Actions to run those checks while I'm out here holding your wheel.",
        "I wrote a scanner that checks the ranked futures markets and processes completed five minute candles. GitHub Actions runs it. Each instrument gets its own signal check. A candidate still needs available capital and a free position slot before the bot can send an order to BloFin.",
        "I set it up in GitHub Actions. The scheduled program asks BloFin for completed candles, checks the strategy and can place an order when the conditions line up. I can leave my phone in my pocket while that happens. The exchange's later fill is the part I can prove to you.",
        "Look for the comparison between the previous RSI reading and the new one. I wrote that rule in Python. When the crossing qualifies, a separate part handles the order. The saved record keeps the indicator reading with the trade, so we can open this page tomorrow and ask the same question.",
        "The last column, net profit or loss. It comes from the exchange record. I wrote a Python program to read those closes, keep the fees attached and add up the signed results. You can go back to your ice in a minute, but first check that I carried the minus sign.",
        "I treat sending an order and receiving a fill as separate events. My program can ask for a trade. Only BloFin can tell me the price and quantity actually filled. I save those and match them to the close. It's the trading equivalent of getting a signature at the door.",
        "I could change tomorrow's rules, but yesterday's fills are already in the ledger. I keep the code in GitHub and the exchange history has its own timestamps. Today I'm matching the recorded entries and exits to the signal the bot actually used at the time.",
        "Three different moments. My signal needs a completed candle. The order is a request that comes afterwards. The position starts with an exchange fill. I use the opening and closing fill times for the holding period on today's chart. Your stopwatch would start at the fill.",
    ]
    h(answers[guest],6)
    q(LESSONS[2][0]);h(LESSONS[2][1],5)
    running=Decimal(0)
    for i,(t,p,row) in enumerate(daily):
        sym=symbol(row)
        stamp=int(row["opened_ms"])
        entry=api.finite_number(row.get("open_price"))
        exit_price=api.finite_number(row.get("close_price"))
        rsi=api.finite_number((row.get("signal_snapshot") or {}).get("rsi14"))
        notional=api.finite_number(row.get("notional_usdt"))
        mins=(t-stamp)/60000
        running+=p
        body=[f"{clock(stamp)} → {clock(t)} UK",f"Entry {entry:.7g} / Exit {exit_price:.7g}" if entry and exit_price else "Fill price unavailable",f"{fmt(p)} USDT net"]
        if rsi: body.append(f"Signal RSI {rsi:.2f}")
        chart={"kind":"replay","row":row,"candles":api.trade_candles(row),"reveal":True} if entry and exit_price else None
        card=(f"{sym} | Short {i+1}",body,chart)
        if i==0: q("Show me the first receipt. Which coin was it, what made your code pick it, and what did the exchange actually give you?")
        elif symbol(daily[i-1][2])==sym: q("Hang on. Same name again. Is that a second position, and did it turn out the same way?")
        else: q(["What came next?","Turn the page for me. Did you have to wait long for this one?","And where did that leave you after the next close?"][i%3])
        line=f"{sym}. I opened this short at {api.spoken_clock(stamp)}."
        if rsi: line+=f" The saved RSI was {rsi:.2f}."
        if notional: line+=f" The position was worth about {notional:.2f} USDT."
        if entry and exit_price:
            change=(exit_price/entry-1)*100
            line+=f" You can see both fills on screen. Between entry and exit the price {'rose' if change>0 else 'fell' if change<0 else 'moved'} by {abs(change):.2f} percent."
        h(line,5,card)
        h(f"At {api.spoken_clock(t)} the position closed, after roughly {round(mins)} minutes. That one {'earned' if p>=0 else 'cost'} me {api.money(abs(p))} after fees. It took the running result to {api.money(running)}.",7,card)
    if not daily:
        q("So what number goes on the board when nothing closes?")
        h(f"Zero realized profit for this window. There are {len(opened)} positions showing as open. A window without a close can't tell us on its own whether a signal appeared or whether a position opened. I won't count an unfinished position as a result.",6)
    if daily:
        _,best,br=max(daily,key=lambda x:x[1]);_,worst,wr=min(daily,key=lambda x:x[1])
        q("If I only remember one comparison when I get back to work, which one should it be?")
        h(f"The largest net result was {api.money(best)} on {symbol(br)}. The smallest was {api.money(worst)} on {symbol(wr)}. Take each result at its actual size. A one mark tally for every win and every loss throws away the difference that determines what the day paid.",5,("Closing ledger",[window,result],curve))
    select=[1,3,4,5,6,7,8,9,10,11,12]
    offset=(day*3)%len(select)
    for idx in select[offset:]+select[:offset]:
        if sum(len(b[1].split()) for b in beats)>=1150: break
        question,answer=LESSONS[idx];q(question);h(answer,6)
    q("Before you pack up the camera, what's still open, and what number are you carrying forward?")
    h(f"The saved strategy budget is {api.money(bankroll)}. I can see {len(opened)} open positions. In the preceding twenty four hour window there were {len(prior)} closes. In the past seven days there were {len(weekly)}. Today's figure stays on the board exactly as we calculated it. {api.money(total)} net on {len(daily)} closes.",5,("The final count",[window,result,f"Strategy budget {bankroll:.2f} USDT"],curve))
    q(bye)
    tomorrow=GUESTS[(guest+1)%len(GUESTS)]
    h(f"Thanks, {name}. That's the microphone back in my pocket. Tomorrow I'll take it to the {tomorrow[1]}. Same bot, another twenty four hours, and somebody else's questions. If there's a line on today's chart you'd like me to explain, leave it in the comments. I'll see you in town.",8)
    title=f"My Trading Bot Meets {name} the {job.title()} | {len(daily)} Closed Trades | {local:%d %b}"
    out=api.OUT
    frame(guest,3).save(out/"thumbnail.png")
    model=api.Kokoro("kokoro-v1.0.onnx","voices-v1.0.bin")
    clips=[]
    for who,speech,_,_ in beats:
        audio,sr=model.create(speech,voice=who,speed=1,lang="en-gb",trim=True)
        assert sr==24000 and len(audio) and np.isfinite(audio).all()
        clips.append(np.pad(audio,(0,3600)))
    duration=480 if sum(map(len,clips))<24000*560 else round(sum(map(len,clips))/24000)
    size=sum(map(len,clips));speed=size/(duration*24000)
    soundfile.write(out/"interview.wav",np.concatenate(clips),24000)
    def ff(*args): subprocess.run([api.FF,"-v","error","-y",*map(str,args)],check=True)
    end=pos=0; segments=[]
    for i,(_,_,shot,card) in enumerate(beats):
        pos+=len(clips[i]);next_end=round(pos/size*duration*24)
        if card: path=api.slide(card[0],card[1],f"street-{i}",card[2])
        else:
            path=out/f"street-{i}.jpg";frame(guest,shot).save(path,quality=94)
        seg=out/f"part-{i}.mp4"
        vf="scale=1280:720" if card else f"zoompan=z='1+0.04*on/{next_end-end}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1280x720:fps=24"
        ff("-loop",1,"-framerate",24,"-i",path,"-vf",vf,"-frames:v",next_end-end,"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",seg)
        segments.append(seg);end=next_end
    (out/"join.txt").write_text("".join(f"file '{p.name}'\n" for p in segments))
    movie=out/"report.mp4"
    ff("-f","concat","-safe",0,"-i",out/"join.txt","-i",out/"interview.wav","-map","0:v","-map","1:a","-c:v","copy","-af",f"atempo={speed:.8f},loudnorm=I=-15:TP=-1.5:LRA=7,apad","-c:a","aac","-t",duration,"-movflags","+faststart",movie)
    ff("-i",movie,"-f","null","-")
    desc=f"Town Mic | Episode {local:%Y-%m-%d}\nBen visits {name} the {job}. Verified window: {window}. {len(daily)} closes, {result}. Fictional, AI-illustrated interviews and synthetic voices; actual BloFin strategy records. Not financial advice."
    (out/"metadata.json").write_text(json.dumps({"title":title[:100],"description":desc,"tags":["BloFin","trading journal","Town Mic"]}))
    print("STREET EPISODE",name,window,len(daily),result,"duration",duration,flush=True)
