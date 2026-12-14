"""Hat cam on the all-wood case B (Jason picked it, 9 Dec 2026). Stand, hat, thumbscrew and Arducam board are the 6 Dec parts,
unchanged (cad/hatcam.py); only the BASE is new. The old base hung on the old case's top-middle screw, which is gone.
The new base is a saddle: the wood back (layer 8) stands 4.5 mm above the other layers, and the base straddles that edge:
a pad in front of it resting on layers 1 to 7, a leg behind it down the back. Gravity holds it; a strip of double-sided tape
on the leg stops it sliding sideways. Frame-local coordinates as hub_stand."""
import sys, json, os, numpy as np, manifold3d as m3, trimesh
import hub_stand as hs, hub_v1 as h, swivel as sw, hatcam as hc, caseb as c, caseb_wood as w
M = m3.Manifold; T = h.T
TOP7 = c.CY + c.B['h']/2                       # 138.5: top edge of layers 1 to 7
TOP8 = c.CY + c.B['h']/2 + c.B['grow']         # 143.0: top edge of the back
W8F, W8B = -hs.FT, -hs.FT - T                  # the back's front and back faces: -12.7, -15.24
hc.FH = TOP8                                   # the old parts now stand on the back's top edge
SB = dict(cl=0.25, leg_t=3.0, leg_d=26.0, leg_u=16.0, pad_u=20.0)
def base():
    F = hc.frame(); C = hc.C; ch = C['ch']; v0, v1 = F['v0'], F['v1']
    def slab(i, va, vb_): return sw.prism_v(sw.rrect_uw(C['bu'] - i, C['bback'] + i, C['bfront'] - i, C['br'] - i), va, vb_)
    plat = M.hull(M.compose([slab(ch, v0, v0 + 0.01), slab(0, v0 + ch, v1 - ch), slab(ch, v1 - 0.01, v1)]))
    pad = hs.lbox(-SB['pad_u'], SB['pad_u'], TOP7 + 0.1, v0 + 0.5, W8F + SB['cl'], C['bfront'] - 1.0)
    leg = hs.lbox(-SB['leg_u'], SB['leg_u'], TOP8 - SB['leg_d'], v0 + 0.5, W8B - SB['cl'] - SB['leg_t'], W8B - SB['cl'])
    b = plat + pad + leg
    b = b - hs.lbox_cyl_v(0.0, v0 - 1, v1 + 1, C['wc'], C['ts_hole']/2)
    b = b - hs.lbox_cyl_v(0.0, v0 - hs.TS['kh'] - 1.5, v0 + 0.01, C['wc'], hs.TS['kd']/2 + 0.8)      # window in the leg: room for the thumbscrew's knob
    b = b - M.hull(M.compose([hs.lbox_cyl_v(0.0, v0 - 1, v1 + 1, C['cable_w'], C['cable_d']/2), hs.lbox_cyl_v(0.0, v0 - 1, v1 + 1, C['bback'] - 6, C['cable_d']/2)]))
    return b
def head(): return M.batch_boolean([c.ext(g, T*(1 - i), T*(2 - i)) for i, (nm, g) in enumerate(w.PIECES)], m3.OpType.Add)
def parts():
    cam = hc.board(); return dict(base=base(), stand=hc.stand(), hat=hc.hat_placed(), screw=hc.screw(), pcb=cam['pcb'], holder=cam['holder'], lens=cam['lens'])
def checks():
    P = parts(); Hd = head(); Br = sw.bracket(); out = {}
    for k, v in P.items(): out[k + '_vs_head'] = round((v ^ Hd).volume(), 2)
    out['base_vs_stand'] = round((P['base'] ^ P['stand']).volume(), 2); out['base_vs_hat'] = round((P['base'] ^ P['hat']).volume(), 2)
    out['screw_vs_base'] = round((P['screw'] ^ P['base']).volume(), 2); out['base_one_body'] = len(P['base'].decompose())
    out['knob_to_leg_mm'] = round((W8B - SB['cl'] - SB['leg_t']) - (hc.C['wc'] + hs.TS['kd']/2), 1)
    import neck2 as n
    allp = M.batch_boolean(list(P.values()), m3.OpType.Add); rig = hs.P(allp)
    fixed = n.lower_neck() + n.stem_cap() + n.nf.ring() + n.nf.top3() + n.yoga()
    out['turning_vs_fixed'] = round(max((n.rot(rig, a) ^ fixed).volume() for a in range(-95, 96, 5)), 2); out['vs_turning_neck'] = round((rig ^ n.upper_neck()).volume(), 2)
    F = hc.frame(); out['top_above_head_mm'] = round(F['top'] - TOP8, 1); out['lens_height_v'] = round(F['vc'], 1)
    V = np.array(hs.P(allp).to_mesh().vert_properties)[:, :3]; out['highest_point_mm'] = round(float(V[:, 2].max()), 1); out['furthest_back_of_neck_axis_mm'] = round(float(V[:, 1].max()), 1)
    out['grams'] = round(sum(P[k].volume() for k in ('base', 'stand', 'hat', 'screw'))*1.24e-3*0.8, 0)
    return out
def export():
    B = base(); best = None
    for ang in (90, -90):
        m = B.rotate([ang, 0, 0]); b = m.bounding_box(); m = m.translate([-(b[0] + b[3])/2, -(b[1] + b[4])/2, -b[2]]); t = hs.tm(m, world=False); oh = hs.overhang_mm2(t)
        if best is None or oh < best[0]: best = (oh, t)
    p = '/home/claude/robot/fab/hatcam-b/hatcam-base-b-print.stl'; best[1].export(p); r = trimesh.load(p)
    return dict(watertight=bool(r.is_watertight), bodies=len(r.split(only_watertight=False)), size=[round(float(x), 1) for x in r.extents], grams=round(float(r.volume)*1.24e-3, 1), overhang_mm2=best[0])
if __name__ == '__main__':
    print(json.dumps(checks())); print(json.dumps(export()))
