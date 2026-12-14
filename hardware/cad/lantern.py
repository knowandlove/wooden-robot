"""Lantern base: keep the cut collar, add spaced wood rings around the Yoga underneath it. Review model only."""
import json, math, trimesh
from shapely.geometry import Point, box as sbox
from shapely.ops import unary_union
import hub_v1 as h
T=2.54; YH=48.6; FOOT=2*T; PITCH=12.0
RING_RO=[77.0,80.0,80.0,78.0]; RI=66.5; ROD_R=72.0; ANG=[50,-50,125,-125]
def ann(ro,ri): return Point(0,0).buffer(ro,resolution=64)-Point(0,0).buffer(ri,resolution=64)
rods=[(ROD_R*math.sin(math.radians(a)),ROD_R*math.cos(math.radians(a))) for a in ANG]
holes=unary_union([Point(p).buffer(3.3,resolution=16) for p in rods])
back=sbox(-38,-200,38,-40)                                   # open at the back for the ports and cables
wood=[h.ext(ann(74,48)-holes,0,T-0.1),h.ext(ann(74,48)-holes,T,T-0.1)]
ys=[FOOT+8+PITCH*i for i in range(4)]
for y,ro in zip(ys,RING_RO): wood.append(h.ext(ann(ro,RI)-back-holes,y-T/2,T-0.1))
wood.append(h.ext(ann(76,50)-holes,FOOT+YH,T-0.1))            # adapter ring: glues under collar ring 1, takes the rod nuts
metal=[]
for (x,z) in rods:
    c=trimesh.creation.cylinder(3.1,FOOT+YH+T+6,sections=20);c.apply_transform(trimesh.transformations.rotation_matrix(-math.pi/2,[1,0,0]));c.apply_translation((x,(FOOT+YH+T+6)/2-3,z));metal.append(c)
assert max(ys)+T/2<FOOT+YH-1
d=json.load(open('/home/claude/robot/cradle/parts.json'))
d['V']={'L':dict(foot=FOOT,shift=FOOT+T,black=h.pack(trimesh.util.concatenate(metal)),wood=h.pack(trimesh.util.concatenate(wood)))}
json.dump(d,open('/home/claude/robot/lantern/parts.json','w'));print('ok rings at',ys,'total added height',FOOT+T)
