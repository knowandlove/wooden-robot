import json
from PIL import Image, ImageDraw, ImageFont
P = json.load(open('/tmp/s10_pts.json')); F = '/usr/share/fonts/opentype/inter/'
fb, fr, ft = (ImageFont.truetype(F + n, s) for n, s in (('Inter-SemiBold.otf', 25), ('Inter-Regular.otf', 22), ('Inter-SemiBold.otf', 30)))
GOLD, INK, BOX = (240, 196, 110), (236, 232, 224), (22, 23, 27)
im = Image.open('/tmp/s10_raw.png').convert('RGB'); d = ImageDraw.Draw(im)
d.rectangle([0, 0, im.width, 44], fill=(28, 29, 33))
title = 'Camera mount, seen from behind and below'; tw = d.textlength(title, font=ft)
d.rounded_rectangle([18, 14, 46 + tw, 64], 10, fill=BOX); d.text((32, 22), title, font=ft, fill=INK)
for n, head, sub, (bx, by), pt in [
        (1, 'Shelf', 'the camera sits on it, tilted with the screen', (24, 180), P['shelf']),
        (2, 'Thumbscrew', 'comes up through the shelf into the camera', (480, 590), P['knob']),
        (3, 'Your top screw', "the case's top middle screw holds the leg", (60, 680), P['leg'])]:
    w = max(d.textlength(f'{n}  {head}', font=fb), d.textlength(sub, font=fr)) + 30; h = 78
    cx, cy = pt; ax = bx if abs(cx - bx) < abs(cx - (bx + w)) else bx + w; ay = by + h/2
    if bx <= cx <= bx + w: ax, ay = cx, (by if cy < by else by + h)
    d.line([ax, ay, cx, cy], fill=GOLD, width=3); d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], outline=GOLD, width=3)
    d.rounded_rectangle([bx, by, bx + w, by + h], 12, fill=BOX, outline=GOLD, width=2)
    d.text((bx + 15, by + 10), f'{n}  {head}', font=fb, fill=GOLD); d.text((bx + 15, by + 43), sub, font=fr, fill=INK)
im.save('/home/claude/robot/stand2/camera-mount.png'); print(im.size)
