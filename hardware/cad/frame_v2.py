"""Kit 4a v2: back two layers of the face with a full-height port bay for a full-size HDMI plug.
Same front-view convention as frame.py (+x right from the FRONT = LEFT when looking at the back)."""
import frame as f
from shapely.geometry import box as sbox
BAY=(-14.0,58.0)          # y range, from photo 2026-12-04: HDMI plug top ~+52, backlight switch bottom ~-4  [MEASURE]
bay=sbox(f.pw-1,BAY[0],200,BAY[1])
L4b=f.L4-bay
K2=f.outer-f.keep_open-bay-f.clr
for n,g in(('board-v2',L4b),('keeper-v2',K2)):
    assert g.geom_type=='Polygon',(n,g.geom_type)
    print(n,'one piece, holes',len(g.interiors),'area',round(g.area))
f.svg('face-back-v2.svg',[(K2,104,75),(L4b,104,75+145)])
# preview drawn as seen from the BACK (mirrored), ports marked
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
fig,ax=plt.subplots(1,2,figsize=(11,4.6))
ports=[('HDMI plug',37,52),('USB',20,28),('USB',7,15),('switch',-4,4)]
for a,(g,t) in zip(ax,((K2,'Keeper (outermost back piece)'),(L4b,'Board layer (under the keeper)'))):
    x,y=g.exterior.xy;a.fill([-v for v in x],y,color='#d9b98a')
    for r in g.interiors:
        x,y=r.xy;a.fill([-v for v in x],y,color='white')
    for name,y0,y1 in ports:
        a.plot([-84,-84],[y0,y1],color='#1b4fd8',lw=5);a.text(-80,(y0+y1)/2,name,va='center',fontsize=8,color='#1b4fd8')
    a.set_title(t+'\nseen from the BACK',fontsize=10);a.set_aspect('equal');a.axis('off')
plt.tight_layout();plt.savefig(f.OUT+'/face-back-v2-preview.png',dpi=110)
