import json
d = json.load(open('/home/claude/robot/fab/neck-motor-test/guide/kit.json'))
html = r'''<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#17181a}canvas{display:block}</style>
<script src="file:///tmp/node_modules/three/build/three.min.js"></script></head><body><script>
const T=THREE, D=__DATA__, P=D.parts, Mt=D.meta;
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setPixelRatio(1);R.setSize(800,600);
R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;document.body.appendChild(R.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x17181a);scene.fog=new T.Fog(0x17181a,1000,2100);
scene.add(new T.HemisphereLight(0xffffff,0x2a2520,.50));
const key=new T.DirectionalLight(0xfff0dd,.60);key.position.set(-160,300,220);key.castShadow=true;key.shadow.mapSize.set(2048,2048);
Object.assign(key.shadow.camera,{left:-140,right:140,top:160,bottom:-140,far:900});key.shadow.bias=-0.0006;key.shadow.normalBias=0.4;scene.add(key);
const rim=new T.DirectionalLight(0xbfd0ff,.42);rim.position.set(240,140,-200);scene.add(rim);
const fill=new T.DirectionalLight(0xffe6c8,.38);fill.position.set(180,80,260);scene.add(fill);
const back=new T.DirectionalLight(0xffffff,.34);back.position.set(-100,160,-300);scene.add(back);
const under=new T.DirectionalLight(0xffffff,0);under.position.set(40,-300,120);scene.add(under);
function geom(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(u.buffer),3));g.computeVertexNormals();return g}
const mk=o=>new T.MeshStandardMaterial(o);
const M={part:mk({color:0x5c606a,roughness:.55}),servo:mk({color:0x2a2c32,roughness:.36}),seam:mk({color:0x3d4048,roughness:.4}),label:mk({color:0x7d8088,roughness:.7}),sock:mk({color:0xcfccc4,roughness:.6}),alu:mk({color:0xd2d5db,metalness:.5,roughness:.3}),
 steel:mk({color:0xaeb2ba,metalness:.6,roughness:.35}),white:mk({color:0xe9e6de,roughness:.6}),wire:mk({color:0x2a2b2e,roughness:.7}),ghost:mk({color:0x4b4e56,roughness:.55,transparent:true,opacity:.28,depthWrite:false})};
function mesh(n,mat,parent){const m=new T.Mesh(geom(P[n]),mat);m.castShadow=true;m.receiveShadow=true;(parent||scene).add(m);return m}
const G={};for(const k of ['stand','servo','horn','pointer','bolts','ctr','screws','plug','pprint']){G[k]=new T.Group();scene.add(G[k])}
const standM=mesh('stand',M.part,G.stand);mesh('sv_body',M.servo,G.servo);mesh('sv_idler',M.servo,G.servo);mesh('ports',M.sock,G.servo);mesh('sv_label',M.label,G.servo);mesh('sv_seams',M.seam,G.servo);mesh('sv_spline',M.alu,G.servo);mesh('horn',M.alu,G.horn);
mesh('pointer',M.part,G.pointer);mesh('bolts',M.steel,G.bolts);mesh('ctr',M.steel,G.ctr);mesh('body_screws',mk({color:0x9a9da6,metalness:.1,roughness:.75}),G.screws);mesh('plug',M.white,G.plug);mesh('wire',mk({color:0x8a8d94,roughness:.7}),G.plug);
mesh('pointer_print',M.part,G.pprint);
const desk=new T.Mesh(new T.CircleGeometry(2600,64),new T.MeshStandardMaterial({color:0x1d1e21,roughness:.96}));desk.rotation.x=-Math.PI/2;desk.position.y=-.05;desk.receiveShadow=true;scene.add(desk);
function setMode(m){
 for(const k in G){G[k].visible=true;G[k].position.set(0,0,0);G[k].rotation.set(0,0,0)}
 desk.visible=true;under.intensity=0;standM.material=M.part;G.pprint.visible=false;
 if(m==='parts'){for(const k of ['servo','horn','pointer','bolts','ctr','screws','plug'])G[k].visible=false;G.stand.position.set(-34,0,-14);G.pprint.visible=true;G.pprint.position.set(34,0,0)}
 if(m==='explode'){desk.visible=false;under.intensity=.35;G.stand.position.y=0;G.servo.position.y=26;G.horn.position.y=40;G.ctr.position.y=52;G.pointer.position.y=62;G.bolts.position.y=78;G.screws.position.y=-24;G.plug.visible=false}
 if(m==='built'){G.plug.visible=true}
 if(m==='under'){desk.visible=false;under.intensity=.85;G.plug.visible=false}
 if(m==='back'){G.pointer.rotation.y=0}
 scene.updateMatrixWorld(true)}
const cam=new T.PerspectiveCamera(30,800/600,1,5000);let CW=800,CH=600;
function view(az,el,dist,tx,ty,tz,w,h){CW=w;CH=h;R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix();const a=az*Math.PI/180,e=el*Math.PI/180;
 cam.up.set(0,1,0);cam.position.set(tx+dist*Math.sin(a)*Math.cos(e),ty+dist*Math.sin(e),tz+dist*Math.cos(a)*Math.cos(e));cam.lookAt(tx,ty,tz);cam.updateMatrixWorld();R.render(scene,cam)}
function proj(p){const v=new T.Vector3(...p).project(cam);return [(v.x+1)/2*CW,(1-v.y)/2*CH]}
window.__setMode=setMode;window.__view=view;window.__proj=o=>Object.fromEntries(Object.entries(o).map(([k,p])=>[k,proj(p)]));
</script></body></html>'''
open('scene.html', 'w').write(html.replace('__DATA__', json.dumps(d)))
print('scene written')
