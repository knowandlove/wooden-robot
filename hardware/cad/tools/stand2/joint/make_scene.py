# A standalone three.js scene for the collar <-> neck joint: exploded and cut-away views, from the review page's own meshes.
import json
d = json.load(open('/home/claude/robot/stand2/parts.json')); P = d['parts']
keep = ['c9', 'c10', 'c11', 'tbase', 'stand', 'tring']
data = {k: P[k] for k in keep}
html = '''<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#17181a}canvas{display:block}</style>
<script src="file:///tmp/node_modules/three/build/three.min.js"></script></head><body><script>
const T=THREE, D=__DATA__;
const W=1000,H=1000; const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true}); R.setSize(W,H); R.setPixelRatio(1);
R.localClippingEnabled=true; document.body.appendChild(R.domElement);
const S=new T.Scene(); S.background=new T.Color(0x17181a);
S.add(new T.HemisphereLight(0xffffff,0x2a2520,.42));
[[0xfff0dd,.55,[160,170,220]],[0xbfd0ff,.35,[-220,120,-60]],[0xffe6c8,.32,[80,30,260]],[0xffffff,.18,[0,300,-200]]].forEach(([c,i,p])=>{const l=new T.DirectionalLight(c,i);l.position.set(...p);S.add(l)});
function geom(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(u.buffer),3));g.computeVertexNormals();return g}
const clip=new T.Plane(new T.Vector3(0,0,-1),0);  // keep the back half (z <= 0); look from the front at the left-right cut
const COL={c9:0xcfb07e,c10:0xd9bd8e,c11:0xcfb07e,tbase:0x232427,stand:0x232427,tring:0x232427};
const CUT={c9:0xa98a58,c10:0xb79766,c11:0xa98a58,tbase:0x9b8f80,stand:0x4c5058,tring:0x7d8794};
const G={};
for(const k in D){const g=geom(D[k]);const grp=new T.Group();
 const front=new T.Mesh(g,new T.MeshStandardMaterial({color:COL[k],roughness:k[0]==='c'?.75:.62,clippingPlanes:[]}));
 const back=new T.Mesh(g,new T.MeshBasicMaterial({color:CUT[k],side:T.BackSide,clippingPlanes:[]}));
 grp.add(front,back);S.add(grp);G[k]=grp}
// dashed centre line for the exploded view
const axG=new T.BufferGeometry().setFromPoints([new T.Vector3(0,70,0),new T.Vector3(0,160,0)]);
const axis=new T.Line(axG,new T.LineDashedMaterial({color:0xf0c46e,dashSize:3,gapSize:2.5,transparent:true,opacity:.55}));axis.computeLineDistances();S.add(axis);axis.visible=false;
const cam=new T.PerspectiveCamera(26,W/H,1,3000);
const OFF={exploded:{tbase:18,stand:45,tring:104},cut:{}};
function view(mode,az,el,dist,ty,tz,clipOn,pan,w,h){
 pan=pan||0;w=w||W;h=h||H;
 for(const k in G){G[k].position.y=(OFF[mode][k]||0);G[k].children.forEach(m=>m.material.clippingPlanes=clipOn?[clip]:[])}
 const a=az*Math.PI/180,e=el*Math.PI/180,t=new T.Vector3(pan*Math.cos(a),ty,tz-pan*Math.sin(a));
 cam.aspect=w/h;cam.updateProjectionMatrix();
 cam.position.set(t.x+dist*Math.sin(a)*Math.cos(e),t.y+dist*Math.sin(e),t.z+dist*Math.cos(a)*Math.cos(e));cam.lookAt(t);cam.updateMatrixWorld();
 window.__cam=cam;window.__W=w;window.__H=h;R.setSize(w,h);R.render(S,cam)}
const ortho=new T.OrthographicCamera(-1,1,1,-1,1,3000);
function section(z0,z1,y0,y1,w,h){for(const k in G){G[k].position.y=0;G[k].children.forEach(m=>m.material.clippingPlanes=[clip])}
 R.setSize(w,h);ortho.left=z0;ortho.right=z1;ortho.top=y1;ortho.bottom=y0;ortho.updateProjectionMatrix();
 ortho.position.set(0,0,400);ortho.up.set(0,1,0);ortho.lookAt(0,0,0);ortho.updateMatrixWorld();R.render(S,ortho);window.__cam=ortho;window.__W=w;window.__H=h}
function proj(p){const c=window.__cam||cam,w=window.__W||W,h=window.__H||H;const v=new T.Vector3(...p).project(c);return [(v.x+1)/2*w,(1-v.y)/2*h]}
window.__section=section;
function _unused(p){const v=new T.Vector3(...p).project(cam);return [(v.x+1)/2*W,(1-v.y)/2*H]}
window.__view=view;window.__proj=pts=>Object.fromEntries(Object.entries(pts).map(([k,p])=>[k,proj(p)]));
</script></body></html>'''
open('/tmp/cj/scene.html', 'w').write(html.replace('__DATA__', json.dumps(data)))
print('ok', sum(len(v) for v in data.values())//1024, 'KB')
