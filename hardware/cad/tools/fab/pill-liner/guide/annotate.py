import json, math
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/robot/fab/pill-liner/guide/'; J = json.load(open(D + '../liner.json')); m = J['meta']; P = json.load(open(D + 'pts.json'))
F = '/usr/share/fonts/opentype/inter/'
def font(n, s): return ImageFont.truetype(F + n, s)
ft, fh, fr, fd, fs = font('Inter-SemiBold.otf', 44), font('Inter-SemiBold.otf', 30), font('Inter-Regular.otf', 25), font('Inter-SemiBold.otf', 23), font('Inter-Regular.otf', 21)
GOLD, INK, DIM, BG = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26)
WOOD, WOOD2, EDGE, BLACK, LINER, ALU, CART, MAG, POST = (222, 196, 150), (207, 180, 134), (74, 54, 38), (40, 41, 45), (70, 73, 80), (150, 153, 160), (196, 158, 104), (216, 219, 224), (52, 54, 59)
CW, RH, TOP, CROP = 800, 540, 118, 30
W, H = 2*CW, TOP + 2*RH + 104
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
d.text((40, 24), 'The cartridge slot liner', font=ft, fill=INK)
d.text((40, 78), f"A small black cup that pushes up into the top's slot from underneath. About {m['grams']:.0f} g.", font=fr, fill=DIM)
CARD = Image.open(D + 'built.png').convert('RGB').getpixel((6, 300))
O = {}
for k, cx, cy, cap in (('parts', 0, 0, 'Top turned over: liner goes in from underneath'), ('built', 0, 1, 'Done')):
    ox, oy = cx*CW, TOP + cy*(RH + 8)
    im.paste(Image.open(D + k + '.png').convert('RGB').crop((0, CROP, CW, CROP + RH)), (ox, oy)); O[k] = (ox, oy - CROP, cap)
d = ImageDraw.Draw(im)

# ---- section through a magnet (x = 11): z to the right (front), y up ----
S = 4; sc = 7.6; PW, PH = CW, RH
pl = Image.new('RGB', (PW*S, PH*S), CARD); pd = ImageDraw.Draw(pl)
Z0, YB = 56.0, 6.0                                                           # left edge and bottom of the drawing, in mm
def px(z, y): return ((215 + (z - Z0)*sc)*S, (PH - 40 - (y - YB)*sc)*S)
def rect(z0, z1, y0, y1, fill, outline=None):
    a, b = px(z0, y1), px(z1, y0); pd.rectangle([a[0], a[1], b[0], b[1]], fill=fill, outline=outline, width=S if outline else 0)
x_cut = 11.0; y0w = 51.6; T_ = 2.54
zy = math.sqrt(65**2 - x_cut**2)                                             # Yoga's wall at this cut
rect(Z0 - 2, zy, YB - 2, 48.6, ALU)
ze = 24 + math.sqrt(73**2 - x_cut**2); zs1 = 24 + math.sqrt(71.5**2 - x_cut**2); zs0 = 24 + math.sqrt(68.96**2 - x_cut**2); zp0 = 24 + math.sqrt(66.96**2 - x_cut**2)
zc0, zc1 = m['out'][1] - 0.15, m['out'][3] + 0.15                             # opening in the wood
for k, col in ((0, WOOD2), (1, WOOD)):
    rect(Z0 - 2, zc0, y0w + k*T_, y0w + (k + 1)*T_, col, EDGE); rect(zc1, ze, y0w + k*T_, y0w + (k + 1)*T_, col, EDGE)
rect(zs0, zs1, 8.0, 50.0, WOOD, EDGE); rect(zp0, zs0, 7.5, 48.0, POST)        # slat and its post
rect(24 + math.sqrt(65.76**2 - x_cut**2), 24 + math.sqrt(68.66**2 - x_cut**2), 47.5, 51.6, POST)    # top rail
zo0, zo1 = m['out'][1], m['out'][3]; zi0, zi1 = m['zc'] - m['in_z']/2, m['zc'] + m['in_z']/2
rect(zo0, zo1, m['y_bot'], m['y_rim'], LINER)
pd.polygon([px(zo1, m['y_root']), px(zo1 + m['wedge'], m['y_root'] - m['wedge']), px(zo1, m['y_root'] - m['wedge'])], fill=LINER)
pd.polygon([px(zo0, m['y_root']), px(zo0 - m['wedge_back'], m['y_root'] - m['wedge']), px(zo0, m['y_root'] - m['wedge'])], fill=LINER)
rect(zi0, zi1, m['y_floor'], m['y_rim'] + 0.5, CARD)                           # the cup
rect(m['zc'] - m['mag_d']/2, m['zc'] + m['mag_d']/2, m['y_bot'] - 0.3, m['y_bot'] + m['mag_t'], CARD)
rect(m['zc'] - 6.35, m['zc'] + 6.35, m['y_floor'], 67.0, CART, EDGE)          # cartridge (runs off the top of the drawing)
rect(m['zc'] - 4.0, m['zc'] + 4.0, m['y_floor'] + 1.5, m['y_floor'] + 4.5, MAG)                      # its magnet
rect(m['zc'] - 4.0, m['zc'] + 4.0, m['y_bot'] + 0.2, m['y_bot'] + 3.2, MAG)                          # your magnet, under the 0.6 mm skin
pl = pl.resize((PW, PH), Image.LANCZOS); im.paste(pl, (CW, TOP)); d = ImageDraw.Draw(im)
def spx(z, y): a = px(z, y); return (CW + a[0]/S, TOP + a[1]/S)
def lab(lines, tx, ty, target, side='r'):
    tw = max(d.textlength(t, font=fs) for t in lines)
    for j, t in enumerate(lines): d.text((CW + tx, TOP + ty + j*26), t, font=fs, fill=INK)
    sx = CW + tx + tw + 8 if side == 'r' else CW + tx - 8; sy = TOP + ty + 13*len(lines)
    d.line([sx, sy, target[0], target[1]], fill=GOLD, width=2); d.ellipse([target[0] - 4, target[1] - 4, target[0] + 4, target[1] + 4], outline=GOLD, width=2)
d.text((CW + 40, TOP + 16), 'Cut through the middle', font=fd, fill=GOLD)
lab(['Cartridge'], 560, 90, spx(m['zc'] + 5.5, 63), 'l')
lab(['Rim: a hair', 'below the wood'], 560, 150, spx(zo1 - 0.7, m['y_rim']), 'l')
lab(['Slope stops it', 'here. Glue goes', 'on the slope'], 580, 232, spx(zo1 + 1.2, m['y_root'] - 1.3), 'l')
lab(['Slats'], 640, 350, spx(zs1 - 1.2, 30), 'l')
lab(['Your 2 magnets,', 'pushed in', 'from below'], 600, 420, spx(m['zc'] + 3.0, m['y_bot'] + 1.6), 'l')
lab(['Wood top'], 40, 100, spx(60, y0w + 3.5))
lab(['Yoga'], 40, 300, spx(60, 34))
lab(["Cartridge's", 'own magnet'], 40, 400, spx(m['zc'] - 3.0, m['y_floor'] + 3.0))
for k, (ox, oy, cap) in O.items():
    plate(ox + 30, oy + CROP + 10, ox + 50 + d.textlength(cap, font=fd), oy + CROP + 50); d.text((ox + 40, oy + CROP + 16), cap, font=fd, fill=GOLD)
def call(k, key, lines, tx, ty, side='r'):
    ox, oy, _ = O[k]; x, y = P[k][key]; x += ox; y += oy; tw = max(d.textlength(t, font=fs) for t in lines)
    plate(ox + tx - 8, oy + CROP + ty - 4, ox + tx + tw + 8, oy + CROP + ty + 26*len(lines) + 4)
    for j, t in enumerate(lines): d.text((ox + tx, oy + CROP + ty + j*26), t, font=fs, fill=INK)
    sx = ox + tx + tw + 10 if side == 'r' else ox + tx - 10; sy = oy + CROP + ty + 13*len(lines)
    d.line([sx, sy, x, y], fill=GOLD, width=2); d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=GOLD, width=2)
call('parts', 'mag', ['2 magnets'], 40, 120)
call('parts', 'liner', ['Liner, upside down'], 40, 250)
call('parts', 'wedge', ['The slope'], 560, 300, 'l')
call('parts', 'peg', ['Underside of the top'], 520, 440, 'l')
call('built', 'cart', ['Cartridge stands', f"{m['cartridge_stands_proud_mm']:.0f} mm proud"], 560, 130, 'l')
call('built', 'rim', ['Thin black rim'], 40, 250)
d.rectangle([CW - 3, TOP, CW + 2, TOP + RH], fill=BG); d.rectangle([0, TOP + RH, CW, TOP + RH + 8], fill=BG)

# ---- notes ----
ox, y = CW + 40, TOP + RH + 8 + 12
SECTIONS = [('Print it', [f"pill-liner-print.stl in matte black, as it sits (rim down), no supports. {m['print_mm'][0]:.0f} x {m['print_mm'][1]:.0f} x {m['print_mm'][2]:.0f} mm."]),
            ('Fit it', ['Do this after the two top layers are glued, with the top off the frame and turned over.',
                        'Magnets first, liner in your hand: put a cartridge in the cup, hold a magnet under each pocket and turn it until it pulls. Press it in that way up.',
                        'No magnets in your cartridges yet? Leave these out for now.',
                        'Four small dots of super glue on the slope, then push the liner into the slot until it stops.']),
            ('Check', ['A cartridge should drop in with a little play and click down. If yours is tight, tell me its thickness.'])]
for hd, items in SECTIONS:
    d.text((ox, y), hd, font=fh, fill=GOLD); y += 44
    for txt in items:
        d.ellipse([ox + 4, y + 10, ox + 12, y + 18], fill=GOLD)
        for ln in wrap(txt, fr, CW - 110): d.text((ox + 28, y), ln, font=fr, fill=INK); y += 31
        y += 6
    y += 10
print('notes end y', y, 'of', H)
im.save('/home/claude/robot/fab/pill-liner/pill-liner-guide.png'); print(im.size)
