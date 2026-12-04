"""Hub robot v1: a stacked-wood collar ("Halo") that sits on the Lenovo Yoga Mini and carries the dome head, fixed (no turning yet).
Plan-view coords for layers: (x, z), +z toward the front. Heights: desk = 0."""
import math, json, base64, numpy as np, trimesh
from shapely.geometry import Point, box as sbox
from shapely.ops import unary_union
from shapely import affinity
import robot
T=2.54                                   # sheet thickness, measured
YOGA=dict(R=65.0,H=48.6)                 # Lenovo Yoga Mini: 130 mm across, 48.6 mm tall (published)
R=65.0                                   # collar is flush with the Yoga
SLOT_W=40.6; SLOT_IN=43.0; CART=(40.0,65.0,12.7)       # same slot width that fit in Kit 1
ZB=R-SLOT_IN                                          # slot back wall, z = 22
NFC=dict(w=42.7,l=40.4,clr=0.8,z0=15.5)               # PN532 V3, published size. MEASURE when it arrives.
MAG=dict(x=11.0,w=8.2,d=3.1)                          # same magnet slots as the cartridge
HOLE=dict(r=16.0,z=-10.0); TUN=13.0                   # cable drop and the tunnel out the back
FOOT_R=43.6; LOC_CLR=0.6
def disc(r,c=(0,0)): return Point(c).buffer(r,resolution=64)
D=disc(R); hole=disc(HOLE['r'],(0,HOLE['z']))
slot=sbox(-SLOT_W/2,ZB,SLOT_W/2,R+2); tunnel=sbox(-TUN,-R-2,TUN,HOLE['z'])
pw=(NFC['w']+NFC['clr'])/2; pocket=sbox(-pw,NFC['z0'],pw,NFC['z0']+NFC['l']+NFC['clr']); chan=sbox(-5,HOLE['z'],5,NFC['z0']+1)
mags=unary_union([sbox(s*MAG['x']-MAG['w']/2,ZB-MAG['d'],s*MAG['x']+MAG['w']/2,ZB+0.1) for s in(-1,1)])
reader=D-pocket-chan-hole
floor=D-hole
slotL=D-slot-hole-tunnel
slotM=slotL-mags
deck=D-hole
loc=D-disc(FOOT_R+LOC_CLR)
STACK=[('reader',reader),('reader',reader),('floor',floor),('slot',slotL),('slotmag',slotM),('slotmag',slotM),('slotmag',slotM),('slot',slotL),('slot',slotL),('deck',deck),('ring',loc)]
Y0=YOGA['H']; DECK_TOP=Y0+T*10; SLOT_FLOOR=Y0+T*3; HEAD_Y=DECK_TOP+T/2+90.0     # head centre: its foot layer rests on the deck
FRAME=dict(w=198.0,h=141.0,t=12.7,dy=-21.0,z0=85.0)
def check():
    for n,g in STACK: assert g.geom_type=='Polygon' and g.is_valid,(n,g.geom_type)
    assert pocket.bounds[3]<=R-5, 'reader pocket too close to the front edge'
    assert math.hypot(pw,pocket.bounds[3])<=R-3, 'reader pocket corner too close to the edge'
    assert ZB-MAG['d']-(HOLE['z']+HOLE['r'])>=10, 'wall between cable drop and slot too thin'
    lip=FRAME['dy']+HEAD_Y-FRAME['h']/2-(SLOT_FLOOR+CART[2]); assert lip>=4,('frame too close above cartridge',lip)
    play=6*T-CART[2]
    return dict(layers=len(STACK),collar_h=round(T*len(STACK),1),total_h=round(HEAD_Y+91.27,1),slot_play=round(play,2),frame_over_cart=round(lip,1))
# ---------- meshes for the review model ----------
def ext(g,y0,h):
    out=[]
    for p in (list(g.geoms) if g.geom_type=='MultiPolygon' else [g]):
        p=p.simplify(0.08); m=trimesh.creation.extrude_polygon(p,h)           # x,y(plan z),z(up)
        v=m.vertices; m.vertices=np.stack([v[:,0],v[:,2]+y0,v[:,1]],1); m.faces=m.faces[:,::-1]; out.append(m)
    return trimesh.util.concatenate(out)
def pack(m):
    m=trimesh.Trimesh(m.vertices,m.faces,process=False); v=m.vertices[m.faces].reshape(-1,3).astype(np.float32)
    return base64.b64encode(v.tobytes()).decode()
def payload():
    P={}
    P['yoga']=pack(ext(disc(YOGA['R']),0.6,YOGA['H']-0.6))
    for i,(n,g) in enumerate(STACK): P[f'c{i+1}']=pack(ext(g,Y0+T*i,T-0.12))
    dome=[ext(L['shape'],HEAD_Y+L['y']-T/2,T) for L in robot.layers()]
    P['dome']=pack(trimesh.util.concatenate(dome))
    import frame as f
    fr=ext(f.outer-f.rr(*f.F['win']),0,FRAME['t']); v=fr.vertices                 # drawn in x,y then stood up facing +z
    fr.vertices=np.stack([v[:,0],v[:,2]+HEAD_Y+FRAME['dy'],FRAME['z0']+FRAME['t']-v[:,1]],1)
    P['frame']=pack(fr)
    P['cart']=pack(ext(sbox(-CART[0]/2,ZB+0.3,CART[0]/2,ZB+0.3+CART[1]),SLOT_FLOOR,CART[2]))
    P['nfc']=pack(ext(sbox(-NFC['w']/2,NFC['z0']+0.4,NFC['w']/2,NFC['z0']+0.4+NFC['l']),Y0+0.3,1.6))
    P['mags']=pack(ext(unary_union([sbox(s*11-4,ZB-3.05,s*11+4,ZB-0.05) for s in(-1,1)]),SLOT_FLOOR+T+0.1,7.4))
    return P
# ---------- cut files (held until sign-off) ----------
SEG={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abfgcd'}
def digits(txt,cx,cy,h=5.0):
    w=h*0.5;gx=w*0.5;x0=cx-(len(txt)*w+(len(txt)-1)*gx)/2;out=[]
    for ch in txt:
        Pp=dict(a=((0,0),(w,0)),b=((w,0),(w,h/2)),c=((w,h/2),(w,h)),d=((0,h),(w,h)),e=((0,h/2),(0,h)),f=((0,0),(0,h/2)),g=((0,h/2),(w,h/2)))
        for s in SEG[ch]:
            (a,b),(c,d)=Pp[s];out.append((x0+a,cy-h/2+b,x0+c,cy-h/2+d))
        x0+=w+gx
    return out
def cut_files(out='/home/claude/robot/fab/hub1'):
    S=300.0;names=[]
    for b in range(3):
        items=list(enumerate(STACK))[b*4:b*4+4];cut=[];sc=[]
        for k,(i,(n,g)) in enumerate(items):
            cx=4+R+(k%2)*(2*R+3);cy=4+R+(k//2)*(2*R+3);assert cx+R<=S-3 and cy+R<=S-3
            for ring in list(g.interiors)+[g.exterior]:
                cut.append('<path d="M'+' L'.join(f'{x+cx:.3f},{cy-z:.3f}' for x,z in list(ring.coords)[:-1])+' Z"/>')
            for (a,b_,c,d) in digits(str(i+1),cx-52,cy): sc.append(f'<line x1="{a:.2f}" y1="{b_:.2f}" x2="{c:.2f}" y2="{d:.2f}"/>')
        nm=f'hub1-collar-board-{b+1}.svg';names.append(nm)
        open(f'{out}/{nm}','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{S}mm" height="{S}mm" viewBox="0 0 {S} {S}">\n<g fill="none" stroke="#ff0000" stroke-width="0.1">\n'+'\n'.join(cut)+'\n</g>\n<g fill="none" stroke="#0000ff" stroke-width="0.1">\n'+'\n'.join(sc)+'\n</g>\n</svg>\n')
    return names
if __name__=='__main__':
    info=check();print(info)
    for i,(n,g) in enumerate(STACK): assert g.buffer(-3).contains(Point(-52,0)),('label lands in a hole',i+1)
    print(cut_files())
    P=payload();meta=dict(info,Y0=Y0,T=T,DECK=DECK_TOP,SLOTF=SLOT_FLOOR,HEADY=HEAD_Y,n=len(STACK))
    json.dump(dict(meta=meta,parts=P),open('/home/claude/robot/hub/parts.json','w'));print('payload MB',round(sum(len(v) for v in P.values())/1e6,2))
