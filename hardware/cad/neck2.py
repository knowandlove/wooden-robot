"""Neck with the motor inside: real parts (8 Dec 2026). Supersedes the review model in neckmotor.py.

Servo numbers now come from Waveshare's ST3215 dimension drawing, as quoted in a public GitHub issue
(physical-edge-native/erg #152, found by web search 8 Dec): shaft 10.11 from the end, case 32.0 between the faces,
horn faces 37.25 apart (18.625 from the case centre), horn holes on a 14 mm circle, frame holes 20.5 apart, top frame holes
39.11 from the shaft end. NOT yet checked on Jason's motor: that is what the test kit below is for.
Still guesses (marked G): the horn's diameter and thickness, the idler pin, where the two cable sockets sit, the bottom frame
holes' position along the body, the body screws (taken as M2 x 6 self-tapping) and the horn screws (taken as M3 x 6).

Build frame: X = x, Y = -z (the back is +Y), Z = y. The servo's shaft is on the neck axis, at the origin of X and Y."""
import json, math, os, sys, numpy as np, manifold3d as m3, trimesh
import hub_stand as hs, hub_v1 as h, swivel as sw, pilltop as pt, neckfoot as nf
M = m3.Manifold; CS = m3.CrossSection
S_ = sw.SW; T = h.T
ZN = pt.TP['zn']; Y_TOP0 = pt.TP['y0']; Y_TOP = Y_TOP0 + 2*T; Y_UNDER = nf.Y_UNDER; Y_RING = nf.Y_RING       # 51.6, 56.68, 49.6, 62.68

SV = dict(L=45.2, W=24.7, E=10.11, body_h=32.0, horn_top=34.625, pcd=14.0, hole_dx=20.5, top_hole_y=39.11 - 10.11,   # drawing
          horn_r=10.0, horn_t=2.6, boss_r=5.75, spline_r=2.95, idler_r=4.0, idler_h=2.6,                           # G
          port_w=17.0, port_z=(0.8, 7.5), bot_hole_y=(8.3, 29.0), body_screw=(2.0, 6.0, 3.8), horn_screw=(3.0, 6.0, 5.5))   # G
NK = dict(r=S_['col_r'], wall=2.4, pw=1.6, cl=0.25, gap=0.6, sb=54.2,
          idler_r=7.0, under_head_m2=2.4, m2_slot=2.5, m2_cb=5.4, m2_run=(5.5, 32.0), skin=0.2,
          hub_r=11.0, hub_t=5.875, plate=3.0, under_head_m3=3.9, m3_hole=3.4, m3_cb=6.4, ctr_r=4.2, ctr_h=2.8,
          slot_x=9.5, slot_top=7.9, back_r=nf.FT['major'] - nf.FT['depth'] + nf.FT['cl'])        # back_r: the ring's inner crest, 43.2
SB = NK['sb']; Y_CASE = SB + SV['body_h']; Z_S = SB + SV['horn_top']                             # 54.2, 86.2, 88.825: the horn's top = the turning part's underside
Y_LID = Z_S - NK['gap']; FLOOR_N = SB - Y_UNDER                                                  # 88.225 (top of the fixed neck), 4.6
ST = dict(floor=5.2, base_t=2.0, base=(40.0, 62.0, 8.0), wall_h=14.0, back_h=12.0, arm_len=46.0, arm_w=11.0, tip_w=3.0)   # THE TEST KIT AS SENT 8 Dec: do not change
FLOOR = ST['floor']
assert FLOOR_N - NK['under_head_m2'] >= 2.0 and SB + NK['slot_top'] <= Y_RING - 0.55

def box(x0, x1, Y0, Y1, z0, z1): return M.cube([x1 - x0, Y1 - Y0, z1 - z0]).translate([x0, Y0, z0])
def cyl(r, z0, z1, x=0.0, Y=0.0, seg=96): return M.cylinder(z1 - z0, r, r, seg).translate([x, Y, z0])
def obround(w, y0, y1, z0, z1, x=0.0):
    """A slot of width w whose two round ends are centred on y0 and y1."""
    return M.hull(M.compose([cyl(w/2, z0, z1, x, y0, 48), cyl(w/2, z0, z1, x, y1, 48)]))
def pocket_box(grow=0.0, tail=1):
    """The servo's body in plan: x +-W/2; along Y from the shaft end (E from the shaft) to the tail (L - E from it).
    tail = 1: the tail points to the back (+Y), as in the test kit. tail = -1: to the front."""
    a, b = -SV['E'] - grow, SV['L'] - SV['E'] + grow
    return (-SV['W']/2 - grow, SV['W']/2 + grow, a, b) if tail > 0 else (-SV['W']/2 - grow, SV['W']/2 + grow, -b, -a)

def servo(z0=None, tail=1):
    """The motor as drawn from the numbers above, for pictures and clash checks. Returns separate solids."""
    z0 = SB if z0 is None else z0; x0, x1, Y0, Y1 = pocket_box(0.0, tail); out = {}
    out['body'] = box(x0, x1, Y0, Y1, z0, z0 + SV['body_h'])
    out['boss'] = cyl(SV['boss_r'], z0 + SV['body_h'] - 0.01, z0 + SV['horn_top'] - SV['horn_t'])
    out['idler'] = cyl(SV['idler_r'], z0 - SV['idler_h'], z0 + 0.01)
    out['horn'] = cyl(SV['horn_r'], z0 + SV['horn_top'] - SV['horn_t'], z0 + SV['horn_top'])
    pz0, pz1 = SV['port_z']; ya, yb = (Y1 - 0.01, Y1 + 0.4) if tail > 0 else (Y0 - 0.4, Y0 + 0.01)
    out['ports'] = box(-SV['port_w']/2, SV['port_w']/2, ya, yb, z0 + pz0, z0 + pz1)
    return out
def horn_holes(z0, z1, d):
    r = SV['pcd']/2/math.sqrt(2)
    return M.compose([cyl(d/2, z0, z1, sx*r, sy*r, 48) for sx in (-1, 1) for sy in (-1, 1)])

# ---------------- floor under the motor: shared by the test stand and the real neck ----------------
def floor_cuts(z_bot, z_floor, tail=1):
    """What is cut out of the floor: a hole right through for the idler pin (its height is not known), and two long slots so
    the body screws can come up from underneath wherever the bottom frame holes are along the body. A one-layer skin closes each slot above the screw-head
    channel, so that channel's roof prints as a plain bridge; the pointed screw goes straight through it."""
    cuts = [cyl(NK['idler_r'], z_bot - 0.5, z_floor + 0.5)]
    a, b = NK['m2_run'] if tail > 0 else (-NK['m2_run'][1], -NK['m2_run'][0]); uh = NK['under_head_m2']; zc = z_floor - uh
    for sx in (-1, 1):
        x = sx*SV['hole_dx']/2
        cuts.append(obround(NK['m2_cb'], a, b, z_bot - 0.5, zc, x))
        cuts.append(obround(NK['m2_slot'], a, b, zc + NK['skin'], z_floor + 0.5, x))
    return M.compose(cuts)
def plug_slot(z0, z1, y_out, tail=1):
    """The slot beyond the motor's tail for its cable plug and wires."""
    _, _, Y0, Y1 = pocket_box(NK['cl'], tail)
    if tail > 0: return box(-NK['slot_x'], NK['slot_x'], Y1 - 0.5, y_out + 0.5, z0, z1)
    return box(-NK['slot_x'], NK['slot_x'], -y_out - 0.5, Y0 + 0.5, z0, z1)

# ---------------- hub: how the turning part bolts to the silver disc ----------------
def hub_solid(z_h, r=None):
    """The slab that sits on the silver disc."""
    return cyl(NK['hub_r'] if r is None else r, z_h, z_h + NK['hub_t'], seg=128)
def hub_cuts(z_h, stepped=True, z_open=None):
    """Four bolt holes on the disc's 14 mm circle with head pockets on top, and a pocket underneath for the centre screw.
    stepped: under each head pocket the hole opens in two steps (a slot, then a square), so it prints upside down without supports.
    z_open: how far up the head pockets are cut (the slab's top by default)."""
    top = z_h + NK['hub_t'] if z_open is None else z_open; zc = z_h + NK['under_head_m3']; d = NK['m3_hole']; r = SV['pcd']/2/math.sqrt(2)
    if not stepped: return M.compose([horn_holes(z_h - 0.5, zc + 0.01, d), horn_holes(zc, top + 0.5, NK['m3_cb']), cyl(NK['ctr_r'], z_h - 0.5, z_h + NK['ctr_h'])])
    cuts = [horn_holes(z_h - 0.5, zc - 0.4 + 0.01, d), horn_holes(zc, top + 0.5, NK['m3_cb']), cyl(NK['ctr_r'], z_h - 0.5, z_h + NK['ctr_h'])]
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx*r, sy*r; cb = cyl(NK['m3_cb']/2, zc - 0.5, zc + 0.01, x, y, 48)
            cuts.append(box(x - d/2, x + d/2, y - 5, y + 5, zc - 0.2, zc + 0.01) ^ cb)            # first bridge layer: a slot
            cuts.append(box(x - d/2, x + d/2, y - d/2, y + d/2, zc - 0.4, zc - 0.2 + 0.01))        # second: a square
    return M.compose(cuts)

# ---------------- test kit ----------------
def stand():
    """Bench stand: the bottom 14 mm of the real neck's motor pocket on a small base. Z = 0 is the desk."""
    zf = FLOOR; cl = NK['cl']; x0, x1, Y0, Y1 = pocket_box(cl); pw, fw = NK['pw'], NK['wall']
    yb = NK['back_r']                                                                           # back face = where the ring's inside will be
    bw, bd, br = ST['base']; yc = (Y0 - fw + yb)/2
    base = M.extrude(hs.rrect(bw, bd, br), ST['base_t']).translate([0, yc, 0])
    pad = box(x0 - pw, x1 + pw, Y0 - fw, yb, 0, zf)
    walls = box(x0 - pw, x1 + pw, Y0 - fw, Y1 + 0.01, zf - 0.01, zf + ST['wall_h'])
    back = box(x0 - pw, x1 + pw, Y1, yb, zf - 0.01, zf + ST['back_h'])
    body = base + pad + walls + back
    body = body - box(x0, x1, Y0, Y1, zf, zf + 40)                                               # the pocket
    body = body - floor_cuts(0.0, zf)
    body = body - plug_slot(ST['base_t'], zf + NK['slot_top'], yb)
    mark = M.extrude(CS([[(-2.5, 0.0), (2.5, 0.0), (0.0, 3.0)]]), 5).translate([0, yc - bd/2 - 0.01, -1])   # notch = the front
    return body - mark
def pointer():
    """The real hub (same holes and pockets as the turning neck will have) with an arm, so the motor's turn can be seen."""
    zh = 0.0; boss_h = NK['hub_t'] - NK['plate']; top = zh + NK['hub_t']; aw, tw, al = ST['arm_w'], ST['tip_w'], ST['arm_len']
    arm = M.extrude(CS([[(-aw/2, -6.0), (-tw/2, -al), (tw/2, -al), (aw/2, -6.0)]]), NK['plate']).translate([0, 0, zh + boss_h])
    tip = cyl(tw/2, zh + boss_h, top, 0, -al, 32)
    return hub_solid(zh) + arm + tip - hub_cuts(zh)

def layer_check(P, step=0.2, tol=0.45):
    b = P.bounding_box(); prev = None; worst = []; z = b[2] + step/2
    while z < b[5]:
        cs = P.slice(z)
        if prev is not None:
            a = (cs - prev.offset(tol, m3.JoinType.Round)).area()
            if a > 0.5: worst.append((round(z - b[2], 2), round(a, 1)))
        prev = cs; z += step
    return worst
def kit_print():
    St = stand(); Pt = pointer(); b = Pt.bounding_box()
    Pp = Pt.rotate([180, 0, 0]); bb = Pp.bounding_box(); Pp = Pp.translate([0, 0, -bb[2]])       # pointer upside down: flat top on the bed
    return St, Pp
def kit_checks():
    out = {}; St = stand(); Pt = pointer(); sv = servo(FLOOR)
    for n, mm in (('stand', St), ('pointer', Pt)): assert mm.status() == m3.Error.NoError and len(mm.decompose()) == 1, n
    out['servo_in_stand_mm3'] = round(sum((v ^ St).volume() for v in sv.values()), 3)
    x0, x1, Y0, Y1 = pocket_box(NK['cl'])
    out['pocket_mm'] = [round(x1 - x0, 2), round(Y1 - Y0, 2)]; out['pocket_play_each_side'] = NK['cl']
    out['floor_mm'] = round(FLOOR, 2); a = NK['m2_run'][0] - NK['m2_cb']/2
    out['web_idler_to_channel_mm'] = round(SV['hole_dx']/2 - NK['m2_cb']/2 - math.sqrt(max(NK['idler_r']**2 - a*a, 0.0)), 2)
    out['bolt_hole_to_centre_pocket_mm'] = round(SV['pcd']/2 - NK['m3_hole']/2 - NK['ctr_r'], 2)
    out['body_screw_bite_mm'] = round(SV['body_screw'][1] - NK['under_head_m2'], 2); out['screw_head_channel_deep_mm'] = round(FLOOR - NK['under_head_m2'], 2)
    out['slot_mm'] = dict(wide=2*NK['slot_x'], above_motor_bottom=NK['slot_top'], behind_tail=round(NK['back_r'] - (SV['L'] - SV['E']), 2))
    Ph = pointer().translate([0, 0, FLOOR + SV['horn_top']])
    out['pointer_on_horn_mm3'] = round(sum((v ^ Ph).volume() for v in sv.values()), 3); out['pointer_over_walls_mm'] = round(FLOOR + SV['horn_top'] - (FLOOR + ST['wall_h']), 1)
    out['horn_bolt_bite_mm'] = round(SV['horn_screw'][1] - NK['under_head_m3'], 2); out['bolt_past_disc_mm'] = round(SV['horn_screw'][1] - NK['under_head_m3'] - SV['horn_t'], 2)
    out['hub_mm'] = dict(r=NK['hub_r'], thick=round(NK['hub_t'], 2), head_pocket_deep=round(NK['hub_t'] - NK['under_head_m3'], 2))
    Sp, Pp = kit_print()
    out['stand_mm'] = [round(Sp.bounding_box()[i + 3] - Sp.bounding_box()[i], 1) for i in range(3)]
    out['pointer_mm'] = [round(Pp.bounding_box()[i + 3] - Pp.bounding_box()[i], 1) for i in range(3)]
    out['grams'] = dict(stand=round(St.volume()*1.24e-3, 1), pointer=round(Pt.volume()*1.24e-3, 1))
    out['stand_layers_unsupported'] = layer_check(Sp); out['pointer_layers_unsupported'] = layer_check(Pp)
    return out
def export_kit(out='/home/claude/robot/fab/neck-motor-test'):
    os.makedirs(out, exist_ok=True); Sp, Pp = kit_print(); sb = Sp.bounding_box(); pb = Pp.bounding_box()
    Sp = Sp.translate([-sb[0], -sb[1], 0]); Pp = Pp.translate([-pb[0] + (sb[3] - sb[0]) + 8.0, -pb[1], 0])
    t = hs.tm(M.compose([Sp, Pp]), world=False); t.export(f'{out}/neck-motor-test-print.stl')
    t2 = trimesh.load(f'{out}/neck-motor-test-print.stl'); parts = t2.split(); assert t2.is_watertight and len(parts) == 2, len(parts)
    return t2.extents.round(2).tolist(), [p.extents.round(2).tolist() for p in parts]


# ---------------- pictures ----------------
def screw(d, length, head_d, head_h, tip_down=True):
    """A plain screw, head at the top, shank hanging down from z = 0 (the underside of the head)."""
    s = cyl(head_d/2, 0, head_h, seg=32) + cyl(d/2, -length, 0.01, seg=24)
    return s if tip_down else s.rotate([180, 0, 0])
def kit_scene(path='/home/claude/robot/fab/neck-motor-test/guide/kit.json'):
    os.makedirs(os.path.dirname(path), exist_ok=True); P = {}
    def put(k, man): P[k] = h.pack(hs.tm(man, True))
    put('stand', stand()); sv = servo(FLOOR)
    put('sv_body', sv['body'] + sv['boss']); put('sv_idler', sv['idler']); put('horn', sv['horn'] - cyl(1.6, 0, 99) - horn_holes(0, 99, 2.5))
    x0, x1, Y0, Y1 = pocket_box(); zt = FLOOR + SV['body_h']; pz0, pz1 = SV['port_z']
    put('ports', M.compose([box(a, b, Y1 - 0.01, Y1 + 0.35, FLOOR + pz0, FLOOR + pz1) for a, b in ((-8.3, -0.7), (0.7, 8.3))]))
    put('sv_label', box(-9.5, 9.5, 11.0, 32.5, zt - 0.01, zt + 0.08))
    put('sv_seams', M.compose([box(x0 - 0.06, x1 + 0.06, Y0 - 0.06, Y1 + 0.06, FLOOR + z, FLOOR + z + 0.35) for z in (8.6, 25.6)]))
    put('sv_spline', cyl(SV['spline_r'], zt, FLOOR + SV['horn_top'] + 0.4, seg=25))
    zh = FLOOR + SV['horn_top']; put('pointer', pointer().translate([0, 0, zh]))
    Sp, Pp = kit_print(); pb = Pp.bounding_box(); put('pointer_print', Pp.translate([-(pb[0] + pb[3])/2, -(pb[1] + pb[4])/2, 0]))
    d2, l2, hd2 = SV['body_screw']; zc = FLOOR - NK['under_head_m2']                              # body screws come up from below: head under the channel's roof
    put('body_screws', M.compose([screw(d2, l2, hd2, 1.4).rotate([180, 0, 0]).translate([sx*SV['hole_dx']/2, y, zc]) for sx in (-1, 1) for y in SV['bot_hole_y']]))
    d3, l3, hd3 = SV['horn_screw']; r = SV['pcd']/2/math.sqrt(2); zb = zh + NK['under_head_m3']
    put('bolts', M.compose([screw(d3, l3, hd3, 1.9).translate([sx*r, sy*r, zb]) for sx in (-1, 1) for sy in (-1, 1)]))
    put('ctr', screw(d3, l3, hd3, 1.9).translate([0, 0, zh]))
    Y1 = SV['L'] - SV['E']; pz = FLOOR + SV['port_z'][0] + 0.9
    put('plug', box(-8.1, -0.9, Y1 - 3.0, Y1 + 4.2, pz, pz + 5.0)); put('wire', box(-7.0, -2.0, Y1 + 4.2, Y1 + 30.0, pz + 1.2, pz + 3.8))
    meta = dict(floor=FLOOR, zh=zh, horn_top=SV['horn_top'], body_h=SV['body_h'], tail=Y1, back=NK['back_r'], slot_top=FLOOR + NK['slot_top'], wall_top=FLOOR + ST['wall_h'],
                hole_dx=SV['hole_dx'], run=NK['m2_run'], arm=ST['arm_len'], hub_top=zh + NK['hub_t'], pcd_r=r, **kit_checks())
    json.dump(dict(parts=P, meta=meta), open(path, 'w')); return path

# ======================= the real neck: motor's tail to the FRONT, cables straight down the back (8 Dec, candidate) =======================
TAIL = 1                                 # 9 Dec: cables run OUTSIDE the neck (Jason, v1), so the motor's tail goes to the back again
NF = dict(col_r=NK['r'], in_r=NK['r'] - NK['wall'],
          stem_x=15.0, stem_y=SV['L'] - SV['E'] + NK['cl'] + NK['wall'], round=3.0,                # the stem round the tail: 30 wide, its face 37.74 in front of the axis
          shaft_x=14.0, exit_y0=24.7, exit_r=41.4, z_ch0=60.0, attic=0.2, top_ch=2.0,              # cable shaft: 28 wide; leaves the foot behind the Yoga's rim
          lug=(12.6, 15.0, 6.0), lug_up=2.4, groove=(12.0, 15.6, 2.8), rotor_r=16.8, rotor_rim=4.4, rotor_flat=12.0, stop=95.0,   # lug: inner x, outer radius, half length
          top_open=(15.0, 8.0, 5.0), taper_z=8.0, block=4.0, cap_t=1.2, cap_boss=0.6, cap_cl=0.12, cap_r=31.4,                  # top opening: two r 15 circles 10 apart, 8 behind the axis
          wire=(5.0, 2.4, [(7.0, -39.5), (17.0, -36.0), (17.5, -20.0), (17.5, 19.0), (10.5, 29.0)]),                            # groove under the foot for the motor's own wire: width, depth, route
          plugs=dict(small=(7.5, 12.5, 26.0), usb_a=(8.5, 16.5, 36.0)))                                                         # test plugs: thick, wide, long
YOGA_Y = ZN                                                                                         # the Yoga's axis in this file's frame: 40 mm in front of the neck's axis

def ccw(pts):
    a = 0.5*sum(pts[i][0]*pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0]*pts[i][1] for i in range(len(pts)))
    return list(pts) if a > 0 else list(pts)[::-1]
def circ(r, cx=0.0, cy=0.0, seg=192): return CS.circle(r, seg).translate([cx, cy])
def rect(x0, y0, x1, y1): return CS([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]])
def slab(cs, z0, z1): return M.extrude(cs, z1 - z0).translate([0, 0, z0])
def prism_x(poly_yz, x0, x1):
    """An outline drawn in (Y, Z), pushed along X from x0 to x1."""
    return M.extrude(CS([ccw(poly_yz)]), x1 - x0).transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], dtype=float))
def wedge(a0, a1, r=60.0, n=48):
    """Pie slice from angle a0 to a1 (degrees from +X, anticlockwise)."""
    return CS([[(0.0, 0.0)] + [(r*math.cos(math.radians(a)), r*math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]])

def stem_cs():
    """The bump round the motor's tail, in plan: 30 wide, on the tail's side of the axis."""
    r = NF['round']; x = NF['stem_x'] - r; y = (NF['stem_y'] - r)*TAIL
    return CS([ccw([(-x, y), (x, y), (x, 0.0), (-x, 0.0)])]).offset(r, m3.JoinType.Round, 2.0, 64)
def shaft_cs():
    """The cable shaft at the back of the column, in plan: everything behind the motor's pocket, 28 wide."""
    Y1 = pocket_box(NK['cl'], TAIL)[3] + NK['wall']; return circ(NF['in_r']) ^ rect(-NF['shaft_x'], Y1, NF['shaft_x'], 40.0)
def exit_cs(mouth=False):
    """The cable shaft's cross-section at the bottom of the foot. It runs forward to the motor's pocket, over the Yoga's top (1 mm above
    it), so a plug has room to swing upright. mouth=True: only the part behind the Yoga's rim, where cables actually drop out."""
    y0 = NF['exit_y0'] if mouth else pocket_box(NK['cl'], TAIL)[3] + NK['wall']
    return rect(-NF['shaft_x'], y0, NF['shaft_x'], 45.0) ^ circ(NF['exit_r'])
def duct(): return M.hull(M.compose([slab(exit_cs(), Y_UNDER - 1.0, Y_UNDER), slab(shaft_cs(), Y_RING - 0.02, Y_RING)]))
def lug_fp(x_from=None):
    """The stop lug in plan: on top of the right-hand pocket wall, its outside following the ring groove it runs in."""
    a, r, hy = NF['lug']; return rect(a if x_from is None else x_from, -hy, r, hy) ^ circ(r)
def lug(): return slab(lug_fp(), Y_CASE - NF['attic'], Z_S + NF['lug_up'])
def top_chamfer():
    ys = NF['stem_y']; c = NF['top_ch']; zc = Y_LID - c; t = -TAIL                               # chamfer on the stem's outer top edge
    return prism_x([(t*ys, zc), (t*(ys - c - 1.5), Y_LID + 1.5), (t*(ys + 2.0), Y_LID + 1.5), (t*(ys + 2.0), zc)], -40.0, 40.0)
def cap_zone(grow=0.0):
    """The part of the stem's top that the turning part does not cover."""
    return stem_cs().offset(grow, m3.JoinType.Round, 2.0, 64) - circ(NF['cap_r'] - grow)
def wire_groove():
    w, dpt, route = NF['wire']
    return M.batch_boolean([M.hull(M.compose([cyl(w/2, Y_UNDER - 0.5, Y_UNDER + dpt, p[0], p[1], 32), cyl(w/2, Y_UNDER - 0.5, Y_UNDER + dpt, q[0], q[1], 32)])) for p, q in zip(route[:-1], route[1:])], m3.OpType.Add)

def lower_neck():
    """The fixed part, one print: foot (flange, lugs, thread), round column, flat stem at the front round the motor's tail, cable shaft at the back."""
    cl, pw, fw = NK['cl'], NK['pw'], NK['wall']; x0, x1, Y0, Y1 = pocket_box(cl, TAIL)
    body = nf.foot(y_top=Y_RING, bore=False) + slab(circ(NF['col_r']), nf.Y_THR0 - 1.0, Y_LID) + slab(stem_cs(), nf.Y_THR0 - 1.0, Y_LID)
    pocket = box(x0, x1, Y0, Y1, SB, Y_LID + 1.0)
    attic = slab(circ(NF['in_r']), Y_CASE - NF['attic'], Y_LID + 1.0)                             # above the motor's case everything inside the wall is open
    ch = circ(NF['in_r']) - rect(x0 - pw, -60.0, x1 + pw, Y1 + fw) - lug_fp(x1)                   # one open space round the pocket: both sides and the whole back
    cuts = [pocket, attic, slab(ch, NF['z_ch0'], Y_LID + 1.0), floor_cuts(Y_UNDER, SB, TAIL),
            plug_slot(Y_UNDER - 1.0, SB + NK['slot_top'], nf.FT['major'] + 0.5, TAIL), top_chamfer(), slab(cap_zone(), Y_LID - NF['cap_t'], Y_LID + 1.0)]
    if TAIL < 0: cuts += [duct(), wire_groove()]                                                  # cables inside (variant F): shaft at the back, wire groove under the foot
    out = body - M.batch_boolean(cuts, m3.OpType.Add) + lug()
    return nf.clean(out)
def stem_cap():
    """Lid for the hole on top of the stem (the motor goes in through it). A shallow plug underneath keys it in the hole."""
    cl = NF['cap_cl']; x0, x1, Y0, Y1 = pocket_box(NK['cl'], TAIL)
    plate = slab(cap_zone(-cl), Y_LID - NF['cap_t'], Y_LID)
    keyr = rect(x0 + cl, Y0 + cl, x1 - cl, 0.0) if TAIL < 0 else rect(x0 + cl, 0.0, x1 - cl, Y1 - cl)
    plug = slab(cap_zone(-cl) ^ keyr, Y_LID - NF['cap_t'] - NF['cap_boss'], Y_LID - NF['cap_t'] + 0.01)
    return nf.clean(plate + plug - top_chamfer())
def stop_span():
    """Angles (from +X) the fixed lug covers, seen from the axis, and the slice of the ring groove that must stay open for +-stop."""
    ang = [math.degrees(math.atan2(y, x)) for x, y in lug_fp().to_polygons()[0]]
    return min(ang), max(ang), min(ang) - NF['stop'], max(ang) + NF['stop']
def upper_neck():
    """The turning part: today's neck from the motor's disc upward (same flat front, dovetail, magnet, top), hollow, with the hub slab."""
    Hh = sw.H(); top = Hh['top']; z0 = Z_S; gd = S_['dt_d'] + S_['dt_floor']; wo, wf = sw.WN + 1.0, sw.WN - gd
    outer = cyl(NF['col_r'], z0, top, seg=192) - hs.P(hs.lbox(-150, 150, -400, 400, sw.WN, 300))              # flat front, parallel to the case back
    groove = sw.prism_v([(-sw.dt_half(wo, S_['dt_cl']), wo), (sw.dt_half(wo, S_['dt_cl']), wo),
                         (sw.dt_half(wf, S_['dt_cl']), wf), (-sw.dt_half(wf, S_['dt_cl']), wf)], -S_['lip'], 120)
    mag = M.cylinder(S_['mag_t'] + 0.01, S_['mag_d']/2, S_['mag_d']/2, 40).translate([S_['mag_u'], S_['mag_v'], sw.WN - S_['mag_t']])
    ro, yo, xo = NF['top_open']
    cav = M.hull(M.compose([slab(circ(NF['in_r']), z0 - 1.0, z0 + NF['taper_z']), slab(circ(ro, -xo, yo), top, top + 1.0), slab(circ(ro, xo, yo), top, top + 1.0)]))
    cav = cav - hs.P(hs.lbox(-150, 150, -400, 400, wf - NF['block'], 300))                                       # keep a solid block behind the dovetail
    rotor = M.hull(M.compose([cyl(NF['rotor_r'], z0, z0 + NF['rotor_rim'], seg=128), cyl(NF['rotor_flat'], z0 + NK['hub_t'] - 0.02, z0 + NK['hub_t'], seg=128)]))
    body = outer - hs.P(groove) - hs.P(mag) - cav + rotor
    g0, g1, gdp = NF['groove']; _, _, f0, f1 = stop_span()
    ring_groove = slab((circ(g1) - circ(g0)) ^ wedge(f0, f1), z0 - 0.5, z0 + gdp)                                # the lug runs in this; what is left solid is the stop
    return nf.clean(body - ring_groove - hub_cuts(z0, stepped=False))
def yoga(): return cyl(h.YOGA['R'], 0.0, h.YOGA['H'], 0.0, YOGA_Y, 192)
def rot(man, a): return man.rotate([0, 0, a])

def orient(man, psi, t, p):
    """Spin a part psi degrees about its own long (Z) axis, tip that axis to direction t, move it to p."""
    t = np.asarray(t, float); t = t/np.linalg.norm(t); z = np.array([0, 0, 1.0]); v = np.cross(z, t); s_ = np.linalg.norm(v); c = float(z @ t)
    if s_ < 1e-9: Rm = np.eye(3)
    else:
        k = v/s_; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); Rm = np.eye(3) + s_*K + (1 - c)*(K @ K)
    a = math.radians(psi); Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
    return man.transform(np.hstack([Rm @ Rz, np.asarray(p, float).reshape(3, 1)]))
def plug_route(size):
    """The line a plug's two ends follow when it is fed up the back: from behind the Yoga on one straight lean (it just clears the
    Yoga's top edge and the column's back wall), straight up the shaft, past the hub in the turning part, forward and out of the top.
    The plug's wide side lies across (along X) the whole way: it never has to turn about its own axis."""
    th, w, ln = size; top = sw.H()['top']; ro, yo, xo = NF['top_open']; zy = h.YOGA['H']
    yb = math.sqrt((NF['in_r'] - 0.4)**2 - (w/2)**2) - th/2 - 1.2                                # in the shaft: clear of the column's curved back wall
    zk = Y_RING + 8.0; lam = math.atan2((YOGA_Y + h.YOGA['R']) + 0.4 + th/2 + 0.6 - yb, zk - zy)   # one lean from the Yoga's top edge to the shaft
    d = np.array([0.0, -math.sin(lam), math.cos(lam)]); k = np.array([0.0, yb, zk])
    yt = min(yb, (NF['rotor_r'] + NF['in_r'])/2 + 0.6)
    return [k - (zk - zy + ln + 10.0)/math.cos(lam)*d, k, np.array([0.0, yt, Z_S + NK['hub_t'] + 4.0]), np.array([0.0, yo + 5.5, top + 3.0]), np.array([0.0, yo + 3.0, top + ln + 8.0])]
def plug_path(size, step=1.5):
    """Poses of a rigid plug whose two ends both stay on plug_route (like a carriage on a track): centre, direction, spin."""
    way = plug_route(size); ln = size[2]; seg = [np.linalg.norm(q - p) for p, q in zip(way[:-1], way[1:])]; cum = np.concatenate([[0.0], np.cumsum(seg)])
    def at(sv):
        k = min(int(np.searchsorted(cum, sv, side='right')) - 1, len(seg) - 1); return way[k] + (sv - cum[k])/seg[k]*(way[k + 1] - way[k])
    out = []
    for sv in np.arange(0.0, cum[-1] - ln, step):
        lo = at(sv); hi = at(sv + ln)
        for _ in range(8):                                                                      # move the top end along the route until the plug is exactly ln long
            hi = at(min(sv + ln + (ln - np.linalg.norm(hi - lo)) + (np.linalg.norm(hi - lo) and 0.0), cum[-1])) if False else hi
        out.append(((lo + hi)/2, hi - lo, 90.0))
    return out
def plug_pass(size, fixed, grow=0.0, detail=False):
    """Overlap of a test plug (made grow bigger all round) with everything along its way. Nothing listed = it passes."""
    th, w, ln = size; P = M.cube([th + 2*grow, w + 2*grow, ln + 2*grow], True); rows = []
    for p, t, psi in plug_path(size):
        v = (orient(P, psi, t, p) ^ fixed).volume()
        if v > 0.01: rows.append((round(v, 1), [round(float(c), 1) for c in p]))
    return rows if detail else (round(max([r[0] for r in rows], default=0.0), 1), len(rows), max(rows, default=None))

def neck_checks():
    out = {}; L, U, C, Rg = lower_neck(), upper_neck(), stem_cap(), nf.ring(); W = nf.top3(); sv = servo(SB, TAIL); Yg = yoga()
    for n, mm in (('lower', L), ('upper', U), ('cap', C)): assert mm.status() == m3.Error.NoError and len(mm.decompose()) == 1, n
    out['heights'] = dict(servo_bottom=SB, floor=round(FLOOR_N, 2), case_top=Y_CASE, fixed_top=round(Y_LID, 3), turning_bottom=round(Z_S, 3), neck_top=round(sw.H()['top'], 2),
                          seam_under_screen=round(hs.Y_O - Z_S, 1), fixed_neck_shows=round(Y_LID - Y_RING, 1))
    out['servo_in_lower_mm3'] = round(sum((v ^ L).volume() for v in sv.values()), 3); out['servo_in_upper_mm3'] = round(sum((v ^ U).volume() for v in sv.values()), 3)
    out['lower_vs_wood_mm3'] = round((L ^ W).volume(), 3); out['lower_vs_yoga_mm3'] = round((L ^ Yg).volume(), 3); out['lower_vs_ring_mm3'] = round((L ^ Rg).volume(), 3)
    out['cap_vs_lower_mm3'] = round((C ^ L).volume(), 3); out['cap_vs_servo_mm3'] = round(sum((v ^ C).volume() for v in sv.values()), 3)
    out['ring_slides_on_mm3'] = round(max((Rg.translate([0, 0, dz]) ^ (L + C)).volume() for dz in (8.0, 14.0, 20.0, 27.0)), 3)        # the ring comes down over the whole fixed neck
    fixed = L + C + Rg + W
    out['upper_on_lower_mm3'] = round((U ^ fixed).volume(), 3)
    out['turning_part_vs_fixed'] = {a: round((rot(U, a) ^ fixed).volume(), 2) for a in (-96, -95.5, -94.5, -90, -45, 0, 45, 90, 94.5, 95.5, 96)}
    Bk = hs.P(sw.bracket()); case = hs.P(hs.frame_layers()); head = case + Bk
    out['upper_vs_bracket_mm3'] = round((U ^ Bk).volume(), 3); out['upper_vs_case_mm3'] = round((U ^ case).volume(), 3)
    out['head_turning_vs_fixed_mm3'] = round(max((rot(head, a) ^ fixed).volume() for a in np.arange(-95, 95.1, 5.0)), 3)
    V = np.array(Bk.to_mesh().vert_properties)[:, :3]; out['bracket_above_fixed_top_mm'] = round(float(V[:, 2].min()) - Y_LID, 2)
    Vc = np.array(case.to_mesh().vert_properties)[:, :3]; low = Vc[Vc[:, 2] < Vc[:, 2].min() + 3.0]
    out['screen_bottom_edge'] = dict(height=round(float(Vc[:, 2].min()), 2), reaches_forward_mm=round(float(-low[:, 1].min()), 1), stem_face_mm=NF['stem_y'], above_stem_top_mm=round(float(Vc[:, 2].min()) - Y_LID, 1))
    e = np.array(exit_cs(True).to_polygons()[0]); out['exit_mm'] = dict(wide=2*NF['shaft_x'], deep=round(float(e[:, 1].max() - e[:, 1].min()), 1),
        behind_yoga_rim=round(float(np.min(np.hypot(e[:, 0], e[:, 1] - YOGA_Y)) - h.YOGA['R']), 2), to_thread_root=round(nf.FT['major'] - nf.FT['depth'] - NF['exit_r'], 2))
    out['shaft_cm2'] = round(shaft_cs().area()/100, 1); out['stem_corner_r'] = round(math.hypot(NF['stem_x'], NF['stem_y']), 1); out['ring_inner_r'] = round(NK['back_r'], 2)
    others = L + U + W + Yg + Rg
    for k, size in NF['plugs'].items(): out['plug_' + k] = dict(size=size, clash=plug_pass(size, others), clash_if_0p5_bigger=plug_pass(size, others, 0.5))
    wl = sum(math.dist(p, q) for p, q in zip(NF['wire'][2][:-1], NF['wire'][2][1:])); out['motor_wire_in_groove_mm'] = round(wl)
    b = L.bounding_box(); out['lower_mm'] = [round(b[3] - b[0], 1), round(b[4] - b[1], 1), round(b[5] - b[2], 1)]
    b = U.bounding_box(); out['upper_mm'] = [round(b[3] - b[0], 1), round(b[4] - b[1], 1), round(b[5] - b[2], 1)]
    out['grams_solid'] = dict(lower=round(L.volume()*1.24e-3), upper=round(U.volume()*1.24e-3), cap=round(C.volume()*1.24e-3, 1))
    out['stop'] = [round(v, 1) for v in stop_span()]
    return out

if __name__ == '__main__':
    if 'kit' in sys.argv:
        for k, v in kit_checks().items(): print(k, v)
        if 'export' in sys.argv: print('stl', export_kit())
        if 'scene' in sys.argv: print(kit_scene())
    if 'neck' in sys.argv:
        for k, v in neck_checks().items(): print(k, v)

def head_wood():
    """The all-wood case B (cad/caseb_wood.py) + the bracket, in this file's frame."""
    import caseb as c_, caseb_wood as w_
    L_ = [c_.ext(g, h.T*(1 - i), h.T*(2 - i)) for i, (nm, g) in enumerate(w_.PIECES)]
    return hs.P(M.batch_boolean(L_, m3.OpType.Add)), hs.P(sw.bracket())
def neck_checks_r():
    """Checks for the cables-outside neck (TAIL = 1)."""
    out = {}; L, U, C, Rg = lower_neck(), upper_neck(), stem_cap(), nf.ring(); W = nf.top3(); sv = servo(SB, TAIL); Yg = yoga()
    for n_, mm in (('lower', L), ('upper', U), ('cap', C)): assert mm.status() == m3.Error.NoError and len(mm.decompose()) == 1, n_
    out['heights'] = dict(servo_bottom=SB, floor=round(FLOOR_N, 2), case_top=Y_CASE, fixed_top=round(Y_LID, 3), turning_bottom=round(Z_S, 3), neck_top=round(sw.H()['top'], 2),
                          fixed_neck_shows=round(Y_LID - Y_RING, 1))
    out['servo_in_lower'] = round(sum((v ^ L).volume() for v in sv.values()), 3); out['servo_in_upper'] = round(sum((v ^ U).volume() for v in sv.values()), 3)
    out['lower_vs_wood'] = round((L ^ W).volume(), 3); out['lower_vs_yoga'] = round((L ^ Yg).volume(), 3); out['lower_vs_ring'] = round((L ^ Rg).volume(), 3)
    out['cap_vs_lower'] = round((C ^ L).volume(), 3); out['cap_vs_servo'] = round(sum((v ^ C).volume() for v in sv.values()), 3)
    out['ring_slides_on'] = round(max((Rg.translate([0, 0, dz]) ^ (L + C)).volume() for dz in (8.0, 14.0, 20.0, 27.0)), 3)
    fixed = L + C + Rg + W
    out['upper_on_lower'] = round((U ^ fixed).volume(), 3)
    out['turning_part_vs_fixed'] = {a: round((rot(U, a) ^ fixed).volume(), 2) for a in (-96, -95.5, -94.5, -90, -45, 0, 45, 90, 94.5, 95.5, 96)}
    case, Bk = head_wood(); head = case + Bk
    out['upper_vs_bracket'] = round((U ^ Bk).volume(), 3); out['upper_vs_case'] = round((U ^ case).volume(), 3)
    out['head_turning_vs_fixed'] = round(max((rot(head, a) ^ fixed).volume() for a in np.arange(-95, 95.1, 5.0)), 3)
    out['head_turning_vs_yoga_or_cartridge_zone'] = round(max((rot(head, a) ^ Yg).volume() for a in np.arange(-95, 95.1, 5.0)), 3)
    V = np.array(Bk.to_mesh().vert_properties)[:, :3]; out['bracket_above_fixed_top_mm'] = round(float(V[:, 2].min()) - Y_LID, 2)
    Vc = np.array(case.to_mesh().vert_properties)[:, :3]; out['case_lowest_above_fixed_top_mm'] = round(float(Vc[:, 2].min()) - Y_LID, 2)
    out['case_lowest_above_wood_top_mm'] = round(float(Vc[:, 2].min()) - Y_TOP, 2)
    # the motor's own cable: its plug slot must open downward behind the Yoga's rim, into the base
    _, _, Y0, Y1 = pocket_box(NK['cl'], TAIL); slot_y0 = Y1 - 0.5
    out['plug_slot_behind_yoga_rim_mm'] = round(slot_y0 - (YOGA_Y + h.YOGA['R']), 2)
    probe = box(-NK['slot_x'] + 0.5, NK['slot_x'] - 0.5, Y1 + 0.5, Y1 + 8.0, Y_UNDER - 2.0, SB + 7.5)     # a plug-sized block in the slot, down to below the foot
    out['plug_slot_open_mm3'] = round((probe ^ L).volume(), 3)
    out['stem'] = dict(wide=2*NF['stem_x'], face_behind_axis=round(NF['stem_y'], 2), corner_r=round(math.hypot(NF['stem_x'], NF['stem_y']), 1), ring_inner_r=round(NK['back_r'], 2))
    b = L.bounding_box(); out['lower_mm'] = [round(b[3] - b[0], 1), round(b[4] - b[1], 1), round(b[5] - b[2], 1)]
    b = U.bounding_box(); out['upper_mm'] = [round(b[3] - b[0], 1), round(b[4] - b[1], 1), round(b[5] - b[2], 1)]
    out['grams_solid'] = dict(lower=round(L.volume()*1.24e-3), upper=round(U.volume()*1.24e-3), cap=round(C.volume()*1.24e-3, 1))
    out['stop'] = [round(v, 1) for v in stop_span()]
    return out
