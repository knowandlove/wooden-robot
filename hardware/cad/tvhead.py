"""TV head: the framed screen is the front; behind it, spaced rounded-rectangle rings taper to a solid back cap. Review model only."""
import json, math, numpy as np, trimesh
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from shapely import affinity
import frame as f, frame_v2 as v2, hub_v1 as h
T=2.54; PITCH=T+6.92                     # same printed spacers as the dome
N=9; BAND=15.0; W0,H0,R0=198.0,141.0,16.0
DECK=h.DECK_TOP; SOLE=DECK+T              # ring 11 is replaced by a slotted sole plate; the head stands on it
ZF=52.0; FR_T=5*T                         # frame front face z, frame block thickness
RODS=[(54,18),(-54,18),(54,76),(-54,76)]  # x, height above the head's flat bottom
def outline(t):
    w=W0*(1-0.26*t**2.2); hh=H0*(1-0.24*t**2.2); r=R0+18*t
    g=sbox(-w/2+r,r,w/2-r,hh-r).buffer(r,resolution=24)            # bottom edge stays at 0: flat underside
    return g,w,hh
def ring(t,solid=False):
    g,w,hh=outline(t)
    if solid: shp=g
    else:
        shp=g-g.buffer(-BAND); add=[]
        for (x,y) in RODS:
            cx,cy=0,hh/2; d=math.hypot(x-cx,y-cy); ux,uy=(x-cx)/d,(y-cy)/d
            add+= [Point(x,y).buffer(7.5,resolution=16), LineString([(x,y),(x+ux*60,y+uy*60)]).buffer(5.0)]
        shp=unary_union([shp]+add)&g
    return shp-unary_union([Point(p).buffer(3.3,resolution=12) for p in RODS]),w,hh
def stand(g,z0,t):                       # shape drawn in x,height -> stood up facing +z, front face at z0
    m=h.ext(g,0,t); v=m.vertices; m.vertices=np.stack([v[:,0],v[:,2]*0+0,v[:,1]],1) if False else np.stack([v[:,0],v[:,2]-0+0,v[:,1]],1)
    # h.ext gives (x, up=thickness, plan-y). Re-map: x stays, plan-y -> height, thickness -> depth going back from z0
    m.vertices=np.stack([v[:,0],SOLE+v[:,2],z0-(v[:,1])],1); return m
rings=[];info=[]
for k in range(1,N+1):
    g,w,hh=ring(k/N); assert g.geom_type=='Polygon',k
    rings.append(stand(g,ZF-FR_T-PITCH*k+T/2,T)); info.append((k,round(w),round(hh)))
gcap,wc,hc=ring((N+1)/N,solid=True); cap=stand(gcap,ZF-FR_T-PITCH*(N+1)+T/2,T)
fr=stand(affinity.translate(f.outer-f.rr(*f.F['win']),0,H0/2),ZF,FR_T)
rods=[]
L=PITCH*(N+1)+4
for (x,y) in RODS:
    c=trimesh.creation.cylinder(3.1,L,sections=16); c.apply_translation((x,SOLE+y,ZF-FR_T-6-L/2)); rods.append(c)
sole=h.ext(Point(0,0).buffer(65,resolution=64)-Point(0,-10).buffer(16,resolution=32),DECK,T-0.1)
d=json.load(open('/home/claude/robot/hub/parts.json')); P=d['parts']
out=dict(meta=dict(n=10,SOLE=SOLE,ZF=ZF,H0=H0,depth=round(FR_T+PITCH*(N+1)),top=round(SOLE+H0,1),info=info,cap=(round(wc),round(hc))),
 parts=dict(yoga=P['yoga'],cart=P['cart'],**{f'c{i}':P[f'c{i}'] for i in range(1,11)},sole=h.pack(sole),frame=h.pack(fr),
            rings=h.pack(trimesh.util.concatenate(rings)),cap=h.pack(cap),rods=h.pack(trimesh.util.concatenate(rods))))
json.dump(out,open('/home/claude/robot/tvhead/parts.json','w'));print(out['meta'])
