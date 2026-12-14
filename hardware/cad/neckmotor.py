"""Motor layout "X2" on the real model (7 Dec 2026). REVIEW MODEL ONLY: no print files until the servo has been measured.

The STS3215 stands INSIDE a fixed lower neck, shaft up on the neck's axis (z = -40, as in the mock-up). The upper part of today's
neck (same flat front, same dovetail, same bracket and head position) turns on the servo's horn. A black ring screws down on the
neck's foot from above; the neck's thin flange sits under the wood top, so the top is clamped and nothing is glued.

Unknown until measured (drawn here from the listing: 45.2 x 24.7 x 35): where the shaft sits along the body (E), the boss and horn
sizes, the height from case bottom to horn face (STACK), where the cable sockets are.
Build frame: X = x, Y = -z (so the back is +Y), Z = y. The neck's axis is at the origin here; ZN moves it in the world."""
import json, math, sys, numpy as np, manifold3d as m3
import hub_stand as hs, hub_v1 as h, swivel as sw, pilltop as pt, pillframe as pf, blend as bl
M = m3.Manifold; CS = m3.CrossSection
S_ = sw.SW; T = h.T
ZN = pt.TP['zn']; Y_TOP0 = pt.TP['y0']; Y_TOP = Y_TOP0 + 2*T                                   # -40, 51.6, 56.68
SV = dict(L=45.2, W=24.7, H=35.0, E=11.3, body_h=32.0, boss_r=9.0, horn_r=12.0, horn_t=2.5)     # E, boss, horn: ASSUMED
NK = dict(r=S_['col_r'], wall=2.4, cl=0.25, ring_r=pt.TP['ring_r'], ring_h=6.0, under_r=pt.TP['under_r'], under_t=2.0,
          thread_r=pt.TP['neck_r'] - 0.6, seam=92.3, gap=0.6, horn_pocket=2.0, plate=3.0, lid=1.5, spine_r=3.0)
STACK = SV['H'] + SV['horn_t']                                                                 # case bottom to horn face, as drawn: 37.5
Y_HORN = NK['seam'] + NK['horn_pocket']; Y_SERVO0 = Y_HORN - STACK                              # 94.3, 56.8
Y_LID = NK['seam'] - NK['gap']                                                                  # top of the fixed neck: 91.7
Y_RING = Y_TOP + NK['ring_h']                                                                   # 62.68

def cyl(r, y0, y1, x=0.0, Y=0.0, seg=160): return M.cylinder(y1 - y0, r, r, seg).translate([x, Y, y0])
def box(x0, x1, Y0, Y1, y0, y1): return M.cube([x1 - x0, Y1 - Y0, y1 - y0]).translate([x0, Y0, y0])
def servo_box(grow=0.0):
    """The servo body in plan: x +-W/2, from E in front of the shaft to L - E behind it."""
    return (-SV['W']/2 - grow, SV['W']/2 + grow, -SV['E'] - grow, SV['L'] - SV['E'] + grow)
def outline(grow=0.0):
    """Lower neck in plan: today's 62 mm circle plus a spine at the back that covers the servo's tail."""
    x0, x1, Y0, Y1 = servo_box(NK['cl'] + NK['wall'] + grow)
    spine = hs.rrect(x1 - x0, Y1, NK['spine_r'] + grow).translate([0, Y1/2])
    return CS.circle(NK['r'] + grow, 160) + spine
def servo():
    x0, x1, Y0, Y1 = servo_box()
    body = box(x0, x1, Y0, Y1, Y_SERVO0, Y_SERVO0 + SV['body_h'])
    boss = cyl(SV['boss_r'], Y_SERVO0 + SV['body_h'] - 0.1, Y_SERVO0 + SV['H'])
    horn = cyl(SV['horn_r'], Y_SERVO0 + SV['H'], Y_HORN)
    return body + boss, horn
def lower_neck():
    col = M.extrude(outline(), Y_LID - Y_RING).translate([0, 0, Y_RING])
    thr = cyl(NK['thread_r'], Y_TOP0, Y_RING)
    under = cyl(NK['under_r'], Y_TOP0 - NK['under_t'], Y_TOP0)
    keys = M.compose([box(-pt.TP['key_w']/2 + 0.2, pt.TP['key_w']/2 - 0.2, NK['thread_r'] - 1.0, pt.TP['neck_r'] + pt.TP['key_d'] - 0.3, Y_TOP0, Y_TOP - 0.5)
                      .rotate([0, 0, a + 90.0]) for a in pt.TP['key_ang']])
    body = col + thr + under + keys
    x0, x1, Y0, Y1 = servo_box(NK['cl'])                                                        # servo pocket, open to the top; lid closes it
    cav = box(x0, x1, Y0, Y1, Y_SERVO0 - 0.2, Y_LID - NK['lid'])
    chan = (M.extrude(CS.circle(NK['r'] - NK['wall'], 120), Y_LID - NK['lid'] - (Y_TOP0 - NK['under_t']) + 2).translate([0, 0, Y_TOP0 - NK['under_t'] - 1])
            - box(x0 - 1.6, x1 + 1.6, -80, 80, -10, 300))                                       # two side channels for the cables
    low = cyl(NK['thread_r'] - 3.9, Y_TOP0 - NK['under_t'] - 1, Y_SERVO0 - 1.2) - box(x0 - 1.6, x1 + 1.6, Y0 - 1.6, 12.0, -10, 300)   # open under the back
    boss = cyl(SV['boss_r'] + 1.0, Y_LID - NK['lid'] - 1, Y_LID + 1)
    return body - cav - chan - low - boss
def ring():
    r = NK['ring_r']; hgt = NK['ring_h']
    body = (M.cylinder(hgt - 1.0, r, r, 192) + M.cylinder(1.0, r, r - 1.0, 192).translate([0, 0, hgt - 1.0])).translate([0, 0, Y_TOP])
    return body - cyl(NK['thread_r'] + 0.3, Y_TOP - 1, Y_RING + 1)
def upper_neck():
    """Today's neck above the seam, with a bottom plate that sits on the horn."""
    Hh = sw.H(); top = Hh['top']
    col = cyl(S_['col_r'], NK['seam'], top)
    body = col - hs.P(hs.lbox(-150, 150, -400, 400, sw.WN, 300))
    gd = S_['dt_d'] + S_['dt_floor']; wo, wf = sw.WN + 1.0, sw.WN - gd
    groove = sw.prism_v([(-sw.dt_half(wo, S_['dt_cl']), wo), (sw.dt_half(wo, S_['dt_cl']), wo),
                         (sw.dt_half(wf, S_['dt_cl']), wf), (-sw.dt_half(wf, S_['dt_cl']), wf)], -S_['lip'], 120)
    body = body - hs.P(groove)
    body = body - M.cylinder(400, S_['bore_r'], S_['bore_r'], 96).translate([0, -S_['bore_z'], NK['seam'] + NK['horn_pocket'] + NK['plate']])   # cable bore above the plate
    body = body - cyl(SV['horn_r'] + 0.5, NK['seam'] - 1, Y_HORN)                                                                          # horn sits in a pocket
    x0, x1, Y0, Y1 = servo_box(NK['cl'])
    slots = (M.extrude(CS.circle(NK['r'] - NK['wall'], 120), 20).translate([0, 0, NK['seam'] - 5]) - box(x0 - 1.6, x1 + 1.6, -80, 80, 0, 300)
             - box(-80, 80, -80, -6, 0, 300))                                                                                               # cables cross the plate at the sides
    return body - slots
def cables():
    """Three cable centre lines (world x, y, z relative to the neck axis): case back -> bore -> side channel -> behind the Yoga."""
    out = []
    for x_top, x_ch in ((-6.0, -21.0), (0.0, 21.0), (6.0, 22.5)):
        out.append([[x_top, 118.0, 12.0], [x_top, 108.0, 2.0], [x_ch*0.6, 99.0, -8.0], [x_ch, 92.0, -14.0], [x_ch, 66.0, -16.0], [x_ch, 56.0, -22.0], [x_ch*0.9, 47.0, -30.0], [x_ch*0.8, 30.0, -34.0]])
    return out

def checks():
    out = {}; L, U, Rg = lower_neck(), upper_neck(), ring(); body, horn = servo()
    for n, mm in (('lower', L), ('upper', U), ('ring', Rg)): assert mm.status() == m3.Error.NoError and mm.volume() > 0, n
    Bk = hs.P(sw.bracket()); case = hs.P(hs.frame_layers())
    out['servo_bottom_y'] = round(Y_SERVO0, 2); out['servo_over_yoga_mm'] = round(Y_SERVO0 - h.YOGA['H'], 2); out['horn_face_y'] = round(Y_HORN, 2)
    out['seam_y'] = [round(Y_LID, 2), NK['seam']]; out['seam_under_screen_mm'] = round(hs.Y_O - NK['seam'], 1)
    out['servo_in_lower_mm3'] = round((body ^ L).volume(), 3); out['horn_in_upper_mm3'] = round((horn ^ U).volume(), 3)
    out['upper_vs_bracket_mm3'] = round((U ^ Bk).volume(), 3); out['upper_vs_case_mm3'] = round((U ^ case).volume(), 3)
    # the head (case, bracket, upper neck) turning over the fixed parts
    head = case + Bk + U; fixed = L + Rg
    out['turn_clash_mm3'] = round(max((head.rotate([0, 0, a]) ^ fixed).volume() for a in np.arange(-90, 90.1, 5.0)), 3)
    V = np.array(Bk.to_mesh().vert_properties)[:, :3]; out['bracket_lowest_y'] = round(float(V[:, 2].min()), 2)
    out['fixed_top_to_bracket_mm'] = round(float(V[:, 2].min()) - Y_LID, 2)
    b = L.bounding_box(); out['lower_neck_mm'] = [round(b[3] - b[0], 1), round(b[4] - b[1], 1), round(b[5] - b[2], 1)]
    out['spine_proud_mm'] = round(servo_box(NK['cl'] + NK['wall'])[3] - NK['r'], 2); out['spine_wide_mm'] = round(SV['W'] + 2*(NK['cl'] + NK['wall']), 1)
    out['servo_corner_r'] = round(math.hypot(SV['W']/2, SV['L'] - SV['E']), 2); out['thread_inner_r'] = round(NK['thread_r'] - 3.9, 2)
    out['under_flange_over_yoga_mm'] = round(Y_TOP0 - NK['under_t'] - h.YOGA['H'], 2)
    out['ring_top_y'] = round(Y_RING, 2); out['fixed_neck_shows_mm'] = round(Y_LID - Y_RING, 1)
    out['grams'] = dict(lower=round(L.volume()*1.24e-3*0.55), upper=round(U.volume()*1.24e-3*0.55), ring=round(Rg.volume()*1.24e-3*0.8))
    # room for cables: the part of the neck's opening that is behind the Yoga's rim
    from shapely.geometry import Point
    hole = Point(0, ZN).buffer(NK['thread_r'] - 3.9, 128); yoga = Point(0, 0).buffer(h.YOGA['R'] + 1.0, 256)
    out['opening_behind_yoga_cm2'] = round((hole - yoga).area/100, 1)
    return out

def export(path='/home/claude/robot/stand2/motor/motor.json'):
    import os; os.makedirs(os.path.dirname(path), exist_ok=True)
    mv = lambda man: man.translate([0, -ZN, 0]); body, horn = servo()
    P = {k: h.pack(hs.tm(mv(man), True)) for k, man in dict(lower=lower_neck(), upper=upper_neck(), ring=ring(), servo=body, horn=horn).items()}
    json.dump(dict(parts=P, meta=dict(zn=ZN, y_top=Y_TOP, y_ring=Y_RING, y_lid=Y_LID, seam=NK['seam'], y_servo0=Y_SERVO0, y_horn=Y_HORN, cables=cables(), sv=SV, nk=NK, **checks())), open(path, 'w'))
    return path

if __name__ == '__main__':
    for k, v in checks().items(): print(k, v)
    if 'export' in sys.argv: print(export())
