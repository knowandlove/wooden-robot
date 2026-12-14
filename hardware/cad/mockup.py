"""Full-size slot-together mockup: side profile, dome disc, screen plate, base disc. 3 boards (or 3 mm cardboard)."""
import math
from shapely.geometry import box as sbox, Point
from shapely.ops import unary_union
from shapely import affinity
from robot import M, disc
OUT='/home/claude/robot/fab/mockup';T=3.2;PIV=172.0;FR=dict(w=197.0,h=132.0,r=16.0,yc=PIV-21,z0=85.0,z1=109.0)
BASE=dict(r=65.0,h=56.0);TT=dict(r=58.0,y1=68.0);CART=dict(y=27.0,t=15.0,out=22.0);ZS=-7.0
def rr(x0,y0,x1,y1,r): return sbox(x0+r,y0+r,x1-r,y1-r).buffer(r,resolution=16)
fy0,fy1=FR['yc']-FR['h']/2,FR['yc']+FR['h']/2
# side profile in (z,y)
spine=unary_union([sbox(-BASE['r'],0,BASE['r'],BASE['h']),sbox(-TT['r'],BASE['h'],TT['r'],TT['y1']+8),
    affinity.translate(disc(M['R']),0,PIV)&sbox(-200,0,FR['z0'],400),sbox(FR['z0']-1,fy0,FR['z1'],fy1),
    sbox(BASE['r']-1,CART['y']-CART['t']/2,BASE['r']+CART['out'],CART['y']+CART['t']/2)])
spine=spine-sbox(0,-1,200,T)                                   # front half sits on the base disc
spine=spine-sbox(-200,PIV-T/2,ZS,PIV+T/2)                      # dome disc slides in from the back
zf=(FR['z0']+FR['z1'])/2;spine=spine-sbox(zf-T/2,FR['yc'],zf+T/2,400)   # screen plate drops in from the top
s_score=[]
for k in range(M['nL']):
    y=(k-(M['nL']-1)/2)*M['pitch']
    for e in(-3,3):
        yy=y+e;h=math.sqrt(max(M['R']**2-yy*yy,0));z1=min(h,FR['z0']-1.5) if fy0<PIV+yy<fy1 else h
        s_score.append(((-h+1.5,PIV+yy),(z1-1.5 if z1==h else z1,PIV+yy)))
s_score=[l for l in s_score if not (abs(l[0][1]-PIV)<T)]
s_score+=[((-BASE['r'],BASE['h']),(BASE['r'],BASE['h'])),((FR['z0'],fy0),(FR['z0'],fy1))]
# dome disc (x,z), screen plate (x,y), base disc (x,z)
dome=(disc(M['R'])&sbox(-200,-200,200,FR['z0']))-sbox(-T/2,ZS,T/2,200)
plate=rr(-FR['w']/2,fy0,FR['w']/2,fy1,FR['r'])-sbox(-T/2,fy0-1,T/2,FR['yc'])
p_score=[rr(-79,FR['yc']-45.5,79,FR['yc']+45.5,4).exterior,Point(-30,FR['yc']).buffer(7).exterior,Point(30,FR['yc']).buffer(7).exterior]
based=disc(BASE['r'])-sbox(-T/2,-200,T/2,0)
def svg(name,items,W=300,H=300):
    cut=[];sc=[]
    for g,lines,rings,dx,dy in items:
        for p in (list(g.geoms) if g.geom_type=='MultiPolygon' else [g]):
            for ring in list(p.interiors)+[p.exterior]:
                pts=list(ring.coords);cut.append('<path d="M'+' L'.join(f'{x+dx:.3f},{dy-y:.3f}' for x,y in pts[:-1])+' Z"/>')
        for (a,b) in lines: sc.append(f'<line x1="{a[0]+dx:.2f}" y1="{dy-a[1]:.2f}" x2="{b[0]+dx:.2f}" y2="{dy-b[1]:.2f}"/>')
        for r_ in rings: sc.append('<path d="M'+' L'.join(f'{x+dx:.3f},{dy-y:.3f}' for x,y in list(r_.coords)[:-1])+' Z"/>')
        b=g.bounds;assert b[0]+dx>=3 and b[2]+dx<=W-3 and dy-b[3]>=3 and dy-b[1]<=H-3,(name,b,dx,dy)
    open(f'{OUT}/{name}','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">\n<g fill="none" stroke="#ff0000" stroke-width="0.1">\n'+'\n'.join(cut)+'\n</g>\n<g fill="none" stroke="#0000ff" stroke-width="0.1">\n'+'\n'.join(sc)+'\n</g>\n</svg>\n')
svg('mockup-board-1-side.svg',[(spine,s_score,[],105,290)])
svg('mockup-board-2-dome.svg',[(dome,[],[],105,90)])
svg('mockup-board-3-screen-and-base.svg',[(plate,[],p_score,104,225),(based,[],[],70,-70+300-5)])
print('spine',[round(v) for v in spine.bounds],spine.geom_type,'dome',[round(v) for v in dome.bounds],'plate',[round(v) for v in plate.bounds],plate.geom_type,based.geom_type)
