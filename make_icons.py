"""Builds the Android launcher icons, splash images and the Play Store icon from art_src/appicon.png."""
import os
from PIL import Image, ImageDraw

SRC = Image.open('art_src/appicon.png').convert('RGBA')
RES = 'mobile/android/app/src/main/res'
LEGACY = {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192}
FORE = {'mdpi': 108, 'hdpi': 162, 'xhdpi': 216, 'xxhdpi': 324, 'xxxhdpi': 432}

def rounded(img, radius_ratio=0.22):
    w, h = img.size
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=int(w * radius_ratio), fill=255)
    out = img.copy(); out.putalpha(m); return out

def circle(img):
    w, h = img.size
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).ellipse([0, 0, w - 1, h - 1], fill=255)
    out = img.copy(); out.putalpha(m); return out

for d, px in LEGACY.items():
    big = SRC.resize((px * 4, px * 4), Image.LANCZOS)
    rounded(big).resize((px, px), Image.LANCZOS).save(f'{RES}/mipmap-{d}/ic_launcher.png')
    circle(big).resize((px, px), Image.LANCZOS).save(f'{RES}/mipmap-{d}/ic_launcher_round.png')
for d, px in FORE.items():
    # the whole square artwork as the adaptive foreground: the launcher mask keeps the centre, where the book is
    SRC.resize((px, px), Image.LANCZOS).save(f'{RES}/mipmap-{d}/ic_launcher_foreground.png')
open(f'{RES}/values/ic_launcher_background.xml', 'w', encoding='utf-8').write(
    '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">#FF6B35</color>\n</resources>\n')

# splash: warm cream page with the rounded icon in the middle (keeps every existing file's size)
n = 0
for root, _, files in os.walk(RES):
    for f in files:
        if f != 'splash.png':
            continue
        path = os.path.join(root, f)
        w, h = Image.open(path).size
        bg = Image.new('RGBA', (w, h), (255, 244, 220, 255))
        side = int(min(w, h) * 0.34)
        icon = rounded(SRC.resize((side, side), Image.LANCZOS))
        bg.alpha_composite(icon, ((w - side) // 2, (h - side) // 2))
        bg.convert('RGB').save(path)
        n += 1

os.makedirs('play-store', exist_ok=True)
SRC.convert('RGB').resize((512, 512), Image.LANCZOS).save('play-store/icon-512.png')
print('launcher icons done, splash images', n)
