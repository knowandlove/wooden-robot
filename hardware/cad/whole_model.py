"""Whole robot v1 for the interactive page (9 Dec 2026): every part from the real CAD, in the Yoga's build frame
(X right, Y back, Z up, Yoga axis at the origin). Neck and head files use the neck frame (neck axis at the origin): +40 in Y."""
import sys, json, math, base64
sys.argv = ['x']
import numpy as np, manifold3d as m3
import neckfoot as nf
nf.thread.__defaults__ = (0.0, 96, 0.3)          # display only: a coarser thread mesh (the print files are not touched)
import hub_stand as hs, hub_v1 as h, swivel as sw, pillframe as pf, pilltop as pt, liner as ln, neck2 as n, caseb as c, caseb_wood as w
M = m3.Manifold; T = h.T; DY = -n.ZN                  # 40
def nk(man): return man.translate([0, DY, 0])
PARTS = {}
def add(key, man): PARTS[key] = man
add('yoga', M.cylinder(h.YOGA['H'] - 0.6, h.YOGA['R'], h.YOGA['R'], 160).translate([0, 0, 0.6]))
add('frame', pf.frame()); add('pucks', pf.pucks())
sl = pf.slats(False); add('slatsA', M.batch_boolean(sl[0::2], m3.OpType.Add)); add('slatsB', M.batch_boolean(sl[1::2], m3.OpType.Add))
add('top_lo', pt.solid(pt.layer(True), ln.Y_TOP0, ln.Y_TOP0 + T)); add('top_hi', pt.solid(pt.layer(False), ln.Y_TOP0 + T, ln.Y_TOP))
add('liner', ln.liner()); add('cartridge', ln.cartridge()); add('cart_mag', ln.magnets())
import readerholder as rh
add('reader', rh.reader()); add('rholder', rh.holder())                 # PN532 board in its holder on the cup's front
add('lower', nk(n.lower_neck())); add('cap', nk(n.stem_cap())); add('ring', nk(nf.ring())); add('upper', nk(n.upper_neck()))
sv = n.servo(n.SB, n.TAIL); add('motor', nk(sv['body'] + sv['boss'] + sv['idler'])); add('ports', nk(sv['ports'])); add('horn', nk(sv['horn']))
mag = M.cylinder(sw.S_['mag_t'], sw.S_['mag_d']/2 - 0.15, sw.S_['mag_d']/2 - 0.15, 40).translate([sw.S_['mag_u'], sw.S_['mag_v'], sw.WN - sw.S_['mag_t']])
add('magnet', nk(hs.P(mag))); add('bracket', nk(hs.P(sw.bracket())))
for i, (nm, g) in enumerate(w.PIECES): add(f'L{i+1}', nk(hs.P(c.ext(g, T*(1 - i), T*(2 - i)))))
add('glass', nk(hs.P(c.ext(c.rr(164.3, 99.2, 0.5), -2.54 + 0.05, 2.54 - 0.05))))
from shapely.geometry import box as sbox
from shapely.ops import unary_union
ears = unary_union([c.rr(165.0, 108.0, 0.5)] + [sbox(min(sx*53, sx*82.5), min(sy*55.5, sy*63), max(sx*53, sx*82.5), max(sy*55.5, sy*63)) for sx in (-1, 1) for sy in (-1, 1)])
add('board', nk(hs.P(c.ext(ears, -5.08 + 0.3, -2.54 - 0.1))))
import hatcam_b as hb
for k_, v_ in hb.parts().items(): add('hc_' + k_, nk(hs.P(v_)))
# checks across modules (the new neck against the base it sits in)
chk = {}
for a, b in (('rholder', 'frame'), ('rholder', 'liner'), ('rholder', 'yoga'), ('rholder', 'reader'), ('rholder', 'lower'), ('reader', 'frame'), ('reader', 'liner'), ('reader', 'slatsA'), ('reader', 'slatsB'), ('reader', 'yoga'), ('reader', 'top_lo'), ('lower', 'frame'), ('lower', 'top_lo'), ('lower', 'top_hi'), ('lower', 'liner'), ('ring', 'top_hi'), ('motor', 'frame'), ('lower', 'yoga'), ('cap', 'top_hi')):
    chk[f'{a}_vs_{b}'] = round((PARTS[a] ^ PARTS[b]).volume(), 3)
head = M.batch_boolean([PARTS[f'L{i}'] for i in range(1, 9)] + [PARTS['bracket']], m3.OpType.Add)
fixed = M.batch_boolean([PARTS[k] for k in ('frame', 'slatsA', 'slatsB', 'top_hi', 'cartridge', 'liner')], m3.OpType.Add)
def turn(man, a): return man.translate([0, -DY, 0]).rotate([0, 0, a]).translate([0, DY, 0])
chk['head_turning_vs_base_and_cartridge'] = round(max((turn(head, a) ^ fixed).volume() for a in range(-95, 96, 5)), 3)
V_ = np.array(PARTS['reader'].to_mesh().vert_properties)[:, :3]; chk['reader_box'] = [round(float(v), 1) for v in list(V_.min(0)) + list(V_.max(0))]
print(json.dumps(chk))
def pack(man):
    me = man.to_mesh(); V = np.array(me.vert_properties)[:, :3]; Fc = np.array(me.tri_verts)
    P = V[Fc].reshape(-1, 3); P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1)        # to three.js: x, y up, z front
    q = np.round(P*50).astype(np.int16); assert np.abs(P*50).max() < 32767
    return base64.b64encode(q.tobytes()).decode(), len(Fc)
out = {}; tris = {}
for k, man in PARTS.items(): out[k], tris[k] = pack(man)
json.dump(out, open('/home/claude/robot/stand2/whole/parts.json', 'w'))
print(json.dumps(tris), sum(tris.values()), 'tris', round(sum(len(v) for v in out.values())/1e6, 2), 'MB')
