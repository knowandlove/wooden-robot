"""Printed hardware for the slatted head and the ring body: screw-together spacers, bolts and knobs.
No metal rods, nuts, washers or tall rubber feet. Jason chose this on 4 Dec 2026 (body and head, matte black knobs).

How it works: every spacer has a threaded peg on top. The peg goes through a ring's 6.6 mm hole and the next
spacer screws onto it, clamping that ring. A bolt starts each chain (hex head in the foot pockets under the body,
or in front of head ring 1, behind the screen frame). A knob ends it (on the body cap, on the head's back cap).
The laser cut files do not change: same 6.6 mm holes, same 11.4 mm hex pockets, same 6.92 mm gaps.

Threads are single-start, right-hand (turn clockwise to tighten), 2 mm pitch, made by twisting a 2D outline.
Run order for the review model: tvhead.py -> body_fab.py -> printed_hw.py -> ../tvhead/build.py"""
import math, os, json, zipfile, numpy as np, trimesh, manifold3d as m3
import hub_v1 as h
M = m3.Manifold
OUT = '/home/claude/robot/fab/hw1'
T = 2.54; GAP = 6.92                      # wood sheet, spacer body (= the gap between rings, body and head)
P = 2.0; DMAJ = 6.2; DEPTH = 0.8          # thread pitch, peg outside diameter (holes are 6.6), thread depth
CREST, FLANK = 0.3, 0.7                   # axial lengths of the flat crest and of each flank; root = the rest
C = 0.30                                  # radial clearance in every socket; the fit test tries 0.2 / 0.3 / 0.4
ENG = 4.0; SOCK = ENG + 0.5               # how far a peg reaches into the next part; socket depth (spare for thin wood)
OD = 13.0                                 # spacer outside diameter (same as the plain spacers)
HEX, HEAD_T = 11.0, 2.2                   # bolt head across flats (foot pocket is 11.4) and thickness (pocket is 2.54 deep)
KD, KH, FLUTES = 12.0, 6.1, 20            # body knob: diameter, height, number of grooves
HKD, HFLUTES = 10.0, 16                   # head knob is smaller: the lower rods sit 6.4 mm from the back cap's edge
SEG, DZ = 64, 0.12                        # thread outline points, height per twist step
RMAJ = DMAJ/2; RMIN = RMAJ - DEPTH; ROOT = P - CREST - 2*FLANK
assert ROOT > 0.1 and RMAJ < 3.3 - 0.15, 'peg must pass the 6.6 mm laser holes'
PEG = T + ENG                             # through one sheet, then into the next part
PEG_TALL = 2*T + ENG                      # through the body cap (two sheets)

def prof(u):                              # thread radius at axial position u along one pitch
    u %= P
    if u < CREST: return RMAJ
    u -= CREST
    if u < FLANK: return RMAJ - DEPTH*u/FLANK
    u -= FLANK
    if u < ROOT: return RMIN
    return RMIN + DEPTH*(u - ROOT)/FLANK

def section(extra=0.0):
    pts = []
    for i in range(SEG):
        th = 2*math.pi*i/SEG; r = prof(-P*th/(2*math.pi)) + extra
        pts.append((r*math.cos(th), r*math.sin(th)))
    return m3.CrossSection([pts])

def helix(L, extra=0.0, z0=0.0):          # positive twist = counter-clockwise going up = right-hand thread
    return M.extrude(section(extra), L, max(2, int(round(L/DZ))), 360.0*L/P).translate([0, 0, z0])

def cone(h_, r0, r1, z0=0.0, seg=64): return M.cylinder(h_, r0, r1, seg).translate([0, 0, z0])

def peg(L):                               # male thread with a chamfered tip, from z=0 up to L
    ch = 0.6
    clip = cone(L - ch, RMAJ + 0.05, RMAJ + 0.05) + cone(ch, RMAJ + 0.05, RMIN - 0.1, L - ch)
    return helix(L) ^ clip

def socket_cut(depth, c=C, through=False):    # female thread cutter opening at z=0, going up
    cut = helix(depth + 0.02, c, -0.01) + cone(0.9, RMAJ + c + 0.45, RMAJ + c - 0.45, -0.01)
    if through: cut = cut + cone(0.9, RMAJ + c - 0.45, RMAJ + c + 0.45, depth - 0.89)
    return cut

def chamfered_cyl(hh, r, ch_lo, ch_hi, seg=96):
    parts = [cone(ch_lo, r - ch_lo, r, 0, seg)] if ch_lo else []
    parts.append(cone(hh - ch_lo - ch_hi, r, r, ch_lo, seg))
    if ch_hi: parts.append(cone(ch_hi, r, r - ch_hi, hh - ch_hi, seg))
    return M.batch_boolean(parts, m3.OpType.Add)

def spacer(tall=False):                   # socket underneath, peg on top
    body = chamfered_cyl(GAP, OD/2, 0.35, 0.35) - socket_cut(SOCK)
    return body + peg(PEG_TALL if tall else PEG).translate([0, 0, GAP - 0.01])

def hexagon(af, hh, z0=0.0):
    R = af/math.sqrt(3)
    pts = [(R*math.cos(math.radians(30 + 60*i)), R*math.sin(math.radians(30 + 60*i))) for i in range(6)]
    return M.extrude(m3.CrossSection([pts]), hh).translate([0, 0, z0])

def bolt(peg_len=PEG):                    # hex head on the bed, peg up
    R = HEX/math.sqrt(3)
    head = hexagon(HEX, HEAD_T) ^ cone(HEAD_T, HEX/2 + 0.25, HEX/2 + 0.25 + HEAD_T*1.2)   # softened bottom corners
    return head + peg(peg_len).translate([0, 0, HEAD_T - 0.01])

def knob(solid=False, head=False):        # as used: socket at the bottom, flat fluted top. Printed upside down.
    d, n, fr, dep = (HKD, HFLUTES, 0.45, 0.3) if head else (KD, FLUTES, 0.55, 0.4)
    r = d/2
    body = chamfered_cyl(KH, r, 0.3, 0.7, 128)
    fl = [cone(KH + 0.4, fr, fr, -0.2, 16).translate([(r + fr - dep)*math.cos(2*math.pi*i/n), (r + fr - dep)*math.sin(2*math.pi*i/n), 0]) for i in range(n)]
    body = body - M.batch_boolean(fl, m3.OpType.Add)
    return body if solid else body - socket_cut(SOCK)

def test_nut(c, dots):                    # hex nut with a through thread at clearance c, 1-3 dots on top
    H_ = 6.0
    n = hexagon(13.0, H_) - socket_cut(H_, c, through=True)
    for i in range(dots):
        n = n - cone(0.6, 0.15, 0.8, H_ - 0.59, 16).translate([-2.6 + 2.6*i if dots == 3 else (-1.3 + 2.6*i if dots == 2 else 0), 5.0, 0])
    return n

def tm_of(m):
    me = m.to_mesh(); return trimesh.Trimesh(np.array(me.vert_properties)[:, :3], np.array(me.tri_verts), process=False)

def flip(m):                              # turn over for printing (rotation keeps the thread right-handed)
    m = m.rotate([180, 0, 0]); b = m.bounding_box(); return m.translate([0, 0, -b[2]])

def plate(items, pitch, name):            # items: list of (manifold, count); laid out in a centred grid
    flat = [mm for mm, n in items for _ in range(n)]
    cols = math.ceil(math.sqrt(len(flat))); rows = math.ceil(len(flat)/cols)
    x0 = 150 - (cols - 1)*pitch/2; y0 = 150 - (rows - 1)*pitch/2; placed = []
    for i, mm in enumerate(flat):
        placed.append(mm.translate([x0 + (i % cols)*pitch, y0 + (i // cols)*pitch, 0]))
    all_ = M.compose(placed); t = tm_of(all_)
    assert t.is_watertight, name
    b = t.bounds; assert b[0][0] > 5 and b[1][0] < 295 and b[0][1] > 5 and b[1][1] < 295, (name, b)
    t.export(f'{OUT}/{name}'); return dict(name=name, parts=len(flat), tris=len(t.faces), mb=round(os.path.getsize(f'{OUT}/{name}')/1e6, 1))

def mate_check():                         # a peg inside a socket of the same phase must not touch it
    out = {}
    for c in (0.2, 0.3, 0.4):
        L = 6.0; p = helix(L); nut = cone(L, 6, 6) - helix(L + 0.02, c, -0.01)
        out[c] = round((p ^ nut).volume(), 4)
    lock = cone(6.0, 6, 6) - helix(6.02, 0.0, -0.01)          # zero clearance still must not overlap
    out['overlap_at_0'] = round((helix(6.0) ^ lock).volume(), 4)
    out['grip_mm'] = round(RMAJ - (RMIN + C), 2)              # radial bite of the peg crests into the socket
    return out

def model_meshes():                       # for the review page: knobs on the body cap and on the head's back cap, head spacers
    import body_fab as bf
    SOLE = h.DECK_TOP + T; ZF = 52.0; FR_T = 5*T; PITCH = T + GAP; N = 9
    RODS = [(54, 18), (-54, 18), (54, 76), (-54, 76)]                        # same as tvhead.py (not imported: it rewrites parts.json)
    kn = tm_of(knob(solid=True)); hkn = tm_of(knob(solid=True, head=True)); top = bf.CAP_Y + bf.CAP_N*T; zback = ZF - FR_T - PITCH*(N + 1) + T/2 - T
    bk, hk, hs = [], [], []
    for (x, z) in bf.rods:
        m = kn.copy(); m.apply_transform(trimesh.transformations.rotation_matrix(-math.pi/2, [1, 0, 0])); m.apply_translation((x, top, z)); bk.append(m)
    for (x, y) in RODS:
        m = hkn.copy(); m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0])); m.apply_translation((x, SOLE + y, zback)); hk.append(m)
        for k in range(1, N + 1):
            zf_next = ZF - FR_T - PITCH*(k + 1) + T/2                       # front face of the next ring; the spacer fills the gap behind ring k
            c = trimesh.creation.annulus(3.4, OD/2, GAP, sections=24); c.apply_translation((x, SOLE + y, zf_next + GAP/2)); hs.append(c)
    cat = trimesh.util.concatenate
    return dict(bknobs=h.pack(cat(bk)), hknobs=h.pack(cat(hk)), hspacers=h.pack(cat(hs)))

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    mc = mate_check(); print('mate', mc)
    assert all(mc[c] < 0.05 for c in (0.2, 0.3, 0.4)) and mc['grip_mm'] >= 0.45
    S, ST, B, K, HK = spacer(), spacer(True), bolt(), flip(knob()), flip(knob(head=True))
    print('head knob wall at groove roots mm', round(HKD/2 - 0.3 - (RMAJ + C), 2))
    for nm, mm in (('spacer', S), ('tall', ST), ('bolt', B), ('knob', K), ('head knob', HK)):
        t = tm_of(mm); assert t.is_watertight, nm
        print(nm, 'size', np.round(t.extents, 2), 'volume cm3', round(mm.volume()/1000, 2), 'tris', len(t.faces))
    assert abs(S.bounding_box()[5] - (GAP + PEG)) < 0.02 and abs(ST.bounding_box()[5] - (GAP + PEG_TALL)) < 0.02
    res = []
    res.append(plate([(bolt(T + 6.0), 1), (test_nut(0.2, 1), 1), (test_nut(0.3, 2), 1), (test_nut(0.4, 3), 1)], 20, 'hw1-1-thread-test.stl'))
    res.append(plate([(K, 5), (HK, 5), (B, 9)], 17, 'hw1-2-knobs-and-bolts-BLACK.stl'))
    res.append(plate([(S, 38)], 17, 'hw1-3-head-spacers.stl'))
    res.append(plate([(S, 38), (ST, 5)], 17, 'hw1-4-body-spacers.stl'))
    print(res)
    with zipfile.ZipFile(f'{OUT}/hw1-printed-hardware.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for r in res: z.write(f"{OUT}/{r['name']}", r['name'])
    print('zip MB', round(os.path.getsize(f'{OUT}/hw1-printed-hardware.zip')/1e6, 1))
    pj = '/home/claude/robot/tvhead/parts.json'; d = json.load(open(pj))
    for k in ('rods', 'brods'): d['parts'].pop(k, None)
    d['parts'].update(model_meshes()); json.dump(d, open(pj, 'w')); print('model updated:', sorted(d['parts']))
