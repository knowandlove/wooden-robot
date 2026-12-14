import math
# ---------- laser SVG: 6 tapered rings ----------
def rrect(cx,cy,w,h,r):
    x0,y0,x1,y1=cx-w/2,cy-h/2,cx+w/2,cy+h/2
    return (f"M{x0+r:.2f},{y0:.2f} L{x1-r:.2f},{y0:.2f} A{r},{r} 0 0 1 {x1:.2f},{y0+r:.2f} L{x1:.2f},{y1-r:.2f} "
            f"A{r},{r} 0 0 1 {x1-r:.2f},{y1:.2f} L{x0+r:.2f},{y1:.2f} A{r},{r} 0 0 1 {x0:.2f},{y1-r:.2f} L{x0:.2f},{y0+r:.2f} A{r},{r} 0 0 1 {x0+r:.2f},{y0:.2f} Z")
HOLE=6.3; holes=[(48.5,0),(-48.5,0),(0,33.5),(0,-33.5)]
parts=[]
for i in range(6):
    ow,oh=120-2*i,90-2*i
    cx=70+ (i%2)*130; cy=55+(i//2)*98
    parts.append(f'<path d="{rrect(cx,cy,ow,oh,26-i)}"/>')
    parts.append(f'<path d="{rrect(cx,cy,84,54,12)}"/>')
    for hx,hy in holes: parts.append(f'<circle cx="{cx+hx:.2f}" cy="{cy+hy:.2f}" r="{HOLE/2}"/>')
svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="270mm" height="300mm" viewBox="0 0 270 300"><g fill="none" stroke="#ff0000" stroke-width="0.1">{"".join(parts)}</g></svg>'
open("test-slice-rings.svg","w").write(svg)
# ---------- print STL: 4 pins + 22 spacers ----------
tris=[]
def ring_prism(cx,cy,ro,ri,z0,z1,n=48):
    for k in range(n):
        a0,a1=2*math.pi*k/n,2*math.pi*(k+1)/n
        o0=(cx+ro*math.cos(a0),cy+ro*math.sin(a0));o1=(cx+ro*math.cos(a1),cy+ro*math.sin(a1))
        tris.append(((*o0,z0),(*o1,z0),(*o1,z1)));tris.append(((*o0,z0),(*o1,z1),(*o0,z1)))
        if ri>0:
            i0=(cx+ri*math.cos(a0),cy+ri*math.sin(a0));i1=(cx+ri*math.cos(a1),cy+ri*math.sin(a1))
            tris.append(((*i1,z0),(*i0,z0),(*i0,z1)));tris.append(((*i1,z0),(*i0,z1),(*i1,z1)))
            tris.append(((*o0,z1),(*o1,z1),(*i1,z1)));tris.append(((*o0,z1),(*i1,z1),(*i0,z1)))
            tris.append(((*o1,z0),(*o0,z0),(*i0,z0)));tris.append(((*o1,z0),(*i0,z0),(*i1,z0)))
        else:
            tris.append(((cx,cy,z1),(*o0,z1),(*o1,z1)));tris.append(((cx,cy,z0),(*o1,z0),(*o0,z0)))

def pin(cx,cy,n=48):
    P=lambda r,a,z:(cx+r*math.cos(a),cy+r*math.sin(a),z)
    for k in range(n):
        a0,a1=2*math.pi*k/n,2*math.pi*(k+1)/n
        tris.append(((cx,cy,0),P(6,a1,0),P(6,a0,0)))                      # bottom
        tris.append((P(6,a0,0),P(6,a1,0),P(6,a1,2)));tris.append((P(6,a0,0),P(6,a1,2),P(6,a0,2)))  # foot side
        tris.append((P(6,a0,2),P(6,a1,2),P(3,a1,2)));tris.append((P(6,a0,2),P(3,a1,2),P(3,a0,2)))  # step
        tris.append((P(3,a0,2),P(3,a1,2),P(3,a1,38)));tris.append((P(3,a0,2),P(3,a1,38),P(3,a0,38)))# shaft
        tris.append(((cx,cy,38),P(3,a0,38),P(3,a1,38)))                    # top
# pins: 2mm foot dia 12, shaft dia 6, 36 tall (ring-shaped step handled as foot ring + full shaft)
for i in range(4):
    x=10+i*16; pin(x,10)
# spacers: OD 10, ID 6.5, 3 tall
n=0
for r in range(4):
    for c in range(6):
        if n<22: ring_prism(8+c*13,30+r*13,5,3.25,0,3); n+=1
def nrm(a,b,c):
    u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
    x=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]);l=math.sqrt(sum(t*t for t in x)) or 1
    return tuple(t/l for t in x)
with open("test-slice-pins-and-spacers.stl","w") as f:
    f.write("solid slice\n")
    for a,b,c in tris:
        n_=nrm(a,b,c);f.write(f"facet normal {n_[0]:.5f} {n_[1]:.5f} {n_[2]:.5f}\nouter loop\n")
        for p in (a,b,c): f.write(f"vertex {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}\n")
        f.write("endloop\nendfacet\n")
    f.write("endsolid slice\n")
print(len(tris))
