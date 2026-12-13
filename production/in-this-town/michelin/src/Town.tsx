import React,{useMemo} from 'react';
import {AbsoluteFill,useCurrentFrame} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as T from 'three';
import {box,sign,toon,smooth} from './hat/kit';
import {Char} from './hat/chars';
import timing from './timing.json';
const V=(x:number,y:number,z:number)=>new T.Vector3(x,y,z);
const W=720,H=1280;
function wheel(r=.65,w=.36){ const g=new T.Group(); const tire=new T.Mesh(new T.CylinderGeometry(r,r,w,32),toon('#222841')); const hub=new T.Mesh(new T.CylinderGeometry(r*.56,r*.56,w*1.04,16),toon('#eae6d8')); [tire,hub].forEach(m=>{m.rotation.z=Math.PI/2;g.add(m)});return g }
function make(){
 const root=new T.Group();
 root.add(new T.HemisphereLight('#eaf9ff','#db87a8',2.1));
 const sun=new T.DirectionalLight('#ffdec1',2.6);sun.position.set(-14,22,11);root.add(sun);
 const rim=new T.DirectionalLight('#b2fff7',.85);rim.position.set(14,12,-20);root.add(rim);
 const sets=Array.from({length:4},()=>new T.Group()); sets.forEach(s=>root.add(s));
 function floor(s:T.Group, color='#74bb9b'){box(s,74,.24,65,color,0,-.14,0,false)}
 function shadow(s:T.Group,x:number,z:number,a=1){ const m=new T.Mesh(new T.CircleGeometry(1,32),new T.MeshBasicMaterial({color:'#203349',transparent:true,opacity:.18,depthWrite:false}));m.rotation.x=-Math.PI/2;m.scale.set(a,a*.67,1);m.position.set(x,.012,z);s.add(m);return m }
 function tree(s:T.Group,x:number,z:number,c:string){box(s,.5,3,.5,'#a47559',x,1.5,z,false);for(let j=0;j<3;j++)box(s,2.2-j*.45,1.4,1.9-j*.35,c,x+(j%2)*.23,3+j*.86,z,.02)}
 function facade(s:T.Group,label:string,x:number,z:number,c:string,a:string){
  box(s,12,7,3,c,x,3.5,z,.02);box(s,12.7,.38,3.5,a,x,7.12,z,.035);
  box(s,3.6,3.95,.22,'#5197ab',x+3,2,z+1.56,.04);box(s,3.05,4,.28,'#334564',x-1.3,2,z+1.58,.05);
  for(let j=0;j<8;j++) box(s,1.03,.36,1.6,j%2?'#fbefe0':a,x-3.5+j,4.52,z+2.1,.015);
  sign(s,label,a,'#fff9eb',8.6,1.26,x,6,z+1.64,0,67);
  box(s,12.4,.2,5,'#e6c4a2',x,.08,z+2.1,false);
 }
 const [shop,road,diner,stars]=sets;
 floor(shop,'#a4bf94');facade(shop,'TIRE SHOP',0,-7,'#e1b996','#bb4b42');
 const counter=new T.Group();shop.add(counter);box(counter,3.9,1.95,.94,'#d07b56',0,.99,0,.045);box(counter,4.1,.2,1.07,'#fff0d3',0,2,0,.045);counter.position.set(1.55,0,-1.65);
 for(let j=0;j<3;j++){const w=wheel(.74,.44);w.rotation.z=Math.PI/2;w.position.set(-4.4,.25+j*.44,-1.7);shop.add(w)}
 tree(shop,-9,-5,'#578e73');tree(shop,8,-5,'#578e73');
 floor(road,'#91bb75');box(road,6.8,.04,62,'#424964',0,.01,-8,false);
 for(let j=-12;j<12;j++)box(road,.12,.025,1.5,'#f2e197',0,.045,j*2.4,false);
 for(let j=0;j<11;j++){tree(road,(j%2===0?-1:1)*(4.8+j%3*1.2),-22+j*3.5,j%3===0?'#6cab8e':'#4e957e');}
 const car=new T.Group();road.add(car);
 box(car,2.35,.72,3.55,'#f0a732',0,.81,0,.045);box(car,2.1,.51,1.73,'#55829b',0,1.42,-.25,.048);box(car,2.22,.12,1.81,'#ffd778',0,1.73,-.25,.034);
 for(const a of [-1,1])for(const b of [-1,1]){const w=wheel(.48,.35);w.position.set(a*1.05,.47,b*1.14);car.add(w);}
 for(const a of [-1,1])box(car,.36,.21,.12,'#fff5aa',a*.68,.81,1.79,false);
 floor(diner,'#dca678');facade(diner,'VILLAGE CAFE',0,-7,'#f3b9a6','#397f79');tree(diner,-8,-7,'#6e9874');tree(diner,7,-6,'#90ad73');
 floor(stars,'#837db0');facade(stars,'FINE DINING',0,-7,'#8279a7','#704b87');
 function table(s:T.Group){box(s,.40,2.1,.4,'#3b3351',1.25,1.06,0);box(s,2.48,.16,1.58,'#fde0c1',1.25,2.19,0);const m=new T.Mesh(new T.CylinderGeometry(.39,.39,.08,24),toon('#ffffff'));m.position.set(1.25,2.32,0);s.add(m);return s}
 table(diner);table(stars);
 const cake=new T.Group();diner.add(cake);cake.position.set(1.25,2.45,0);
 box(cake,.57,.23,.56,'#995133',0,0,0);box(cake,.57,.11,.56,'#ef98be',0,.17,0);box(cake,.17,.16,.16,'#cb354b',0,.30,0);
 const pie=new T.Group();diner.add(pie);pie.position.copy(cake.position);box(pie,.57,.21,.51,'#d18c45',0,0,0);box(pie,.42,.13,.37,'#fedd85',0,.13,0);
 const spark=new T.Group();stars.add(spark);const shape=new T.Shape();for(let j=0;j<10;j++){const a=Math.PI/2+j*Math.PI/5,r=j%2?.47:1;let x=r*Math.cos(a),y=r*Math.sin(a);j===0?shape.moveTo(x,y):shape.lineTo(x,y)}shape.closePath();
 const star=new T.Mesh(new T.ExtrudeGeometry(shape,{depth:.22,bevelEnabled:true,bevelSegments:2,bevelSize:.045,bevelThickness:.045,steps:1}),toon('#ffcf48',.12));spark.add(star);
 const hero=new Char({skin:'#d89b74',shirt:'#2d9e9f',pants:'#313b63',hair:'#3a273b',hat:'#a9cfff',hairStyle:'messy'},0);
 const seller=new Char({skin:'#ecb28a',shirt:'#b14c49',pants:'#53405b',hair:'#4d3743',hat:'#edb095',apron:'#ead5aa',hairStyle:'short'},0);
 seller.look.skin='#ecb28a';
 root.add(hero.root,seller.root);
 const book=new T.Group(); root.add(book);
 box(book,1.04,1.32,.15,'#b8323d');box(book,.91,1.22,.12,'#fff1dc',.035,0,.04,false);
 sign(book,'ROAD', '#b8323d','#fff3d1',1, .38,0,.29,.11,0,88);sign(book,'GUIDE','#b8323d','#fff3d1',1,.4,0,-.19,.11,0,88);
 const worn=wheel(.93,.49);root.add(worn);
 const sd=sets.map(s=>shadow(s,-1,0,1.4)); return {root,sets,hero,seller,car,book,worn,spark,cake,pie,counter,sd}
}
const plan=[
[0,-.7,.0,8.0,4.45,2.8,49],[0,-1.25,.8,7.7,4.60,3.08,45],[0,1.4,2.8,7.5,5.0,3.1,48],
[1,0,4.45,8.8,8.3,1.12,49],[2,-.2,-.95,7.7,5.8,2.84,47],[0,-.95,-.80,8.0,5.35,2.85,46],
[0,1.5,2.29,8.15,5.12,3.24,44],[0,.2,-.12,7.42,5.15,3.5,45],[1,.0,-3.2,8.5,7.7,1.0,48],
[3,.45,1.0,8.1,5.0,3.5,46],[2,.25,-.6,7.70,5.3,3.04,49],[1,.0,2.7,9.6,7.9,1.2,50]
];
function current(f:number){let i=0;while(i+1<timing.scenes.length&&timing.scenes[i+1][0]<=f)i++;return i}
const Stage=()=>{
 const f=useCurrentFrame();const i=current(f);const {camera,scene,gl}=useThree();
 const d=useMemo(()=>{ gl.toneMapping=T.NeutralToneMapping;return make()},[gl]); scene.background=new T.Color(i===9?'#cba6f6':i===4||i===10?'#ffc1a2':'#88cde6');scene.fog=new T.Fog(scene.background,21,65);
 const [set,x,camx,camz,camy,targetY,fov]=plan[i];
 const [a,b]=timing.scenes[i]; const t=Math.max(0,f-a), p=Math.min(1,t/(b-a));const j=(f%43)<3;
 d.sets.forEach((s,k)=>s.visible=k===set); d.sd[set].position.x=x;
 const h=d.hero, m=d.seller;h.root.visible=set!==1 && i!==6 && i!==2; m.root.visible=set===0&&i!==5&&i!==7;
 h.root.position.set(x-(i===1?.65*(1-smooth(p)):0),i===1?.045*Math.abs(Math.sin(t*.45)):0,.16);h.root.rotation.y=.19*Math.sin(t*.08)+.10;
 m.root.position.set(1.55,0,-2.15);m.root.rotation.y=-.14+.14*Math.sin(t*.08);
 h.head.rotation.y=.12*Math.sin(t*.12); h.head.rotation.x=i===5?.13:0;
 h.legL.rotation.x=i===1?.5*Math.sin(t*.45)*(1-p):0;h.legR.rotation.x=-h.legL.rotation.x;
 h.armL.rotation.x=(i===1?.35*Math.sin(t*.45):-.14);h.armL.rotation.z=.13;
 h.armR.rotation.x=i===5?-1.06+.12*Math.sin(t*.17):i===4||i===10?-.8+.17*Math.sin(t*.2):-.20;
 m.armR.rotation.x=i===2?-1.05+.18*Math.sin(t*.15):i===6?-.55+.23*Math.sin(t*.15):-.18;m.armL.rotation.z=.10;
 const talk=f<b&&Math.sin(t*.91)>-.10;
 h.setFace(i===5?'shocked':i===4?'grin':i===10?'smug':i===1?'worried':'smile',i!==2&&i!==6&&talk,j);
 m.setFace(i===6?'suspicious':'grin',(i===2||i===6)&&talk,j);
 d.counter.visible=i!==5;
 d.book.visible=i===0||i===2||i===7;
 d.book.position.set(i===2?.40:(i===7?.95:1.35),i===7?3.86+.10*Math.sin(t*.1):i===2?3.05+.32*smooth(p):3.28, i===7?1.14:-.9+.34*smooth(p));d.book.rotation.set(.05,.17*Math.sin(t*.10),i===7?-.25+.11*Math.sin(t*.10):-.12);
 d.worn.visible=i===5;d.worn.position.set(.54,2.8+.13*Math.sin(t*.22),.50);d.worn.rotation.set(.1,.76+t*.023,-.20);
 d.car.position.set(i===8?.48:0,0,-6+p*10);d.car.rotation.y=.065*Math.sin(t*.12); d.car.children.slice(3,7).forEach(o=>o.rotation.x=t*.3);
 d.cake.visible=i===4;d.pie.visible=i===10;d.spark.position.set(1.2,4.55+.15*Math.sin(t*.19),.28);d.spark.rotation.y=.3*Math.sin(t*.16);d.spark.scale.setScalar(Math.max(.15,smooth(t/15)));
 const cam=camera as T.PerspectiveCamera;
 cam.fov=fov;cam.position.set(camx+.62*Math.sin(p*1.3),camy-.25*p,set===1?d.car.position.z+camz:camz-.45*p);
 cam.lookAt(V(set===1?0:i===2||i===6?1.3:i===7?.35:i===9?.85:i===5?-.30:x+.12,targetY,set===1?d.car.position.z:0));
 cam.updateProjectionMatrix();
 return React.createElement('primitive', {object:d.root, dispose:null});
};
export function Town(){
 const f=useCurrentFrame(), i=current(f);
 const cue=timing.cues.find(([a,b])=>f>=Number(a)&&f<Number(b)+2);
 const s=String(cue?.[2]??'');
 const stickers:Record<number,string>={2:'FREE',5:'WORN OUT',7:'1900',9:'★'};
 const t=f-timing.scenes[i][0], popup=stickers[i];
 return <AbsoluteFill style={{background:'#88cde6',fontFamily:'DejaVu Sans,Arial,sans-serif'}}>
 <ThreeCanvas width={W} height={H} gl={{antialias:true,preserveDrawingBuffer:true}} camera={{near:.1,far:115}}><Stage/></ThreeCanvas>
 {popup&&t>5&&t<46&&<div style={{position:'absolute',top:'12%',left:0,right:0,textAlign:'center',fontWeight:1000,fontSize:popup.length>5?74:102, color:'#ffe36c',WebkitTextStroke:'2.5px #221a32',paintOrder:'stroke fill',textShadow:'0 5px #241932',transform:'rotate(-7deg) scale('+Math.min(1.04, .55+(t-5)/10)+')'}}>{popup}</div>}
 {s&&<div style={{position:'absolute',top:'68.5%',left:'7%',right:'14%',textAlign:'center',fontWeight:1000,fontSize:s.length>21?45:52,color:/free|stars|dinner|drive/i.test(s)?'#ffe465':'#fff9ed',WebkitTextStroke:'5.5px #171529',paintOrder:'stroke fill',textShadow:'0 4px 1px #171529',letterSpacing:'-.02em'}}>{s.toUpperCase()}</div>}
 </AbsoluteFill>
}
