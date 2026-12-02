"""Batch TTS: ~8 sentences per request, split automatically at the pauses.
usage: GKEY=... MODEL=gemini-3.8-flash-tts python gen_batch.py texts.json OUTDIR [--limit-batches N] [--batch 8]
Resumes: skips sentences already in OUTDIR/manifest.json.
"""
import os, sys, json, base64, hashlib, time, urllib.request, urllib.error, array
import lameenc

key = os.environ["GKEY"]
MODEL = os.environ.get("MODEL", "gemini-3.8-flash-tts")
VOICE = "Kore"
TAG = "[Egyptian Arabic accent, warm, gentle] "
SEP = "\n\n"  # "[long pause]" made the model stop reading early
NAMES = ["عمر", "سلمى", "ياسين", "ليلى", "آدم", "نور"]
RATE = 24000
args = sys.argv[1:]
TEXTS, OUT = args[0], args[1]
LIMIT = int(args[args.index("--limit-batches") + 1]) if "--limit-batches" in args else 10**9
BATCH = int(args[args.index("--batch") + 1]) if "--batch" in args else 8
os.makedirs(OUT, exist_ok=True)
mpath = os.path.join(OUT, "manifest.json")
manifest = json.load(open(mpath, encoding="utf-8")) if os.path.exists(mpath) else {}

jobs = []
for t in json.load(open(TEXTS, encoding="utf-8")):
    jobs += [t.replace("§", n) for n in NAMES] if "§" in t else [t]
jobs = [j for j in dict.fromkeys(jobs) if j not in manifest]
print("remaining sentences:", len(jobs), flush=True)

def synth(text):
    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE}}}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
                                 data=json.dumps(body).encode(), headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.load(r)
    return base64.b64decode(d["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])

def frames_rms(pcm, fr=480):  # 20 ms frames
    a = array.array("h", pcm[: len(pcm) // 2 * 2])
    out = []
    for i in range(0, len(a), fr):
        seg = a[i:i + fr]
        out.append((sum(x * x for x in seg) / max(1, len(seg))) ** .5)
    return out

def split(pcm, texts):
    """Cut at the silence closest to where each sentence should end (by text length); then sanity-check."""
    n = len(texts)
    rms = frames_rms(pcm)
    peak = sorted(rms)[int(len(rms) * .95)] or 1
    thr = peak * 0.06
    runs, start = [], None
    for i, v in enumerate(rms + [0, 0]):
        if v < thr and start is None: start = i
        if v >= thr and start is not None:
            if i - start >= 10: runs.append((start, i))   # >= 200 ms
            start = None
    speech = [i for i, v in enumerate(rms) if v >= thr]
    if not speech: return None
    first, last = speech[0], speech[-1]
    cands = [r for r in runs if r[0] > first and r[1] < last]
    if len(cands) < n - 1: return None
    tot = sum(len(t) for t in texts); span = last - first; cum = 0; cuts = []; lo = first
    for k in range(n - 1):
        cum += len(texts[k]); exp = first + cum / tot * span
        best = None
        for r in cands:
            if r[0] <= lo or r in cuts: continue
            mid = (r[0] + r[1]) / 2
            score = (r[1] - r[0]) * 1.5 - abs(mid - exp)
            if best is None or score > best[0]: best = (score, r)
        if best is None: return None
        cuts.append(best[1]); lo = best[1][1]
    bounds, prev = [], first
    for a_, b_ in cuts:
        bounds.append((prev, a_)); prev = b_
    bounds.append((prev, last + 1))
    tot_fr = sum(b_ - a_ for a_, b_ in bounds)
    for (a_, b_), t in zip(bounds, texts):
        e = len(t) / tot * tot_fr
        if not (0.5 * e - 6 <= (b_ - a_) <= 1.7 * e + 12): return None
    pad = 5  # 100 ms
    return [pcm[max(0, a_ - pad) * 960:(b_ + pad) * 960] for a_, b_ in bounds]

def to_mp3(pcm):
    enc = lameenc.Encoder(); enc.set_bit_rate(40); enc.set_in_sample_rate(RATE); enc.set_channels(1); enc.set_quality(2)
    return bytes(enc.encode(pcm)) + bytes(enc.flush())

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clean_audio import clean_tail
def save(text, pcm):
    fn = hashlib.sha1(text.encode("utf-8")).hexdigest()[:12] + ".mp3"
    a, _ = clean_tail(array.array("h", pcm[: len(pcm) // 2 * 2]))
    open(os.path.join(OUT, fn), "wb").write(to_mp3(a.tobytes()))
    manifest[text] = fn

def call(text):
    delay = 10
    for _ in range(6):
        try:
            return synth(text)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "ignore")
            if e.code == 429 and "per_day" in body:
                print("DAILY QUOTA REACHED - stopping", flush=True); raise SystemExit(2)
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(delay); delay = min(delay * 2, 90); continue
            print("HTTP", e.code, body[:150], flush=True); return None
        except Exception as e:
            print("ERR", type(e).__name__, str(e)[:100], flush=True); time.sleep(delay)
    return None

requests_used = 0
def do_batch(texts, depth=0):
    global requests_used
    if requests_used >= LIMIT: return
    pcm = call(TAG + SEP.join(texts)); requests_used += 1
    if pcm is None: print("FAILED batch of", len(texts), flush=True); return
    if os.environ.get("DEBUG"):
        import wave
        with wave.open(os.path.join(OUT, "_last_batch.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(pcm)
        json.dump(texts, open(os.path.join(OUT, "_last_texts.json"), "w", encoding="utf-8"), ensure_ascii=False)
    parts = split(pcm, texts) if len(texts) > 1 else [pcm]
    if parts is None:
        print(f"split failed for {len(texts)} -> halving", flush=True)
        if len(texts) == 1: return
        h = len(texts) // 2
        do_batch(texts[:h], depth + 1); do_batch(texts[h:], depth + 1); return
    for t, p in zip(texts, parts): save(t, p)
    json.dump(manifest, open(mpath, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"ok {len(texts)} (total done {len(manifest)}, requests {requests_used})", flush=True)

for i in range(0, len(jobs), BATCH):
    if requests_used >= LIMIT: break
    do_batch(jobs[i:i + BATCH])
json.dump(manifest, open(mpath, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("DONE manifest:", len(manifest), "requests:", requests_used, flush=True)
