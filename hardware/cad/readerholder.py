"""Reader holder (Jason asked, 9 Dec 2026): a sleeve that pushes up onto the cartridge cup (liner) from below and carries the
PN532 board upright on its front, antenna toward the cup. The board slides down two grooves by its side edges; the grooves'
blind ends are its stop. A floor under the cup stops the sleeve riding up and closes the cup's two magnet pockets.
Board taken as 42.7 wide x 40.4 tall x 1.6 (published size, NOT measured). Build frame: X = x, Y = -z, Z = y."""
import sys, json, math, numpy as np, manifold3d as m3, trimesh
import hub_stand as hs, hub_v1 as h, pillframe as pf, pilltop as pt, liner as ln
M = m3.Manifold
O = pt.LINER_OUT                                   # liner outside: x0, z0 (back), x1, z1 (front)
RH = dict(cl=0.15, side=1.7, gus=2.6, band=3.0, low_y=12.2, low_x=(16.0, 18.5), floor=1.8, bw=42.7, bh=40.4, bt=1.6, gap=0.15, drop=5.0, edge_cl=0.4, groove_cl=0.15, lap=1.45, rail_front=0.8, top_below=3.2)
ZB0 = O[3] + RH['gap']; ZB1 = ZB0 + RH['bt']       # the board's back and front faces (z)
YB1 = ln.Y_TOP0 - RH['drop']; YB0 = YB1 - RH['bh'] # board top and bottom
Y_SL1 = ln.Y_ROOT - ln.LN['wedge'] - RH['top_below']; Y_FL1 = ln.Y_BOT - 0.13; Y_FL0 = Y_FL1 - RH['floor']
def wb(x0, x1, z0, z1, y0, y1): return pf.wbox(x0, x1, z0, z1, y0, y1)
def reader(): return wb(-RH['bw']/2, RH['bw']/2, ZB0, ZB1, YB0, YB1)
def holder():
    """Printed FRONT DOWN (the two lips on the bed), so every inward step is a 45 degree slope or a short bridge:
    two side walls joined by a floor under the cup (a chevron, so it prints without a long bridge); a small gusset behind each
    back corner of the cup; in front, a lip each side that keeps the board against the cup's front face; a sloped stop under
    the board's two bottom corners. Built as plan shapes (x, z) per height band."""
    from shapely.geometry import Polygon, box as sb
    from shapely.ops import unary_union
    from shapely import affinity
    c = RH['cl']; xs = O[2] + c; xo = xs + RH['side']; zb = O[1] - c; zf = O[3] + c
    zl0 = ZB1 + 0.25; zr1 = zl0 + RH['rail_front']; xi = RH['bw']/2 - RH['lap']; g = RH['gus']; band = RH['band']
    W = sb(xs, zb - g, xo, zr1); G = Polygon([(xs, zb - g), (xs, zb), (xs - g, zb - g)]); C = sb(xs, zf, xo, zr1)
    Lp = sb(xi, zl0, xs + 0.01, zr1)                                                              # lip over the board's side edge
    a0, a1 = RH['low_x']; LL = sb(a0, zl0, a1, zr1); LC = sb(a0, zl0, xs + 0.01, zr1); ST = sb(a0, zf, a1, zl0 + 0.01)   # low lip (inboard, where the frame's rail leaves room), its link to the side lip, and the stop bar under the board
    Fl = Polygon([(xs + 0.01, zf), (xs + 0.01, zb), (-0.01, zb), (-0.01, zb + band), (xs - (zf - zb - band), zb + band)])
    def both(*gs): u = unary_union(gs); return unary_union([u, affinity.scale(u, -1, 1, origin=(0, 0))])
    e = 0.01; yl = RH['low_y']; yt = YB1 - 4.0; yc = yl + 2.3
    bands = [(YB0 - 1.6, YB0, both(LL, ST)), (YB0 - e, yl, both(LL)), (yl - e, yc, both(C, LC)), (yc - e, Y_FL0, both(C, Lp)), (Y_FL0 - e, Y_FL1, both(W, Lp, Fl)),
             (Y_FL1 - e, yt, both(W, G, Lp)), (yt - e, Y_SL1, both(W, G))]
    parts = [M.extrude(hs.cs_from(affinity.scale(gm, 1, -1, origin=(0, 0))), y1 - y0).translate([0, 0, y0]) for y0, y1, gm in bands]      # plan z -> build Y = -z
    return M.batch_boolean(parts, m3.OpType.Add)
def checks():
    Hd = holder(); out = {}
    assert Hd.status() == m3.Error.NoError; out['bodies'] = len(Hd.decompose())
    Yg = M.cylinder(48.6, h.YOGA['R'], h.YOGA['R'], 256); sl = M.batch_boolean(pf.slats(False), m3.OpType.Add)
    for k, o in dict(liner=ln.liner(), frame=pf.frame(), slats=sl, yoga=Yg, wood=ln.top3(), reader=reader(), magnets=ln.magnets(), cartridge=ln.cartridge()).items():
        out['vs_' + k] = round((Hd ^ o).volume(), 3)
    parts = wb(-15.5, 15.5, ZB1, ZB1 + 2.5, YB0 + 2, YB1 - 2); out['reader_parts_vs_frame'] = round((parts ^ pf.frame()).volume(), 3); out['reader_parts_vs_holder'] = round((parts ^ Hd).volume(), 3)
    out['board_y'] = (round(YB0, 1), round(YB1, 1)); out['sleeve_y'] = (round(Y_FL0, 1), round(Y_SL1, 1)); out['grams'] = round(Hd.volume()*1.24e-3, 1)
    V = np.array(Hd.to_mesh().vert_properties)[:, :3]; out['lowest_y'] = round(float(V[:, 2].min()), 1)
    return out
def export():
    m = holder().rotate([90, 0, 0]); b = m.bounding_box(); m = m.translate([-(b[0] + b[3])/2, -(b[1] + b[4])/2, -b[2]])     # front down: the two lips on the bed
    t = hs.tm(m, world=False); p = '/home/claude/robot/fab/reader-holder/reader-holder-print.stl'; t.export(p); r = trimesh.load(p)
    return dict(watertight=bool(r.is_watertight), bodies=len(r.split(only_watertight=False)), size=[round(float(x), 1) for x in r.extents], overhang_mm2=hs.overhang_mm2(r))
if __name__ == '__main__':
    print(json.dumps(checks())); print(json.dumps(export()))
