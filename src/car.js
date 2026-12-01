import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

/* ============================================================
   BMW M4 G82 — هيكل منحوت بتقنية Loft (مقاطع عرضية ناعمة)
   مثل نمذجة السيارات الحقيقية، وليس صناديق مركّبة
   ============================================================ */
function canvasTex(w,h,draw,rep){
  const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);
  const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;
  if(rep){t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(rep[0],rep[1]);}
  return t;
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
},[8,4]);
const honeyTex = canvasTex(256,256,(g)=>{
  g.fillStyle='#050607';g.fillRect(0,0,256,256);g.strokeStyle='#262b31';g.lineWidth=3;
  const r=14;for(let y=0;y<12;y++)for(let x=0;x<12;x++){const cx=x*r*1.75+(y%2?r:0),cy=y*r*1.5;g.beginPath();for(let i=0;i<6;i++){const a=Math.PI/3*i;const px=cx+r*0.8*Math.cos(a),py=cy+r*0.8*Math.sin(a);i?g.lineTo(px,py):g.moveTo(px,py);}g.closePath();g.stroke();}
},[4,2]);
const treadTex = canvasTex(256,64,(g)=>{
  g.fillStyle='#0b0b0c';g.fillRect(0,0,256,64);g.fillStyle='#17181a';
  for(let x=0;x<16;x++){g.save();g.translate(x*16+8,32);g.rotate(0.5);g.fillRect(-3,-26,6,52);g.restore();}
  g.fillStyle='#080809';g.fillRect(0,28,256,8);
},[12,1]);
const discTex = canvasTex(256,256,(g)=>{
  g.fillStyle='#b4bcc4';g.beginPath();g.arc(128,128,126,0,7);g.fill();g.fillStyle='#79828c';
  for(let r=0;r<3;r++)for(let i=0;i<18;i++){const a=i/18*Math.PI*2+r*0.3;g.beginPath();g.arc(128+Math.cos(a)*(62+r*24),128+Math.sin(a)*(62+r*24),5,0,7);g.fill();}
  g.strokeStyle='#69727d';g.lineWidth=3;g.beginPath();g.arc(128,128,50,0,7);g.stroke();
});
const plateTex = canvasTex(512,128,(g)=>{
  g.fillStyle='#f8fafc';g.fillRect(0,0,512,128);g.fillStyle='#1c69d4';g.fillRect(0,0,58,128);
  g.fillStyle='#fff';g.font='900 23px Arial';g.textAlign='center';g.fillText('D',29,104);
  g.fillStyle='#0f172a';g.font='900 56px Arial';g.fillText('M•MM 4058',288,84);
});
const badgeTex = canvasTex(256,128,(g)=>{
  g.clearRect(0,0,256,128);g.fillStyle='#e8edf5';g.font='900 70px Arial';g.textAlign='center';g.fillText('M4',105,88);
  g.fillStyle='#7db9ff';g.fillRect(172,30,13,56);g.fillStyle='#162c6e';g.fillRect(189,30,13,56);g.fillStyle='#e01e2b';g.fillRect(206,30,13,56);
});

export const M = {
  paint: new THREE.MeshPhysicalMaterial({color:0xd2dd06,metalness:0.15,roughness:0.32,clearcoat:1,clearcoatRoughness:0.04,envMapIntensity:0.75,side:THREE.DoubleSide}),
  carbon: new THREE.MeshPhysicalMaterial({map:carbonTex,metalness:0.6,roughness:0.35,clearcoat:0.9,envMapIntensity:1.0}),
  blackGloss: new THREE.MeshPhysicalMaterial({color:0x05070a,metalness:0.8,roughness:0.12,clearcoat:1,envMapIntensity:1.3}),
  matteBlack: new THREE.MeshStandardMaterial({color:0x08090b,roughness:0.95,side:THREE.DoubleSide}),
  honey: new THREE.MeshStandardMaterial({map:honeyTex,roughness:0.9,metalness:0.2}),
  glass: new THREE.MeshPhysicalMaterial({color:0x05090e,metalness:0.9,roughness:0.05,clearcoat:1,envMapIntensity:1.0}),
  chrome: new THREE.MeshStandardMaterial({color:0xdfe8f5,metalness:1,roughness:0.1,envMapIntensity:1.8}),
  darkChrome: new THREE.MeshStandardMaterial({color:0x2b313a,metalness:1,roughness:0.2,envMapIntensity:1.7}),
  tire: new THREE.MeshStandardMaterial({map:treadTex,color:0xffffff,roughness:0.97}),
  tireSide: new THREE.MeshStandardMaterial({color:0x0c0c0d,roughness:0.94}),
  rimBlack: new THREE.MeshPhysicalMaterial({color:0x0a0b0d,metalness:0.9,roughness:0.18,clearcoat:1,envMapIntensity:1.6}),
  rimLip: new THREE.MeshStandardMaterial({color:0x8f9aa6,metalness:1,roughness:0.22,envMapIntensity:1.8}),
  brake: new THREE.MeshStandardMaterial({map:discTex,metalness:0.9,roughness:0.32,envMapIntensity:1.4}),
  caliper: new THREE.MeshStandardMaterial({color:0xd8a018,metalness:0.5,roughness:0.3,emissive:0x2a1c00}),
  led: new THREE.MeshStandardMaterial({color:0xd8efff,emissive:0x7cc4ff,emissiveIntensity:3.4,roughness:0.15}),
  ledBlue: new THREE.MeshStandardMaterial({color:0x9fd4ff,emissive:0x1c7dff,emissiveIntensity:3}),
  tail: new THREE.MeshStandardMaterial({color:0x4a0005,emissive:0xff1222,emissiveIntensity:3,roughness:0.15}),
  reflector: new THREE.MeshStandardMaterial({color:0x330000,emissive:0xcc0011,emissiveIntensity:1.4}),
  interior: new THREE.MeshStandardMaterial({color:0x100e0c,roughness:0.92}),
  leather: new THREE.MeshStandardMaterial({color:0x191919,roughness:0.82}),
};
export const materials=M;

function mesh(geo,mat,x=0,y=0,z=0,shadow=true){const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);m.castShadow=shadow;m.receiveShadow=shadow;return m;}
function bar(p1,p2,r,mat){
  const d=new THREE.Vector3().subVectors(p2,p1);const len=d.length();
  const m=new THREE.Mesh(new THREE.CylinderGeometry(r,r,len,10),mat);
  m.position.copy(p1).addScaledVector(d,0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.clone().normalize());
  m.castShadow=true;return m;
}
function tube(points,r,mat,seg=40){
  const curve=new THREE.CatmullRomCurve3(points.map(p=>new THREE.Vector3(...p)));
  const m=new THREE.Mesh(new THREE.TubeGeometry(curve,seg,r,8,false),mat);m.castShadow=true;return m;
}
/* Catmull-Rom أحادي البعد لتنعيم المقاطع */
function cr(p0,p1,p2,p3,t){const t2=t*t,t3=t2*t;return 0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3);}
function sampleStations(st,n){
  const out=[];const keys=['x','w','y0','y1'];
  for(let i=0;i<n;i++){
    const f=i/(n-1)*(st.length-1);const idx=Math.min(st.length-2,Math.floor(f));const t=f-idx;
    const o={};for(const k of keys){
      const p0=st[Math.max(0,idx-1)][k],p1=st[idx][k],p2=st[idx+1][k],p3=st[Math.min(st.length-1,idx+2)][k];
      o[k]=cr(p0,p1,p2,p3,t);
    }out.push(o);
  }return out;
}
/* توليد سطح Loft من مقاطع عرضية — جسم ناعم كامل */
function loft(stations,{samples=90,radial=36,topNarrow=0.16,topPow=0.85,narrowPow=2}={}){
  const st=sampleStations(stations,samples);
  const pos=[],idx=[],uvs=[];
  for(let i=0;i<st.length;i++){
    const s=st[i];const mid=(s.y0+s.y1)/2,topH=s.y1-mid,botH=mid-s.y0;
    for(let j=0;j<radial;j++){
      const th=j/radial*Math.PI*2,co=Math.cos(th),si=Math.sin(th);
      let z=s.w*Math.sign(co)*Math.pow(Math.abs(co),0.72);
      let y;
      if(si>=0){y=mid+topH*Math.pow(si,topPow);z*=1-topNarrow*Math.pow(si,narrowPow);}
      else{y=mid+botH*si;}
      pos.push(s.x,y,z);uvs.push(i/(st.length-1)*8,j/radial);
    }
  }
  for(let i=0;i<st.length-1;i++)for(let j=0;j<radial;j++){
    const a=i*radial+j,b=i*radial+(j+1)%radial,c=(i+1)*radial+j,d=(i+1)*radial+(j+1)%radial;
    idx.push(a,b,c,b,d,c);
  }
  // أغطية الطرفين
  const addCap=(si,flip)=>{
    const s=st[si];const ci=pos.length/3;pos.push(s.x,(s.y0+s.y1)/2,0);uvs.push(0.5,0.5);
    for(let j=0;j<radial;j++){const a=si*radial+j,b=si*radial+(j+1)%radial;flip?idx.push(ci,b,a):idx.push(ci,a,b);}
  };
  addCap(0,false);addCap(st.length-1,true);
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
  g.setAttribute('uv',new THREE.Float32BufferAttribute(uvs,2));
  g.setIndex(idx);g.computeVertexNormals();return g;
}
/* شريط سطحي جزئي (للسقف الكاربون) */
function loftBand(stations,{samples=60,from=0.45,to=2.6,steps=10,offset=0.008,topNarrow=0.35,topPow=0.55}={}){
  const st=sampleStations(stations,samples);const pos=[],idx=[];
  for(let i=0;i<st.length;i++){
    const s=st[i];const mid=(s.y0+s.y1)/2,topH=s.y1-mid;
    for(let j=0;j<=steps;j++){
      const th=from+(to-from)*j/steps,co=Math.cos(th),si=Math.sin(th);
      let z=s.w*Math.sign(co)*Math.pow(Math.abs(co),0.72);z*=1-topNarrow*si*si;
      const y=mid+topH*Math.pow(Math.max(si,0),topPow);
      pos.push(s.x,y+offset,z*(1+offset));
    }
  }
  const cols=steps+1;
  for(let i=0;i<st.length-1;i++)for(let j=0;j<steps;j++){const a=i*cols+j,b=a+1,c=a+cols,d=c+1;idx.push(a,c,b,b,c,d);}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(idx);g.computeVertexNormals();return g;
}

/* عجلة واقعية: إطار + جنط بأضلع متفرعة + قرص مثقوب */
function createWheel(){
  const w=new THREE.Group();
  const tread=mesh(new THREE.CylinderGeometry(0.39,0.39,0.28,56,1,true),M.tire);tread.rotation.x=Math.PI/2;w.add(tread);
  for(const zz of [-0.125,0.125]){
    w.add(mesh(new THREE.TorusGeometry(0.325,0.068,14,56),M.tireSide,0,0,zz,false));
    w.add(mesh(new THREE.TorusGeometry(0.298,0.012,8,56),M.rimLip,0,0,zz*1.14,false));
  }
  const disc=mesh(new THREE.CylinderGeometry(0.235,0.235,0.288,44),M.brake);disc.rotation.x=Math.PI/2;w.add(disc);
  w.add(mesh(new THREE.CylinderGeometry(0.30,0.30,0.26,44,1,true),M.matteBlack)).children;
  const barrel=mesh(new THREE.CylinderGeometry(0.295,0.295,0.26,44,1,true),M.rimBlack);barrel.rotation.x=Math.PI/2;w.add(barrel);
  // أضلع Y: من المحور لنقطة وسطية ثم تفرعان للحافة
  for(let i=0;i<5;i++){
    const a=i/5*Math.PI*2;
    const hubP=new THREE.Vector3(Math.cos(a)*0.05,Math.sin(a)*0.05,0.145);
    const midP=new THREE.Vector3(Math.cos(a)*0.17,Math.sin(a)*0.17,0.15);
    w.add(bar(hubP,midP,0.026,M.rimBlack));
    for(const off of [-0.22,0.22]){
      const rimP=new THREE.Vector3(Math.cos(a+off)*0.285,Math.sin(a+off)*0.285,0.145);
      w.add(bar(midP,rimP,0.02,M.rimBlack));
    }
  }
  for(const fz of [0.128,-0.128]){const df=mesh(new THREE.CircleGeometry(0.232,40),M.brake,0,0,fz,false);if(fz<0)df.rotation.y=Math.PI;w.add(df);}
  const hub=mesh(new THREE.CylinderGeometry(0.07,0.07,0.31,24),M.rimBlack);hub.rotation.x=Math.PI/2;w.add(hub);
  const logo=mesh(new THREE.CircleGeometry(0.052,32),new THREE.MeshBasicMaterial({map:roundelTex}),0,0,0.16,false);w.add(logo);
  const logo2=logo.clone();logo2.rotation.y=Math.PI;logo2.position.z=-0.16;w.add(logo2);
  for(const zz of [0.07,-0.07]) w.add(mesh(new RoundedBoxGeometry(0.095,0.22,0.095,3,0.03),M.caliper,0.15,0.08,zz));
  return w;
}

export function createBMW(){
  const car=new THREE.Group();const paint=M.paint;

  /* ===== الجسم الرئيسي Loft ===== */
  const bodyGeo=loft([
    {x: 2.48,w:0.45,y0:0.42,y1:0.60},
    {x: 2.42,w:0.84,y0:0.30,y1:0.69},
    {x: 2.26,w:0.92,y0:0.23,y1:0.78},
    {x: 1.95,w:0.95,y0:0.21,y1:0.85},
    {x: 1.58,w:0.97,y0:0.20,y1:0.895},
    {x: 0.90,w:0.94,y0:0.20,y1:0.925},
    {x: 0.00,w:0.95,y0:0.20,y1:0.945},
    {x:-1.00,w:0.97,y0:0.20,y1:0.955},
    {x:-1.58,w:1.00,y0:0.20,y1:0.96},
    {x:-2.05,w:0.97,y0:0.22,y1:0.955},
    {x:-2.36,w:0.91,y0:0.28,y1:0.915},
    {x:-2.47,w:0.68,y0:0.40,y1:0.84},
  ],{samples:110,radial:40,topNarrow:0.15});
  const bodyMesh=new THREE.Mesh(bodyGeo,paint);bodyMesh.castShadow=bodyMesh.receiveShadow=true;car.add(bodyMesh);
  car.add(mesh(new RoundedBoxGeometry(4.45,0.13,1.62,4,0.05),M.carbon,0,0.17,0));

  /* ===== المقصورة الزجاجية Loft + سقف كاربون ===== */
  const cabinStations=[
    {x: 1.08,w:0.40,y0:0.86,y1:0.94},
    {x: 0.88,w:0.64,y0:0.86,y1:1.12},
    {x: 0.55,w:0.71,y0:0.86,y1:1.27},
    {x: 0.15,w:0.74,y0:0.86,y1:1.325},
    {x:-0.45,w:0.75,y0:0.86,y1:1.335},
    {x:-0.95,w:0.72,y0:0.86,y1:1.31},
    {x:-1.35,w:0.65,y0:0.86,y1:1.20},
    {x:-1.68,w:0.50,y0:0.86,y1:1.01},
    {x:-1.80,w:0.34,y0:0.86,y1:0.93},
  ];
  const cabin=new THREE.Mesh(loft(cabinStations,{samples:80,radial:36,topNarrow:0.52,topPow:0.55,narrowPow:1.15}),M.glass);
  cabin.castShadow=true;car.add(cabin);
  const roofBand=new THREE.Mesh(loftBand(cabinStations,{samples:60,from:0.85,to:2.29,steps:8,offset:0.006}),M.carbon);
  roofBand.castShadow=true;car.add(roofBand);
  // زعنفة قرش + خط وسط الزجاج الخلفي
  const fin=mesh(new RoundedBoxGeometry(0.20,0.085,0.032,2,0.014),M.blackGloss,-1.06,1.40,0);fin.rotation.z=0.22;car.add(fin);
  // داخلية خفيفة خلف الزجاج
  for(const zz of [-0.35,0.35]){
    car.add(mesh(new RoundedBoxGeometry(0.5,0.55,0.4,3,0.09),M.leather,-0.02,0.93,zz));
    car.add(mesh(new RoundedBoxGeometry(0.26,0.15,0.36,2,0.05),M.interior,0.68,0.96,zz*0.3));
  }
  const swheel=mesh(new THREE.TorusGeometry(0.15,0.023,10,32),M.interior,0.60,1.03,0.35);swheel.rotation.y=0.45;car.add(swheel);

  /* ===== أقواس العجلات + رفارف ===== */
  for(const sz of [1,-1]) for(const wx of [1.58,-1.58]){
    const discA=mesh(new THREE.CircleGeometry(0.50,44),M.matteBlack,wx,0.395,sz*0.955,false);
    if(sz<0)discA.rotation.y=Math.PI;car.add(discA);
    const lip=mesh(new THREE.TorusGeometry(0.495,0.02,10,44,Math.PI),paint,wx,0.395,sz*0.965,false);car.add(lip);
  }

  /* ===== خطوط الهيكل: أغطية/أبواب/حزام ===== */
  for(const sz of [1,-1]){
    const z=0.952;
    // فاصل الباب منحني
    car.add(tube([[0.70,0.90,z],[0.72,0.60,z+0.004],[0.70,0.34,z]],0.008,M.matteBlack,20));
    car.add(tube([[-0.82,0.90,z],[-0.84,0.60,z+0.004],[-0.82,0.34,z]],0.008,M.matteBlack,20));
    car.add(tube([[0.70,0.345,z],[-0.82,0.345,z]],0.007,M.matteBlack,10));
    // كسرة جانبية رياضية من الخياشيم للخلف
    car.add(tube([[1.02,0.62,0.955],[0.2,0.52,0.975],[-0.9,0.55,0.985]],0.009,M.matteBlack,30));
    // حزام النوافذ الأسود
    car.add(tube([[1.02,0.90,0.70],[0.2,0.915,0.775],[-0.8,0.915,0.76],[-1.62,0.90,0.60]],0.016,M.blackGloss,40));
    if(sz<0) car.children.slice(-4).forEach(o=>{o.scale.z=-1;});
  }

  /* ===== الواجهة ===== */
  const front=new THREE.Group();front.position.set(2.44,0,0);car.add(front);
  for(const zz of [-0.29,0.29]){
    const kidney=mesh(new RoundedBoxGeometry(0.13,0.74,0.53,4,0.07),M.blackGloss,0.02,0.52,zz);front.add(kidney);
    for(let i=0;i<6;i++) front.add(mesh(new RoundedBoxGeometry(0.05,0.032,0.45,2,0.012),M.darkChrome,0.09,0.26+i*0.105,zz,false));
  }
  const plateF=mesh(new THREE.BoxGeometry(0.03,0.15,0.70),new THREE.MeshBasicMaterial({map:plateTex}),2.52,0.52,0,false);car.add(plateF);
  for(const zz of [-0.62,0.62]){
    const intake=mesh(new RoundedBoxGeometry(0.09,0.20,0.42,3,0.045),M.honey,0.0,0.30,zz);front.add(intake);
    front.add(mesh(new THREE.BoxGeometry(0.035,0.22,0.022),M.blackGloss,0.07,0.55,zz+(zz>0?0.21:-0.21),false));
    front.add(mesh(new THREE.SphereGeometry(0.017,10,10),M.blackGloss,0.10,0.44,zz*0.45,false));
  }
  front.add(mesh(new RoundedBoxGeometry(0.09,0.19,0.42,3,0.045),M.honey,0.0,0.29,0));
  front.add(mesh(new RoundedBoxGeometry(0.10,0.07,1.60,2,0.03),M.carbon,0.03,0.145,0));
  front.add(mesh(new RoundedBoxGeometry(0.13,0.20,1.74,3,0.05),paint,-0.05,0.30,0));

  // أنوار أمامية: عدسات داكنة + توقيع LED منحني
  const headlights=[];
  for(const sz of [1,-1]){
    const h=new THREE.Group();h.position.set(2.36,0.715,sz*0.63);h.rotation.y=sz*-0.30;car.add(h);
    const housing=mesh(new RoundedBoxGeometry(0.13,0.135,0.44,4,0.05),M.blackGloss,0,0,0);housing.rotation.z=-0.05;h.add(housing);
    const lens=mesh(new RoundedBoxGeometry(0.04,0.12,0.46,3,0.04),M.glass,0.055,0,0,false);h.add(lens);
    for(const off of [0.028,-0.032]){
      const pts=[];for(let i=0;i<=8;i++){const t=i/8;pts.push(new THREE.Vector3(0.082,off+Math.sin(t*2.2)*0.012,-0.19+t*0.36));}
      const drl=new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts),20,0.011,8),off>0?M.led:M.ledBlue);h.add(drl);
    }
    for(const lz of [0.12,-0.12]) h.add(mesh(new THREE.SphereGeometry(0.04,16,16),M.led,0.06,-0.005,lz,false));
    const beam=new THREE.SpotLight(0xbfe6ff,0,18,0.48,0.65,1.3);beam.position.set(2.5,0.7,sz*0.66);beam.target.position.set(9,0.05,sz*1.0);car.add(beam);car.add(beam.target);
    h.userData.beam=beam;headlights.push(h);
  }
  const fr=mesh(new THREE.CircleGeometry(0.075,32),new THREE.MeshBasicMaterial({map:roundelTex}),2.475,0.86,0,false);fr.rotation.y=Math.PI/2;car.add(fr);

  /* ===== الجانب ===== */
  car.userData._doorPatch=(sz)=>{
    const st=sampleStations([
      {x: 2.48,w:0.45,y0:0.42,y1:0.60},{x: 2.42,w:0.84,y0:0.30,y1:0.69},{x: 2.26,w:0.92,y0:0.23,y1:0.78},
      {x: 1.95,w:0.95,y0:0.21,y1:0.85},{x: 1.58,w:0.97,y0:0.20,y1:0.895},{x: 0.90,w:0.94,y0:0.20,y1:0.925},
      {x: 0.00,w:0.95,y0:0.20,y1:0.945},{x:-1.00,w:0.97,y0:0.20,y1:0.955},{x:-1.58,w:1.00,y0:0.20,y1:0.96},
      {x:-2.05,w:0.97,y0:0.22,y1:0.955},{x:-2.36,w:0.91,y0:0.28,y1:0.915},{x:-2.47,w:0.68,y0:0.40,y1:0.84},
    ],90).filter(q=>q.x<=0.71&&q.x>=-0.83);
    const steps=14,pos=[],idx=[];
    for(let i=0;i<st.length;i++){const q=st[i],mid=(q.y0+q.y1)/2,topH=q.y1-mid,botH=mid-q.y0;
      for(let j=0;j<=steps;j++){const th=-1.04+(2.08*j/steps),co=Math.cos(th),si=Math.sin(th);
        let z=q.w*Math.sign(co)*Math.pow(Math.abs(co),0.72);let y;
        if(si>=0){y=mid+topH*Math.pow(si,0.85);z*=1-0.15*si*si;}else{y=mid+botH*si;}
        pos.push(q.x-0.70,y,sz*z-sz*0.93+sz*0.006);
      }}
    const cols=steps+1;
    for(let i=0;i<st.length-1;i++)for(let j=0;j<steps;j++){const a=i*cols+j,b=a+1,c=a+cols,d=c+1;idx.push(a,b,c,b,d,c);}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(idx);g.computeVertexNormals();
    const m=new THREE.Mesh(g,paint);m.castShadow=true;return m;
  };
  const doors=[];
  for(const sz of [1,-1]){
    const pivot=new THREE.Group();pivot.position.set(0.70,0,sz*0.93);car.add(pivot);
    const door=car.userData._doorPatch(sz);pivot.add(door);
    const handle=mesh(new RoundedBoxGeometry(0.23,0.03,0.03,2,0.013),paint,-1.10,0.19,sz>0?0.03:-0.03,false);pivot.add(handle);
    pivot.userData.side=sz;doors.push(pivot);
    car.add(mesh(new RoundedBoxGeometry(1.95,0.08,0.06,3,0.025),M.carbon,-0.05,0.225,sz*0.925));
    const gill=mesh(new RoundedBoxGeometry(0.065,0.27,0.04,2,0.018),M.blackGloss,1.04,0.65,sz*0.955);gill.rotation.z=-0.16;car.add(gill);
    const mir=new THREE.Group();mir.position.set(0.82,1.00,sz*0.78);car.add(mir);
    mir.add(mesh(new THREE.BoxGeometry(0.15,0.028,0.075),M.blackGloss,0,-0.02,sz*0.06));
    const cap=mesh(new RoundedBoxGeometry(0.21,0.115,0.145,3,0.05),M.carbon,0.03,0.065,sz*0.14);mir.add(cap);
    const mglass=mesh(new THREE.BoxGeometry(0.02,0.085,0.11),M.glass,-0.075,0.06,sz*0.14,false);mir.add(mglass);
  }

  /* ===== الخلفية ===== */
  const rear=new THREE.Group();rear.position.set(-2.44,0,0);car.add(rear);
  rear.add(mesh(new RoundedBoxGeometry(0.14,0.22,1.72,3,0.05),paint,0.0,0.40,0));
  const spoiler=mesh(new RoundedBoxGeometry(0.30,0.045,1.50,3,0.02),M.carbon,0.06,0.955,0);rear.add(spoiler);
  for(const sz of [1,-1]){
    const pts=[new THREE.Vector3(-0.06,0.78,sz*0.86),new THREE.Vector3(-0.075,0.775,sz*0.55),new THREE.Vector3(-0.075,0.74,sz*0.30),new THREE.Vector3(-0.07,0.665,sz*0.27)];
    const tl=new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts),24,0.032,10),M.tail);rear.add(tl);
    const housingT=mesh(new RoundedBoxGeometry(0.05,0.10,0.58,3,0.03),M.blackGloss,-0.045,0.755,sz*0.57,false);rear.add(housingT);
    rear.add(mesh(new THREE.BoxGeometry(0.025,0.11,0.018),M.reflector,-0.08,0.42,sz*0.79,false));
  }
  rear.add(mesh(new RoundedBoxGeometry(0.15,0.26,1.60,3,0.05),M.carbon,-0.03,0.25,0));
  for(let i=0;i<6;i++) rear.add(mesh(new THREE.BoxGeometry(0.11,0.17,0.026),M.blackGloss,-0.10,0.23,-0.65+i*0.26,false));
  const exhausts=[];
  for(const zz of [-0.60,-0.40,0.40,0.60]){
    const ex=mesh(new THREE.CylinderGeometry(0.052,0.058,0.24,24),M.darkChrome,-0.13,0.27,zz);ex.rotation.z=Math.PI/2;rear.add(ex);
    const tip=mesh(new THREE.CircleGeometry(0.042,24),M.matteBlack,-0.255,0.27,zz,false);tip.rotation.y=-Math.PI/2;rear.add(tip);exhausts.push(ex);
  }
  const rr=mesh(new THREE.CircleGeometry(0.075,32),new THREE.MeshBasicMaterial({map:roundelTex}),-2.50,0.845,0,false);rr.rotation.y=-Math.PI/2;car.add(rr);
  const badge=mesh(new THREE.PlaneGeometry(0.30,0.15),new THREE.MeshBasicMaterial({map:badgeTex,transparent:true}),-2.505,0.84,0.58,false);badge.rotation.y=-Math.PI/2;car.add(badge);
  const plateR=mesh(new THREE.BoxGeometry(0.02,0.15,0.70),new THREE.MeshBasicMaterial({map:plateTex}),-2.51,0.55,0,false);car.add(plateR);

  car.userData={doors,headlights,exhausts};
  const wheels=[];const positions=[[1.58,0.90],[1.58,-0.90],[-1.58,0.90],[-1.58,-0.90]];
  for(const [x,z] of positions){const w=createWheel();w.position.set(x,0.39,z);if(z<0)w.rotation.y=Math.PI;car.add(w);wheels.push(w);}
  car.userData.wheels=wheels;
  return car;
}
