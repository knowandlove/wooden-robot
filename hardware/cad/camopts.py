"""Camera ideas for the Arducam 5MP USB board (Jason, 6 Dec). Mock-ups for the review page, not print files.

Board: 38 x 38 mm, M12 lens (95 deg), lens assumed centred. Frame-local coordinates (u across, v up the screen, w out of
the face), so every idea tilts back with the screen. Three ideas:
  A  Little head  - a small black box on the top edge, lens in a round bezel, the top hat on top
  B  Hat cam      - the camera lives inside a bigger top hat; the lens looks out of the crown
  C  Brow bar     - a slim black bar along the top of the frame that swells in the middle around the lens; hat on top
Run after swivel.py: adds the meshes to stand2/parts.json."""
import json, math, numpy as np, manifold3d as m3
import hub_stand as hs, hub_v1 as h
M = m3.Manifold; CS = m3.CrossSection
hs.setup_back()
FH, FT = hs.FH, hs.FT
AC = dict(pcb=38.0, pcb_t=1.6, holder=14.5, holder_h=11.0, lens_d=14.0, lens_l=8.0, ring_d=12.0, ring_l=2.0, glass_d=8.5)
LENS_FRONT = AC['holder_h'] + AC['lens_l'] + AC['ring_l']           # 21 mm from the board's face to the front of the lens

def rbox(u0, u1, v0, v1, w0, w1, r):
    """Box with rounded corners seen from the front (u-v), straight along w."""
    return M.extrude(hs.rrect(u1 - u0, v1 - v0, r), w1 - w0).translate([(u0 + u1)/2, (v0 + v1)/2, w0])

def soft_box(u0, u1, v0, v1, w0, w1, r, e):
    """rbox with its front and back edges bevelled by e."""
    core = rbox(u0, u1, v0, v1, w0 + e, w1 - e, r)
    return M.hull(M.compose([core, rbox(u0 + e, u1 - e, v0 + e, v1 - e, w0, w1, r - e)]))

def arducam(uc, vc, wf):
    """The board with its lens; vc = lens centre height, wf = front of the lens. Returns dict of parts (frame-local)."""
    a = AC; wb = wf - LENS_FRONT                                          # board face
    pcb = rbox(uc - a['pcb']/2, uc + a['pcb']/2, vc - a['pcb']/2, vc + a['pcb']/2, wb - a['pcb_t'], wb, 2.0)
    holder = rbox(uc - a['holder']/2, uc + a['holder']/2, vc - a['holder']/2, vc + a['holder']/2, wb, wb + a['holder_h'], 1.0)
    lens = (M.cylinder(a['lens_l'], a['lens_d']/2, a['lens_d']/2, 64).translate([uc, vc, wb + a['holder_h']])
            + M.cylinder(a['ring_l'], a['ring_d']/2, a['ring_d']/2, 64).translate([uc, vc, wf - a['ring_l']]))
    glass = M.cylinder(0.3, a['glass_d']/2, a['glass_d']/2, 48).translate([uc, vc, wf - 0.29])
    plug = rbox(uc - 4, uc + 4, vc - a['pcb']/2 + 2, vc - a['pcb']/2 + 6.5, wb - a['pcb_t'] - 4.5, wb - a['pcb_t'], 0.5)
    return dict(pcb=pcb, holder=holder + plug, lens=lens, glass=glass)

def lens_hole(uc, vc, w0, w1, d):
    return M.cylinder(w1 - w0, d/2, d/2, 64).translate([uc, vc, w0])

def place_hat(hat, v_bottom, w_center):
    R = np.array([[1, 0, 0, 0], [0, 0, 1, v_bottom], [0, -1, 0, w_center]], dtype=float)
    return hat.transform(R)

def idea_a():
    """Little head: 46 mm box on the top edge, lens in a recessed round bezel; the hat sits on top."""
    v0, s, wf, wbk = FH + 0.1, 46.0, 1.5, -29.5
    shell = soft_box(-s/2, s/2, v0, v0 + s, wbk, wf, 8.0, 1.6)
    vc = v0 + s/2; cam = arducam(0.0, vc, wf - 0.6)
    inner = rbox(-s/2 + 2.4, s/2 - 2.4, v0 + 2.4, v0 + s - 2.4, wbk + 2.4, wf - 2.4, 6.0)
    shell = shell - inner - lens_hole(0, vc, wf - 3, wf + 1, AC['ring_d'] + 1.0) - lens_hole(0, vc, wf - 1.0, wf + 1, 20.0)
    hat = place_hat(hs.tophat(local=False), v0 + s, wf + hs.HAT_OVER - hs.HAT['brim'][1]/2)
    return dict(shell=shell, hat=hat, **cam), dict(lens=(0.0, vc, wf), top=v0 + s)

def idea_b(k=1.3):
    """Hat cam: the hat, 1.3x bigger, sits straight on the top edge; the board stands inside the crown."""
    H_ = dict(hs.HAT); H_['crown_r'] = (17.0, 18.2)                       # a touch straighter, so the board fits low in the crown
    old = hs.HAT; hs.HAT = H_
    try: hat = hs.tophat(local=False).scale([k, k, k])
    finally: hs.HAT = old
    wc = -FT/2; v0 = FH + 0.1
    hat = place_hat(hat, v0, wc)
    brim_t, h_ = H_['brim_t']*k, H_['h']*k; r0, r1 = H_['crown_r'][0]*k, H_['crown_r'][1]*k
    vc = v0 + brim_t + 4.5 + AC['pcb']/2                                   # lens centre: board stands on a floor inside the crown
    rf = r0 + (r1 - r0)*(vc - v0 - brim_t)/(h_ - brim_t)                   # crown radius at the lens
    wf = wc + rf + 0.6
    cam = arducam(0.0, vc, wf)
    inner = M.cylinder(h_ - brim_t - 3.0 - 2.0, r0 - 2.2, r1 - 2.2, 96)    # hollow crown, for the board
    inner = place_hat(inner, v0 + brim_t + 2.0, wc)
    hat = hat - inner - lens_hole(0, vc, wf - 8, wf + 1, AC['lens_d'] + 0.6)
    return dict(shell=hat, **cam), dict(lens=(0.0, vc, wf), top=v0 + h_)

def idea_c():
    """Brow bar: 140 mm bar on the top edge, 12 mm tall at the ends, swelling to 34 mm round the lens."""
    v0 = FH + 0.1; hw, he, hc, flat, blend = 70.0, 12.0, 34.6, 21.0, 26.0
    xs = np.linspace(-hw, hw, 241)
    def top(x):
        t = min(1.0, max(0.0, (abs(x) - flat)/blend)); return he + (hc - he)*0.5*(1 + math.cos(math.pi*t))
    pts = [(x, top(x)) for x in xs] + [(hw, 0.0), (-hw, 0.0)]
    a2 = sum(pts[i][0]*pts[(i+1) % len(pts)][1] - pts[(i+1) % len(pts)][0]*pts[i][1] for i in range(len(pts)))
    prof = CS([pts if a2 > 0 else pts[::-1]]); assert prof.area() > 1000, prof.area()
    prof = prof.offset(-3.0, m3.JoinType.Round).offset(3.0, m3.JoinType.Round)       # soften the corners
    wf, wbk = 2.5, -16.0
    def bar(p, w0, w1): return M.extrude(p, w1 - w0).translate([0, v0, w0])
    body = bar(prof, wbk, wf - 1.2) + bar(prof.offset(-1.2, m3.JoinType.Round), wf - 1.2, wf)
    vc = v0 + 13.0; cam = arducam(0.0, vc, wf + 2.0)                       # lens stands 2 mm proud of the bar
    back = soft_box(-25.0, 25.0, FH - 8.0, v0 + hc, -27.0, -13.0, 7.0, 1.2)   # pocket behind the case for the board
    body = body + back
    inner = rbox(-21.5, 21.5, FH - 6.5, v0 + hc - 2.2, -25.0, -13.5, 4.0) + rbox(-9, 9, vc - 9, vc + 9, -14, wf - 1.5, 3.0)
    body = body - inner - lens_hole(0, vc, wf - 3, wf + 1, AC['lens_d'] + 0.6)
    bezel = M.cylinder(1.0, 9.5, 9.0, 64).translate([0, vc, wf - 0.01]) - lens_hole(0, vc, wf - 1, wf + 2, AC['lens_d'] + 0.6)
    hat = place_hat(hs.tophat(local=False), v0 + hc, wf + hs.HAT_OVER - hs.HAT['brim'][1]/2)
    return dict(shell=body + bezel, hat=hat, **cam), dict(lens=(0.0, vc, wf + 2.0), top=v0 + hc)

def check(name, parts):
    out = {}
    case = hs.frame_layers()
    for k in ('shell', 'pcb', 'holder', 'lens'):
        out[k + '_vs_case'] = round((parts[k] ^ case).volume(), 2)
    out['board_vs_shell'] = round(((parts['pcb'] + parts['holder']) ^ parts['shell']).volume(), 2)
    out['lens_vs_shell'] = round((parts['lens'] ^ parts['shell']).volume(), 2)
    print(name, out)
    return out

if __name__ == '__main__':
    P = json.load(open('/home/claude/robot/stand2/parts.json'))
    D, meta = P['parts'], P['meta']; ideas = {}
    for key, fn, label in (('A', idea_a, 'Little head'), ('B', idea_b, 'Hat cam'), ('C', idea_c, 'Brow bar')):
        parts, info = fn(); check(key, parts)
        for k, v in parts.items(): D[f'opt{key}_{k}'] = h.pack(hs.tm(v, world=False))
        top_y = hs.Y_O + info['top']*hs.c
        ideas[key] = dict(label=label, keys=sorted(parts), lens=[round(x, 1) for x in hs.L2W(*info['lens'])],
                          above_frame_mm=round(info['top'] - FH, 1), top_world_y=round(top_y, 1))
        print(key, ideas[key])
    meta['camideas'] = ideas
    json.dump(dict(meta=meta, parts=D), open('/home/claude/robot/stand2/parts.json', 'w'))
    print('saved')
