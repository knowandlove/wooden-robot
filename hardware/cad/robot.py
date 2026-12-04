"""Half Dome robot - master numbers and part generators (mm). Head frame: x right, y up, z toward the viewer, origin = tilt pivot."""
import math, numpy as np
from shapely.geometry import Point, Polygon, box as sbox
from shapely.ops import unary_union
from shapely import affinity
M=dict(R=100.0, band=22.0, pitch=12.0, gap=6.0, nL=16, clipZ=85.0, slot=12.0,
       rods=[(32.0,-46.0),(-32.0,-46.0),(45.0,33.0),(-45.0,33.0)], rodHole=6.6, boss=8.0, bridge=12.0,
       sheet=304.8, margin=5.0)
def disc(r,c=(0,0),n=180): return Point(c).buffer(r,resolution=n//4)
def layers():
    out=[]
    for k in range(M['nL']):
        y=(k-(M['nL']-1)/2)*M['pitch']; ro=math.sqrt(M['R']**2-y*y); L=dict(n=k+1,y=y,ro=ro,ri=0.0)
        holes=unary_union([disc(M['rodHole']/2,c,48) for c in M['rods']])
        if y>84: L['kind']='cap'; shp=disc(ro)                                   # glued on a centre puck
        elif y>72: L['kind']='top'; shp=disc(ro)-holes                           # solid, carries the nuts
        elif y<-84: L['kind']='foot'; shp=disc(ro)-sbox(-M['slot'],-200,M['slot'],200)
        elif y<-72: L['kind']='split'; shp=disc(ro)-sbox(-M['slot'],-200,M['slot'],200)-holes
        else:
            L['kind']='ring'; L['ri']=ri=ro-M['band']; shp=disc(ro)-disc(ri); add=[]
            for (x,z) in M['rods']:
                r=math.hypot(x,z); add.append(disc(M['boss'],(x,z),64))
                if ri>r:                                                         # bridge out to the ring
                    ux,uz=x/r,z/r; ln=ri+2-r; b=sbox(-M['bridge']/2,0,M['bridge']/2,ln)
                    b=affinity.rotate(b,-math.degrees(math.atan2(ux,uz)),origin=(0,0)); add.append(affinity.translate(b,x,z))
            shp=unary_union([shp]+add)&disc(ro)                                   # bosses never poke outside
            if ro>M['clipZ']: shp=shp&sbox(-200,-200,200,M['clipZ'])              # flat front for the screen frame
            shp=shp-holes
        L['shape']=shp; out.append(L)
    return out
if __name__=='__main__':
    for L in layers():
        g=L['shape']; parts=list(g.geoms) if g.geom_type=='MultiPolygon' else [g]
        print(L['n'],L['kind'],round(L['y']),'ro',round(L['ro'],1),'ri',round(L['ri'],1),'pieces',len(parts),'area',round(g.area),'minwall?',g.is_valid)
