import json
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/robot/stand2/motor/'; P = json.load(open(D + 'pts.json')); m = json.load(open(D + 'motor.json'))['meta']
F = '/usr/share/fonts/opentype/inter/'
def font(n, s): return ImageFont.truetype(F + n, s)
ft, fh, fr, fd, fs = font('Inter-SemiBold.otf', 44), font('Inter-SemiBold.otf', 30), font('Inter-Regular.otf', 25), font('Inter-SemiBold.otf', 23), font('Inter-Regular.otf', 21)
GOLD, INK, DIM, BG, LINE = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26), (52, 53, 58)
CW, RH, TOP, CROP, GAP, NOTE = 800, 560, 118, 40, 8, 380
W, H = 2*CW, TOP + 2*RH + GAP + NOTE
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
def wrap(text, f, width):
    out, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: out.append(cur); cur = w
    return out + [cur]
def plate(x0, y0, x1, y1):
    """A dark backing so a label reads on top of light wood."""
    global im, d
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(ov).rounded_rectangle([x0, y0, x1, y1], 8, fill=(23, 24, 26, 205))
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB'); d = ImageDraw.Draw(im)
d.text((40, 24), 'Where the motor goes: inside the neck', font=ft, fill=INK)
d.text((40, 78), 'Your real head on the new base. A review picture, not print files yet.', font=fr, fill=DIM)
cells = dict(front=(0, 0, 'From the front'), turned=(1, 0, 'Close up, head turned 50 degrees'), back=(0, 1, 'From the back'), xray=(1, 1, 'Seen through: motor in orange, cables in blue'))
O = {}
for k, (cx, cy, cap) in cells.items():
    ox, oy = cx*CW, TOP + cy*(RH + GAP)
    im.paste(Image.open(D + k + '.png').convert('RGB').crop((0, CROP, CW, CROP + RH)), (ox, oy)); O[k] = (ox, oy - CROP)
d = ImageDraw.Draw(im)
d.rectangle([CW - 4, TOP, CW + 3, TOP + 2*RH + GAP], fill=BG); d.rectangle([0, TOP + RH, W, TOP + RH + GAP - 1], fill=BG)
for k, (cx, cy, cap) in cells.items():
    x_, y_ = cx*CW + 40, TOP + cy*(RH + GAP) + 16
    plate(x_ - 10, y_ - 6, x_ + d.textlength(cap, font=fd) + 10, y_ + 34); d.text((x_, y_), cap, font=fd, fill=GOLD)
def call(k, key, lines, tx, ty, side='r'):
    ox, oy = O[k]; x, y = P[k][key]; x += ox; y += oy; tw = max(d.textlength(t, font=fs) for t in lines)
    plate(ox + tx - 8, oy + CROP + ty - 4, ox + tx + tw + 8, oy + CROP + ty + 26*len(lines) + 4)
    for j, t in enumerate(lines): d.text((ox + tx, oy + CROP + ty + j*26), t, font=fs, fill=INK)
    sx = ox + tx + tw + 10 if side == 'r' else ox + tx - 10; sy = oy + CROP + ty + 13*len(lines)
    d.line([sx, sy, x, y], fill=GOLD, width=2); d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=GOLD, width=2)
call('front', 'lower', ['Motor is in here'], 40, 400)
call('front', 'ring', ['Black ring, as now'], 580, 470, 'l')
call('turned', 'seam', ['The head turns', 'on this line'], 600, 236, 'l')
call('turned', 'lower', ['This part stays', 'facing front'], 40, 330)
call('back', 'spine', ['Bump down the back:', "the motor's tail"], 560, 300, 'l')
call('back', 'bay', ['Back still open', 'for the plugs'], 40, 470)
call('xray', 'servo', ['Motor'], 660, 250, 'l')
call('xray', 'drop', ['Cables drop', 'behind the Yoga'], 600, 470, 'l')
call('xray', 'horn', ['The head sits', "on the motor's disc"], 40, 470)
# ---- notes ----
y0 = TOP + 2*RH + GAP + 22
COLS = [('What you would see', ['From the front the neck looks as it does now. The motor is hidden.',
                                f"A thin line {m['seam_under_screen_mm']:.0f} mm under the screen, where the head turns.",
                                f"A bump down the back of the neck, {m['spine_wide_mm']:.0f} mm wide and about {m['spine_proud_mm']:.0f} mm proud."]),
        ('What stays the same', ['Head, hat, screen and its bracket: same parts, same height, same place.',
                                 'Turns 90 degrees each way and clears the cartridge.',
                                 'The black ring at the foot. It now screws on, so nothing is glued.']),
        ('Before I make print files', ['I need the motor in your hand and four measurements. The listing does not give them.',
                                       'Nothing here changes the frame or the wood top you are making.'])]
cw = (W - 80)//3
for i, (hd, items) in enumerate(COLS):
    x = 40 + i*cw; y = y0
    d.text((x, y), hd, font=fh, fill=GOLD); y += 46
    for txt in items:
        d.ellipse([x + 4, y + 10, x + 12, y + 18], fill=GOLD)
        for ln in wrap(txt, fr, cw - 62): d.text((x + 28, y), ln, font=fr, fill=INK); y += 31
        y += 8
    print('col', i, 'end', y, 'of', H)
im.save('/home/claude/robot/stand2/motor-in-the-neck.png'); print(im.size)
