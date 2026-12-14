import json
from PIL import Image, ImageDraw, ImageFont
P = json.load(open('/tmp/cj/pts.json')); F = '/usr/share/fonts/opentype/inter/'
ft, fs, fb, fr, fi = (ImageFont.truetype(F + n, s) for n, s in (('Inter-SemiBold.otf', 42), ('Inter-Regular.otf', 27),
                                                                 ('Inter-SemiBold.otf', 32), ('Inter-Regular.otf', 27), ('Inter-SemiBold.otf', 28)))
GOLD, INK, BOX, BG, DIM = (240, 196, 110), (236, 232, 224), (22, 23, 27), (23, 24, 26), (160, 160, 168)
ex = Image.open('/tmp/cj/exploded.png').convert('RGB').crop((0, 120, 1200, 860)); EXY = 120
cut = Image.open('/tmp/cj/cut.png').convert('RGB')
W = 1200; T1, T2 = 120, 178
H = T1 + ex.height + T2 + cut.height + 40
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
def wrap(text, font, width):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) <= width: cur = t
        else: lines.append(cur); cur = w
    return lines + [cur]
def callout(n, head, sub, box_xy, pt, width=470):
    lines = wrap(sub, fr, width - 32); h = 18 + 40 + 36*len(lines) + 8
    bx, by = box_xy; w = width; cx, cy = pt
    ax, ay = (bx, by + h/2) if cx < bx else (bx + w, by + h/2)
    if bx <= cx <= bx + w: ax, ay = cx, (by + h if cy > by + h else by)
    d.line([ax, ay, cx, cy], fill=GOLD, width=3); d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], outline=GOLD, width=3)
    d.rounded_rectangle([bx, by, bx + w, by + h], 14, fill=BOX, outline=GOLD, width=2)
    d.text((bx + 16, by + 12), (f'{n}   ' if n else '') + head, font=fb, fill=GOLD)
    for i, l in enumerate(lines): d.text((bx + 16, by + 56 + 36*i), l, font=fr, fill=INK)
    return h
# ---- top: exploded
d.text((40, 26), 'How the neck goes into the collar', font=ft, fill=INK)
d.text((40, 80), 'Put it together in number order, from the bottom up.', font=fs, fill=DIM)
im.paste(ex, (0, T1))
def ept(k): x, y = P['exploded'][k]; return (x, y - EXY + T1)
callout('3', 'Turntable ring', 'slide it down over the neck, then glue it onto the top of the collar', (690, T1 + 20), ept('ring'))
callout('2', 'Neck', 'stands on the base, with its flat side to the front', (690, T1 + 230), ept('neck'))
callout('1', 'Turntable base', 'glue it into the hole in the top ring, ridges up', (690, T1 + 420), ept('base'))
callout('', 'Collar', 'its top ring has the hole', (690, T1 + 610), ept('collar'))
# ---- bottom: section
y0 = T1 + ex.height
d.line([40, y0 + 10, W - 40, y0 + 10], fill=(48, 49, 54), width=2)
d.text((40, y0 + 34), "Why it can't come out", font=ft, fill=INK)
d.text((40, y0 + 88), 'Cut through the middle, seen from the front. All the printed parts are black;', font=fs, fill=DIM)
d.text((40, y0 + 120), 'the greys just tell them apart.', font=fs, fill=DIM)
ys = y0 + T2; im.paste(cut, (0, ys))
def cpt(k): x, y = P['cut'][k]; return (x, y + ys)
def tag(k, text, fill):
    x, y = cpt(k); w = d.textlength(text, font=fi); d.text((x - w/2, y - 17), text, font=fi, fill=fill)
tag('neck_t', 'Neck', INK); x_, y_ = cpt('foot_t'); w_ = d.textlength("Neck's foot", font=fi); d.text((x_ - w_/2, y_ - 21), "Neck's foot", font=fi, fill=INK); tag('ring_t', 'Ring', (24, 26, 30))
tag('base_t', 'Turntable base', (30, 28, 26)); tag('collar_t', 'Collar', (52, 40, 22))
callout('', "The ring's lip", "sits over the neck's foot. Once the ring is glued down, the neck can turn but it can't lift out.",
        (620, ys + 16), cpt('lip'), width=540)
im.save('/home/claude/robot/stand2/collar-neck-joint.png'); print(im.size)
