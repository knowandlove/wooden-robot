"""Scene data for the cables-outside motor neck (neck2.py, TAIL = 1): parts in the neck's frame (X right, Y back, Z up)."""
import sys, json, math
sys.argv = ['x']
import numpy as np, manifold3d as m3
import neck2 as n, hub_stand as hs, hub_v1 as h, swivel as sw, caseb as c, caseb_wood as w
M = m3.Manifold
def pk(man): return h.pack(hs.tm(man, world=False))
P = {}
P['lower'] = pk(n.lower_neck()); P['upper'] = pk(n.upper_neck()); P['cap'] = pk(n.stem_cap()); P['ring'] = pk(n.nf.ring())
wood = n.nf.top3() ^ n.cyl(72.0, 40.0, 70.0, seg=160); P['wood'] = pk(wood)
sv = n.servo(n.SB, n.TAIL)
P['motor'] = pk(sv['body'] + sv['boss'] + sv['idler']); P['ports'] = pk(sv['ports']); P['horn'] = pk(sv['horn'])
P['bracket'] = pk(hs.P(sw.bracket()))
mag = M.cylinder(sw.S_['mag_t'], sw.S_['mag_d']/2 - 0.15, sw.S_['mag_d']/2 - 0.15, 40).translate([sw.S_['mag_u'], sw.S_['mag_v'], sw.WN - sw.S_['mag_t']]); P['magnet'] = pk(hs.P(mag))
def screwz(x, y, z_tip, length, head_d, down=True):
    sh = n.cyl(0.9 if length < 7 else 1.45, z_tip, z_tip + length, x, y, 16) if not down else n.cyl(1.0, z_tip - length, z_tip, x, y, 16)
    return sh
scr = []
for sx in (-1, 1):
    for yy in (8.3, 29.0):
        x = sx*n.SV['hole_dx']/2; scr += [n.cyl(1.0, n.Y_UNDER - 8.0, n.Y_UNDER - 2.0, x, yy, 16), n.cyl(1.9, n.Y_UNDER - 9.6, n.Y_UNDER - 8.0, x, yy, 20)]
P['m2'] = pk(M.batch_boolean(scr, m3.OpType.Add))
r = n.SV['pcd']/2/math.sqrt(2); zt = n.Z_S + n.NK['hub_t']; b3 = []
for sx in (-1, 1):
    for sy in (-1, 1): b3 += [n.cyl(1.45, zt, zt + 6.0, sx*r, sy*r, 16), n.cyl(2.75, zt + 6.0, zt + 8.0, sx*r, sy*r, 20)]
P['m3'] = pk(M.batch_boolean(b3, m3.OpType.Add))
case, Bk = n.head_wood(); P['head'] = pk(case)
cable = M.batch_boolean([n.cyl(1.6, n.Y_UNDER - 25.0, n.SB + 4.0, 0.0, n.pocket_box(0, 1)[3] + 6.0, 16)], m3.OpType.Add); P['cable'] = pk(cable)
meta = dict(SB=n.SB, Z_S=n.Z_S, Y_LID=n.Y_LID, Y_TOP=n.Y_TOP, Y_UNDER=n.Y_UNDER, Y_RING=n.Y_RING, tail_y=n.pocket_box(0, 1)[3], stem_y=n.NF['stem_y'], top=sw.H()['top'])
json.dump(dict(parts=P, meta=meta), open('/home/claude/robot/stand2/neck/neck_r.json', 'w')); print('ok', {k: len(v) for k, v in P.items()})
