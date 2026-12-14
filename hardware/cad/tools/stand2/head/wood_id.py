import sys; sys.argv = ['x']; sys.path.insert(0, '/home/claude/robot/cad')
import caseb_wood as w
from PIL import Image, ImageDraw, ImageFont
F='/usr/share/fonts/opentype/inter/'; f=lambda n,s: ImageFont.truetype(F+n,s)
GOLD, INK, DIM, BG = (240,196,110),(236,232,224),(160,160,168),(23,24,26)
WOOD=(222,196,150); S=1.85; CW, CH = 420, 420; TOP = 175; W = 4*CW; H = TOP + 2*CH + 40
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((40, 24), 'Which wood piece is which', font=f('Inter-SemiBold.otf', 44), fill=INK)
d.text((40, 80), 'All drawn as seen from the front, same scale. Gold marks the thing that gives each one away.', font=f('Inter-Regular.otf', 24), fill=DIM)
CAP = {1: ('face', 'small window, no holes'), 2: ('glass', 'plain big opening, tiny holes'), 3: ('glass', 'same as 2'),
       4: ('board', 'notches in all 4 corners'), 5: ('keeper', 'chin + SMALL corner holes'), 6: ('spacer', 'chin + BIG corner holes'),
       7: ('spacer', 'same as 6'), 8: ('back', 'solid, biggest, notch + bite')}
def circ(cx, cy, x, y, r): d.ellipse([cx + (x - r)*S, cy - (y + r)*S, cx + (x + r)*S, cy - (y - r)*S], outline=GOLD, width=3)
def box(cx, cy, x0, y0, x1, y1): d.rectangle([cx + x0*S, cy - y1*S, cx + x1*S, cy - y0*S], outline=GOLD, width=3)
for i, (n, g) in enumerate(w.PIECES):
    k = i + 1; cx = (i % 4)*CW + CW/2; cy = TOP + (i // 4)*CH + 168
    for p in (list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]):
        d.polygon([(cx + x*S, cy - y*S) for x, y in p.exterior.coords], fill=WOOD)
        for r in p.interiors: d.polygon([(cx + x*S, cy - y*S) for x, y in r.coords], fill=BG)
    if k == 1:
        ov = w.f.F['overlay']; ww, hh = ov['win'][0]/2, ov['win'][1]/2; box(cx, cy, -ww - 2, ov['win_cy'] - hh - 2, ww + 2, ov['win_cy'] + hh + 2)
    if k in (2, 3, 4):
        for x, y in w.CORN: circ(cx, cy, x, y, 4.5)
    if k == 4:
        for sx in (-1, 1):
            for sy in (-1, 1): circ(cx, cy, sx*68, sy*60, 14)
    if k in (5, 6, 7):
        for x, y in w.CORN: circ(cx, cy, x, y, 6.5)
        box(cx, cy, -21, -72, 21, -64.5)
    if k == 8:
        box(cx, cy, -24, -74.5, 24, -46); box(cx, cy, 82, -18, 95.5, 52)
    d.ellipse([cx - 168, cy - 166 - 44, cx - 120, cy - 166 + 4], fill=GOLD)
    tw = d.textlength(str(k), font=f('Inter-SemiBold.otf', 32)); d.text((cx - 144 - tw/2, cy - 166 - 40), str(k), font=f('Inter-SemiBold.otf', 32), fill=BG)
    d.text((cx - 108, cy - 166 - 36), CAP[k][0], font=f('Inter-SemiBold.otf', 28), fill=GOLD)
    cap = CAP[k][1]; tw = d.textlength(cap, font=f('Inter-Regular.otf', 23)); d.text((cx - tw/2, cy + 150), cap, font=f('Inter-Regular.otf', 23), fill=INK)
for i in (1, 2, 3): d.line([i*CW, TOP - 50, i*CW, TOP + 2*CH - 60], fill=(52, 53, 58), width=2)
d.line([30, TOP + CH - 62, W - 30, TOP + CH - 62], fill=(52, 53, 58), width=2)
im.save('/home/claude/robot/fab/case-b-wood/case-b-wood-which-is-which.png'); print(im.size)
