import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

function canvasTex(w,h,draw){
  const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);
  const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return t;
}
export const roundelTex = canvasTex(256,256,(g)=>{
  g.fillStyle='#0a0a0a';g.beginPath();g.arc(128,128,126,0,7);g.fill();
  g.fillStyle='#e8eef7';g.beginPath();g.arc(128,128,92,0,7);g.fill();
  g.fillStyle='#1c69d4';g.beginPath();g.moveTo(128,128);g.arc(128,128,92,-Math.PI/2,0);g.fill();
  g.beginPath();g.moveTo(128,128);g.arc(128,128,92,Math.PI/2,Math.PI);g.fill();
  g.fillStyle='#111';g.font='900 27px Arial';g.textAlign='center';g.fillText('B M W',128,34);
});
const carbonTex = canvasTex(256,256,(g)=>{
  g.fillStyle='#0b0d10';g.fillRect(0,0,256,256);g.fillStyle='#181d24';
  for(let y=0;y<16;y++)for(let x=0;x<16;x++)if((x+y)%2===0)g.fillRect(x*16,y*16,16,8);
  g.fillStyle='#242c36';for(let y=0;y<16;y++)for(let x=0;x<16;x++)if((x+y)%2!==0)g.fillRect(x*16,y*16+8,16,8);
});
carbonTex.wrapS=carbonTex.wrapT=THREE.RepeatWrapping;carbonTex.repeat.set(8,4);
const honeyTex = canvasTex(256,256,(g)=>{
  g.fillStyle='#050607';g.fillRect(0,0,256,256);g.strokeStyle='#23272c';g.lineWidth=3;
  const r=14;for(let y=0;y<12;y++)for(let x=0;x<12;x++){const cx=x*r*1.75+(y%2?r:0),cy=y*r*1.5;g.beginPath();for(let i=0;i<6;i++){const a=Math.PI/3*i;const px=cx+r*0.8*Math.cos(a),py=cy+r*0.8*Math.sin(a);i?g.lineTo(px,py):g.moveTo(px,py);}g.closePath();g.stroke();}
});
honeyTex.wrapS=honeyTex.wrapT=THREE.RepeatWrapping;honeyTex.repeat.set(3,2);
const plateTex = canvasTex(512,128,(g)=>{
  g.fillStyle='#f8fafc';g.fillRect(0,0,512,128);g.fillStyle='#1c69d4';g.fillRect(0,0,58,128);
  g.fillStyle='#fff';g.font='900 23px Arial';g.textAlign='center';g.fillText('D',29,104);
  g.fillStyle='#0f172a';g.font='900 56px Arial';g.fillText('M•MM 4058',288,84);
});
const badgeTex = canvasTex(256,128,(g)=>{
  g.clearRect(0,0,256,128);g.fillStyle='#e8edf5';g.font='900 72px Arial';g.textAlign='center';g.fillText('M4',110,88);
  g.fillStyle='#7db9ff';g.fillRect(178,28,14,58);g.fillStyle='#162c6e';g.fillRect(196,28,14,58);g.fillStyle='#e01e2b';g.fillRect(214,28,14,58);
});
const discTex = canvasTex(256,256,(g)=>{
  g.fillStyle='#aeb6bf';g.beginPath();g.arc(128,128,126,0,7);g.fill();g.fillStyle='#7d858f';
  for(let i=0;i<24;i++){const a=i/24*Math.PI*2;g.beginPath();g.arc(128+Math.cos(a)*88,128+Math.sin(a)*88,7,0,7);g.fill();}
  g.strokeStyle='#6b7280';g.lineWidth=2;g.beginPath();g.arc(128,128,58,0,7);g.stroke();
});

export const M = {
  // Sao Paulo Yellow — اللون الأصلي بالصور
  paint: new THREE.MeshPhysicalMaterial({color:0xd7e021,metalness:0.65,roughness:0.28,clearcoat:1,clearcoatRoughness:0.05,envMapIntensity:1.35}),
  carbon: new THREE.MeshPhysicalMaterial({map:carbonTex,metalness:0.7,roughness:0.32,clearcoat:0.9,envMapIntensity:1.25}),
  blackGloss: new THREE.MeshPhysicalMaterial({color:0x05070a,metalness:0.9,roughness:0.1,clearcoat:1,envMapIntensity:1.6}),
  matteBlack: new THREE.MeshStandardMaterial({color:0x08090b,roughness:0.92,metalness:0.1}),
  honey: new THREE.MeshStandardMaterial({map:honeyTex,color:0xffffff,roughness:0.9,metalness:0.2}),
  glass: new THREE.MeshPhysicalMaterial({color:0x0a141f,metalness:0.95,roughness:0.04,clearcoat:1,envMapIntensity:2.2,transparent:true,opacity:0.96}),
  glassSide: new THREE.MeshPhysicalMaterial({color:0x101c28,metalness:0.95,roughness:0.03,clearcoat:1,envMapIntensity:2.4}),
  chrome: new THREE.MeshStandardMaterial({color:0xdfe8f5,metalness:1,roughness:0.08,envMapIntensity:2}),
  darkChrome: new THREE.MeshStandardMaterial({color:0x2b313a,metalness:1,roughness:0.22,envMapIntensity:1.8}),
  tire: new THREE.MeshStandardMaterial({color:0x0a0a0b,roughness:0.96}),
  rimBlack: new THREE.MeshPhysicalMaterial({color:0x07080a,metalness:0.85,roughness:0.22,clearcoat:1,envMapIntensity:1.8}),
  brake: new THREE.MeshStandardMaterial({map:discTex,metalness:0.95,roughness:0.3,envMapIntensity:1.5}),
  caliper: new THREE.MeshStandardMaterial({color:0xd8a018,metalness:0.55,roughness:0.28,emissive:0x332200}),
  led: new THREE.MeshStandardMaterial({color:0xd8efff,emissive:0x6ec1ff,emissiveIntensity:3.2,roughness:0.15}),
  ledBlue: new THREE.MeshStandardMaterial({color:0x9fd4ff,emissive:0x1c7dff,emissiveIntensity:2.8}),
  tail: new THREE.MeshStandardMaterial({color:0x4a0005,emissive:0xff1222,emissiveIntensity:2.8,roughness:0.15}),
  reflector: new THREE.MeshStandardMaterial({color:0x330000,emissive:0xcc0011,emissiveIntensity:1.2}),
  interior: new THREE.MeshStandardMaterial({color:0x12100e,roughness:0.92}),
  leather: new THREE.MeshStandardMaterial({color:0x1c1c1e,roughness:0.8}),
};
export const materials=M;

function mesh(geo,mat,x=0,y=0,z=0,shadow=true){const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);m.castShadow=shadow;m.receiveShadow=shadow;return m;}
function extrudeSide(points,depth,bevel,mat){
  const s=new THREE.Shape();s.moveTo(points[0][0],points[0][1]);
  for(let i=1;i<points.length;i++)s.lineTo(points[i][0],points[i][1]);
  s.closePath();
  const g=new THREE.ExtrudeGeometry(s,{depth,bevelEnabled:true,bevelThickness:bevel,bevelSize:bevel,bevelSegments:6,steps:1});
  g.translate(0,0,-depth/2);const m=new THREE.Mesh(g,mat);m.castShadow=m.receiveShadow=true;return m;
}
function sideGlass(points,z){
  const s=new THREE.Shape();s.moveTo(points[0][0],points[0][1]);
  for(let i=1;i<points.length;i++)s.lineTo(points[i][0],points[i][1]);
  s.closePath();const m=new THREE.Mesh(new THREE.ShapeGeometry(s),M.glassSide);
  m.position.z=z; if(z<0)m.rotation.y=Math.PI; m.castShadow=false;return m;
}

/* عجلة M 826 — أضلع Y مزدوجة سوداء مثل الصور */
function createWheel(){
  const w=new THREE.Group();
  const tire=mesh(new THREE.CylinderGeometry(0.39,0.39,0.295,56),M.tire);tire.rotation.x=Math.PI/2;w.add(tire);
  for(const zz of [-0.148,0.148]) w.add(mesh(new THREE.TorusGeometry(0.335,0.016,10,56),M.matteBlack,0,0,zz,false));
  const well=mesh(new THREE.CylinderGeometry(0.30,0.30,0.27,40),M.matteBlack);well.rotation.x=Math.PI/2;w.add(well);
  const disc=mesh(new THREE.CylinderGeometry(0.235,0.235,0.285,40),M.brake);disc.rotation.x=Math.PI/2;w.add(disc);
  // Y-spokes: 5 أزواج
  for(let i=0;i<5;i++){
    const a=i/5*Math.PI*2;
    for(const off of [-0.16,0.16]){
      const sp=mesh(new RoundedBoxGeometry(0.045,0.275,0.055,3,0.018),M.rimBlack,Math.cos(a+off)*0.155,Math.sin(a+off)*0.155,0.15);
      sp.rotation.z=a+off+Math.PI/2;w.add(sp);
    }
    const rimLip=mesh(new THREE.TorusGeometry(0.295,0.014,8,48),M.rimBlack,0,0,0.148,false);w.add(rimLip);
  }
  const hub=mesh(new THREE.CylinderGeometry(0.068,0.068,0.31,24),M.rimBlack);hub.rotation.x=Math.PI/2;w.add(hub);
  const logo=mesh(new THREE.CircleGeometry(0.05,32),new THREE.MeshBasicMaterial({map:roundelTex}),0,0,0.158,false);w.add(logo);
  const logo2=logo.clone();logo2.rotation.y=Math.PI;logo2.position.z=-0.158;w.add(logo2);
  const cal=mesh(new RoundedBoxGeometry(0.09,0.21,0.09,3,0.025),M.caliper,0.145,0.09,0.07);w.add(cal);
  const cal2=cal.clone();cal2.position.z=-0.07;w.add(cal2);
  return w;
}

export function createBMW(){
  const car=new THREE.Group();const paint=M.paint;

  /* ===== الهيكل الأساسي — سيلويت G82 ===== */
  const body=extrudeSide([
    [2.38,0.30],[2.46,0.55],[2.38,0.74],[2.08,0.84],[1.15,0.91],[-0.70,0.96],[-1.92,0.95],[-2.36,0.90],[-2.46,0.58],[-2.43,0.30],[2.05,0.20]
  ],1.60,0.15,paint);
  car.add(body);
  car.add(mesh(new RoundedBoxGeometry(4.5,0.15,1.68,4,0.06),M.carbon,0,0.18,0)); // أرضية/تنورة كاربون

  // عضلات الرفارف الخلفية العريضة (Haunches) + الأمامية
  for(const sz of [1,-1]){
    const rearH=mesh(new THREE.SphereGeometry(0.62,28,20),paint,-1.58,0.72,sz*0.82);rearH.scale.set(1.25,0.62,0.38);car.add(rearH);
    const frontH=mesh(new THREE.SphereGeometry(0.55,28,20),paint,1.58,0.70,sz*0.82);frontH.scale.set(1.15,0.58,0.36);car.add(frontH);
    // تجويف العجلة الأسود
    for(const wx of [1.58,-1.58]){
      const wellDisc=mesh(new THREE.CircleGeometry(0.485,40),M.matteBlack,wx,0.39,sz*0.945,false);
      if(sz<0)wellDisc.rotation.y=Math.PI;car.add(wellDisc);
    }
  }

  // غطاء المحرك الطويل + خطوطه
  const hood=mesh(new RoundedBoxGeometry(1.65,0.065,1.42,4,0.03),paint,1.48,0.905,0);hood.rotation.z=-0.022;car.add(hood);
  const dome=mesh(new THREE.SphereGeometry(0.5,24,16),paint,1.45,0.90,0);dome.scale.set(1.55,0.14,0.95);car.add(dome);
  for(const zz of [-0.48,0.48]){const l=mesh(new THREE.BoxGeometry(1.45,0.012,0.02),M.blackGloss,1.48,0.935,zz,false);l.rotation.z=-0.022;car.add(l);}

  /* ===== المقصورة — زجاج بدون إطار + سقف كاربون ===== */
  const cabinTrim=extrudeSide([[1.00,0.86],[0.50,1.20],[0.10,1.35],[-0.72,1.37],[-1.22,1.29],[-1.70,0.90]],1.40,0.09,M.blackGloss);
  car.add(cabinTrim);
  const cabin=extrudeSide([[0.95,0.88],[0.46,1.19],[0.08,1.32],[-0.68,1.34],[-1.16,1.26],[-1.62,0.90]],1.34,0.08,M.glass);
  car.add(cabin);
  // زجاج جانبي مفصول بعمود B مثل الصورة
  for(const sz of [1,-1]){
    const z=sz*0.755;
    car.add(sideGlass([[0.82,0.93],[0.42,1.17],[0.05,1.29],[-0.42,1.30],[-0.48,0.93]],z)); // أمامي
    car.add(sideGlass([[-0.56,0.93],[-0.54,1.29],[-1.05,1.24],[-1.48,0.93]],z)); // خلفي
  }
  // سقف كاربون + زعنفة قرش
  const roof=extrudeSide([[0.22,1.34],[-0.08,1.40],[-0.68,1.40],[-0.98,1.33],[-0.86,1.29],[-0.12,1.29]],1.24,0.045,M.carbon);car.add(roof);
  const fin=mesh(new RoundedBoxGeometry(0.22,0.09,0.035,2,0.015),M.blackGloss,-1.02,1.43,0);fin.rotation.z=0.25;car.add(fin);
  // داخلية
  const interior=extrudeSide([[0.82,0.87],[0.32,1.17],[-0.88,1.19],[-1.42,0.89]],1.10,0.05,M.interior);car.add(interior);
  for(const zz of [-0.36,0.36]){
    car.add(mesh(new RoundedBoxGeometry(0.52,0.58,0.40,3,0.09),M.leather,-0.05,0.92,zz));
    car.add(mesh(new RoundedBoxGeometry(0.28,0.16,0.38,2,0.05),M.interior,0.72,0.95,zz*0.3));
  }
  const sw=mesh(new THREE.TorusGeometry(0.155,0.024,10,32),M.interior,0.66,1.02,0.36);sw.rotation.y=0.45;car.add(sw);

  /* ===== الواجهة — شبك Kidney العملاق العمودي (سمة G82) ===== */
  const front=new THREE.Group();front.position.set(2.47,0,0);car.add(front);
  front.add(mesh(new RoundedBoxGeometry(0.16,0.36,1.76,4,0.06),paint,-0.03,0.36,0)); // صدام سفلي
  for(const zz of [-0.295,0.295]){
    const kidney=mesh(new RoundedBoxGeometry(0.12,0.72,0.54,4,0.06),M.blackGloss,0,0.55,zz);front.add(kidney);
    for(let i=0;i<6;i++) front.add(mesh(new THREE.BoxGeometry(0.045,0.035,0.46),M.darkChrome,0.065,0.28+i*0.105,zz,false)); // شرائح أفقية
    const frame=mesh(new RoundedBoxGeometry(0.05,0.78,0.60,3,0.02),M.blackGloss,-0.01,0.55,zz,false);front.add(frame);
  }
  // لوحة أمامية تعبر الشبك مثل الصورة
  const plateF=mesh(new THREE.BoxGeometry(0.03,0.155,0.72),new THREE.MeshBasicMaterial({map:plateTex}),2.545,0.52,0,false);car.add(plateF);
  // فتحات سفلية قرص عسل + شفرات جانبية عمودية
  for(const zz of [-0.63,0.63]){
    const intake=mesh(new RoundedBoxGeometry(0.10,0.26,0.44,3,0.04),M.honey,0.05,0.30,zz);front.add(intake);
    front.add(mesh(new THREE.BoxGeometry(0.04,0.20,0.025),M.blackGloss,0.06,0.52,zz+(zz>0?0.20:-0.20),false)); // Air curtain
  }
  front.add(mesh(new RoundedBoxGeometry(0.10,0.24,0.42,3,0.04),M.honey,0.05,0.29,0));
  front.add(mesh(new RoundedBoxGeometry(0.09,0.07,1.58,2,0.03),M.carbon,0.04,0.145,0)); // سبليتر
  for(const px of [-0.55,-0.2,0.2,0.55]) front.add(mesh(new THREE.SphereGeometry(0.016,10,10),M.blackGloss,0.09,0.42,px,false)); // حساسات

  // أنوار أمامية حادة بليد أزرق مزدوج
  const headlights=[];
  for(const sz of [1,-1]){
    const h=new THREE.Group();h.position.set(0.0,0.70,sz*0.68);h.rotation.y=sz*-0.12;front.add(h);
    const housing=mesh(new RoundedBoxGeometry(0.11,0.15,0.50,3,0.045),M.blackGloss,0,0,0);housing.rotation.z=-0.06;h.add(housing);
    const drl1=mesh(new THREE.BoxGeometry(0.03,0.032,0.38),M.led,0.06,0.032,-0.02,false);drl1.rotation.y=0.15;h.add(drl1);
    const drl2=mesh(new THREE.BoxGeometry(0.03,0.032,0.30),M.ledBlue,0.06,-0.035,-0.05,false);drl2.rotation.y=-0.1;h.add(drl2);
    for(const lz of [0.13,-0.13]) h.add(mesh(new THREE.SphereGeometry(0.042,16,16),M.led,0.055,-0.01,lz,false));
    headlights.push(h);
    const beam=new THREE.SpotLight(0xbfe6ff,0,18,0.5,0.6,1.2);beam.position.set(2.55,0.70,sz*0.68);beam.target.position.set(9,0.1,sz*1.1);car.add(beam);car.add(beam.target);h.userData.beam=beam;
  }
  const fr=mesh(new THREE.CircleGeometry(0.078,32),new THREE.MeshBasicMaterial({map:roundelTex}),2.50,0.88,0,false);fr.rotation.y=Math.PI/2;car.add(fr);

  /* ===== الجانب ===== */
  const doors=[];
  for(const sz of [1,-1]){
    const pivot=new THREE.Group();pivot.position.set(0.68,0.56,sz*0.935);car.add(pivot);
    const door=mesh(new RoundedBoxGeometry(1.52,0.60,0.045,4,0.025),paint,-0.70,0.02,0);pivot.add(door);
    const handle=mesh(new RoundedBoxGeometry(0.24,0.032,0.035,2,0.014),paint,-1.08,0.20,sz>0?0.035:-0.035,false);pivot.add(handle); // يد مدمجة بلون الهيكل
    const crease=mesh(new THREE.BoxGeometry(1.30,0.016,0.018),M.blackGloss,-0.68,-0.14,sz>0?0.03:-0.03,false);crease.rotation.z=0.06;pivot.add(crease);
    pivot.userData.side=sz;doors.push(pivot);
    // عتبة كاربون + خياشيم M سوداء عمودية خلف العجلة الأمامية
    car.add(mesh(new RoundedBoxGeometry(2.0,0.12,0.08,3,0.035),M.carbon,0,0.235,sz*0.93));
    const gill=mesh(new RoundedBoxGeometry(0.07,0.26,0.045,2,0.02),M.blackGloss,1.02,0.66,sz*0.945);gill.rotation.z=-0.18;car.add(gill);
    car.add(mesh(new THREE.BoxGeometry(0.02,0.16,0.02),M.chrome,1.04,0.66,sz*0.97,false));
    // مرآة M بساق مزدوجة وقبعة كاربون
    const mir=new THREE.Group();mir.position.set(0.80,1.00,sz*0.82);car.add(mir);
    mir.add(mesh(new THREE.BoxGeometry(0.14,0.03,0.07),M.blackGloss,0,-0.02,sz*0.05));
    mir.add(mesh(new RoundedBoxGeometry(0.21,0.115,0.14,3,0.045),M.carbon,0.03,0.06,sz*0.13));
  }

  /* ===== الخلفية — أنوار L + ديفيوزر + 4 عوادم ===== */
  const rear=new THREE.Group();rear.position.set(-2.47,0,0);car.add(rear);
  rear.add(mesh(new RoundedBoxGeometry(0.16,0.32,1.76,4,0.06),paint,0.02,0.44,0));
  rear.add(mesh(new RoundedBoxGeometry(0.30,0.055,1.52,3,0.02),M.carbon,0.08,0.965,0)); // سبويلر شفة
  for(const sz of [1,-1]){
    // مصباح L: أفقي + نزلة صغيرة
    const t1=mesh(new RoundedBoxGeometry(0.06,0.085,0.62,3,0.03),M.tail,-0.055,0.76,sz*0.55,false);rear.add(t1);
    const t2=mesh(new RoundedBoxGeometry(0.06,0.16,0.085,3,0.03),M.tail,-0.055,0.685,sz*0.235,false);rear.add(t2);
    rear.add(mesh(new THREE.BoxGeometry(0.03,0.11,0.018),M.reflector,-0.09,0.42,sz*0.80,false)); // عاكس عمودي
  }
  rear.add(mesh(new RoundedBoxGeometry(0.15,0.26,1.62,3,0.05),M.carbon,-0.02,0.25,0)); // ديفيوزر
  for(let i=0;i<6;i++) rear.add(mesh(new THREE.BoxGeometry(0.11,0.17,0.028),M.blackGloss,-0.09,0.23,-0.65+i*0.26,false));
  const exhausts=[];
  for(const zz of [-0.60,-0.40,0.40,0.60]){
    const ex=mesh(new THREE.CylinderGeometry(0.052,0.057,0.24,24),M.darkChrome,-0.13,0.27,zz);ex.rotation.z=Math.PI/2;rear.add(ex);
    const tip=mesh(new THREE.CircleGeometry(0.042,24),M.matteBlack,-0.255,0.27,zz,false);tip.rotation.y=-Math.PI/2;rear.add(tip);exhausts.push(ex);
  }
  const rr=mesh(new THREE.CircleGeometry(0.078,32),new THREE.MeshBasicMaterial({map:roundelTex}),-2.535,0.84,0,false);rr.rotation.y=-Math.PI/2;car.add(rr);
  const badge=mesh(new THREE.PlaneGeometry(0.30,0.15),new THREE.MeshBasicMaterial({map:badgeTex,transparent:true}),-2.545,0.83,0.58,false);badge.rotation.y=-Math.PI/2;car.add(badge);
  const plateR=mesh(new THREE.BoxGeometry(0.02,0.155,0.72),new THREE.MeshBasicMaterial({map:plateTex}),-2.545,0.55,0,false);car.add(plateR);

  car.userData={doors,headlights,exhausts};
  const wheels=[];const positions=[[1.58,0.88],[1.58,-0.88],[-1.58,0.88],[-1.58,-0.88]];
  for(const [x,z] of positions){const w=createWheel();w.position.set(x,0.39,z);if(z<0)w.rotation.y=Math.PI;car.add(w);wheels.push(w);}
  car.userData.wheels=wheels;
  car.traverse(o=>{if(o.isMesh)o.castShadow=true;});
  return car;
}
