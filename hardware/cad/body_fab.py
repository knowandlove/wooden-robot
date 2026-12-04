"""Ring body around the Yoga and the collar (the 'encased' body Jason liked, 4 Dec 2026), now sized from his photos.
The Yoga stands on a pedestal above a solid pale foot, so its underside light shines on the foot and out between the rings.
Plan coords (x, z): +x is the viewer's right when facing the robot's face, +z toward the front. Heights y from the desk."""
import math, json, numpy as np, trimesh
from shapely.geometry import Point, Polygon, box as sbox
from shapely.ops import unary_union
from shapely import affinity
import hub_v1 as h

T = 2.54; YH = 48.6                       # sheet thickness (measured), Yoga height (published)
FOOT = 2*T                                 # foot: 2 layers
PED_N = 5; PED = PED_N*T; PED_D = 84.0     # pedestal under the Yoga's white pad (pad edge measured at about 90 mm across; 3 mm clear of the light)
YB = FOOT + PED; YT = YB + YH              # Yoga bottom and top
D11_TOP = YT + 11*T                        # collar rings 1-10 plus disc 11
GAP = 6.92; NR = 9                         # same printed spacers as the head (13 mm wide, 6.92 mm long)
RI, RO, ROD_R, ROD_D = 66.0, 80.5, 73.25, 6.6
ANG = [65, -65, 130, -130]                 # rod angles from the front: kept toward the sides so they show less from the front
CAP_N = 2; CAP_ID = 110.0                  # cap overlaps disc 11 by 10 mm all round, so lifting by the head lifts everything
HEX_AF = 11.4                              # pocket for a 1/4-20 nut in the bottom foot layer
SLOT = (YT + 3*T, YT + 9*T)                # cartridge opening in the collar
PWR_SIDE = (+1,)                           # power button is on the Yoga's right side (viewer's right). Add -1 for a window to the left ports.
def ring_y(k): return FOOT + k*GAP + (k-1)*T
CAP_Y = FOOT + (NR+1)*GAP + NR*T
SLACK = CAP_Y - D11_TOP
KPWR = min(range(1, NR+1), key=lambda k: abs(ring_y(k) + T/2 - (YB + 25)))   # ring in front of the power button
rods = [(ROD_R*math.sin(math.radians(a)), ROD_R*math.cos(math.radians(a))) for a in ANG]
def disc(r, c=(0, 0)): return Point(c).buffer(r, resolution=96)
HOLES = unary_union([disc(ROD_D/2, p) for p in rods])
def hexagon(af, c):
    r = af/math.sqrt(3); return Polygon([(c[0]+r*math.cos(math.radians(60*i+30)), c[1]+r*math.sin(math.radians(60*i+30))) for i in range(6)])
def ring(k):
    y0 = ring_y(k); y1 = y0 + T; g = disc(RO) - disc(RI) - HOLES; cuts = []
    cuts.append(sbox(-46, -200, 46, -40) if y0 < YT else sbox(-16, -200, 16, -40))   # back: ports and air low down, screen cable higher up
    if y1 > SLOT[0] - 1 and y0 < SLOT[1] + 1: cuts.append(sbox(-32, 40, 32, 200))     # front: window around the cartridge
    if k == KPWR:
        for s in PWR_SIDE: cuts.append(sbox(40, -22, 200, 22) if s > 0 else sbox(-200, -22, -40, 22))
    return g - unary_union(cuts)
CENTER = disc(3.3)
PIECES = dict(
    foot_top=disc(RO) - HOLES - CENTER,
    foot_bottom=disc(RO) - unary_union([hexagon(HEX_AF, p) for p in rods]) - CENTER,
    pedestal=disc(PED_D/2) - CENTER,
    cap=disc(RO) - disc(CAP_ID/2) - HOLES,
    **{f'ring{k}': ring(k) for k in range(1, NR+1)})
def parts_of(g): return list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]
def check():
    msgs = []
    assert 0.5 <= SLACK <= 4.0, ('cap slack', SLACK)
    assert ROD_R - 6.5 - 65.0 >= 1.5, 'spacer too close to the Yoga'
    assert ROD_R + 6.5 <= RO - 0.5, 'spacer sticks out past the rings'
    assert ring_y(1) + T < YB - 1, 'lowest ring should sit in the glow gap under the Yoga'
    for name, g in PIECES.items():
        assert g.is_valid, name
        for p in parts_of(g):
            n_rods = sum(Polygon(p.exterior).contains(Point(r)) for r in rods)
            if name.startswith('ring') and n_rods == 0: raise AssertionError((name, 'a piece with no rod'))
            if name.startswith('ring') and n_rods == 1: msgs.append(f'{name}: small piece held by one rod')
    win_lo, win_hi = ring_y(KPWR-1) + T, ring_y(KPWR+1)
    return dict(yoga_bottom=round(YB, 2), yoga_top=round(YT, 2), disc11_top=round(D11_TOP, 2), cap_bottom=round(CAP_Y, 2),
                cap_top=round(CAP_Y + CAP_N*T, 2), slack=round(SLACK, 2), power_ring=KPWR,
                power_window_above_yoga_bottom=(round(win_lo-YB, 1), round(win_hi-YB, 1)), notes=msgs,
                rings=[(k, round(ring_y(k), 2)) for k in range(1, NR+1)])
# ---------- cut sheets ----------
SEG = {'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abfgcd'}
def digits(txt, cx, cy, hh=5.0):
    w = hh*0.5; gx = w*0.5; x0 = cx - (len(txt)*w + (len(txt)-1)*gx)/2; out = []
    for ch in txt:
        P = dict(a=((0,0),(w,0)), b=((w,0),(w,hh/2)), c=((w,hh/2),(w,hh)), d=((0,hh),(w,hh)), e=((0,hh/2),(0,hh)), f=((0,0),(0,hh/2)), g=((0,hh/2),(w,hh/2)))
        for s in SEG[ch]:
            (a, b), (c, d) = P[s]; out.append((x0+a, cy-hh/2+b, x0+c, cy-hh/2+d))
        x0 += w + gx
    return out
LABEL = (73.25*math.sin(math.radians(40)), 73.25*math.cos(math.radians(40)))
STUB_LABEL = (73.25*math.sin(math.radians(117)), 73.25*math.cos(math.radians(117)))
def sheet(path, items, S=300.0):
    cut = []; sc = []; placed = []
    for g, cx, cy, labels in items:
        pg = affinity.translate(affinity.scale(g, 1, -1, origin=(0, 0)), cx, cy); b = pg.bounds
        assert b[0] >= 3 and b[1] >= 3 and b[2] <= S-3 and b[3] <= S-3, (path, b)
        for q in placed: assert pg.distance(q) >= 2.0, (path, 'pieces too close')
        placed.append(pg)
        for p in parts_of(pg):
            for rg in list(p.interiors) + [p.exterior]:
                cut.append('<path d="M' + ' L'.join(f'{x:.3f},{y:.3f}' for x, y in list(rg.coords)[:-1]) + ' Z"/>')
        for txt, (lx, lz) in labels:
            px, py = cx + lx, cy - lz
            assert pg.buffer(-3.0).contains(Point(px, py)), (path, txt, 'label off the wood')
            for (a, b_, c, d) in digits(txt, px, py): sc.append(f'<line x1="{a:.2f}" y1="{b_:.2f}" x2="{c:.2f}" y2="{d:.2f}"/>')
    open(path, 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{S}mm" height="{S}mm" viewBox="0 0 {S} {S}">\n'
        f'<g fill="none" stroke="#ff0000" stroke-width="0.1">\n' + '\n'.join(cut) + '\n</g>\n'
        f'<g fill="none" stroke="#0000ff" stroke-width="0.1">\n' + '\n'.join(sc) + '\n</g>\n</svg>\n')
    return placed
def cut_files(out='/home/claude/robot/fab/body1'):
    A = 4 + RO; B = 300 - 4 - RO; peds = [PIECES['pedestal']]*PED_N; pi = 0; sheets = []
    def rl(k): return [(str(k), LABEL)] + ([(str(k), STUB_LABEL)] if k == KPWR else [])
    plan = [[('foot_top', []), ('foot_bottom', [])],
            [('ring1', rl(1)), ('ring2', rl(2))], [('ring3', rl(3)), ('ring4', rl(4))], [('ring5', rl(5)), ('ring6', rl(6))],
            [('ring7', rl(7)), ('ring8', rl(8))], [('ring9', rl(9)), ('cap', [])], [('cap', [])]]
    for i, row in enumerate(plan, 1):
        items = []
        for j, (name, labels) in enumerate(row):
            c = (A, A) if j == 0 else (B, B)
            items.append((PIECES[name], c[0], c[1], labels))
            if name != 'foot_top' and name != 'foot_bottom' and pi < PED_N:
                items.append((PIECES['pedestal'], c[0], c[1], [])); pi += 1          # pedestal discs nest in the ring holes
        nm = f'{out}/body1-board-{i}.svg'; sheets.append((nm, sheet(nm, items)))
    assert pi == PED_N
    return sheets
# ---------- meshes for the review model ----------
def yoga_mesh():
    prof = [(0.0, 0.0), (45.0, 0.0), (45.3, 0.6), (47.7, 1.2), (51.0, 1.6), (55.7, 2.4)]
    for i in range(1, 13):
        t = math.radians(90*i/12); prof.append((55.7 + 9.3*math.sin(t), 2.4 + 21.6*(1 - math.cos(t))))
    prof += [(65.0, 47.6), (64.0, YH), (0.0, YH)]
    m = trimesh.creation.revolve(np.array(prof), sections=96); v = m.vertices.copy()
    m.vertices = np.stack([v[:, 0], v[:, 2], v[:, 1]], 1); m.faces = m.faces[:, ::-1]; return m
def body_meshes():
    wood = [h.ext(PIECES['foot_bottom'], 0, T - 0.1), h.ext(PIECES['foot_top'], T, T - 0.1)]
    ped = [h.ext(PIECES['pedestal'], FOOT + i*T, T - 0.1) for i in range(PED_N)]
    rings = [h.ext(PIECES[f'ring{k}'], ring_y(k), T - 0.1) for k in range(1, NR+1)]
    cap = [h.ext(PIECES['cap'], CAP_Y + i*T, T - 0.1) for i in range(CAP_N)]
    metal = []; top = CAP_Y + CAP_N*T
    for (x, z) in rods:
        c = trimesh.creation.cylinder(3.1, top + 7 + 3, sections=16); c.apply_transform(trimesh.transformations.rotation_matrix(-math.pi/2, [1, 0, 0]))
        c.apply_translation((x, (top + 7 + 3)/2 - 3, z)); metal.append(c)
        n = trimesh.creation.cylinder(5.6, 7, sections=6); n.apply_transform(trimesh.transformations.rotation_matrix(-math.pi/2, [1, 0, 0]))
        n.apply_translation((x, top + 3.5, z)); metal.append(n)
    spacers = []
    for (x, z) in rods:
        for k in range(NR + 1):
            y0 = FOOT + k*(GAP + T)
            s = trimesh.creation.annulus(3.4, 6.5, GAP, sections=24); s.apply_transform(trimesh.transformations.rotation_matrix(-math.pi/2, [1, 0, 0]))
            s.apply_translation((x, y0 + GAP/2, z)); spacers.append(s)
    cat = trimesh.util.concatenate
    return dict(bfoot=h.pack(cat(wood + ped)), brings=h.pack(cat(rings)), bcap=h.pack(cat(cap)),
                brods=h.pack(cat(metal)), bspacers=h.pack(cat(spacers)), yoga2=h.pack(yoga_mesh()))
if __name__ == '__main__':
    info = check(); print(info)
    sheets = cut_files(); print([s[0].split('/')[-1] for s in sheets])
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 4, figsize=(15, 8))
    for a, (nm, pl) in zip(ax.flat, sheets):
        a.add_patch(plt.Rectangle((0, 0), 300, 300, fill=False, ec='#999'))
        for pg in pl:
            for p in parts_of(pg):
                x, y = p.exterior.xy; a.fill(x, y, color='#d9b98a')
                for r in p.interiors: x, y = r.xy; a.fill(x, y, color='white')
        a.set_xlim(-5, 305); a.set_ylim(305, -5); a.set_aspect('equal'); a.axis('off'); a.set_title(nm.split('/')[-1], fontsize=9)
    ax.flat[-1].axis('off')
    plt.tight_layout(); plt.savefig('/home/claude/robot/fab/body1/body1-sheets-preview.png', dpi=80)
    d = json.load(open('/home/claude/robot/tvhead/parts.json'))
    for k in ('sleeve', 'srods'): d['parts'].pop(k, None)
    d['parts'].update(body_meshes()); d['meta']['LIFT'] = YB; d['meta']['YB'] = YB
    json.dump(d, open('/home/claude/robot/tvhead/parts.json', 'w')); print('model parts updated')
