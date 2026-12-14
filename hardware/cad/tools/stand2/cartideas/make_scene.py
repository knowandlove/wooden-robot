# Standalone three.js scene for the cartridge ideas: the review page's own meshes, lights and materials, plus the idea parts.
import json
d = json.load(open('/home/claude/robot/stand2/parts.json')); ideas = json.load(open('/home/claude/robot/stand2/cartideas/ideas.json'))
keep = ['yoga', 'cart', 'stand', 'tbase', 'tring', 'frame', 'disp', 'screws', 'bracket'] + [f'c{i}' for i in range(1, 12)] + \
       ['optB_' + n for n in ('hat', 'base', 'stand', 'screw', 'pcb', 'holder', 'lens', 'glass')]
data = dict(parts={k: d['parts'][k] for k in keep}, meta={k: d['meta'][k] for k in ('th', 'YO', 'ZO', 'scr', 'win')})
html = r'''<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#17181a}canvas{display:block}</style>
<script src="file:///tmp/node_modules/three/build/three.min.js"></script></head><body><script>
const T=THREE, DATA=__DATA__, IDEA=__IDEAS__, Mt=DATA.meta;
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setPixelRatio(1);R.setSize(800,720);
R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;document.body.appendChild(R.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x17181a);
scene.add(new T.HemisphereLight(0xffffff,0x2a2520,.55));
const key=new T.DirectionalLight(0xfff0dd,.8);key.position.set(-300,520,420);key.castShadow=true;key.shadow.mapSize.set(2048,2048);
Object.assign(key.shadow.camera,{left:-320,right:320,top:420,bottom:-320,far:2000});key.shadow.bias=-0.0006;key.shadow.normalBias=0.9;scene.add(key);
const rim=new T.DirectionalLight(0xbfd0ff,.45);rim.position.set(380,200,-320);scene.add(rim);
const fill=new T.DirectionalLight(0xffe6c8,.3);fill.position.set(200,80,460);scene.add(fill);
const back=new T.DirectionalLight(0xffffff,.35);back.position.set(-120,260,-460);scene.add(back);
function geom(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(u.buffer),3));g.computeVertexNormals();return g}
const mk=o=>new T.MeshStandardMaterial(o);
const M={alu:mk({color:0xc4c7cd,metalness:.15,roughness:.42}),woodA:mk({color:0xd9bd8e,roughness:.75}),woodB:mk({color:0xcfb07e,roughness:.75}),
 frame:mk({color:0xdcc196,roughness:.72}),cart:mk({color:0xc09a62,roughness:.7}),black:mk({color:0x232427,roughness:.62}),
 metal:mk({color:0xb9bdc3,metalness:.8,roughness:.32}),glass:mk({color:0x0a0c12,metalness:.2,roughness:.08}),fcBody:mk({color:0x1a1b1d,roughness:.42}),
 fcRing:mk({color:0x2e3034,metalness:.35,roughness:.35}),hat:mk({color:0x1b1c1e,roughness:.55}),disp:mk({color:0x2a2c31,roughness:.6}),pcb:mk({color:0x18261d,roughness:.6}),
 lab0:mk({color:0xe2743a,roughness:.6}),lab1:mk({color:0x3f9c93,roughness:.6}),lab2:mk({color:0xe0b03f,roughness:.6})};
function mesh(src,n,mat,parent){const m=new T.Mesh(geom(src[n]),mat);m.castShadow=true;m.receiveShadow=true;(parent||scene).add(m);return m}
const P=DATA.parts,Q=IDEA.parts;
mesh(P,'yoga',M.alu);
[-12,12].forEach(x=>{const d=new T.Mesh(new T.CircleGeometry(1,16),new T.MeshBasicMaterial({color:0x55595f}));d.position.set(x,32,Math.sqrt(65*65-x*x)+.1);d.rotation.y=x/65;scene.add(d)});
const COLLAR=new T.Group();scene.add(COLLAR);for(let i=1;i<=11;i++)mesh(P,'c'+i,i%2?M.woodA:M.woodB,COLLAR);
const UP=new T.Group();scene.add(UP);mesh(P,'stand',M.black,UP);mesh(P,'tbase',M.black,UP);mesh(P,'tring',M.black,UP);
const G=new T.Group(),Gi=new T.Group();G.add(Gi);UP.add(G);G.rotation.x=-Mt.th;G.position.set(0,Mt.YO,Mt.ZO);
mesh(P,'frame',M.frame,Gi);mesh(P,'disp',M.disp,Gi);mesh(P,'screws',M.metal,Gi);mesh(P,'bracket',M.black,Gi);
[['hat',M.hat],['base',M.black],['stand',M.black],['screw',M.black],['pcb',M.pcb],['holder',M.fcBody],['lens',M.fcRing],['glass',M.glass]].forEach(([n,m])=>mesh(P,'optB_'+n,m,Gi));
const scr=new T.Mesh(new T.PlaneGeometry(Mt.win[0],Mt.win[1]),new T.MeshStandardMaterial({color:0x0b0d11,roughness:.25}));scr.position.set(...Mt.scr);Gi.add(scr);
function eye(x){const c=document.createElement('canvas');c.width=64;c.height=112;const k=c.getContext('2d');k.fillStyle='#afc4ff';k.beginPath();
 k.moveTo(32,0);k.arc(32,32,32,-Math.PI/2,0);k.lineTo(64,80);k.arc(32,80,32,0,Math.PI);k.lineTo(0,32);k.arc(32,32,32,Math.PI,Math.PI*1.5);k.fill();
 const e=new T.Mesh(new T.PlaneGeometry(13,23),new T.MeshBasicMaterial({map:new T.CanvasTexture(c),transparent:true}));e.position.set(x,Mt.scr[1]+2,Mt.scr[2]+.2);Gi.add(e)}
eye(-24);eye(24);
const X={COLLAR:COLLAR};
X.cart0=mesh(P,'cart',M.cart);
X.i1_shoulder=mesh(Q,'i1_shoulder',M.black);X.i1_label=mesh(Q,'i1_label',M.lab0);X.cap=mesh(Q,'cap',M.black);
X.i2_holster=mesh(Q,'i2_holster',M.black,Gi);X.i2_cart=mesh(Q,'i2_cart',M.cart,Gi);X.i2_label=mesh(Q,'i2_label',M.lab0,Gi);
X.i3_sleeve=mesh(Q,'i3_sleeve',M.black,Gi);X.i3_disk=mesh(Q,'i3_disk',M.cart,Gi);X.i3_label=mesh(Q,'i3_label',M.lab0,Gi);
X.i4_dock=mesh(Q,'i4_dock',M.woodA);X.i4_fin=mesh(Q,'i4_fin',M.black);
[0,1,2].forEach(i=>{X['i4_cart'+i]=mesh(Q,'i4_cart'+i,M.cart);X['i4_label'+i]=mesh(Q,'i4_label'+i,M['lab'+i])});
const DR=IDEA.meta.drop;
const SETS={0:{drop:0,on:['COLLAR','cart0']},1:{drop:0,on:['i1_shoulder','cart0','i1_label']},2:{drop:DR,on:['cap','i2_holster','i2_cart','i2_label']},
 3:{drop:DR,on:['cap','i3_sleeve','i3_disk','i3_label']},4:{drop:DR,on:['cap','i4_dock','i4_fin','i4_cart0','i4_label0','i4_cart1','i4_label1','i4_cart2','i4_label2']}};
function setIdea(k){const s=SETS[k];for(const n in X)X[n].visible=s.on.includes(n);UP.position.y=-s.drop;scene.updateMatrixWorld(true)}
const desk=new T.Mesh(new T.CircleGeometry(1200,64),new T.MeshStandardMaterial({color:0x1d1e21,roughness:.96}));desk.rotation.x=-Math.PI/2;desk.position.y=-.05;desk.receiveShadow=true;scene.add(desk);
const cam=new T.PerspectiveCamera(30,800/720,1,6000);let CW=800,CH=720;
function view(az,el,dist,tx,ty,tz,w,h){CW=w;CH=h;R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix();
 const a=az*Math.PI/180,e=el*Math.PI/180;cam.position.set(tx+dist*Math.sin(a)*Math.cos(e),ty+dist*Math.sin(e),tz+dist*Math.cos(a)*Math.cos(e));cam.lookAt(tx,ty,tz);cam.updateMatrixWorld();R.render(scene,cam)}
function proj(p){const v=new T.Vector3(...p).project(cam);return [(v.x+1)/2*CW,(1-v.y)/2*CH]}
function projLocal(p){const v=new T.Vector3(...p);Gi.localToWorld(v);v.project(cam);return [(v.x+1)/2*CW,(1-v.y)/2*CH]}
window.__setIdea=setIdea;window.__view=view;window.__proj=o=>Object.fromEntries(Object.entries(o).map(([k,p])=>[k,proj(p)]));
window.__projL=o=>Object.fromEntries(Object.entries(o).map(([k,p])=>[k,projLocal(p)]));
</script></body></html>'''
open('/home/claude/robot/stand2/cartideas/scene.html', 'w').write(html.replace('__DATA__', json.dumps(data)).replace('__IDEAS__', json.dumps(ideas)))
print('scene written', len(html)//1024, 'KB of code')
