# Motor-in-the-neck review scene: the real head on the pill base as it is being built, with the neck that holds the motor.
import json
d = json.load(open('/home/claude/robot/stand2/parts.json')); bl = json.load(open('/home/claude/robot/stand2/blend/blend.json'))
fr = json.load(open('/home/claude/robot/fab/pill-frame/frame.json')); tp = json.load(open('/home/claude/robot/fab/pill-top/top.json')); mo = json.load(open('motor.json'))
keep = ['yoga', 'frame', 'disp', 'screws', 'bracket'] + ['optB_' + n for n in ('hat', 'base', 'stand', 'screw', 'pcb', 'holder', 'lens', 'glass')]
P = {k: d['parts'][k] for k in keep}
P.update(pframe=fr['parts']['frame'], slats=fr['parts']['slats'], top_low=tp['parts']['top_low'], top_up=tp['parts']['top_up'],
         cart=bl['parts']['cart'], label=bl['parts']['label'], liner=bl['parts']['A_liner'], **{'m_' + k: v for k, v in mo['parts'].items()})
data = dict(parts=P, meta=dict({k: d['meta'][k] for k in ('th', 'YO', 'ZO', 'scr', 'win', 'FH')}, zn=mo['meta']['zn'], cables=mo['meta']['cables'], feet_xz=fr['meta']['feet_xz']))
html = r'''<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#17181a}canvas{display:block}</style>
<script src="file:///tmp/node_modules/three/build/three.min.js"></script></head><body><script>
const T=THREE, DATA=__DATA__, Mt=DATA.meta, P=DATA.parts, ZN=Mt.zn;
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setPixelRatio(1);R.setSize(800,720);
R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;document.body.appendChild(R.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x17181a);scene.fog=new T.Fog(0x17181a,1150,2400);
scene.add(new T.HemisphereLight(0xffffff,0x2a2520,.40));
const key=new T.DirectionalLight(0xfff0dd,.60);key.position.set(-300,520,420);key.castShadow=true;key.shadow.mapSize.set(2048,2048);
Object.assign(key.shadow.camera,{left:-320,right:320,top:420,bottom:-320,far:2000});key.shadow.bias=-0.0006;key.shadow.normalBias=0.9;scene.add(key);
const rim=new T.DirectionalLight(0xbfd0ff,.34);rim.position.set(380,200,-320);scene.add(rim);
const fill=new T.DirectionalLight(0xffe6c8,.25);fill.position.set(200,80,460);scene.add(fill);
const back=new T.DirectionalLight(0xffffff,.30);back.position.set(-120,260,-460);scene.add(back);
function geom(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(u.buffer),3));g.computeVertexNormals();return g}
const mk=o=>new T.MeshStandardMaterial(o);
const M={alu:mk({color:0x9fa2a8,metalness:.15,roughness:.5}),frame:mk({color:0xdcc196,roughness:.72}),face:mk({color:0xe0c69c,roughness:.72}),cart:mk({color:0xc09a62,roughness:.7}),
 black:mk({color:0x232427,roughness:.62}),neck:mk({color:0x2b2c30,roughness:.6}),neckU:mk({color:0x2b2c30,roughness:.6}),ring:mk({color:0x2b2c30,roughness:.6}),
 metal:mk({color:0xb9bdc3,metalness:.8,roughness:.32}),glass:mk({color:0x0a0c12,metalness:.2,roughness:.08}),fcBody:mk({color:0x1a1b1d,roughness:.42}),
 fcRing:mk({color:0x2e3034,metalness:.35,roughness:.35}),hat:mk({color:0x1b1c1e,roughness:.55}),disp:mk({color:0x2a2c31,roughness:.6}),pcb:mk({color:0x18261d,roughness:.6}),
 lab0:mk({color:0xe2743a,roughness:.6}),slat:mk({color:0xd9bd8e,roughness:.78}),top:mk({color:0xdcc195,roughness:.8}),edge:mk({color:0x3b2a1e,roughness:.9}),
 servo:mk({color:0xf08a3c,roughness:.5,emissive:0x5a2a08,emissiveIntensity:.6}),horn:mk({color:0xd8dbe0,metalness:.6,roughness:.35}),cable:mk({color:0x6fb6ff,roughness:.5,emissive:0x12304f,emissiveIntensity:.7})};
function mesh(n,mat,parent){const m=new T.Mesh(geom(P[n]),mat);m.castShadow=true;m.receiveShadow=true;(parent||scene).add(m);return m}
function split(n,matFace,matEdge){const g=geom(P[n]),p=g.getAttribute('position').array,fa=[],ed=[];
 for(let i=0;i<p.length;i+=9){const ax=p[i+3]-p[i],ay=p[i+4]-p[i+1],az=p[i+5]-p[i+2],bx=p[i+6]-p[i],by=p[i+7]-p[i+1],bz=p[i+8]-p[i+2];
  const nx=ay*bz-az*by,ny=az*bx-ax*bz,nz=ax*by-ay*bx,l=Math.hypot(nx,ny,nz)||1;(Math.abs(ny/l)>0.7?fa:ed).push(...p.slice(i,i+9))}
 for(const [arr,mat] of [[fa,matFace],[ed,matEdge]]){const gg=new T.BufferGeometry();gg.setAttribute('position',new T.BufferAttribute(new Float32Array(arr),3));gg.computeVertexNormals();
  const m=new T.Mesh(gg,mat);m.castShadow=true;m.receiveShadow=true;scene.add(m)}}
// the base as it is being built
const yoga=mesh('yoga',M.alu);mesh('pframe',M.black);mesh('slats',M.slat);split('top_low',M.top,M.edge);split('top_up',M.top,M.edge);
mesh('cart',M.cart);mesh('label',M.lab0);mesh('liner',M.black);
Mt.feet_xz.forEach(([x,z])=>{const c=new T.Mesh(new T.CylinderGeometry(6,6,3,40),M.black);c.position.set(x,1.5,z);scene.add(c)});
// fixed neck, ring, motor
const lower=mesh('m_lower',M.neck),ring=mesh('m_ring',M.ring),servo=mesh('m_servo',M.servo),horn=mesh('m_horn',M.horn);
// what turns: upper neck and the head, about the neck's axis
const ROT=new T.Group();ROT.position.set(0,0,ZN);scene.add(ROT);
const upper=mesh('m_upper',M.neckU,ROT);upper.position.set(0,0,-ZN);
const G=new T.Group(),Gi=new T.Group();G.add(Gi);ROT.add(G);G.rotation.x=-Mt.th;G.position.set(0,Mt.YO,Mt.ZO);
const HEAD=[];function hm(n,mat){const m=mesh(n,mat,Gi);HEAD.push(m);return m}
hm('frame',M.frame);hm('disp',M.disp);hm('screws',M.metal);hm('bracket',M.black);
[['hat',M.hat],['base',M.black],['stand',M.black],['screw',M.black],['pcb',M.pcb],['holder',M.fcBody],['lens',M.fcRing],['glass',M.glass]].forEach(([n,m])=>hm('optB_'+n,m));
const scr=new T.Mesh(new T.PlaneGeometry(Mt.win[0],Mt.win[1]),new T.MeshStandardMaterial({color:0x0b0d11,roughness:.25}));scr.position.set(...Mt.scr);Gi.add(scr);
function rrPath(p,w,h,r,cx,cy){const x=cx-w/2,y=cy-h/2;p.moveTo(x+r,y);p.lineTo(x+w-r,y);p.quadraticCurveTo(x+w,y,x+w,y+r);p.lineTo(x+w,y+h-r);
 p.quadraticCurveTo(x+w,y+h,x+w-r,y+h);p.lineTo(x+r,y+h);p.quadraticCurveTo(x,y+h,x,y+h-r);p.lineTo(x,y+r);p.quadraticCurveTo(x,y,x+r,y)}
(function(){const s=new T.Shape();rrPath(s,198,Mt.FH,16,0,Mt.FH/2);const hl=new T.Path();rrPath(hl,147,81.5,4,0,Mt.FH/2+2.25);s.holes.push(hl);
 const g=new T.ExtrudeGeometry(s,{depth:2.54,bevelEnabled:false,curveSegments:12});const m=new T.Mesh(g,M.face);m.castShadow=true;m.receiveShadow=true;Gi.add(m)})();
function eye(x){const c=document.createElement('canvas');c.width=64;c.height=112;const k=c.getContext('2d');k.fillStyle='#afc4ff';k.beginPath();
 k.moveTo(32,0);k.arc(32,32,32,-Math.PI/2,0);k.lineTo(64,80);k.arc(32,80,32,0,Math.PI);k.lineTo(0,32);k.arc(32,32,32,Math.PI,Math.PI*1.5);k.fill();
 const e=new T.Mesh(new T.PlaneGeometry(13,23),new T.MeshBasicMaterial({map:new T.CanvasTexture(c),transparent:true}));e.position.set(x,Mt.scr[1]+2,Mt.scr[2]+.2);Gi.add(e)}
eye(-24);eye(24);
// cables (shown in the see-through view): they hang from the head and drop into the fixed neck
const CAB=new T.Group();scene.add(CAB);
Mt.cables.forEach(pts=>{const c=new T.CatmullRomCurve3(pts.map(p=>new T.Vector3(p[0],p[1],p[2]+ZN)));const m=new T.Mesh(new T.TubeGeometry(c,60,1.6,10,false),M.cable);CAB.add(m)});
const desk=new T.Mesh(new T.CircleGeometry(3200,96),new T.MeshStandardMaterial({color:0x1d1e21,roughness:.96}));desk.rotation.x=-Math.PI/2;desk.position.y=-.05;desk.receiveShadow=true;scene.add(desk);
function setMode(turn,xray){ROT.rotation.y=turn*Math.PI/180;
 for(const m of [M.neck,M.neckU,M.ring]){m.transparent=!!xray;m.opacity=xray?0.24:1;m.depthWrite=!xray;m.needsUpdate=true}
 servo.visible=horn.visible=CAB.visible=!!xray;for(const mm of [M.frame,M.disp,M.black]){mm.transparent=!!xray;mm.opacity=xray?0.55:1;mm.needsUpdate=true}lower.castShadow=upper.castShadow=ring.castShadow=!xray;scene.updateMatrixWorld(true)}
const cam=new T.PerspectiveCamera(30,800/720,1,6000);let CW=800,CH=720;
function view(az,el,dist,tx,ty,tz,w,h){CW=w;CH=h;R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix();
 const a=az*Math.PI/180,e=el*Math.PI/180;cam.position.set(tx+dist*Math.sin(a)*Math.cos(e),ty+dist*Math.sin(e),tz+dist*Math.cos(a)*Math.cos(e));cam.lookAt(tx,ty,tz);cam.updateMatrixWorld();R.render(scene,cam)}
function proj(p){const v=new T.Vector3(...p).project(cam);return [(v.x+1)/2*CW,(1-v.y)/2*CH]}
window.__setMode=setMode;window.__view=view;window.__proj=o=>Object.fromEntries(Object.entries(o).map(([k,p])=>[k,proj(p)]));
</script></body></html>'''
open('scene.html', 'w').write(html.replace('__DATA__', json.dumps(data)))
print('scene written')
