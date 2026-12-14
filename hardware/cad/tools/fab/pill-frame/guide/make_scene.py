import json
d = json.load(open('/home/claude/robot/fab/pill-frame/frame.json')); base = json.load(open('/home/claude/robot/stand2/parts.json'))
d['parts']['yoga'] = base['parts']['yoga']
html = r'''<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#17181a}canvas{display:block}</style>
<script src="file:///tmp/node_modules/three/build/three.min.js"></script></head><body><script>
const T=THREE, D=__DATA__, P=D.parts, Mt=D.meta;
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setPixelRatio(1);R.setSize(800,600);
R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;document.body.appendChild(R.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x17181a);scene.fog=new T.Fog(0x17181a,900,1900);
scene.add(new T.HemisphereLight(0xffffff,0x2a2520,.44));
const key=new T.DirectionalLight(0xfff0dd,.66);key.position.set(-260,420,380);key.castShadow=true;key.shadow.mapSize.set(2048,2048);
Object.assign(key.shadow.camera,{left:-260,right:260,top:260,bottom:-260,far:1600});key.shadow.bias=-0.0006;key.shadow.normalBias=0.6;scene.add(key);
const rim=new T.DirectionalLight(0xbfd0ff,.36);rim.position.set(360,200,-300);scene.add(rim);
const fill=new T.DirectionalLight(0xffe6c8,.28);fill.position.set(220,80,420);scene.add(fill);
const back=new T.DirectionalLight(0xffffff,.3);back.position.set(-140,240,-460);scene.add(back);
function geom(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(u.buffer),3));g.computeVertexNormals();return g}
const mk=o=>new T.MeshStandardMaterial(o);
const M={black:mk({color:0x3a3c41,roughness:.6}),slat:mk({color:0xd9bd8e,roughness:.78}),alu:mk({color:0xc4c7cd,metalness:.15,roughness:.42})};
function mesh(n,mat){const m=new T.Mesh(geom(P[n]),mat);m.castShadow=true;m.receiveShadow=true;scene.add(m);return m}
const frame=mesh('frame',M.black),slats=mesh('slats',M.slat),yoga=mesh('yoga',M.alu);
const feet=new T.Group();scene.add(feet);Mt.feet_xz.forEach(([x,z])=>{const c=new T.Mesh(new T.CylinderGeometry(6,6,3,40),M.black);c.position.set(x,1.5,z);c.castShadow=true;feet.add(c)});
const desk=new T.Mesh(new T.CircleGeometry(2600,64),new T.MeshStandardMaterial({color:0x1d1e21,roughness:.96}));desk.rotation.x=-Math.PI/2;desk.position.y=-.05;desk.receiveShadow=true;scene.add(desk);
function setMode(sl,yg){slats.visible=!!sl;yoga.visible=!!yg;M.black.color.setHex(sl?0x26272a:0x3a3c41);scene.updateMatrixWorld(true)}
const cam=new T.PerspectiveCamera(30,800/600,1,5000);let CW=800,CH=600;
function view(az,el,dist,tx,ty,tz,w,h){CW=w;CH=h;R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix();const a=az*Math.PI/180,e=el*Math.PI/180;
 cam.position.set(tx+dist*Math.sin(a)*Math.cos(e),ty+dist*Math.sin(e),tz+dist*Math.cos(a)*Math.cos(e));cam.lookAt(tx,ty,tz);cam.updateMatrixWorld();R.render(scene,cam)}
function proj(p){const v=new T.Vector3(...p).project(cam);return [(v.x+1)/2*CW,(1-v.y)/2*CH]}
window.__setMode=setMode;window.__view=view;window.__proj=o=>Object.fromEntries(Object.entries(o).map(([k,p])=>[k,proj(p)]));
</script></body></html>'''
open('scene.html', 'w').write(html.replace('__DATA__', json.dumps(d)))
print('scene written')
