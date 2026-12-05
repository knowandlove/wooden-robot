"""Review model only: the robot as a small vintage all-in-one computer (Macintosh Plus proportions, Jason's reference,
5 Dec 2026). Not cut files. Built the same way as the TV head: a solid front panel holding the screen, then wood rings
stacked front to back on the printed screw-together spacers, a back cap, and a recessed base. The Yoga sits inside at the
bottom. Two sizes x two slot positions.
Coordinates: x right, y up from the desk, z toward the viewer; the front face is at z = +D/2."""
import json, math, numpy as np, trimesh
from shapely.geometry import Point, LineString, box as sbox
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
import hub_v1 as h
T = 2.54; GAP = 6.92; PITCH = T + GAP; BAND = 15.0; YB = 5*T          # base plinth is 5 sheets
PANEL_T = 5*T                                                         # front panel = 5 sheets, like the screen frame
WIN = (164.0, 100.0, 10.0)        # front window: the 156 x 88 picture plus a thin black glass border, like a CRT surround
POCKET = (167.0, 110.0)           # glass + panel pocket in the layers behind (same as frame.py)
TOP_M = 28.0                      # wood above the window (camera strip lives here)
SLOT = (44.0, 14.0)               # cartridge opening in the front layer (cartridge is 40 x 12.7)
CART = (40.0, 65.0, 12.7)
PRESETS = dict(compact=dict(W=210.0, H=224.0, N=14, tx=6.0, ty=14.0, R=18.0),
               tall=dict(W=216.0, H=262.0, N=15, tx=6.0, ty=16.0, R=20.0))
SPC_OD = 13.0; HOLE = 3.3

def rr(w, hh, r, y0=0.0, cx=0.0):
    return sbox(cx - w/2 + r, y0 + r, cx + w/2 - r, y0 + hh - r).buffer(r, resolution=24)

def slab(g, z_front, t):           # shape in (x, y) -> slab from z_front going back by t
    out = []
    for p in (list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]):
        m = trimesh.creation.extrude_polygon(orient(p.simplify(0.05), 1.0), t)
        m.apply_translation((0, 0, z_front - t)); out.append(m)
    return trimesh.util.concatenate(out)

def layout(P, slot_pos):
    W, H, N = P['W'], P['H'], P['N']; D = PANEL_T + (N + 1)*PITCH
    zf = D/2                                                          # front face
    win_top = YB + H - TOP_M; win_c = win_top - WIN[1]/2
    chin_top = win_top - WIN[1]
    yoga_r, yoga_h = 65.0, 48.6
    if slot_pos == 'center':                                          # Yoga centred, the collar you built on top of it
        ped = 12.7                                                    # pedestal under the Yoga so its light shows
        yx, yb = 0.0, YB + ped
        yz = zf - 3.04 - yoga_r                                       # collar front edge 0.5 mm behind the front layer
        slot_c = (0.0, yb + yoga_h + 3*T + CART[2]/2)                 # the collar's own slot height
        cart_front = yz + 22.0 + 0.3 + CART[1]                        # same as the collar design
    else:                                                             # slot on the right like the old floppy slot, its block above the Yoga
        blk_half = (SLOT[1] + 14)/2
        pocket_bottom = win_c - POCKET[1]/2
        ped = min(12.7, pocket_bottom - 1 - 2*blk_half - 1 - yoga_h - YB)
        yx, yb = 0.0, YB + ped
        yz = zf - PANEL_T - 2.0 - yoga_r
        sx = W/2 - 48.0                                               # slot block near the right wall
        slot_c = (sx, max(yb + yoga_h + 1 + blk_half, chin_top - 0.42*(chin_top - YB)))
        cart_front = zf + 20.0
    return dict(W=W, H=H, N=N, D=D, zf=zf, win_top=win_top, win_c=win_c, chin_top=chin_top, yx=yx, yb=yb, yz=yz,
                ped=ped, slot=slot_c, cart_front=cart_front, R=P['R'], tx=P['tx'], ty=P['ty'])

def ring_dims(L, k):               # k = 0 is the front panel, k = N+1 is the back cap
    f = k/(L['N'] + 1)
    return L['W'] - 2*L['tx']*f, L['H'] - L['ty']*f

def columns(L):
    Wm, Hm = ring_dims(L, L['N'] + 1)
    x = Wm/2 - 20.0
    return [(-x, YB + 7.5), (x, YB + 7.5), (-x, YB + Hm - 7.5), (x, YB + Hm - 7.5)]

def ring_shape(L, k, solid=False):
    w, hh = ring_dims(L, k); out = rr(w, hh, L['R'], YB)
    if solid: g = out
    else:
        g = out - rr(w - 2*BAND, hh - 2*BAND, max(L['R'] - BAND, 3.0), YB + BAND)
        add = []
        for (x, y) in columns(L):
            add.append(Point(x, y).buffer(7.5, resolution=16))
            ytop = YB + hh - BAND/2 if y > YB + 40 else YB + BAND/2
            add.append(LineString([(x, y), (x, ytop)]).buffer(5.0))
        g = unary_union([g] + add) & out
    return g - unary_union([Point(p).buffer(HOLE, resolution=12) for p in columns(L)])

def panel_shapes(L, slot_pos):
    W, H = L['W'], L['H']; out = rr(W, H, L['R'], YB)
    win = rr(WIN[0], WIN[1], WIN[2], L['win_top'] - WIN[1])
    sx, sy = L['slot']
    slot = rr(SLOT[0], SLOT[1], 3.0, sy - SLOT[1]/2, sx)
    cam = Point(0, L['win_top'] + TOP_M/2).buffer(3.5, resolution=24)
    front = out - win - slot - cam
    pocket = rr(POCKET[0], POCKET[1], 1.0, L['win_c'] - POCKET[1]/2)
    if slot_pos == 'center':                                          # the collar pokes into the back layers
        dz = (L['zf'] - PANEL_T) - L['yz']; hw = math.sqrt(max(65.5**2 - dz**2, 0))
        cut = sbox(-hw, L['yb'] - 0.5, hw, L['yb'] + 48.6 + 27.94 + 0.5)      # Yoga and collar both reach into the back layers
    else:
        cut = sbox(sx - SLOT[0]/2 - 1, sy - SLOT[1]/2 - 1, sx + SLOT[0]/2 + 1, sy + SLOT[1]/2 + 1)
    back = out - pocket - cut - unary_union([Point(p).buffer(HOLE, resolution=12) for p in columns(L)])
    return front, back, cut, pocket

def emblem(L, slot_pos):           # placeholder for Jason's own mark: a small scored rounded square with a dot
    x = -L['W']/2 + 34.0; y = L['slot'][1] if slot_pos == 'right' else YB + 26.0
    sq = rr(9, 9, 2.5, y - 4.5, x) - rr(7.6, 7.6, 1.8, y - 3.8, x)
    return unary_union([sq, Point(x, y).buffer(1.1, resolution=12)])

def build(name, slot_pos):
    P = PRESETS[name]; L = layout(P, slot_pos); zf = L['zf']; N = L['N']
    front, back, cut, pocket = panel_shapes(L, slot_pos)
    parts = {}
    parts['panel1'] = h.pack(slab(front, zf, T - 0.05))
    parts['panel2'] = h.pack(slab(back, zf - T, PANEL_T - T - 0.05))
    parts['emblem'] = h.pack(slab(emblem(L, slot_pos), zf + 0.25, 0.3))
    rings, spc = [], []
    for k in range(1, N + 2):
        z_front = zf - PANEL_T - GAP - (k - 1)*PITCH
        g = ring_shape(L, k, solid=(k == N + 1))
        if k == N + 1:                                                # back cap: opening low down for the Yoga's cables
            g = g - rr(96, 30, 6, YB + 6, L['yx'])
        rings.append(slab(g, z_front, T - 0.05))
        for (x, y) in columns(L):                                     # spacer in the gap in front of this ring
            s = trimesh.creation.annulus(3.4, SPC_OD/2, GAP - 0.1, sections=24); s.apply_translation((x, y, z_front + GAP/2)); spc.append(s)
    zback = zf - PANEL_T - GAP - N*PITCH - T
    parts['rings'] = h.pack(trimesh.util.concatenate(rings[:-1])); parts['cap'] = h.pack(rings[-1])
    parts['spacers'] = h.pack(trimesh.util.concatenate(spc))
    import printed_hw as hw
    kn = hw.tm_of(hw.knob(solid=True)); ks = []
    for (x, y) in columns(L):
        m = kn.copy(); m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0])); m.apply_translation((x, y, zback)); ks.append(m)
    parts['knobs'] = h.pack(trimesh.util.concatenate(ks))
    Wb, Hb = ring_dims(L, N + 1)
    base = rr(L['W'] - 16, L['D'] - 22, 12.0)                          # plan (x, z): recessed plinth like the original's foot
    from shapely import affinity
    base = affinity.translate(base, 0, -(L['D'] - 22)/2)
    parts['base'] = h.pack(h.ext(base, 0.0, YB - 0.05))
    if slot_pos == 'right':                                           # small printed slot block + cartridge, world coords
        sx, sy = L['slot']; depth = 50.0
        blk = trimesh.creation.box((SLOT[0] + 12, SLOT[1] + 14, depth)); blk.apply_translation((sx, sy, zf - PANEL_T - depth/2))
        hole = trimesh.creation.box((SLOT[0] + 1, SLOT[1] + 1, depth + 2)); hole.apply_translation((sx, sy, zf - PANEL_T - depth/2 + 1))
        parts['slotblock'] = h.pack(blk.difference(hole) if hasattr(blk, 'difference') else blk)
        c = trimesh.creation.box((CART[0], CART[2], CART[1])); c.apply_translation((sx, sy, L['cart_front'] - CART[1]/2)); parts['cart2'] = h.pack(c)
    meta = dict(W=L['W'], H=L['H'], D=round(L['D'], 1), N=N, YB=YB, zf=zf, win_c=L['win_c'], win_top=L['win_top'], WIN=WIN,
                yoga=[L['yx'], L['yb'], L['yz']], ped=L['ped'], slot=[round(L['slot'][0], 1), round(L['slot'][1], 1)],
                cam=[0, L['win_top'] + TOP_M/2], total_h=round(YB + L['H'], 1), sheets=N + 1 + 5 + 5)
    return parts, meta, L

def check(name, slot_pos):
    P = PRESETS[name]; L = layout(P, slot_pos); out = []
    yx, yb, yz = L['yx'], L['yb'], L['yz']
    # Yoga inside every ring it passes (z range) with 1 mm side clearance
    for k in range(1, L['N'] + 1):
        z_front = L['zf'] - PANEL_T - GAP - (k - 1)*PITCH
        if yz - 65 < z_front and yz + 65 > z_front - T:
            w, hh = ring_dims(L, k); inner = w/2 - BAND
            assert yx - 65 >= -inner + 1 and yx + 65 <= inner - 1, (name, slot_pos, 'Yoga hits ring', k)
            assert yb + 48.6 + (27.94 if slot_pos == 'center' else 0) <= YB + hh - BAND - 1, (name, slot_pos, 'too tall for ring', k)
    for (x, y) in columns(L):
        if y < YB + 40:
            assert abs(x - yx) >= 65 + SPC_OD/2 + 1 or yb >= y + SPC_OD/2 + 0.5, (name, slot_pos, 'Yoga hits a spacer column')
    # Yoga clear of the screen pocket region and the back cap
    assert yz - 65 > L['zf'] - PANEL_T - GAP - L['N']*PITCH + 1, (name, slot_pos, 'Yoga hits back cap')
    top_of_stack = yb + 48.6 + (27.94 if slot_pos == 'center' else 0)
    pocket_bottom = L['win_c'] - POCKET[1]/2
    out.append(('stack top below screen pocket by', round(pocket_bottom - top_of_stack, 1)))
    assert pocket_bottom - top_of_stack >= 1.0 or slot_pos == 'right', (name, slot_pos, 'collar hits the screen')
    if slot_pos == 'right':
        sx, sy = L['slot']
        assert sy - SLOT[1]/2 - 7 >= yb + 48.6 + 1, (name, 'slot block sits on the Yoga')
        assert sy + SLOT[1]/2 + 7 <= pocket_bottom - 1, (name, 'slot block hits the screen')
        w5, _ = ring_dims(L, 6); assert sx + SLOT[0]/2 + 6 <= w5/2 - BAND - 0.5, (name, 'slot block hits the side rings')
        out.append(('slot centre', (round(sx, 1), round(sy, 1))))
    else:
        out.append(('slot centre', (0.0, round(L['slot'][1], 1))))
    out.append(('cartridge sticks out mm', round(L['cart_front'] - L['zf'], 1)))
    out.append(('size W x H x D mm', (L['W'], round(YB + L['H'], 1), round(L['D'], 1))))
    return out

if __name__ == '__main__':
    data = dict(parts={}, meta={})
    for name in PRESETS:
        for sp in ('center', 'right'):
            print(name, sp, check(name, sp))
            parts, meta, L = build(name, sp)
            for k, v in parts.items():
                if k in ('rings', 'cap', 'spacers', 'knobs', 'base'):        # same for both slot positions
                    if sp == 'center': data['parts'][f'{k}_{name}'] = v
                else: data['parts'][f'{k}_{name}_{sp}'] = v
            data['meta'][f'{name}_{sp}'] = meta
    src = json.load(open('/home/claude/robot/tvhead/parts.json'))['parts']
    for k in ['yoga2', 'cart'] + [f'c{i}' for i in range(1, 11)]: data['parts'][k] = src[k]
    import os; os.makedirs('/home/claude/robot/mac', exist_ok=True)
    json.dump(data, open('/home/claude/robot/mac/parts.json', 'w')); print('parts', len(data['parts']), 'MB', round(os.path.getsize('/home/claude/robot/mac/parts.json')/1e6, 1))
