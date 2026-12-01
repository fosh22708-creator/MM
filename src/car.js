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
  g.fillStyle='#111';g.font='900 28px Arial';g.textAlign='center';g.fillText('B M W',128,32);
});
const carbonTex = canvasTex(256,256,(g)=>{
  g.fillStyle='#0b0d10';g.fillRect(0,0,256,256);g.fillStyle='#171b20';
  for(let y=0;y<16;y++)for(let x=0;x<16;x++)if((x+y)%2===0)g.fillRect(x*16,y*16,16,8);
  g.fillStyle='#232a33';for(let y=0;y<16;y++)for(let x=0;x<16;x++)if((x+y)%2!==0)g.fillRect(x*16,y*16+8,16,8);
});
carbonTex.wrapS=carbonTex.wrapT=THREE.RepeatWrapping;carbonTex.repeat.set(6,3);
const plateTex = canvasTex(512,128,(g)=>{
  g.fillStyle='#f8fafc';g.fillRect(0,0,512,128);g.fillStyle='#1c69d4';g.fillRect(0,0,58,128);
  g.fillStyle='#fff';g.font='900 24px Arial';g.textAlign='center';g.fillText('EU',29,104);
  g.fillStyle='#0f172a';g.font='900 58px Arial';g.fillText('M • MM 2025',285,84);
});

const M = {
  paint: new THREE.MeshPhysicalMaterial({color:0x0653b6,metalness:0.85,roughness:0.22,clearcoat:1,clearcoatRoughness:0.06,envMapIntensity:1.4}),
  carbon: new THREE.MeshPhysicalMaterial({map:carbonTex,color:0xffffff,metalness:0.7,roughness:0.35,clearcoat:0.8,envMapIntensity:1.2}),
  blackGloss: new THREE.MeshPhysicalMaterial({color:0x05070a,metalness:0.9,roughness:0.12,clearcoat:1,envMapIntensity:1.5}),
  matteBlack: new THREE.MeshStandardMaterial({color:0x0a0c0f,metalness:0.4,roughness:0.85}),
  glass: new THREE.MeshPhysicalMaterial({color:0x0a1626,metalness:0.9,roughness:0.05,clearcoat:1,envMapIntensity:2,transparent:true,opacity:0.92}),
  chrome: new THREE.MeshStandardMaterial({color:0xdfe8f5,metalness:1,roughness:0.08,envMapIntensity:2}),
  darkChrome: new THREE.MeshStandardMaterial({color:0x39424f,metalness:1,roughness:0.25,envMapIntensity:1.6}),
  tire: new THREE.MeshStandardMaterial({color:0x0a0a0b,roughness:0.95,metalness:0.05}),
  rim: new THREE.MeshStandardMaterial({color:0x1a1d22,metalness:1,roughness:0.28,envMapIntensity:1.8}),
  rimFace: new THREE.MeshStandardMaterial({color:0xb8c2d1,metalness:1,roughness:0.15,envMapIntensity:2}),
  brake: new THREE.MeshStandardMaterial({color:0x9aa3ad,metalness:1,roughness:0.35}),
  caliper: new THREE.MeshStandardMaterial({color:0xd4a017,metalness:0.6,roughness:0.3,emissive:0x442d00}),
  led: new THREE.MeshStandardMaterial({color:0xcfeaff,emissive:0x9fd8ff,emissiveIntensity:3,roughness:0.2}),
  ledYellow: new THREE.MeshStandardMaterial({color:0xffe9a8,emissive:0xffc400,emissiveIntensity:2.4}),
  tail: new THREE.MeshStandardMaterial({color:0x550000,emissive:0xff0a1a,emissiveIntensity:2.6,roughness:0.2}),
  interior: new THREE.MeshStandardMaterial({color:0x14100d,roughness:0.9}),
  leather: new THREE.MeshStandardMaterial({color:0x3a1f12,roughness:0.75}),
};
export const materials = M;

function mesh(geo,mat,x=0,y=0,z=0,shadow=true){const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);m.castShadow=shadow;m.receiveShadow=shadow;return m;}
function extrudeSide(points,depth,bevel,mat){
  const s=new THREE.Shape();s.moveTo(points[0][0],points[0][1]);
  for(let i=1;i<points.length;i++)s.lineTo(points[i][0],points[i][1]);
  s.closePath();
  const g=new THREE.ExtrudeGeometry(s,{depth,bevelEnabled:true,bevelThickness:bevel,bevelSize:bevel,bevelSegments:5,steps:1,curveSegments:12});
  g.translate(0,0,-depth/2);const m=new THREE.Mesh(g,mat);m.castShadow=m.receiveShadow=true;return m;
}

function createWheel(){
  const w=new THREE.Group();
  const tire=mesh(new THREE.CylinderGeometry(0.385,0.385,0.30,48,1),M.tire,0,0,0);
  tire.rotation.x=Math.PI/2; w.add(tire);
  // sidewall ring + tread feel
  for(const zz of [-0.151,0.151]){const r=mesh(new THREE.TorusGeometry(0.315,0.018,10,48),M.matteBlack,0,0,zz);w.add(r);}
  const disc=mesh(new THREE.CylinderGeometry(0.24,0.24,0.26,32),M.brake,0,0,0);disc.rotation.x=Math.PI/2;w.add(disc);
  // rim barrel
  const barrel=mesh(new THREE.CylinderGeometry(0.295,0.295,0.28,36,1,true),M.rim,0,0,0);barrel.rotation.x=Math.PI/2;w.add(barrel);
  // 10 twin spokes (M 826 style)
  for(let i=0;i<10;i++){
    const a=(i/10)*Math.PI*2;
    const spoke=mesh(new RoundedBoxGeometry(0.055,0.26,0.06,3,0.02), i%2?M.rimFace:M.rim, Math.cos(a)*0.16, Math.sin(a)*0.16, 0.145);
    spoke.rotation.z=a+Math.PI/2; w.add(spoke);
  }
  const hub=mesh(new THREE.CylinderGeometry(0.075,0.075,0.32,24),M.rimFace,0,0,0);hub.rotation.x=Math.PI/2;w.add(hub);
  const logo=mesh(new THREE.CircleGeometry(0.055,32),new THREE.MeshBasicMaterial({map:roundelTex}),0,0,0.165,false);w.add(logo);
  const logo2=logo.clone();logo2.rotation.y=Math.PI;logo2.position.z=-0.165;w.add(logo2);
  const cal=mesh(new RoundedBoxGeometry(0.10,0.20,0.10,3,0.03),M.caliper,0.14,0.10,0.08);w.add(cal);
  w.userData.spinParts=[tire];
  return w;
}

export function createBMW(){
  const car=new THREE.Group();
  const paint=M.paint;

  // ===== MAIN BODY (side profile extrusion) =====
  const body=extrudeSide([
    [2.42,0.22],[2.46,0.52],[2.34,0.72],[2.05,0.82],[1.15,0.90],[-0.6,0.94],[-1.90,0.93],[-2.38,0.86],[-2.46,0.60],[-2.44,0.26],[2.10,0.16]
  ],1.62,0.14,paint);
  car.add(body);

  // lower carbon skirt / floor
  car.add(mesh(new RoundedBoxGeometry(4.55,0.16,1.72,4,0.06),M.carbon,0,0.17,0));
  // hood with power dome
  const hood=mesh(new RoundedBoxGeometry(1.55,0.07,1.45,4,0.03),paint,1.55,0.90,0);hood.rotation.z=-0.025;car.add(hood);
  car.add(mesh(new RoundedBoxGeometry(0.85,0.06,0.55,3,0.02),paint,1.55,0.95,0)); // dome
  // hood lines
  for(const zz of [-0.52,0.52]){const l=mesh(new THREE.BoxGeometry(1.4,0.012,0.018),M.blackGloss,1.55,0.945,zz,false);car.add(l);}

  // ===== CABIN / GREENHOUSE =====
  const cabin=extrudeSide([
    [1.02,0.84],[0.55,1.18],[0.18,1.34],[-0.55,1.38],[-1.12,1.32],[-1.62,0.92],[-1.72,0.84]
  ],1.38,0.10,M.glass);
  car.add(cabin);
  // carbon roof
  const roof=extrudeSide([[0.30,1.36],[-0.10,1.42],[-0.72,1.42],[-1.02,1.36],[-0.95,1.31],[-0.18,1.31]],1.30,0.05,M.carbon);
  car.add(roof);
  // pillars (paint/gloss)
  for(const [x,z] of [[0.72,0.70],[0.72,-0.70],[-1.32,0.70],[-1.32,-0.70]]){
    const p=mesh(new RoundedBoxGeometry(0.10,0.55,0.06,2,0.02),M.blackGloss,x,1.08,z);p.rotation.z=x>0?-0.5:0.55;car.add(p);
  }
  // interior hint
  const interior=extrudeSide([[0.85,0.86],[0.35,1.20],[-0.9,1.22],[-1.45,0.88]],1.15,0.06,M.interior);car.add(interior);
  for(const zz of [-0.38,0.38]){
    const seat=mesh(new RoundedBoxGeometry(0.55,0.55,0.42,3,0.08),M.leather,0.1,0.92,zz);car.add(seat);
    const dash=mesh(new RoundedBoxGeometry(0.30,0.18,0.40,2,0.05),M.interior,0.78,0.95,zz*0.4);car.add(dash);
  }
  const wheelInterior=mesh(new THREE.TorusGeometry(0.16,0.025,10,32),M.interior,0.72,1.02,0.38);wheelInterior.rotation.y=0.4;car.add(wheelInterior);

  // ===== FENDERS / ARCHES =====
  for(const sx of [1, -1]) for(const sz of [1,-1]){
    const wx=sx*1.58, wz=sz*0.86;
    const arch=mesh(new THREE.TorusGeometry(0.46,0.075,12,28,Math.PI),M.blackGloss,wx,0.38,wz+(sz>0?0.06:-0.06));
    arch.rotation.y=sz>0?0:Math.PI; arch.rotation.z=0; // top half facing outward approximated
    arch.rotation.x=0; arch.rotation.set(0, sz>0?Math.PI/2:-Math.PI/2, 0);
    // simpler: use flattened torus rotated to face sideways
    arch.rotation.set(0,0,0); arch.rotation.y=Math.PI/2;
    car.add(arch);
    const flare=mesh(new RoundedBoxGeometry(1.05,0.22,0.10,3,0.05),paint,wx,0.78,wz+(sz>0?0.05:-0.05));car.add(flare);
  }

  // ===== FRONT: kidney grille + bumper + LEDs =====
  const front=new THREE.Group();front.position.set(2.48,0,0);car.add(front);
  for(const zz of [-0.30,0.30]){
    const kidney=mesh(new RoundedBoxGeometry(0.10,0.52,0.52,4,0.05),M.blackGloss,0,0.52,zz);
    front.add(kidney);
    for(let i=0;i<4;i++) front.add(mesh(new THREE.BoxGeometry(0.04,0.44,0.035),M.darkChrome,0.055,0.52,zz-0.16+i*0.11,false));
    // frame
    const frame=mesh(new THREE.TorusGeometry(0.28,0.018,8,4),M.chrome,0.02,0.52,zz,false);
    frame.rotation.y=Math.PI/2;frame.rotation.x=Math.PI/4;front.add(frame);
  }
  // front bumper + intakes
  front.add(mesh(new RoundedBoxGeometry(0.18,0.34,1.78,4,0.06),paint,-0.02,0.34,0));
  for(const zz of [-0.62,0.62]) front.add(mesh(new RoundedBoxGeometry(0.10,0.22,0.42,3,0.04),M.blackGloss,0.07,0.34,zz));
  front.add(mesh(new RoundedBoxGeometry(0.10,0.18,0.55,3,0.04),M.blackGloss,0.07,0.32,0));
  front.add(mesh(new RoundedBoxGeometry(0.08,0.07,1.55,2,0.03),M.carbon,0.05,0.16,0)); // splitter
  // LED headlights (angular DRL)
  const headlights=[];
  for(const sz of [1,-1]){
    const h=new THREE.Group();h.position.set(0.02,0.68,sz*0.66);front.add(h);
    const housing=mesh(new RoundedBoxGeometry(0.10,0.16,0.48,3,0.04),M.blackGloss,0,0,0);h.add(housing);
    const drl=mesh(new THREE.BoxGeometry(0.03,0.035,0.40),M.led,0.055,0.035,0,false);h.add(drl);
    const drl2=mesh(new THREE.BoxGeometry(0.03,0.035,0.26),M.led,0.055,-0.04,-0.04,false);h.add(drl2);
    const lens=mesh(new THREE.SphereGeometry(0.045,16,16),M.led,0.05,-0.01,0.12,false);h.add(lens);
    const lens2=lens.clone();lens2.position.z=-0.12;h.add(lens2);
    headlights.push(h);
    const beam=new THREE.SpotLight(0xbfe6ff,0,18,0.5,0.6,1.2);beam.position.set(2.55,0.68,sz*0.66);beam.target.position.set(9,0.1,sz*1.1);car.add(beam);car.add(beam.target);
    h.userData.beam=beam;
  }
  // front roundel + plate
  const fr=mesh(new THREE.CircleGeometry(0.085,32),new THREE.MeshBasicMaterial({map:roundelTex}),2.545,0.86,0,false);fr.rotation.y=Math.PI/2;car.add(fr);
  const plate=mesh(new THREE.BoxGeometry(0.02,0.16,0.62),new THREE.MeshBasicMaterial({map:plateTex}),2.56,0.30,0,false);car.add(plate);

  // ===== SIDE DETAILS =====
  const doors=[];
  for(const sz of [1,-1]){
    // door as opening panel (overlay)
    const pivot=new THREE.Group();pivot.position.set(0.72,0.55,sz*0.92);car.add(pivot);
    const door=mesh(new RoundedBoxGeometry(1.55,0.62,0.05,4,0.03),paint,-0.72,0.02,0);
    pivot.add(door);
    const handle=mesh(new RoundedBoxGeometry(0.28,0.035,0.04,2,0.015),M.blackGloss,-1.15,0.22,sz>0?0.04:-0.04,false);pivot.add(handle);
    const crease=mesh(new THREE.BoxGeometry(1.35,0.018,0.02),M.blackGloss,-0.72,-0.12,sz>0?0.035:-0.035,false);pivot.add(crease);
    pivot.userData.side=sz; doors.push(pivot);
    // side skirt carbon + M gill
    car.add(mesh(new RoundedBoxGeometry(2.05,0.13,0.09,3,0.04),M.carbon,0,0.24,sz*0.92));
    const gill=mesh(new RoundedBoxGeometry(0.34,0.14,0.05,2,0.02),M.blackGloss,0.95,0.72,sz*0.94);car.add(gill);
    car.add(mesh(new THREE.BoxGeometry(0.20,0.025,0.02),M.led,0.95,0.72,sz*0.97,false));
    // mirror
    const mirror=new THREE.Group();mirror.position.set(0.78,1.02,sz*0.86);car.add(mirror);
    mirror.add(mesh(new THREE.BoxGeometry(0.16,0.04,0.10),M.blackGloss,0,0,sz*0.06));
    mirror.add(mesh(new RoundedBoxGeometry(0.20,0.11,0.13,3,0.04),M.carbon,0.02,0.07,sz*0.14));
  }

  // ===== REAR =====
  const rear=new THREE.Group();rear.position.set(-2.48,0,0);car.add(rear);
  rear.add(mesh(new RoundedBoxGeometry(0.16,0.30,1.78,4,0.06),paint,0.02,0.42,0));
  // full-width LED tail bar
  const tailBar=mesh(new RoundedBoxGeometry(0.06,0.09,1.55,3,0.03),M.tail, -0.06,0.78,0,false);rear.add(tailBar);
  for(const sz of [1,-1]){
    const t=mesh(new RoundedBoxGeometry(0.06,0.13,0.55,3,0.03),M.tail,-0.06,0.72,sz*0.62,false);rear.add(t);
  }
  // trunk lip spoiler carbon
  rear.add(mesh(new RoundedBoxGeometry(0.28,0.05,1.55,3,0.02),M.carbon,0.10,0.97,0));
  // diffuser + quad exhaust
  rear.add(mesh(new RoundedBoxGeometry(0.14,0.24,1.60,3,0.05),M.carbon,-0.02,0.24,0));
  for(let i=0;i<5;i++) rear.add(mesh(new THREE.BoxGeometry(0.10,0.16,0.03),M.blackGloss,-0.08,0.22,-0.6+i*0.3,false));
  const exhausts=[];
  for(const zz of [-0.62,-0.42,0.42,0.62]){
    const ex=mesh(new THREE.CylinderGeometry(0.055,0.06,0.22,24),M.darkChrome,-0.12,0.28,zz);
    ex.rotation.z=Math.PI/2;rear.add(ex);
    const tip=mesh(new THREE.CylinderGeometry(0.048,0.048,0.02,24),M.blackGloss,-0.235,0.28,zz,false);tip.rotation.z=Math.PI/2;rear.add(tip);
    exhausts.push(ex);
  }
  const rr=mesh(new THREE.CircleGeometry(0.085,32),new THREE.MeshBasicMaterial({map:roundelTex}),-2.545,0.86,0,false);rr.rotation.y=-Math.PI/2;car.add(rr);
  const rplate=mesh(new THREE.BoxGeometry(0.02,0.16,0.62),new THREE.MeshBasicMaterial({map:plateTex}),-2.56,0.52,0,false);rplate.rotation.y=Math.PI;car.add(rplate);
  // M4 badge hint
  car.userData={doors,headlights,exhausts,tailBar};

  // ===== WHEELS =====
  const wheels=[];
  const positions=[[1.58,0.92],[1.58,-0.92],[-1.58,0.92],[-1.58,-0.92]];
  for(const [x,z] of positions){
    const w=createWheel();w.position.set(x,0.385,z); if(z<0) w.rotation.y=Math.PI;
    car.add(w);wheels.push(w);
  }
  car.userData.wheels=wheels;

  // brake glow discs hidden
  car.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=false;}});
  return car;
}
