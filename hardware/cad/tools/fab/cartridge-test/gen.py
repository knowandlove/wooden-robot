# Cartridge snap test: one wooden cartridge (laser) + one printed slot block.
import math, numpy as np, manifold3d as m3, trimesh
W,L,T,R=45.0,55.0,9.0,5.0          # cartridge
IN=37.0                             # depth inside the slot
MAGD,MAGX,MAGZ=10.0,15.0,7.0        # magnet dia, +/- x, distance from back end
NFCD,NFCZ=26.0,22.0                 # sticker pocket dia, centre from back end
# ---------- SVG ----------
def rrect(x,y,w,h,r):return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w}" height="{h}" rx="{r}" ry="{r}"/>'
def circ(cx,cy,d):return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{d/2:.3f}"/>'
gap=6;x0=6;y0=6;cut=[];score=[]
for i in range(4):
    x=x0+i*(W+gap);cx=x+W/2;cut.append(rrect(x,y0,W,L,R))          # back end = top of drawing
    if i==0:                                                         # top: sun icon + insert line
        ty=y0+L-9;score.append(circ(cx,ty,7))
        for k in range(12):
            a=k/12*2*math.pi;score.append(f'<line x1="{cx+5.4*math.cos(a):.2f}" y1="{ty+5.4*math.sin(a):.2f}" x2="{cx+7.6*math.cos(a):.2f}" y2="{ty+7.6*math.sin(a):.2f}"/>')
        score.append(f'<line x1="{x+4}" y1="{y0+IN}" x2="{x+W-4}" y2="{y0+IN}"/>')
    if i in(1,3):
        for s in(-1,1):cut.append(circ(cx+s*MAGX,y0+MAGZ,MAGD))
    if i==1:cut.append(circ(cx,y0+NFCZ,NFCD))
sw=x0*2+4*W+3*gap;sh=y0*2+L
open('cartridge-test-cut.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{sw}mm" height="{sh}mm" viewBox="0 0 {sw} {sh}">\n<g fill="none" stroke="#ff0000" stroke-width="0.1">\n'+'\n'.join(cut)+'\n</g>\n<g fill="none" stroke="#0000ff" stroke-width="0.1">\n'+'\n'.join(score)+'\n</g>\n</svg>\n')
# ---------- STL (x across, y up, z = insertion; mouth at z=0, slot runs to z=IN) ----------
SW,SH=W+0.6,T+1.2                    # slot opening
WALL,FLOOR,ROOF,BACK=4.0,3.8,3.0,4.0
def box(x0,x1,y0,y1,z0,z1):return m3.Manifold.cube([x1-x0,y1-y0,z1-z0]).translate([x0,y0,z0])
body=box(-SW/2-WALL,SW/2+WALL,-FLOOR,SH+ROOF,0,IN+BACK)
slot=box(-SW/2,SW/2,0,SH,-1,IN)
pts=[]
for z,g in((-0.01,1.2),(2.5,0)):
    for sx in(-1,1):
        for y in(-g,SH+g):pts.append([sx*(SW/2+g),y,z])
lead=m3.Manifold.hull_points(np.array(pts))
dock=body-slot-lead
for s in(-1,1):                      # magnet pockets, open underneath, 0.6 mm skin under the cartridge
    c=m3.Manifold.cylinder(3.2,(MAGD+0.2)/2,(MAGD+0.2)/2,64).rotate([-90,0,0]).translate([s*MAGX,-FLOOR-0.001,IN-MAGZ])
    dock-=c
me=dock.to_mesh();tm=trimesh.Trimesh(np.array(me.vert_properties)[:,:3],np.array(me.tri_verts))
tm.apply_transform(trimesh.transformations.rotation_matrix(math.pi,[1,0,0]))   # stand it on its back wall, mouth up
tm.apply_translation(-tm.bounds[0]);tm.export('cartridge-slot-test.stl')
print('svg',sw,sh,'| stl watertight',tm.is_watertight,'bodies',len(tm.split()),'size',tm.extents.round(2),'vol',round(tm.volume/1000,1),'cm3')
