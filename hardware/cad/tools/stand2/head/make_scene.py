# Screen-case redo, concept pictures (9 Dec 2026). Pill base + neck from the blend model; heads drawn here as simple shapes.
import json
d = json.load(open('/home/claude/robot/stand2/parts.json')); bl = json.load(open('/home/claude/robot/stand2/blend/blend.json'))
data = dict(parts={k: d['parts'][k] for k in ('yoga', 'frame', 'disp', 'screws', 'bracket')}, meta={k: d['meta'][k] for k in ('th', 'YO', 'ZO', 'scr', 'win', 'FH')})
blk = {k: bl['parts'][k] for k in ('neck', 'tbase', 'tring', 'cart', 'label', 'A_top', 'A_wall', 'A_rail', 'A_liner', 'A_slatA', 'A_slatB')}
html = r'''<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#17181a}canvas{display:block}</style>
<script src="file:///tmp/node_modules/three/build/three.min.js"></script></head><body><script>
const T=THREE, DATA=__DATA__, Q=__BLEND__, Mt=DATA.meta, BM=__BM__, CB=__CB__;
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setPixelRatio(1);R.setSize(800,720);
R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;document.body.appendChild(R.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x17181a);scene.fog=new T.Fog(0x17181a,1150,2400);
scene.add(new T.HemisphereLight(0xffffff,0x2a2520,.40));
const key=new T.DirectionalLight(0xfff0dd,.64);key.position.set(-300,520,420);key.castShadow=true;key.shadow.mapSize.set(2048,2048);
Object.assign(key.shadow.camera,{left:-320,right:320,top:420,bottom:-320,far:2000});key.shadow.bias=-0.0006;key.shadow.normalBias=0.9;scene.add(key);
const rim=new T.DirectionalLight(0xbfd0ff,.34);rim.position.set(380,200,-320);scene.add(rim);
const fill=new T.DirectionalLight(0xffe6c8,.25);fill.position.set(200,80,460);scene.add(fill);
const back=new T.DirectionalLight(0xffffff,.30);back.position.set(-120,260,-460);scene.add(back);
function geom(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(u.buffer),3));g.computeVertexNormals();return g}
const mk=o=>new T.MeshStandardMaterial(o);
const M={alu:mk({color:0xc4c7cd,metalness:.15,roughness:.42}),frame:mk({color:0xdcc196,roughness:.72}),face:mk({color:0xe0c69c,roughness:.72}),
 cart:mk({color:0xc09a62,roughness:.7}),black:mk({color:0x232427,roughness:.62}),bezel:mk({color:0x18191b,roughness:.45}),metal:mk({color:0xb9bdc3,metalness:.8,roughness:.32}),
 glass:mk({color:0x07080b,metalness:.25,roughness:.10}),disp:mk({color:0x2a2c31,roughness:.6}),lab0:mk({color:0xe2743a,roughness:.6}),
 slatA:mk({color:0xd9bd8e,roughness:.78}),slatB:mk({color:0xd0b382,roughness:.78}),lens:mk({color:0x2e3034,metalness:.35,roughness:.3}),
 wall:mk({color:0x161617,roughness:.8,emissive:0xff9a3c,emissiveIntensity:1.0}),glow:mk({color:0x161617,roughness:.8,emissive:0xff9a3c,emissiveIntensity:1.0})};
function add(m,parent){m.castShadow=true;m.receiveShadow=true;(parent||scene).add(m);return m}
function mesh(src,n,mat,parent){return add(new T.Mesh(geom(src[n]),mat),parent)}
mesh(DATA.parts,'yoga',M.alu);
mesh(Q,'neck',M.black);mesh(Q,'tbase',M.black);mesh(Q,'tring',M.black);mesh(Q,'cart',M.cart);mesh(Q,'label',M.lab0);
mesh(Q,'A_top',M.frame);mesh(Q,'A_rail',M.black);mesh(Q,'A_liner',M.black);mesh(Q,'A_slatA',M.slatA);mesh(Q,'A_slatB',M.slatB);mesh(Q,'A_wall',M.wall).castShadow=false;
function rrS(w,h,r,cx,cy){const s=new T.Shape(),x0=cx-w/2,x1=cx+w/2,y0=cy-h/2,y1=cy+h/2;s.moveTo(x0+r,y0);s.lineTo(x1-r,y0);s.absarc(x1-r,y0+r,r,-Math.PI/2,0,false);
 s.lineTo(x1,y1-r);s.absarc(x1-r,y1-r,r,0,Math.PI/2,false);s.lineTo(x0+r,y1);s.absarc(x0+r,y1-r,r,Math.PI/2,Math.PI,false);s.lineTo(x0,y0+r);s.absarc(x0+r,y0+r,r,Math.PI,Math.PI*1.5,false);return s}
function slab(w,h,r,cy,z0,z1,mat,parent,hole){const s=rrS(w,h,r,0,cy);if(hole)s.holes.push(rrS(hole[0],hole[1],hole[2],0,hole[3]===undefined?cy:hole[3]));
 const g=new T.ExtrudeGeometry(s,{depth:z1-z0,bevelEnabled:false,curveSegments:16});const m=new T.Mesh(g,mat);m.position.z=z0;return add(m,parent)}
(function(){const pad=46,V=BM.A,w=V.W+2*pad,dd=V.D+2*pad,c=document.createElement('canvas'),s=4;c.width=w*s/2;c.height=dd*s/2;const k=c.getContext('2d');
 k.scale(s/2,s/2);k.filter='blur(11px)';k.fillStyle='rgba(255,150,60,0.62)';const W2=V.W+10,D2=V.D+10,r=Math.min(V.r+5,W2/2),x=w/2-W2/2,y=dd/2-D2/2;
 k.beginPath();k.moveTo(x+r,y);k.arcTo(x+W2,y,x+W2,y+D2,r);k.arcTo(x+W2,y+D2,x,y+D2,r);k.arcTo(x,y+D2,x,y,r);k.arcTo(x,y,x+W2,y,r);k.fill();
 const m=new T.Mesh(new T.PlaneGeometry(w,dd),new T.MeshBasicMaterial({map:new T.CanvasTexture(c),transparent:true,blending:T.AdditiveBlending,depthWrite:false}));
 m.rotation.x=-Math.PI/2;m.position.set(0,.12,BM.zc);scene.add(m)})();
// ---- the head: local frame u across, v up from the bottom edge, w out of the face; leans back like today's
const G=new T.Group();scene.add(G);G.rotation.x=-Mt.th;G.position.set(0,Mt.YO,Mt.ZO+BM.zn);
const HEAD={};function grp(k){const g=new T.Group();G.add(g);HEAD[k]=g;return g}
const F=2.54, CW_=178, CH_=132, CR=14, CY=CH_/2;                       // core that holds the screen and its board
function screenOn(g,cy,z){const gl=new T.Mesh(new T.PlaneGeometry(164.3,99.2),M.glass);gl.position.set(0,cy,z);g.add(gl);eyes(g,cy,z+.15)}
function eyes(g,cy,z){[-24,24].forEach(x=>{const c=document.createElement('canvas');c.width=64;c.height=112;const k=c.getContext('2d');k.fillStyle='#afc4ff';k.beginPath();
 k.moveTo(32,0);k.arc(32,32,32,-Math.PI/2,0);k.lineTo(64,80);k.arc(32,80,32,0,Math.PI);k.lineTo(0,32);k.arc(32,32,32,Math.PI,Math.PI*1.5);k.fill();
 const e=new T.Mesh(new T.PlaneGeometry(13,23),new T.MeshBasicMaterial({map:new T.CanvasTexture(c),transparent:true}));e.position.set(x,cy+2,z);g.add(e)})}
function lensDot(g,cy,z){const a=new T.Mesh(new T.CircleGeometry(3.2,24),M.lens);a.position.set(0,cy,z);g.add(a);const b=new T.Mesh(new T.CircleGeometry(1.6,20),M.glass);b.position.set(0,cy,z+.05);g.add(b)}
function bracket(g){const m=new T.Mesh(new T.BoxGeometry(42,34,5),M.black);m.position.set(0,14,-12.7-2.5-0.2);add(m,g)}
// today
(function(){const g=grp('now');mesh(DATA.parts,'frame',M.frame,g);mesh(DATA.parts,'disp',M.disp,g);mesh(DATA.parts,'screws',M.metal,g);mesh(DATA.parts,'bracket',M.black,g);
 const sc=new T.Mesh(new T.PlaneGeometry(Mt.win[0],Mt.win[1]),mk({color:0x0b0d11,roughness:.25}));sc.position.set(...Mt.scr);g.add(sc);
 slab(198,Mt.FH,16,Mt.FH/2,0,F,M.face,g,[147,81.5,4,Mt.FH/2+2.25]);eyes(g,Mt.scr[1],Mt.scr[2]+.2)})();
// 1 slat ring: black core, a ring of short slats round its edge, light between them
(function(){const g=grp('ring');slab(CW_,CH_,CR,CY,-12.7,F,M.bezel,g);const b=slab(CW_+1.2,CH_+1.2,CR+.6,CY,-11.2,F-1.5,M.glow,g,[CW_-.4,CH_-.4,CR-.2]);b.castShadow=false;
 screenOn(g,CY,F+.06);lensDot(g,CY+57.5,F+.08);bracket(g);
 const off=0.9+1.27,hx=CW_/2-CR,hy=CH_/2-CR,rr=CR+off,segs=[];let L=0;                    // walk the outline, one slat every pitch
 const lines=[[[-hx,-CH_/2-off],[hx,-CH_/2-off]],[[CW_/2+off,-hy],[CW_/2+off,hy]],[[hx,CH_/2+off],[-hx,CH_/2+off]],[[-CW_/2-off,hy],[-CW_/2-off,-hy]]];
 const arcs=[[hx,-hy,-90],[hx,hy,0],[-hx,hy,90],[-hx,-hy,180]];
 for(let i=0;i<4;i++){const [a,c]=lines[i],len=Math.hypot(c[0]-a[0],c[1]-a[1]);segs.push({t:'l',a,c,len});L+=len;const [cx,cy,a0]=arcs[i];segs.push({t:'a',cx,cy,a0,len:rr*Math.PI/2});L+=rr*Math.PI/2}
 const n=Math.round(L/11.45),pitch=L/n;window.__ring={n,pitch:pitch,gap:pitch-8,outer:[CW_+2*(off+1.27),CH_+2*(off+1.27)]};
 for(let k=0;k<n;k++){let s=(k+.5)*pitch,x,y,ang;for(const sg of segs){if(s<=sg.len){if(sg.t==='l'){const f=s/sg.len;x=sg.a[0]+(sg.c[0]-sg.a[0])*f;y=sg.a[1]+(sg.c[1]-sg.a[1])*f;ang=Math.atan2(sg.c[1]-sg.a[1],sg.c[0]-sg.a[0])}
   else{const th=(sg.a0+90*s/sg.len)*Math.PI/180;x=sg.cx+rr*Math.cos(th);y=sg.cy+rr*Math.sin(th);ang=th+Math.PI/2}break}s-=sg.len}
  const m=new T.Mesh(new T.BoxGeometry(8,2.54,16.2),k%2?M.slatA:M.slatB);m.position.set(x,y+CY,F-8.1+0.2);m.rotation.z=ang;add(m,g)}})();
// 2 wood back: black front, a shadow gap with light in it, a wooden back panel a little bigger
(function(){const g=grp('back');slab(CW_,CH_,CR,CY,-6.4,F,M.bezel,g);const b=slab(CW_-9,CH_-9,CR-4,CY,-8.6,-6.4,M.glow,g);b.castShadow=false;
 slab(CW_+9,CH_+9,CR+4.5,CY,-8.6-2*F,-8.6,M.frame,g);screenOn(g,CY,F+.06);lensDot(g,CY+57.5,F+.08);
 const m=new T.Mesh(new T.BoxGeometry(42,34,5),M.black);m.position.set(0,14,-8.6-2*F-2.7);add(m,g);window.__back={outer:[CW_+9,CH_+9],t:F+8.6+2*F}})();
// 3 no case: one thin black shell, thick only in the middle
(function(){const g=grp('bare');slab(CW_,CH_,CR,CY,-3.2,F,M.bezel,g);
 const s=rrS(CW_-18,CH_-18,CR-6,0,CY),ge=new T.ExtrudeGeometry(s,{depth:.6,bevelEnabled:true,bevelThickness:5,bevelSize:9,bevelSegments:10,curveSegments:16});
 const m=new T.Mesh(ge,M.bezel);m.position.z=-7.7;add(m,g);screenOn(g,CY,F+.06);lensDot(g,CY+57.5,F+.08);bracket(g);window.__bare={outer:[CW_,CH_],edge:F+3.2,mid:F+12.7}})();

// B with today's cables: the plugs need 28 mm beside the screen. cheek = room on the right only; wide = the same room both sides
function caseB(k,W,cxScreen,lensAt){const g=grp(k),H_=132;slab(W,H_,CR,CY,-6.4,F,M.bezel,g);const b=slab(W-9,H_-9,CR-4,CY,-8.6,-6.4,M.black,g);
 slab(W+9,H_+9,CR+4.5,CY,-8.6-2*F,-8.6,M.frame,g);const sg=new T.Group();sg.position.x=cxScreen;g.add(sg);screenOn(sg,CY,F+.06);
 const lg=new T.Group();lg.position.x=lensAt[0];g.add(lg);lensDot(lg,lensAt[1],F+.08);
 const m=new T.Mesh(new T.BoxGeometry(42,34,5),M.black);m.position.set(0,14,-8.6-2*F-2.7);add(m,g);
 const cab=new T.Mesh(new T.CylinderGeometry(3.4,3.4,70,16),M.black);cab.position.set(0,-22,-8.6-2*F-9);add(cab,g)}
caseB('cheek',202,-13,[86,CY+40]);caseB('wide',228,0,[0,CY+57.5]);

// the real case B (cad/caseb.py), assembled and pulled apart
function realB(k,gapB,gapG,gapW,gapBr){const g=grp(k),P=CB.parts;const fr=mesh(P,'front',M.bezel,g);const gp=mesh(P,'gap',M.black,g);gp.position.z=-gapG;
 const bk=mesh(P,'back',M.frame,g);bk.position.z=-gapW;const br=mesh(P,'bracket',M.black,g);br.position.z=-gapBr;
 if(gapG>0){const bd=mesh(P,'board',mk({color:0x1f4fa3,roughness:.6}),g);bd.position.z=-gapB;const gl=mesh(P,'glass',M.glass,g);gl.position.z=-gapB}
 const sg=new T.Group();g.add(sg);const gl2=new T.Mesh(new T.PlaneGeometry(156,88),M.glass);gl2.position.set(0,CB.meta.CY,CB.meta.wf-1.95);sg.add(gl2);eyes(sg,CB.meta.CY,CB.meta.wf-1.8)}
realB('real',0,0,0,0);realB('explode',34,70,108,146);

// wood face over the real case B: flush with the black front, or as big as the wood back
function realW(k,fw,fh,r){const g=grp(k),P=CB.parts;mesh(P,'front',M.bezel,g);mesh(P,'gap',M.black,g);mesh(P,'back',M.frame,g);mesh(P,'bracket',M.black,g);
 slab(fw,fh,r,CB.meta.CY,CB.meta.wf,CB.meta.wf+F,M.face,g,[156,88,4]);const gl2=new T.Mesh(new T.PlaneGeometry(156,88),M.glass);gl2.position.set(0,CB.meta.CY,CB.meta.wf-1.95);g.add(gl2);eyes(g,CB.meta.CY,CB.meta.wf-1.8)}
realW('wflush',178,132,14);realW('wbig',187,141,18.5);
const desk=new T.Mesh(new T.CircleGeometry(3200,96),mk({color:0x1d1e21,roughness:.96}));desk.rotation.x=-Math.PI/2;desk.position.y=-.05;desk.receiveShadow=true;scene.add(desk);
function setHead(k,turn){for(const n in HEAD)HEAD[n].visible=(n===k);G.rotation.set(0,0,0);G.rotation.order='YXZ';G.rotation.y=(turn||0)*Math.PI/180;G.rotation.x=-Mt.th;
 const a=(turn||0)*Math.PI/180;G.position.set(Mt.ZO*Math.sin(a),Mt.YO,BM.zn+Mt.ZO*Math.cos(a));scene.updateMatrixWorld(true)}
const cam=new T.PerspectiveCamera(30,1,1,6000);
function view(az,el,dist,tx,ty,tz,w,h){R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix();const a=az*Math.PI/180,e=el*Math.PI/180;
 cam.position.set(tx+dist*Math.sin(a)*Math.cos(e),ty+dist*Math.sin(e),tz+dist*Math.cos(a)*Math.cos(e));cam.lookAt(tx,ty,tz);cam.updateMatrixWorld();R.render(scene,cam)}
window.__only=on=>{scene.children.forEach(c=>{if(c.isMesh||c.isGroup)c.visible=!on||c===G})};window.__setHead=setHead;window.__view=view;
</script></body></html>'''
open('scene.html', 'w').write(html.replace('__DATA__', json.dumps(data)).replace('__BLEND__', json.dumps(blk)).replace('__BM__', json.dumps(bl['meta'])).replace('__CB__', open('/home/claude/robot/stand2/head/caseb.json').read()))
print('scene written')
