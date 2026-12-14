"""Hat cam (Jason, 6 Dec): the Arducam board stands inside a bigger top hat and the lens looks out of the crown.

Three prints, joined by the printed thumbscrew Jason already has:
  base   sits on the screen's top edge; its leg takes the case's top middle screw (like the camera mount); a hole lets the
         camera cable come up from behind the case
  stand  holds the 38 mm board by its two side edges in grooves; the thumbscrew comes up through the base into its foot
  hat    drops over both and rests on the stand's posts. Two inside keys straddle the posts, so it sits two ways:
         lens hole at the front (the camera sees) or turned round (it only sees the inside of the hat)
Frame-local coordinates (u across, v up the screen, w out of the face), so everything tilts back with the screen."""
import math, json, os, sys, numpy as np, manifold3d as m3, trimesh
import hub_stand as hs, hub_v1 as h, swivel as sw, camopts as co
M = m3.Manifold; CS = m3.CrossSection
FH, FT = hs.FH, hs.FT
HC = dict(wc=-26.0, board=38.0, pcb_t=1.6,
          bu=26.0, bfront=-2.0, bback=-46.0, br=8.0, bt=3.0, gap=0.1, ch=0.6,
          leg_u=16.0, leg_d=17.0, leg_t=3.0, leg_r=3.0, hole_d=3.6, cb_d=7.0, under_head=1.5,
          ts_hole=6.8, cable_d=10.0, cable_w=-41.0,
          foot_r=21.0, foot_t=5.0, groove_w=1.9, groove_d=1.5, edge_cl=0.3, post_out=20.6, post_w=8.0, top_cl=1.4,
          thread_cl=0.25,
          crown_r=(23.6, 24.9), wall=2.2, top_t=2.4, brim=(77.7, 67.0), brim_t=3.2, band_h=9.2, band_out=1.0,
          key_w=9.0, key_cl=0.3, lens_hole=(13.0, 18.5), privacy_d=14.0, privacy_depth=1.2, brim_gap=0.5)
C = HC

def frame():
    v0 = FH + C['gap']; v1 = v0 + C['bt']; fv1 = v1 + C['foot_t']
    vc = fv1 + C['board']/2; ceil = fv1 + C['board'] + C['top_cl']
    bb = v1 + C['brim_gap']; top = ceil + C['top_t']
    wf = C['wc'] + C['pcb_t']/2 + co.LENS_FRONT                          # front of the lens
    return dict(v0=v0, v1=v1, fv1=fv1, vc=vc, ceil=ceil, bb=bb, top=top, H=top - bb, wf=wf)

def screw_xform():
    """The printed thumbscrew, knob against the base's underside, thread up at (0, wc). Screw-local z -> v."""
    F = frame(); return np.array([[1, 0, 0, 0], [0, 0, 1, F['v0'] - hs.TS['kh']], [0, -1, 0, C['wc']]], dtype=float)

def thread_cutter():
    """A 1/4-20 nut thread in the stand's foot: the thumbscrew's own profile, 0.25 mm bigger, in step with it."""
    old = dict(hs.TS); hs.TS['dmaj'] = old['dmaj'] + 2*C['thread_cl']
    try: sec = hs.ts_section()
    finally: hs.TS.clear(); hs.TS.update(old)
    P = hs.TS['P']; kh = hs.TS['kh']; L = C['bt'] + C['foot_t'] + 1.0
    thr = M.extrude(sec, L, int(round(L/0.1)), 360.0*L/P).translate([0, 0, kh])        # starts where the screw's thread starts
    return thr.transform(screw_xform())

def base():
    F = frame(); c = C; ch = c['ch']; v0, v1 = F['v0'], F['v1']
    def slab(i, va, vb_): return sw.prism_v(sw.rrect_uw(c['bu'] - i, c['bback'] + i, c['bfront'] - i, c['br'] - i), va, vb_)
    plat = M.hull(M.compose([slab(ch, v0, v0 + 0.01), slab(0, v0 + ch, v1 - ch), slab(ch, v1 - 0.01, v1)]))
    wl = -(FT + 0.2); lh = c['leg_d'] + c['bt']
    leg = M.extrude(hs.rrect(2*c['leg_u'], lh, c['leg_r']), c['leg_t']).translate([0, v1 - lh/2, wl - c['leg_t']])
    b = plat + leg
    b = b - M.cylinder(20, c['hole_d']/2, c['hole_d']/2, 32).translate([0, sw.TOP_SCREW_V, wl - 10])
    b = b - M.cylinder(10, c['cb_d']/2, c['cb_d']/2, 48).translate([0, sw.TOP_SCREW_V, wl - c['under_head'] - 10])
    b = b - hs.lbox_cyl_v(0.0, v0 - 1, v1 + 1, c['wc'], c['ts_hole']/2)
    b = b - M.hull(M.compose([hs.lbox_cyl_v(0.0, v0 - 1, v1 + 1, c['cable_w'], c['cable_d']/2),
                              hs.lbox_cyl_v(0.0, v0 - 1, v1 + 1, c['bback'] - 6, c['cable_d']/2)]))      # slot open at the back: the cable drops in
    return b

def stand():
    F = frame(); c = C; v1, fv1, ceil = F['v1'], F['fv1'], F['ceil']
    foot = hs.lbox_cyl_v(0.0, v1, fv1, c['wc'], c['foot_r'])
    hb = c['board']/2; gin, gout = hb - c['groove_d'], hb + c['edge_cl']; pw = c['post_w']/2; gw = c['groove_w']/2
    s_ = foot
    for s in (-1, 1):
        u0, u1 = sorted((s*gin, s*c['post_out']))
        post = hs.lbox(u0, u1, fv1 - 0.01, ceil, c['wc'] - pw, c['wc'] + pw)
        g0, g1 = sorted((s*(gin - 0.01), s*gout))
        s_ = s_ + post - hs.lbox(g0, g1, fv1, ceil + 1, c['wc'] - gw, c['wc'] + gw)
    for wn in (c['cable_w'], 2*c['wc'] - c['cable_w']):                    # cable notch; one each side, so it fits either way round
        s_ = s_ - hs.lbox_cyl_v(0.0, v1 - 1, fv1 + 1, wn, c['cable_d']/2 + 1.0)
    s_ = s_ - thread_cutter()
    return s_

def hat_local(privacy=False):
    """Built along +Z with the brim on the bed, crown centre at the origin; front = -y."""
    F = frame(); c = C; H = F['H']; r0, r1 = c['crown_r']; bt = c['brim_t']; bx, by = c['brim']
    brim = M.extrude(CS.circle(1.0, 128).scale([bx/2, by/2]), bt - 0.9)
    brim = brim + M.extrude(CS.circle(1.0, 128).scale([bx/2 - 0.9, by/2 - 0.9]), 0.9).translate([0, 0, bt - 0.9])
    crown = M.cylinder(H - bt + 0.01, r0, r1, 128).translate([0, 0, bt - 0.01])
    crown = crown - M.cylinder(0.81, r1 + 1, r1 + 1, 128).translate([0, 0, H - 0.8]) + M.cylinder(0.8, r1, r1 - 0.8, 128).translate([0, 0, H - 0.8])
    band = M.cylinder(c['band_h'], r0 + c['band_out'], r0 + c['band_out'] + 0.12, 128).translate([0, 0, bt - 0.01])
    solid = brim + crown + band
    zc = H - c['top_t']; ri0, ri1 = r0 - c['wall'], r0 - c['wall'] + (r1 - r0)*zc/(H - bt)
    hat = solid - M.cylinder(zc + 0.01, ri0, ri1, 128).translate([0, 0, -0.01])
    zk0 = F['fv1'] + 0.5 - F['bb']                                         # keys start above the stand's foot
    for s in (-1, 1):
        x0, x1 = sorted((s*(c['post_out'] + c['key_cl']), s*(r1 + 1)))
        key = M.cube([x1 - x0, c['key_w'], zc - zk0]).translate([x0, -c['key_w']/2, zk0])
        hat = hat + (key ^ crown)
    zl = F['vc'] - F['bb']; rin = ri0 + (ri1 - ri0)*zl/zc; rout = r0 + (r1 - r0)*(zl - bt)/(H - bt)
    d0, d1 = c['lens_hole']; Lc = rout - rin + 1.2
    Lc = Lc + 1.4
    cone = M.cylinder(Lc, d0/2 - 0.3, d1/2 + 0.6, 64).rotate([90, 0, 0]).translate([0, -(rin - 2.0), zl])   # +z -> -y (front)
    rec = (M.cylinder(30.0, c['privacy_d']/2 - 0.5, c['privacy_d']/2 - 0.5, 64).rotate([-90, 0, 0]).translate([0, 0, zl])
           ^ M.cylinder(zc, ri0 + c['privacy_depth'], ri1 + c['privacy_depth'], 128))   # follows the wall's curve: 1 mm left
    hat = hat - cone - rec                                                 # recess at the back: room for the lens when turned round
    return hat.rotate([0, 0, 180]) if privacy else hat

def hat_placed(privacy=False):
    F = frame(); return hat_local(privacy).transform(np.array([[1, 0, 0, 0], [0, 0, 1, F['bb']], [0, -1, 0, C['wc']]], dtype=float))

def board():
    F = frame(); return co.arducam(0.0, F['vc'], F['wf'])

def screw():
    return hs.thumbscrew().transform(screw_xform())

def checks(B, S, Hf, Hp, cam, Sc):
    case = hs.frame_layers(); out = {}
    for n, mm in (('base', B), ('stand', S), ('hat', Hf), ('hat_turned', Hp)):
        assert mm.status() == m3.Error.NoError, n; out[n + '_vs_case'] = round((mm ^ case).volume(), 2)
    out['genus'] = dict(base=B.genus(), stand=S.genus(), hat=Hf.genus())
    camall = cam['pcb'] + cam['holder'] + cam['lens']
    out['board_vs_stand'] = round((camall ^ S).volume(), 2)
    out['board_vs_hat'] = round((camall ^ Hf).volume(), 2); out['board_vs_hat_turned'] = round((camall ^ Hp).volume(), 2)
    out['stand_vs_hat'] = round((S ^ Hf).volume(), 2); out['stand_vs_hat_turned'] = round((S ^ Hp).volume(), 2)
    out['base_vs_hat'] = round((B ^ Hf).volume(), 2); out['base_vs_stand'] = round((B ^ S).volume(), 2)
    out['screw_vs_base'] = round((Sc ^ B).volume(), 2); out['screw_vs_stand'] = round((Sc ^ S).volume(), 2)
    F = frame()
    out['knob_to_leg_mm'] = round(-(FT + 0.2) - C['leg_t'] - (C['wc'] + hs.TS['kd']/2), 1)
    out['lens_behind_crown_mm'] = round(C['wc'] + C['crown_r'][0] + (C['crown_r'][1] - C['crown_r'][0])*(F['vc'] - F['bb'] - C['brim_t'])/(F['H'] - C['brim_t']) - F['wf'], 1)
    out['above_frame_mm'] = round(F['top'] - FH, 1); out['hat_height_mm'] = round(F['H'], 1)
    out['grams'] = {n: round(mm.volume()*1.24e-3*k, 1) for n, mm, k in (('base', B, 0.9), ('stand', S, 1.0), ('hat', Hf, 0.7))}
    return out

def export(B, S, out='/home/claude/robot/fab/hatcam'):
    os.makedirs(out, exist_ok=True); res = {}
    def save(name, man):
        t = hs.tm(man, world=False); assert t.is_watertight, name; t.export(f'{out}/{name}.stl')
        t2 = trimesh.load(f'{out}/{name}.stl'); res[name] = dict(mm=t.extents.round(1).tolist(), overhang_mm2=hs.overhang_mm2(t), reload_ok=bool(t2.is_watertight))
    m = B.rotate([-90, 0, 0]); b = m.bounding_box(); save('robot-hatcam-base', m.translate([-(b[0] + b[3])/2, -(b[1] + b[4])/2, -b[2]]))   # shelf down, leg up
    m = S.transform(np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]], dtype=float)); b = m.bounding_box()
    save('robot-hatcam-stand', m.translate([-(b[0] + b[3])/2, -(b[1] + b[4])/2, -b[2]]))                                                  # foot down
    save('robot-hatcam-hat', hat_local())                                                                                                  # brim down
    return res

if __name__ == '__main__':
    B, S, Hf, Hp, cam, Sc = base(), stand(), hat_placed(), hat_placed(True), board(), screw()
    out = checks(B, S, Hf, Hp, cam, Sc)
    for k, v in out.items(): print(k, v)
    if 'export' in sys.argv: print('stl', export(B, S))
    if 'page' in sys.argv:
        P = json.load(open('/home/claude/robot/stand2/parts.json')); D, meta = P['parts'], P['meta']
        for k in [k for k in D if k.startswith('optB_')]: del D[k]
        parts = dict(hat=Hf, base=B, stand=S, screw=Sc, **cam)
        for k, v in parts.items(): D['optB_' + k] = h.pack(hs.tm(v, world=False))
        F = frame(); meta['camideas']['B'].update(keys=sorted(parts), lens=[round(float(x), 1) for x in hs.L2W(0.0, F['vc'], F['wf'])],
                                                  above_frame_mm=out['above_frame_mm'])
        json.dump(dict(meta=meta, parts=D), open('/home/claude/robot/stand2/parts.json', 'w')); print('page data saved')
