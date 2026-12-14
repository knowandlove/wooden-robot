import json
d = json.load(open('/home/claude/robot/fab/pill-slice/slice.json'))
html = r'''<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#17181a}canvas{display:block}</style>
<script src="file:///tmp/node_modules/three/build/three.min.js"></script></head><body><script>
const T=THREE, D=__DATA__, P=D.parts, Mt=D.meta;
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setPixelRatio(1);R.setSize(800,640);
R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;document.body.appendChild(R.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x17181a);scene.fog=new T.Fog(0x17181a,520,1100);
scene.add(new T.HemisphereLight(0xffffff,0x2a2520,.42));
const key=new T.DirectionalLight(0xfff0dd,.66);key.position.set(-160,300,330);key.castShadow=true;key.shadow.mapSize.set(2048,2048);
Object.assign(key.shadow.camera,{left:-140,right:140,top:160,bottom:-120,far:900});key.shadow.bias=-0.0006;key.shadow.normalBias=0.5;scene.add(key);
const rim=new T.DirectionalLight(0xbfd0ff,.34);rim.position.set(260,160,-200);scene.add(rim);
const fill=new T.DirectionalLight(0xffe6c8,.26);fill.position.set(200,60,330);scene.add(fill);
function geom(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(u.buffer),3));g.computeVertexNormals();return g}
const mk=o=>new T.MeshStandardMaterial(o);
const M={black:mk({color:0x242528,roughness:.6}),slatA:mk({color:0xd9bd8e,roughness:.78}),slatB:mk({color:0xd0b382,roughness:.78}),top:mk({color:0xdcc196,roughness:.72}),top2:mk({color:0xd6ba8c,roughness:.72})};
function mesh(n,mat){const m=new T.Mesh(geom(P[n]),mat);m.castShadow=true;m.receiveShadow=true;scene.add(m);return m}
const frame=mesh('frame',M.black),cap1=mesh('cap1',M.top2),cap2=mesh('cap2',M.top),slats=[];
const pucks=new T.Group();scene.add(pucks);[-1,1].forEach(s=>{const a=s*(Mt.half-0.06),c=new T.Mesh(new T.CylinderGeometry(6,6,3,40),M.black);c.position.set(60*Math.sin(a),1.5,60*Math.cos(a));c.castShadow=true;pucks.add(c)});
for(let i=0;i<Mt.n;i++)slats.push(mesh('slat'+i,i%2?M.slatB:M.slatA));
// light behind the posts: a warm sheet standing where a strip of paper would go
const gl=new T.Mesh(new T.CylinderGeometry(Mt.r_back-Mt.post_t-0.6,Mt.r_back-Mt.post_t-0.6,40,48,1,true,-Mt.half,2*Mt.half),
  new T.MeshBasicMaterial({color:0xffa24a,side:T.DoubleSide}));gl.position.set(0,28.5,0);scene.add(gl);
const hc=document.createElement('canvas');hc.width=256;hc.height=256;const hk=hc.getContext('2d');const gr=hk.createRadialGradient(128,128,10,128,128,128);
gr.addColorStop(0,'rgba(255,150,60,0.55)');gr.addColorStop(1,'rgba(255,150,60,0)');hk.fillStyle=gr;hk.fillRect(0,0,256,256);
const halo=new T.Mesh(new T.PlaneGeometry(150,70),new T.MeshBasicMaterial({map:new T.CanvasTexture(hc),transparent:true,blending:T.AdditiveBlending,depthWrite:false}));
halo.rotation.x=-Math.PI/2;halo.position.set(0,.1,74);scene.add(halo);
const desk=new T.Mesh(new T.CircleGeometry(1500,64),new T.MeshStandardMaterial({color:0x1d1e21,roughness:.96}));desk.rotation.x=-Math.PI/2;desk.position.y=-.05;desk.receiveShadow=true;scene.add(desk);
function setMode(k){const ex=(k==='exploded');gl.visible=!ex;halo.visible=!ex;pucks.visible=!ex;M.black.color.setHex(ex?0x3d3f44:0x242528);
 frame.position.set(0,ex?-3:0,0);slats.forEach((s,i)=>s.position.set(0,ex?-3:0,ex?26:0));cap1.position.set(0,ex?12:0,0);cap2.position.set(0,ex?24:0,0);scene.updateMatrixWorld(true)}
const cam=new T.PerspectiveCamera(30,800/640,1,4000);let CW=800,CH=640;
function view(az,el,dist,tx,ty,tz,w,h){CW=w;CH=h;R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix();const a=az*Math.PI/180,e=el*Math.PI/180;
 cam.position.set(tx+dist*Math.sin(a)*Math.cos(e),ty+dist*Math.sin(e),tz+dist*Math.cos(a)*Math.cos(e));cam.lookAt(tx,ty,tz);cam.updateMatrixWorld();R.render(scene,cam)}
function proj(p){const v=new T.Vector3(...p).project(cam);return [(v.x+1)/2*CW,(1-v.y)/2*CH]}
window.__setMode=setMode;window.__view=view;window.__proj=o=>Object.fromEntries(Object.entries(o).map(([k,p])=>[k,proj(p)]));
</script></body></html>'''
open('scene.html', 'w').write(html.replace('__DATA__', json.dumps(d)))
print('scene written')
