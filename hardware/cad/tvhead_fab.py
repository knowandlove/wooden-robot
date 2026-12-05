"""Slatted head, production files: 9 rings + back cap + head plate + collar top disc (laser), neck (print).
Ring coords: x across, y up from the head's flat bottom. Signed off by Jason 4 Dec 2026 ('ok lets do it! I like it!')."""
import math, numpy as np, trimesh, manifold3d as m3
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from shapely import affinity
import frame as f, tvhead as tv
T=2.54; N=tv.N; BAND=tv.BAND; RODS=tv.RODS; H0=tv.H0
TAB=(16.0,28.0,T)                         # tabs under each ring drop into slots in the head plate
FRAME_SCREWS=[(x,y+H0/2) for x,y in f.F['screws']]
SPARE_TOP=[(x,62.0+H0/2) for x in (-44.0,44.0)]       # spare holes: the camera strip will sit where the top frame screw is now, so that screw moves left or right
NECK=dict(od=62.0,bore=28.0,h=30.0,pcd=25.0,ang=(90,210,330),ins_d=4.0,ins_h=6.5)   # M3 heat-set inserts, both ends
def zfront(k): return tv.ZF-tv.FR_T-tv.PITCH*k+T/2          # front face of ring k (k=10 is the cap)
def piece(k):
    g,w,hh=tv.ring(k/N,solid=(k==N+1))
    tabs=unary_union([sbox(s*TAB[0] if s>0 else s*TAB[1],-TAB[2],s*TAB[1] if s>0 else s*TAB[0],0.3) for s in(-1,1)])
    g=unary_union([g,tabs])
    if k==1: g=g-unary_union([Point(p).buffer(1.7,resolution=12) for p in FRAME_SCREWS+SPARE_TOP])       # screws on to the screen frame (+2 spares for the camera frame)
    zc=zfront(k)-T/2
    if abs(zc)<14 and k<=N: g=g-sbox(-15,-5,15,BAND+0.01)                                       # cable gap over the neck bore
    assert g.is_valid and g.geom_type=='Polygon',(k,g.geom_type)
    return g,w,hh
PIECES={k:piece(k) for k in range(1,N+2)}
# head plate (plan: x, z) and the collar's new top disc
ZP=(-60.0,52.0)
scr=[(NECK['pcd']*math.cos(math.radians(a)),NECK['pcd']*math.sin(math.radians(a))) for a in NECK['ang']]    # (x,z): one toward the front, two toward the back
slots=[]
for k in range(1,N+2):
    zf=zfront(k)
    for s in(-1,1): slots.append(sbox(min(s*TAB[0],s*TAB[1])-0.15,zf-T-0.08,max(s*TAB[0],s*TAB[1])+0.15,zf+0.08))
plate=sbox(-50+8,ZP[0]+8,50-8,ZP[1]-8).buffer(8,resolution=16)-unary_union(slots)-Point(0,0).buffer(NECK['bore']/2,resolution=32)-unary_union([Point(p).buffer(1.7,resolution=12) for p in scr])
disc=Point(0,0).buffer(65,resolution=96)-Point(0,-10).buffer(16,resolution=32)-unary_union([Point(p).buffer(1.7,resolution=12) for p in scr])
assert plate.geom_type=='Polygon' and disc.geom_type=='Polygon'
for p in scr:
    assert Point(p).distance(Point(0,-10))-16-1.7>=3.0,('neck screw too close to the cable hole',p)
    for k in range(1,N+2): assert not (zfront(k)-T-2.8<p[1]<zfront(k)+2.8),('neck screw under ring',k,p)
for s in slots: assert plate.envelope.buffer(-2).contains(s),'slot too near the plate edge'
# ---------- cut sheets ----------
SEG={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abfgcd'}
def digits(txt,cx,cy,h=5.0):
    w=h*0.5;gx=w*0.5;x0=cx-(len(txt)*w+(len(txt)-1)*gx)/2;out=[]
    for ch in txt:
        P=dict(a=((0,0),(w,0)),b=((w,0),(w,h/2)),c=((w,h/2),(w,h)),d=((0,h),(w,h)),e=((0,h/2),(0,h)),f=((0,0),(0,h/2)),g=((0,h/2),(w,h/2)))
        for s in SEG[ch]:
            (a,b),(c,d)=P[s];out.append((x0+a,cy-h/2+b,x0+c,cy-h/2+d))
        x0+=w+gx
    return out
def sheet(name,items,S=300.0):
    cut=[];sc=[];placed=[]
    for g,dx,dy,label,lx,ly in items:
        pg=affinity.translate(affinity.scale(g,1,-1,origin=(0,0)),dx,dy);b=pg.bounds
        assert b[0]>=3 and b[1]>=3 and b[2]<=S-3 and b[3]<=S-3,(name,label,b)
        for q in placed: assert pg.distance(q)>=2.0,(name,label)
        placed.append(pg)
        for ring in list(pg.interiors)+[pg.exterior]: cut.append('<path d="M'+' L'.join(f'{x:.3f},{y:.3f}' for x,y in list(ring.coords)[:-1])+' Z"/>')
        if label:
            assert pg.buffer(-2.5).contains(Point(dx+lx,dy-ly)),(name,label,'label off the wood')
            for (a,b_,c,d) in digits(label,dx+lx,dy-ly): sc.append(f'<line x1="{a:.2f}" y1="{b_:.2f}" x2="{c:.2f}" y2="{d:.2f}"/>')
    open(f'/home/claude/robot/fab/head2/{name}','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{S}mm" height="{S}mm" viewBox="0 0 {S} {S}">\n<g fill="none" stroke="#ff0000" stroke-width="0.1">\n'+'\n'.join(cut)+'\n</g>\n<g fill="none" stroke="#0000ff" stroke-width="0.1">\n'+'\n'.join(sc)+'\n</g>\n</svg>\n')
    return placed
def ringitem(k,dy): g,w,hh=PIECES[k]; return (g,150,dy,str(k),30,hh-7.5)      # number scored on the top band, clear of the screw hole
names=[];allp=[]
for i,(a,b) in enumerate([(1,2),(3,4),(5,6),(7,8)],1):
    nm=f'head2-board-{i}.svg';ha=PIECES[a][2];names.append(nm)
    allp.append(sheet(nm,[ringitem(a,6+ha),ringitem(b,6+ha+6+PIECES[b][2])]))
g9,w9,h9=PIECES[9];gc,wc,hc=PIECES[10]
allp.append(sheet('head2-board-5.svg',[(g9,150,6+h9,'9',30,h9-7.5),(gc,78,6+h9+8+hc,'10',0,hc/2),(affinity.rotate(plate,90,origin=(0,0)),222,6+h9+8+52,'',0,0)]));names.append('head2-board-5.svg')
allp.append(sheet('head2-board-6.svg',[(disc,75,75,'11',-48,0)]));names.append('head2-board-6.svg')
# ---------- neck print ----------
M=m3.Manifold
body=M.cylinder(NECK['h'],NECK['od']/2,NECK['od']/2,128)-M.cylinder(NECK['h']+2,NECK['bore']/2,NECK['bore']/2,64).translate([0,0,-1])
for (x,z) in scr:
    for z0 in(-0.01,NECK['h']-NECK['ins_h']): body-=M.cylinder(NECK['ins_h']+0.01,NECK['ins_d']/2,NECK['ins_d']/2,32).translate([x,-z,z0])     # print frame: y = -plan z
me=body.to_mesh();tm=trimesh.Trimesh(np.array(me.vert_properties)[:,:3],np.array(me.tri_verts));assert tm.is_watertight
tm.export('/home/claude/robot/fab/head2/head2-neck.stl')
print('sheets',names);print('rings',[(k,round(PIECES[k][1]),round(PIECES[k][2])) for k in PIECES]);print('neck',tm.extents.round(1),'screws',[(round(x,1),round(z,1)) for x,z in scr])
# preview of all sheets
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
fig,ax=plt.subplots(2,3,figsize=(12,8.2))
for a,pl,nm in zip(ax.flat,allp,names):
    a.add_patch(plt.Rectangle((0,0),300,300,fill=False,ec='#999'))
    for pg in pl:
        x,y=pg.exterior.xy;a.fill(x,y,color='#d9b98a')
        for r in pg.interiors: x,y=r.xy;a.fill(x,y,color='white')
    a.set_xlim(-5,305);a.set_ylim(305,-5);a.set_aspect('equal');a.axis('off');a.set_title(nm,fontsize=9)
plt.tight_layout();plt.savefig('/home/claude/robot/fab/head2/head2-sheets-preview.png',dpi=90)
