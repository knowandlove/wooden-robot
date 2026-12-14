import json
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/robot/fab/pill-slice/guide/'; P = json.load(open(D + 'pts.json')); meta = json.load(open(D + '../slice.json'))['meta']
F = '/usr/share/fonts/opentype/inter/'
def font(n, s): return ImageFont.truetype(F + n, s)
ft, fh, fr, fd = font('Inter-SemiBold.otf', 44), font('Inter-SemiBold.otf', 30), font('Inter-Regular.otf', 25), font('Inter-SemiBold.otf', 23)
GOLD, INK, DIM, BG, LINE = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26), (52, 53, 58)
CW, RH, TOP, NOTE = 800, 610, 118, 410
W, H = 2*CW, TOP + RH + NOTE
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
def wrap(text, f, width):
    out, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: out.append(cur); cur = w
    return out + [cur]
d.text((40, 24), "Test slice: a piece of the pill's wall", font=ft, fill=INK)
d.text((40, 78), f"A {meta['chord_mm']/25.4:.1f} in wide sample at real size. Make it first, so the whole shell is right the first time.", font=fr, fill=DIM)
for i, k in enumerate(('exploded', 'built')):
    im.paste(Image.open(D + k + '.png').convert('RGB').crop((0, 10, CW, 10 + RH)), (i*CW, TOP))
d.rectangle([CW - 3, TOP, CW + 2, TOP + RH], fill=BG)
def call(col, key, text, lx, ly, mode, anchor='l'):
    x, y = P[mode][key]; x += col*CW; y += TOP - 10; lines = text.split('\n'); tw = max(d.textlength(t, font=fd) for t in lines)
    tx = col*CW + lx; ty = TOP + ly
    for j, t in enumerate(lines): d.text((tx, ty + j*28), t, font=fd, fill=GOLD)
    sx = tx + tw + 8 if anchor == 'l' else tx - 8; sy = ty + 14*len(lines)
    d.line([sx, sy, x, y], fill=GOLD, width=2); d.ellipse([x - 5, y - 5, x + 5, y + 5], outline=GOLD, width=2)
# exploded labels
x, y = P['exploded']['cap']; d.text((40, TOP + 60), 'Top: 2 wood layers', font=fd, fill=GOLD); d.line([40 + d.textlength('Top: 2 wood layers', font=fd) + 8, TOP + 74, 300, TOP + 84], fill=GOLD, width=2)
d.text((40, TOP + 200), 'Printed frame,', font=fd, fill=GOLD); d.text((40, TOP + 228), 'matte black', font=fd, fill=GOLD); d.line([222, TOP + 226, 322, TOP + 232], fill=GOLD, width=2)
d.text((40, TOP + 400), '6 wood slats', font=fd, fill=GOLD); d.line([196, TOP + 414, 236, TOP + 400], fill=GOLD, width=2)
# built labels
ox = CW
d.text((ox + 40, TOP + 150), 'Black line', font=fd, fill=GOLD); d.text((ox + 40, TOP + 178), 'under the top', font=fd, fill=GOLD); d.line([ox + 200, TOP + 180, ox + 268, TOP + 172], fill=GOLD, width=2)
d.text((ox + 40, TOP + 300), 'Light from', font=fd, fill=GOLD); d.text((ox + 40, TOP + 328), 'behind', font=fd, fill=GOLD); d.line([ox + 172, TOP + 318, ox + 395, TOP + 300], fill=GOLD, width=2)
d.text((ox + 40, TOP + 450), 'Black foot', font=fd, fill=GOLD); d.line([ox + 170, TOP + 462, ox + 292, TOP + 404], fill=GOLD, width=2)
y0 = TOP + RH; d.line([40, y0 + 6, W - 40, y0 + 6], fill=LINE, width=2)
COLS = [('Make it', ['Print pill-slice-print.stl in matte black. No supports. Two small discs print with it.',
                     'Cut pill-slice-cut.svg in your basswood: 8 slats (2 are spares) and 2 arc pieces. Run the grain up the slats.',
                     'Glue the 2 arc pieces together. That is the top.',
                     'Put a dot of super glue on each post and press a slat on. The small blocks at the bottom set the spacing.',
                     'Stand it on the two discs, set the top on, and shine your phone light from behind.'], True),
        ('Then tell me', ['Do the slats drop in easily, or are they tight or loose?',
                          'Do you like the look: the slat width, the gaps, the black line under the top, the black foot?',
                          'Is the glow better with a strip of white paper behind the posts, or without?'], False)]
for i, (hd, items, num) in enumerate(COLS):
    ox = i*CW; y = y0 + 28; d.text((ox + 40, y), hd, font=fh, fill=GOLD); y += 50
    for j, txt in enumerate(items):
        if num: d.text((ox + 40, y), f'{j + 1}', font=fd, fill=GOLD)
        else: d.ellipse([ox + 44, y + 10, ox + 52, y + 18], fill=GOLD)
        for ln in wrap(txt, fr, CW - 120): d.text((ox + 72, y), ln, font=fr, fill=INK); y += 31
        y += 9
im.save('/home/claude/robot/fab/pill-slice/pill-slice-guide.png'); print(im.size)
