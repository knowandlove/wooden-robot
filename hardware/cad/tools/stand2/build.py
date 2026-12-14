"""Review page: hub robot with the screen case on a printed neck, Pi camera clip on top. Not for printing."""
import json
src = open('/home/claude/robot/hub/build.py').read(); H = src.split("HTML=r'''")[1].split("'''")[0]
head = H.split('<div id="wrap">')[0].replace('Hub robot v1, for sign-off', 'Screen on the collar, for sign-off')
head = head.replace('</style>', '''.lean{font-size:12px;color:#8e8a82;margin-top:6px}
#specs td:first-child{width:32%}
.turnrow{display:flex;align-items:center;gap:12px;margin:6px 0 8px}.turnrow input{flex:1;accent-color:#e8b45a}#turnv{font-size:13px;color:#c9c4ba;min-width:150px}
</style>''')
body = r'''<div id="wrap">
 <div id="view"><div id="hint">drag to turn &middot; pinch or scroll to zoom</div><div id="fail">The 3D view could not start in this browser.</div></div>
 <div class="panel">
  <h1>Screen on the collar, at real size</h1>
  <p class="sub">The black neck turns in the collar, so you can point the screen and camera anywhere across the front. The screen case hangs on a small bracket that slides onto the neck from behind, so from the front you still see the whole wooden frame. The collar sits on the Yoga on command strips, and the Facecam sits on a small black mount on the top edge, wearing the top hat.</p>
  <span class="tag">Hat cam: print files ready</span>
  <div class="lbl">Look from</div>
  <div class="seg" id="segV"><button data-v="front">Front</button><button data-v="side">Side</button><button data-v="back">Back</button><button data-v="top">Above</button><button data-v="cam">Camera</button><button data-v="neck">Neck</button></div>
  <div class="lbl">Show</div>
  <div class="seg"><button id="xray" aria-pressed="false">See inside</button><button id="lift" aria-pressed="false">Lift screen off</button><button id="cartBtn">Slide cartridge out</button><button id="explode" aria-pressed="false">Take collar apart</button></div>
  <div class="lbl">Turn the screen</div>
  <div class="turnrow"><input type="range" id="turn" min="-90" max="90" step="15" value="0" aria-label="Turn the screen"><span id="turnv">Facing front</span></div>
  <div class="lbl">Camera idea: mock-ups for the Arducam board</div>
  <div class="seg" id="segC"><button data-c="F" aria-pressed="true">Facecam</button><button data-c="A" aria-pressed="false">A · Little head</button><button data-c="B" aria-pressed="false">B · Hat cam</button><button data-c="C" aria-pressed="false">C · Brow bar</button></div>
  <p class="note" id="ideaNote">The Facecam on its printed mount, as signed off.</p>
  <table id="specs"></table>
  <p class="note">The Facecam is drawn from Elgato's sizes. The mount's slot gives its thread 4 mm either way, so you can slide the camera until its front lines up with the frame's face, then tighten the thumbscrew.</p>
  <p class="note">Take collar apart spreads the 11 rings in gluing order, ring 1 at the bottom, with the reader, the two slot magnets and the four Command strips.</p>
  <p class="note">The camera pod is saved for after v1. For now the camera sits in the open, which also keeps it cool.</p>
  <p class="note">To put the screen on: screw the bracket to the back of the case with its bottom middle screw, then slide it down onto the neck until the magnets click. Lift it straight up to take the screen off.</p>
  <p class="note">The swivel neck replaces the keyhole neck. Once the turntable ring is glued on, the neck stays in the collar; the screen still lifts off.</p>
 </div>
</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script>
const DATA=__DATA__;const T=window.THREE;const view=document.getElementById('view');
if(!T){document.getElementById('fail').style.display='flex'}else{
const Mt=DATA.meta,W=()=>view.clientWidth,H=()=>view.clientHeight;
const scene=new T.Scene();scene.background=new T.Color(0x17181a);
const cam=new T.PerspectiveCamera(30,W()/H(),1,6000);
const renderer=new T.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.setSize(W(),H());
renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;view.appendChild(renderer.domElement);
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
 frame:mk({color:0xdcc196,roughness:.72}),cart:mk({color:0xc09a62,roughness:.7}),nfc:mk({color:0x3a6fd8,roughness:.6}),
 black:mk({color:0x232427,roughness:.62}),pcb:mk({color:0x1f6b3c,roughness:.55}),hdr:mk({color:0x151515,roughness:.5}),
 metal:mk({color:0xb9bdc3,metalness:.8,roughness:.32}),flex:mk({color:0xc9892c,roughness:.45}),cable:mk({color:0x2b2c30,roughness:.5}),
 glass:mk({color:0x0a0c12,metalness:.2,roughness:.08}),fcBody:mk({color:0x1a1b1d,roughness:.42}),fcRing:mk({color:0x2e3034,metalness:.35,roughness:.35}),standM:mk({color:0x232427,roughness:.62}),hat:mk({color:0x1b1c1e,roughness:.55}),disp:mk({color:0x2a2c31,roughness:.6})};
const SEE=[M.alu,M.woodA,M.woodB,M.standM,M.nfc,M.frame,M.black,M.hat];M.pcb=mk({color:0x18261d,roughness:.6});
function mesh(n,mat,parent){const m=new T.Mesh(geom(DATA.parts[n]),mat);m.castShadow=true;m.receiveShadow=true;(parent||scene).add(m);return m}
mesh('yoga',M.alu);
[-12,12].forEach(x=>{const d=new T.Mesh(new T.CircleGeometry(1,16),new T.MeshBasicMaterial({color:0x55595f}));d.position.set(x,32,Math.sqrt(65*65-x*x)+.1);d.rotation.y=x/65;scene.add(d)});
const RINGS=[];for(let i=1;i<=Mt.n;i++)RINGS.push(mesh('c'+i,i%2?M.woodA:M.woodB));
const NFCm=mesh('nfc',M.nfc);const cartG=new T.Group();scene.add(cartG);mesh('cart',M.cart,cartG);
const TURN=new T.Group();scene.add(TURN);const STANDm=mesh('stand',M.standM,TURN);const TBASE=mesh('tbase',M.black),TRING=mesh('tring',M.standM);
// screen group: frame-local (u,v,w) parts, leaned back about x
const G=new T.Group(),Gi=new T.Group();G.add(Gi);TURN.add(G);
mesh('frame',M.frame,Gi);mesh('disp',M.disp,Gi);mesh('screws',M.metal,Gi);
const FCS=[mesh('fc_body',M.fcBody,Gi),mesh('fc_ring',M.fcRing,Gi),mesh('fc_glass',M.glass,Gi),mesh('fc_led',new T.MeshBasicMaterial({color:0x3d7bff}),Gi)];
const PODm=mesh('pod',M.black,Gi),SCREWm=mesh('screw',M.standM,Gi),HATm=mesh('hat',M.hat,Gi);mesh('bracket',M.standM,Gi);
const FCAM0=Mt.fcam.slice(),OPTS={F:[...FCS,PODm,SCREWm,HATm]},IDEANOTE={F:'The Facecam on its printed mount, as signed off.'};
const IDEATXT={A:'A small black box on the top edge, with the lens in a round bezel and the hat on top. ',B:'The camera stands in a small rack inside a bigger top hat and looks out of the crown. Turn the hat round and the camera only sees the inside of it. ',C:'A slim black bar along the top of the frame that swells around the lens, with the hat on the swell. '};
Object.entries(Mt.camideas||{}).forEach(([k,o])=>{const mat=n=>({shell:k==='B'?M.hat:M.black,hat:M.hat,pcb:M.pcb,holder:M.fcBody,lens:M.fcRing,glass:M.glass})[n]||M.black;
 OPTS[k]=o.keys.map(n=>{const m=mesh('opt'+k+'_'+n,mat(n),Gi);m.visible=false;return m});
 IDEANOTE[k]=IDEATXT[k]+'It stands '+Math.round(o.above_frame_mm)+' mm above the frame'+(k==='B'?'.':', plus the hat.')});
function pickIdea(k){Object.entries(OPTS).forEach(([j,ms])=>ms.forEach(m=>m.visible=(j===k)));Mt.fcam=k==='F'?FCAM0:Mt.camideas[k].lens;
 document.querySelectorAll('#segC button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.c===k)));document.getElementById('ideaNote').textContent=IDEANOTE[k];setView('cam')}
document.querySelectorAll('#segC button').forEach(b=>b.addEventListener('click',()=>pickIdea(b.dataset.c)));window.__pickIdea=pickIdea;
const scr=new T.Mesh(new T.PlaneGeometry(Mt.win[0],Mt.win[1]),new T.MeshStandardMaterial({color:0x0b0d11,roughness:.25}));scr.position.set(...Mt.scr);Gi.add(scr);
function eye(x){const c=document.createElement('canvas');c.width=64;c.height=112;const k=c.getContext('2d');k.fillStyle='#afc4ff';k.beginPath();
 k.moveTo(32,0);k.arc(32,32,32,-Math.PI/2,0);k.lineTo(64,80);k.arc(32,80,32,0,Math.PI);k.lineTo(0,32);k.arc(32,32,32,Math.PI,Math.PI*1.5);k.fill();
 const e=new T.Mesh(new T.PlaneGeometry(13,23),new T.MeshBasicMaterial({map:new T.CanvasTexture(c),transparent:true}));e.position.set(x,Mt.scr[1]+2,Mt.scr[2]+.2);Gi.add(e)}
eye(-24);eye(24);
const cables=new T.Group();scene.add(cables);
function buildCables(){while(cables.children.length){const c=cables.children.pop();c.geometry.dispose()}
 const C=Mt.cables;[['hdmi',2.4],['usb',1.7],['fc',2.3]].forEach(([n,r])=>{const P=C[n].map(p=>new T.Vector3(...p));
  const m=new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(P,false,'centripetal',.5),160,r,10,false),M.cable);m.castShadow=true;cables.add(m)})}
const C0=__COLLAR__,GAP=C0.gap;
const magM=mk({color:0x9aa0a8,metalness:.85,roughness:.3}),stripM=mk({color:0xf1f0ec,roughness:.85});
const MAGS=[-1,1].map(sg=>{const m=new T.Mesh(new T.CylinderGeometry(4,4,3,28),magM);m.rotation.x=Math.PI/2;m.position.set(sg*C0.magx,C0.y0+5.5*C0.t,C0.zb-1.55);m.userData.y=m.position.y;scene.add(m);return m});
const STRIPS=[[-52,0,0],[52,0,0],[-37,-37,Math.PI/4],[37,-37,-Math.PI/4]].map(([x,z,r])=>{const m=new T.Mesh(new T.BoxGeometry(16,2.4,40),stripM);m.position.set(x,C0.y0+1.2,z);m.rotation.y=r;m.visible=false;scene.add(m);return m});
function label(txt,right){const c=document.createElement('canvas');c.width=640;c.height=72;const k=c.getContext('2d');k.font='600 32px -apple-system,Segoe UI,Helvetica,Arial,sans-serif';
 const w=Math.min(630,k.measureText(txt).width+40),x0=right?636-w:4;k.fillStyle='rgba(18,19,22,.85)';k.beginPath();if(k.roundRect)k.roundRect(x0,8,w,56,28);else k.rect(x0,8,w,56);k.fill();
 k.fillStyle='#f3efe6';k.textBaseline='middle';k.fillText(txt,x0+20,37);
 const sp=new T.Sprite(new T.SpriteMaterial({map:new T.CanvasTexture(c),transparent:true,depthTest:false}));sp.scale.set(107,12,1);sp.center.set(right?1:0,.5);sp.renderOrder=10;sp.visible=false;scene.add(sp);return sp}
const RNAMES=['reader pocket','reader pocket','floor','slot','slot + magnet pockets','slot + magnet pockets','slot + magnet pockets','slot','slot','deck',"top ring: neck's foot sits here"];
const RLAB=RNAMES.map((n,i)=>{const sp=label('Ring '+(i+1)+': '+n);sp.userData.y=C0.y0+(i+.5)*C0.t;sp.userData.k=i+1;return sp});
const LTB=label('Turntable base: glue inside ring 11'),LTR=label('Turntable ring: glue on ring 11');
const TURNS={a:0,t:0};document.getElementById('turn').addEventListener('input',ev=>{TURNS.t=+ev.target.value;document.getElementById('turnv').textContent=TURNS.t===0?'Facing front':'Turned '+Math.abs(TURNS.t)+'\u00b0 '+(TURNS.t>0?'right':'left')});
const LREAD=label('NFC reader, chip side up'),LSTRIP=label('4 Command strips',true),LMAG=label('2 magnets, back of the slot',true);
const desk=new T.Mesh(new T.CircleGeometry(1200,64),new T.MeshStandardMaterial({color:0x1d1e21,roughness:.96}));desk.rotation.x=-Math.PI/2;desk.position.y=-.05;desk.receiveShadow=true;scene.add(desk);
const S={v:'front',xray:false,lift:false,liftT:0,cartIn:true,cartT:0,explode:false,expT:0};
const CAMS={collar:[.5,.34,800],front:[.32,.1,900],side:[1.5,.06,860],back:[2.72,.16,900],top:[.45,1.0,880],cam:[.62,.22,480],neck:[2.35,.3,430]};
let az=.32,el=.1,dist=900,tAz=.32,tEl=.1,tDist=900;const tgt=new T.Vector3(0,135,0),tTgt=new T.Vector3(0,135,0);
const fmt=(mm,dp=1)=>(mm/25.4).toFixed(dp)+' in ('+Math.round(mm)+' mm)';
function specs(){const I=Mt.info,t=document.getElementById('specs');t.innerHTML='';const pm=I.mount_mm,inch=v=>(v/25.4).toFixed(1);
 const rows=[['Height',fmt(I.height_with_hat_mm)+' to the top of the hat ('+fmt(I.total_height_mm)+' without it)'],
  ['Neck','62 mm black column. It turns in the collar: gentle clicks every 15\u00b0, and it stops about 90\u00b0 each way so the cables never over-twist'],
  ['Screen case','a black bracket screws to its back with the case\'s own bottom middle screw, and a hidden lip under the bottom edge stops it twisting. The bracket slides down onto the neck and two of your magnets snap it home. The lip sits '+I.shelf_setback_mm+' mm back from the face, so nothing shows in front of the frame'],
  ['Turntable','a black base disc glued on the deck inside the collar\'s top ring, and a black ring glued on top that keeps the neck\'s foot down and holds the stops. The ring stands '+I.retainer_height_above_collar_mm+' mm above the collar'],
  ['Collar','sits on the Yoga on 4 click-together command strips, kept clear of the reader pocket'],
  ['Cables','down the back of the screen into a channel at the top of the neck, through the collar, and out the tunnel at the back to the Yoga'],
  ['Camera mount','a small black shelf, '+inch(pm[0])+' x '+inch(pm[1])+' in, on the screen\'s top edge. Its leg goes down the back and takes the case\'s top middle screw, and your printed thumbscrew holds the Facecam on it. No front lip, so from the front you see just the camera on the frame, tilted back with the screen'],
  ['Top hat',(I.hat_mm[0]/25.4).toFixed(1)+' in across the brim, '+(I.hat_mm[2]/25.4).toFixed(1)+' in tall. It sits on top of the Facecam over one 8 x 3 mm magnet taped to the camera, so it can\'t slide off but lifts straight off'],
  ['Prints','7 pieces in matte black: the neck (about '+I.grams.neck+' g), the screen bracket, the turntable base and ring, the camera mount (about '+I.mount_g+' g), the top hat and a 2 g thumbscrew. The hat and thumbscrew are already printed'],
  ['Steady?','light taps are fine. A firm push on the top edge, about '+I.tip_push_N.top+' newtons (under a pound), could tip it back. The Yoga only weighs 0.6 kg']];
 rows.forEach(r=>{const tr=document.createElement('tr');r.forEach(c=>{const td=document.createElement('td');td.textContent=c;tr.appendChild(td)});t.appendChild(tr)})}
function aim(){const c=CAMS[S.v];tAz=c[0];tEl=c[1];tDist=c[2]*(W()<H()?1.4:1);
 if(S.v==='collar'){tTgt.set(0,C0.y0+122,0)}else if(S.v==='cam'){const p=Mt.fcam;tTgt.set(0,p[1]-12,p[2]-6)}else if(S.v==='neck'){tTgt.set(0,Mt.YO+4,10)}else tTgt.set(0,S.v==='top'?120:135,0)}
function setView(v){S.v=v;document.querySelectorAll('#segV button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.v===v)));aim()}
function apply(){SEE.forEach(m=>{m.transparent=S.xray;m.opacity=S.xray?(m===M.standM?.38:.22):1;m.depthWrite=!S.xray;m.needsUpdate=true});
 document.getElementById('xray').setAttribute('aria-pressed',String(S.xray));document.getElementById('lift').setAttribute('aria-pressed',String(S.lift));
 document.getElementById('cartBtn').textContent=S.cartIn?'Slide cartridge out':'Push cartridge in';document.getElementById('explode').setAttribute('aria-pressed',String(S.explode));document.getElementById('explode').textContent=S.explode?'Put collar together':'Take collar apart'}
document.querySelectorAll('#segV button').forEach(b=>b.addEventListener('click',()=>{if(S.explode){S.explode=false;apply()}setView(b.dataset.v)}));
document.getElementById('explode').addEventListener('click',()=>{S.explode=!S.explode;apply();setView(S.explode?'collar':'front')});
document.getElementById('xray').addEventListener('click',()=>{S.xray=!S.xray;apply()});
document.getElementById('lift').addEventListener('click',()=>{S.lift=!S.lift;apply()});
document.getElementById('cartBtn').addEventListener('click',()=>{S.cartIn=!S.cartIn;apply()});
G.rotation.x=-Mt.th;G.position.set(0,Mt.YO,Mt.ZO);buildCables();specs();setView('front');apply();
let drag=false,px=0,py=0,pts=new Map(),pinch0=0;const cv=renderer.domElement;
cv.addEventListener('pointerdown',e=>{pts.set(e.pointerId,[e.clientX,e.clientY]);drag=pts.size===1;px=e.clientX;py=e.clientY;cv.setPointerCapture(e.pointerId);
 if(pts.size===2){const [a,b]=[...pts.values()];pinch0=Math.hypot(a[0]-b[0],a[1]-b[1])}});
cv.addEventListener('pointermove',e=>{if(!pts.has(e.pointerId))return;pts.set(e.pointerId,[e.clientX,e.clientY]);
 if(pts.size===2){const [a,b]=[...pts.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(pinch0){tDist=Math.max(160,Math.min(2600,tDist*pinch0/d));pinch0=d}return}
 if(!drag)return;tAz-=(e.clientX-px)*.007;tEl=Math.max(-.15,Math.min(1.35,tEl+(e.clientY-py)*.005));px=e.clientX;py=e.clientY});
const up=e=>{pts.delete(e.pointerId);if(pts.size<2)pinch0=0;drag=pts.size===1};cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);
cv.addEventListener('wheel',e=>{e.preventDefault();tDist=Math.max(160,Math.min(2600,tDist+e.deltaY*.9))},{passive:false});
addEventListener('resize',()=>{cam.aspect=W()/H();cam.updateProjectionMatrix();renderer.setSize(W(),H())});
let last=performance.now();
(function loop(now){requestAnimationFrame(loop);const dt=Math.min(.05,(now-last)/1000);last=now;
 az+=(tAz-az)*.1;el+=(tEl-el)*.1;dist+=(tDist-dist)*.1;tgt.lerp(tTgt,.1);
 S.liftT+=((S.lift?1:0)-S.liftT)*Math.min(1,dt*5);S.cartT+=((S.cartIn?0:1)-S.cartT)*Math.min(1,dt*7);
 Gi.position.y=S.liftT*60;Gi.position.z=S.liftT*25;cartG.position.z=S.cartT*70;
 S.expT+=((S.explode?1:0)-S.expT)*Math.min(1,dt*4);const e=S.expT,up=e>.02;TURNS.a+=(TURNS.t-TURNS.a)*Math.min(1,dt*8);TURN.rotation.y=TURNS.a*Math.PI/180;cables.visible=S.liftT<.02&&!up&&Math.abs(TURNS.a)<.5;
 TBASE.position.y=e*12*GAP;TRING.position.y=e*13*GAP;[[LTB,Mt.tparts.base_y+1.5+e*12*GAP],[LTR,Mt.tparts.ring_y+2.6+e*13*GAP]].forEach(([sp,y])=>{sp.visible=up;sp.material.opacity=e;sp.position.set(C0.R+8,y,0)});
 RINGS.forEach((m,i)=>m.position.y=e*(i+1)*GAP);NFCm.position.y=e*.5*GAP;MAGS.forEach(m=>m.position.y=m.userData.y+e*6*GAP);
 STRIPS.forEach(m=>{m.visible=up;m.position.y=C0.y0+1.2+e*.5*GAP});STANDm.visible=!up;G.visible=!up;cartG.visible=!up;
 RLAB.forEach(sp=>{sp.visible=up;sp.material.opacity=e;sp.position.set(C0.R+8,sp.userData.y+e*sp.userData.k*GAP,0)});
 [[LREAD,C0.R+8,C0.y0+e*.5*GAP-3],[LSTRIP,-C0.R-8,C0.y0+e*.5*GAP],[LMAG,-C0.R-8,C0.y0+5.5*C0.t+e*6*GAP]].forEach(([sp,x,y])=>{sp.visible=up;sp.material.opacity=e;sp.position.set(x,y,0)});
 cam.position.set(tgt.x+Math.sin(az)*Math.cos(el)*dist,tgt.y+Math.sin(el)*dist,tgt.z+Math.cos(az)*Math.cos(el)*dist);cam.lookAt(tgt);renderer.render(scene,cam)})(performance.now());
window.__set=(v,o)=>{o=o||{};Object.assign(S,o);apply();setView(v);az=tAz;el=tEl;dist=tDist;tgt.copy(tTgt);S.liftT=S.lift?1:0;S.cartT=S.cartIn?0:1};
}
</script></body></html>'''
D = json.load(open('/home/claude/robot/stand2/parts.json'))
html = head + body
import sys; sys.path.insert(0, '/home/claude/robot/cad'); import hub_v1 as hv
C0 = dict(y0=hv.Y0, t=hv.T, zb=hv.ZB, magx=hv.MAG['x'], R=hv.R, gap=16.0)
html = html.replace('__COLLAR__', json.dumps(C0))
open('/home/claude/robot/stand2/index.html', 'w').write(html.replace('__DATA__', json.dumps(D)))
print('wrote', round(len(html) / 1e3), 'KB template +', round(len(json.dumps(D)) / 1e6, 2), 'MB data')
