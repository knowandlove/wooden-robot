"""Cut-away drawing of the printed hardware as assembled (body bottom, body top, head front) + overlap checks."""
import math, numpy as np, trimesh
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.path import Path; from matplotlib.patches import PathPatch, Rectangle
import printed_hw as hw
T = hw.T; G = hw.GAP
import manifold3d as m3
SM, STM, BM, KM = hw.spacer(), hw.spacer(True), hw.bolt(), hw.knob()
def mate(lower, upper):               # turn the upper part until its socket fits the lower part's peg, like screwing it on
    ov = [(lower ^ upper.rotate([0, 0, d])).volume() for d in range(0, 360, 3)]
    free = [d*3 for d, v in enumerate(ov) if v < 0.01]
    assert free, 'no angle where the parts fit'
    runs, cur = [], [free[0]]
    for a in free[1:]:
        if a - cur[-1] == 3: cur.append(a)
        else: runs.append(cur); cur = [a]
    runs.append(cur)
    if len(runs) > 1 and runs[0][0] == 0 and runs[-1][-1] == 357: runs[0] = [a - 360 for a in runs[-1]] + runs[0]; runs.pop()
    best = max(runs, key=len); mid = best[len(best)//2]
    return upper.rotate([0, 0, mid]), len(best)*3
def chain(items):                     # items: (manifold, z) bottom to top; returns trimeshes and the free turn of each joint
    out, play = [], []; prev = None
    for m, z in items:
        cur = m.translate([0, 0, z])
        if prev is not None: cur, deg = mate(prev, cur); play.append(deg)
        out.append(cur); prev = cur
    return [hw.tm_of(c) for c in out], play
def wood(z, hole, label=None, pocket=None): return (z, hole, label, pocket)
LIGHT, DARK, WOOD = '#e6d5ae', '#2a2b2e', '#c9a46f'
def draw(ax, parts, woods, title, zlim):
    for z, hole, label, pocket in woods:
        hw_ = (pocket or hole)/2
        for x0, x1 in ((-14, -hw_), (hw_, 14)): ax.add_patch(Rectangle((x0, z), x1 - x0, T, fc=WOOD, ec='#8a6a3c', lw=0.6))
        if label: ax.text(14.6, z + T/2, label, va='center', fontsize=8, color='#5b4a33')
    for m, col in parts:
        sec = m.section(plane_origin=(0, 0, 0), plane_normal=(0, 1, 0))
        if sec is None: continue
        verts, codes = [], []
        for loop in sec.discrete:
            xy = loop[:, [0, 2]]; verts += xy.tolist() + [xy[0].tolist()]; codes += [Path.MOVETO] + [Path.LINETO]*(len(xy) - 1) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(verts, codes), fc=col, ec='#555', lw=0.4))
    ax.set_xlim(-15, 27); ax.set_ylim(*zlim); ax.set_aspect('equal'); ax.axis('off'); ax.set_title(title, fontsize=10)
# body bottom: foot (2 sheets, hex pocket in the lower one), bolt, spacer, ring 1, spacer, ring 2, spacer
FT = 2*T; r1 = FT + G; r2 = r1 + T + G
bm, bplay = chain([(BM, T - hw.HEAD_T), (SM, FT), (SM, r1 + T), (SM, r2 + T)])
bottom_parts = list(zip(bm, [DARK, LIGHT, LIGHT, LIGHT]))
bottom_woods = [wood(0, 6.6, 'foot (pocket)', 11.4), wood(T, 6.6, 'foot'), wood(r1, 6.6, 'ring 1'), wood(r2, 6.6, 'ring 2')]
# body top: ring 9, tall spacer, cap (2 sheets), knob
r9 = 0.0; cap = r9 + T + G
tm_, tplay = chain([(SM, r9 - G), (STM, r9 + T), (KM, cap + 2*T)])
top_parts = list(zip(tm_, [LIGHT, LIGHT, DARK]))
top_woods = [wood(r9, 6.6, 'ring 9'), wood(cap, 6.6, 'cap'), wood(cap + T, 6.6, 'cap')]
# head front (drawn standing up: front of the head at the bottom): bolt head in front of ring 1, spacer, ring 2
h1 = 0.0; h2 = h1 + T + G
hm, hplay = chain([(BM, h1 - hw.HEAD_T), (SM, h1 + T), (SM, h2 + T)])
head_parts = list(zip(hm, [DARK, LIGHT, LIGHT]))
head_woods = [wood(h1, 6.6, 'ring 1'), wood(h2, 6.6, 'ring 2')]
# overlap checks: printed parts must not overlap each other where they meet (they touch only at the clamp faces)
def inter(a, b):
    import manifold3d as m3
    ma = m3.Manifold(m3.Mesh(a.vertices.astype(np.float32), a.faces.astype(np.uint32))); mb = m3.Manifold(m3.Mesh(b.vertices.astype(np.float32), b.faces.astype(np.uint32)))
    return round((ma ^ mb).volume(), 3)
ck = dict(bolt_in_spacer=inter(bottom_parts[0][0], bottom_parts[1][0]), spacer_in_spacer=inter(bottom_parts[1][0], bottom_parts[2][0]),
          tall_in_knob=inter(top_parts[1][0], top_parts[2][0]))
print('free turn at each joint before it binds (deg):', bplay, tplay, hplay, '= about', round(min(bplay + tplay + hplay)/360*hw.P, 2), 'mm of axial play')
print('overlap mm3 (want ~0):', ck); assert all(v < 0.05 for v in ck.values())
# peg reach: how far each peg goes into the next part, and spare depth left in the socket
print('peg reaches', hw.ENG, 'mm into the next part; socket depth', hw.SOCK, '; knob top above socket', round(hw.KH - hw.SOCK, 2))
fig, ax = plt.subplots(1, 3, figsize=(13, 5.3))
draw(ax[0], bottom_parts, bottom_woods, 'Body, bottom\nbolt sits in the foot pocket', (-1, 34))
draw(ax[1], top_parts, top_woods, 'Body, top\ntall spacer goes through the cap,\nknob screws on', (-8, 25))
draw(ax[2], head_parts, head_woods, 'Head, front (shown standing up)\nbolt head sits in front of ring 1', (-4, 29))
fig.suptitle('How the printed parts screw together (cut in half)  ·  light = spacers, black = bolts and knobs, tan = wood', fontsize=11)
plt.tight_layout(); plt.savefig(f'{hw.OUT}/hw1-how-it-screws.png', dpi=130); print('saved')
