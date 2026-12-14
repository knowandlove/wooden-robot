"""Review model of the screen frame stack (with the v2 back pieces), lying face down like on the bench."""
import json, numpy as np, trimesh
from shapely.geometry import box as sbox, Point
from shapely.ops import unary_union
from shapely import affinity
import frame as f, frame_v2 as v2, hub_v1 as h
T=2.54
def bk(g): return affinity.scale(g,-1,-1,origin=(0,0))        # front-view shape -> seen from the back, top edge away
P={}
P['lip']=h.pack(h.ext(bk(f.L1),0,T-0.1)); P['pocketA']=h.pack(h.ext(bk(f.L23),T,T-0.1)); P['pocketB']=h.pack(h.ext(bk(f.L23),2*T,T-0.1))
P['boardlayer']=h.pack(h.ext(bk(v2.L4b),3*T,T-0.1)); P['keeper']=h.pack(h.ext(bk(v2.K2),4*T,T-0.1))
P['glass']=h.pack(h.ext(bk(f.rr(164.3,99.2,2)),T+0.1,2*T-0.2))
pcb=unary_union([sbox(-82.5,-54,82.5,54)]+[sbox(sx*71-6 if sx>0 else sx*71-6,sy*54-1 if sy<0 else sy*54-8,sx*71+6,sy*54+8 if sy>0 else sy*54+1) for sx in(-1,1) for sy in(-1,1)])
P['pcb']=h.pack(h.ext(bk(pcb),3*T+0.05,1.6))
ports=[sbox(70,37.5,82.5,51.5),sbox(76,20,82.5,28),sbox(76,7,82.5,15),sbox(77,-4,82,4)]
P['ports']=h.pack(trimesh.util.concatenate([h.ext(bk(p),3*T+1.65,hh) for p,hh in zip(ports,(6.0,2.8,2.8,3.0))]))
P['chip']=h.pack(h.ext(bk(sbox(-12,-8,8,10)),3*T+1.65,1.4))
P['screws']=h.pack(trimesh.util.concatenate([h.ext(bk(Point(p).buffer(3.4,resolution=12)),5*T,1.8) for p in f.F['screws']]))
json.dump(dict(T=T,parts=P),open('/home/claude/robot/face3d/parts.json','w'));print('ok',round(sum(len(x) for x in P.values())/1e6,2),'MB')
