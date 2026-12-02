"""Remove the loud static burst Gemini TTS sometimes appends after the speech, and fade clip edges.
usage: python clean_audio.py AUDIO_DIR [--dry]
"""
import sys, os, json, array
import miniaudio, lameenc

RATE = 24000
W = 240  # 10 ms windows

def clean_tail(a):
    """a: array('h'). Returns (cleaned array, cut_flag)."""
    n = len(a)
    if n < W * 10: return a, False
    pk = max(abs(x) for x in a) or 1
    wins = [max(abs(x) for x in a[i:i + W]) / pk for i in range(0, n - W + 1, W)]
    cut = None
    # search the last 600 ms for: a quiet gap (>=40 ms under 4%) followed by a very loud burst (>=85%)
    start = max(0, len(wins) - 60)
    for g in range(len(wins) - 1, start, -1):
        if all(w < .04 for w in wins[g - 3:g + 1]) and any(w >= .85 for w in wins[g + 1:]):
            # walk back to the beginning of the quiet gap
            s = g
            while s > start and wins[s - 1] < .04: s -= 1
            cut = (s + 3) * W  # keep 30 ms of the gap
            break
    out = array.array('h', a[:cut] if cut else a)
    # drop a short isolated click (<=60 ms) that comes after >=80 ms of quiet at the very end
    wins = [max(abs(x) for x in out[i:i + W]) / pk for i in range(0, len(out) - W + 1, W)]
    j = len(wins) - 1
    while j > 0 and wins[j] < .03: j -= 1
    b = j
    while b > 0 and wins[b] >= .03: b -= 1
    q = b
    while q > 0 and wins[q] < .03: q -= 1
    if 0 < j - b <= 6 and b - q >= 8 and j >= len(wins) - 30:
        out = array.array('h', out[:(q + 5) * W]); cut = cut or len(out)
    # fade in 8 ms, fade out 30 ms (removes clicks)
    fi, fo = int(.008 * RATE), int(.03 * RATE)
    for i in range(min(fi, len(out))): out[i] = int(out[i] * i / fi)
    for i in range(min(fo, len(out))): out[-1 - i] = int(out[-1 - i] * i / fo)
    return out, cut is not None

def enc(a):
    e = lameenc.Encoder(); e.set_bit_rate(40); e.set_in_sample_rate(RATE); e.set_channels(1); e.set_quality(2)
    return bytes(e.encode(a.tobytes())) + bytes(e.flush())

if __name__ == "__main__":
    d = sys.argv[1]; dry = "--dry" in sys.argv
    man = json.load(open(os.path.join(d, "manifest.json"), encoding="utf-8"))
    files = sorted(set(man.values())); fixed = 0
    for fn in files:
        p = os.path.join(d, fn)
        dec = miniaudio.decode_file(p, output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=RATE)
        a = array.array('h', dec.samples)
        out, was = clean_tail(a)
        if was: fixed += 1
        if not dry: open(p, "wb").write(enc(out))
    print(f"clips: {len(files)}, static removed from: {fixed}", "(dry run)" if dry else "")
