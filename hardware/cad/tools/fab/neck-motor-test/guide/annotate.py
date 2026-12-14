import json
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/robot/fab/neck-motor-test/guide/'; m = json.load(open(D + 'kit.json'))['meta']; P = json.load(open(D + 'pts.json'))
F = '/usr/share/fonts/opentype/inter/'
def font(n, s): return ImageFont.truetype(F + n, s)
ft, fh, fr, fd, fs, fb = font('Inter-SemiBold.otf', 44), font('Inter-SemiBold.otf', 30), font('Inter-Regular.otf', 25), font('Inter-SemiBold.otf', 23), font('Inter-Regular.otf', 21), font('Inter-SemiBold.otf', 24)
GOLD, INK, DIM, BG = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26)
CW, PH, GAP, TOP = 800, 450, 16, 118; CROP = (560 - PH)//2; EH = 2*PH + GAP; ECROP = (940 - EH)//2
W, H = 2*CW, TOP + 3*PH + 2*GAP + 134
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
d.text((40, 24), 'Motor test kit: a stand and a pointer', font=ft, fill=INK)
d.text((40, 78), 'A quick print before the long neck print. It checks four fits on your real motor, and holds it for the desk test.', font=fr, fill=DIM)
CARD = Image.open(D + 'back.png').convert('RGB').getpixel((6, 300))
O = {}                                                                             # panel -> (x of panel, y that maps render row 0, caption)
for k, col, row, cap in (('parts', 0, 0, 'What prints'), ('under', 0, 1, 'Underneath: the pointed screws'), ('back', 0, 2, 'The back: the cable')):
    ox, oy = col*CW, TOP + row*(PH + GAP)
    im.paste(Image.open(D + k + '.png').convert('RGB').crop((0, CROP, CW, CROP + PH)), (ox, oy)); O[k] = (ox, oy - CROP, oy, cap)
im.paste(Image.open(D + 'explode.png').convert('RGB').crop((0, ECROP, CW, ECROP + EH)), (CW, TOP)); O['explode'] = (CW, TOP - ECROP, TOP, 'How it goes together')
d = ImageDraw.Draw(im)
d.rectangle([CW - 3, TOP, CW + 2, H], fill=BG)
for k, (ox, oy, py, cap) in O.items():
    plate(ox + 30, py + 12, ox + 50 + d.textlength(cap, font=fd), py + 52); d.text((ox + 40, py + 18), cap, font=fd, fill=GOLD)
def call(k, key, lines, tx, ty, side='r', f=fs):
    ox, oy, py, _ = O[k]; x, y = P[k][key]; x += ox; y += oy; tw = max(d.textlength(t, font=f) for t in lines)
    plate(ox + tx - 8, py + ty - 4, ox + tx + tw + 8, py + ty + 26*len(lines) + 4)
    for j, t in enumerate(lines): d.text((ox + tx, py + ty + j*26), t, font=f, fill=INK)
    sx = ox + tx + tw + 10 if side == 'r' else ox + tx - 10; sy = py + ty + 13*len(lines)
    d.line([sx, sy, x, y], fill=GOLD, width=2); d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=GOLD, width=2)
def step(k, key, n, lines, tx, ty, side='r'):
    ox, oy, py, _ = O[k]; x, y = P[k][key]; x += ox; y += oy; tw = max(d.textlength(t, font=fs) for t in lines)
    bx, by = ox + tx + 17, py + ty + 13*len(lines)
    plate(ox + tx - 8, py + ty - 6, ox + tx + 46 + tw + 8, py + ty + 26*len(lines) + 6)
    d.ellipse([bx - 17, by - 17, bx + 17, by + 17], fill=GOLD); w = d.textlength(str(n), font=fb); d.text((bx - w/2, by - 15), str(n), font=fb, fill=BG)
    for j, t in enumerate(lines): d.text((ox + tx + 46, py + ty + j*26), t, font=fs, fill=INK)
    sx = ox + tx + 46 + tw + 10 if side == 'r' else ox + tx - 10
    d.line([sx, by, x, y], fill=GOLD, width=2); d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=GOLD, width=2)
call('parts', 'stand', ['Stand: the bottom of the', "neck's motor pocket"], 430, 66, 'l')
call('parts', 'notch', ['Notch = the front'], 40, 250)
call('parts', 'arm', ['Pointer. It prints', 'upside down, like this'], 40, 350)
call('under', 'chan', ['Two long slots, so the', 'screws find the motor\'s', 'holes wherever they are'], 30, 250)
call('under', 'skin', ['A thin skin closes each slot.', 'Push the screw through it'], 500, 190, 'l')
call('under', 'front', ['Front'], 660, 400, 'l')
call('under', 'idler', ['Hole for the little pin', 'under the motor'], 520, 290, 'l')
call('back', 'plug', ['Plug goes in here'], 40, 300)
call('back', 'lintel', ['It must fit under this bar'], 470, 190, 'l')
call('back', 'wall', ['and not stick out', 'past this wall'], 560, 330, 'l')
step('explode', 'servo', 1, ['Motor into the stand,', 'shaft at the notch end'], 40, 420)
step('explode', 'screws', 2, ['Pointed screws up from', 'underneath: 2 or 4'], 40, 800)
step('explode', 'horn', 3, ['Silver disc on the shaft,', 'one bolt in its centre'], 40, 296)
step('explode', 'pointer', 4, ['Pointer on the disc,', 'four bolts'], 500, 232, 'l')
step('explode', 'stand', 5, ['Cable in at the back'], 500, 660, 'l')

# ---- notes ----
ox, y = CW + 40, TOP + 2*(PH + GAP) + 2; g = m['grams']
SECTIONS = [('Print it', [f"neck-motor-test-print.stl, as it sits, no supports. Two parts, about {g['stand'] + g['pointer']:.0f} g."]),
            ('Tell me, one word each', ['1  Motor in the stand: drops in, tight, or loose.',
                                        '2  Screws from underneath: bite, miss the holes, or wrong length.',
                                        '4  Bolts into the disc: bite, holes are off, or wrong length.',
                                        '5  Plug at the back: fits, hits the bar, or sticks out.']),
            ('And one number', [f"With callipers: flat underside of the motor to the top of the silver disc. I expect about {m['horn_top']:.1f} mm."]),
            ('Tip', ['Hold the silver disc, not the motor, while you tighten bolts into it.'])]
for hd, items in SECTIONS:
    d.text((ox, y), hd, font=fh, fill=GOLD); y += 40
    for txt in items:
        for i, ln in enumerate(wrap(txt, fr, CW - 80)): d.text((ox + (0 if i == 0 else 30), y), ln, font=fr, fill=INK); y += 31
        y += 4
    y += 8
print('notes end y', y, 'of', H)
im.save('/home/claude/robot/fab/neck-motor-test/neck-motor-test-guide.png'); print(im.size)
