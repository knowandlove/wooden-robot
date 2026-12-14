"""Label the two close-ups and put them side by side."""
import json
from PIL import Image, ImageDraw, ImageFont
P = json.load(open('/tmp/s8_pts.json'))
F = '/usr/share/fonts/opentype/inter/'
fb, fr, ft = (ImageFont.truetype(F + n, s) for n, s in (('Inter-SemiBold.otf', 25), ('Inter-Regular.otf', 22), ('Inter-SemiBold.otf', 30)))
GOLD, INK, BOX = (240, 196, 110), (236, 232, 224), (22, 23, 27)

def panel(img, title, labels):
    im = Image.open(img).convert('RGB'); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.width, 44], fill=(28, 29, 33)); d.text((20, 18), 'drag to turn', fill=(28, 29, 33))
    tw = d.textlength(title, font=ft); d.rounded_rectangle([18, 14, 46 + tw, 64], 10, fill=BOX); d.text((32, 22), title, font=ft, fill=INK)
    for n, head, sub, (bx, by), pt in labels:
        w = max(d.textlength(f'{n}  {head}', font=fb), d.textlength(sub, font=fr)) + 30; h = 78
        cx, cy = pt; ax = bx if abs(cx - bx) < abs(cx - (bx + w)) else bx + w; ay = by + h/2
        if bx <= cx <= bx + w: ax, ay = cx, (by if cy < by else by + h)
        d.line([ax, ay, cx, cy], fill=GOLD, width=3); d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], outline=GOLD, width=3)
        d.rounded_rectangle([bx, by, bx + w, by + h], 12, fill=BOX, outline=GOLD, width=2)
        d.text((bx + 15, by + 10), f'{n}  {head}', font=fb, fill=GOLD); d.text((bx + 15, by + 43), sub, font=fr, fill=INK)
    return im

A = P['brk']; B = P['nk']
a = panel('/tmp/s8_brk.png', 'On the back of your screen case', [
    (1, 'Screw', "your case's bottom middle screw", (590, 640), A['screw']),
    (2, 'Hidden lip', "tucks under the case's bottom edge", (24, 660), A['lip']),
    (3, 'Dovetail', 'slides down into the neck', (600, 150), A['tongue']),
    (4, 'Magnet', 'snaps it into place', (60, 190), A['magnet'])])
b = panel('/tmp/s8_nk.png', 'On the neck (screen taken off)', [
    (5, 'Slot', 'the dovetail slides down in here', (24, 96), B['slot']),
    (6, 'Magnet', 'meets the one in the bracket', (620, 96), B['magnet']),
    (7, 'Turntable ring', 'clicks every 15°, stops at 90°', (600, 768), B['ring']),
    (8, 'Front dot', 'points straight ahead', (24, 768), B['dot'])])
out = Image.new('RGB', (a.width + b.width + 12, a.height), (14, 15, 18)); out.paste(a, (0, 0)); out.paste(b, (a.width + 12, 0))
out.save('/home/claude/robot/stand2/swivel-connection.png'); print(out.size)
