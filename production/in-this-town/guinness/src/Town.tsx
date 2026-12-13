import React,{useMemo} from 'react';
import {AbsoluteFill,useCurrentFrame} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as T from 'three';
import {box,sign,toon,smooth,rng} from './hat/kit';
import {Char} from './hat/chars';
import timing from './timing.json';
const V=(x:number,y:number,z:number)=>new T.Vector3(x,y,z);
const W=720,H=1280;
function make(){
 const root=new T.Group();
 const sets=Array.from({length:3},()=>new T.Group());sets.forEach(s=>root.add(s));
 const ambient=new T.HemisphereLight('#fff1d4','#8e86bd',2.15);root.add(ambient);
 const key=new T.DirectionalLight('#ffe1ab',2.35);key.position.set(-9,13,14);root.add(key);
 const rim=new T.DirectionalLight('#a4e3ff',1.05);rim.position.set(12,6,-4);root.add(rim);
 const [pub,field,press]=sets;
 const rand=rng(3291);
 const floor=(s:T.Group,c:string)=>box(s,66,.20,58,c,0,-.11,0,false);
 const orb=(s:T.Object3D,r:number,c:string,x:number,y:number,z:number)=>{const o=new T.Mesh(new T.IcosahedronGeometry(r,1),toon(c));o.position.set(x,y,z);s.add(o);return o;}
 function wooden(s:T.Group,x:number,z:number, h=2.1){
  box(s,2.85,.17,1.75,'#8b523b',x,h,z,.024);
  for(const k of [-1,1])for(const m of [-1,1])box(s,.20,h,.20,'#5c3b41',x+k*1.12,h/2,z+m*.68,.02);
 }
 function lamp(s:T.Group,x:number,y:number,z:number){
  box(s,.04,2,.04,'#503659',x,y+1,z,false);
  const shade=new T.Mesh(new T.ConeGeometry(.52,.50,10,1,true),toon('#fb994f',.22));shade.position.set(x,y,z);s.add(shade);
  const bulb=orb(s,.16,'#ffe8a2',x,y-.20,z);bulb.material=new T.MeshBasicMaterial({color:'#fff0b7'});
 }
 function books(s:T.Object3D,x:number,y:number,z:number,n:number){
  for(let j=0;j<n;j++){const h=.48+rand()*.63,c=['#b54846','#dd9d48','#517c7b','#945688','#496994'][j%5];
   box(s,.29,h,.52,c,x+j*.326,y+h/2,z,.012).rotation.z=(j%5===4?-.14:0);
   box(s,.20,.055,.035,'#e8c698',x+j*.326,y+h*.77,z+.276,false);
  }
 }
 floor(pub,'#956356');box(pub,20,11,.3,'#5b4266',0,5.4,-8,false);
 for(let j=-10;j<=10;j++){
  box(pub,.045,.017,32,'#76474b',j*.74,.004,-5,false);
  if(j%4===0)box(pub,.21,7.9,.27,'#9d655a',j*.99,3.9,-7.68,.014);
 }
 box(pub,20,1.5,.2,'#573c48',0,.76,-7.72,false);
 sign(pub,'THE CORNER PUB','#4b5261','#fff0bc',7.4,.85,0,7.36,-7.43,0,65);
 wooden(pub,0,-.80);
 for(const x of [-5.45,5.45]){lamp(pub,x,5.3,-2);wooden(pub,x,-4.9,1.95);
  box(pub,2.0,2.76,.17,'#7d594f',x,3.32,-7.6);
  const window=box(pub,1.65,2.38,.08,new T.MeshBasicMaterial({color:'#a7bbdc'}),x,3.35,-7.49,.02);
  box(pub,.07,2.37,.07,'#653b55',x,3.35,-7.4,false);box(pub,1.65,.09,.07,'#653b55',x,3.35,-7.4,false);
 }
 const cand=orb(pub,.14,'#ffd468',0,2.47,-.74);cand.material=new T.MeshBasicMaterial({color:'#ffd468'});
 box(pub,.17,.30,.17,'#eee0b2',0,2.29,-.74,.014);
 floor(field,'#7eaa6d');
 for(let j=0;j<26;j++){const x=(rand()-.5)*37,z=-15-rand()*21,h=1+rand()*3.1;
  box(field,.33,h,.31,'#956c58',x,h/2,z,false);orb(field,1.2+rand(),j%2?'#589d88':'#6eac73',x,h,z);
 }
 for(let j=0;j<28;j++){
  const x=(j%2?-1:1)*(2.7+rand()*8),z=3-rand()*18;
  for(let k=0;k<3;k++)box(field,.046,.3+rand()*.55,.046,j%2?'#e0ba67':'#83bf78',x+k*.11,.28,z,false).rotation.z=(k-1)*.24;
 }
 for(let j=0;j<7;j++){const c=orb(field,1.7,'#e1f3f0',-11+j*4,8+(j%2)*2,-25);c.scale.set(1.7,.44,.62);}
 const bird=new T.Group();field.add(bird);box(bird,.59,.30,.38,'#b98b44',0,0,0,.025);box(bird,.25,.28,.26,'#e5b768',-.27,.14,0,.022);
 box(bird,.16,.07,.10,'#39485d',-.46,.11,0,false);box(bird,.06,.07,.04,'#241f34',-.32,.22,.141,false);
 const wingL=new T.Group(),wingR=new T.Group();bird.add(wingL,wingR);wingL.position.z=.12;wingR.position.z=-.12;
 box(wingL,.44,.075,.72,'#754f50',.10,0,.34,.023);box(wingR,.44,.075,.72,'#754f50',.10,0,-.34,.023);
 floor(press,'#b69477');box(press,22,11,.24,'#608282',0,5.45,-8,false);
 sign(press,'FLEET STREET PRINT ROOM','#365857','#fff1ce',9,.85,0,7.50,-7.65,0,51);
 for(const x of [-5.6,5.6]){
  box(press,2.70,4.5,.65,'#775448',x,2.26,-6.7,.043);
  for(let j=0;j<4;j++){box(press,2.60,.14,.86,'#b57b5f',x,.14+j*1.1,-6.31,.015);books(press,x-1,.24+j*1.1,-6.24,7);}
 }
 wooden(press,0,-.82);lamp(press,-3.2,5.7,-2);lamp(press,3.1,5.7,-2);
 const pressRig=new T.Group();pressRig.position.set(0,0,-4.8);press.add(pressRig);
 box(pressRig,3.9,.24,1.33,'#273e54',0,.16,0);box(pressRig,3.7,.29,1.24,'#426677',0,1.91,0);
 for(const x of [-1.6,1.6])box(pressRig,.33,1.8,1.25,'#365b6d',x,.99,0);
 const spindle=new T.Group();pressRig.add(spindle);spindle.position.set(0,2.2,0);box(spindle,.12,1.33,.11,'#b7cacf',0,.48,0,.018);
 box(spindle,1.4,.13,.16,'#9cbdbe',0,1.18,0,.025);
 const makeBook=(c:string,a:string,b:string)=>{
  const g=new T.Group();box(g,1.30,1.61,.24,c);box(g,1.16,1.49,.22,'#f3ddb2',.052,0,.059,.013);
  sign(g,a,c,'#ffebbd',1.22,.43,0,.31,.19,0,a.length>7?65:87);
  sign(g,b,c,'#ffebbd',1.22,.43,0,-.23,.19,0,b.length>7?65:87);return g;
 }
 const record=makeBook('#315e4f','GUINNESS','RECORDS'), notepad=makeBook('#9d4e57','FIELD','NOTES');
 root.add(record,notepad);
 const casts=[
 new Char({skin:'#d59b74',shirt:'#cc6d43',pants:'#36374d',hair:'#482f47',hat:'#fcab65',hairStyle:'messy'},0),
 new Char({skin:'#e2ad87',shirt:'#385e69',pants:'#382f46',hair:'#593a40',hat:'#7e9da4',hairStyle:'short'},0),
 new Char({skin:'#ba8267',shirt:'#846194',pants:'#3d3f64',hair:'#3c2e38',hat:'#b086a8',hairStyle:'short'},0),
 new Char({skin:'#ba8267',shirt:'#5f7291',pants:'#44456c',hair:'#3c2e38',hat:'#9a95b6',hairStyle:'short'},0)];
 casts.forEach(c=>root.add(c.root));
 const shadow=casts.map(()=>{const m=new T.Mesh(new T.CircleGeometry(1.02,32),new T.MeshBasicMaterial({color:'#302843',transparent:true,opacity:.22,depthWrite:false}));m.rotation.x=-Math.PI/2;m.scale.y=.70;root.add(m);return m});
 const stacks=Array.from({length:5},(_,k)=>{const b=makeBook('#3e6958','GUINNESS','RECORDS');press.add(b);b.position.set(3.3+(k%2)*.1,.35+k*.31,-2);b.rotation.x=-Math.PI/2;return b});
 return {root,sets,casts,shadow,bird,wingL,wingR,record,notepad,spindle,stacks};
}
const SHOTS=[
// set, camera xyz, target xyz, speaker
 [0,-.39,4.96,9.25,0,3.02,0,0],[0,2.25,4.55,6.6,1.15,3.26,0,1],
 [0,-2.1,4.58,6.4,-1.1,3.2,0,0],[1,.1,5.62,10.8,.1,3.63,-1, -1],
 [0,.8,4.7,7.65,.67,3.18,0,1],[2,-.95,5.2,10.20,0,3.12,0,-1],
 [2,-2.2,4.65,6.6,-.9,3.3,0,0],[0,.35,5.12,9.4,0,3.05,0,-1],
 [2,.22,5.06,7.0,.15,3.28,0,-1],[0,2.1,4.7,7.1,1.07,3.2,0,1],
 [0,-.55,4.88,8.7,-.15,3.18,0,0]
];
const sceneAt=(f:number)=>{let i=0;while(i+1<timing.scenes.length&&timing.scenes[i+1][0]<=f)i++;return i};
function Stage(){
 const f=useCurrentFrame(),i=sceneAt(f);
 const {camera,scene,gl}=useThree();const d=useMemo(()=>{gl.toneMapping=T.NeutralToneMapping;return make()},[gl]);
 const [set,cx,cy,cz,tx,ty,tz,speaker]=SHOTS[i], [a,b]=timing.scenes[i],t=f-a,p=Math.min(1,t/Math.max(1,b-a));
 scene.background=new T.Color(set===0?'#5b5471':set===1?'#8bd7e5':'#9dc0bb');scene.fog=new T.Fog(scene.background,25,61);
 d.sets.forEach((s,k)=>s.visible=k===set);
 const crowd=set===0?[0,1]:set===1?[0,1]:i===6?[0,2]:[2,3];
 d.casts.forEach((c,k)=>{
  const n=crowd.indexOf(k), talking=k===speaker&&f<b&&(timing.energy[f]||0)>.023;
  c.root.visible=n!==-1;d.shadow[k].visible=n!==-1;if(n===-1)return;
  const side=n===0?-1:1,walk=i===3||i===5;
  let x=side*(set===1?1.69:1.45)+(walk?side*.53*(1-smooth(p)):0),z=walk?.42*(1-smooth(p)):.10;
  c.root.position.set(x,.019*Math.sin(f*.13+k)+(walk?.048*Math.abs(Math.sin(t*.35))*(1-p):0),z);
  d.shadow[k].position.set(x,.010,z);
  c.root.rotation.y=side*-.22+.07*Math.sin(t*.10+k);
  c.head.rotation.y=side*-.09+.08*Math.sin(t*.13+k);
  c.head.rotation.x=i===3?-.24*(Math.sin(t*.064)+1):i===6?.13:0;
  c.armL.rotation.x=walk?.32*Math.sin(t*.37)*(1-p):talking?-.35-.15*Math.sin(t*.24):-.08;
  c.armR.rotation.x=(i===1&&k===1)||(i===4&&k===1)||(i===6&&k===0)?-.9-.20*Math.sin(t*.17):talking?-.46-.18*Math.sin(t*.18):-.13;
  c.armL.rotation.z=.16;c.armR.rotation.z=-.22;
  c.legL.rotation.x=walk?.45*Math.sin(t*.39)*(1-p):0;c.legR.rotation.x=-c.legL.rotation.x;
  c.setFace(i===6&&k===0?'shocked':i===1&&k===1?'smug':i===3?'awe':i===4&&k===1?'proud':i===2&&k===0?'suspicious':i>=8?'grin':'smile',talking,((f+13*k)%71)<3);
 });
 d.bird.visible=i===3;d.bird.position.set(2.93-5.65*p,5.76+.43*Math.sin(t*.10),-.75-.24*p);d.bird.rotation.y=-.38;
 d.wingL.rotation.x=.83*Math.sin(t*.57);d.wingR.rotation.x=-d.wingL.rotation.x;
 d.notepad.visible=i===3||i===4;d.notepad.position.set(.36,2.66+.12*Math.sin(t*.15),.57);d.notepad.rotation.set(-.19,0,-.24);
 d.record.visible=i===6||i===7||i===8||i===10;d.record.position.set(i===6?-.53:.02,2.86+(i===8?.84*smooth(t/19):.63*smooth(t/19)),i===8?1.30:.85);
 d.record.rotation.set(.07,.27*Math.sin(t*.09)+.14*(1-p),-.19+.095*Math.sin(t*.12));
 d.spindle.rotation.y=t*.11;d.stacks.forEach((e,k)=>{e.visible=i!==8||t>6*k;});
 const cam=camera as T.PerspectiveCamera;
 cam.fov=i===8?44:48;cam.position.set(cx+.40*Math.sin(p*1.6),cy-.17*p,cz-(i===8?1.1:.50)*p);
 cam.lookAt(V(tx+.12*Math.sin(p*1.5),ty,tz));cam.updateProjectionMatrix();
 return React.createElement("primitive",{object:d.root,dispose:null});
}
export function Town(){
 const f=useCurrentFrame(),i=sceneAt(f),t=f-timing.scenes[i][0];
 const cue=timing.cues.find(([a,b])=>f>=Number(a)&&f<Number(b)+1), s=String(cue?.[2]||'');
 const pop=({0:'SETTLE EVERY ARGUMENT?',3:'1951',5:'TWO FACT-CHECKERS',8:'1955',10:'THE NAME ON THE ANSWER'} as Record<number,string>)[i];
 return <AbsoluteFill style={{background:'#58456e',fontFamily:'DejaVu Sans,Arial,sans-serif'}}>
 <ThreeCanvas width={W} height={H} gl={{antialias:true,preserveDrawingBuffer:true}} camera={{near:.1,far:115}}><Stage/></ThreeCanvas>
 {pop&&t>4&&t<Math.min(52,timing.scenes[i][1]-timing.scenes[i][0])&&<div style={{position:'absolute',top:'13%',left:'10%',right:'12%',textAlign:'center',lineHeight:.98,fontWeight:1000,fontSize:pop.length>8?48:96,color:'#ffde70',WebkitTextStroke:'5px #211a2d',paintOrder:'stroke fill',textShadow:'0 6px #211a2d',transform:'rotate(-6deg) scale('+Math.min(1, .63+(t-4)/12)+')'}}>{pop}</div>}
 {s&&<div style={{position:'absolute',top:'73%',left:'9%',right:'14%',textAlign:'center',lineHeight:1.02,fontWeight:1000,fontSize:s.length>21?44:53,color:/guinness|answer|beer ad|fastest/i.test(s)?'#ffe27c':'#fff7e9',WebkitTextStroke:'5.5px #171325',paintOrder:'stroke fill',textShadow:'0 4px 1px #171325',letterSpacing:'-.02em'}}>{s.toUpperCase()}</div>}
 </AbsoluteFill>
}
