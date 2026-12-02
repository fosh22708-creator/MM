import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MODEL_B64 } from './modelData.js';

/* ============================================================
   النموذج الحقيقي مبني داخل Blender 4.2 (blender/build_bmw.py)
   ومصدَّر GLB — هنا فقط نحّمله ونربط أجزاءه المتحركة
   ============================================================ */
export const materials = { paint: null, led: null, tail: null, carbon: null };

export async function createBMW(){
  const bin = Uint8Array.from(atob(MODEL_B64), c => c.charCodeAt(0));
  const gltf = await new GLTFLoader().parseAsync(bin.buffer, '');
  const car = gltf.scene;

  const byName = {};
  car.traverse(o => {
    if (o.name) byName[o.name] = o;
    if (o.isMesh){
      o.castShadow = true; o.receiveShadow = false;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      for (const mm of mats){
        if (!mm || !mm.name) continue;
        // ضبط خامات بلندر لعرض الويب (تباين أوضح بين الجنط والفرامل والإطار)
        if (mm.name.startsWith('RimBlack')){ mm.color.setHex(0x0c0c0e); mm.metalness=0.55; mm.roughness=0.42; mm.envMapIntensity=0.9; }
        if (mm.name.startsWith('Tire')){ mm.color.setHex(0x0a0a0a); mm.metalness=0.0; mm.roughness=0.97; }
        if (mm.name.startsWith('BrakeDisc')){ mm.color.setHex(0xb9c0c8); mm.metalness=0.9; mm.roughness=0.34; }
        if (mm.name.startsWith('Paint')){ mm.envMapIntensity=0.85; }
        if (mm.name.startsWith('Paint')) materials.paint = mm;
        if (mm.name === 'LED') materials.led = mm;
        if (mm.name === 'TailLED') materials.tail = mm;
        if (mm.name.startsWith('Carbon')) materials.carbon = mm;
      }
    }
  });

  const doors = ['Door_R','Door_L'].map(n => byName[n]).filter(Boolean);
  doors.forEach((d,i) => { d.userData.side = i === 0 ? -1 : 1; d.userData.q0 = d.quaternion.clone(); }); // R في بلندر Y+ ← ‏Three Z-
  const wheels = ['Wheel_FR','Wheel_FL','Wheel_RR','Wheel_RL'].map(n => byName[n]).filter(Boolean);
  wheels.forEach(w => { w.userData.q0 = w.quaternion.clone(); w.userData.spinA = 0; });

  // كشافات ضوئية حقيقية أمام الأنوار
  const headlights = [];
  for (const sz of [1,-1]){
    const holder = new THREE.Group();
    const beam = new THREE.SpotLight(0xbfe6ff, 0, 18, 0.48, 0.65, 1.3);
    beam.position.set(2.5, 0.71, sz*0.63);
    beam.target.position.set(9, 0.05, sz*0.9);
    car.add(beam); car.add(beam.target);
    holder.userData.beam = beam;
    headlights.push(holder);
  }


  // لوحات وشعارات مرسومة (فوق نموذج بلندر)
  const plateC = document.createElement('canvas'); plateC.width=512; plateC.height=128;
  const g = plateC.getContext('2d');
  g.fillStyle='#f8fafc'; g.fillRect(0,0,512,128); g.fillStyle='#1c69d4'; g.fillRect(0,0,58,128);
  g.fillStyle='#fff'; g.font='900 23px Arial'; g.textAlign='center'; g.fillText('D',29,104);
  g.fillStyle='#0f172a'; g.font='900 56px Arial'; g.fillText('M•MM 4058',288,84);
  const plateTex = new THREE.CanvasTexture(plateC); plateTex.colorSpace = THREE.SRGBColorSpace;
  const plateMat = new THREE.MeshBasicMaterial({ map: plateTex });
  const pf = new THREE.Mesh(new THREE.BoxGeometry(0.02,0.15,0.70), plateMat); pf.position.set(2.53,0.50,0); car.add(pf);
  const pr = pf.clone(); pr.position.set(-2.545,0.55,0); pr.rotation.y = Math.PI; car.add(pr);

  car.userData = { doors, wheels, headlights, exhausts: [] };
  return car;
}
