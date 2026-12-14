"""Exploded assembly picture data for the all-wood case B: 8 layers, screen, screws, bracket (frame-local, upright)."""
import json, sys
sys.argv = ['x']
import numpy as np, manifold3d as m3
import caseb as c, caseb_wood as w, hub_stand as hs, hub_v1 as h, swivel as sw, frame as f
M = m3.Manifold; T = 2.54
W0 = [T*(1 - i) for i in range(8)]           # front face of each layer: L1 front at 5.08 ... L8 front at -12.7
parts = {}; meta = dict(layers=[], CY=c.CY)
for i, (n, g) in enumerate(w.PIECES):
    wf = W0[i] + T; wb = W0[i]
    man = c.ext(g, wb, wf); parts[f'L{i+1}'] = h.pack(hs.tm(man, world=False))
    meta['layers'].append(dict(name=n, wb=wb, wf=wf))
glass = c.ext(c.rr(164.3, 99.2, 0.5), -2.54 + 0.05, 2.54 - 0.05)
from shapely.geometry import box as sbox
from shapely.ops import unary_union
ears = unary_union([c.rr(165.0, 108.0, 0.5)] + [sbox(min(sx*53, sx*82.5), min(sy*55.5, sy*63), max(sx*53, sx*82.5), max(sy*55.5, sy*63)) for sx in (-1, 1) for sy in (-1, 1)])
board = c.ext(ears, -5.08 + 0.3, -2.54 - 0.1)
parts['glass'] = h.pack(hs.tm(glass, world=False)); parts['board'] = h.pack(hs.tm(board, world=False))
parts['bracket'] = h.pack(hs.tm(sw.bracket(), world=False))
# checks in the assembled position
L = [c.ext(g, W0[i], W0[i] + T) for i, (n, g) in enumerate(w.PIECES)]
Br = sw.bracket(); out = {}
for i, a in enumerate(L):
    out[f'L{i+1}_vs_glass'] = round((a ^ glass).volume(), 2); out[f'L{i+1}_vs_board'] = round((a ^ board).volume(), 2); out[f'L{i+1}_vs_bracket'] = round((a ^ Br).volume(), 2)
out['neck_vs_case'] = round(sum((hs.P(a) ^ sw.neck()).volume() for a in L), 2)
lip_top = hs.lbox(-sw.S_['lip_u'], sw.S_['lip_u'], 0.0, 0.5, sw.WP + 0.3, sw.WP + sw.S_['lip_d'])
out['chin_over_lip_mm3'] = round(sum((a ^ lip_top).volume() for a in L[4:7]), 1)
meta['screws'] = [[x, y + c.CY] for x, y in w.CORN[:3]] ; meta['bscrew'] = [w.BR[0], w.BR[1] + c.CY]
json.dump(dict(parts=parts, meta=meta), open('/home/claude/robot/stand2/head/caseb_wood.json', 'w'))
print(json.dumps(out))
