"""Three cradle ideas that tie the Yoga and the collar into one piece. Review model only. Port and vent positions are approximate."""
import json, math, numpy as np, trimesh
from shapely.geometry import Point, box as sbox
from shapely.ops import unary_union
from shapely import affinity
import hub_v1 as h
T=2.54; YH=48.6
def ann(ro,ri): return Point(0,0).buffer(ro,resolution=64)-Point(0,0).buffer(ri,resolution=64)
ANG=[50,-50,125,-125]                                   # degrees from the front (+z); rear pair kept clear of the back ports
def posts(r0,r1,w): return unary_union([affinity.rotate(sbox(-w/2,r0,w/2,r1),-a,origin=(0,0)) for a in ANG])
def cat(*m): return trimesh.util.concatenate(list(m))
V={}
# A: printed, matte black
f=4.0
V['A']=dict(foot=f,shift=f+3.0,black=h.pack(cat(h.ext(ann(68.5,48),0,f),h.ext(ann(68.5,65.6),f,4),h.ext(posts(65.6,68.5,12),f,YH),h.ext(ann(68.5,58),f+YH,3.0))),wood=None)
# B: all wood, fins
f=2*T
V['B']=dict(foot=f,shift=f+T,black=None,wood=h.pack(cat(h.ext(ann(78,48),0,T-0.1),h.ext(ann(78,48),T,T-0.1),h.ext(ann(78,65.7),2*T,T-0.1),h.ext(posts(65.7,76,2*T),f,YH),h.ext(ann(78,50),f+YH,T-0.1))))
# C: hybrid, wood foot + slim black posts
f=2*T
V['C']=dict(foot=f,shift=f+2.0,black=h.pack(cat(h.ext(posts(65.6,68.5,12),f,YH),h.ext(ann(68.5,58),f+YH,2.0))),wood=h.pack(cat(h.ext(ann(71.5,48),0,T-0.1),h.ext(ann(71.5,48),T,T-0.1),h.ext(ann(71.5,65.7),2*T,T-0.1))))
# rough port markers on the Yoga (from Jason's photo of the back; positions approximate)
def arc(x,w,hh,y,back=True):
    z=-math.sqrt(65**2-x*x)-0.3 if back else None
    b=trimesh.creation.box((w,hh,1.2)); b.apply_translation((x,y,z)); return b
ports=cat(arc(-28,14,12,20),arc(0,15,6,24),arc(-2,9,4,13),arc(16,9,4,24),arc(30,12,5,24))
side=trimesh.creation.box((1.2,5,10)); side.apply_translation((-65.2,24,0)); btn=trimesh.creation.cylinder(4,1.2); btn.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,[0,1,0])); btn.apply_translation((65.2,24,0))
d=json.load(open('/home/claude/robot/hub/parts.json'))
out=dict(meta=d['meta'],parts=d['parts'],V=V,ports=h.pack(cat(ports,side,btn)))
json.dump(out,open('/home/claude/robot/cradle/parts.json','w'));print('ok',{k:(v['foot'],v['shift']) for k,v in V.items()})
