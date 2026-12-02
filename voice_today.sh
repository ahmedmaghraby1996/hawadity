#!/usr/bin/env bash
# Waits for the Gemini daily quota to reset (midnight Pacific), then records everything still missing.
# Needs GKEY in the environment (passed on the command line, never stored here).
# usage: GKEY=... bash voice_today.sh SCRATCH_DIR
SP="$1"; cd "$(dirname "$0")" || exit 1
export MODEL=gemini-3.8-flash-tts PYTHONIOENCODING=utf-8
python - <<'EOF'
import datetime, time
now = datetime.datetime.now(datetime.timezone.utc)
reset = now.replace(hour=8, minute=4, second=0, microsecond=0)   # 00:04 Pacific (PST = UTC-8)
if reset <= now: reset += datetime.timedelta(days=1)
wait = (reset - now).total_seconds()
if 0 < wait < 24 * 3600:
    print(f"waiting {wait/60:.0f} min for the quota to reset", flush=True)
    time.sleep(wait)
EOF
echo "== 13 leftover old clips"
python - <<'EOF'
import json, os, shutil
left = json.load(open('voice_redo_left.json', encoding='utf-8'))
man = json.load(open('audio/manifest.json', encoding='utf-8'))
os.makedirs('audio_old', exist_ok=True)
for t in left:
    f = man.pop(t, None)
    if f and os.path.exists('audio/' + f): shutil.move('audio/' + f, 'audio_old/' + f)
json.dump(man, open('audio/manifest.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('removed', len(left))
EOF
python "$SP/gen_batch.py" voice_redo_left.json audio --batch 1 --limit-batches 20 | tail -2
echo "== new sentences"
python "$SP/gen_batch.py" voice_new.json audio --batch 10 --limit-batches 25 | tail -2
echo "== sentence pieces without the name"
python "$SP/gen_batch.py" voice_parts.json audio --batch 10 --limit-batches 30 | tail -2
echo "== names"
python "$SP/gen_batch.py" voice_names_say.json audio_names --batch 10 --limit-batches 20 | tail -2
python voice_merge_names.py
# put back any old clip that could not be re-recorded, so nothing is left silent
python - <<'EOF'
import json, os, shutil
left = json.load(open('voice_redo_left.json', encoding='utf-8'))
man = json.load(open('audio/manifest.json', encoding='utf-8'))
import hashlib
back = 0
for t in left:
    if t in man: continue
    f = hashlib.sha1(t.encode('utf-8')).hexdigest()[:12] + '.mp3'
    if os.path.exists('audio_old/' + f): shutil.move('audio_old/' + f, 'audio/' + f); man[t] = f; back += 1
json.dump(man, open('audio/manifest.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('old clips put back', back, 'manifest', len(man))
EOF
echo "VOICE ALL DONE"
