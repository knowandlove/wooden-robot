# Kit 1: one cartridge + the rack (laser), and the slot test block (print).
import math, numpy as np, manifold3d as m3, trimesh
W,L,R=40.0,65.0,5.0; NL=5; TN=3.0*NL        # cartridge, nominal 15 mm
IN=43.0                                       # depth inside the slot (22 mm stays out)
MX,MW,MT,WALL_W=11.0,8.0,3.0,1.5              # magnets 8x3 on edge: +/-x, width, thickness, wood left behind them
def rrect(x,y,w,h,r):return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" ry="{r}"/>'
cut=[];score=[]
# ---- rack: 5 strips, 2 plain + 3 with pockets ----
RKW,RKH,P,NS=194.0,34.0,46.0,4; PW,PH=W+0.6,TN+1.6
x0=5;y0=5
for i in range(5):
    y=y0+i*(RKH+4);cut.append(rrect(x0,y,RKW,RKH,6))
    if i>=2:
        for k in range(NS):cut.append(rrect(x0+RKW/2+(k-(NS-1)/2)*P-PW/2,y+RKH/2-PH/2,PW,PH,1))
# ---- cartridge: top (icon), 3 middles (magnet slots), bottom ----
cy0=y0+5*(RKH+4)+2
for i in range(5):
    x=x0+i*(W+4);y=cy0;cut.append(rrect(x,y,W,L,R))   # back end = top of drawing
    if i==0:
        score.append(f'<line x1="{x+3}" y1="{y+IN}" x2="{x+W-3}" y2="{y+IN}"/>');ty=y+IN+11;cxx=x+W/2
        score.append(f'<circle cx="{cxx}" cy="{ty}" r="4"/>')
        for k in range(10):
            a=k/10*2*math.pi;score.append(f'<line x1="{cxx+6*math.cos(a):.2f}" y1="{ty+6*math.sin(a):.2f}" x2="{cxx+8.5*math.cos(a):.2f}" y2="{ty+8.5*math.sin(a):.2f}"/>')
    if i in(1,2,3):
        for s in(-1,1):cut.append(rrect(x+W/2+s*MX-(MW+0.1)/2,y+WALL_W,MW+0.1,MT+0.1,0.3))
sw=x0*2+max(RKW,5*W+16);sh=cy0+L+5
open('kit1-cut.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{sw}mm" height="{sh}mm" viewBox="0 0 {sw} {sh}">\n<g fill="none" stroke="#ff0000" stroke-width="0.1">\n'+'\n'.join(cut)+'\n</g>\n<g fill="none" stroke="#0000ff" stroke-width="0.1">\n'+'\n'.join(score)+'\n</g>\n</svg>\n')
# ---- slot block (x across, y up, z insertion; mouth z=0) ----
SW,SH=W+0.6,TN+1.6; SIDE,FLOOR,ROOF,BACK,SKIN=3.0,2.4,2.4,4.4,0.6
def box(a,b,c,d,e,f):return m3.Manifold.cube([b-a,d-c,f-e]).translate([a,c,e])
dock=box(-SW/2-SIDE,SW/2+SIDE,-FLOOR,SH+ROOF,0,IN+BACK)-box(-SW/2,SW/2,0,SH,-1,IN)
pts=[[sx*(SW/2+g),y,z] for z,g in((-0.01,1.2),(2.5,0)) for sx in(-1,1) for y in(-g,SH+g)]
dock-=m3.Manifold.hull_points(np.array(pts))
for s in(-1,1):dock-=m3.Manifold.cylinder(BACK,(MW+0.2)/2,(MW+0.2)/2,64).translate([s*MX,TN/2,IN+SKIN])
me=dock.to_mesh();tm=trimesh.Trimesh(np.array(me.vert_properties)[:,:3],np.array(me.tri_verts))
tm.apply_transform(trimesh.transformations.rotation_matrix(math.pi,[1,0,0]));tm.apply_translation(-tm.bounds[0]);tm.export('kit1-slot-block.stl')
print('svg',sw,sh,'| stl watertight',tm.is_watertight,'bodies',len(tm.split()),'size',tm.extents.round(2),'vol',round(tm.volume/1000,1))
for z in(0.3,2,20):
    s=tm.section(plane_origin=[0,0,z],plane_normal=[0,0,1]);print(z,[(np.round(e.min(0)[:2],2).tolist(),np.round(e.max(0)[:2],2).tolist()) for e in s.discrete])
