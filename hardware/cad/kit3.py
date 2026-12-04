"""Kit 3: the dome, WHOLE rings, laid out in build-stage order.
Stage A (boards 1-8): the four widest layers 7,8,9,10, cut twice each.
Stage B: everything else, nested to waste as little as possible."""
import math, os, glob, zipfile, time, numpy as np, manifold3d as m3, trimesh
from shapely.geometry import box as sbox, Point
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely import affinity
from robot import M, layers, disc
OUT='/home/claude/robot/fab/kit3'; S=300.0; MAR=4.0; GAP=2.5
SEG={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abfgcd'}
def digit_lines(txt,h=5.0):
    w=h*0.5;gx=w*0.5;tot=len(txt)*w+(len(txt)-1)*gx;x0=-tot/2;out=[]
    for ch in txt:
        P=dict(a=((0,0),(w,0)),b=((w,0),(w,h/2)),c=((w,h/2),(w,h)),d=((0,h),(w,h)),e=((0,h/2),(0,h)),f=((0,0),(0,h/2)),g=((0,h/2),(w,h/2)))
        for s in SEG[ch]:
            (a,b),(c,d)=P[s];out.append(((x0+a,h/2-b),(x0+c,h/2-d)))
        x0+=w+gx
    return out
LY={L['n']:L for L in layers()}
STAGE_A=[7,8,9,10]
pieces=[]
for n,L in LY.items():
    for v in 'AB':
        g=L['shape']
        if n==14 and v=='A': g=g-sbox(-5.5,L['ro']-9,5.5,L['ro']+2)      # camera notch, one sheet only
        cx,cz=0.0,0.0
        if L['kind']=='ring': lab=(0.0,-(L['ro']-11))
        elif L['kind'] in('split','foot'): lab=((M['slot']+L['ro'])/2+4,0.0)
        else: lab=(0.0,-(L['ro']-14))
        for p in (list(g.geoms) if g.geom_type=='MultiPolygon' else [g]):
            q=None
            for cand in ([lab,(-lab[0],-lab[1])] if L['kind'] in('split','foot') else [lab,(lab[1],lab[0]),(-lab[0],-lab[1])]):
                if p.buffer(-4.5).contains(Point(cand)): q=cand;break
            if q is None:
                c=p.representative_point();q=(c.x,c.y)
            pieces.append(dict(name=f'{n}{v}',geom=p,txt=str(n),lab=q,stage=0 if n in STAGE_A else 1,
                               area=p.bounds[2]-p.bounds[0]))
def norm(g,lab,deg):
    g2=affinity.rotate(g,deg,origin=(0,0));a=math.radians(deg);lx,lz=lab
    l2=(lx*math.cos(a)-lz*math.sin(a),lx*math.sin(a)+lz*math.cos(a));b=g2.bounds
    return affinity.translate(g2,-b[0],-b[1]),(l2[0]-b[0],l2[1]-b[1]),deg
pieces.sort(key=lambda p:(p['stage'],-p['area'],p['name']))
sheets=[];U=S-2*MAR;t0=time.time()
for p in pieces:
    opts=[norm(p['geom'],p['lab'],d) for d in (0,180,90,270)];placed=False
    cand_sheets=[s for s in sheets if s['stage']==p['stage']]
    for sh in cand_sheets+[None]:
        if sh is None: sh=dict(items=[],union=None,stage=p['stage']);sheets.append(sh)
        pu=prep(sh['union'].buffer(GAP)) if sh['union'] is not None else None;best=None
        for g,lab,deg in opts:
            w,h=g.bounds[2],g.bounds[3]
            if w>U or h>U: continue
            for yy in np.arange(0,U-h+0.01,2.0):
                hit=None
                for xx in np.arange(0,U-w+0.01,2.0):
                    if pu is None or not pu.intersects(affinity.translate(g,xx,yy)): hit=(yy,xx);break
                if hit:
                    if best is None or hit<best[0]: best=(hit,g,lab,deg)
                    break
        if best:
            (yy,xx),g,lab,deg=best;gg=affinity.translate(g,xx,yy)
            sh['items'].append(dict(p=p,g=gg,lab=(lab[0]+xx,lab[1]+yy),deg=deg))
            sh['union']=gg if sh['union'] is None else unary_union([sh['union'],gg]);placed=True;break
    assert placed,p['name']
print('nested',len(pieces),'pieces on',len(sheets),'boards in',round(time.time()-t0),'s')
os.makedirs(OUT,exist_ok=True)
for f in glob.glob(f'{OUT}/kit3-*'): os.remove(f)
names=[]
for i,sh in enumerate(sheets,1):
    cut=[];sc=[]
    for it in sh['items']:
        g=it['g']
        for ring in list(g.interiors)+[g.exterior]:
            pts=list(ring.coords);cut.append('<path d="M'+' L'.join(f'{x+MAR:.3f},{S-MAR-z:.3f}' for x,z in pts[:-1])+' Z"/>')
        a=math.radians(it['deg'])
        for (p1,p2) in digit_lines(it['p']['txt']):
            q=[(x*math.cos(a)-z*math.sin(a)+it['lab'][0],x*math.sin(a)+z*math.cos(a)+it['lab'][1]) for x,z in (p1,p2)]
            sc.append(f'<line x1="{q[0][0]+MAR:.2f}" y1="{S-MAR-q[0][1]:.2f}" x2="{q[1][0]+MAR:.2f}" y2="{S-MAR-q[1][1]:.2f}"/>')
    gs=[it['g'] for it in sh['items']];b=unary_union(gs).bounds
    assert b[0]>=-1e-6 and b[1]>=-1e-6 and b[2]<=U+1e-6 and b[3]<=U+1e-6
    for a_ in range(len(gs)):
        for b_ in range(a_+1,len(gs)): assert gs[a_].distance(gs[b_])>=GAP-0.6,(i,round(gs[a_].distance(gs[b_]),2))
    tag='stage3' if sh['stage']==0 else 'stage4'
    name=f'kit3-{tag}-board-{i:02d}.svg'
    names.append((name,' '.join(sorted(it['p']['name'] for it in sh['items'])),round(100*sum(g.area for g in gs)/(S*S))))
    open(f'{OUT}/{name}','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{S}mm" height="{S}mm" viewBox="0 0 {S} {S}">\n<g fill="none" stroke="#ff0000" stroke-width="0.1">\n'+'\n'.join(cut)+'\n</g>\n<g fill="none" stroke="#0000ff" stroke-width="0.1">\n'+'\n'.join(sc)+'\n</g>\n</svg>\n')
for n in names: print(*n)
def tube(od,idd,h): return m3.Manifold.cylinder(h,od/2,od/2,64)-m3.Manifold.cylinder(h+2,idd/2,idd/2,48).translate([0,0,-1])
parts=[tube(13,M['rodHole']+0.2,M['gap']).translate([8+(k%9)*16,8+(k//9)*16,0]) for k in range(52)]
parts.append(m3.Manifold.cylinder(M['gap'],22,22,96).translate([8+9*16+20,24,0]))
me=m3.Manifold.compose(parts).to_mesh();tm=trimesh.Trimesh(np.array(me.vert_properties)[:,:3],np.array(me.tri_verts));tm.export(f'{OUT}/kit3-spacers.stl')
with zipfile.ZipFile(f'{OUT}/kit3-stage3-middle-layers.zip','w',zipfile.ZIP_DEFLATED) as z:
    for n,_,_ in names:
        if 'stage3' in n: z.write(f'{OUT}/{n}',n)
with zipfile.ZipFile(f'{OUT}/kit3-stage4-rest-of-dome.zip','w',zipfile.ZIP_DEFLATED) as z:
    for n,_,_ in names:
        if 'stage4' in n: z.write(f'{OUT}/{n}',n)
print('spacers bodies',len(tm.split()),tm.is_watertight)
