import json
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/robot/stand2/cartideas/'; P = json.load(open(D + 'pts.json')); meta = json.load(open(D + 'ideas.json'))['meta']
F = '/usr/share/fonts/opentype/inter/'
ft, fh, fr, fs, fd = (ImageFont.truetype(F + n, s) for n, s in (('Inter-SemiBold.otf', 44), ('Inter-SemiBold.otf', 33), ('Inter-Regular.otf', 25),
                                                                 ('Inter-Regular.otf', 20), ('Inter-SemiBold.otf', 24)))
GOLD, INK, DIM, BG, LINE = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26), (52, 53, 58)
CW, RH, CAP, TOP = 800, 600, 180, 118
W, H = 2*CW, TOP + 3*(RH + CAP) + 16
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
def wrap(text, font, width):
    out, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) <= width: cur = t
        else: out.append(cur); cur = w
    return out + [cur]
d.text((36, 26), 'Where could the cartridge go?', font=ft, fill=INK)
d.text((36, 80), 'Four ideas on the real model, all at the same scale.', font=fr, fill=DIM)
CELLS = [
 (0, 'Now', 'The wood collar sits on the Yoga, and the cartridge slides into the collar.', 'Base 3.0 in tall.'),
 (1, '1 · In the base, like now', 'Same front slot, NES-style. The collar becomes one black piece that matches the neck.', 'Base stays 3.0 in. Your cartridges still work.'),
 (2, '2 · In the head, SNES-style', 'The cartridge drops in from the top, behind the screen. Its top peeks over the edge.', 'Base 2.1 in. Your cartridges still work.'),
 (3, '3 · In the head, floppy-style', 'A thin wooden disk slides in from the side, behind the screen. A small tab shows.', 'Base 2.1 in. Needs new, thinner cartridges.'),
 (4, '4 · A dock beside the robot', 'Cartridges stand in a small wooden rack. The front slot is the one that plays.', 'Base 2.1 in. Your cartridges still work. Adds a USB cord.'),
]
def bracket(ox, oy, k):
    (x0, y0), (x1, y1) = P[f'main{k}']['b0'], P[f'main{k}']['b1']; x = ox + min(x0, x1) - 4
    d.line([x, oy + y0, x, oy + y1], fill=GOLD, width=3)
    for y in (y0, y1): d.line([x - 8, oy + y, x + 8, oy + y], fill=GOLD, width=3)
    lab = '3.0 in' if k < 2 else '2.1 in'; tw = d.textlength(lab, font=fd)
    d.text((x - 14 - tw, oy + (y0 + y1)/2 - 15), lab, font=fd, fill=GOLD)
for i, (k, title, l1, l2) in enumerate(CELLS):
    ox, oy = (i % 2)*CW, TOP + (i//2)*(RH + CAP)
    im.paste(Image.open(D + f'main{k}.png').convert('RGB'), (ox, oy)); bracket(ox, oy, k)
    if k in (2, 3):
        b = Image.open(D + f'back{k}.png').convert('RGB'); bx, by = ox + CW - b.width - 18, oy + RH - b.height - 18
        im.paste(b, (bx, by)); d.rectangle([bx, by, bx + b.width - 1, by + b.height - 1], outline=(78, 80, 86), width=2)
        d.rectangle([bx, by, bx + 150, by + 32], fill=(30, 31, 35)); d.text((bx + 10, by + 4), 'From behind', font=fs, fill=INK)
    cx, cy = P[f'main{k}']['c']; lx, ly = {0: (44, 548), 1: (44, 548), 2: (cx + 60, cy - 78), 3: (cx + 46, cy - 92), 4: (cx + 40, cy - 96)}[k]
    lab = 'Cartridges' if k == 4 else ('Disk' if k == 3 else 'Cartridge'); tw = d.textlength(lab, font=fd)
    ax, ay = (lx + tw + 8, ly + 14) if k < 2 else (lx - 6, ly + 26)
    d.line([ox + ax, oy + ay, ox + cx, oy + cy], fill=GOLD, width=2); d.ellipse([ox + cx - 6, oy + cy - 6, ox + cx + 6, oy + cy + 6], outline=GOLD, width=2)
    d.text((ox + lx, oy + ly), lab, font=fd, fill=GOLD)
    y = oy + RH + 12
    d.text((ox + 36, y), title, font=fh, fill=GOLD if k else INK); y += 46
    for ln in wrap(l1, fr, CW - 72): d.text((ox + 36, y), ln, font=fr, fill=INK); y += 31
    d.text((ox + 36, y + 2), l2, font=fr, fill=DIM)
# sixth cell: what changes
ox, oy = CW, TOP + 2*(RH + CAP); y = oy + 70
d.text((ox + 36, y), 'What changes', font=fh, fill=INK); y += 62
for txt in ('In 2, 3 and 4 the wood collar is gone. A slim black cap carries the neck, so the whole robot sits about an inch lower.',
            'In 2 and 3 the cartridge turns with the screen, and the reader moves off the Yoga\'s metal top.',
            'These are mock-ups. The sizes are real, but the details would still change.'):
    d.ellipse([ox + 38, y + 11, ox + 48, y + 21], fill=GOLD)
    for ln in wrap(txt, fr, CW - 120): d.text((ox + 64, y), ln, font=fr, fill=INK); y += 33
    y += 22
for r in (1, 2): d.line([36, TOP + r*(RH + CAP) - 6, W - 36, TOP + r*(RH + CAP) - 6], fill=LINE, width=2)
im.save('/home/claude/robot/stand2/cartridge-ideas.png'); print(im.size)
