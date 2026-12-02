"""Builds today's voice lists from the captured sentences.
usage: python voice_plan.py captured.json
Writes:
  voice_new.json    - sentences/templates (with §) that have no clip yet (full sentences, expanded later to 6 names)
  voice_parts.json  - pieces of name sentences without the name (app plays: name clip + piece)
  voice_names_say.json - names to speak (spoken text with diacritics)
"""
import json, re, sys
NAMES6 = ["عمر", "سلمى", "ياسين", "ليلى", "آدم", "نور"]
SPLIT = re.compile(r'^[\s،,.!؟?:؛…«»"\'-]+')   # same cleaning as namePart() in index.html
DYN = [r"^حارة §", r"^في .*، § (قابل|قابلت) (قطة|فيل|سلحفاة|بطة)", r"^§ (قال|قالت): (متخافش|تعالى نتشارك|تعالى أوصّلك|كل حاجة هتبقى)"]

cap = json.load(open(sys.argv[1], encoding='utf-8'))
man = json.load(open('audio/manifest.json', encoding='utf-8'))
tpl = [t for t in cap if not any(re.search(d, t) for d in DYN)]

new = []
for t in tpl:
    exp = [t.replace('§', n) for n in NAMES6] if '§' in t else [t]
    if any(e not in man for e in exp):
        new.append(t)
parts = []
for t in tpl:
    if '§' not in t:
        continue
    for p in t.split('§'):
        p = SPLIT.sub('', p).strip()
        if p and p not in man and p not in parts:
            parts.append(p)
names = json.load(open('voice_names.json', encoding='utf-8'))
names_say = [say for key, say in names if ('§n:' + key) not in man]
json.dump(new, open('voice_new.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
json.dump(parts, open('voice_parts.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
json.dump(names_say, open('voice_names_say.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
clips_new = sum(6 if '§' in t else 1 for t in new)
print(f"new templates {len(new)} -> clips {clips_new} (~{-(-clips_new // 10)} requests)")
print(f"name-free parts {len(parts)} (~{-(-len(parts) // 10)} requests)")
print(f"names {len(names_say)} (~{-(-len(names_say) // 10)} requests)")
