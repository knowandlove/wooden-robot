import json
fr = json.load(open('/home/claude/robot/fab/pill-frame/frame.json')); tp = json.load(open('/home/claude/robot/fab/pill-top/top.json')); base = json.load(open('/home/claude/robot/stand2/parts.json'))
ln = json.load(open('/home/claude/robot/fab/pill-liner/liner.json'))
d = dict(parts=dict(frame=fr['parts']['frame'], slats=fr['parts']['slats'], yoga=base['parts']['yoga'], top_low=tp['parts']['top_low'], top_up=tp['parts']['top_up'],
                    liner=ln['parts']['liner'], cart=ln['parts']['cart'], magnets=ln['parts']['magnets']), meta=dict(feet_xz=fr['meta']['feet_xz']))
html = r'''<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#17181a}canvas{display:block}</style>
<script src="file:///tmp/node_modules/three/build/three.min.js"></script></head><body><script>
const T=THREE, D=__DATA__, P=D.parts, Mt=D.meta;
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setPixelRatio(1);R.setSize(800,600);
R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;document.body.appendChild(R.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x17181a);scene.fog=new T.Fog(0x17181a,1000,2100);
scene.add(new T.HemisphereLight(0xffffff,0x2a2520,.42));
const key=new T.DirectionalLight(0xfff0dd,.54);key.position.set(-260,460,340);key.castShadow=true;key.shadow.mapSize.set(2048,2048);
Object.assign(key.shadow.camera,{left:-280,right:280,top:320,bottom:-280,far:1700});key.shadow.bias=-0.0006;key.shadow.normalBias=0.6;scene.add(key);
const rim=new T.DirectionalLight(0xbfd0ff,.32);rim.position.set(360,200,-300);scene.add(rim);
const fill=new T.DirectionalLight(0xffe6c8,.34);fill.position.set(260,120,400);scene.add(fill);
const back=new T.DirectionalLight(0xffffff,.26);back.position.set(-140,240,-460);scene.add(back);
function geom(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(u.buffer),3));g.computeVertexNormals();return g}
const mk=o=>new T.MeshStandardMaterial(o);
const M={black:mk({color:0x26272a,roughness:.6}),liner:mk({color:0x34363b,roughness:.55}),slat:mk({color:0xd9bd8e,roughness:.78}),alu:mk({color:0x9fa2a8,metalness:.15,roughness:.5}),
 wood:mk({color:0xdcc195,roughness:.8}),edge:mk({color:0x3b2a1e,roughness:.9}),cart:mk({color:0xc09a62,roughness:.7}),mag:mk({color:0xd8dbe0,metalness:.85,roughness:.25})};
function mesh(n,mat,parent){const m=new T.Mesh(geom(P[n]),mat);m.castShadow=true;m.receiveShadow=true;(parent||scene).add(m);return m}
function split(n,matFace,matEdge,parent){const g=geom(P[n]),p=g.getAttribute('position').array,fa=[],ed=[];
 for(let i=0;i<p.length;i+=9){const ax=p[i+3]-p[i],ay=p[i+4]-p[i+1],az=p[i+5]-p[i+2],bx=p[i+6]-p[i],by=p[i+7]-p[i+1],bz=p[i+8]-p[i+2];
  const nx=ay*bz-az*by,ny=az*bx-ax*bz,nz=ax*by-ay*bx,l=Math.hypot(nx,ny,nz)||1;(Math.abs(ny/l)>0.7?fa:ed).push(...p.slice(i,i+9))}
 for(const [arr,mat] of [[fa,matFace],[ed,matEdge]]){const gg=new T.BufferGeometry();gg.setAttribute('position',new T.BufferAttribute(new Float32Array(arr),3));gg.computeVertexNormals();
  const m=new T.Mesh(gg,mat);m.castShadow=true;m.receiveShadow=true;parent.add(m)}}
const BASE=new T.Group();scene.add(BASE);mesh('frame',M.black,BASE);mesh('slats',M.slat,BASE);mesh('yoga',M.alu,BASE);
Mt.feet_xz.forEach(([x,z])=>{const c=new T.Mesh(new T.CylinderGeometry(6,6,3,40),M.black);c.position.set(x,1.5,z);BASE.add(c)});
const TOP=new T.Group();scene.add(TOP);split('top_low',M.wood,M.edge,TOP);split('top_up',M.wood,M.edge,TOP);
const liner=mesh('liner',M.liner),cart=mesh('cart',M.cart),mags=mesh('magnets',M.mag);
const desk=new T.Mesh(new T.CircleGeometry(2600,64),new T.MeshStandardMaterial({color:0x1d1e21,roughness:.96}));desk.rotation.x=-Math.PI/2;desk.position.y=-.05;desk.receiveShadow=true;scene.add(desk);
function setMode(m){ // 'parts': the top turned over on the desk with the liner and magnets above it; 'built': everything in place
 if(m==='parts'){BASE.visible=false;TOP.rotation.x=Math.PI;TOP.position.set(0,56.68,0);liner.rotation.x=Math.PI;liner.position.set(0,56.68+16,0);mags.rotation.x=Math.PI;mags.position.set(0,56.68+34,0);cart.visible=false}
 else{BASE.visible=true;TOP.rotation.x=0;TOP.position.set(0,0,0);liner.rotation.x=0;liner.position.set(0,0,0);mags.rotation.x=0;mags.position.set(0,0,0);cart.visible=true}
 scene.updateMatrixWorld(true)}
const cam=new T.PerspectiveCamera(30,800/600,1,5000);let CW=800,CH=600;
function view(az,el,dist,tx,ty,tz,w,h){CW=w;CH=h;R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix();const a=az*Math.PI/180,e=el*Math.PI/180;
 cam.position.set(tx+dist*Math.sin(a)*Math.cos(e),ty+dist*Math.sin(e),tz+dist*Math.cos(a)*Math.cos(e));cam.lookAt(tx,ty,tz);cam.updateMatrixWorld();R.render(scene,cam)}
function proj(p){const v=new T.Vector3(...p).project(cam);return [(v.x+1)/2*CW,(1-v.y)/2*CH]}
window.__setMode=setMode;window.__view=view;window.__proj=o=>Object.fromEntries(Object.entries(o).map(([k,p])=>[k,proj(p)]));
</script></body></html>'''
open('scene.html', 'w').write(html.replace('__DATA__', json.dumps(d)))
print('scene written')
