"""Cartridge slot LINER for the pill top (7 Dec 2026). A black cup that pushes up into the top's slot from underneath.

Mine, to flag to Jason (candidates): the liner is held by a 45 degree wedge that seats on the lower edge of the wood opening,
plus a few dots of glue; its rim stops a hair below the wood so it can never stand proud. Two pockets underneath take his
8 x 3 mm magnets so the cartridge snaps home (0.6 mm skin + the cartridge's own 1.5 mm end wall between the magnets).
Inside 40.8 x 13.5 x 35 deep for the 40 x 12.7 cartridge (0.4 play each way; tell me if his glued cartridges are thicker).
No reader holder yet: that waits for a read test next to the Yoga's aluminium.
Build frame: X = x, Y = -z, Z = y. Prints upside down: rim on the bed, no supports."""
import json, math, sys, numpy as np, manifold3d as m3, trimesh
import hub_stand as hs, hub_v1 as h, pilltop as pt, pillframe as pf
M = m3.Manifold; CS = m3.CrossSection
T, YR, YH = h.T, h.YOGA['R'], h.YOGA['H']
Y_TOP0 = pt.TP['y0']; Y_TOP = Y_TOP0 + 2*T
LN = dict(in_x=h.CART[0] + 0.8, in_z=13.5, depth=35.0, floor=3.8, skin=0.6, rim_below=0.25, wedge=2.5, wedge_back=1.2,
          lead=0.6, r_out=1.2, r_in=0.5, mag_d=8.3, mag_t=3.2, mag_x=11.0)
OUT = pt.LINER_OUT                                                            # (x0, z0, x1, z1) = 43.8 x 16.3, fixed by the hole in the wood
ZC = (OUT[1] + OUT[3])/2; XW, ZW = OUT[2] - OUT[0], OUT[3] - OUT[1]
Y_ROOT = Y_TOP0 + pt.TP['fit']                                                 # where the wedge meets the wall: the wood's lower edge lands 0.15 down the slope
Y_RIM = Y_TOP - LN['rim_below']; Y_FLOOR = Y_TOP - LN['depth']; Y_BOT = Y_FLOOR - LN['floor']

def rr(w, d, r): return hs.rrect(w, d, r)
def prism(w, d, r, y0, y1): return M.extrude(rr(w, d, r), y1 - y0).translate([0, -ZC, y0])
def frustum(w0, d0, w1, d1, r, y0, y1, dy0=0.0, dy1=0.0):
    """Rounded rectangle w0 x d0 at y0 changing to w1 x d1 at y1 (hull of two thin slabs); dy0, dy1 shift each slab along build Y."""
    a = M.extrude(rr(w0, d0, r), 0.01).translate([0, -ZC + dy0, y0]); b = M.extrude(rr(w1, d1, r), 0.01).translate([0, -ZC + dy1, y1 - 0.01])
    return M.hull(M.compose([a, b]))
def liner():
    body = prism(XW, ZW, LN['r_out'], Y_BOT, Y_RIM)
    wf, wb = LN['wedge'], LN['wedge_back']                                     # wedge: wide below, meets the wall at Y_ROOT. Narrow on the Yoga's side.
    # build Y = -z: the front (larger z) is -Y. The wide slab reaches wf past the front and sides and wb past the back,
    # so its centre sits (wf - wb)/2 toward the front of the liner's own centre.
    wedge = frustum(XW + 2*wf, ZW + wf + wb, XW, ZW, LN['r_out'], Y_ROOT - wf, Y_ROOT, dy0=-(wf - wb)/2)
    cav = prism(LN['in_x'], LN['in_z'], LN['r_in'], Y_FLOOR, Y_RIM + 1)
    lead = frustum(LN['in_x'], LN['in_z'], LN['in_x'] + 2*LN['lead'], LN['in_z'] + 2*LN['lead'], LN['r_in'], Y_RIM - LN['lead'], Y_RIM + 0.01)
    out = body + wedge - cav - lead
    for sx in (-1, 1):                                                         # magnet pockets, open underneath
        out -= M.cylinder(LN['mag_t'] + 0.01, LN['mag_d']/2, LN['mag_d']/2, 64).translate([sx*LN['mag_x'], -ZC, Y_BOT - 0.01])
    return out.as_original()
def cartridge(): return M.cube([h.CART[0], h.CART[2], h.CART[1]]).translate([-h.CART[0]/2, -ZC - h.CART[2]/2, Y_FLOOR])
def magnets(): return M.compose([M.cylinder(3.0, 4.0, 4.0, 48).translate([sx*LN['mag_x'], -ZC, Y_BOT + 0.2]) for sx in (-1, 1)])
def top3(): return pt.solid(pt.layer(True), Y_TOP0, Y_TOP0 + T) + pt.solid(pt.layer(False), Y_TOP0 + T, Y_TOP)

def print_solid():
    L = liner().rotate([180, 0, 0]); b = L.bounding_box(); return L.translate([-(b[0] + b[3])/2, -(b[1] + b[4])/2, -b[2]])
def layer_check(P, step=0.2):
    """Area of each layer that has nothing within 0.45 mm underneath it (bridges and overhangs), printed as oriented."""
    b = P.bounding_box(); prev = None; worst = []; z = b[2] + step/2
    while z < b[5]:
        cs = P.slice(z)
        if prev is not None:
            a = (cs - prev.offset(0.45, m3.JoinType.Round)).area()
            if a > 0.5: worst.append((round(z, 2), round(a, 1)))
        prev = cs; z += step
    return worst

def checks():
    out = {}; L = liner(); assert L.status() == m3.Error.NoError and len(L.decompose()) == 1
    out['outside_mm'] = [round(XW, 2), round(ZW, 2)]; out['inside_mm'] = [LN['in_x'], LN['in_z'], LN['depth'] - LN['rim_below']]
    out['walls_mm'] = [round((XW - LN['in_x'])/2, 2), round((ZW - LN['in_z'])/2, 2)]
    out['rim_below_wood_mm'] = round(Y_TOP - Y_RIM, 2); out['floor_y'] = round(Y_FLOOR, 2); out['bottom_y'] = round(Y_BOT, 2)
    out['liner_in_wood_mm3'] = round((L ^ top3()).volume(), 3)                               # the wedge only kisses the wood's lower edge
    lifted = L.translate([0, 0, 0.3]); out['if_pushed_0.3_higher_mm3'] = round((lifted ^ top3()).volume(), 2)   # proves the wedge is the stop
    out['liner_vs_frame_mm3'] = round((L ^ pf.frame()).volume(), 3)
    yoga = M.cylinder(YH + 0.4, YR + 0.3, YR + 0.3, 256); out['liner_vs_yoga_mm3'] = round((L ^ yoga).volume(), 3)
    from shapely.geometry import Point, box as sbox
    out['wall_to_yoga_mm'] = round(Point(0, 0).distance(sbox(*OUT)) - YR, 2)
    out['wedge_over_yoga_mm'] = round(YR - (OUT[1] - LN['wedge_back']), 2)                    # > 0 would mean the wedge reaches over the Yoga's top
    C = cartridge(); out['cartridge_in_liner_mm3'] = round((C ^ L).volume(), 3)
    out['cartridge_play_mm'] = [round((LN['in_x'] - h.CART[0])/2, 2), round((LN['in_z'] - h.CART[2])/2, 2)]
    out['cartridge_stands_proud_mm'] = round(Y_FLOOR + h.CART[1] - Y_TOP, 1)
    out['magnet_gap_mm'] = round(LN['skin'] + 1.5, 1); out['magnet_skin_mm'] = round(LN['floor'] - LN['mag_t'], 2)
    P = print_solid(); b = P.bounding_box(); out['print_mm'] = [round(b[3] - b[0], 1), round(b[4] - b[1], 1), round(b[5] - b[2], 1)]
    out['grams'] = round(L.volume()*1.24e-3, 1); out['layers_with_nothing_under'] = layer_check(P)
    return out

def export(out='/home/claude/robot/fab/pill-liner'):
    import os; os.makedirs(out, exist_ok=True)
    t = hs.tm(print_solid(), world=False); assert t.is_watertight; t.export(f'{out}/pill-liner-print.stl')
    t2 = trimesh.load(f'{out}/pill-liner-print.stl'); assert t2.is_watertight and len(t2.split()) == 1
    P = dict(liner=h.pack(hs.tm(liner(), True)), cart=h.pack(hs.tm(cartridge(), True)), magnets=h.pack(hs.tm(magnets(), True)))
    json.dump(dict(parts=P, meta=dict(LN, y_rim=Y_RIM, y_root=Y_ROOT, y_floor=Y_FLOOR, y_bot=Y_BOT, zc=ZC, out=OUT, **checks())), open(f'{out}/liner.json', 'w'))
    return t2.extents.round(2).tolist(), len(t2.faces)

if __name__ == '__main__':
    for k, v in checks().items(): print(k, v)
    if 'export' in sys.argv: print('stl', export())
