"""A provisional timeline/<film>.json (same schema as narrate.py) from word counts, for building scenes and style
frames before the voice exists. Daniel at speed 1.08 reads about 2.9 words per second; sentence ends add a pause.
narrate.py overwrites this file with the real word timings once the narration is synthesised.

    python3 film/estimate_timeline.py s56
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, WPS, STOP = 30, 2.9, 0.32
SENT = re.compile(r"\S.*?(?:[.!?](?=\s|$)|$)\s*", re.S)

film = sys.argv[1]
S = json.load(open(os.path.join(HERE, "scripts", f"{film}.json")))
t = S.get("lead", 3.2)
blocks, words, cues = [], [], []
for b in S["blocks"]:
    t0 = t
    for txt, say in zip(SENT.findall(b["text"]), SENT.findall(b["say"])):
        s0 = t
        for w in say.split():
            d = max(0.18, len(w) * 0.055) * (2.9 / WPS)
            words.append({"block": b["id"], "w": w, "s": round(t, 3), "e": round(t + d, 3),
                          "f0": int(round(t * FPS)), "f1": int(round((t + d) * FPS))})
            t += d + 0.06
            if w[-1] in ",:;":
                t += 0.12
        cues.append({"block": b["id"], "t": round(s0, 3), "end": round(t, 3), "text": txt.strip()})
        t += STOP
    t -= STOP
    blocks.append({"id": b["id"], "shot": b.get("shot"), "at": round(t0, 3), "speech_end": round(t, 3),
                   "audio": f"audio/{film}/{b['id']}.mp3", "f0": int(round(t0 * FPS)), "f1": int(round(t * FPS))})
    t += b.get("gap", S.get("gap", 0.75))
total = t - S["blocks"][-1].get("gap", S.get("gap", 0.75)) + S.get("tail", 4.5)
tl = {"film": film, "title": S.get("title"), "kicker": S.get("kicker"), "fps": FPS, "seconds": round(total, 3),
      "frames": int(round(total * FPS)), "estimated": True, "blocks": blocks, "words": words, "cues": cues}
json.dump(tl, open(os.path.join(HERE, "timeline", f"{film}.json"), "w"), indent=0)
print(f"ESTIMATED timeline {film}: {total:.1f} s, {tl['frames']} frames, {len(words)} words")
for b in blocks:
    print(f"  {b['id']:4s} {b['at']:6.2f} -> {b['speech_end']:6.2f}  {b['shot']}")
