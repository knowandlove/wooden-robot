# Cartridges with a hidden NFC sticker pocket (5 Dec). Same pieces as Kit 1b, plus a 26 mm hole in the middle layer
# just above the bottom: the 25 mm sticker sits on the bottom layer inside it, over the reader. Back end = top of drawing.
import sys
from shapely.geometry import box as sbox, Point
from shapely.ops import unary_union
W, L, R = 40.0, 65.0, 5.0
IN = 43.0                                     # inside the slot; the outer 22 mm stays visible
MX, MW, MT, WALL_W = 11.0, 8.0, 3.0, 1.5      # magnet slots, same as Kit 1
NFC_D, NFC_Z = 26.0, 20.0                     # sticker pocket: 25 mm sticker, centre 20 mm from the back end
GAP, MARGIN = 4.0, 5.0
mode = sys.argv[1] if len(sys.argv) > 1 else 'full'   # full: 5 pieces per cartridge; pocket: just the pocket layer
NCART = 3
def rrect(x, y, w, h, r): return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" ry="{r}"/>'
def circ(cx, cy, d): return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{d/2:.3f}"/>'
def rr_poly(x, y, w, h, r):
    core = unary_union([sbox(x + r, y, x + w - r, y + h), sbox(x, y + r, x + w, y + h - r)])
    return unary_union([core] + [Point(cx, cy).buffer(r, 64) for cx in (x + r, x + w - r) for cy in (y + r, y + h - r)])
pieces = range(5) if mode == 'full' else [3]
cut, score, polys = [], [], []
for c in range(NCART):
    y = MARGIN + c * (L + GAP)
    for k, i in enumerate(pieces):            # 0 top, 1-3 middles, 4 bottom
        x = MARGIN + k * (W + GAP)
        cut.append(rrect(x, y, W, L, R)); polys.append(rr_poly(x, y, W, L, R))
        if i == 0: score.append(f'<line x1="{x + 3}" y1="{y + IN}" x2="{x + W - 3}" y2="{y + IN}"/>')
        slots = []
        if i in (1, 2, 3):
            for s in (-1, 1):
                cut.append(rrect(x + W / 2 + s * MX - (MW + 0.1) / 2, y + WALL_W, MW + 0.1, MT + 0.1, 0.3))
                slots.append(sbox(x + W / 2 + s * MX - (MW + 0.1) / 2, y + WALL_W, x + W / 2 + s * MX + (MW + 0.1) / 2, y + WALL_W + MT + 0.1))
        if i == 3:
            hole = Point(x + W / 2, y + NFC_Z).buffer(NFC_D / 2, 128); cut.append(circ(x + W / 2, y + NFC_Z, NFC_D))
            outline = rr_poly(x, y, W, L, R)
            assert outline.exterior.distance(hole) >= 5.0, 'pocket too close to the edge'
            assert min(hole.distance(s_) for s_ in slots) >= 3.0, 'pocket too close to a magnet slot'
n = len(pieces)
sw = MARGIN * 2 + n * W + (n - 1) * GAP; sh = MARGIN * 2 + NCART * L + (NCART - 1) * GAP
for i, p in enumerate(polys):                 # nothing touches, everything on the sheet
    assert 0 <= p.bounds[0] and p.bounds[2] <= sw and 0 <= p.bounds[1] and p.bounds[3] <= sh
    for q in polys[i + 1:]: assert p.distance(q) >= GAP - 0.01
name = 'cartridges-with-nfc-pocket' if mode == 'full' else 'cartridge-pocket-layers'
open(f'{name}.svg', 'w').write(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{sw}mm" height="{sh}mm" viewBox="0 0 {sw} {sh}">\n'
    '<g fill="none" stroke="#ff0000" stroke-width="0.1">\n' + '\n'.join(cut) + '\n</g>\n'
    '<g fill="none" stroke="#0000ff" stroke-width="0.1">\n' + '\n'.join(score) + '\n</g>\n</svg>\n')
print(f'{name}: sheet {sw:.0f} x {sh:.0f} mm, {len(polys)} pieces, checks passed')
