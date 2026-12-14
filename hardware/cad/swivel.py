"""Swivel neck (Jason, 5 Dec): the neck turns in the collar, clicks every 15 degrees, stops at 90 each way.

The screen case hangs on a printed bracket: the case's own bottom middle screw goes through it, and a hidden lip under
the case's bottom edge stops it twisting. The bracket slides down a dovetail on the neck's front and snaps home on two of
Jason's 8 x 3 mm magnets. Parts:
  neck            replaces the keyhole neck; foot with 24 grooves underneath, a stop lug at the back
  bracket         screws to the screen case
  turntable base  glued on the deck inside ring 11; 3 ridges drop into the foot's grooves (gravity clicks)
  turntable ring  glued on top of ring 11; keeps the foot down and carries the two stops
Frames as hub_stand: print X = x, Y = -z, Z = y; screen frame (u, v, w)."""
import math, json, os, numpy as np, trimesh, manifold3d as m3
from shapely.geometry import Point, Polygon
import hub_stand as hs, hub_v1 as h
M = m3.Manifold; CS = m3.CrossSection
hs.setup_back()
FT, FH = hs.FT, hs.FH
SW = dict(base_r=44.0, base_t=2.0, open_r=25.0, open_z=-4.0,
          ridge_h=0.55, ridge_half=0.55, ridge_r=(34.0, 42.0), ridges=3,
          foot_r=43.4, foot_t=3.0, groove_d=0.65, groove_half=0.65, groove_r=(33.5, 42.5), clicks=24,
          ret_r=(33.0, 52.0), ret_rec=44.6, lift=0.3, lip_t=2.0, stop_r=36.5, lug_r=35.5, lug_w=4.0, range=90.0,
          col_r=31.0, bore_r=14.0, bore_z=-10.0,
          bt=5.0, gap=0.2, lip=3.0, lip_d=7.7, lip_u=18.0, plate_u=21.0, plate_top=26.0, relief_v=14.0, relief_d=2.1,
          dt_root=15.0, dt_tip=19.0, dt_d=4.2, dt_cl=0.28, dt_floor=0.3, neck_top_v=20.0,
          cb_d=7.0, hole_d=3.6, under_head=2.5, mag_u=15.0, mag_v=5.0, mag_d=8.3, mag_t=3.2)
S_ = SW
WP = -(FT + S_['gap'])                    # bracket front face (against the case back), frame-local w
WB = WP - S_['bt']                        # bracket back face
WN = WB - S_['gap']                       # neck front face

def H():
    d = hs.DECK_TOP; b1 = d + S_['base_t']; f1 = b1 + S_['foot_t']; rec = f1 + S_['ridge_h'] + S_['lift']
    r1 = rec + S_['lip_t']; top = hs.Y_O + S_['neck_top_v']*hs.c + WN*hs.s
    return dict(deck=d, b1=b1, f0=b1, f1=f1, r0=hs.COLLAR_TOP, rec=rec, r1=r1, lug0=rec + 0.25, lug1=r1 - 0.25, top=top)

def prism_v(poly_uw, v0, v1):
    """Cross-section given in screen-frame (u, w), extruded along v from v0 to v1 (frame-local)."""
    pts = [(u, -w) for u, w in poly_uw]
    a = 0.5*sum(pts[i][0]*pts[(i+1) % len(pts)][1] - pts[(i+1) % len(pts)][0]*pts[i][1] for i in range(len(pts)))
    if a < 0: pts = pts[::-1]
    R = np.array([[1, 0, 0, 0], [0, 0, 1, v0], [0, -1, 0, 0]], dtype=float)   # (x, y, z) -> (u = x, v = z, w = -y)
    return M.extrude(CS([pts]), v1 - v0).transform(R)

def radial_tri(r0, r1, half, hgt, z0, ang):
    """A V-shaped ridge running radially from r0 to r1 at angle ang (deg), base at z0, apex hgt above (print frame).
    Used as the base's ridges and, subtracted from the foot's underside, as its grooves."""
    tri = [(-half, -0.01), (half, -0.01), (0.0, hgt)]
    g = M.extrude(CS([tri]), r1 - r0).transform(np.array([[0, 0, 1, r0], [1, 0, 0, 0], [0, 1, 0, 0]], dtype=float))
    return g.translate([0, 0, z0]).rotate([0, 0, ang])

def dt_half(w, cl=0.0):
    """Dovetail half-width at frame-local depth w: the tongue's own flank (15 mm at the bracket's back face, 19 mm at
    its tip), plus cl for the neck's groove. Same flank slope on both, so the side clearance is cl all the way down."""
    k = (S_['dt_tip'] - S_['dt_root'])/2/S_['dt_d']
    return S_['dt_root']/2 + k*(WB - w) + cl

def neck():
    Hh = H(); R = S_['foot_r']; t = S_['foot_t']
    foot = (M.cylinder(0.4, R - 0.4, R, 192) + M.cylinder(t - 1.0, R, R, 192).translate([0, 0, 0.4])
            + M.cylinder(0.6, R, R - 0.6, 192).translate([0, 0, t - 0.6])).translate([0, 0, Hh['f0']])
    col = M.cylinder(Hh['top'] - Hh['f1'] + 0.01, S_['col_r'], S_['col_r'], 192).translate([0, 0, Hh['f1'] - 0.01])
    lw = S_['lug_w']/2; rise = S_['lug_r'] - S_['col_r']                       # stop lug at the back (+Y), 45 degree underside
    lug = M.hull(M.compose([hs.lbox(-lw, lw, S_['col_r'] - 0.6, S_['lug_r'], Hh['lug0'], Hh['lug1']),
                            hs.lbox(-lw, lw, S_['col_r'] - 0.6, S_['col_r'], Hh['lug0'] - rise - 0.4, Hh['lug0'] - rise)]))
    lug = lug ^ hs.lbox(-lw - 1, lw + 1, 20, 40, Hh['f0'] + 0.5, Hh['lug1'] + 1)
    body = foot + col + lug
    body = body - hs.P(hs.lbox(-150, 150, -400, 400, WN, 300))                    # flat front, parallel to the case back
    gd = S_['dt_d'] + S_['dt_floor']; wo, wf = WN + 1.0, WN - gd           # plain trapezoid: no corner on the face plane
    groove = prism_v([(-dt_half(wo, S_['dt_cl']), wo), (dt_half(wo, S_['dt_cl']), wo),
                      (dt_half(wf, S_['dt_cl']), wf), (-dt_half(wf, S_['dt_cl']), wf)], -S_['lip'], 120)
    body = body - hs.P(groove)
    mag = M.cylinder(S_['mag_t'] + 0.01, S_['mag_d']/2, S_['mag_d']/2, 40).translate([S_['mag_u'], S_['mag_v'], WN - S_['mag_t']])
    body = body - hs.P(mag)
    body = body - M.cylinder(400, S_['bore_r'], S_['bore_r'], 96).translate([0, -S_['bore_z'], Hh['f0'] - 50])
    cut = [radial_tri(S_['groove_r'][0], S_['groove_r'][1], S_['groove_half'], S_['groove_d'], Hh['f0'], k*360/S_['clicks'])
           for k in range(S_['clicks'])]
    return body - M.batch_boolean(cut, m3.OpType.Add)

def base():
    Hh = H(); R = S_['base_r']; t = S_['base_t']
    b = (M.cylinder(0.4, R - 0.4, R, 192) + M.cylinder(t - 0.4, R, R, 192).translate([0, 0, 0.4])).translate([0, 0, Hh['deck']])
    b = b - M.cylinder(t + 2, S_['open_r'], S_['open_r'], 96).translate([0, -S_['open_z'], Hh['deck'] - 1])
    ridges = [radial_tri(S_['ridge_r'][0], S_['ridge_r'][1], S_['ridge_half'], S_['ridge_h'], Hh['b1'], k*360/S_['ridges'] - 90)
              for k in range(S_['ridges'])]
    return b + M.batch_boolean(ridges, m3.OpType.Add)

def ring():
    Hh = H(); r0, r1 = S_['ret_r']; hh = Hh['r1'] - Hh['r0']
    body = (M.cylinder(hh - 1.0, r1, r1, 192) + M.cylinder(1.0, r1, r1 - 1.0, 192).translate([0, 0, hh - 1.0])).translate([0, 0, Hh['r0']])
    body = body - M.cylinder(hh + 2, r0, r0, 192).translate([0, 0, Hh['r0'] - 1])
    body = body - M.cylinder(Hh['rec'] - Hh['r0'] + 0.01, S_['ret_rec'], S_['ret_rec'], 192).translate([0, 0, Hh['r0'] - 0.01])
    half = S_['range'] + math.degrees(math.asin(S_['lug_w']/2/S_['lug_r'])) + 1.5
    wedge = Polygon([(0, 0)] + [(80*math.cos(math.radians(90 + a)), 80*math.sin(math.radians(90 + a)))
                                for a in np.linspace(-half, half, 61)])
    sector = (Point(0, 0).buffer(S_['stop_r'], 256) - Point(0, 0).buffer(r0 - 0.1, 256)) & wedge
    body = body - M.extrude(hs.cs_from(sector), hh + 2).translate([0, 0, Hh['r0'] - 1])
    body = body - M.cylinder(0.8, 1.2, 1.2, 24).translate([0, -(S_['ret_rec'] + r1)/2, Hh['r1'] - 0.79])     # dot marks the front
    return body, half

def bracket():
    """Frame-local (screen frame)."""
    s_ = S_; pl = M.extrude(hs.rrect(2*s_['plate_u'], s_['plate_top'] + s_['lip'], 5.0), s_['bt']).translate([0, (s_['plate_top'] - s_['lip'])/2, WB])
    pl = pl - hs.lbox(-30, 30, s_['relief_v'], s_['plate_top'] + 1, WP - s_['relief_d'], WP + 0.1)     # clear of the display board
    lip = hs.lbox(-s_['lip_u'], s_['lip_u'], -s_['lip'], 0.0, WP - 0.5, WP + s_['lip_d'])               # hidden shelf under the case
    wi, wt = WB + 0.5, WB - s_['dt_d']                                         # starts inside the plate
    tongue = prism_v([(-dt_half(wi), wi), (dt_half(wi), wi), (dt_half(wt), wt), (-dt_half(wt), wt)], -s_['lip'], s_['plate_top'])
    b = pl + lip + tongue
    b = b - M.cylinder(30, s_['hole_d']/2, s_['hole_d']/2, 32).translate([0, hs.SCREW_V, WP - 25])
    b = b - M.cylinder(20, s_['cb_d']/2, s_['cb_d']/2, 48).translate([0, hs.SCREW_V, WP - s_['under_head'] - 20])
    b = b - M.cylinder(s_['mag_t'] + 0.01, s_['mag_d']/2, s_['mag_d']/2, 40).translate([s_['mag_u'], s_['mag_v'], WB - 0.01])
    return b

def rotZ(man, deg): return man.rotate([0, 0, deg])

def checks(N, Bk, B, Rg, half):
    out = {}
    for n, mm in (('neck', N), ('bracket', Bk), ('base', B), ('ring', Rg)):
        assert mm.status() == m3.Error.NoError, n; out[n + '_genus'] = mm.genus()
    BkP = hs.P(Bk)
    out['bracket_vs_neck_mm3'] = round((BkP ^ N).volume(), 3)
    out['bracket_vs_case_mm3'] = round((Bk ^ hs.frame_layers()).volume(), 3)
    out['ring_vs_neck_mm3'] = round((Rg ^ N).volume(), 3); out['base_vs_neck_mm3'] = round((B ^ N).volume(), 3)
    out['ring_vs_base_mm3'] = round((Rg ^ B).volume(), 3)
    out['lug_hits_stop_at'] = None
    for a in np.arange(80.0, 100.1, 0.5):
        if (rotZ(N, a) ^ Rg).volume() > 0.01: out['lug_hits_stop_at'] = float(a); break
    out['clear_at_90'] = round((rotZ(N, 90) ^ Rg).volume() + (rotZ(N, -90) ^ Rg).volume(), 3)
    out['clicks_seat_mm3'] = round(max((rotZ(N, k*15.0) ^ B).volume() for k in range(-6, 7)), 3)
    out['between_clicks_mm3'] = round((rotZ(N, 7.5) ^ B).volume(), 2)               # > 0: the neck rides up between clicks
    Hh = H(); out['retainer_height_above_collar_mm'] = round(Hh['r1'] - Hh['r0'], 2)
    out['neck_top_y'] = round(Hh['top'], 1)
    out['groove_wall_to_bore_mm'] = round(min(hs.Z_O - v*hs.s + (WN - S_['dt_d'] - S_['dt_floor'])*hs.c for v in (-3, 8, 20))
                                          - (S_['bore_z'] + S_['bore_r']), 1)
    out['stop_half_angle'] = round(half, 1)
    out['dovetail_side_gap_mm'] = round(dt_half(WN, S_['dt_cl']) - dt_half(WN), 2)
    out['shelf_setback_mm'] = round(FT + S_['gap'] - S_['lip_d'], 1)          # lip front, measured back from the face
    st = hs.stability(N, 'fc'); out['tip_push_N'] = st['tip_push_N']; out['com'] = st['com']
    out['grams'] = {n: round(mm.volume()*1.24e-3*k, 1) for n, mm, k in (('neck', N, 0.5), ('bracket', Bk, 0.8), ('base', B, 0.9), ('ring', Rg, 0.8))}
    return out

# ---------------- camera mount (Jason, 5 Dec): for v1 the Facecam sits on a small black shelf on the screen's top edge -------
# The leg down the back takes the case's own top middle screw; the printed thumbscrew comes up through the slot into the
# Facecam's tripod thread. No front lip: from the front it is just the camera on the frame. Tilted with the screen.
CM = dict(pu=35.0, front=-1.0, back=-55.0, t=3.0, r=5.0, ch=0.6, gap=0.1,
          leg_u=16.0, leg_d=17.0, leg_t=3.0, leg_r=3.0, hole_d=3.6, cb_d=7.0, under_head=1.5, cam_front=0.0)
TOP_SCREW_V = FH/2 + 62.0

def cam_frame():
    v0 = FH + CM['gap']; vb = v0 + CM['t']
    return dict(v0=v0, vb=vb, vt=vb + hs.FC['h'], wf=CM['cam_front'], lens_v=vb + hs.FC['h']/2)

def rrect_uw(uh, w0, w1, r, n=12):
    """Rounded rectangle in (u, w): u from -uh to uh, w from w0 (back) to w1 (front)."""
    pts = []
    for cu, cw, a0 in ((uh - r, w1 - r, 0), (-uh + r, w1 - r, 90), (-uh + r, w0 + r, 180), (uh - r, w0 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90*k/n); pts.append((cu + r*math.cos(a), cw + r*math.sin(a)))
    return pts

def cam_mount():
    """Frame-local."""
    F = cam_frame(); c = CM; ch = c['ch']; v0, v1 = F['v0'], F['v0'] + c['t']
    def slab(i, va, vb_): return prism_v(rrect_uw(c['pu'] - i, c['back'] + i, c['front'] - i, c['r'] - i), va, vb_)
    plat = M.hull(M.compose([slab(ch, v0, v0 + 0.01), slab(0, v0 + ch, v1 - ch), slab(ch, v1 - 0.01, v1)]))
    wl = -(FT + 0.2); lh = c['leg_d'] + c['t']                       # leg against the case back; top corners hide in the shelf
    leg = M.extrude(hs.rrect(2*c['leg_u'], lh, c['leg_r']), c['leg_t']).translate([0, v1 - lh/2, wl - c['leg_t']])
    body = plat + leg
    body = body - M.cylinder(20, c['hole_d']/2, c['hole_d']/2, 32).translate([0, TOP_SCREW_V, wl - 10])
    body = body - M.cylinder(10, c['cb_d']/2, c['cb_d']/2, 48).translate([0, TOP_SCREW_V, wl - c['under_head'] - 10])
    ws, t_ = F['wf'] - hs.FC['screw'][1], hs.FC['screw_tol']          # thumbscrew slot, along the depth
    body = body - M.hull(M.compose([hs.lbox_cyl_v(0.0, v0 - 0.1, v1 + 0.1, w, hs.POD['slot_r']) for w in (ws - t_, ws + t_)]))
    return body

def cam_parts():
    """Review only: the Facecam, thumbscrew and hat moved from the pod onto the mount (frame-local)."""
    G = hs.pod_frame(); F = cam_frame(); dv, dw = F['vb'] - G['vb'], F['wf'] - G['wcam']
    fc = {k: v.translate([0, dv, dw]) for k, v in hs.facecam_in_pod().items()}
    screw = hs.screw_placed().translate([0, F['v0'] - G['v0'], dw])
    hat = hs.tophat().translate([0, F['vt'] - G['v1'], F['wf'] - G['wf']])
    return fc, screw, hat

def mount_checks(Mn):
    fc, screw, hat = cam_parts(); out = {}
    assert Mn.status() == m3.Error.NoError; out['mount_genus'] = Mn.genus()
    out['mount_vs_case_mm3'] = round((Mn ^ hs.frame_layers()).volume(), 3)
    out['mount_vs_camera_mm3'] = round((Mn ^ fc['body']).volume(), 3)
    out['hat_vs_camera_mm3'] = round((hat ^ fc['body']).volume(), 3)
    t_ = hs.FC['screw_tol']
    out['thumbscrew_vs_mount_mm3'] = round(max((Mn ^ screw.translate([0, 0, d])).volume() for d in (-t_, 0.0, t_)), 3)
    wl = -(FT + 0.2) - CM['leg_t']; F = cam_frame(); kw = F['wf'] - hs.FC['screw'][1] + t_   # knob at the slot's front end
    out['knob_to_leg_mm'] = round(wl - (kw + hs.TS['kd']/2), 1)
    out['mount_g'] = round(Mn.volume()*1.24e-3*0.9, 1)
    b = Mn.bounding_box(); out['mount_mm'] = [round(b[3] - b[0]), round(b[5] - b[2]), round(b[4] - b[1])]
    return out

def payload_swivel():
    D, meta, S_old = hs.payload_back()
    N = neck(); Bk = bracket(); B = base(); Rg, half = ring()
    info = meta['info']; info.update(checks(N, Bk, B, Rg, half))
    D['stand'] = h.pack(hs.tm(N)); D['bracket'] = h.pack(hs.tm(Bk, world=False))
    D['tbase'] = h.pack(hs.tm(B)); D['tring'] = h.pack(hs.tm(Rg))
    import frame as f                                                     # bottom middle screw holds the bracket, top middle the camera mount
    hw = {(0, -62.0): WP - S_['under_head'] - 2.4, (0, 62.0): -(FT + 0.2) - CM['under_head'] - 2.4}
    heads = [M.cylinder(2.4, 3.0, 3.0, 24).translate([x, y + FH/2, hw.get((x, y), -FT - 2.4)]) for x, y in f.F['screws']]
    D['screws'] = h.pack(hs.tm(M.batch_boolean(heads, m3.OpType.Add), world=False))
    meta['turn'] = dict(range=S_['range'], step=360.0/S_['clicks'])
    Mn = cam_mount(); fc, screw, hat = cam_parts(); info.update(mount_checks(Mn))       # v1 camera: on the mount, no pod
    D['pod'] = h.pack(hs.tm(Mn, world=False)); D['screw'] = h.pack(hs.tm(screw, world=False)); D['hat'] = h.pack(hs.tm(hat, world=False))
    for k, v in fc.items(): D['fc_' + k] = h.pack(hs.tm(v, world=False))
    def top_y(m): V = np.array(m.to_mesh().vert_properties)[:, :3]; return round(float((hs.Y_O + V[:, 1]*hs.c + V[:, 2]*hs.s).max()), 1)
    info['height_with_hat_mm'] = top_y(hat); info['total_height_mm'] = top_y(fc['body'])
    meta['fcam'] = hs.L2W(0, cam_frame()['lens_v'], -18).round(1).tolist()
    Hh = H(); meta['tparts'] = dict(base_y=Hh['deck'], ring_y=Hh['r0'])
    return D, meta, (N, Bk, B, Rg, Mn)

def export_swivel(parts, out='/home/claude/robot/fab/swivel-held'):
    """Print files, held until Jason signs off."""
    N, Bk, B, Rg = parts[:4]; os.makedirs(out, exist_ok=True); res = {}
    def save(name, man):
        t = hs.tm(man, world=False); assert t.is_watertight, name; t.export(f'{out}/{name}.stl')
        res[name] = dict(mm=t.extents.round(1).tolist(), overhang_mm2=hs.overhang_mm2(t))
    b = N.bounding_box(); save('robot-swivel-neck', N.translate([0, 0, -b[2]]))                         # foot on the bed
    bk = Bk.transform(np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]], dtype=float)); bb = bk.bounding_box()
    save('robot-screen-bracket', bk.translate([-bb[0], -bb[1], -bb[2]]))                                   # lip on the bed
    bb = B.bounding_box(); save('robot-turntable-base', B.translate([0, 0, -bb[2]]))
    rg = Rg.rotate([180, 0, 0]); bb = rg.bounding_box(); save('robot-turntable-ring', rg.translate([0, 0, -bb[2]]))  # top on the bed
    return res

def export_mount(Mn, out='/home/claude/robot/fab/cam-mount-held'):
    """Shelf face down on the bed, leg pointing up: no supports. Held until Jason signs off."""
    os.makedirs(out, exist_ok=True); m = Mn.rotate([-90, 0, 0]); b = m.bounding_box()
    t = hs.tm(m.translate([-(b[0] + b[3])/2, -(b[1] + b[4])/2, -b[2]]), world=False); assert t.is_watertight
    t.export(f'{out}/robot-camera-mount.stl'); t2 = trimesh.load(f'{out}/robot-camera-mount.stl')
    return dict(mm=t.extents.round(1).tolist(), overhang_mm2=hs.overhang_mm2(t), reload_watertight=bool(t2.is_watertight))

if __name__ == '__main__':
    D, meta, parts = payload_swivel()
    for k in ('bracket_vs_neck_mm3', 'bracket_vs_case_mm3', 'ring_vs_neck_mm3', 'base_vs_neck_mm3', 'ring_vs_base_mm3',
              'lug_hits_stop_at', 'clear_at_90', 'clicks_seat_mm3', 'between_clicks_mm3', 'retainer_height_above_collar_mm',
              'neck_top_y', 'groove_wall_to_bore_mm', 'stop_half_angle', 'tip_push_N', 'com', 'grams', 'total_height_mm',
              'height_with_hat_mm'):
        print(k, meta['info'].get(k))
    print('genus', {k: meta['info'][k] for k in meta['info'] if k.endswith('_genus')})
    print('stl', export_swivel(parts))
    print('mount', {k: meta['info'][k] for k in meta['info'] if k.startswith(('mount', 'hat_vs', 'thumbscrew', 'knob'))},
          'heights', meta['info']['total_height_mm'], meta['info']['height_with_hat_mm'], export_mount(parts[4]))
    json.dump(dict(meta=meta, parts=D), open('/home/claude/robot/stand2/parts.json', 'w'))
    print('payload MB', round(sum(len(v) for v in D.values())/1e6, 2))
