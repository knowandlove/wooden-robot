"""Hub robot, final layout (Jason, 5 Dec 2026): the Yoga, the collar he already cut (on command strips), and the
screen case he already built, joined by ONE printed stand. Plus a printed clip on the screen's top edge that holds the
Unistorm Pi camera (front) and the Pi Zero 2 WH (back) that turns it into a USB webcam for the Yoga.

World: x right (seen from the front), y up from the desk, z toward the front.  Collar plan coords (x, z) as hub_v1.
Print frame: X = x, Y = -z, Z = y (a proper rotation).  Screen-case frame (u, v, w): u = x, v up the face from the
bottom edge, w out of the front face (front face w = 0, back face w = -12.7).
Review model and checks only.  Print files are held until Jason signs off."""
import math, json, os, numpy as np, trimesh, manifold3d as m3
from shapely.geometry import Point, box as sbox
from shapely.ops import unary_union
import hub_v1 as h, frame as f

M = m3.Manifold; CS = m3.CrossSection
T = h.T; Y0 = h.Y0
DECK_TOP = Y0 + 10*T                    # top of collar layer 10 (the solid deck), 74.0
COLLAR_TOP = Y0 + 11*T                  # top of layer 11 (the locator ring), 76.54
FT, FW, FH = 12.7, f.F['w'], f.F['h']    # screen case thickness, width, height
LEANS = (12.0, 15.0, 20.0); LEAN = 15.0     # 15 is the assumption; the review shows all three

# ---------------- stand ----------------
NECK_R = 31.0                            # same 62 mm neck as before
FOOT = dict(r=h.FOOT_R, t=2.0)           # 43.6: drops into ring 11's opening (r 44.2) and sits on the deck
BORE = dict(r=14.0, z=-11.0)             # 28 mm cable hole, centred inside the collar's cable drop (r16 at z=-10)
GRV = dict(d=10.0, cf=0.3, cb=0.3, rib=0.45, rib_u=21.0, ch=1.2)   # groove depth, front/back clearance, crush ribs, entry chamfer
NECK_VIS = 30.0                          # neck showing above the collar, measured on its axis
WALL = 2.0                               # least plastic between the groove and the cable hole
NOTCH = dict(u=12.0, v0=2.5, back=5.5)   # centre of the back wall opened into the cable hole: the frame's bottom screw
                                         # head (0,-62 -> 8.5 mm up the back) sits here, and cables drop straight in
POD_G = 0; POD_LAYERS = 0
def setup(lean):
    """Where the screen sits for a given lean. Z_O: the screen's bottom-front edge, ahead of the neck axis, as far back as
    the cable hole allows. Y_O: its height, so the neck top sits NECK_VIS above the collar on the neck's axis."""
    global NOW, th, s, c, Z_O, Y_O, LOC
    NOW = lean; th = math.radians(lean); s, c = math.sin(th), math.cos(th)
    Z_O = max(20.5, round(BORE['z'] + BORE['r'] + WALL + GRV['d']*s + (FT + GRV['cb'])*c + 0.15, 1))
    Y_O = COLLAR_TOP + NECK_VIS - (GRV['d'] - Z_O*s)/c
    LOC = np.array([[1, 0, 0, 0], [0, s, -c, -Z_O], [0, c, s, Y_O]], dtype=float)   # frame-local (u,v,w) -> print (X,Y,Z)
setup(LEAN)
def L2W(u, v, w):  return np.array([u, Y_O + v*c + w*s, Z_O - v*s + w*c])
def P2W(V):        V = np.asarray(V, float); return np.stack([V[..., 0], V[..., 2], -V[..., 1]], -1)
def lbox(u0, u1, v0, v1, w0, w1): return M.cube([u1-u0, v1-v0, w1-w0]).translate([u0, v0, w0])      # frame-local
def lprism(pts_wv, u0, u1):              # 2D polygon in (w, v), extruded along u, frame-local
    cs = CS([[(-w, v) for w, v in pts_wv]])           # (a=-w, b=v, e=u) -> proper rotation
    R = np.array([[0, 0, 1, u0], [0, 1, 0, 0], [-1, 0, 0, 0]], dtype=float)
    return M.extrude(cs, u1-u0).transform(R)
def P(man): return man.transform(LOC)    # frame-local -> print frame

def stand():
    R = FOOT['r']                         # 0.6 mm chamfer on the bottom edge so first-layer squish can't make it too big for the ring
    foot = (M.cylinder(0.6, R - 0.6, R, 160) + M.cylinder(FOOT['t'] - 0.6, R, R, 160).translate([0, 0, 0.6])).translate([0, 0, DECK_TOP])
    neck = M.cylinder(80, NECK_R, NECK_R, 160).translate([0, 0, DECK_TOP + FOOT['t'] - 0.01])
    body = foot + neck
    O = np.array([0, -Z_O, Y_O]); n = np.array([0, s, c])                 # v-hat in print frame
    body = body.trim_by_plane([0, -s, -c], -(O @ n + GRV['d']))            # slanted top, square to the screen
    w0, w1 = -(FT + GRV['cb']), GRV['cf']
    body = body - P(lbox(-80, 80, 0, GRV['d'] + 30, w0, w1))               # the groove the screen case drops into
    for su in (-1, 1):                                                     # two crush ribs on the back wall
        body = body + (P(lbox(su*GRV['rib_u']-1, su*GRV['rib_u']+1, 0.8, GRV['d']-1.6, w0, w0 + GRV['rib'])) ^ (foot + neck))
    body = body - P(lbox(-NOTCH['u'], NOTCH['u'], NOTCH['v0'], GRV['d'] + 30, w0 - NOTCH['back'], w0 + 0.01))   # centre notch
    d, ch = GRV['d'], GRV['ch']
    body = body - P(lprism([(w1-0.01, d-ch), (w1-0.01, d+0.6), (w1+ch+0.6, d+0.6)], -80, 80))    # entry chamfers
    body = body - P(lprism([(w0+0.01, d-ch), (w0-ch-0.6, d+0.6), (w0+0.01, d+0.6)], -80, 80))
    body = body - M.cylinder(200, BORE['r'], BORE['r'], 96).translate([0, -BORE['z'], DECK_TOP - 1])
    return body

# ---------------- stand v2: the neck joins the BACK of the screen case (Jason, 5 Dec) ----------------
BACK = dict(neck_r=31.0, vis=25.0, trim=25.0, v_mid=8.0, plate_t=6.0, plate_u=20.0, plate_top=22.0, plate_bot=-9.5,
            ledge_u=18.0, ledge_d=7.7, ledge_lip=1.5, relief_v=14.0, relief_d=2.1,
            slot=3.6, head=8.4, web=2.5, head_h=3.2, drop=7.0, top_dy=12.0, bore_z=-10.0, bore_r=14.0, chan_u=12.0)
SCREW_V = FH/2 - 62.0                    # the case's bottom middle screw sits 8.5 mm up the back from the bottom edge
def setup_back():
    """Screen position for the behind-the-screen neck at the locked 15 degree lean. Y_O: bottom edge NECK vis above the
    collar. Z_O: chosen so the screen's back plane cuts the neck's front 'trim' mm forward of the axis at the plate's middle."""
    global NOW, th, s, c, Z_O, Y_O, LOC
    NOW = 15.0; th = math.radians(15.0); s, c = math.sin(th), math.cos(th); B = BACK
    Y_O = COLLAR_TOP + B['vis']
    Z_O = B['trim'] + B['v_mid']*s + (FT + 0.2)*c
    LOC = np.array([[1, 0, 0, 0], [0, s, -c, -Z_O], [0, c, s, Y_O]], dtype=float)
def stand_back():
    B = BACK; wp = -(FT + 0.2); wb = wp - B['plate_t']
    R = FOOT['r']
    foot = (M.cylinder(0.6, R - 0.6, R, 160) + M.cylinder(FOOT['t'] - 0.6, R, R, 160).translate([0, 0, 0.6])).translate([0, 0, DECK_TOP])
    ytop = Y_O + B['top_dy']
    col = M.cylinder(ytop - DECK_TOP - FOOT['t'] + 0.01, B['neck_r'], B['neck_r'], 160).translate([0, 0, DECK_TOP + FOOT['t'] - 0.01])
    # plate and shelf narrow toward the bottom (45 degree sides) so nothing overhangs the round column when printed
    trap = M.extrude(CS([[(-9, -40), (9, -40), (9, B['plate_bot'] - 0.1), (B['plate_u'], B['plate_bot'] + 11.4), (B['plate_u'], 60),
                          (-B['plate_u'], 60), (-B['plate_u'], B['plate_bot'] + 11.4), (-9, B['plate_bot'] - 0.1)]]), 80).translate([0, 0, -60])
    plate = P(lbox(-B['plate_u'], B['plate_u'], B['plate_bot'], B['plate_top'], wb, wp) ^ trap)
    body = (col + plate) - P(lbox(-120, 120, -200, 300, wp, 200))                       # nothing in front of the case's back
    body = body - P(lbox(-B['plate_u'] - 1, B['plate_u'] + 1, B['relief_v'], B['plate_top'] + 1, wp - B['relief_d'], wp + 0.1))  # clear of the display board
    # keyhole for the bottom middle screw: head drops in at the top, slides down behind a thin web
    vh = SCREW_V; ve = vh + B['drop']
    slot = P(lbox(-B['slot']/2, B['slot']/2, vh, ve, wp - B['web'] - 0.01, wp + 0.1))
    entry = P(M.cylinder(B['web'] + 0.2, B['head']/2, B['head']/2, 32).translate([0, ve, wp - B['web'] - 0.1]))
    pocket = P(M.hull(M.compose([M.cylinder(B['head_h'], B['head']/2, B['head']/2, 32).translate([0, v, wp - B['web'] - B['head_h']]) for v in (vh, ve)])))
    body = body - slot - entry - pocket
    # hidden shelf under the back of the bottom edge, 45 degree underside so it prints without supports
    ledge = P(lprism([(wp - 1.5, 0.0), (wp + B['ledge_d'], 0.0), (wp + B['ledge_d'], -B['ledge_lip']),
                      (wp - 1.5, -B['ledge_lip'] - B['ledge_d'] - 1.5)], -B['ledge_u'], B['ledge_u']) ^ trap)  # reaches 1.5 mm into the plate
    body = body + ledge + foot
    body = body - M.cylinder(300, B['bore_r'], B['bore_r'], 96).translate([0, -B['bore_z'], DECK_TOP - 1])        # cable hole
    # cable channel: from just behind the plate down into the cable hole
    zc = Z_O - (ytop - Y_O)/c*s + wb*c - 1.5                                                        # plate back at the top
    body = body - M.cube([2*B['chan_u'], zc - B['bore_z'], 16]).translate([-B['chan_u'], -zc, ytop - 15])
    return body
def back_checks(S):
    B = BACK; out = {}
    assert S.status() == m3.Error.NoError; out['genus'] = S.genus()
    out['bore_in_cable_drop'] = bool(math.hypot(0, B['bore_z'] - h.HOLE['z']) + B['bore_r'] <= h.HOLE['r'] + 1e-6)
    out['back_wall_mm'] = round(B['neck_r'] - abs(B['bore_z']) - B['bore_r'], 1)
    bot_front = L2W(0, 0, 0); bot_back = L2W(0, 0, -FT)
    out['screen_bottom_above_collar_mm'] = round(bot_back[1] - COLLAR_TOP, 1)
    out['screen_front_edge_z'] = round(bot_front[2], 1)
    G = pod_frame(); out['total_height_mm'] = round(L2W(0, G['v1'], G['wf'])[1], 1)
    vb = S.bounding_box(); out['print_height_mm'] = round(vb[5] - DECK_TOP, 1); out['stand_g'] = round(S.volume()*1.24e-3*0.45)
    # how much of the shelf shows below the case, seen straight from the front: it is set back from the face
    out['shelf_setback_mm'] = round(-(-(FT + 0.2) + B['ledge_d']), 1)
    st = stability(S, 'fc'); out['tip_push_N'] = st['tip_push_N']; out['tilt_deg'] = st['tilt_deg']; out['com'] = st['com']
    return out

# ---------------- camera clip ----------------
CAM = dict(flex=60.0, head=12.0, conn=8.0, w=11.5, neck=6.0, lens=8.5, thick=5.0)   # Pi Zero mini camera, maker's sizes [MEASURE]
PI = dict(L=65.0, W=30.0, t=1.4, hole=(3.5, 3.5), csi_h=1.2, usb_x=41.4, pwr_x=54.0, hdmi_x=12.4, hdr_h=8.5)
CLIP = dict(cl=0.2, pod_w=24.0, pod_d=8.0, pod_bot=124.5, top=2.4, pad=1.5, plate=2.4, plate_w=36.0, plate_bot=68.0,
            pad_bot=121.0, so=2.0, pi_top=136.5, lens_v=133.0, pocket=(12.8, 126.5, 5.6), win=9.5)
def rrect(wd, ht, r): return CS.square([wd - 2*r, ht - 2*r], True).offset(r, m3.JoinType.Round, 2, 48)
def clip():
    C = CLIP; cl = C['cl']; top0 = FH + cl; top1 = top0 + C['top']
    wf0 = cl; wf1 = cl + C['pod_d']                                       # pod, in front of the face
    wp0 = -(FT + cl); wp1 = wp0 - C['pad']; wp2 = wp1 - C['plate']           # pad touches the back; plate behind it
    pod = M.extrude(rrect(C['pod_w'], top1 - C['pod_bot'], 4.0), C['pod_d']).translate([0, (top1 + C['pod_bot'])/2, wf0])
    bridge = lbox(-C['pod_w']/2, C['pod_w']/2, top0, top1, wp2, wf1)
    pl_h = top1 - C['plate_bot']
    plate = M.extrude(rrect(C['plate_w'], pl_h, 4.0), C['plate']).translate([0, (top1 + C['plate_bot'])/2, wp2])
    pad = lbox(-C['plate_w']/2 + 1, C['plate_w']/2 - 1, C['pad_bot'], top0, wp1, wp0)
    body = pod + bridge + plate + pad
    pw, pv0, pd = C['pocket']                                               # camera pocket (open toward the face)
    body = body - lbox(-pw/2, pw/2, pv0, top0 + 0.8, wf0 - 0.01, wf0 + pd)
    body = body - lbox(-6.2, 6.2, top0 - 0.01, top0 + 0.8, wp2 - 0.1, wf0 + 0.5)        # flex channel over the top edge
    body = body - lbox(-6.4, 6.4, 137.5, top0 + 0.8, wp2 - 0.1, wp0 + 0.1)              # flex slot through pad and plate
    lens = M.cylinder(C['pod_d'], C['win']/2, C['win']/2, 48).translate([0, C['lens_v'], wf0 + pd - 0.3])
    cone = M.cylinder(1.4, C['win']/2, C['win']/2 + 1.4, 48).translate([0, C['lens_v'], wf1 - 1.39])
    body = body - lens - cone
    sv, su = 62.0 + FH/2, 0.0                                              # top frame screw (0, 62): head pokes into a hole
    body = body - M.cylinder(C['pad'] + C['plate'] + 0.2, 4.0, 4.0, 40).translate([su, sv, wp2 - 0.1])
    # Pi Zero 2 WH: portrait, camera socket up, parts side facing back; four standoffs with tapered pins
    vb0 = C['pi_top'] - PI['L']; wb0 = wp2 - C['so']
    for x in (PI['hole'][0], PI['L'] - PI['hole'][0]):
        for y in (PI['hole'][1], PI['W'] - PI['hole'][1]):
            uu, vv = y - PI['W']/2, vb0 + x
            st = M.cylinder(C['so'] + 0.01, 2.5, 2.5, 32).translate([uu, vv, -C['so']])
            pin = M.cylinder(PI['t'] + 1.8, 1.10, 1.42, 24).translate([uu, vv, -C['so'] - PI['t'] - 1.8])
            body = body + (st + pin).translate([0, 0, wp2])
    return body

FC = dict(w=79.0, h=48.0, d=58.0, r=6.0, lens_u=0.0, ring_d=34.0, glass_d=21.0, front=4.0, kg=0.096 + 0.045,
          led=(-31.7, 0.0), screw=(0.0, 32.5), screw_tol=4.0)
# Measured from Jason's three ruler photos (5 Dec), using the camera's own outline as the scale (the photos have strong
# perspective, so the ruler only checks it): lens centred left-right (within about 1 mm; it is not off to one side) and
# taken as centred top-bottom. Blue status light (Elgato: "status LED", left edge of the front): 31.7 mm left of centre,
# level with the lens centre (Jason checked on the camera, 5 Dec; the photos alone could not settle its height). 1/4-inch thread: centred left-right, 32.5 mm
# behind the front (+-2.5), checked two ways (side photo, and the bottom photo corrected for perspective, where the
# round pad also comes out round). The floor gets a slot so +-4 mm of thread position still lines up.
# Elgato Facecam (original): W 79 x H 48 x D 58 mm, 96 g without mount (Elgato spec). Its monitor clip is drawn roughly.
def facecam():
    top = FH + 0.2; pl = 4.0; cy = top + pl + FC['h']/2
    plate = lbox(-24, 24, top, top + pl, -FT - 9, FC['front'] - 6)
    lip = lbox(-24, 24, top - 11, top, 0.2, 3.4)
    leg = lbox(-21, 21, top - 44, top, -FT - 6.6, -FT - 3.4)          # rear flap, clear of the top frame screw head
    body = M.extrude(rrect(FC['w'], FC['h'], FC['r']), FC['d']).translate([0, cy, FC['front'] - FC['d']])
    ring = M.cylinder(3.0, FC['ring_d']/2, FC['ring_d']/2, 64).translate([FC['lens_u'], cy, FC['front'] - 0.01])
    glass = M.cylinder(0.6, FC['glass_d']/2, FC['glass_d']/2, 64).translate([FC['lens_u'], cy, FC['front'] + 2.99])
    led = M.cylinder(0.4, 1.4, 1.4, 16).translate([-FC['w']/2 + 7, cy - 8, FC['front'] - 0.01])
    return dict(body=body, ring=ring, glass=glass, mount=plate + lip + leg, led=led)

# ---------------- camera pod: the Facecam worked into the design ----------------
POD = dict(cl=0.5, wall=2.4, floor=3.0, top=3.0, bezel=2.54, lens_d=36.0, led_d=3.0, front=2.74, r=8.0, ch=1.2,
           lip=6.0, leg=18.0, leg_t=2.6, rib=0.4, slot_r=3.4)
# Printed face down (front on the bed): walls rise straight, the open back is the top. Only the back leg needs a
# support (build plate only); its hidden face rests against the case back. The lip is flush with the face so it
# starts on the bed.
def pod_frame():
    """Where the Facecam sits in the pod (frame-local). Lens centred on the robot (u = 0), so the body sits to one side."""
    P_ = POD; c = P_['cl']; v0 = FH + 0.2; vb = v0 + P_['floor'] + c; vt = vb + FC['h'] + c; v1 = vt + P_['top']
    wf = P_['front']; wcam = wf - P_['bezel']; wback = wcam - FC['d'] - 1.0; uc = -FC['lens_u']
    half = max(abs(uc - FC['w']/2), abs(uc + FC['w']/2)) + c + P_['wall']
    return dict(v0=v0, vb=vb, vt=vt, v1=v1, wf=wf, wcam=wcam, wback=wback, uc=uc, half=half, lens_v=vb + FC['h']/2)
def pod():
    P_ = POD; G = pod_frame(); c = P_['cl']; ch = P_['ch']
    W, H, D = 2*G['half'], G['v1'] - G['v0'], G['wf'] - G['wback']; vc = (G['v0'] + G['v1'])/2
    core = M.extrude(rrect(W, H, P_['r']), D - 2*ch).translate([0, vc, G['wback'] + ch])
    face = M.extrude(rrect(W - 2*ch, H - 2*ch, P_['r'] - ch), 0.01)
    shell = M.hull(M.compose([core, face.translate([0, vc, G['wf'] - 0.01]), face.translate([0, vc, G['wback']])]))   # chamfered edges
    cav = M.extrude(rrect(FC['w'] + 2*c, FC['h'] + 2*c, FC['r']), G['wcam'] - G['wback'] + 0.6).translate([G['uc'], G['vb'] + FC['h']/2, G['wback'] - 0.6])
    body = shell - cav
    side = G['uc'] - FC['w']/2 - c                                                                            # left edge of the camera bay
    if side - 2.0 - (-G['half'] + P_['wall']) > 1.0:                                                          # only if the lens were off-centre
        body = body - lbox(-G['half'] + P_['wall'], side - 2.0, G['vb'] - c, G['vt'], G['wback'] - 0.6, G['wcam'])
    lens = M.cylinder(P_['bezel'] + 1, P_['lens_d']/2, P_['lens_d']/2, 96).translate([0, G['lens_v'], G['wcam'] - 0.5])
    cone = M.cylinder(1.0, P_['lens_d']/2, P_['lens_d']/2 + 1.0, 96).translate([0, G['lens_v'], G['wf'] - 0.999])
    led = M.cylinder(P_['bezel'] + 1, P_['led_d']/2, P_['led_d']/2, 32).translate([G['uc'] + FC['led'][0], G['lens_v'] + FC['led'][1], G['wcam'] - 0.5])
    body = body - lens - cone - led
    lb, lt = G['v0'] - P_['lip'], G['v0'] + ch + 0.1                       # lip flush with the face, 0.8 mm chamfer on its bottom front edge
    lip = M.hull(M.compose([lbox(-40, 40, lb + 0.8, lt, 0.2, G['wf']), lbox(-40, 40, lb, lt, 0.2, G['wf'] - 0.8)]))
    wl = -(FT + 0.2)
    leg = lbox(-30, 30, G['v0'] - P_['leg'], G['v0'] + 0.5, wl - P_['leg_t'], wl)
    ribs = [lbox(su*18 - 1, su*18 + 1, G['v0'] - P_['leg'] + 2, G['v0'] - 2, wl, wl + P_['rib']) for su in (-1, 1)]
    body = body + lip + leg + M.batch_boolean(ribs, m3.OpType.Add)
    body = body - M.cylinder(P_['leg_t'] + 1, 4.0, 4.0, 40).translate([0, 62.0 + FH/2, wl - P_['leg_t'] - 0.5])   # top frame screw head
    vents = [lbox(u - 2, u + 2, G['v0'] - 0.1, G['vb'] + 0.1, G['wback'] + 8, wl - 6) for u in (-24, -12, 12, 24)]
    body = body - M.batch_boolean(vents, m3.OpType.Add)                                                       # hidden vents under the back
    hatc = hat_center()                                                                                          # magnet for the top hat
    body = body - lbox_cyl_v(hatc[0], G['v1'] - (HAT['mag_t'] - 0.6), G['v1'] + 0.01, hatc[2], HAT['mag_d']/2)
    us, ws = G['uc'] + FC['screw'][0], G['wcam'] - FC['screw'][1]; t_ = FC['screw_tol']   # slot for the thumbscrew, along the depth
    body = body - M.hull(M.compose([lbox_cyl_v(us, G['v0'] - 0.1, G['vb'] + 0.1, w, P_['slot_r']) for w in (ws - t_, ws + t_)]))
    return body

# ---------------- thumbscrew: printed 1/4-20 into the Facecam's brass thread, fluted black knob ----------------
TS = dict(P=25.4/20, dmaj=6.15, depth=0.65, crest=0.16, L=7.0, kd=18.0, kh=6.0, flutes=24)
# 1/4-20 is the standard camera thread (6.35 mm, 20 turns per inch). Printed 0.2 mm under size so it turns into the
# brass insert. Length past the knob: 3 mm through the pod floor + 4 mm into the camera (inserts are 5-6 mm deep).
def ts_section():
    P = TS['P']; Rj = TS['dmaj']/2; Rn = Rj - TS['depth']; fl = TS['depth']*math.tan(math.radians(30)); cr = TS['crest']
    root = P - cr - 2*fl; pts = []
    for i in range(96):
        th = 2*math.pi*i/96; u = (-P*th/(2*math.pi)) % P
        if u < cr: r = Rj
        elif u < cr + fl: r = Rj - TS['depth']*(u - cr)/fl
        elif u < cr + fl + root: r = Rn
        else: r = Rn + TS['depth']*(u - cr - fl - root)/fl
        pts.append((r*math.cos(th), r*math.sin(th)))
    return CS([pts])
def thumbscrew():
    """Print orientation: knob on the bed, thread up. Right-hand thread (positive twist = counter-clockwise going up)."""
    P = TS['P']; Rj = TS['dmaj']/2; Rn = Rj - TS['depth']; L = TS['L']; kh = TS['kh']; r = TS['kd']/2
    thr = M.extrude(ts_section(), L, int(round(L/0.1)), 360.0*L/P)
    tip = M.cylinder(L - 0.6, Rj + 0.05, Rj + 0.05, 64) + M.cylinder(0.6, Rj + 0.05, Rn - 0.1, 64).translate([0, 0, L - 0.6])
    thr = (thr ^ tip).translate([0, 0, kh - 0.01])
    fillet = M.cylinder(0.5, 3.3, Rn, 64).translate([0, 0, kh - 0.01])                 # stays inside the 6.8 mm slot
    knob = (M.cylinder(0.8, r - 0.8, r, 128) + M.cylinder(kh - 1.3, r, r, 128).translate([0, 0, 0.8])
            + M.cylinder(0.5, r, r - 0.5, 128).translate([0, 0, kh - 0.5]))
    n = TS['flutes']
    fl = [M.cylinder(kh + 0.4, 0.75, 0.75, 16).translate([(r + 0.25)*math.cos(2*math.pi*i/n), (r + 0.25)*math.sin(2*math.pi*i/n), -0.2]) for i in range(n)]
    return knob - M.batch_boolean(fl, m3.OpType.Add) + fillet + thr
def screw_placed():
    """Review only: knob against the floor's underside, thread up through the slot into the camera (frame-local)."""
    G = pod_frame(); R = np.array([[1, 0, 0, G['uc'] + FC['screw'][0]], [0, 0, 1, G['v0'] - TS['kh']], [0, -1, 0, G['wcam'] - FC['screw'][1]]], dtype=float)
    return thumbscrew().transform(R)
def pod_fit_test():
    """Front 11.5 mm of the pod: lens hole, light hole, lip and the start of the camera bay. About 20 minutes."""
    G = pod_frame(); return pod() ^ lbox(-60, 60, G['v0'] - 30, G['v1'] + 5, G['wf'] - 11.5, G['wf'] + 1)
def face_down(man):                                  # print orientation: 180 degrees about v, front face on the bed
    m = man.transform(np.array([[-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, -1, 0]], dtype=float)); b = m.bounding_box()
    return m.translate([-b[0], -b[1], -b[2]])
def overhang_mm2(t, z_min=0.3, cosmax=-0.72):       # 45 degree chamfers print fine, so they are not counted         # downward-facing area above the bed (needs support beyond ~45 degrees)
    n = t.face_normals; zc = t.triangles_center[:, 2]; sel = (n[:, 2] < cosmax) & (zc > z_min)
    return round(float(t.area_faces[sel].sum()), 1)
def export_pod(out='/home/claude/robot/fab/pod-held'):
    """Camera pod (face down), the 20-minute fit test (face down) and the thumbscrew. Held until Jason signs off."""
    os.makedirs(out, exist_ok=True); res = {}
    for name, man in (('robot-camera-pod', face_down(pod())), ('pod-fit-test', face_down(pod_fit_test())), ('pod-thumbscrew', thumbscrew())):
        t = tm(man, world=False); assert t.is_watertight, name; t.export(f'{out}/{name}.stl')
        res[name] = dict(mm=t.extents.round(1).tolist(), g=round(t.volume*1.24e-3, 1), overhang_mm2=overhang_mm2(t))
    return res
# ---------------- top hat (Jason, 5 Dec): magnetic, sits on the pod ----------------
HAT = dict(brim=(58.0, 50.0), brim_t=2.4, crown_r=(16.0, 17.6), h=38.0, band_h=7.0, band_out=0.8, mag_d=8.3, mag_t=3.2)
# magnets: Jason's 8 x 3 mm cartridge magnets. One sits in the pod top (2.6 mm deep, so it stands 0.6 mm proud and
# locates the hat); the other sits in the hat, with room under it for the pod magnet's proud 0.6 mm.
HAT_OVER = 9.0                                  # brim sticks out this far past the pod's face, like a hat brim over a forehead
def hat_center():
    G = pod_frame(); return (0.0, G['v1'], G['wf'] + HAT_OVER - HAT['brim'][1]/2)
def lbox_cyl_v(u, v0, v1, w, r):               # frame-local cylinder along v
    return M.cylinder(v1 - v0, r, r, 40).rotate([90, 0, 0]).translate([u, v1, w])     # rotate +Z onto -v, then top at v1
def tophat(local=True):
    """Built along +Z (print orientation, brim on the bed). With local=True it is placed on the pod (frame-local)."""
    H_ = HAT; bx, by = H_['brim']
    brim = M.extrude(CS.circle(1.0, 96).scale([bx/2, by/2]), H_['brim_t'] - 0.8)
    brim = brim + M.extrude(CS.circle(1.0, 96).scale([bx/2 - 0.8, by/2 - 0.8]), 0.8).translate([0, 0, H_['brim_t'] - 0.8])   # softened top edge
    crown = M.cylinder(H_['h'] - H_['brim_t'] + 0.01, H_['crown_r'][0], H_['crown_r'][1], 96).translate([0, 0, H_['brim_t'] - 0.01])
    rb = H_['crown_r'][0] + H_['band_out']
    band = M.cylinder(H_['band_h'], rb, rb + 0.15, 96).translate([0, 0, H_['brim_t'] - 0.01])
    hat = brim + crown + band
    hat = hat - M.cylinder(H_['mag_t'] + 0.6 + 0.01, H_['mag_d']/2, H_['mag_d']/2, 40).translate([0, 0, -0.01])         # magnet pocket underneath
    if not local: return hat
    c_ = hat_center()                                                       # Z (hat up) -> +v, X -> u, Y -> -w
    R = np.array([[1, 0, 0, c_[0]], [0, 0, 1, c_[1]], [0, -1, 0, c_[2]]], dtype=float)
    return hat.transform(R)

def facecam_in_pod():
    G = pod_frame(); cy = G['lens_v']
    body = M.extrude(rrect(FC['w'], FC['h'], FC['r']), FC['d']).translate([G['uc'], G['vb'] + FC['h']/2, G['wcam'] - FC['d']])
    ring = M.cylinder(2.0, FC['ring_d']/2 - 0.4, FC['ring_d']/2 - 0.4, 64).translate([0, cy, G['wcam'] - 0.01])
    glass = M.cylinder(0.6, FC['glass_d']/2, FC['glass_d']/2, 64).translate([0, cy, G['wcam'] + 1.99])
    led = M.cylinder(0.4, 1.2, 1.2, 16).translate([G['uc'] + FC['led'][0], cy + FC['led'][1], G['wcam'] - 0.01])
    return dict(body=body, ring=ring, glass=glass, led=led)
def pod_layers(P0):
    """Review only: the same pod sliced into 2.54 mm wood layers, alternating tones."""
    G = pod_frame(); odd, even = [], []; k = 0; w = G['wf']
    while w > G['wback'] + 0.01:
        slab = P0 ^ lbox(-80, 80, 100, 220, w - T + 0.02, w); (odd if k % 2 else even).append(slab); w -= T; k += 1
    return M.batch_boolean(even, m3.OpType.Add), M.batch_boolean(odd, m3.OpType.Add), k

def pi_board():                          # review only: board, header, camera socket, USB ports, SD card
    C = CLIP; wp2 = -(FT + C['cl']) - C['pad'] - C['plate']; wb1 = wp2 - C['so']; wb0 = wb1 - PI['t']
    vb0 = C['pi_top'] - PI['L']; parts = {}
    parts['board'] = lbox(-PI['W']/2, PI['W']/2, vb0, C['pi_top'], wb0, wb1)
    parts['hdr'] = lbox(PI['W']/2 - 5.1, PI['W']/2 - 0.1, vb0 + 7.1, vb0 + 7.1 + 50.8, wb0 - 8.5, wb0)   # 2x20 header
    parts['csi'] = lbox(-8.5, 8.5, C['pi_top'] - 3.0, C['pi_top'], wb0 - PI['csi_h'], wb0)
    usb = [lbox(-PI['W']/2 - 1.0, -PI['W']/2 + 4.6, vb0 + x - 4.0, vb0 + x + 4.0, wb0 - 2.8, wb0) for x in (PI['usb_x'], PI['pwr_x'])]
    usb.append(lbox(-PI['W']/2 - 0.5, -PI['W']/2 + 7.0, vb0 + PI['hdmi_x'] - 5.6, vb0 + PI['hdmi_x'] + 5.6, wb0 - 3.3, wb0))
    parts['ports'] = M.batch_boolean(usb, m3.OpType.Add)
    parts['sd'] = lbox(-6.0, 6.0, vb0 - 2.0, vb0 + 11.0, wb0 - 1.4, wb0)
    return parts

def camera_head():                       # review only: the camera end of the flex sitting in the pod
    C = CLIP; wf0 = C['cl']; v1 = C['pocket'][1] + 0.5
    head = lbox(-CAM['w']/2, CAM['w']/2, v1, v1 + CAM['head'], wf0 + 0.05, wf0 + 0.35)
    holder = lbox(-CAM['lens']/2, CAM['lens']/2, C['lens_v'] - CAM['lens']/2, C['lens_v'] + CAM['lens']/2, wf0 + 0.35, wf0 + CAM['thick'] - 0.6)
    glass = M.cylinder(0.8, 1.6, 1.6, 24).translate([0, C['lens_v'], wf0 + CAM['thick'] - 0.6])
    return head + holder, glass

def flex_path():
    """Centre line of the flex, frame-local (u,v,w), from the Pi's camera socket to the top of the camera head."""
    C = CLIP; wp0 = -(FT + C['cl']); wp2 = wp0 - C['pad'] - C['plate']; wc = wp2 - C['so'] - PI['t'] - PI['csi_h']/2
    vt = FH + C['cl'] + 0.4; vh = C['pocket'][1] + 0.5 + CAM['head']
    pts = [(0, C['pi_top'], wc), (0, 138.6, wc), (0, 139.6, wc + 1.0), (0, 139.6, wp0 - 0.4), (0, vt - 0.6, wp0 + 0.1),
           (0, vt, wp0 + 1.2), (0, vt, -0.6), (0, vt - 0.6, C['cl'] + 0.6), (0, vh, C['cl'] + 0.25)]
    L = sum(math.dist(pts[i], pts[i+1]) for i in range(len(pts)-1))
    return pts, L

def cable_paths():
    """Illustrative cable runs, world coords: Pi USB, screen HDMI and screen USB down the back, the stand and the collar."""
    def w(u, v, ww): return L2W(u, v, ww).round(2).tolist()
    bz = -BORE['z']; yb = DECK_TOP - 30
    down = lambda x: [[x, Y_O - 6, BORE['z'] + 2], [x, COLLAR_TOP, BORE['z']], [x, Y0 + 6*T, BORE['z'] - 2],
                      [x, Y0 + 6*T, -h.R - 4], [x, Y0 + 2*T, -h.R - 9], [x*1.4, 20, -h.R - 8]]
    C = CLIP; wp2 = -(FT + C['cl']) - C['pad'] - C['plate']; wb0 = wp2 - C['so'] - PI['t']; vb0 = C['pi_top'] - PI['L']
    pi = [w(-PI['W']/2 - 6, vb0 + PI['usb_x'], wb0 - 1.4), w(-PI['W']/2 - 14, vb0 + PI['usb_x'] - 8, wb0 + 2),
          w(-12, 70, -FT - 3.5), w(-5, GRV['d'] + 4, -FT - 3.0)] + down(-5)
    hdmi = [w(FW/2 + 2, 70.5 + 44.5, -9.0), w(FW/2 + 9, 70.5 + 40, -12.0), w(FW/2 - 6, 70.5 + 18, -FT - 4.0),
            w(30, 30, -FT - 3.6), w(4, GRV['d'] + 4, -FT - 3.0)] + down(4)
    usb = [w(FW/2 + 2, 70.5 + 11, -9.0), w(FW/2 + 7, 70.5 + 6, -12.0), w(FW/2 - 10, 70.5 - 12, -FT - 3.8),
           w(22, 26, -FT - 3.4), w(0, GRV['d'] + 4, -FT - 3.0)] + down(0)
    G = pod_frame()
    fc = [w(G['uc'], G['lens_v'], G['wback'] - 1), w(G['uc'] - 2, G['lens_v'] - 8, G['wback'] - 9), w(6, FH - 6, -FT - 24), w(-8, FH - 40, -FT - 7),
          w(-10, 70, -FT - 3.6), w(-5, GRV['d'] + 4, -FT - 3.0)] + down(-5)
    return dict(pi=pi, hdmi=hdmi, usb=usb, fc=fc)

# ---------------- checks ----------------
def checks(S, K):
    out = {}
    assert S.status() == m3.Error.NoError and K.status() == m3.Error.NoError
    out['stand_genus'] = S.genus(); out['clip_genus'] = K.genus()
    # 1. foot fits ring 11's opening
    ring_open = h.FOOT_R + h.LOC_CLR
    out['foot_clearance_mm'] = round(ring_open - FOOT['r'], 2); assert out['foot_clearance_mm'] >= 0.5
    # 2. cable hole sits inside the collar's cable drop
    assert math.hypot(0, BORE['z'] - h.HOLE['z']) + BORE['r'] <= h.HOLE['r'] + 1e-6, 'bore pokes outside the collar cable drop'
    # 3. plastic between groove and cable hole, everywhere up the groove
    worst = 1e9
    for v in np.linspace(0, GRV['d'], 21):
        zf = Z_O - v*s - (FT + GRV['cb'])*c                                # groove back face, world z
        worst = min(worst, zf - (BORE['z'] + BORE['r']))
    out['groove_to_bore_wall_mm'] = round(worst, 2); assert worst >= WALL - 1e-6
    # 4. groove front wall exists across the middle of the screen
    zf_top = Z_O - GRV['d']*s + GRV['cf']*c
    out['front_wall_span_mm'] = round(2*math.sqrt(NECK_R**2 - zf_top**2), 1)
    out['front_wall_thick_mm'] = round(NECK_R - zf_top, 1)
    # 5. neck heights
    yplane = lambda z: Y_O + (GRV['d'] + (z - Z_O)*s)/c
    out['neck_front_mm'] = round(yplane(NECK_R) - COLLAR_TOP, 1); out['neck_back_mm'] = round(yplane(-NECK_R) - COLLAR_TOP, 1)
    # 6. screen: visible border above the neck, height, cartridge clearance
    out['border_above_neck_mm'] = round((FH - f.F['win'][1])/2 - GRV['d'], 1)
    top = L2W(0, FH + CLIP['cl'] + CLIP['top'], -FT/2); out['total_height_mm'] = round(top[1], 1); out['total_height_in'] = round(top[1]/25.4, 2)
    bot = L2W(0, 0, 0); out['screen_bottom_above_cartridge_mm'] = round(bot[1] - (h.SLOT_FLOOR + h.CART[2]), 1)
    # 7. pod stays inside the top border (does not cover the picture)
    out['pod_gap_to_picture_mm'] = round(CLIP['pod_bot'] - (FH/2 + f.F['win'][1]/2), 1); assert out['pod_gap_to_picture_mm'] >= 3
    # 8. flex length
    pts, L = flex_path(); need = L + CAM['head'] + CAM['conn']
    out['flex_needed_mm'] = round(need, 1); out['flex_spare_mm'] = round(CAM['flex'] - need, 1); assert need <= CAM['flex'] - 2
    # 9. Pi stays clear of the frame back and the display board recess
    out['pi_gap_to_frame_back_mm'] = round(CLIP['pad'] + CLIP['plate'] + CLIP['so'] + CLIP['cl'], 1)
    # 10. tipping (Yoga 0.6 kg per Lenovo; others estimated)
    out.update(stability(S, 'pi'))
    fcs = stability(S, 'fc'); G = pod_frame()
    out['fc'] = dict(tip_push_N=fcs['tip_push_N'], tilt_deg=fcs['tilt_deg'], mass_kg=fcs['mass_kg'], pod_g=POD_G,
                     total_height_mm=round(L2W(0, G['v1'], G['wf'])[1], 1), pod_mm=[round(2*G['half']), round(G['v1'] - G['v0']), round(G['wf'] - G['wback'])],
                     pod_layers=POD_LAYERS)
    out['stand_g'] = round(S.volume()*1.24e-3*0.45); out['clip_g'] = round(K.volume()*1.24e-3)
    return out

def stability(S, cam):
    """Yoga 0.6 kg (Lenovo spec), collar, stand, screen case, and the camera on top. Tip edge 55 mm behind centre."""
    out = {}
    if cam == 'pi': top = (0.025, *L2W(0, FH - 30, -FT - 12)[1:])
    else:
        G = pod_frame(); top = (0.096 + POD_G/1000, *L2W(0, G['lens_v'], (G['wcam'] + G['wback'])/2)[1:])
    parts = [(0.60, 24.3, 0.0), (0.126, (Y0 + COLLAR_TOP)/2, 0.0), (S.volume()*1.24e-6*0.45, 92.0, 0.0),
             (0.32, *L2W(0, FH/2, -FT/2)[1:]), top]
    m = sum(p[0] for p in parts); yc = sum(p[0]*p[1] for p in parts)/m; zc = sum(p[0]*p[2] for p in parts)/m
    edge = -55.0; restore = m*9.81*(zc - edge)/1000
    def push(v):
        P = L2W(0, v, 0); arm = c*P[1] - s*(P[2] - edge)
        return restore/(arm/1000)
    out['mass_kg'] = round(m, 2); out['com'] = (round(yc, 1), round(zc, 1))
    out['tip_push_N'] = dict(top=round(push(FH), 1), middle=round(push(FH/2), 1), picture_bottom=round(push(FH/2 - 44), 1))
    out['tilt_deg'] = round(math.degrees(math.atan2(zc - edge, yc)), 1)
    return out

def tm(man, world=True):
    me = man.to_mesh(); V = np.array(me.vert_properties)[:, :3]; F = np.array(me.tri_verts)
    return trimesh.Trimesh(P2W(V) if world else V, F, process=False)

def cs_from(g):
    from shapely.geometry.polygon import orient
    polys = list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]; cont = []
    for p in polys:
        p = orient(p, 1.0); cont.append(np.array(p.exterior.coords)[:-1]); cont += [np.array(r.coords)[:-1] for r in p.interiors]
    return CS(cont)
def frame_layers():
    """The screen case as built: lip, two glass layers, board layer with the port bay, keeper with the port bay."""
    bay = sbox(f.pw - 1, -14.0, 200, 58.0)
    L4b = f.L4 - bay; K2 = f.outer - f.keep_open - bay - f.clr
    out = []
    for g, k in ((f.L1, 0), (f.L23, 1), (f.L23, 2), (L4b, 3), (K2, 4)):
        out.append(M.extrude(cs_from(g), T - 0.02).translate([0, FH/2, -T*(k+1) + 0.01]))
    fr = M.batch_boolean(out, m3.OpType.Add); assert fr.volume() > 1000; return fr

def payload():
    """Review model. Frame-local parts (screen case, clip, Pi, camera) are packed in (u,v,w) and placed in the page with
    rotation.x = -lean at (0, Y_O, Z_O). The stand and the cable runs change with the lean, so there is one per lean."""
    D = {}
    D['yoga'] = h.pack(h.ext(h.disc(h.YOGA['R']), 0.6, h.YOGA['H'] - 0.6))
    for i, (n, g) in enumerate(h.STACK): D[f'c{i+1}'] = h.pack(h.ext(g, Y0 + T*i, T - 0.12))
    D['cart'] = h.pack(h.ext(sbox(-h.CART[0]/2, h.ZB + 0.3, h.CART[0]/2, h.ZB + 0.3 + h.CART[1]), h.SLOT_FLOOR, h.CART[2]))
    D['nfc'] = h.pack(h.ext(sbox(-h.NFC['w']/2, h.NFC['z0'] + 0.4, h.NFC['w']/2, h.NFC['z0'] + 0.4 + h.NFC['l']), Y0 + 0.3, 1.6))
    K = clip(); D['clip'] = h.pack(tm(K, world=False))
    D['frame'] = h.pack(tm(frame_layers(), world=False))
    disp = lbox(-82.0, 82.0, FH/2 - 54.0, FH/2 + 54.0, -10.0, -2.6)
    heads = [M.cylinder(2.4, 3.0, 3.0, 24).translate([x, y + FH/2, -FT - 2.4]) for x, y in f.F['screws']]
    D['disp'] = h.pack(tm(disp, world=False)); D['screws'] = h.pack(tm(M.batch_boolean(heads, m3.OpType.Add), world=False))
    for k, v in pi_board().items(): D['pi_' + k] = h.pack(tm(v, world=False))
    hd, gl = camera_head(); D['cam'] = h.pack(tm(hd, world=False)); D['glass'] = h.pack(tm(gl, world=False))
    global POD_G, POD_LAYERS
    P0 = pod(); POD_G = round(P0.volume()*1.24e-3*0.9)
    D['pod'] = h.pack(tm(P0, world=False)); ev, od, POD_LAYERS = pod_layers(P0)
    D['pod_wa'] = h.pack(tm(ev, world=False)); D['pod_wb'] = h.pack(tm(od, world=False))
    for k, v in facecam_in_pod().items(): D['fc_' + k] = h.pack(tm(v, world=False))
    pts, L = flex_path()
    leans = {}
    for lean in LEANS:
        setup(lean); S = stand(); info = checks(S, K)
        D[f'stand{int(lean)}'] = h.pack(tm(S))
        cam = L2W(0, CLIP['lens_v'], CLIP['cl'] + CLIP['pod_d']); Gp = pod_frame(); fcam = L2W(0, Gp['lens_v'], -18)
        leans[str(int(lean))] = dict(th=th, YO=round(Y_O, 2), ZO=Z_O, cables=cable_paths(), info=info,
                                     cam=cam.round(1).tolist(), fcam=fcam.round(1).tolist())
    setup(LEAN)
    meta = dict(leans=leans, lean=int(LEAN), FH=FH, FT=FT, n=len(h.STACK), collar_top=COLLAR_TOP, deck=DECK_TOP,
                flex=[list(map(float, p)) for p in pts], scr=[0, FH/2, 0.25], win=list(f.F['win'][:2]), neckvis=NECK_VIS)
    return D, meta

def export(out='/home/claude/robot/fab/stand1-held'):
    """Print files for the 15 degree version. Held until Jason signs off."""
    os.makedirs(out, exist_ok=True); setup(LEAN)
    s_ = tm(stand(), world=False); s_.apply_translation([0, 0, -DECK_TOP]); assert s_.is_watertight; s_.export(f'{out}/stand1-stand.stl')
    k_ = tm(clip(), world=False)                                        # clip printed upside down: top of the bridge on the bed
    k_.apply_transform(trimesh.transformations.rotation_matrix(-math.pi/2, [1, 0, 0])); k_.apply_translation(-k_.bounds[0])
    assert k_.is_watertight; k_.export(f'{out}/stand1-camera-clip.stl')
    return s_.extents.round(1).tolist(), k_.extents.round(1).tolist()

def cable_paths_back():
    """Illustrative cable runs for the behind-the-screen neck (world coords)."""
    def w(u, v, ww): return L2W(u, v, ww).round(2).tolist()
    B = BACK; ytop = Y_O + B['top_dy']; zc = Z_O - (ytop - Y_O)/c*s + (-(FT + 0.2) - B['plate_t'])*c - 6
    down = lambda x: [[x, ytop + 3, zc], [x, ytop - 8, B['bore_z'] + 6], [x, COLLAR_TOP, B['bore_z']], [x, Y0 + 6*T, B['bore_z'] - 2],
                      [x, Y0 + 6*T, -h.R - 4], [x, Y0 + 2*T, -h.R - 9], [x*1.4, 20, -h.R - 8]]
    vt = (ytop + 8 - Y_O)/c
    G = pod_frame()
    fc = [w(G['uc'], G['lens_v'], G['wback'] - 1), w(G['uc'] - 2, G['lens_v'] - 8, G['wback'] - 9), w(6, FH - 6, -FT - 24),
          w(-8, FH - 40, -FT - 7), w(-6, vt + 20, -FT - 5.5)] + down(-5)
    hdmi = [w(FW/2 + 2, 70.5 + 44.5, -9.0), w(FW/2 + 9, 70.5 + 40, -12.0), w(FW/2 - 6, 70.5 + 18, -FT - 4.0),
            w(30, vt + 22, -FT - 4.6), w(5, vt + 16, -FT - 5.5)] + down(5)
    usb = [w(FW/2 + 2, 70.5 + 11, -9.0), w(FW/2 + 7, 70.5 + 6, -12.0), w(FW/2 - 10, 70.5 - 12, -FT - 3.8),
           w(22, vt + 18, -FT - 4.4), w(0, vt + 14, -FT - 5.5)] + down(0)
    return dict(fc=fc, hdmi=hdmi, usb=usb)

def payload_back():
    D = {}
    D['yoga'] = h.pack(h.ext(h.disc(h.YOGA['R']), 0.6, h.YOGA['H'] - 0.6))
    for i, (n, g) in enumerate(h.STACK): D[f'c{i+1}'] = h.pack(h.ext(g, Y0 + T*i, T - 0.12))
    D['cart'] = h.pack(h.ext(sbox(-h.CART[0]/2, h.ZB + 0.3, h.CART[0]/2, h.ZB + 0.3 + h.CART[1]), h.SLOT_FLOOR, h.CART[2]))
    D['nfc'] = h.pack(h.ext(sbox(-h.NFC['w']/2, h.NFC['z0'] + 0.4, h.NFC['w']/2, h.NFC['z0'] + 0.4 + h.NFC['l']), Y0 + 0.3, 1.6))
    D['frame'] = h.pack(tm(frame_layers(), world=False))
    D['disp'] = h.pack(tm(lbox(-82.0, 82.0, FH/2 - 54.0, FH/2 + 54.0, -10.0, -2.6), world=False))
    heads = [M.cylinder(2.4, 3.0, 3.0, 24).translate([x, y + FH/2, -FT - (5.1 if (x, y) == (0, -62.0) else 2.4)]) for x, y in f.F['screws']]
    D['screws'] = h.pack(tm(M.batch_boolean(heads, m3.OpType.Add), world=False))
    global POD_G
    P0 = pod(); POD_G = round(P0.volume()*1.24e-3*0.9); D['pod'] = h.pack(tm(P0, world=False))
    for k, v in facecam_in_pod().items(): D['fc_' + k] = h.pack(tm(v, world=False))
    D['screw'] = h.pack(tm(screw_placed(), world=False))
    setup_back(); S = stand_back(); info = back_checks(S); info['pod_g'] = POD_G
    HT = tophat(); D['hat'] = h.pack(tm(HT, world=False)); info['hat_g'] = round(tophat(local=False).volume()*1.24e-3*0.5)
    info['hat_mm'] = [HAT['brim'][0], HAT['brim'][1], HAT['h']]
    Vh = np.array(HT.to_mesh().vert_properties)[:, :3]; info['height_with_hat_mm'] = round(float((Y_O + Vh[:, 1]*c + Vh[:, 2]*s).max()), 1)
    G = pod_frame(); info['pod_mm'] = [round(2*G['half']), round(G['v1'] - G['v0']), round(G['wf'] - G['wback'])]
    D['stand'] = h.pack(tm(S))
    meta = dict(th=th, YO=round(Y_O, 2), ZO=round(Z_O, 2), FH=FH, FT=FT, n=len(h.STACK), scr=[0, FH/2, 0.25], win=list(f.F['win'][:2]),
                cables=cable_paths_back(), info=info, vis=BACK['vis'], fcam=L2W(0, G['lens_v'], -18).round(1).tolist())
    return D, meta, S

def export_back(S, out='/home/claude/robot/fab/stand2-held'):
    """Print files for the behind-the-screen neck and the top hat. Held until Jason signs off."""
    os.makedirs(out, exist_ok=True)
    t_ = tm(S, world=False); t_.apply_translation([0, 0, -DECK_TOP]); assert t_.is_watertight; t_.export(f'{out}/stand2-neck.stl')
    h_ = tm(tophat(local=False), world=False); assert h_.is_watertight; h_.export(f'{out}/stand2-top-hat.stl')
    return t_.extents.round(1).tolist(), h_.extents.round(1).tolist()

if __name__ == '__main__' and os.environ.get('STAND') == 'back':
    D, meta, S = payload_back(); print(meta['info']); print('stl', export_back(S)); print('pod', export_pod())
    os.makedirs('/home/claude/robot/stand2', exist_ok=True)
    json.dump(dict(meta=meta, parts=D), open('/home/claude/robot/stand2/parts.json', 'w'))
    print('payload MB', round(sum(len(v) for v in D.values())/1e6, 2))
elif __name__ == '__main__':
    D, meta = payload()
    for k, v in meta['leans'].items(): print(k, 'deg', 'ZO', v['ZO'], 'YO', v['YO'], v['info'])
    print('stl extents', export())
    os.makedirs('/home/claude/robot/stand', exist_ok=True)
    json.dump(dict(meta=meta, parts=D), open('/home/claude/robot/stand/parts.json', 'w'))
    print('payload MB', round(sum(len(v) for v in D.values())/1e6, 2))
