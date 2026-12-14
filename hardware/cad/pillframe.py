"""Pill base FRAME: the black printed ring the slats glue onto. The test slice's wall, carried all the way round.

Jason's locks (7 Dec 2026): pill shape; 8 mm slats, about 3.5 mm gaps, dark edges; slats dropped into the spacer blocks easily;
dark edge on the top. Mine, to confirm with him before he prints: 7.6 in deep (4 mm more, so the cartridge reader fits in front
of the slot), 47 slats, an open bay at the back for the Yoga's plugs (a slatted door comes later).

World: Yoga axis at the origin, y up, z to the front. Built Z-up (X = x, Y = -z, Z = y). Prints as built, foot rail on the bed."""
import json, math, sys, numpy as np, manifold3d as m3, trimesh
import hub_stand as hs, hub_v1 as h
M = m3.Manifold; CS = m3.CrossSection
T, YH, YR = h.T, h.YOGA['H'], h.YOGA['R']
F = dict(W=146.0, D=194.0, R=73.0, inset=1.5, slat_w=8.0, n=47, door=9,
         y_feet=3.0, y_ledge=8.0, y_slat_top=50.0, y_top0=51.6,
         post_w=6.0, post_t=2.0, rail_set=1.2, rail_w=4.5, play=0.4, nub_h=2.0, top_in=2.9, top_y0=47.5,
         yoga_clear=1.5, notch_w=26.0, notch_left=2.4, tab=12.0, tab_ang=35.0, peg_d=2.4, peg_h=2.0, puck=(12.0, 3.0))
I_CL = F['inset'] + T/2                                             # slat centreline, in from the top's edge
HX, HZ = F['W']/2 - F['R'], F['D']/2 - F['R']                       # 0, 24: the two end arcs' centres are at z = +-24
R_CL = F['R'] - I_CL

def path(n_per_mm=40.0):
    """(x, z, tangent) along the slat centreline, from the front centre, anticlockwise seen from above."""
    r = R_CL; pts = []
    def line(p, q):
        L = math.dist(p, q); k = max(1, int(L*n_per_mm))
        for i in range(k): t = i/k; pts.append((p[0] + (q[0] - p[0])*t, p[1] + (q[1] - p[1])*t, math.atan2(q[1] - p[1], q[0] - p[0])))
    def arc(cx, cz, a0, sweep):
        k = max(4, int(r*math.radians(sweep)*n_per_mm))
        for i in range(k): a = math.radians(a0 + sweep*i/k); pts.append((cx + r*math.cos(a), cz + r*math.sin(a), a + math.pi/2))
    arc(0, HZ, 90, 90); line((-r, HZ), (-r, -HZ)); arc(0, -HZ, 180, 180); line((r, -HZ), (r, HZ)); arc(0, HZ, 0, 90)
    return pts
PTS = path(); _xy = np.array([(p[0], p[1]) for p in PTS]); _seg = np.linalg.norm(np.diff(np.vstack([_xy, _xy[:1]]), axis=0), axis=1)
_S = np.concatenate([[0], np.cumsum(_seg)]); TOTAL = float(_S[-1]); PITCH = TOTAL/F['n']; GAP = PITCH - F['slat_w']
def at(s):
    j = min(max(int(np.searchsorted(_S, s % TOTAL)) - 1, 0), len(PTS) - 1); return PTS[j]
SLAT_S = [(i + 0.5)*PITCH for i in range(F['n'])]; GAP_S = [i*PITCH for i in range(F['n'])]
MID = (F['n'] - 1)//2; DOOR = set(range(MID - F['door']//2, MID + F['door']//2 + 1))            # slats that will ride on the door
DOOR_GAPS = set(range(MID - F['door']//2 + 1, MID + F['door']//2 + 1))                         # gaps strictly inside the opening
DOOR_HALF_ANG = F['door']*PITCH/2/R_CL

def block(s, w, a, b, y0, y1):
    """A flat block at station s: w wide along the wall, from a to b across it (measured outward from the slat centreline)."""
    x, z, ang = at(s); t = (math.cos(ang), math.sin(ang)); n = (math.sin(ang), -math.cos(ang))
    c = [(x + t[0]*u + n[0]*v, z + t[1]*u + n[1]*v) for u, v in ((-w/2, a), (w/2, a), (w/2, b), (-w/2, b))]
    poly = [(px, -pz) for px, pz in c]
    if sum(p[0]*q[1] - q[0]*p[1] for p, q in zip(poly, poly[1:] + poly[:1])) < 0: poly = poly[::-1]
    return M.extrude(CS([poly]), y1 - y0).translate([0, 0, y0])
def pill(inset_): return hs.rrect(F['W'] - 2*inset_, F['D'] - 2*inset_, F['R'] - inset_)
def band(i0, i1, y0, y1): return M.extrude(pill(i0) - pill(i1), y1 - y0).translate([0, 0, y0])
def cyl(r, y0, y1, x=0.0, z=0.0, seg=160): return M.cylinder(y1 - y0, r, r, seg).translate([x, -z, y0])
def wbox(x0, x1, z0, z1, y0, y1): return M.cube([x1 - x0, z1 - z0, y1 - y0]).translate([x0, -z1, y0])
def door_wedge(extra=0.0, y0=-1.0, y1=80.0):
    """Everything behind the back arc's centre within the door's angle (plus extra, in radians)."""
    a = DOOR_HALF_ANG + extra; rr_ = 140.0; n = 24
    pts = [(0.0, HZ)] + [(rr_*math.sin(t), HZ + rr_*math.cos(t)) for t in np.linspace(-a, a, n)]        # build Y = -z: the back is +Y
    return M.extrude(CS([pts[::-1]]), y1 - y0).translate([0, 0, y0])

def frame():
    yoga = cyl(YR + F['yoga_clear'], -1, 80)
    i_face, i_back = F['inset'], F['inset'] + T
    rail = band(i_face + F['rail_set'], i_face + F['rail_set'] + F['rail_w'], F['y_feet'], F['y_ledge']) - yoga
    rail -= wbox(-F['notch_w']/2, F['notch_w']/2, -F['D']/2 - 1, -F['D']/2 + 14, F['y_feet'] + F['notch_left'], F['y_ledge'] + 1)   # cords out
    top = band(i_back + 0.3, i_back + 0.3 + F['top_in'], F['top_y0'], F['y_top0']) - yoga - door_wedge()
    a_in, a_out = -T/2 - F['post_t'], -T/2                                                   # posts: straight behind the slats
    posts = M.compose([block(s, F['post_w'], a_in, a_out, F['y_ledge'] - 0.5, F['top_y0'] + 0.5) for i, s in enumerate(SLAT_S) if i not in DOOR])
    nw = GAP - F['play']
    nubs = M.compose([block(s, nw, I_CL - (i_face + F['rail_set'] + F['rail_w']) + 0.3, T/2 - 0.3, F['y_ledge'] - 0.5, F['y_ledge'] + F['nub_h'])
                      for i, s in enumerate(GAP_S) if i not in DOOR_GAPS]) - yoga
    tabs = M.compose([M.extrude(hs.rrect(F['tab'], F['tab'], 3.0), F['y_ledge'] - F['y_feet']).rotate([0, 0, -sz*sx*F['tab_ang']])
                      .translate([sx*(F['R'] - 7.2 - F['tab']/2 + 1.0)*math.sin(math.radians(F['tab_ang'])),
                                  -sz*(HZ + (F['R'] - 7.2 - F['tab']/2 + 1.0)*math.cos(math.radians(F['tab_ang']))), F['y_feet']]) for sx in (-1, 1) for sz in (-1, 1)])
    out = rail + top + posts + nubs + tabs
    for i in peg_slats():                                                                    # small pegs that locate the wood top
        x, z, ang = at(SLAT_S[i]); n = (math.sin(ang), -math.cos(ang)); v = -T/2 - 0.3 - F['top_in']/2
        out += cyl(F['peg_d']/2, F['y_top0'] - 0.5, F['y_top0'] + F['peg_h'], x + n[0]*v, z + n[1]*v, 32)
    return out.as_original()
def peg_slats(): return [3, F['n'] - 4, MID - F['door']//2 - 3, MID + F['door']//2 + 3]
def peg_xz():
    o = []
    for i in peg_slats():
        x, z, ang = at(SLAT_S[i]); n = (math.sin(ang), -math.cos(ang)); v = -T/2 - 0.3 - F['top_in']/2; o.append([round(x + n[0]*v, 3), round(z + n[1]*v, 3)])
    return o
def slats(door=False): return [block(s, F['slat_w'], -T/2, T/2, F['y_ledge'], F['y_slat_top']) for i, s in enumerate(SLAT_S) if (i in DOOR) == door]
def tab_xz():
    r = F['R'] - 7.2 - F['tab']/2 + 1.0; a = math.radians(F['tab_ang'])
    return [[round(sx*r*math.sin(a), 2), round(sz*(HZ + r*math.cos(a)), 2)] for sx in (-1, 1) for sz in (-1, 1)]
def pucks(): return M.compose([M.cylinder(F['puck'][1], F['puck'][0]/2, F['puck'][0]/2, 48).translate([x, y, F['y_feet']]) for x in (-8, 8) for y in (-8, 8)])

def checks():
    Fm = frame(); out = {}
    assert Fm.status() == m3.Error.NoError and Fm.num_vert() > 0
    out['pieces'] = len(Fm.decompose()); out['n_slats'] = F['n']; out['pitch'] = round(PITCH, 3); out['gap'] = round(GAP, 3)
    out['on_frame'] = F['n'] - len(DOOR); out['on_door'] = len(DOOR); out['seat_play'] = F['play']
    out['slat_clash_mm3'] = round(max((s ^ Fm).volume() for s in slats() + slats(True)), 4)
    out['yoga_clash_mm3'] = round((Fm ^ cyl(YR + 1.0, 0, YH)).volume(), 4)                    # 1 mm all round the Yoga's widest rim
    lowering = Fm ^ cyl(YR + 0.8, -5, 90); out['lowers_over_yoga'] = bool(lowering.volume() < 1e-6)
    x0, zA, _ = at(SLAT_S[MID - F['door']//2 - 1]); x1, zB, _ = at(SLAT_S[MID + F['door']//2 + 1])
    out['door_clear_mm'] = round(math.dist((x0, zA), (x1, zB)) - F['post_w'], 1)
    b = Fm.bounding_box(); out['print_mm'] = [round(b[3] - b[0], 1), round(b[4] - b[1], 1), round(b[5] - b[2], 1)]
    out['cm3'] = round(Fm.volume()/1000, 1); out['grams'] = round(Fm.volume()/1000*1.24); out['pegs_xz'] = peg_xz(); out['feet_xz'] = tab_xz()
    out['perimeter'] = round(TOTAL, 1); out['inches'] = [round(F['W']/25.4, 1), round(F['D']/25.4, 1)]
    return out

def export(out='/home/claude/robot/fab/pill-frame'):
    import os; os.makedirs(out, exist_ok=True)
    Fm = frame(); t = hs.tm((Fm + pucks()).translate([0, 0, -F['y_feet']]), world=False)
    t.apply_translation([-t.bounds[0][0], -t.bounds[0][1], 0]); assert t.is_watertight; t.export(f'{out}/pill-frame-print.stl')
    P = dict(frame=h.pack(hs.tm(Fm, True)), slats=h.pack(hs.tm(M.compose(slats()), True)), door_slats=h.pack(hs.tm(M.compose(slats(True)), True)))
    json.dump(dict(parts=P, meta=dict(F, **checks())), open(f'{out}/frame.json', 'w'))
    return t.bounds.round(1).tolist()

if __name__ == '__main__':
    for k, v in checks().items(): print(k, v)
    if 'export' in sys.argv: print(export())
