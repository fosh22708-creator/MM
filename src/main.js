import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { createBMW, materials } from './car.js';
import './style.css';

const canvas=document.getElementById('scene');
const renderer=new THREE.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
renderer.setSize(innerWidth,innerHeight);
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;

const scene=new THREE.Scene();
scene.background=new THREE.Color(0x05070c);
scene.fog=new THREE.FogExp2(0x05070c,0.028);

const pmrem=new THREE.PMREMGenerator(renderer);
scene.environment=pmrem.fromScene(new RoomEnvironment(),0.04).texture;

const camera=new THREE.PerspectiveCamera(42,innerWidth/innerHeight,0.1,200);
camera.position.set(6.2,2.2,6.8);

const controls=new OrbitControls(camera,canvas);
controls.enableDamping=true;controls.dampingFactor=0.06;
controls.maxPolarAngle=Math.PI/2+0.08;controls.minDistance=3.2;controls.maxDistance=14;
controls.target.set(0,0.55,0);controls.autoRotate=true;controls.autoRotateSpeed=0.9;

// ---------- LIGHTING (AAA studio) ----------
scene.add(new THREE.HemisphereLight(0xbdd8ff,0x11141c,0.35));
if('environmentIntensity' in scene)scene.environmentIntensity=0.55;
const key=new THREE.DirectionalLight(0xffffff,2.1);key.position.set(6,9,4);key.castShadow=true;
key.shadow.mapSize.set(2048,2048);key.shadow.camera.left=-7;key.shadow.camera.right=7;key.shadow.camera.top=7;key.shadow.camera.bottom=-7;key.shadow.bias=-0.0004;scene.add(key);
const rimBlue=new THREE.DirectionalLight(0x2e9bff,1.3);rimBlue.position.set(-7,4,-6);scene.add(rimBlue);
const rimWarm=new THREE.DirectionalLight(0xff8c3a,0.7);rimWarm.position.set(-6,2,6);scene.add(rimWarm);
// Light strips (visible reflections)
function strip(x,y,z,ry,color=0x5a7186){
  const m=new THREE.Mesh(new THREE.PlaneGeometry(9,0.35),new THREE.MeshBasicMaterial({color}));
  m.position.set(x,y,z);m.lookAt(0,0.6,0);scene.add(m);return m;
}
strip(0,6.5,-6,0);strip(0,6.5,6,0);strip(-6,4,0,0,0x9fd0ff);

// ---------- SHOWROOM FLOOR ----------
const floor=new THREE.Mesh(new THREE.CircleGeometry(22,64),new THREE.MeshStandardMaterial({color:0x0a0e16,metalness:0.85,roughness:0.32,envMapIntensity:0.9}));
floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);
const platform=new THREE.Mesh(new THREE.CylinderGeometry(4.6,4.8,0.14,72),new THREE.MeshPhysicalMaterial({color:0x111826,metalness:0.9,roughness:0.18,clearcoat:1,envMapIntensity:1.4}));
platform.position.y=0.07;platform.receiveShadow=true;scene.add(platform);
const ringTex=(()=>{const c=document.createElement('canvas');c.width=c.height=512;const g=c.getContext('2d');g.strokeStyle='#2e9bff';g.lineWidth=10;g.beginPath();g.arc(256,256,238,0,7);g.stroke();const t=new THREE.CanvasTexture(c);return t;})();
const ring=new THREE.Mesh(new THREE.PlaneGeometry(9.6,9.6),new THREE.MeshBasicMaterial({map:ringTex,transparent:true,opacity:0.45}));
ring.rotation.x=-Math.PI/2;ring.position.y=0.145;scene.add(ring);
// floor grid rings
for(let i=1;i<=4;i++){
  const r=new THREE.Mesh(new THREE.RingGeometry(i*2.8,i*2.8+0.02,80),new THREE.MeshBasicMaterial({color:0x1c355e,transparent:true,opacity:0.5,side:THREE.DoubleSide}));
  r.rotation.x=-Math.PI/2;r.position.y=0.01;scene.add(r);
}
// backdrop pillars
for(let i=0;i<10;i++){
  const a=i/10*Math.PI*2;
  const p=new THREE.Mesh(new THREE.BoxGeometry(0.18,7,0.18),new THREE.MeshBasicMaterial({color:0x14406e}));
  p.position.set(Math.cos(a)*11,3.5,Math.sin(a)*11);scene.add(p);
}

// particles dust
const pGeo=new THREE.BufferGeometry();const pCount=500;const pos=new Float32Array(pCount*3);
for(let i=0;i<pCount;i++){pos[i*3]=(Math.random()-0.5)*24;pos[i*3+1]=Math.random()*7;pos[i*3+2]=(Math.random()-0.5)*24;}
pGeo.setAttribute('position',new THREE.BufferAttribute(pos,3));
const particles=new THREE.Points(pGeo,new THREE.PointsMaterial({color:0x7db9ff,size:0.035,transparent:true,opacity:0.55}));
scene.add(particles);

// ---------- CAR ----------
const car=await createBMW();car.position.y=0.14;scene.add(car);
let bodyPartsY=0.14;

// exhaust smoke
const smoke=[];
const smokeMat=new THREE.MeshBasicMaterial({color:0xaac4de,transparent:true,opacity:0});
for(let i=0;i<24;i++){
  const s=new THREE.Mesh(new THREE.SphereGeometry(0.06+Math.random()*0.05,10,10),smokeMat.clone());
  s.position.set(-2.7,0.42,(Math.random()>0.5?0.52:-0.52));scene.add(s);smoke.push({m:s,life:Math.random()});
}

// ---------- POST PROCESSING (Bloom AAA) ----------
const composer=new EffectComposer(renderer);
composer.addPass(new RenderPass(scene,camera));
const bloom=new UnrealBloomPass(new THREE.Vector2(innerWidth,innerHeight),0.22,0.4,0.9);
composer.addPass(bloom);composer.addPass(new OutputPass());

// ---------- STATE & UI ----------
const _q=new THREE.Quaternion(), _UP=new THREE.Vector3(0,1,0), _FWD=new THREE.Vector3(0,0,1);
let doorsOpen=false,lightsOn=true,engineOn=false,doorAngle={v:0},spin=true;
const toast=(t)=>{const el=document.getElementById('toast');el.textContent=t;el.classList.add('show');clearTimeout(el._t);el._t=setTimeout(()=>el.classList.remove('show'),2200);};
function setLights(on){
  lightsOn=on;
  if(materials.led)materials.led.emissiveIntensity=on?3.2:0.05; if(materials.tail)materials.tail.emissiveIntensity=on?2.8:0.05;
  bloom.strength=on?0.26:0.12;
  car.userData.headlights.forEach(h=>{h.userData.beam.intensity=on?22:0;});
  document.getElementById('btnLights').classList.toggle('on',on);
}
setLights(true);

document.querySelectorAll('.sw').forEach(b=>b.addEventListener('click',()=>{
  document.querySelectorAll('.sw').forEach(x=>x.classList.remove('active'));b.classList.add('active');
  if(materials.paint)materials.paint.color.setHex(parseInt(b.dataset.color));
  document.getElementById('colorName').textContent=b.dataset.name+' Metallic';
  toast('🎨 اللون: '+b.dataset.name);
}));
document.getElementById('btnDoors').addEventListener('click',e=>{doorsOpen=!doorsOpen;e.currentTarget.classList.toggle('on',doorsOpen);toast(doorsOpen?'🚪 تم فتح الأبواب':'🚪 تم إغلاق الأبواب');});
document.getElementById('btnLights').addEventListener('click',()=>{setLights(!lightsOn);toast(lightsOn?'💡 أنوار LED Laser مضاءة':'💡 تم إطفاء الأنوار');});
document.getElementById('btnSpin').addEventListener('click',e=>{spin=!spin;controls.autoRotate=spin;e.currentTarget.classList.toggle('on',spin);});
let audioCtx=null;
document.getElementById('btnEngine').addEventListener('click',e=>{
  engineOn=!engineOn;e.currentTarget.classList.toggle('on',engineOn);
  toast(engineOn?'🔊 محرك S58 يعمل — 530 حصان':'🔇 تم إيقاف المحرك');
  if(engineOn){
    try{
      audioCtx=audioCtx||new (window.AudioContext||window.webkitAudioContext)();
      const o=audioCtx.createOscillator(),o2=audioCtx.createOscillator(),g=audioCtx.createGain();
      o.type='sawtooth';o.frequency.value=52;o2.type='square';o2.frequency.value=104;g.gain.value=0.045;
      o.connect(g);o2.connect(g);g.connect(audioCtx.destination);o.start();o2.start();
      e.currentTarget._nodes=[o,o2,g];
    }catch(_){}
  }else if(e.currentTarget._nodes){e.currentTarget._nodes.forEach(n=>{try{n.stop?n.stop():n.disconnect()}catch(_){}});}
});
document.getElementById('clearcoat').addEventListener('input',e=>{if(!materials.paint)return; if('clearcoat' in materials.paint)materials.paint.clearcoat=e.target.value/100; materials.paint.roughness=0.35-(e.target.value/100)*0.22;});
document.getElementById('suspension').addEventListener('input',e=>{bodyPartsY=0.05+(e.target.value/100)*0.22;});

// camera views
const views={
  hero:{p:[6.4,1.45,5.0],t:[0,0.55,0]},front:{p:[7.8,1.0,0.0],t:[0,0.55,0]},side:{p:[0,0.85,8.6],t:[0,0.55,0]},
  rear:{p:[-7.2,1.8,-5.2],t:[0,0.6,0]},wheel:{p:[3.4,0.7,3.2],t:[1.4,0.35,0.7]},top:{p:[0.01,9.5,0.01],t:[0,0,0]}
};
let camAnim=null;
function goView(name){
  const v=views[name];if(!v)return;
  camAnim={t:0,fromP:camera.position.clone(),fromT:controls.target.clone(),toP:new THREE.Vector3(...v.p),toT:new THREE.Vector3(...v.t)};
  toast('🎥 زاوية: '+name);
}
document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>goView(b.dataset.view)));

// environments
const envs={
  studio:{bg:0x05070c,fog:0.028,key:3.2,blue:2.2,warm:1.1,exp:1.05},
  night:{bg:0x02010a,fog:0.045,key:1.2,blue:4.5,warm:0.4,exp:0.95},
  sunset:{bg:0x1a0b06,fog:0.035,key:2.0,blue:0.6,warm:4.2,exp:1.12},
};
document.querySelectorAll('.env').forEach(b=>b.addEventListener('click',()=>{
  document.querySelectorAll('.env').forEach(x=>x.classList.remove('on'));b.classList.add('on');
  const e=envs[b.dataset.env];scene.background.setHex(e.bg);scene.fog.color.setHex(e.bg);scene.fog.density=e.fog;
  key.intensity=e.key;rimBlue.intensity=e.blue;rimWarm.intensity=e.warm;renderer.toneMappingExposure=e.exp;
  toast('🌆 أجواء: '+b.textContent);
}));

// counters
document.querySelectorAll('[data-count]').forEach(el=>{
  const end=parseFloat(el.dataset.count),dec=parseInt(el.dataset.dec||0);let v=0;const step=end/70;
  const iv=setInterval(()=>{v+=step;if(v>=end){v=end;clearInterval(iv);}el.textContent=v.toFixed(dec);},24);
});

// ---------- نافذة الإعدادات: فتح / إغلاق ----------
const settingsEl=document.getElementById('settings'),overlayEl=document.getElementById('overlay');
const setSettings=(open)=>{
  settingsEl.classList.toggle('open',open);overlayEl.classList.toggle('show',open);
  settingsEl.setAttribute('aria-hidden',String(!open));
};
document.getElementById('openSettings').addEventListener('click',()=>setSettings(true));
document.getElementById('closeSettings').addEventListener('click',()=>setSettings(false));
overlayEl.addEventListener('click',()=>setSettings(false));
addEventListener('keydown',e=>{
  if(e.key==='Escape')setSettings(false);
  if(e.key.toLowerCase()==='s'&&!e.metaKey&&!e.ctrlKey)setSettings(!settingsEl.classList.contains('open'));
});

// loader fake progress
let prog=0;const iv=setInterval(()=>{prog=Math.min(100,prog+Math.random()*22);const bar=document.getElementById('barFill');if(bar)bar.style.width=prog+'%';if(prog>=100){clearInterval(iv);setTimeout(()=>document.getElementById('loader').classList.add('hide'),250);}},180);

// ---------- ANIMATE ----------
const clock=new THREE.Clock();
function animate(){
  requestAnimationFrame(animate);
  const dt=Math.min(clock.getDelta(),0.05),t=clock.elapsedTime;
  // doors smooth
  const target=doorsOpen?1:0;doorAngle.v+=(target-doorAngle.v)*Math.min(1,dt*4);
  car.userData.doors.forEach(p=>{
    _q.setFromAxisAngle(_UP, p.userData.side*doorAngle.v*1.05);
    p.quaternion.copy(_q).multiply(p.userData.q0);
  });
  // wheels: idle creep when engine on, spin visual
  if(engineOn){car.userData.wheels.forEach(w=>{w.userData.spinA-=dt*2.2;_q.setFromAxisAngle(_FWD,w.userData.spinA);w.quaternion.copy(_q).multiply(w.userData.q0);});car.position.x=Math.sin(t*28)*0.003;}
  else car.position.x*=0.9;
  car.position.y=bodyPartsY+Math.sin(t*1.4)*0.006;
  ring.rotation.z=t*0.08;particles.rotation.y=t*0.02;
  // exhaust smoke
  if(engineOn){smoke.forEach(s=>{s.life+=dt*0.9;if(s.life>1){s.life=0;s.m.position.set(-2.72,0.42,(Math.random()>0.5?0.52:-0.52));}
    s.m.position.x-=dt*1.6;s.m.position.y+=dt*0.35;s.m.material.opacity=(1-s.life)*0.28;s.m.scale.setScalar(1+s.life*2.4);});}
  else smoke.forEach(s=>s.m.material.opacity*=0.95);
  // camera animation
  if(camAnim){
    camAnim.t+=dt*1.4;const k=camAnim.t>=1?1:1-Math.pow(1-camAnim.t,3);
    camera.position.lerpVectors(camAnim.fromP,camAnim.toP,k);controls.target.lerpVectors(camAnim.fromT,camAnim.toT,k);
    if(camAnim.t>=1)camAnim=null;
  }
  controls.update();composer.render();
}
animate();

addEventListener('resize',()=>{camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight);composer.setSize(innerWidth,innerHeight);});
