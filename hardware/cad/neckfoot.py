"""Neck FOOT for the pill top (8 Dec 2026): how the neck is held in the wood top's round hole, with no glue.

The neck comes up through the hole from underneath. A thin flange stays under the wood (1 mm above the Yoga), four lugs sit in
the hole's four notches (they stop the neck twisting when the motor pushes), and a black ring screws down from above and clamps
the wood. Coarse printed thread: pitch 3 mm, 1.1 deep, 45 degree flanks both ways, so it prints without supports in either part.

This file makes the real RING and a short TEST FOOT (the bottom 13 mm of the neck) so the thread and the fit in the wood can be
tried before the long neck print. neckmotor.py will reuse foot() for the real neck.
Build frame: X = x, Y = -z, Z = y, neck axis at the origin."""
import json, math, sys, numpy as np, manifold3d as m3, trimesh
import hub_stand as hs, hub_v1 as h, pilltop as pt
M = m3.Manifold; CS = m3.CrossSection
T = h.T; ZN = pt.TP['zn']; Y_TOP0 = pt.TP['y0']; Y_TOP = Y_TOP0 + 2*T
FT = dict(major=pt.TP['neck_r'] - 0.6, depth=1.1, pitch=3.0, flat=0.4, cl=0.4, bore=40.0,
          under_r=pt.TP['under_r'], under_t=2.0, ring_r=pt.TP['ring_r'], ring_h=6.0, ring_ch=1.0,
          key_w=pt.TP['key_w'] - 0.4, key_r=pt.TP['neck_r'] + pt.TP['key_d'] - 0.3, key_below_top=0.5, thr_below_top=1.0, lead=1.2)
Y_RING = Y_TOP + FT['ring_h']; Y_THR0 = Y_TOP - FT['thr_below_top']; Y_UNDER = Y_TOP0 - FT['under_t']
assert abs(2*FT['flat'] + 2*FT['depth'] - FT['pitch']) < 1e-9                      # flat, 45 deg flank, flat, 45 deg flank = one pitch

def profile(u):
    """Thread height (0..1) at axial position u within one pitch: root flat, up flank, crest flat, down flank."""
    P, f, d = FT['pitch'], FT['flat'], FT['depth']; u = u % P
    if u < f: return 0.0
    if u < f + d: return (u - f)/d
    if u < 2*f + d: return 1.0
    return 1.0 - (u - 2*f - d)/d
def thread(y0, y1, grow=0.0, seg=360, dz=0.05):
    """Right-hand thread solid from y0 to y1, built point by point on the true helix (a twisted extrusion cuts 0.2 mm chords).
    Radius at (angle t, height z) = root + depth * profile(z - pitch * t / 2 pi): tied to height, so male and female always line up."""
    P = FT['pitch']; root = FT['major'] - FT['depth'] + grow; nz = int(math.ceil((y1 - y0)/dz)); zs = np.linspace(y0, y1, nz + 1); th = 2*np.pi*np.arange(seg)/seg
    prof = np.vectorize(profile)
    rr = root + FT['depth']*prof(zs[:, None] - P*th[None, :]/(2*np.pi))                       # (nz + 1, seg)
    V = np.stack([rr*np.cos(th)[None, :], rr*np.sin(th)[None, :], np.repeat(zs[:, None], seg, axis=1)], axis=-1).reshape(-1, 3)
    i = np.arange(seg); i1 = (i + 1) % seg; tris = []
    for j in range(nz):
        a0, a1, b0, b1 = j*seg + i, j*seg + i1, (j + 1)*seg + i, (j + 1)*seg + i1
        tris += [np.stack([a0, a1, b1], axis=1), np.stack([a0, b1, b0], axis=1)]
    c0, c1 = len(V), len(V) + 1; V = np.vstack([V, [0, 0, y0], [0, 0, y1]])
    tris += [np.stack([np.full(seg, c0), i1, i], axis=1), np.stack([np.full(seg, c1), nz*seg + i, nz*seg + i1], axis=1)]
    out = M(m3.Mesh(vert_properties=V.astype(np.float32), tri_verts=np.vstack(tris).astype(np.uint32)))
    assert out.status() == m3.Error.NoError and out.volume() > 0; return out
def cyl(r, y0, y1, seg=256): return M.cylinder(y1 - y0, r, r, seg).translate([0, 0, y0])
def rev(pts, seg=256):
    """Solid of revolution from an outline given as (radius, height) points, anticlockwise."""
    return M.revolve(CS([pts]), seg)
def clean(man):
    """Boolean leftovers make the STL reload unsealed: weld points closer than 0.1 micron, drop collapsed triangles and zero-volume flakes."""
    me = man.to_mesh(); t = trimesh.Trimesh(np.array(me.vert_properties)[:, :3].astype(np.float64), np.array(me.tri_verts), process=False)
    t.merge_vertices(digits_vertex=4); f = t.faces
    t.update_faces((f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])); t.remove_unreferenced_vertices()
    out = M(m3.Mesh(vert_properties=np.asarray(t.vertices, dtype=np.float32), tri_verts=np.asarray(t.faces, dtype=np.uint32)))
    assert out.status() == m3.Error.NoError, out.status()
    keep = [p for p in out.decompose() if p.volume() > 1.0]; assert len(keep) == 1, len(keep)
    return keep[0]

def foot(y_top=None, bore=True):
    """Under-flange, lugs, plain tube inside the wood, thread above it. y_top = where the threaded tube ends (ring top by default)."""
    y_top = Y_RING if y_top is None else y_top; Rm, Ru = FT['major'], FT['under_r']; root = Rm - FT['depth']
    # one turned body: flange with a small bottom chamfer, then the plain tube up to just past where the thread starts.
    # The plain part is 0.05 bigger than the thread's crest so the two surfaces never lie on top of each other.
    body = rev([(1.0, Y_UNDER), (Ru - 0.4, Y_UNDER), (Ru, Y_UNDER + 0.4), (Ru, Y_TOP0), (Rm + 0.05, Y_TOP0), (Rm + 0.05, Y_THR0), (1.0, Y_THR0)])
    env = rev([(1.0, Y_THR0 - 0.6), (Rm + 1.0, Y_THR0 - 0.6), (Rm + 1.0, y_top - FT['lead']), (root - 0.15, y_top), (1.0, y_top)])   # lead-in at the top
    thr = thread(Y_THR0 - 0.5, y_top + 0.5) ^ env
    keys = M.compose([M.cube([FT['key_r'] - 41.0, FT['key_w'], Y_TOP - FT['key_below_top'] - Y_TOP0 + 0.3]).translate([41.0, -FT['key_w']/2, Y_TOP0 - 0.3])
                      .rotate([0, 0, a]) for a in pt.TP['key_ang']])
    out = body + thr + keys
    if bore: out = out - rev([(0.0, Y_UNDER - 1), (FT['bore'] + 1.6, Y_UNDER - 1), (FT['bore'], Y_UNDER + 0.6), (FT['bore'], y_top + 1), (0.0, y_top + 1)])
    return clean(out)
def ring():
    r, ch = FT['ring_r'], FT['ring_ch']; Rm = FT['major']; minor = Rm - FT['depth'] + FT['cl']    # minor = crest of the ring's own ridges
    body = rev([(minor - 0.4, Y_TOP), (r, Y_TOP), (r, Y_RING - ch), (r - ch, Y_RING), (minor - 0.4, Y_RING)])
    cut = thread(Y_TOP - FT['pitch'], Y_RING + FT['pitch'], grow=FT['cl'])
    lead = rev([(0.0, Y_TOP - 0.5), (Rm + FT['cl'] + 0.9, Y_TOP - 0.5), (minor - 0.3, Y_TOP + 1.2), (0.0, Y_TOP + 1.2)])     # lead-in at the bottom
    return clean(body - cut - lead)
def top3(): return (pt.solid(pt.layer(True), Y_TOP0, Y_TOP0 + T) + pt.solid(pt.layer(False), Y_TOP0 + T, Y_TOP)).translate([0, ZN, 0])    # the wood top, moved so its hole (build Y = +40) is on this file's axis

def layer_check(P, step=0.2):
    b = P.bounding_box(); prev = None; worst = []; z = b[2] + step/2
    while z < b[5]:
        cs = P.slice(z)
        if prev is not None:
            a = (cs - prev.offset(0.45, m3.JoinType.Round)).area()
            if a > 0.5: worst.append((round(z - b[2], 2), round(a, 1)))
        prev = cs; z += step
    return worst
def checks():
    out = {}; F, R = foot(), ring(); W = top3()
    for n, mm in (('foot', F), ('ring', R)): assert mm.status() == m3.Error.NoError and len(mm.decompose()) == 1, n
    out['foot_in_wood_mm3'] = round((F ^ W).volume(), 3); out['ring_in_wood_mm3'] = round((R ^ W).volume(), 3)
    out['ring_on_foot_mm3'] = round((R ^ F).volume(), 3)
    out['axial_play'] = {s: round((R.translate([0, 0, s]) ^ F).volume(), 2) for s in (-0.6, -0.3, 0.3, 0.6)}
    out['side_play'] = {s: round((R.translate([s, 0, 0]) ^ F).volume(), 2) for s in (0.3, 0.6)}
    P = FT['pitch']
    # screwing: clockwise seen from above (negative angle about Z) must take the ring DOWN on a right-hand thread
    out['unscrew_clear_mm3'] = round(max((R.rotate([0, 0, a]).translate([0, 0, P*a/360.0]) ^ F).volume() for a in (30, 90, 200, 360, 540)), 3)
    out['wrong_hand_mm3'] = round((R.rotate([0, 0, 90]).translate([0, 0, -P*90/360.0]) ^ F).volume(), 1)
    out['thread_overlap_mm'] = round(FT['major'] - (FT['major'] - FT['depth'] + FT['cl']), 2); out['turns'] = round(FT['ring_h']/P, 2)
    out['ring_bore_min_r'] = round(FT['major'] - FT['depth'] + FT['cl'], 2)
    out['lug_play_mm'] = dict(side=round((pt.TP['key_w'] - FT['key_w'])/2, 2), end=round(pt.TP['neck_r'] + pt.TP['key_d'] - FT['key_r'], 2), tube_in_hole=round(pt.TP['neck_r'] - FT['major'], 2))
    out['under_flange_over_yoga_mm'] = round(Y_UNDER - h.YOGA['H'], 2)
    out['foot_top_vs_ring_top_mm'] = round(Y_RING - Y_RING, 2)
    Fp, Rp = print_parts()
    out['foot_print_mm'] = [round(v, 1) for v in (Fp.bounding_box()[3] - Fp.bounding_box()[0], Fp.bounding_box()[5] - Fp.bounding_box()[2])]
    out['ring_print_mm'] = [round(v, 1) for v in (Rp.bounding_box()[3] - Rp.bounding_box()[0], Rp.bounding_box()[5] - Rp.bounding_box()[2])]
    out['grams'] = dict(foot=round(F.volume()*1.24e-3, 1), ring=round(R.volume()*1.24e-3, 1))
    out['foot_layers_unsupported'] = layer_check(Fp); out['ring_layers_unsupported'] = layer_check(Rp)
    return out
def print_parts():
    Fp = foot().translate([0, 0, -Y_UNDER]); Rp = ring().translate([0, 0, -Y_TOP])
    return Fp, Rp
def export(out='/home/claude/robot/fab/neck-foot'):
    import os; os.makedirs(out, exist_ok=True)
    Fp, Rp = print_parts(); gap = 6.0
    both = M.compose([Rp.translate([FT['ring_r'], FT['ring_r'], 0]), Fp.translate([2*FT['ring_r'] + gap + FT['under_r'], FT['ring_r'], 0])])
    t = hs.tm(both, world=False); t.export(f'{out}/neck-foot-test-print.stl')
    t2 = trimesh.load(f'{out}/neck-foot-test-print.stl'); parts = t2.split(); assert t2.is_watertight and len(parts) == 2, len(parts)
    tr = hs.tm(Rp.translate([FT['ring_r'], FT['ring_r'], 0]), world=False); tr.export(f'{out}/neck-ring-print.stl')
    mv = lambda man: man.translate([0, -ZN, 0])
    P = dict(foot=h.pack(hs.tm(mv(foot()), True)), ring=h.pack(hs.tm(mv(ring()), True)))
    json.dump(dict(parts=P, meta=dict(FT, y_ring=Y_RING, y_under=Y_UNDER, y_thr0=Y_THR0, zn=ZN, **checks())), open(f'{out}/foot.json', 'w'))
    return t2.extents.round(2).tolist(), [p.extents.round(2).tolist() for p in parts]

if __name__ == '__main__':
    for k, v in checks().items(): print(k, v)
    if 'export' in sys.argv: print('stl', export())
