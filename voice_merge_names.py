"""Moves the recorded names from audio_names/ into audio/ under keys '§n:<name>' (the app looks them up there)."""
import json, os, shutil
names = json.load(open('voice_names.json', encoding='utf-8'))
nm = json.load(open('audio_names/manifest.json', encoding='utf-8')) if os.path.exists('audio_names/manifest.json') else {}
man = json.load(open('audio/manifest.json', encoding='utf-8'))
n = 0
for key, say in names:
    f = nm.get(say)
    if not f or not os.path.exists('audio_names/' + f):
        continue
    shutil.copy('audio_names/' + f, 'audio/n_' + f)
    man['§n:' + key] = 'n_' + f
    n += 1
json.dump(man, open('audio/manifest.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('names merged', n, 'manifest', len(man))
