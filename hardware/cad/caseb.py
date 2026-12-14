"""Screen case B, v1 (Jason, 9 Dec 2026): black printed front, a shadow gap, a basswood back. Cables stay exposed.

Three parts round the 7 inch screen, plus the neck bracket Jason already has (swivel.bracket, unchanged):
  front  printed, face down. Lip + glass pocket + board bay (the same pockets as the wooden case, cad/frame.py) and five posts
         that rise through the gap to the wood, so his short case screws reach: head on the wood, straight into a post.
  gap    printed, flat. The inset ring that makes the shadow line; its three tongues hold the board in (as the old keeper did);
         open on the right for the plugs; a chin block at the bottom middle gives the old bracket its edge to hook under.
  back   one layer of 2.54 basswood, 4.5 mm bigger than the front all round; a notch for the bracket, a bite for the plugs.
Frame-local coordinates as hub_stand (u across, v up from the old case's bottom edge, w out of the face; the old case's back
plane is w = -12.7 and stays the plane the bracket sits on)."""
import json, math, os, sys, numpy as np, trimesh, manifold3d as m3
from shapely.geometry import box as sbox, Point
from shapely.ops import unary_union
from shapely import affinity
import hub_stand as hs, hub_v1 as h, swivel as sw, frame as f
M = m3.Manifold; CS = m3.CrossSection
hs.setup_back()
OUT = '/home/claude/robot/fab/case-b'
T = 2.54
B = dict(w=178.0, h=136.0, r=10.0,            # front. 136 x r10 (was 132 x r14): the board's ear pockets broke through the rounder corners
         lip=2.0, glass=5.08, board=2.54,     # depths, front to back: lip, glass + panel, circuit board (as the wooden case)
         gap=7.5, inset=2.0,                  # the shadow gap and how far its ring sits in from the front's edge
         grow=4.5,                            # the wood is this much bigger all round
         post_d=6.5, pilot=2.4, post_hole=6.9, clear=3.4,
         posts=[(-45.0, 59.3), (45.0, 59.3), (-45.0, -59.3), (45.0, -59.3)], bpost=(0.0, -62.0),
         plug=(-16.0, 50.0), chin_u=19.0, cham=1.0)
CY = hs.FH/2                                  # 70.5: the screen's centre, v
W_BACKPLANE = -hs.FT                          # -12.7: wood front face = gap ring's back = where the bracket sits
W_GAP0 = W_BACKPLANE + B['gap']               # -5.2: front part's back plane (top of the board bay)
W_FRONT = W_GAP0 + B['board'] + B['glass'] + B['lip']     # +4.42
def ext(g, w0, w1):
    return M.extrude(hs.cs_from(g), w1 - w0).translate([0, CY, w0])
def rr(w, hgt, r, cx=0, cy=0): return f.rr(w, hgt, r, cx, cy)
OUTL = rr(B['w'], B['h'], B['r'])
ALLP = B['posts'] + [B['bpost']]
def front():
    w0 = W_GAP0; wb = w0 + B['board']; wg = wb + B['glass']
    body = ext(OUTL, w0, W_FRONT)
    ch = B['cham']; shell = M.hull(M.compose([ext(OUTL, w0, W_FRONT - ch), ext(rr(B['w'] - 2*ch, B['h'] - 2*ch, B['r'] - ch), W_FRONT - 0.01, W_FRONT)]))
    body = body ^ shell
    body = body - ext(rr(*f.F['win']), wg - 0.01, W_FRONT + 0.01) - ext(f.pocket, wb - 0.01, wg) - ext(f.earbay, w0 - 0.01, wb)
    for x, y in ALLP:
        body = body + M.cylinder(B['gap'] + 0.01, B['post_d']/2, B['post_d']/2, 48).translate([x, CY + y, W_BACKPLANE])
    for x, y in ALLP:
        body = body - M.cylinder(13.5, B['pilot']/2, B['pilot']/2, 24).translate([x, CY + y, W_BACKPLANE - 0.01])
    return body
def gap_shape():
    o = rr(B['w'] - 2*B['inset'], B['h'] - 2*B['inset'], B['r'] - B['inset'])
    chin = sbox(-B['chin_u'], -CY, B['chin_u'], -B['h']/2 + B['inset'] + 1)          # down to the old case's bottom edge (v = 0)
    g = unary_union([o, chin]) - f.keep_open - sbox(80.0, B['plug'][0], 120.0, B['plug'][1])
    return g - unary_union([Point(p).buffer(B['post_hole']/2, resolution=24) for p in ALLP])
def gap(): return ext(gap_shape(), W_BACKPLANE, W_GAP0)
def back_shape():
    o = rr(B['w'] + 2*B['grow'], B['h'] + 2*B['grow'], B['r'] + B['grow'])
    pu = sw.S_['plate_u'] + 0.6; notch = sbox(-pu, -CY - 12, pu, -CY + sw.S_['plate_top'] + 0.6 - 3).union(rr(2*pu, 8, 3, 0, -CY + sw.S_['plate_top'] + 0.6 - 4))
    bite = sbox(84.0, B['plug'][0], 120.0, B['plug'][1])
    holes = unary_union([Point(p).buffer(B['clear']/2, resolution=24) for p in B['posts']])
    return o - notch - bite - holes
def back(): return ext(back_shape(), W_BACKPLANE - T, W_BACKPLANE)
def module():
    """The screen itself, for checks: glass + panel block, board with its ears, a keep-out for the tall parts on its back."""
    wb = W_GAP0 + B['board']
    glass = ext(rr(164.3, 99.2, 0.5), wb + 0.05, wb + B['glass'] - 0.05)
    ears = unary_union([rr(165.0, 108.0, 0.5)] + [sbox(min(sx*53, sx*82.5), min(sy*55.5, sy*63), max(sx*53, sx*82.5), max(sy*55.5, sy*63)) for sx in (-1, 1) for sy in (-1, 1)])
    board = ext(ears, W_GAP0 + 0.6, wb - 0.1)
    tall = ext(rr(150.0, 96.0, 2.0), W_GAP0 - 7.0, W_GAP0 + 0.6)
    return glass, board, tall
def checks():
    Fr, Gp, Bk, Br = front(), gap(), back(), sw.bracket(); gl, bd, tall = module(); out = {}
    for n, a in (('front', Fr), ('gap', Gp), ('back', Bk)):
        assert a.status() == m3.Error.NoError, n; out[n + '_bodies'] = len(a.decompose()); out[n + '_g'] = round(a.volume()*1.24/1000, 1)
    out['back_g'] = round(Bk.volume()*0.16/1000, 1)                                   # basswood, about 0.16 g per cm3... light
    pairs = dict(front_gap=(Fr, Gp), front_back=(Fr, Bk), gap_back=(Gp, Bk), bracket_front=(Br, Fr), bracket_gap=(Br, Gp), bracket_back=(Br, Bk),
                 glass_front=(gl, Fr), board_front=(bd, Fr), board_gap=(bd, Gp), tall_gap=(tall, Gp), tall_back=(tall, Bk), tall_bracket=(tall, Br))
    for n, (a, b_) in pairs.items(): out[n + '_mm3'] = round((a ^ b_).volume(), 3)
    N = sw.neck()                                                                     # today's neck, print frame
    out['neck_vs_case_mm3'] = round(sum((hs.P(a) ^ N).volume() for a in (Fr, Gp, Bk)), 3)
    # how the bracket is held: lip under the chin, screw into the middle post
    lipbox = hs.lbox(-sw.S_['lip_u'], sw.S_['lip_u'], -sw.S_['lip'], 0.0, sw.WP - 0.5, sw.WP + sw.S_['lip_d'])
    chin_above = hs.lbox(-sw.S_['lip_u'], sw.S_['lip_u'], 0.0, 0.4, sw.WP + 0.3, sw.WP + sw.S_['lip_d'])
    out['chin_over_lip_mm3'] = round((chin_above ^ Gp).volume(), 1); out['chin_full_mm3'] = round(chin_above.volume(), 1)
    out['bracket_screw_into_post_mm'] = round(10.0 - sw.S_['under_head'], 1); out['wood_screw_into_post_mm'] = round(10.0 - T, 2)
    out['pilot_floor_to_face_mm'] = round(W_FRONT - (W_BACKPLANE + 13.5), 2)
    out['thick_mm'] = round(W_FRONT - (W_BACKPLANE - T), 2); out['front_mm'] = (B['w'], B['h']); out['wood_mm'] = (B['w'] + 2*B['grow'], B['h'] + 2*B['grow'])
    out['tongue_on_board_mm3'] = round((ext(f.pocket, W_BACKPLANE, W_GAP0) ^ Gp).volume()/B['gap'], 1)        # area of the tongues over the board, mm2
    gs = gap_shape(); out['gap_pieces'] = 1 if gs.geom_type == 'Polygon' else len(gs.geoms)
    bs = back_shape(); out['back_pieces'] = 1 if bs.geom_type == 'Polygon' else len(bs.geoms)
    return out
def face_down(man):                      # front face on the bed
    a = man.rotate([0, 180, 0]); b0 = a.bounding_box(); return a.translate([-(b0[0] + b0[3])/2, -(b0[1] + b0[4])/2, -b0[2]])
def flat(man):                           # tray-side face on the bed
    b0 = man.bounding_box(); return man.translate([-(b0[0] + b0[3])/2, -(b0[1] + b0[4])/2, -b0[2]])
def export():
    os.makedirs(OUT, exist_ok=True); rep = {}
    for name, man in (('case-b-front-print', face_down(front())), ('case-b-gap-ring-print', flat(gap().rotate([0, 180, 0])))):
        t = hs.tm(man, world=False); p = f'{OUT}/{name}.stl'; t.export(p); r = trimesh.load(p)
        rep[name] = dict(watertight=bool(r.is_watertight), bodies=len(r.split(only_watertight=False)), size=[round(float(x), 1) for x in r.extents],
                         grams=round(float(r.volume)*1.24/1000, 1), overhang_mm2=hs.overhang_mm2(r))
    g = back_shape(); W_, H_ = 200, 160; dx, dy = 100, 80; cut = []
    for ring in [g.exterior] + list(g.interiors):
        pts = list(ring.coords); cut.append('<path d="M' + ' L'.join(f'{x + dx:.3f},{dy - y:.3f}' for x, y in pts[:-1]) + ' Z"/>')
    open(f'{OUT}/case-b-back-cut.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W_}mm" height="{H_}mm" viewBox="0 0 {W_} {H_}">\n<g fill="none" stroke="#ff0000" stroke-width="0.1">\n' + '\n'.join(cut) + '\n</g>\n</svg>\n')
    rep['svg'] = dict(sheet=(W_, H_), piece=[round(v, 2) for v in g.bounds], paths=len(cut))
    return rep
def scene():
    gl, bd, tall = module()
    P_ = {n: h.pack(hs.tm(a, world=False)) for n, a in (('front', front()), ('gap', gap()), ('back', back()), ('bracket', sw.bracket()), ('glass', gl), ('board', bd))}
    json.dump(dict(parts=P_, meta=dict(CY=CY, wf=W_FRONT, w_back=W_BACKPLANE - T)), open('/home/claude/robot/stand2/head/caseb.json', 'w'))
if __name__ == '__main__':
    print(json.dumps(checks(), indent=0))
    if 'export' in sys.argv: print(json.dumps(export()))
    if 'scene' in sys.argv: scene(); print('scene json written')
