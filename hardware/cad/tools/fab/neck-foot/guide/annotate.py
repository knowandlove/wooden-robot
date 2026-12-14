import json, math
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/robot/fab/neck-foot/guide/'; J = json.load(open(D + '../foot.json')); m = J['meta']; P = json.load(open(D + 'pts.json')); SEC = json.load(open(D + '../section.json'))
F = '/usr/share/fonts/opentype/inter/'
def font(n, s): return ImageFont.truetype(F + n, s)
ft, fh, fr, fd, fs = font('Inter-SemiBold.otf', 44), font('Inter-SemiBold.otf', 30), font('Inter-Regular.otf', 25), font('Inter-SemiBold.otf', 23), font('Inter-Regular.otf', 21)
GOLD, INK, DIM, BG = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26)
WOOD, WOOD2, EDGE, FOOT, RING, ALU = (222, 196, 150), (207, 180, 134), (74, 54, 38), (78, 81, 89), (112, 116, 126), (150, 153, 160)
CW, RH, TOP, CROP = 800, 540, 118, 30
W, H = 2*CW, TOP + 2*RH + 70
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
def wrap(text, f, width):
    out, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: out.append(cur); cur = w
    return out + [cur]
def plate(x0, y0, x1, y1):
    global im, d
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(ov).rounded_rectangle([x0, y0, x1, y1], 8, fill=(23, 24, 26, 205))
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB'); d = ImageDraw.Draw(im)
d.text((40, 24), "The neck's foot: a ring that screws on", font=ft, fill=INK)
d.text((40, 78), 'A quick test before the long neck print. The ring is the real one. The short foot is only for testing.', font=fr, fill=DIM)
CARD = Image.open(D + 'open.png').convert('RGB').getpixel((6, 300))
O = {}
for k, cx, cy, cap in (('parts', 0, 0, 'What prints'), ('open', 0, 1, 'On the top: foot up from below, ring down from above')):
    ox, oy = cx*CW, TOP + cy*(RH + 8)
    im.paste(Image.open(D + k + '.png').convert('RGB').crop((0, CROP, CW, CROP + RH)), (ox, oy)); O[k] = (ox, oy - CROP, cap)
d = ImageDraw.Draw(im)

# ---- true cut through the middle, right-hand side only: radius to the right, height up ----
S = 4; sc = 19.0; PW, PH = CW, RH
pl = Image.new('RGB', (PW*S, PH*S), CARD); pd = ImageDraw.Draw(pl)
R0, Y0 = 35.0, 45.5                                                           # left edge (radius) and bottom (height) of the drawing, mm
def px(r, y): return ((250 + (r - R0)*sc)*S, (PH - 30 - (y - Y0)*sc)*S)
def poly(pts, fill, outline=None): pd.polygon([px(r, y) for r, y in pts], fill=fill, outline=outline)
zn = m['zn']; xy = math.sqrt(65.0**2 - zn**2)                                   # Yoga's edge in this cut
poly([(R0 - 1, Y0 - 1), (xy, Y0 - 1), (xy, 48.6 - 0.8), (xy - 0.8, 48.6), (R0 - 1, 48.6)], ALU)
for q in SEC['wood']:
    if sum(p[0] for p in q)/len(q) > 0:
        poly([(r, y) for r, y in q if True], WOOD)
pd.rectangle([px(44.5, 51.6 + 2.54)[0], px(44.5, 51.6 + 2.54)[1] - S, px(60, 51.6 + 2.54)[0], px(44.5, 51.6 + 2.54)[1] + S], fill=EDGE)     # the glue line between the two layers
for key, col in (('foot', FOOT), ('ring', RING)):
    for q in SEC[key]:
        if sum(p[0] for p in q)/len(q) > 0: poly(q, col)
pl = pl.resize((PW, PH), Image.LANCZOS); im.paste(pl, (CW, TOP)); d = ImageDraw.Draw(im)
def spx(r, y): a = px(r, y); return (CW + a[0]/S, TOP + a[1]/S)
def lab(lines, tx, ty, target, side='r'):
    tw = max(d.textlength(t, font=fs) for t in lines)
    for j, t in enumerate(lines): d.text((CW + tx, TOP + ty + j*26), t, font=fs, fill=INK)
    sx = CW + tx + tw + 8 if side == 'r' else CW + tx - 8; sy = TOP + ty + 13*len(lines)
    d.line([sx, sy, target[0], target[1]], fill=GOLD, width=2); d.ellipse([target[0] - 4, target[1] - 4, target[0] + 4, target[1] + 4], outline=GOLD, width=2)
d.text((CW + 40, TOP + 16), 'Cut through one side', font=fd, fill=GOLD)
lab(['Ring'], 660, 70, spx(49.5, 61.0), 'l')
lab(['Wood top,', 'gripped'], 660, 200, spx(53.0, 54.2), 'l')
lab(['Thread'], 40, 110, spx(43.6, 59.6))
lab(['Foot of', 'the neck'], 40, 200, spx(41.5, 55.0))
lab(['Thin flange', 'under the wood'], 40, 300, spx(47.0, 50.6))
lab(['Yoga, 1 mm', 'below'], 40, 410, spx(42.0, 47.4))
for k, (ox, oy, cap) in O.items():
    plate(ox + 30, oy + CROP + 10, ox + 50 + d.textlength(cap, font=fd), oy + CROP + 50); d.text((ox + 40, oy + CROP + 16), cap, font=fd, fill=GOLD)
def call(k, key, lines, tx, ty, side='r'):
    ox, oy, _ = O[k]; x, y = P[k][key]; x += ox; y += oy; tw = max(d.textlength(t, font=fs) for t in lines)
    plate(ox + tx - 8, oy + CROP + ty - 4, ox + tx + tw + 8, oy + CROP + ty + 26*len(lines) + 4)
    for j, t in enumerate(lines): d.text((ox + tx, oy + CROP + ty + j*26), t, font=fs, fill=INK)
    sx = ox + tx + tw + 10 if side == 'r' else ox + tx - 10; sy = oy + CROP + ty + 13*len(lines)
    d.line([sx, sy, x, y], fill=GOLD, width=2); d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=GOLD, width=2)
call('parts', 'ring', ['The ring (keep)'], 40, 110)
call('parts', 'foot', ['Test foot'], 620, 150, 'l')
call('parts', 'lug', ['4 lugs for the', '4 notches'], 590, 440, 'l')
call('open', 'ring', ['Ring'], 640, 130, 'l')
call('open', 'thread', ['Foot, poking up', 'through the hole'], 40, 150)
d.rectangle([CW - 3, TOP, CW + 2, TOP + RH], fill=BG); d.rectangle([0, TOP + RH, CW, TOP + RH + 8], fill=BG)

# ---- notes ----
ox, y = CW + 40, TOP + RH + 8 + 12
g = m['grams']
SECTIONS = [('Print it', [f"neck-foot-test-print.stl in matte black, as it sits, no supports. Two parts, about {g['foot'] + g['ring']:.0f} g."]),
            ('Test 1: the thread', ['Screw the ring onto the test foot by hand, clockwise. It should spin on freely with a little wobble.']),
            ('Test 2: on the top', ['When the top is glued: push the foot up through the round hole from underneath, lugs in the notches.',
                                    'Screw the ring down on top. The wood should be gripped and nothing should twist.']),
            ('Tell me', ['Thread: free, tight, or will not start. Fit in the hole: easy, tight, or loose.'])]
for hd, items in SECTIONS:
    d.text((ox, y), hd, font=fh, fill=GOLD); y += 44
    for txt in items:
        d.ellipse([ox + 4, y + 10, ox + 12, y + 18], fill=GOLD)
        for ln in wrap(txt, fr, CW - 110): d.text((ox + 28, y), ln, font=fr, fill=INK); y += 31
        y += 6
    y += 8
print('notes end y', y, 'of', H)
im.save('/home/claude/robot/fab/neck-foot/neck-foot-guide.png'); print(im.size)
