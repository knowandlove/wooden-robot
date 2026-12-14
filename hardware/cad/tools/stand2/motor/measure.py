"""One-page 'measure these' sheet for the STS3215, for when it arrives. Schematic only: the shapes are drawn from the listing."""
from PIL import Image, ImageDraw, ImageFont
F = '/usr/share/fonts/opentype/inter/'
def font(n, s): return ImageFont.truetype(F + n, s)
ft, fh, fr, fd, fb = font('Inter-SemiBold.otf', 44), font('Inter-SemiBold.otf', 30), font('Inter-Regular.otf', 25), font('Inter-SemiBold.otf', 23), font('Inter-SemiBold.otf', 34)
GOLD, INK, DIM, BG, CARD = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26), (33, 34, 37)
BODY, BODY2, STEEL, HOLE = (58, 60, 66), (74, 76, 83), (176, 180, 188), (30, 31, 34)
S = 2; W, H = 1600, 1096
im = Image.new('RGB', (W*S, H*S), BG); d = ImageDraw.Draw(im)
def T(xy, t, f, fill): d.text((xy[0]*S, xy[1]*S), t, font=f.font_variant(size=f.size*S), fill=fill)
def tl(t, f): return d.textlength(t, font=f.font_variant(size=f.size*S))/S
def R(b, **k): d.rounded_rectangle([b[0]*S, b[1]*S, b[2]*S, b[3]*S], k.pop('r', 0)*S, **k)
def C(cx, cy, r, **k):
    if 'width' in k: k['width'] *= S
    d.ellipse([(cx - r)*S, (cy - r)*S, (cx + r)*S, (cy + r)*S], **k)
def L(p, q, w=2, fill=GOLD): d.line([p[0]*S, p[1]*S, q[0]*S, q[1]*S], fill=fill, width=w*S)
def arrow(p, q):
    """Dimension line with a tick at each end."""
    L(p, q)
    if abs(p[1] - q[1]) < 1:
        for x in (p[0], q[0]): L((x, p[1] - 9), (x, p[1] + 9))
    else:
        for y in (p[1], q[1]): L((p[0] - 9, y), (p[0] + 9, y))
def badge(x, y, ch):
    C(x, y, 20, fill=GOLD); T((x - tl(ch, fb)/2, y - 21), ch, fb, BG)
T((40, 24), 'The motor: 4 measurements, 4 photos', ft, INK)
T((40, 78), 'In millimetres, with your callipers. These decide the neck parts, so I will not guess them.', fr, DIM)
k = 9.0                                                      # px per mm
HR = 10.0                                                    # disc radius as drawn (mm)
# ---- card 1: from above ----
R((40, 130, 790, 660), r=14, fill=CARD); T((64, 146), 'From above, silver disc on the shaft', fd, GOLD)
bx, by = 190, 300; bw, bh = 45.2*k, 24.7*k
R((bx, by, bx + bw, by + bh), r=10, fill=BODY)
cx, cy = bx + 11.3*k, by + bh/2
C(cx, cy, HR*k, fill=STEEL)
for dx, dy in ((6.5, 0), (-6.5, 0), (0, 6.5), (0, -6.5)): C(cx + dx*k, cy + dy*k, 1.5*k, fill=HOLE)
C(cx, cy, 2.4*k, fill=BODY2)
yA = by + bh + 44; L((bx, by + bh + 6), (bx, yA + 12), 1, DIM); L((cx, cy), (cx, yA + 12), 1, DIM); arrow((bx, yA), (cx, yA)); badge((bx + cx)/2, yA + 36, 'A')
yC = by - 44; L((cx - HR*k, cy), (cx - HR*k, yC - 12), 1, DIM); L((cx + HR*k, cy), (cx + HR*k, yC - 12), 1, DIM); arrow((cx - HR*k, yC), (cx + HR*k, yC)); badge(cx, yC - 36, 'C')
L((cx - 6.5*k, cy), (cx + 6.5*k, cy), 3); L((cx + 6.5*k, cy), (cx + HR*k + 40, cy), 1); badge(cx + HR*k + 62, cy, 'D')
T((bx + bw - 110, by + bh - 44), 'case', fr, DIM); T((cx - 24, cy + HR*k + 6), 'disc', fr, DIM)
# ---- card 2: from the side ----
R((810, 130, 1560, 660), r=14, fill=CARD); T((834, 146), 'From the side', fd, GOLD)
sx = 990; base = 600; body_h = 32*k
R((sx, base - body_h, sx + bw, base), r=8, fill=BODY)
hx = sx + 11.3*k
R((hx - 7*k, base - 35*k, hx + 7*k, base - body_h + 4), r=3, fill=BODY2)
R((hx - HR*k, base - 37.5*k, hx + HR*k, base - 35*k), r=3, fill=STEEL)
xB = sx - 56; L((sx - 6, base), (xB - 12, base), 1, DIM); L((hx - HR*k, base - 37.5*k), (xB - 12, base - 37.5*k), 1, DIM); arrow((xB, base - 37.5*k), (xB, base)); badge(xB - 38, base - 18.7*k, 'B')
T((sx + bw - 110, base - 60), 'case', fr, DIM); T((hx + HR*k + 14, base - 37.5*k - 8), 'disc', fr, DIM)
L((sx - 30, base + 2), (sx + bw + 30, base + 2), 2, DIM); T((sx + bw - 160, base + 14), 'sitting on the desk', font('Inter-Regular.otf', 21), DIM)
# ---- list ----
y = 692
rows = [('A', 'From the end of the case to the middle of the disc.'), ('B', 'From the bottom of the case to the top of the disc.'),
        ('C', 'Across the disc.'), ('D', 'Screw hole to the opposite one, middle to middle.')]
for i, (ch, txt) in enumerate(rows):
    x = 64 + (i % 2)*770; yy = y + (i//2)*62
    badge(x + 20, yy + 20, ch); T((x + 56, yy + 4), txt, fr, INK)
y += 140
T((64, y), 'Four photos', fh, GOLD); y += 46
for txt in ('From above, flat on, your ruler in the shot.', 'From the side, flat on, your ruler in the shot.', 'The underside.', 'The end where the cable plugs in.'):
    C(72, y + 14, 4, fill=GOLD); T((92, y), txt, fr, INK); y += 36
T((810, 832), 'Good to know', fh, GOLD)
yy = 878
for txt in ('The board says DC 9-12.6V by the round jack.', 'Ignore that. This motor: 5 V supply only.', 'Keep the disc and its screws in their bag.'):
    C(818, yy + 14, 4, fill=GOLD); T((838, yy), txt, fr, INK); yy += 36
im = im.resize((W, H), Image.LANCZOS); im.save('/home/claude/robot/stand2/motor-measure.png'); print(im.size)
