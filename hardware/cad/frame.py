"""Kit 4a: the face. Front frame block (4 layers) + screen keeper + desk feet. Viewed from the FRONT: +x right, +y up."""
import math
from shapely.geometry import box as sbox, Point
from shapely.ops import unary_union
from shapely import affinity
OUT='/home/claude/robot/fab/kit4a'
F=dict(w=198.0,h=141.0,r=16.0, win=(156.0,88.0,4.0), pocket=(167.0,110.0,0.8), earbay=(167.0,128.0,0.8),
       conn=(-12.0,46.0),
       screws=[(0,62.0),(0,-62.0),(-91.0,0),(91.0,-40.0)], pilot=2.0, clear=3.4)
# As built, 6 Dec 2026: one more 2.54 mm basswood layer glued over L1 (fab/faceboard, option "heavier-bottom").
# Same outline; window 147 x 81.5 r4, centred left-right, 2.25 mm above centre (wood 25.5 sides, 27.5 top, 32 bottom).
# The face is now 2.54 mm further forward (w = +2.54 in frame-local coordinates). Nothing printed touches it.
F['overlay']=dict(t=2.54, win=(147.0,81.5,4.0), win_cy=2.25)
def rr(w,h,r,cx=0,cy=0): return sbox(cx-w/2+r,cy-h/2+r,cx+w/2-r,cy+h/2-r).buffer(r,resolution=24) if r>0 else sbox(cx-w/2,cy-h/2,cx+w/2,cy+h/2)
outer=rr(F['w'],F['h'],F['r']);pocket=rr(*F['pocket'])
earbay=unary_union([pocket]+[sbox(min(sx*52,sx*83.5),min(sy*55,sy*64),max(sx*52,sx*83.5),max(sy*55,sy*64)) for sx in(-1,1) for sy in(-1,1)])
pil=unary_union([Point(p).buffer(F['pilot']/2,resolution=12) for p in F['screws']]);clr=unary_union([Point(p).buffer(F['clear']/2,resolution=12) for p in F['screws']])
L1=outer-rr(*F['win'])                                  # lip: the only layer you see from the front
L23=outer-pocket-pil                                     # glass + panel sit here
L4=outer-earbay-pil                                 # circuit board and its four ears sit here
ph=F['pocket'][1]/2;pw=F['pocket'][0]/2
keep_open=pocket-sbox(-52,ph-5.0,52,ph+1)-sbox(-62,-ph-1,-26,-ph+5.0)-sbox(26,-ph-1,62,-ph+5.0)   # three tongues hold the board in
K=outer-keep_open-sbox(pw-1,F['conn'][0],200,F['conn'][1])-clr                                       # open on the plug side
# desk foot: holds the framed screen leaning back 12 deg
def foot(slot=13.2,depth=24,lean=12):
    body=rr(90,42,6,0,21);s=sbox(-slot/2,0,slot/2,60);s=affinity.rotate(s,lean,origin=(0,0));s=affinity.translate(s,-10,40-depth)
    return body-s
FT=foot()
def svg(name,items,W=300,H=300):
    cut=[];placed=[]
    from shapely import affinity as _af
    for g,dx,dy in items:
        b=g.bounds;assert b[0]+dx>=3 and b[2]+dx<=W-3 and dy-b[3]>=3 and dy-b[1]<=H-3,(name,b,dx,dy)
        pg=_af.translate(_af.scale(g,1,-1,origin=(0,0)),dx,dy)
        for q in placed:
            d=pg.distance(q);assert d>=2.0,(name,'pieces too close:',round(d,2))
        placed.append(pg)
        for p in (list(g.geoms) if g.geom_type=='MultiPolygon' else [g]):
            for ring in list(p.interiors)+[p.exterior]:
                pts=list(ring.coords);cut.append('<path d="M'+' L'.join(f'{x+dx:.3f},{dy-y:.3f}' for x,y in pts[:-1])+' Z"/>')
    open(f'{OUT}/{name}','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">\n<g fill="none" stroke="#ff0000" stroke-width="0.1">\n'+'\n'.join(cut)+'\n</g>\n</svg>\n')
x=104;svg('face-board-1.svg',[(L1,x,75),(L23,x,75+145)])
svg('face-board-2.svg',[(L23,x,75),(L4,x,75+145)])
svg('face-board-3.svg',[(K,x,75),(FT,55,202),(FT,152,202),(FT,55,252),(FT,152,252)])
for n,g in(('lip',L1),('pocket',L23),('board',L4),('keeper',K),('foot',FT)): print(n,g.geom_type,len(g.interiors) if g.geom_type=='Polygon' else [len(p.interiors) for p in g.geoms],round(g.area))
print('board 165x108 | pocket',F['pocket'],'| earbay',F['earbay'],'| win',F['win'])
print('side border',(F['w']-F['pocket'][0])/2,'top border',(F['h']-F['pocket'][1])/2,'lip overlap on glass: sides',(164.3-F['win'][0])/2,'top/bottom',(99.2-F['win'][1])/2)
