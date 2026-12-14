"""Blend of concept renders 5 and 6 (Jason, 7 Dec 2026), at real size on the real robot. REVIEW MOCK-UP, not cut or print files.

A low shell is lowered over the Yoga: wood top, vertical wood slats with light behind them, black plinth. The cartridge stands
in a black-framed slot in the top, in front of the Yoga. The head, hat, bracket and swivel are today's parts at today's height;
only the neck's column is longer, because the top it stands on is lower. The extra length is where a motor would go.

Two shapes, same depth:  A 'pill'   as small as the Yoga allows, round ends (nearer the drum, render 6)
                         B 'square' as wide as the screen, soft corners   (nearer the console, render 5)
World: Yoga axis at the origin, y up, z to the front. Parts are built Z-up (X = x, Y = -z, Z = y); hs.tm(man, True) converts."""
import json, math, numpy as np, manifold3d as m3, trimesh
import hub_stand as hs, hub_v1 as h, swivel as sw
M = m3.Manifold; CS = m3.CrossSection
hs.setup_back()
T, YH, YR = h.T, h.YOGA['H'], h.YOGA['R']
CART = h.CART                                           # 40 x 65 x 12.7
C = dict(gap_top=3.0, top_t=2*T,                        # air over the Yoga; the top is two sheets, like rings 10 and 11 today
         feet=3.0, rail=5.0, reveal=1.5,                # feet lift the plinth so the Yoga's own light leaks out underneath
         slat_w=8.0, slat_t=T, slat_gap=3.5, inset=1.5, # slats sit 1.5 mm in from the top's edge
         well_gap=3.0, well_depth=35.0, well_cl=0.4,    # slot's back wall 3 mm in front of the Yoga; cartridge stands 30 mm proud
         liner=1.5,                                     # black frame round the slot, flush with the top
         front=11.7, bay=32.0,                          # in front of the slot: slats + reader; behind the Yoga: plugs
         zn=-40.0)                                      # neck axis, behind the Yoga's centre: 2 mm past clear_zn()
Y_TOP0 = YH + C['gap_top']; Y_TOP = Y_TOP0 + C['top_t']                    # 51.6, 56.68
WZ0 = YR + C['well_gap']; WZ1 = WZ0 + CART[2] + 2*0.3                      # slot, front to back: 68.0 .. 81.3
ZF = WZ1 + C['front']; ZB = -(YR + C['bay']); ZC = (ZF + ZB)/2; D = ZF - ZB # 93.0, -97.0, depth 190
SL0 = C['feet'] + C['rail']; SL1 = Y_TOP0 - C['reveal']                    # slats, bottom to top
CY0 = Y_TOP - C['well_depth'] + 0.3; CY1 = CY0 + CART[1]                   # cartridge, seated
VAR = dict(A=dict(name='pill', W=146.0, r=73.0, back_open=88.0),
           B=dict(name='square', W=190.0, r=36.0, back_open=104.0))

def rr(w, d, r): return hs.rrect(w, d, min(r, w/2 - 0.01, d/2 - 0.01))
def ext(cs, y0, y1): return M.extrude(cs, y1 - y0).translate([0, -ZC, y0])
def wbox(x0, x1, z0, z1, y0, y1): return M.cube([x1 - x0, z1 - z0, y1 - y0]).translate([x0, -z1, y0])
def cyl(r0, r1, y0, y1, x=0.0, z=0.0): return M.cylinder(y1 - y0, r0, r1, 128).translate([x, -z, y0])

def path(w, d, r, n_per_mm=4.0):
    """(x, z', tangent) along a rounded rectangle centred on z' = 0, starting at the front centre, anticlockwise from above."""
    r = min(r, w/2, d/2); hx, hz = w/2 - r, d/2 - r; pts = []
    def line(p, q):
        L = math.dist(p, q); k = max(1, int(L*n_per_mm))
        for i in range(k): t = i/k; pts.append((p[0] + (q[0] - p[0])*t, p[1] + (q[1] - p[1])*t, math.atan2(q[1] - p[1], q[0] - p[0])))
    def arc(cx, cz, a0):
        k = max(4, int(r*math.pi/2*n_per_mm))
        for i in range(k): a = math.radians(a0 + 90*i/k); pts.append((cx + r*math.cos(a), cz + r*math.sin(a), a + math.pi/2))
    line((0, d/2), (-hx, d/2)); arc(-hx, hz, 90); line((-w/2, hz), (-w/2, -hz)); arc(-hx, -hz, 180)
    line((-hx, -d/2), (hx, -d/2)); arc(hx, -hz, 270); line((w/2, -hz), (w/2, hz)); arc(hx, hz, 0); line((hx, d/2), (0, d/2))
    return pts

def slats(V):
    i_ = C['inset'] + C['slat_t']/2; Pp = path(V['W'] - 2*i_, D - 2*i_, V['r'] - i_)
    xs = np.array([(p[0], p[1]) for p in Pp]); seg = np.linalg.norm(np.diff(np.vstack([xs, xs[:1]]), axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)]); total = s[-1]
    n = int(round(total/(C['slat_w'] + C['slat_gap']))); n += n % 2          # even: a gap at the front centre and at the back centre
    pitch = total/n; even, odd, kept = [], [], 0
    for i in range(n):
        si = (i + 0.5)*pitch; j = min(max(int(np.searchsorted(s, si)) - 1, 0), len(Pp) - 1); x, zp, ang = Pp[j]
        if zp < -D/2 + 22 and abs(x) < V['back_open']/2: continue             # open back: the Yoga's ports and the cords
        b = trimesh.creation.box([C['slat_w'], C['slat_t'], SL1 - SL0])
        b.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 0, 1])); b.apply_translation([x, zp, (SL0 + SL1)/2])
        (even if kept % 2 == 0 else odd).append(b); kept += 1
    def world(lst):
        m = trimesh.util.concatenate(lst); v = m.vertices                    # (x, z', height) -> world (x, y, z); mirror, so flip faces
        return trimesh.Trimesh(np.stack([v[:, 0], v[:, 2], v[:, 1] + ZC], 1), m.faces[:, ::-1], process=False)
    return world(even), world(odd), kept, round(pitch - C['slat_w'], 2)

def shell(V):
    """Wood top (two sheets), plinth with feet, the wall behind the slats (lit), and the slot's black frame."""
    W, r = V['W'], V['r']; cl = C['well_cl']; ln = C['liner']
    slot = wbox(-CART[0]/2 - cl, CART[0]/2 + cl, WZ0, WZ1, Y_TOP - C['well_depth'], Y_TOP + 2)
    frame_cut = wbox(-CART[0]/2 - cl - ln, CART[0]/2 + cl + ln, WZ0 - ln, WZ1 + ln, 0, Y_TOP + 2)
    low = ext(rr(W, D, r), Y_TOP0, Y_TOP0 + T) - frame_cut - cyl(16, 16, Y_TOP0 - 1, Y_TOP + 1, 0, C['zn'] + sw.SW['bore_z'])
    up = ext(rr(W, D, r), Y_TOP0 + T, Y_TOP) - frame_cut - cyl(44.2, 44.2, Y_TOP0, Y_TOP + 1, 0, C['zn'])   # locates the turntable
    back = wbox(-V['back_open']/2, V['back_open']/2, ZB - 5, ZB + 26, -1, Y_TOP0 - 0.01)
    i1 = C['inset'] + C['slat_t']                                              # inner face of the slats
    wall = ext(rr(W - 2*i1, D - 2*i1, r - i1), SL0, Y_TOP0) - ext(rr(W - 2*i1 - 2.4, D - 2*i1 - 2.4, r - i1 - 1.2), 0, 80) - back
    ip = C['inset'] + 1.2
    rail = ext(rr(W - 2*ip, D - 2*ip, r - ip), C['feet'], SL0) - ext(rr(W - 2*ip - 16, D - 2*ip - 16, r - ip - 8), 0, 30) - back
    fx, fz = W/2 - max(r*0.3, 14) - 6, D/2 - max(r*0.3, 14) - 6
    feet = M.compose([cyl(5, 5, 0, C['feet'], sx*fx, ZC + sz*fz) for sx in (-1, 1) for sz in (-1, 1)])
    liner = wbox(-CART[0]/2 - cl - ln, CART[0]/2 + cl + ln, WZ0 - ln, WZ1 + ln, Y_TOP - C['well_depth'] - 2, Y_TOP) - slot
    return dict(top=low + up, wall=wall, rail=rail + feet, liner=liner)

def common():
    cart = wbox(-CART[0]/2, CART[0]/2, WZ0 + 0.3, WZ0 + 0.3 + CART[2], CY0, CY1)
    label = wbox(-16, 16, WZ0 + 0.3 + CART[2], WZ0 + 0.6 + CART[2], Y_TOP + 5.0, CY1 - 4.0)
    reader = wbox(-21.35, 21.35, WZ1 + C['liner'] + 0.6, WZ1 + C['liner'] + 2.2, Y_TOP0 - 2 - 40.4, Y_TOP0 - 2)      # PN532 board, antenna facing the slot
    return dict(cart=cart, label=label, reader=reader)

def tall_neck():
    """Today's swivel parts, standing on the new top. Only the column is longer; the head does not move."""
    d0, c0 = hs.DECK_TOP, hs.COLLAR_TOP
    try:
        hs.DECK_TOP, hs.COLLAR_TOP = Y_TOP0 + T, Y_TOP
        N = sw.neck(); Bs = sw.base(); Rg, _ = sw.ring(); Hh = sw.H()
    finally:
        hs.DECK_TOP, hs.COLLAR_TOP = d0, c0
    return N, Bs, Rg, Hh

def head_solid():
    """What turns, as one solid in the print frame, axis at the origin: screen case, new face board, bracket, neck."""
    face = M.extrude(hs.rrect(198.0, hs.FH, 16.0), T).translate([0, hs.FH/2, 0.0])
    return hs.P(hs.frame_layers() + face + sw.bracket())

def sweep(N, zn):
    """Turn the head through +-90 and look for anything inside the space the cartridge needs, seated and while it is pulled out
    (straight up until it leaves the slot). Returns the worst overlap, and how much room there is over the seated cartridge."""
    head = head_solid() + N
    lift = wbox(-CART[0]/2, CART[0]/2, WZ0 + 0.3 - zn, WZ0 + 0.3 + CART[2] - zn, CY0, CY1 + C['well_depth'] + 1)
    worst = max((head.rotate([0, 0, a]) ^ lift).volume() for a in np.arange(-90, 90.01, 1.0))
    hb = head_solid().bounding_box()
    return round(worst, 2), round(hb[2] - CY1, 1)

def clear_zn():
    """The furthest-forward neck position at which the cartridge can be pulled out with the head turned anywhere."""
    N = tall_neck()[0]
    for zn in np.arange(-20.0, -60.01, -1.0):
        if sweep(N, zn)[0] < 0.01: return float(zn)
    return None

def build():
    N, Bs, Rg, Hh = tall_neck(); P = {}; meta = {}
    mv = lambda man: man.translate([0, -C['zn'], 0])
    for k, man in dict(neck=mv(N), tbase=mv(Bs), tring=mv(Rg), **common()).items():
        assert man.status() == m3.Error.NoError and man.volume() > 0, k
        P[k] = h.pack(hs.tm(man, True))
    yoga = h.ext(h.disc(YR), 0.6, YH - 0.6) if hasattr(h, 'ext') else None
    for key, V in VAR.items():
        S = shell(V)
        for k, man in S.items():
            assert man.status() == m3.Error.NoError and man.volume() > 0, (key, k)
            P[f'{key}_{k}'] = h.pack(hs.tm(man, True))
        ev, od, n, gap = slats(V); P[f'{key}_slatA'] = h.pack(ev); P[f'{key}_slatB'] = h.pack(od)
        i1 = C['inset'] + C['slat_t'] + 1.2                                            # inner face of the lit wall
        inner = ext(rr(V['W'] - 2*i1, D - 2*i1, V['r'] - i1), 0, YH + 1)
        yg = cyl(YR, YR, 0.0, YH)
        side = min(V['W']/2 - i1 - YR, 99)
        area = rr(V['W'], D, V['r']).area()
        meta[key] = dict(name=V['name'], W=V['W'], D=D, r=V['r'], H=round(Y_TOP, 2), slats=n, gap=gap,
                         yoga_outside_mm3=round((yg - inner).volume(), 2), side_room=round(side, 1),
                         area_x=round(area/(math.pi*YR*YR), 2), back_open=V['back_open'],
                         inches=dict(W=round(V['W']/25.4, 1), D=round(D/25.4, 1), H=round(Y_TOP/25.4, 1)))
    worst, over = sweep(N, C['zn'])
    hb = (head_solid() + N).bounding_box()
    meta.update(zn=C['zn'], zf=ZF, zb=ZB, zc=ZC, y_top=round(Y_TOP, 2), y_top0=Y_TOP0, proud=round(CY1 - Y_TOP, 1), cart_top=round(CY1, 2),
                well=[WZ0, round(WZ1, 2)], neck_len=round(Hh['top'] - Y_TOP, 1), neck_len_now=round(sw.H()['top'] - hs.COLLAR_TOP, 1),
                neck_top=round(Hh['top'], 1), sweep_overlap_mm3=worst, chin_over_cart=over, clear_zn=clear_zn(),
                head_back_z=round(-hb[4] + C['zn'], 1), head_front_z=round(-hb[1] + C['zn'], 1),
                ring_back_z=C['zn'] - sw.SW['ret_r'][1], base_now=round(hs.COLLAR_TOP, 2), sl=[SL0, SL1],
                reader_gap_to_slats=round(ZF - C['inset'] - C['slat_t'] - (WZ1 + C['liner'] + 2.2), 1))
    return dict(parts=P, meta=meta)

if __name__ == '__main__':
    d = build(); json.dump(d, open('/home/claude/robot/stand2/blend/blend.json', 'w'))
    for k, v in d['meta'].items(): print(k, v)
    print('parts', sorted(d['parts']), 'MB', round(sum(len(v) for v in d['parts'].values())/1e6, 2))
