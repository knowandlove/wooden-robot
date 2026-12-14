# Standalone three.js scene: today's robot and the two blend shapes, same meshes, lights and materials as the review page.
import json
d = json.load(open('/home/claude/robot/stand2/parts.json')); bl = json.load(open('/home/claude/robot/stand2/blend/blend.json'))
keep = ['yoga', 'cart', 'stand', 'tbase', 'tring', 'frame', 'disp', 'screws', 'bracket'] + [f'c{i}' for i in range(1, 12)] + \
       ['optB_' + n for n in ('hat', 'base', 'stand', 'screw', 'pcb', 'holder', 'lens', 'glass')]
data = dict(parts={k: d['parts'][k] for k in keep}, meta={k: d['meta'][k] for k in ('th', 'YO', 'ZO', 'scr', 'win', 'FH')})
html = r'''<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#17181a}canvas{display:block}</style>
<script src="file:///tmp/node_modules/three/build/three.min.js"></script></head><body><script>
const T=THREE, DATA=__DATA__, BL=__BLEND__, Mt=DATA.meta, BM=BL.meta;
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setPixelRatio(1);R.setSize(800,720);
R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;document.body.appendChild(R.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x17181a);scene.fog=new T.Fog(0x17181a,1150,2400);
scene.add(new T.HemisphereLight(0xffffff,0x2a2520,.40));
const key=new T.DirectionalLight(0xfff0dd,.64);key.position.set(-300,520,420);key.castShadow=true;key.shadow.mapSize.set(2048,2048);
Object.assign(key.shadow.camera,{left:-320,right:320,top:420,bottom:-320,far:2000});key.shadow.bias=-0.0006;key.shadow.normalBias=0.9;scene.add(key);
const rim=new T.DirectionalLight(0xbfd0ff,.34);rim.position.set(380,200,-320);scene.add(rim);
const fill=new T.DirectionalLight(0xffe6c8,.25);fill.position.set(200,80,460);scene.add(fill);
const back=new T.DirectionalLight(0xffffff,.26);back.position.set(-120,260,-460);scene.add(back);
function geom(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(u.buffer),3));g.computeVertexNormals();return g}
const mk=o=>new T.MeshStandardMaterial(o);
const M={alu:mk({color:0xc4c7cd,metalness:.15,roughness:.42}),woodA:mk({color:0xd9bd8e,roughness:.75}),woodB:mk({color:0xcfb07e,roughness:.75}),
 frame:mk({color:0xdcc196,roughness:.72}),face:mk({color:0xe0c69c,roughness:.72}),cart:mk({color:0xc09a62,roughness:.7}),black:mk({color:0x232427,roughness:.62}),
 metal:mk({color:0xb9bdc3,metalness:.8,roughness:.32}),glass:mk({color:0x0a0c12,metalness:.2,roughness:.08}),fcBody:mk({color:0x1a1b1d,roughness:.42}),
 fcRing:mk({color:0x2e3034,metalness:.35,roughness:.35}),hat:mk({color:0x1b1c1e,roughness:.55}),disp:mk({color:0x2a2c31,roughness:.6}),pcb:mk({color:0x18261d,roughness:.6}),
 lab0:mk({color:0xe2743a,roughness:.6}),slatA:mk({color:0xd9bd8e,roughness:.78}),slatB:mk({color:0xd0b382,roughness:.78}),
 wall:mk({color:0x161617,roughness:.8,emissive:0xff9a3c,emissiveIntensity:0})};
function mesh(src,n,mat,parent){const m=new T.Mesh(geom(src[n]),mat);m.castShadow=true;m.receiveShadow=true;(parent||scene).add(m);return m}
const P=DATA.parts,Q=BL.parts;
mesh(P,'yoga',M.alu);
const NOW=new T.Group();scene.add(NOW);
for(let i=1;i<=11;i++)mesh(P,'c'+i,i%2?M.woodA:M.woodB,NOW);
mesh(P,'cart',M.cart,NOW);mesh(P,'stand',M.black,NOW);mesh(P,'tbase',M.black,NOW);mesh(P,'tring',M.black,NOW);
[-12,12].forEach(x=>{const d=new T.Mesh(new T.CircleGeometry(1,16),new T.MeshBasicMaterial({color:0x55595f}));d.position.set(x,32,Math.sqrt(65*65-x*x)+.1);d.rotation.y=x/65;NOW.add(d)});
// the head: screen case, new face board, bracket, hat cam. Same parts in every picture.
const G=new T.Group(),Gi=new T.Group();G.add(Gi);scene.add(G);G.rotation.x=-Mt.th;
mesh(P,'frame',M.frame,Gi);mesh(P,'disp',M.disp,Gi);mesh(P,'screws',M.metal,Gi);mesh(P,'bracket',M.black,Gi);
[['hat',M.hat],['base',M.black],['stand',M.black],['screw',M.black],['pcb',M.pcb],['holder',M.fcBody],['lens',M.fcRing],['glass',M.glass]].forEach(([n,m])=>mesh(P,'optB_'+n,m,Gi));
const scr=new T.Mesh(new T.PlaneGeometry(Mt.win[0],Mt.win[1]),new T.MeshStandardMaterial({color:0x0b0d11,roughness:.25}));scr.position.set(...Mt.scr);Gi.add(scr);
function rrPath(p,w,h,r,cx,cy){const x=cx-w/2,y=cy-h/2;p.moveTo(x+r,y);p.lineTo(x+w-r,y);p.quadraticCurveTo(x+w,y,x+w,y+r);p.lineTo(x+w,y+h-r);
 p.quadraticCurveTo(x+w,y+h,x+w-r,y+h);p.lineTo(x+r,y+h);p.quadraticCurveTo(x,y+h,x,y+h-r);p.lineTo(x,y+r);p.quadraticCurveTo(x,y,x+r,y)}
(function(){const s=new T.Shape();rrPath(s,198,Mt.FH,16,0,Mt.FH/2);const hl=new T.Path();rrPath(hl,147,81.5,4,0,Mt.FH/2+2.25);s.holes.push(hl);
 const g=new T.ExtrudeGeometry(s,{depth:2.54,bevelEnabled:false,curveSegments:12});const m=new T.Mesh(g,M.face);m.castShadow=true;m.receiveShadow=true;Gi.add(m)})();
function eye(x){const c=document.createElement('canvas');c.width=64;c.height=112;const k=c.getContext('2d');k.fillStyle='#afc4ff';k.beginPath();
 k.moveTo(32,0);k.arc(32,32,32,-Math.PI/2,0);k.lineTo(64,80);k.arc(32,80,32,0,Math.PI);k.lineTo(0,32);k.arc(32,32,32,Math.PI,Math.PI*1.5);k.fill();
 const e=new T.Mesh(new T.PlaneGeometry(13,23),new T.MeshBasicMaterial({map:new T.CanvasTexture(c),transparent:true}));e.position.set(x,Mt.scr[1]+2,Mt.scr[2]+.2);Gi.add(e)}
eye(-24);eye(24);
// the blend: parts shared by both shapes, then one group per shape
const NEW=new T.Group();scene.add(NEW);
mesh(Q,'neck',M.black,NEW);mesh(Q,'tbase',M.black,NEW);mesh(Q,'tring',M.black,NEW);mesh(Q,'cart',M.cart,NEW);mesh(Q,'label',M.lab0,NEW);
const SH={};
function halo(V){const pad=46,w=V.W+2*pad,d=V.D+2*pad,c=document.createElement('canvas'),s=4;c.width=w*s/2;c.height=d*s/2;const k=c.getContext('2d');
 k.scale(s/2,s/2);k.filter='blur(11px)';k.fillStyle='rgba(255,150,60,0.62)';k.beginPath();rrPath(k,V.W+10,V.D+10,Math.min(V.r+5,(V.W+10)/2),w/2,d/2);k.fill();
 const m=new T.Mesh(new T.PlaneGeometry(w,d),new T.MeshBasicMaterial({map:new T.CanvasTexture(c),transparent:true,blending:T.AdditiveBlending,depthWrite:false}));
 m.rotation.x=-Math.PI/2;m.position.set(0,.12,BM.zc);return m}
for(const k of ['A','B']){const g=new T.Group();scene.add(g);SH[k]=g;
 mesh(Q,k+'_top',M.frame,g);mesh(Q,k+'_rail',M.black,g);mesh(Q,k+'_liner',M.black,g);mesh(Q,k+'_slatA',M.slatA,g);mesh(Q,k+'_slatB',M.slatB,g);
 const w=mesh(Q,k+'_wall',M.wall,g);w.castShadow=false;const hl=halo(BM[k]);g.add(hl);g.userData.halo=hl}
const desk=new T.Mesh(new T.CircleGeometry(3200,96),new T.MeshStandardMaterial({color:0x1d1e21,roughness:.96}));desk.rotation.x=-Math.PI/2;desk.position.y=-.05;desk.receiveShadow=true;scene.add(desk);
function setMode(k,glow,head){NOW.visible=(k==='now');NEW.visible=(k!=='now');for(const n in SH){SH[n].visible=(n===k);SH[n].userData.halo.visible=!!glow}
 M.wall.emissiveIntensity=glow?1.0:0;G.visible=(head!==false);G.position.set(0,Mt.YO,Mt.ZO+(k==='now'?0:BM.zn));scene.updateMatrixWorld(true)}
const pcam=new T.PerspectiveCamera(30,800/720,1,6000),ocam=new T.OrthographicCamera(-1,1,1,-1,1,4000);let cam=pcam,CW=800,CH=720;
function view(az,el,dist,tx,ty,tz,w,h){cam=pcam;CW=w;CH=h;R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix();
 const a=az*Math.PI/180,e=el*Math.PI/180;cam.position.set(tx+dist*Math.sin(a)*Math.cos(e),ty+dist*Math.sin(e),tz+dist*Math.cos(a)*Math.cos(e));cam.lookAt(tx,ty,tz);cam.updateMatrixWorld();R.render(scene,cam)}
function topView(halfW,cx,cz,w,h){cam=ocam;CW=w;CH=h;R.setSize(w,h);const hh=halfW*h/w;cam.left=-halfW;cam.right=halfW;cam.top=hh;cam.bottom=-hh;cam.updateProjectionMatrix();
 cam.position.set(cx,1500,cz);cam.up.set(0,0,-1);cam.lookAt(cx,0,cz);cam.updateMatrixWorld();R.render(scene,cam)}
function proj(p){const v=new T.Vector3(...p).project(cam);return [(v.x+1)/2*CW,(1-v.y)/2*CH]}
function projLocal(p){const v=new T.Vector3(...p);Gi.localToWorld(v);v.project(cam);return [(v.x+1)/2*CW,(1-v.y)/2*CH]}
function bounds(){const b=new T.Box3().setFromObject(G);return [b.min.toArray(),b.max.toArray()]}
function leftmost(pts,y){let best=null;for(const [x,z] of pts){const p=proj([x,0,z]);if(!best||p[0]<best[0][0])best=[p,proj([x,y,z])]}return best}
window.__leftmost=leftmost;window.__setMode=setMode;window.__view=view;window.__top=topView;window.__bounds=bounds;
window.__proj=o=>Object.fromEntries(Object.entries(o).map(([k,p])=>[k,proj(p)]));
window.__projL=o=>Object.fromEntries(Object.entries(o).map(([k,p])=>[k,projLocal(p)]));
</script></body></html>'''
open('/home/claude/robot/stand2/blend/scene.html', 'w').write(html.replace('__DATA__', json.dumps(data)).replace('__BLEND__', json.dumps(bl)))
print('scene written')
