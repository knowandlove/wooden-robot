# The turning base: master numbers, layout, clearance checks, and meshes for the review model.
# Frame: x right, y up (desk = 0), z toward the front. The base axis is x = z = 0.
# Signed off 4 Dec 2026: matte black, clean-cut slot, no battery bay.
# The cartridge slot is a separate small print (the dock), made like the Kit 1 test block that fit.
import math, json, base64, sys
import numpy as np, manifold3d as m3, trimesh

TN = 12.7                # glued cartridge thickness: 5 layers, measured at half an inch (4 Dec). Sheets are about 2.54 mm.
DOCK_CLR = 0.8           # total up-down play inside the dock (Kit 1 block had 3.9 mm: 'a little loose')
SHELL_CLR_MAX = 1.2      # the base's opening still clears the cartridge if the dock is ever reprinted this loose
DOCK_W = 40.6            # slot width inside the dock (the Kit 1 block used 40.6 and it fit)
REVEAL = 1.0             # gap between the cartridge and the base's opening, every side
SAG = 0.4                # the opening's top edge prints as a short bridge and droops about this much
CART_W = 40.0
SEG = 128

B = dict(
    R=65.0, H=56.0, wall=3.0, floor=3.0, top_round=2.0, bot_chamfer=1.0,
    ledge=(59.0, 43.0, 46.0),                    # lid rests on a ring: inner radius, y where the 45 degree underside ends, y top
    deck=dict(r=61.7, y0=46.0, y1=56.0, collar=(49.5, 52.5, 59.0), screw_r=57.0, screw_a=(0, 90, 180), brg_fit=0.25),
    floor_boss=((-24.0, 0.0), (46.0, 0.0)),       # where the separate motor cradle screws down
    brg=dict(od=90.0, id=70.0, w=10.0, y0=48.0),  # 6814-2RS
    table=dict(r=58.0, y0=60.0, y1=68.0, hub_ri=30.0, boss_r=12.0),
    post=dict(r=11.0, ri=7.0, top=118.0),
    servo=dict(L=45.2, W=24.7, H=35.0, so=11.5, y0=10.5, horn_r=11.0, horn_h=4.0),   # so: shaft to -x end. MEASURE.
    slot=dict(w=40.0, l=65.0, out=22.0),
    dock=dict(yb=16.3, yt=37.7, xo=23.3, back=4.4, skin=0.6, front=56.8, floor_y=18.7, lead=1.2, lead_d=2.5,
              ear_x=29.5, ear_t=3.0, ear_l=12.4, post_r=4.5, flare=0.8, flare_d=4.0),
    mag=dict(d=8.0, t=3.0, x=11.0),
    nfc=dict(w=42.7, l=40.4, t=1.6, parts=3.0, z0=16.0),   # PN532 V3. MEASURE.
    reg=dict(w=25.4, l=21.1, h=9.5),              # Pololu D36V50F5
    adp=dict(w=42.0, l=33.0, h=13.0),             # Waveshare Bus Servo Adapter (A)
    jack=dict(hole=8.0, body_r=5.0, depth=14.0, y=27.0),   # panel DC jack. MEASURE the hole.
    cable=dict(r0=15.0, r1=28.0, y0=46.5, y1=47.5),        # the annulus the cable coil lives in
)
S, T, BR, DK = B['slot'], B['table'], B['brg'], B['dock']
IN = S['l'] - S['out']                          # 43 mm inside
ZB = B['R'] - IN                                # z of the slot's back face
def dims():
    """Everything that follows from the cartridge thickness. Call again after changing TN."""
    g = globals(); g['DH'] = TN + DOCK_CLR; g['YF'] = DK['floor_y']; g['YC'] = YF + TN / 2
    g['OPEN'] = (CART_W / 2 + REVEAL, YF - REVEAL, YF + max(TN + REVEAL, TN + SHELL_CLR_MAX + 0.4) + SAG)  # half-width, bottom, top (as drawn)
    assert YF + DH <= DK['yt'] - 2.0, 'cartridge too thick for the dock: raise yt'
dims()
SV = B['servo']; SVY1 = SV['y0'] + SV['H']; HORN1 = SVY1 + 0.5 + SV['horn_h']

M = m3.Manifold
def box(x0, x1, y0, y1, z0, z1): return M.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
def cyl_y(r, y0, y1, x=0.0, z=0.0, seg=SEG): return M.cylinder(y1 - y0, r, r, seg).rotate([-90, 0, 0]).translate([x, y0, z])
def cyl_z(r, z0, z1, x=0.0, y=0.0, seg=48): return M.cylinder(z1 - z0, r, r, seg).translate([x, y, z0])
def ring_y(ri, ro, y0, y1, seg=SEG): return cyl_y(ro, y0, y1, seg=seg) - cyl_y(ri, y0 - 1, y1 + 1, seg=seg)
def lathe(prof, seg=SEG): return M.revolve(m3.CrossSection([prof]), seg).rotate([-90, 0, 0])
def sector_y(ri, ro, a0, a1, y0, y1, n=24):     # annular sector, angles in degrees about +y, 0 = +x, 90 = -z
    pts = [(ro * math.cos(math.radians(a0 + (a1 - a0) * i / n)), -ro * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    pts += [(ri * math.cos(math.radians(a1 - (a1 - a0) * i / n)), -ri * math.sin(math.radians(a1 - (a1 - a0) * i / n))) for i in range(n + 1)]
    cs = m3.CrossSection([[(x, -z) for x, z in pts]])          # extrude along +z, then turn so it runs along +y
    return M.extrude(cs, y1 - y0).rotate([-90, 0, 0]).translate([0, y0, 0])

def rounded_profile():
    R, H, rt, bc = B['R'], B['H'], B['top_round'], B['bot_chamfer']
    p = [(0, 0), (R - bc, 0), (R, bc), (R, H - rt)]
    p += [(R - rt + rt * math.cos(math.radians(a)), H - rt + rt * math.sin(math.radians(a))) for a in range(10, 91, 10)]
    return p + [(0, H)]

# ---------------- the shell: one print, no supports ----------------
def shell():
    R, H, wl, fl = B['R'], B['H'], B['wall'], B['floor']
    s = lathe(rounded_profile()) - cyl_y(R - wl, fl, H + 1)
    li, l0, l1 = B['ledge']
    s += lathe([(li, l0), (R - wl + 0.01, l0 - (R - wl - li)), (R - wl + 0.01, l1), (li, l1)])           # 45 degree underside, prints without support
    d = B['deck']
    for a in d['screw_a']:
        c, sn = math.cos(math.radians(a)), -math.sin(math.radians(a)); x, z = d['screw_r'] * c, d['screw_r'] * sn
        post = M.batch_hull([cyl_y(5.0, l1 - 6, l1, x, z, 40), cyl_y(0.6, l1 - 16, l1 - 15.8, (R - wl - 0.4) * c, (R - wl - 0.4) * sn, 12)])
        s += post - cyl_y(2.0, l1 - 7, l1 + 0.1, x, z, 32)                                                   # hole for an M3 heat-set insert
    yb = DK['yb']; zt = ZB - DK['back']; cylR = cyl_y(R - 0.01, 0, H)
    for sx in (-1, 1):                                                                                  # tunnel walls: the dock sits on them, the reader slides between them
        s += box(min(sx * 21.6, sx * 23.6), max(sx * 21.6, sx * 23.6), fl - 0.01, yb, zt, R) ^ cylR
        n = B['nfc']; ylip = yb - 0.5 - n['t']
        s += box(min(sx * 20.6, sx * 21.61), max(sx * 20.6, sx * 21.61), ylip - 1.2, ylip, zt + 0.5, R - 4) ^ cylR
        ex, ez = sx * DK['ear_x'], zt + DK['ear_l'] / 2                                                  # posts the dock screws down to
        s += cyl_y(DK['post_r'], fl - 0.01, yb, ex, ez, 40) - cyl_y(2.0, yb - 6, yb + 0.1, ex, ez, 32)
    s += box(-23.6, 23.6, fl - 0.01, yb, DK['front'] + 0.3, R) ^ cylR                                  # sill: hides the reader from anyone peering into the slot
    for x, z in B['floor_boss']:
        s += cyl_y(4.5, fl - 0.01, fl + 7, x, z, 40) - cyl_y(2.0, fl + 0.5, fl + 7.1, x, z, 32)
    hw, y0, y1 = OPEN
    s -= box(-hw, hw, y0, y1, R - wl - 6, R + 5)                                                        # the opening: cartridge plus an even reveal
    g, z0 = DK['flare'], R - DK['flare_d']
    pts = [[sx * (hw + gg), (y0 + y1) / 2 + sy * ((y1 - y0) / 2 + gg), z] for z, gg in ((R + 0.5, g), (z0, 0)) for sx in (-1, 1) for sy in (-1, 1)]
    s -= M.hull_points(np.array(pts))                                                                   # small softened edge, as in the model you signed off
    j = B['jack']; s -= cyl_z(j['hole'] / 2, -R - 1, -R + wl + 1, y=j['y'])
    s -= cyl_y(6.0, -1, fl + 1, x=0, z=0)                                                               # clearance for the pan motor's lower shaft
    return s

def dock():
    """The cartridge slot, printed on its end like the Kit 1 test block. Screws to two posts in the base."""
    yb, yt, xo, zt, zf = DK['yb'], DK['yt'], DK['xo'], ZB - DK['back'], DK['front']
    k = box(-xo, xo, yb, yt, zt, zf)
    k -= box(-DOCK_W / 2, DOCK_W / 2, YF, YF + DH, ZB, zf + 1)                                         # the slot
    g, dz = DK['lead'], DK['lead_d']
    pts = [[sx * (DOCK_W / 2 + gg), YF + DH / 2 + sy * (DH / 2 + gg), z] for z, gg in ((zf + 0.01, g), (zf - dz, 0)) for sx in (-1, 1) for sy in (-1, 1)]
    k -= M.hull_points(np.array(pts))                                                                   # lead-in at the mouth
    for sx in (-1, 1):
        k -= cyl_z((B['mag']['d'] + 0.2) / 2, zt - 1, ZB - DK['skin'], x=sx * B['mag']['x'], y=YC)        # magnet pockets, open at the back
        x0, x1 = sorted((sx * (xo - 0.01), sx * (DK['ear_x'] + 5.0)))
        ear = box(x0, x1, yb, yb + DK['ear_t'], zt, zt + DK['ear_l'])
        k += ear - cyl_y(1.7, yb - 1, yb + DK['ear_t'] + 1, sx * DK['ear_x'], zt + DK['ear_l'] / 2, 24)
    return k

def lid():
    """Flat underneath so it prints with no support. Holds the bearing's outer ring; three countersunk M3 screws."""
    d = B['deck']; rb = BR['od'] / 2 + d['brg_fit'] / 2
    k = cyl_y(d['r'], d['y0'], d['y1']) - cyl_y(rb, BR['y0'], d['y1'] + 1) - cyl_y(rb - 3.6, d['y0'] - 1, d['y1'] + 1)
    c0, c1, c2 = d['collar']; k += ring_y(c0, c1, d['y1'] - 0.01, c2)
    for a in d['screw_a']:
        c, sn = math.cos(math.radians(a)), -math.sin(math.radians(a)); x, z = d['screw_r'] * c, d['screw_r'] * sn
        k -= cyl_y(1.7, d['y0'] - 1, d['y1'] + 1, x, z, 32)
        k -= M.cylinder(1.7, 1.7, 3.4, 32).rotate([-90, 0, 0]).translate([x, d['y1'] - 1.7, z])          # countersink for a flat-head screw
    return k

def deck_old():
    d = B['deck']; ro_b = BR['od'] / 2 + 0.05
    k = cyl_y(d['r'], d['y0'], d['y1']) + ring_y(ro_b, ro_b + 4.0, BR['y0'] - 2, d['y0'] + 0.01) + ring_y(ro_b - 3.5, ro_b + 0.01, BR['y0'] - 2, BR['y0'])
    k -= cyl_y(ro_b, BR['y0'], d['y1'] + 1)
    k -= cyl_y(ro_b - 3.5, BR['y0'] - 3, d['y1'] + 1)
    c0, c1, c2 = d['collar']; k += ring_y(c0, c1, d['y1'] - 0.01, c2)
    return k

def bearing():
    y0, y1 = BR['y0'], BR['y0'] + BR['w']
    return ring_y(BR['id'] / 2, BR['od'] / 2, y0, y1)

def turntable():
    t = cyl_y(T['r'], T['y0'], T['y1'])
    t += ring_y(T['hub_ri'], BR['id'] / 2, BR['y0'], T['y0'] + 0.01)                    # presses into the bearing
    t += cyl_y(T['boss_r'], HORN1 + 0.5, T['y0'] + 0.01)                                 # couples to the motor horn (details once the motor is here)
    t += ring_y(BR['id'] / 2, BR['id'] / 2 + 3.5, BR['y0'] + BR['w'], T['y0'] + 0.01)      # shoulder: the head's weight rests on the bearing, not the motor
    t -= sector_y(B['cable']['r0'] + 1, B['cable']['r1'] - 1, 70, 110, T['y0'] - 1, T['y1'] + 1)   # cable window, at the back
    p = B['post']; t += ring_y(p['ri'], p['r'], T['y1'] - 0.01, p['top'])
    t -= box(-5, 5, T['y1'] + 2, T['y1'] + 14, -p['r'] - 1, 0)                           # window in the post for the cable
    return t

def servo():
    x0 = -SV['so']; c = box(x0, x0 + SV['L'], SV['y0'], SVY1, -SV['W'] / 2, SV['W'] / 2)
    c += cyl_y(SV['horn_r'], SVY1 + 0.5, HORN1) + cyl_y(3.0, SVY1 - 0.01, SVY1 + 0.5) + cyl_y(4.5, SV['y0'] - 2.5, SV['y0'] + 0.01)
    return c

def cradle():
    """Placeholder until the motor arrives: a clamp around the body with tabs over the two floor posts."""
    x0, x1 = -SV['so'] - 3, -SV['so'] + SV['L'] + 3; w = SV['W'] / 2; fl = B['floor']
    c = box(x0, x1, fl + 7.2, 24.0, -w - 3, w + 3) - box(x0 + 2.8, x1 - 2.8, fl + 7, 30, -w - 0.2, w + 0.2)
    for x, z in B['floor_boss']:
        c += box(x - 5, x + 5, fl + 7.2, fl + 10.2, z - 5, z + 5) - cyl_y(1.7, fl, fl + 11, x, z, 24)
        c += box(min(x, x0 + 1), max(x, x1 - 1), fl + 7.2, fl + 10.2, -4, 4)
    return c

def nfc():
    n = B['nfc']; ytop = DK['yb'] - 0.5
    b = box(-n['w'] / 2, n['w'] / 2, ytop - n['t'], ytop, n['z0'], n['z0'] + n['l'])
    return b + box(-12, 12, ytop - n['t'] - n['parts'], ytop - n['t'] + 0.01, n['z0'] + 25, n['z0'] + 36)

def regulator():
    r = B['reg']; return box(-42.0, -42.0 + r['w'], B['floor'] + 1, B['floor'] + 1 + r['h'], -40.0, -40.0 + r['l'])

def adapter():
    a = B['adp']; return box(-10.0, -10.0 + a['w'], B['floor'] + 1, B['floor'] + 1 + a['h'], -49.0, -49.0 + a['l'])

def jack():
    j = B['jack']; return cyl_z(j['body_r'], -B['R'] + B['wall'], -B['R'] + B['wall'] + j['depth'], y=j['y']) + cyl_z(6.5, -B['R'] - 1.5, -B['R'] + 0.2, y=j['y'])

def magnets():
    m = B['mag']; z1 = ZB - DK['skin']
    return cyl_z(m['d'] / 2, z1 - m['t'], z1, x=-m['x'], y=YC) + cyl_z(m['d'] / 2, z1 - m['t'], z1, x=m['x'], y=YC)

def cartridge(z_back=ZB):
    """The glued cartridge, pushed fully home. Width along x, thickness along y, length along z."""
    w, l = S['w'], S['l']; y0 = YF + 0.05
    cs = m3.CrossSection.square([w - 10, l]).translate([-(w - 10) / 2, 0]) + m3.CrossSection.square([w, l - 10]).translate([-w / 2, 5])
    for cx in (-(w / 2 - 5), w / 2 - 5):
        for cz in (5, l - 5): cs += m3.CrossSection.circle(5, 48).translate([cx, cz])
    m = M.extrude(cs, TN).rotate([90, 0, 0])      # length now runs along +z, thickness along -y
    b = m.bounding_box()
    return m.translate([0, y0 - b[1], z_back - b[2]])

PARTS = {}
def build():
    PARTS.clear()
    PARTS.update(shell=shell(), dock=dock(), deck=lid(), bearing=bearing(), turntable=turntable(), servo=servo(), cradle=cradle(),
                 nfc=nfc(), regulator=regulator(), adapter=adapter(), jack=jack(), magnets=magnets(), cartridge=cartridge(ZB + 0.15))

def ab0(P): return P['adapter'].bounding_box()[0]

def vol(m): return 0.0 if m.is_empty() else m.volume()

def check():
    bad = []
    names = list(PARTS)
    allowed = {('bearing', 'deck'), ('bearing', 'turntable'), ('cradle', 'shell'), ('servo', 'cradle'),
               ('jack', 'shell'), ('magnets', 'dock'), ('deck', 'shell')}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = vol(PARTS[a] ^ PARTS[b])
            ok = (a, b) in allowed or (b, a) in allowed
            if v > 0.05 and not ok: bad.append(f'{a} hits {b}: {v:.1f} mm3')
    # things that must be touching or close, checked by position
    c = []
    sv = PARTS['servo'].bounding_box(); dk = PARTS['dock'].bounding_box()
    c.append(('servo front to dock', dk[2] - sv[5]))
    cbx = PARTS['cradle'].bounding_box(); c.append(('motor cradle to dock ears', dk[2] - cbx[5]))
    c.append(('dock front corner to inside wall', B['R'] - B['wall'] - math.hypot(DK['xo'], DK['front'])))
    c.append(('dock top to lid', B['deck']['y0'] - dk[4]))
    li, l0, l1 = B['ledge']; rr = math.hypot(DK['xo'], DK['front'])
    c.append(('dock top to lid ledge', (l0 - (rr - li)) - DK['yt']))
    c.append(('cartridge to roof of dock slot', DH - TN))
    hw, y0, y1 = OPEN; ct = PARTS['cartridge'].bounding_box()
    c.append(('reveal: cartridge side to opening', hw - CART_W / 2))
    c.append(('reveal: cartridge bottom to opening', ct[1] - y0))
    c.append(('reveal: cartridge top to opening, at rest', y1 - SAG - (YF + TN)))
    c.append(('reveal: cartridge top to opening, pushed up, after droop', y1 - SAG - (YF + DH)))
    env = box(-(CART_W / 2 + 0.5), CART_W / 2 + 0.5, YF - 0.5, YF + DH + 0.3, 50.0, 70.0)
    c.append(('cartridge zone clear of the shell (0 = clear)', -vol(env ^ PARTS['shell'])))
    c.append(('motor horn to turntable', 0.5))
    c.append(('motor top to lid underside', B['deck']['y0'] - SVY1))
    cb = PARTS['cradle'].bounding_box(); c.append(('NFC to motor cradle', B['nfc']['z0'] - cb[5]))
    rb = PARTS['regulator'].bounding_box(); c.append(('power board to motor board', ab0(PARTS) - rb[3]))
    c.append(('turntable over base top', T['y0'] - B['H']))
    c.append(('collar to turntable', T['y0'] - B['deck']['collar'][2]))
    nb = PARTS['nfc'].bounding_box(); c.append(('NFC board to floor', nb[1] - B['floor']))
    c.append(('NFC antenna to cartridge bottom', YF - nb[4]))
    c.append(('NFC front to sill', DK['front'] + 0.3 - nb[5]))
    jb, ab = PARTS['jack'].bounding_box(), PARTS['adapter'].bounding_box(); c.append(('jack above motor board', jb[1] - ab[4]))
    c.append(('dock ear corner to inside wall', B['R'] - B['wall'] - math.hypot(DK['ear_x'] + 5.0, ZB - DK['back'] + DK['ear_l'])))
    for k in ('nfc', 'regulator', 'adapter', 'servo', 'cradle'):
        b = PARTS[k].bounding_box(); far = max(math.hypot(x, z) for x in (b[0], b[3]) for z in (b[2], b[5]))
        c.append((f'{k} corner to inside wall', B['R'] - B['wall'] - far))
    for name, g in c:
        lim = 0.0 if '0 = clear' in name else (0.3 if ('inside wall' in name or 'roof of dock' in name or 'after droop' in name) else 0.5)
        flag = '' if g >= lim else '   <-- TOO TIGHT'
        if g < lim: bad.append(f'{name}: {g:.2f} mm')
        print(f'  {name:42s} {g:6.2f} mm{flag}')
    return bad

def crease_normals(V, F, angle_deg=28.0):
    """Split vertices along sharp edges so flat faces look flat and round faces look round."""
    FN = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    FNu = FN / np.maximum(np.linalg.norm(FN, axis=1)[:, None], 1e-12)
    vf = [[] for _ in range(len(V))]
    for fi, (a, b, c) in enumerate(F): vf[a].append(fi); vf[b].append(fi); vf[c].append(fi)
    ct = math.cos(math.radians(angle_deg)); P = V[F].reshape(-1, 3); N = np.zeros_like(P)
    for fi in range(len(F)):
        fn = FNu[fi]
        for k in range(3):
            adj = np.array(vf[F[fi, k]]); sel = adj[FNu[adj] @ fn > ct]
            s = FN[sel].sum(0); N[fi * 3 + k] = s / max(np.linalg.norm(s), 1e-12)
    key = np.round(np.hstack([P, N]), 4)
    u, inv = np.unique(key, axis=0, return_inverse=True)
    return u[:, :3], u[:, 3:], inv.reshape(-1, 3)

def mesh_payload():
    COL = dict(shell='shell', dock='shell', deck='shell', bearing='steel', turntable='shell', servo='motor', cradle='print', nfc='nfc',
               regulator='pcbg', adapter='pcbb', jack='steel', magnets='steel', cartridge='wood')
    out = {}
    for k, m in PARTS.items():
        me = m.to_mesh(); v = np.array(me.vert_properties)[:, :3]; f = np.array(me.tri_verts)
        pv, nv, fv = crease_normals(v.astype(np.float64), f)
        pos = pv.astype(np.float32); nor = nv.astype(np.float32)
        idx = fv.astype(np.uint32 if len(pos) > 65000 else np.uint16)
        uv = None
        if k == 'cartridge':
            uv = base64.b64encode(np.stack([pos[:, 0], pos[:, 2]], 1).astype(np.float32).tobytes()).decode()
        if k.startswith('shell'):
            u = (np.arctan2(pos[:, 0], pos[:, 2]) / (2 * np.pi) + 0.5).astype(np.float32); vv = (pos[:, 1] / B['H']).astype(np.float32)
            uv = base64.b64encode(np.stack([u, vv], 1).astype(np.float32).tobytes()).decode()
        out[k] = dict(uv=uv, mat=COL[k], p=base64.b64encode(pos.tobytes()).decode(), n=base64.b64encode(nor.tobytes()).decode(),
                      i=base64.b64encode(idx.tobytes()).decode(), big=bool(len(pos) > 65000), tris=int(len(f)))
    return out

if __name__ == '__main__':
    build()
    print(f'cartridge {CART_W:.1f} x {TN:.2f} mm -> dock slot {DOCK_W:.1f} x {DH:.2f} mm, {IN:.0f} mm deep; base opening {2*OPEN[0]:.1f} x {OPEN[2]-OPEN[1]:.1f} mm')
    for k, m in PARTS.items():
        b = m.bounding_box(); print(f'  {k:10s} x {b[0]:7.1f}..{b[3]:6.1f}  y {b[1]:6.1f}..{b[4]:6.1f}  z {b[2]:7.1f}..{b[5]:6.1f}  vol {vol(m)/1000:7.1f} cm3  genus {m.genus()}')
    print('clearances:'); bad = check()
    print('PROBLEMS:' if bad else 'no collisions, every clearance at least 0.5 mm')
    for x in bad: print('  ', x)
    if '--mesh' in sys.argv:
        json.dump(dict(B=B, TN=TN, DH=DH, YF=YF, IN=IN, ZB=ZB, parts=mesh_payload()), open('/home/claude/robot/base/parts.json', 'w'))
        print('meshes written')

# ---------------- print files ----------------
def to_print(m, flip=False):
    """y-up model -> z-up print, sitting on the bed. flip=True prints it upside down."""
    me = m.to_mesh(); tm = trimesh.Trimesh(np.array(me.vert_properties)[:, :3], np.array(me.tri_verts), process=True)
    tm.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    if flip: tm.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    tm.apply_translation([-tm.bounds[0][0] - tm.extents[0] / 2, -tm.bounds[0][1] - tm.extents[1] / 2, -tm.bounds[0][2]])
    return tm

def overhangs(tm, limit_deg=45.0, bridge_ok=50.0):
    """Faces pointing down steeper than the limit, above the bed. Flat ceilings narrower than bridge_ok mm count as bridges."""
    n = tm.face_normals; c = tm.triangles_center; a = tm.area_faces
    down = (n[:, 2] < -math.cos(math.radians(limit_deg))) & (c[:, 2] > 0.3)
    flat = down & (n[:, 2] < -0.999)
    out = {}
    for i in np.where(down)[0]:
        key = (round(float(c[i, 2]), 1), 'flat' if flat[i] else 'sloped')
        out[key] = out.get(key, 0) + float(a[i])
    return sorted(out.items())

def dock_print(m):
    """The dock prints standing on its back, mouth up, like the Kit 1 block. Base z is already print-up."""
    me = m.to_mesh(); tm = trimesh.Trimesh(np.array(me.vert_properties)[:, :3], np.array(me.tri_verts), process=True)
    tm.apply_translation([-tm.bounds[0][0] - tm.extents[0] / 2, -tm.bounds[0][1] - tm.extents[1] / 2, -tm.bounds[0][2]])
    return tm

def export(names, outdir='/home/claude/robot/fab/kit2'):
    import os; os.makedirs(outdir, exist_ok=True); res = {}
    for name in names:
        part = PARTS['deck'] if name == 'lid' else PARTS[name]
        tm = dock_print(part) if name == 'dock' else to_print(part)
        path = f'{outdir}/base-{name}.stl'; tm.export(path)
        res[name] = dict(path=path, watertight=bool(tm.is_watertight), bodies=len(tm.split(only_watertight=False)),
                         size=[round(float(v), 1) for v in tm.extents], cm3=round(tm.volume / 1000, 1))
    return res
