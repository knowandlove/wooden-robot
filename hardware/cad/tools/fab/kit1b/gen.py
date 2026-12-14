# Two more cartridges: identical pieces to the Kit 1 cartridge that fit the test pocket.
# Per cartridge: top (score line where the visible part starts), 3 middles (magnet slots), bottom.
from shapely.geometry import box as sbox, Point
from shapely.ops import unary_union
W, L, R = 40.0, 65.0, 5.0
IN = 43.0                                     # inside the slot; the outer 22 mm stays visible
MX, MW, MT, WALL_W = 11.0, 8.0, 3.0, 1.5      # magnet slots, same as Kit 1
GAP, MARGIN, NCART = 4.0, 5.0, 2
def rrect(x, y, w, h, r): return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" ry="{r}"/>'
def rr_poly(x, y, w, h, r):
    core = unary_union([sbox(x + r, y, x + w - r, y + h), sbox(x, y + r, x + w, y + h - r)])
    return unary_union([core] + [Point(cx, cy).buffer(r, 64) for cx in (x + r, x + w - r) for cy in (y + r, y + h - r)])
cut, score, polys = [], [], []
for c in range(NCART):
    y = MARGIN + c * (L + GAP)
    for i in range(5):                        # 0 top, 1-3 middles, 4 bottom
        x = MARGIN + i * (W + GAP)
        cut.append(rrect(x, y, W, L, R)); polys.append(rr_poly(x, y, W, L, R))
        if i == 0:
            score.append(f'<line x1="{x + 3}" y1="{y + IN}" x2="{x + W - 3}" y2="{y + IN}"/>')
        if i in (1, 2, 3):
            for s in (-1, 1):
                cut.append(rrect(x + W / 2 + s * MX - (MW + 0.1) / 2, y + WALL_W, MW + 0.1, MT + 0.1, 0.3))
sw = MARGIN * 2 + 5 * W + 4 * GAP; sh = MARGIN * 2 + NCART * L + (NCART - 1) * GAP
for i, p in enumerate(polys):                 # nothing touches, everything on the sheet
    assert 0 <= p.bounds[0] and p.bounds[2] <= sw and 0 <= p.bounds[1] and p.bounds[3] <= sh
    for q in polys[i + 1:]: assert p.distance(q) >= GAP - 0.01
open('/home/claude/robot/fab/kit1b/kit1b-two-cartridges.svg', 'w').write(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{sw}mm" height="{sh}mm" viewBox="0 0 {sw} {sh}">\n'
    '<g fill="none" stroke="#ff0000" stroke-width="0.1">\n' + '\n'.join(cut) + '\n</g>\n'
    '<g fill="none" stroke="#0000ff" stroke-width="0.1">\n' + '\n'.join(score) + '\n</g>\n</svg>\n')
print(f'sheet {sw} x {sh} mm, {len(polys)} pieces, {len(cut) - len(polys)} magnet slots, checks passed')
