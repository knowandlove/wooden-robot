"""Pill base WOOD TOP: two layers of 2.54 mm basswood, glued. Sits on the frame's top rail, located by the frame's 4 pegs.

Jason's locks (7 Dec 2026): the pill; dark laser edge kept on the top; cartridge stands in a slot in the top.
Mine, to flag to him (candidates):
  - neck opening: ONE round hole, r 44.5, through BOTH layers at z = -40 (the neck axis of the mock-up), with 4 small notches.
    The neck comes up through it from underneath and a black ring screws down onto it from above (no glue, comes apart).
    The notches stop the neck twisting when the motor pushes. Hole and notches are hidden under the ring (r 52).
    Why through both layers: the motor has to sit partly inside the top's thickness, and the cables have to drop straight
    down behind the Yoga's rim (z < -65), which is under the back of this hole.
  - slot opening: 44.1 x 16.6, same in both layers. A printed liner (43.8 x 16.3 outside, 1.5 walls) comes up from below.
  - 4 peg holes dia 2.7 in the LOWER layer only (frame pegs are dia 2.4 x 2 tall): nothing shows on top.
  - grain runs side to side (across the 146 mm width): the thin strips in front of the slot and behind the neck hole
    are then long-grain, and the top is stiffest across the span between the two side rails.
World: Yoga axis at the origin, y up, z to the front. Plan coordinates (x, z)."""
import json, math, sys, numpy as np, manifold3d as m3
from shapely.geometry import Point, Polygon, box as sbox
from shapely.ops import unary_union
import hub_stand as hs, hub_v1 as h, pillframe as pf
M = m3.Manifold; CS = m3.CrossSection
T, YR, YH = h.T, h.YOGA['R'], h.YOGA['H']
F = pf.F
TP = dict(W=F['W'], D=F['D'], R=F['R'], y0=F['y_top0'],                      # 146 x 194, r 73, underside at 51.6
          cart=h.CART, cl_x=0.4, cl_z=0.3, slot_z0=YR + 3.0, liner=1.5, fit=0.15, slot_r=1.0,
          zn=-40.0, neck_r=44.5, key_w=8.0, key_d=3.5, key_ang=(45.0, 135.0, 225.0, 315.0),
          ring_r=52.0, under_r=49.5, peg_hole=2.7, sheet=(200.0, 300.0), margin=3.0, gap=2.0)
HZ = TP['D']/2 - TP['R']                                                       # 24: arc centres at z = +-24
SLOT_IN = (-(TP['cart'][0]/2 + TP['cl_x']), TP['slot_z0'], TP['cart'][0]/2 + TP['cl_x'], TP['slot_z0'] + TP['cart'][2] + 2*TP['cl_z'])  # inside the liner
LINER_OUT = (SLOT_IN[0] - TP['liner'], SLOT_IN[1] - TP['liner'], SLOT_IN[2] + TP['liner'], SLOT_IN[3] + TP['liner'])
SLOT_CUT = (LINER_OUT[0] - TP['fit'], LINER_OUT[1] - TP['fit'], LINER_OUT[2] + TP['fit'], LINER_OUT[3] + TP['fit'])        # the opening in the wood
PEGS = [(sx*36.26, 80.59) for sx in (-1, 1)] + [(sx*61.06, -52.10) for sx in (-1, 1)]

def outline(res=256): return unary_union([Point(0, HZ).buffer(TP['R'], res), Point(0, -HZ).buffer(TP['R'], res), sbox(-TP['R'], -HZ, TP['R'], HZ)])
def rrect(b, r, res=16):
    x0, z0, x1, z1 = b; return sbox(x0 + r, z0 + r, x1 - r, z1 - r).buffer(r, res)
def key_poly(a, extra=0.0):
    """One notch: key_w wide, from inside the hole out to neck_r + key_d, centred on angle a (degrees from +x toward +z)."""
    t = math.radians(a); u = (math.cos(t), math.sin(t)); n = (-u[1], u[0]); w = TP['key_w']/2 + extra
    r0, r1 = TP['neck_r'] - 6.0, TP['neck_r'] + TP['key_d'] + extra
    return Polygon([(u[0]*r + n[0]*s, TP['zn'] + u[1]*r + n[1]*s) for r, s in ((r0, -w), (r1, -w), (r1, w), (r0, w))])
def neck_hole(res=256): return unary_union([Point(0, TP['zn']).buffer(TP['neck_r'], res)] + [key_poly(a) for a in TP['key_ang']])
def layer(lower):
    g = outline() - rrect(SLOT_CUT, TP['slot_r']) - neck_hole()
    if lower: g = g - unary_union([Point(p).buffer(TP['peg_hole']/2, 32) for p in PEGS])
    assert g.geom_type == 'Polygon' and g.is_valid; return g
def solid(g, y0, y1):
    """Plan polygon (x, z) -> build-frame solid (X = x, Y = -z, Z = y)."""
    from shapely.geometry.polygon import orient
    from shapely import affinity
    gg = orient(affinity.scale(g, 1, -1, origin=(0, 0)), 1.0)
    cont = [np.array(gg.exterior.coords)[:-1]] + [np.array(r.coords)[:-1] for r in gg.interiors]
    return M.extrude(CS(cont), y1 - y0).translate([0, 0, y0])

# ---------------- SVG: true arcs, both layers on one sheet, lying on their sides so the grain runs up the page ----------------
def svg_paths(cx, cy, lower):
    """Page: x = world z (front to the right), y = world x. Inner cuts first, the outline last."""
    P = lambda x, z: (cx + z, cy + x); els = []
    if lower:
        for (x, z) in PEGS: px, py = P(x, z); els.append(f'<circle cx="{px:.3f}" cy="{py:.3f}" r="{TP["peg_hole"]/2:.3f}"/>')
    x0, z0, x1, z1 = SLOT_CUT; px, py = P(x0, z0)
    els.append(f'<rect x="{px:.3f}" y="{py:.3f}" width="{z1 - z0:.3f}" height="{x1 - x0:.3f}" rx="{TP["slot_r"]}" ry="{TP["slot_r"]}"/>')
    # neck hole: circle r with 4 notches. Walk anticlockwise in (x, z); on the page that is a consistent single loop.
    r = TP['neck_r']; w = TP['key_w']/2; r1 = r + TP['key_d']; d = math.degrees(math.asin(w/r)); ri = math.sqrt(r*r - w*w)
    def pt(a, rad, s=0.0):
        t = math.radians(a); u = (math.cos(t), math.sin(t)); n = (-u[1], u[0]); return P(u[0]*rad + n[0]*s, TP['zn'] + u[1]*rad + n[1]*s)
    angs = sorted(TP['key_ang']); cmds = []
    for i, a in enumerate(angs):
        A, B, C_, D_ = pt(a, ri, -w), pt(a, r1, -w), pt(a, r1, w), pt(a, ri, w)
        nxt = pt(angs[(i + 1) % len(angs)], ri, -w)
        if i == 0: cmds.append(f'M{A[0]:.3f},{A[1]:.3f}')
        # page x = world z, page y = world x (y down): walking with the angle increasing runs anticlockwise on the page -> sweep flag 0
        cmds.append(f'L{B[0]:.3f},{B[1]:.3f} L{C_[0]:.3f},{C_[1]:.3f} L{D_[0]:.3f},{D_[1]:.3f} A{r},{r} 0 0 0 {nxt[0]:.3f},{nxt[1]:.3f}')
    els.append(f'<path d="{" ".join(cmds)} Z"/>')
    R = TP['R']; a = P(-R, HZ); b = P(R, HZ); c = P(R, -HZ); e = P(-R, -HZ)
    # top -> front (right) -> bottom, then bottom -> back (left) -> top: clockwise on the page, sweep flag 1
    els.append(f'<path d="M{a[0]:.3f},{a[1]:.3f} A{R},{R} 0 0 1 {b[0]:.3f},{b[1]:.3f} L{c[0]:.3f},{c[1]:.3f} A{R},{R} 0 0 1 {e[0]:.3f},{e[1]:.3f} Z"/>')
    return els

def write_svg(path):
    SW, SH = TP['sheet']; mg, gp = TP['margin'], TP['gap']
    cx = mg + TP['D']/2; cyU = mg + TP['W']/2; cyL = mg + TP['W'] + gp + TP['W']/2
    assert abs(2*mg + TP['D'] - SW) < 1e-6 and abs(2*mg + 2*TP['W'] + gp - SH) < 1e-6
    body = ['<!-- upper layer (shows): no small holes -->'] + svg_paths(cx, cyU, False) + ['<!-- lower layer (hidden): 4 small peg holes -->'] + svg_paths(cx, cyL, True)
    open(path, 'w').write(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SW:.2f}mm" height="{SH:.2f}mm" viewBox="0 0 {SW:.2f} {SH:.2f}">\n'
        f'<!-- Pill base wood top: cut every red line in 2.54 mm basswood. Two pieces, each {TP["W"]:g} x {TP["D"]:g} mm. '
        'Place the file so the wood grain runs UP the page (across the short width of each piece). '
        'Top piece = upper layer (the one you see). Bottom piece = lower layer (has 4 small holes). Same settings as the slats. -->\n'
        '<g fill="none" stroke="#ff0000" stroke-width="0.1">\n' + '\n'.join(body) + '\n</g>\n</svg>\n')
    return (SW, SH), (cx, cyU, cyL)

# ---------------- checks ----------------
def checks():
    out = {}; L, U = layer(True), layer(False); Fm = pf.frame()
    low3, up3 = solid(L, TP['y0'], TP['y0'] + T), solid(U, TP['y0'] + T, TP['y0'] + 2*T)
    out['top_surface_y'] = round(TP['y0'] + 2*T, 2); out['air_over_yoga'] = round(TP['y0'] - YH, 2)
    out['top_vs_frame_mm3'] = round(((low3 + up3) ^ Fm).volume(), 4)                              # pegs must sit inside the holes
    out['top_vs_slats_mm3'] = round(max(((low3 + up3) ^ s).volume() for s in pf.slats() + pf.slats(True)), 4)
    # every peg inside its hole, with play
    out['peg_play_mm'] = round(min(TP['peg_hole']/2 - F['peg_d']/2 - math.dist(p, q) for p, q in zip(PEGS, sorted(pf.peg_xz(), key=lambda t: (-(t[1] > 0), t[0])))), 3)
    # the frame's top rail touches wood everywhere it exists (glue line later)
    rail = pf.band(F['inset'] + T + 0.3, F['inset'] + T + 0.3 + F['top_in'], TP['y0'] - 0.2, TP['y0'] + 0.2) - pf.door_wedge() - pf.cyl(YR + F['yoga_clear'], -1, 80)
    contact = rail ^ solid(L, TP['y0'] - 0.2, TP['y0'] + 0.2); out['rail_under_wood_pct'] = round(100*contact.volume()/rail.volume(), 1)
    # slot: liner clear of the Yoga, and room in front for the reader behind the posts
    out['liner_to_yoga_mm'] = round(Point(0, 0).distance(sbox(*LINER_OUT)) - YR, 2)
    post_in = F['inset'] + T + F['post_t']                                                        # posts' inner face, in from the top's edge
    zpost = HZ + math.sqrt((TP['R'] - post_in)**2 - (h.NFC['l']/2)**2)                            # at the reader's corners (40.4 wide)
    out['reader_room_mm'] = round(zpost - LINER_OUT[3], 2)
    out['slot_inside'] = [round(SLOT_IN[2] - SLOT_IN[0], 2), round(SLOT_IN[3] - SLOT_IN[1], 2)]
    out['slot_cut'] = [round(SLOT_CUT[2] - SLOT_CUT[0], 2), round(SLOT_CUT[3] - SLOT_CUT[1], 2)]
    out['slot_cut_z'] = [round(SLOT_CUT[1], 2), round(SLOT_CUT[3], 2)]
    out['wood_front_of_slot_mm'] = round(TP['D']/2 - SLOT_CUT[3], 2)
    # neck hole
    hole = neck_hole(); ring = Point(0, TP['zn']).buffer(TP['ring_r'], 256); under = Point(0, TP['zn']).buffer(TP['under_r'], 256)
    out['wood_behind_neck_hole_mm'] = round(outline().exterior.distance(Point(0, TP['zn'] - TP['neck_r'])), 2)
    out['ring_to_edge_mm'] = round(outline().exterior.distance(ring), 2)
    out['ring_covers_hole_by_mm'] = round(TP['ring_r'] - max(Point(0, TP['zn']).distance(Point(c)) for c in hole.exterior.coords), 2)
    out['under_flange_covers_by_mm'] = round(TP['under_r'] - max(Point(0, TP['zn']).distance(Point(c)) for c in hole.exterior.coords), 2)
    railp = (pf.pill(F['inset'] + T + 0.3) - pf.pill(F['inset'] + T + 0.3 + F['top_in']))        # rail in plan (build frame: Y = -z)
    under_b = CS([[(x, -z) for x, z in list(under.exterior.coords)[:-1]][::-1]])
    wedge = pf.door_wedge().project()
    out['under_flange_vs_rail_mm2'] = round(((railp - wedge) ^ under_b).area(), 3)
    out['hole_behind_yoga_rim_mm'] = round(-(YR + 1.0) - (TP['zn'] - TP['neck_r']), 2)           # depth of opening behind the Yoga, on the centre line
    out['hole_to_slot_mm'] = round(SLOT_CUT[1] - (TP['zn'] + TP['neck_r']), 2)
    out['pegs_to_ring_mm'] = round(min(Point(p).distance(ring) for p in PEGS), 2)
    out['pegs_to_edge_mm'] = round(min(outline().exterior.distance(Point(p)) for p in PEGS) - TP['peg_hole']/2, 2)
    out['area_cm2'] = [round(U.area/100, 1), round(L.area/100, 1)]; out['grams'] = round((U.area + L.area)*T/1000*0.42, 0)
    out['inches'] = [round(TP['W']/25.4, 1), round(TP['D']/25.4, 1)]
    return out

def export(out='/home/claude/robot/fab/pill-top'):
    import os; os.makedirs(out, exist_ok=True)
    sheet, ctr = write_svg(f'{out}/pill-top-cut.svg')
    L, U = layer(True), layer(False)
    P = dict(top_low=h.pack(hs.tm(solid(L, TP['y0'], TP['y0'] + T), True)), top_up=h.pack(hs.tm(solid(U, TP['y0'] + T, TP['y0'] + 2*T), True)))
    meta = dict({k: v for k, v in TP.items()}, pegs=PEGS, slot_in_box=SLOT_IN, liner_out_box=LINER_OUT, slot_cut_box=SLOT_CUT, sheet_mm=sheet, **checks())
    json.dump(dict(parts=P, meta=meta, plan=dict(upper=[list(U.exterior.coords)] + [list(r.coords) for r in U.interiors],
                                                 lower=[list(L.exterior.coords)] + [list(r.coords) for r in L.interiors])), open(f'{out}/top.json', 'w'))
    return sheet

if __name__ == '__main__':
    for k, v in checks().items(): print(k, v)
    if 'export' in sys.argv: print('sheet', export())
