# New face board (6 Dec 2026): one 2.54 mm basswood layer glued over the screen frame's scratched front.
# Same outline as the frame (198 x 141, r 16). Measured from Jason's lit-screen photo (homography fitted to the old
# 156 x 88 window): black band 3.5 mm on the right, 3.6-4.25 mm on the bottom, none on the top and left.
# Insets are from the old window's edges: right 3.5 + 1.0 margin, bottom 4.25 + 1.25 margin (people look down at the
# counter), top/left 1.0 just to put a fresh cut edge over the old charred one. Usage: python3 gen.py <option>
import sys
from shapely.geometry import box as sbox, Point
from shapely.ops import unary_union
W, H, R = 198.0, 141.0, 16.0
OLD = dict(x0=21.0, y0=26.5, w=156.0, h=88.0)
OPTIONS = {                                       # l, r, t, b insets from the old window (mm)
    'heavier-bottom': (4.5, 4.5, 1.0, 5.5),       # sides matched, bottom 4.5 mm heavier ("iMac chin")
    'right-bottom':   (1.0, 4.5, 1.0, 5.5),       # Jason's idea: cover only where the black is
    'even':           (4.5, 4.5, 5.5, 5.5),       # matched on all four sides
}
opt = sys.argv[1] if len(sys.argv) > 1 else 'heavier-bottom'
l, r, t, b = OPTIONS[opt]
M = 5.0                                           # sheet margin around the part
wx0, wy0 = OLD['x0'] + l, OLD['y0'] + t
ww, wh, wr = OLD['w'] - l - r, OLD['h'] - t - b, 4.0
def rr(x, y, w, h, rad):
    core = unary_union([sbox(x + rad, y, x + w - rad, y + h), sbox(x, y + rad, x + w, y + h - rad)])
    return unary_union([core] + [Point(cx, cy).buffer(rad, 64) for cx in (x + rad, x + w - rad) for cy in (y + rad, y + h - rad)])
assert rr(0, 0, W, H, R).contains(rr(wx0, wy0, ww, wh, wr))
assert rr(OLD['x0'], OLD['y0'], OLD['w'], OLD['h'], 4.0).contains(rr(wx0, wy0, ww, wh, wr))   # never uncovers the old board
def rect(x, y, w, h, rad): return f'<rect x="{x + M:.3f}" y="{y + M:.3f}" width="{w:.3f}" height="{h:.3f}" rx="{rad}" ry="{rad}"/>'
sw, sh = W + 2*M, H + 2*M
borders = dict(left=wx0, right=W - wx0 - ww, top=wy0, bottom=H - wy0 - wh)
open('robot-face-board.svg', 'w').write(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{sw}mm" height="{sh}mm" viewBox="0 0 {sw} {sh}">\n'
    f'<!-- Robot face board ({opt}): cut both red lines in 2.54 mm basswood. Outline 198 x 141 r16; window {ww:g} x {wh:g} r4; '
    f'wood {borders["left"]:g} left, {borders["right"]:g} right, {borders["top"]:g} top, {borders["bottom"]:g} bottom. Front side up. -->\n'
    '<g fill="none" stroke="#ff0000" stroke-width="0.1">\n' + rect(0, 0, W, H, R) + '\n' + rect(wx0, wy0, ww, wh, wr) + '\n</g>\n</svg>\n')
print(opt, f'window {ww:g} x {wh:g}', {k: round(v, 2) for k, v in borders.items()})
