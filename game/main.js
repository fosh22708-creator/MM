// ============================================================
// 🏎️ محاكي القيادة الواقعي — Realistic Driving Simulator
// Three.js + WebGL · بيئة مفتوحة، إضاءة ديناميكية، فيزياء قيادة
// ============================================================
import * as THREE from 'three';

// ---------------------- إعدادات عامة ----------------------
const CONFIG = {
  maxSpeed: 60,            // م/ث ≈ 216 كم/س
  enginePower: 10,         // تسارع
  brakePower: 17,
  reversePower: 7,
  wheelBase: 2.9,
  roadHalfWidth: 7.0,
  laneOffset: 3.5,
  terrainSize: 2400,
  fogNear: 320,
  fogFar: 1700,
};

// ---------------------- أدوات رياضية ----------------------
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
function smoothstep(edge0, edge1, x) {
  const t = clamp((x - edge0) / (edge1 - edge0), 0, 1);
  return t * t * (3 - 2 * t);
}
function hash2(x, y) {
  const h = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
  return h - Math.floor(h);
}
function noise2(x, y) {
  const xi = Math.floor(x), yi = Math.floor(y);
  const xf = x - xi, yf = y - yi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const a = hash2(xi, yi), b = hash2(xi + 1, yi), c = hash2(xi, yi + 1), d = hash2(xi + 1, yi + 1);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
function fbm(x, y, octaves = 4) {
  let t = 0, amp = 1, freq = 1, sum = 0;
  for (let i = 0; i < octaves; i++) {
    t += noise2(x * freq, y * freq) * amp;
    sum += amp; amp *= 0.5; freq *= 2.02;
  }
  return t / sum;
}
function terrainHeight(x, z) {
  const n = fbm(x * 0.0028 + 31.7, z * 0.0028 + 11.3, 4);
  const hills = (n - 0.45) * 95;
  const flat = smoothstep(CONFIG.roadHalfWidth + 4, CONFIG.roadHalfWidth + 65, Math.abs(x));
  return hills * flat;
}

// ---------------------- توليد الخامات (Canvas) ----------------------
function makeGrassTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const ctx = c.getContext('2d');
  const img = ctx.createImageData(256, 256);
  for (let y = 0; y < 256; y++) {
    for (let x = 0; x < 256; x++) {
      const n = fbm(x * 0.05, y * 0.05, 4);
      const n2 = noise2(x * 0.35, y * 0.35);
      const g = 74 + n * 62 + n2 * 18;
      const i = (y * 256 + x) * 4;
      img.data[i] = 46 + n * 34 + n2 * 12;
      img.data[i + 1] = g;
      img.data[i + 2] = 28 + n * 20;
      img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}

function makeRoadTexture() {
  const W = 512, H = 512;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const ctx = c.getContext('2d');
  // أسفلت مع ضجيج
  const img = ctx.createImageData(W, H);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const n = noise2(x * 0.12, y * 0.12) * 26 + noise2(x * 0.5, y * 0.5) * 14;
      const i = (y * W + x) * 4;
      const v = 52 + n;
      img.data[i] = v; img.data[i + 1] = v + 2; img.data[i + 2] = v + 5; img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);

  // تآكل الإطارات (مسحوق داكن في المسارات)
  for (const lane of [0.25, 0.75]) {
    const g = ctx.createLinearGradient(0, 0, W, 0);
    const cx = lane * W;
    g.addColorStop(0, 'rgba(0,0,0,0)');
    g.addColorStop(0.5, 'rgba(20,20,22,0.20)');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.fillRect(cx - W * 0.16, 0, W * 0.32, H);
  }

  // خطوط الحافة
  ctx.fillStyle = 'rgba(232,232,225,0.9)';
  ctx.fillRect(W * 0.045, 0, 7, H);
  ctx.fillRect(W * 0.955 - 7, 0, 7, H);

  // الخط المتقطع الأوسط (شريحة 20م: قطعة 3م + فراغ)
  ctx.fillStyle = 'rgba(240,240,232,0.92)';
  const dashH = H * 0.15;
  ctx.fillRect(W / 2 - 5, 0, 10, dashH);
  ctx.fillRect(W / 2 - 5, H * 0.5, 10, dashH);

  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}

function makeWindowTexture(baseColor) {
  const S = 128;
  const c = document.createElement('canvas'); c.width = c.height = S;
  const ctx = c.getContext('2d');
  ctx.fillStyle = baseColor; ctx.fillRect(0, 0, S, S);
  // حبيبات الجدار
  for (let i = 0; i < 500; i++) {
    ctx.fillStyle = `rgba(0,0,0,${Math.random() * 0.06})`;
    ctx.fillRect(Math.random() * S, Math.random() * S, 2, 2);
  }
  // نوافذ
  const cols = 6, rows = 8, cw = S / cols, ch = S / rows;
  for (let r = 0; r < rows; r++) {
    for (let col = 0; col < cols; col++) {
      const lit = Math.random() < 0.22;
      ctx.fillStyle = lit ? '#ffe9b8' : (Math.random() < 0.5 ? '#2b3a4d' : '#22303f');
      ctx.fillRect(col * cw + cw * 0.22, r * ch + ch * 0.2, cw * 0.56, ch * 0.5);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeCloudTexture() {
  const S = 256;
  const c = document.createElement('canvas'); c.width = c.height = S;
  const ctx = c.getContext('2d');
  for (let i = 0; i < 26; i++) {
    const x = S / 2 + (Math.random() - 0.5) * S * 0.55;
    const y = S / 2 + (Math.random() - 0.5) * S * 0.35;
    const r = 22 + Math.random() * 48;
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, 'rgba(255,255,255,0.55)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, S, S);
  }
  return new THREE.CanvasTexture(c);
}

// ---------------------- المشهد والمحرك ----------------------
const canvas = document.getElementById('scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
const HORIZON = new THREE.Color(0xf2c792);
scene.fog = new THREE.Fog(HORIZON, CONFIG.fogNear, CONFIG.fogFar);

const camera = new THREE.PerspectiveCamera(62, window.innerWidth / window.innerHeight, 0.3, 5000);
camera.position.set(0, 5, -12);

// ---------------------- السماء ----------------------
const skyGeo = new THREE.SphereGeometry(4200, 32, 18);
const skyMat = new THREE.ShaderMaterial({
  side: THREE.BackSide,
  depthWrite: false,
  fog: false,
  uniforms: {
    topColor: { value: new THREE.Color(0x2a63b8) },
    midColor: { value: new THREE.Color(0x87b3e8) },
    bottomColor: { value: HORIZON.clone() },
    sunDir: { value: new THREE.Vector3(0.55, 0.30, -0.72).normalize() },
    sunColor: { value: new THREE.Color(0xffe6b8) },
  },
  vertexShader: /* glsl */`
    varying vec3 vDir;
    void main() {
      vDir = normalize(position);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }`,
  fragmentShader: /* glsl */`
    uniform vec3 topColor, midColor, bottomColor, sunDir, sunColor;
    varying vec3 vDir;
    void main() {
      float h = clamp(vDir.y, -0.08, 1.0);
      vec3 col = mix(bottomColor, midColor, smoothstep(0.0, 0.22, h));
      col = mix(col, topColor, smoothstep(0.18, 0.85, h));
      float sun = max(dot(normalize(vDir), normalize(sunDir)), 0.0);
      col += sunColor * pow(sun, 260.0) * 3.0;
      col += sunColor * pow(sun, 9.0) * 0.22;
      gl_FragColor = vec4(col, 1.0);
    }`,
});
skyMat.toneMapped = false;
const sky = new THREE.Mesh(skyGeo, skyMat);
sky.frustumCulled = false;
scene.add(sky);

// ---------------------- الإضاءة ----------------------
const sunDir = new THREE.Vector3(0.55, 0.30, -0.72).normalize();
const sun = new THREE.DirectionalLight(0xffd9a8, 3.1);
sun.position.copy(sunDir).multiplyScalar(300);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.near = 1;
sun.shadow.camera.far = 800;
const SH = 150;
sun.shadow.camera.left = -SH; sun.shadow.camera.right = SH;
sun.shadow.camera.top = SH; sun.shadow.camera.bottom = -SH;
sun.shadow.bias = -0.00045;
scene.add(sun, sun.target);

const hemi = new THREE.HemisphereLight(0x9dc4f5, 0x51703c, 0.85);
scene.add(hemi);

// ---------------------- الأرضية ----------------------
const grassTex = makeGrassTexture();
grassTex.repeat.set(220, 220);
const terrainGeo = new THREE.PlaneGeometry(CONFIG.terrainSize, CONFIG.terrainSize, 220, 220);
terrainGeo.rotateX(-Math.PI / 2);
{
  const pos = terrainGeo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    pos.setY(i, terrainHeight(pos.getX(i), pos.getZ(i)));
  }
  terrainGeo.computeVertexNormals();
}
const terrain = new THREE.Mesh(terrainGeo, new THREE.MeshStandardMaterial({
  map: grassTex, color: 0x9db472, roughness: 1, metalness: 0,
}));
terrain.receiveShadow = true;
scene.add(terrain);

// ---------------------- الطريق ----------------------
const roadTex = makeRoadTexture();
roadTex.repeat.set(1, 240);
const road = new THREE.Mesh(
  new THREE.PlaneGeometry(CONFIG.roadHalfWidth * 2, CONFIG.terrainSize),
  new THREE.MeshStandardMaterial({ map: roadTex, roughness: 0.92, metalness: 0.02, color: 0xb8b8b8 })
);
road.rotation.x = -Math.PI / 2;
road.position.y = 0.02;
road.receiveShadow = true;
scene.add(road);

// حواجز جانبية
const railMat = new THREE.MeshStandardMaterial({ color: 0xb9c2cc, metalness: 0.75, roughness: 0.42 });
for (const side of [-1, 1]) {
  const rail = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.62, CONFIG.terrainSize), railMat);
  rail.position.set(side * (CONFIG.roadHalfWidth + 0.75), 0.62, 0);
  rail.castShadow = true; rail.receiveShadow = true;
  scene.add(rail);
}

// ---------------------- الأشجار (Instanced) ----------------------
const TREES = 520;
{
  const trunkGeo = new THREE.CylinderGeometry(0.22, 0.36, 3.4, 7);
  trunkGeo.translate(0, 1.7, 0);
  const leafGeo = new THREE.ConeGeometry(2.5, 6.2, 8);
  leafGeo.translate(0, 6.2, 0);
  const trunkMesh = new THREE.InstancedMesh(trunkGeo, new THREE.MeshStandardMaterial({ color: 0x6b4a2f, roughness: 0.9 }), TREES);
  const leafMesh = new THREE.InstancedMesh(leafGeo, new THREE.MeshStandardMaterial({ color: 0x2f6b2c, roughness: 0.85 }), TREES);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const col = new THREE.Color();
  for (let i = 0; i < TREES; i++) {
    const side = Math.random() < 0.5 ? -1 : 1;
    const x = side * (CONFIG.roadHalfWidth + 12 + Math.random() * 320);
    const z = (Math.random() - 0.5) * CONFIG.terrainSize * 0.98;
    p.set(x, terrainHeight(x, z), z);
    q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.random() * Math.PI * 2);
    const sc = 0.75 + Math.random() * 1.15;
    s.set(sc, sc * (0.85 + Math.random() * 0.5), sc);
    m.compose(p, q, s);
    trunkMesh.setMatrixAt(i, m);
    leafMesh.setMatrixAt(i, m);
    col.setHSL(0.28 + Math.random() * 0.08, 0.5, 0.24 + Math.random() * 0.14);
    leafMesh.setColorAt(i, col);
    col.setHSL(0.09, 0.4, 0.22 + Math.random() * 0.1);
    trunkMesh.setColorAt(i, col);
  }
  trunkMesh.castShadow = leafMesh.castShadow = true;
  trunkMesh.receiveShadow = leafMesh.receiveShadow = true;
  scene.add(trunkMesh, leafMesh);
}

// ---------------------- المباني ----------------------
{
  const palette = ['#c9b8a3', '#b3a28d', '#8d9199', '#a9b6bf', '#c2a78e'];
  const bGeo = new THREE.BoxGeometry(1, 1, 1);
  for (let i = 0; i < 46; i++) {
    const side = Math.random() < 0.5 ? -1 : 1;
    const x = side * (55 + Math.random() * 180);
    const z = (Math.random() - 0.5) * CONFIG.terrainSize * 0.92;
    const w = 10 + Math.random() * 18;
    const h = 9 + Math.random() * 26;
    const d = 10 + Math.random() * 18;
    const tex = makeWindowTexture(palette[i % palette.length]);
    tex.repeat.set(Math.max(1, Math.round(w / 9)), Math.max(1, Math.round(h / 9)));
    const mat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.85, metalness: 0.05 });
    const b = new THREE.Mesh(bGeo, mat);
    b.scale.set(w, h, d);
    b.position.set(x, terrainHeight(x, z) + h / 2, z);
    b.rotation.y = Math.random() * Math.PI;
    b.castShadow = true; b.receiveShadow = true;
    scene.add(b);
  }
}

// ---------------------- أعمدة الإنارة ----------------------
{
  const poleGeo = new THREE.CylinderGeometry(0.11, 0.14, 7.2, 6);
  poleGeo.translate(0, 3.6, 0);
  const armGeo = new THREE.BoxGeometry(1.9, 0.14, 0.14);
  armGeo.translate(0.95, 7.1, 0);
  const lampGeo = new THREE.BoxGeometry(0.85, 0.18, 0.4);
  lampGeo.translate(1.85, 7.0, 0);
  const poleMat = new THREE.MeshStandardMaterial({ color: 0x5a636e, metalness: 0.7, roughness: 0.45 });
  const lampMat = new THREE.MeshStandardMaterial({ color: 0xfff2c8, emissive: 0xffdf9e, emissiveIntensity: 0.9 });
  const count = 100;
  const poles = new THREE.InstancedMesh(poleGeo, poleMat, count);
  const arms = new THREE.InstancedMesh(armGeo, poleMat, count);
  const lamps = new THREE.InstancedMesh(lampGeo, lampMat, count);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1), p = new THREE.Vector3();
  let idx = 0;
  for (let side = -1; side <= 1; side += 2) {
    for (let i = 0; i < count / 2; i++) {
      const z = -CONFIG.terrainSize / 2 + i * (CONFIG.terrainSize / (count / 2));
      const x = side * (CONFIG.roadHalfWidth + 1.6);
      p.set(x, 0, z);
      // الذراع يشير نحو مركز الطريق دائمًا
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), side > 0 ? Math.PI : 0);
      m.compose(p, q, one);
      poles.setMatrixAt(idx, m); arms.setMatrixAt(idx, m); lamps.setMatrixAt(idx, m);
      idx++;
    }
  }
  poles.castShadow = true;
  scene.add(poles, arms, lamps);
}

// ---------------------- الغيوم ----------------------
const clouds = [];
{
  const cTex = makeCloudTexture();
  const cMat = new THREE.MeshBasicMaterial({
    map: cTex, transparent: true, depthWrite: false, opacity: 0.85, fog: false, side: THREE.DoubleSide,
  });
  for (let i = 0; i < 26; i++) {
    const g = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), cMat);
    const sc = 180 + Math.random() * 320;
    g.scale.set(sc, sc * 0.55, 1);
    g.rotation.x = -Math.PI / 2;
    g.position.set((Math.random() - 0.5) * 3600, 320 + Math.random() * 260, (Math.random() - 0.5) * 3600);
    scene.add(g);
    clouds.push(g);
  }
}

// ---------------------- بناء السيارة ----------------------
function buildCar({ color = 0xd83a2e, detailed = true } = {}) {
  const car = new THREE.Group();
  const paint = new THREE.MeshStandardMaterial({ color, metalness: 0.72, roughness: 0.32 });
  const glass = new THREE.MeshStandardMaterial({ color: 0x101820, metalness: 0.95, roughness: 0.08 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x1a1d22, metalness: 0.4, roughness: 0.6 });

  const chassis = new THREE.Group();
  // الهيكل السفلي
  const body = new THREE.Mesh(new THREE.BoxGeometry(2.05, 0.62, 4.5), paint);
  body.position.y = 0.62;
  // الكابوت الأمامي (منخفض)
  const hood = new THREE.Mesh(new THREE.BoxGeometry(1.95, 0.34, 1.45), paint);
  hood.position.set(0, 0.82, 1.45);
  // الصندوق الخلفي
  const trunk = new THREE.Mesh(new THREE.BoxGeometry(1.95, 0.36, 1.1), paint);
  trunk.position.set(0, 0.88, -1.7);
  // المقصورة الزجاجية
  const cabin = new THREE.Mesh(new THREE.BoxGeometry(1.74, 0.56, 2.05), glass);
  cabin.position.set(0, 1.22, -0.18);
  // السقف
  const roof = new THREE.Mesh(new THREE.BoxGeometry(1.68, 0.10, 1.75), paint);
  roof.position.set(0, 1.53, -0.25);
  // الشبك الأمامي + المصدات
  const grille = new THREE.Mesh(new THREE.BoxGeometry(1.85, 0.3, 0.16), dark);
  grille.position.set(0, 0.58, 2.28);
  const bumperF = new THREE.Mesh(new THREE.BoxGeometry(2.12, 0.26, 0.3), dark);
  bumperF.position.set(0, 0.42, 2.32);
  const bumperR = new THREE.Mesh(new THREE.BoxGeometry(2.12, 0.26, 0.3), dark);
  bumperR.position.set(0, 0.42, -2.32);
  // عوادم
  const pipe = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.3, 8), dark);
  pipe.rotation.x = Math.PI / 2;
  pipe.position.set(0.55, 0.36, -2.42);

  chassis.add(body, hood, trunk, cabin, roof, grille, bumperF, bumperR, pipe);

  // الأضواء
  const headMat = new THREE.MeshStandardMaterial({ color: 0xfff8e0, emissive: 0xfff3cf, emissiveIntensity: 1.6 });
  const tailMat = new THREE.MeshStandardMaterial({ color: 0xff2a1c, emissive: 0xff2a1c, emissiveIntensity: 1.4 });
  for (const sx of [-1, 1]) {
    const head = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.17, 0.1), headMat);
    head.position.set(sx * 0.68, 0.72, 2.31);
    const tail = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.17, 0.1), tailMat);
    tail.position.set(sx * 0.68, 0.72, -2.31);
    chassis.add(head, tail);
    if (detailed) {
      const mirror = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.12, 0.16), paint);
      mirror.position.set(sx * 1.18, 1.12, 0.62);
      chassis.add(mirror);
    }
  }

  chassis.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  car.add(chassis);

  // العجلات
  const tireGeo = new THREE.CylinderGeometry(0.43, 0.43, 0.34, 22);
  tireGeo.rotateZ(Math.PI / 2); // محور الدوران على X
  const rimGeo = new THREE.CylinderGeometry(0.27, 0.27, 0.36, 12);
  rimGeo.rotateZ(Math.PI / 2);
  const tireMat = new THREE.MeshStandardMaterial({ color: 0x14161a, roughness: 0.92, metalness: 0.05 });
  const rimMat = new THREE.MeshStandardMaterial({ color: 0xc3c9d1, metalness: 0.95, roughness: 0.25 });
  const wheels = [], steerGroups = [];
  const wheelPos = [
    [-0.98, 0.43, 1.42, true], [0.98, 0.43, 1.42, true],
    [-0.98, 0.43, -1.48, false], [0.98, 0.43, -1.48, false],
  ];
  for (const [x, y, z, isFront] of wheelPos) {
    const steer = new THREE.Group();
    steer.position.set(x, y, z);
    const spin = new THREE.Group();
    const tire = new THREE.Mesh(tireGeo, tireMat);
    const rim = new THREE.Mesh(rimGeo, rimMat);
    tire.castShadow = true;
    spin.add(tire, rim);
    steer.add(spin);
    car.add(steer);
    wheels.push(spin);
    if (isFront) steerGroups.push(steer);
  }

  return { group: car, chassis, wheels, steerGroups };
}

// ---------------------- سيارة اللاعب ----------------------
// ---------------------- سيارة اللاعب: BMW M4 G82 ----------------------
// نموذج مفصّل: شبكة كلية عمودية، كوبيه سريعة، سقف أسود، إطارات 10 أضلاع، مكابح ذهبية
function buildM4() {
  const car = new THREE.Group();
  const chassis = new THREE.Group();
  car.add(chassis);

  // دهان معدني مع طبقة Clearcoat لامعة (لون Sao Paulo Yellow كما في الصورة)
  const paint = new THREE.MeshPhysicalMaterial({
    color: 0xd6de1c, metalness: 0.5, roughness: 0.32,
    clearcoat: 1, clearcoatRoughness: 0.06,
  });
  const black = new THREE.MeshStandardMaterial({ color: 0x121417, metalness: 0.55, roughness: 0.42 });
  const darkChrome = new THREE.MeshStandardMaterial({ color: 0x1a1c20, metalness: 0.9, roughness: 0.3 });
  const glass = new THREE.MeshStandardMaterial({ color: 0x0a0e14, metalness: 0.9, roughness: 0.07 });
  const headMat = new THREE.MeshStandardMaterial({ color: 0x12242f, emissive: 0xa8d4ff, emissiveIntensity: 2.4 });
  const drlMat = new THREE.MeshStandardMaterial({ color: 0xdff0ff, emissive: 0xcfe8ff, emissiveIntensity: 2.8 });
  const tailMat = new THREE.MeshStandardMaterial({ color: 0x3a0605, emissive: 0xff2020, emissiveIntensity: 1.9 });

  // --- الهيكل: قطعة جانبية منحوتة (صيغة كوبيه: كبوت طويل، سقف مائل، صندوق قصير)
  const S = new THREE.Shape();
  S.moveTo(0.12, 0.34);
  S.lineTo(0.08, 0.80);   // الواجهة الخلفية
  S.lineTo(0.32, 1.00);   // شفة الصندوق (Ducktail)
  S.lineTo(1.25, 1.08);   // غطاء الصندوق
  S.lineTo(2.35, 1.36);   // قمة الزجاج الخلفي
  S.lineTo(3.05, 1.40);   // السقف
  S.lineTo(3.62, 1.06);   // قاعدة الزجاج الأمامي
  S.lineTo(4.32, 0.96);   // الكبوت
  S.lineTo(4.68, 0.80);   // حافة الكبوت
  S.lineTo(4.78, 0.52);   // الواجهة الأمامية
  S.lineTo(4.70, 0.28);   // السبويلر
  S.lineTo(4.50, 0.20);
  S.lineTo(0.30, 0.20);
  S.closePath();
  const bodyGeo = new THREE.ExtrudeGeometry(S, {
    depth: 1.76, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.05, bevelSegments: 4,
  });
  bodyGeo.rotateY(-Math.PI / 2);      // shape.x → +Z (الطول)، العمق → ±X (العرض)
  bodyGeo.translate(0.88, 0, -2.4);   // توسيط السيارة حول المركز
  const body = new THREE.Mesh(bodyGeo, paint);
  chassis.add(body);

  const P = (w, h, d, mat, x, y, z, rx = 0, ry = 0, rz = 0) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z); m.rotation.set(rx, ry, rz);
    chassis.add(m); return m;
  };

  // --- الزجاج والسطح
  P(1.52, 0.035, 0.70, glass, 0, 1.225, 0.95, 0.515);       // الزجاج الأمامي
  P(1.46, 0.035, 1.22, glass, 0, 1.225, -0.65, -0.235);     // الزجاج الخلفي
  P(0.035, 0.30, 1.12, glass, 0.925, 1.19, 0.26);           // زجاج جانبي أيمن
  P(0.035, 0.30, 1.12, glass, -0.925, 1.19, 0.26);          // زجاج جانبي أيسر
  P(1.56, 0.05, 0.98, black, 0, 1.415, 0.32);               // سقف كربوني أسود

  // --- الشبكة الأمامية العمودية الكبيرة (التوقيع المميز لـ M4)
  for (const sx of [-1, 1]) {
    P(0.34, 0.66, 0.11, darkChrome, sx * 0.19, 0.63, 2.36, -0.06); // إطار الكلية
    for (let i = 0; i < 5; i++) {                                   // القضبان العمودية
      P(0.030, 0.58, 0.055, black, sx * 0.19 + (i - 2) * 0.062, 0.63, 2.415, -0.06);
    }
  }
  // --- فتحات الهواء السفلية + السبويلر الأمامي
  P(0.46, 0.26, 0.12, black, 0.62, 0.42, 2.33);
  P(0.46, 0.26, 0.12, black, -0.62, 0.42, 2.33);
  P(1.72, 0.05, 0.30, black, 0, 0.215, 2.28);

  // --- المصابيح: هالو أزرق (Laser) + شريط DRL
  for (const sx of [-1, 1]) {
    P(0.52, 0.12, 0.11, headMat, sx * 0.60, 0.86, 2.30, 0, sx * -0.10);
    P(0.44, 0.030, 0.115, drlMat, sx * 0.60, 0.925, 2.315, 0, sx * -0.10);
  }

  // --- المصابيح الخلفية الحمراء (شكل L)
  for (const sx of [-1, 1]) {
    P(0.50, 0.10, 0.09, tailMat, sx * 0.60, 0.88, -2.27);
    P(0.10, 0.22, 0.09, tailMat, sx * 0.80, 0.78, -2.27);
  }

  // --- مرايا جانبية، فتحات جانبية، جوانب، ناشر خلفي، عوادم رباعية
  for (const sx of [-1, 1]) {
    P(0.17, 0.045, 0.06, black, sx * 1.00, 1.11, 0.70);       // ذراع المرآة
    P(0.20, 0.09, 0.13, black, sx * 1.10, 1.115, 0.68);       // غطاء المرآة أسود
    P(0.035, 0.15, 0.30, darkChrome, sx * 0.945, 0.80, 0.62); // فتحة جانبية (خلف العجلة)
    P(0.10, 0.10, 1.90, black, sx * 0.90, 0.245, -0.05);      // جوانب سفلية
  }
  P(1.30, 0.20, 0.28, black, 0, 0.30, -2.26);                 // الناشر الخلفي
  for (const fx of [-0.3, 0, 0.3]) P(0.05, 0.12, 0.24, black, fx, 0.22, -2.30);
  for (const sx of [-1, 1]) for (const ex of [0.40, 0.56]) {  // عوادم رباعية
    const pipe = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.16, 10), darkChrome);
    pipe.rotation.x = Math.PI / 2;
    pipe.position.set(sx * ex, 0.36, -2.34);
    chassis.add(pipe);
  }
  P(1.60, 0.035, 0.26, paint, 0, 1.115, -1.22, -0.12);        // شفة Ducktail

  chassis.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });

  // --- العجلات: إطار + جنط 10 أضلاع + قرص مكبح + مكبس ذهبي
  const tireGeo = new THREE.CylinderGeometry(0.37, 0.37, 0.30, 28);
  tireGeo.rotateZ(Math.PI / 2);
  const rimRingGeo = new THREE.CylinderGeometry(0.315, 0.315, 0.26, 28, 1, true);
  rimRingGeo.rotateZ(Math.PI / 2);
  const hubGeo = new THREE.CylinderGeometry(0.105, 0.105, 0.27, 16);
  hubGeo.rotateZ(Math.PI / 2);
  const spokeGeo = new THREE.BoxGeometry(0.05, 0.30, 0.045);
  const discGeo = new THREE.CylinderGeometry(0.245, 0.245, 0.03, 24);
  discGeo.rotateZ(Math.PI / 2);
  const caliperGeo = new THREE.BoxGeometry(0.06, 0.16, 0.10);
  const tireMat = new THREE.MeshStandardMaterial({ color: 0x111318, roughness: 0.92, metalness: 0.05 });
  const rimMat = new THREE.MeshStandardMaterial({ color: 0x2b2f36, metalness: 0.95, roughness: 0.32 });
  const discMat = new THREE.MeshStandardMaterial({ color: 0x8a8f99, metalness: 0.9, roughness: 0.45 });
  const caliperMat = new THREE.MeshStandardMaterial({ color: 0xc9a227, metalness: 0.7, roughness: 0.35 });

  const wheels = [], steerGroups = [];
  const wheelPos = [
    [-0.86, 0.37, 1.42, true], [0.86, 0.37, 1.42, true],
    [-0.86, 0.37, -1.42, false], [0.86, 0.37, -1.42, false],
  ];
  for (const [x, y, z, isFront] of wheelPos) {
    const steer = new THREE.Group();
    steer.position.set(x, y, z);
    const spin = new THREE.Group();
    spin.add(new THREE.Mesh(tireGeo, tireMat), new THREE.Mesh(rimRingGeo, rimMat), new THREE.Mesh(hubGeo, rimMat));
    for (let i = 0; i < 10; i++) {
      const th = (i / 10) * Math.PI * 2;
      const spoke = new THREE.Mesh(spokeGeo, rimMat);
      spoke.rotation.x = th;
      spoke.position.set(0, Math.cos(th) * 0.185, Math.sin(th) * 0.185);
      spin.add(spoke);
    }
    const disc = new THREE.Mesh(discGeo, discMat);
    disc.position.x = x > 0 ? -0.055 : 0.055;
    spin.add(disc);
    const caliper = new THREE.Mesh(caliperGeo, caliperMat);  // المكبس ثابت لا يدور
    caliper.position.set(x > 0 ? -0.055 : 0.055, 0.17, -0.12);
    steer.add(spin, caliper);
    spin.traverse(o => { if (o.isMesh) o.castShadow = true; });
    caliper.castShadow = true;
    car.add(steer);
    wheels.push(spin);
    if (isFront) steerGroups.push(steer);
  }

  return { group: car, chassis, wheels, steerGroups };
}

const playerCar = buildM4();
scene.add(playerCar.group);

const carState = {
  // حركة المرور على يمين الطريق (كما في العراق): المسار الأيمن عند القيادة باتجاه +Z هو x = -
  pos: new THREE.Vector3(-CONFIG.laneOffset, 0, 0),
  yaw: 0,
  speed: 0,
  steerAngle: 0,
  roll: 0,
  pitch: 0,
  wheelSpin: 0,
  distance: 0,
  onRoad: true,
};

// ---------------------- سيارات المرور ----------------------
const TRAFFIC_N = 14;
const trafficColors = [0xd8d8d8, 0x2c3e50, 0x2980b9, 0x8e44ad, 0xe67e22, 0x16a085, 0x7f8c8d, 0xc0392b];
const traffic = [];
for (let i = 0; i < TRAFFIC_N; i++) {
  const dir = i % 2 === 0 ? 1 : -1;
  const model = buildCar({ color: trafficColors[i % trafficColors.length], detailed: false });
  const t = {
    model,
    dir,
    speed: 14 + Math.random() * 16, // م/ث
    z: (Math.random() - 0.5) * 1600,
  };
  model.group.position.set(dir > 0 ? -CONFIG.laneOffset : CONFIG.laneOffset, 0, t.z);
  model.group.rotation.y = dir > 0 ? 0 : Math.PI;
  scene.add(model.group);
  traffic.push(t);
}

// ---------------------- الإدخال ----------------------
const keys = {};
window.addEventListener('keydown', e => {
  keys[e.code] = true;
  if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(e.code)) e.preventDefault();
  if (e.code === 'KeyC') toggleCamera();
  if (e.code === 'KeyM') toggleMute();
  if (e.code === 'KeyR') resetCar();
});
window.addEventListener('keyup', e => { keys[e.code] = false; });

// أزرار اللمس
const touch = { left: false, right: false, gas: false, brake: false };
function bindTouch(id, prop) {
  const el = document.getElementById(id);
  const on = e => { e.preventDefault(); touch[prop] = true; };
  const off = e => { e.preventDefault(); touch[prop] = false; };
  el.addEventListener('touchstart', on, { passive: false });
  el.addEventListener('touchend', off, { passive: false });
  el.addEventListener('touchcancel', off, { passive: false });
  el.addEventListener('mousedown', on);
  el.addEventListener('mouseup', off);
}
bindTouch('tLeft', 'left'); bindTouch('tRight', 'right');
bindTouch('tGas', 'gas'); bindTouch('tBrake', 'brake');

// ---------------------- الصوت (WebAudio) ----------------------
let audioCtx = null, engineOsc, engineSub, engineGain, windGain, masterGain;
let muted = false;
function initAudio() {
  if (audioCtx) return;
  try {
    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    masterGain = audioCtx.createGain();
    masterGain.gain.value = 0.55;
    masterGain.connect(audioCtx.destination);

    engineOsc = audioCtx.createOscillator(); engineOsc.type = 'sawtooth'; engineOsc.frequency.value = 55;
    engineSub = audioCtx.createOscillator(); engineSub.type = 'square'; engineSub.frequency.value = 27;
    const filter = audioCtx.createBiquadFilter(); filter.type = 'lowpass'; filter.frequency.value = 320;
    engineGain = audioCtx.createGain(); engineGain.gain.value = 0.11;
    engineOsc.connect(filter); engineSub.connect(filter);
    filter.connect(engineGain); engineGain.connect(masterGain);

    const len = audioCtx.sampleRate * 2;
    const buf = audioCtx.createBuffer(1, len, audioCtx.sampleRate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < len; i++) data[i] = Math.random() * 2 - 1;
    const noise = audioCtx.createBufferSource(); noise.buffer = buf; noise.loop = true;
    const hp = audioCtx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 480;
    windGain = audioCtx.createGain(); windGain.gain.value = 0;
    noise.connect(hp); hp.connect(windGain); windGain.connect(masterGain);

    engineOsc.start(); engineSub.start(); noise.start();
  } catch (err) { console.warn('Audio unavailable:', err); }
}
function updateAudio(speedRatio, throttle) {
  if (!audioCtx) return;
  const t = audioCtx.currentTime;
  engineOsc.frequency.setTargetAtTime(52 + speedRatio * 235 + throttle * 18, t, 0.09);
  engineSub.frequency.setTargetAtTime(26 + speedRatio * 118, t, 0.09);
  engineGain.gain.setTargetAtTime(muted ? 0 : 0.085 + Math.abs(throttle) * 0.05 + speedRatio * 0.03, t, 0.12);
  windGain.gain.setTargetAtTime(muted ? 0 : speedRatio * speedRatio * 0.30, t, 0.18);
}
function toggleMute() {
  muted = !muted;
  document.getElementById('muteBtn').textContent = muted ? '🔇' : '🔊';
  if (masterGain && audioCtx) masterGain.gain.setTargetAtTime(muted ? 0 : 0.55, audioCtx.currentTime, 0.08);
}

// ---------------------- الكاميرا ----------------------
let camMode = 0; // 0 مطاردة، 1 مقصورة، 2 جانبية سينمائية
const camNames = ['🎥 كاميرا المطاردة', '🪟 كاميرا المقصورة', '🎬 كاميرا سينمائية'];
const camLabel = document.getElementById('camLabel');
let camLabelTimer = null;
function toggleCamera() {
  camMode = (camMode + 1) % 3;
  camLabel.textContent = camNames[camMode];
  camLabel.classList.add('show');
  clearTimeout(camLabelTimer);
  camLabelTimer = setTimeout(() => camLabel.classList.remove('show'), 1800);
}

const camPos = new THREE.Vector3(0, 5, -12);
const camLook = new THREE.Vector3();
function updateCamera(dt) {
  const { pos, yaw, speed } = carState;
  const forward = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
  const right = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));

  let desired, look;
  if (camMode === 0) {
    // مطاردة خلفية ناعمة
    desired = pos.clone()
      .addScaledVector(forward, -8.8 - Math.abs(speed) * 0.05)
      .add(new THREE.Vector3(0, 3.4, 0));
    look = pos.clone().addScaledVector(forward, 10).add(new THREE.Vector3(0, 1.3, 0));
    const k = 1 - Math.exp(-dt * 4.2);
    camPos.lerp(desired, k);
  } else if (camMode === 1) {
    // داخل المقصورة
    desired = pos.clone()
      .addScaledVector(forward, 0.35)
      .addScaledVector(right, -0.42)
      .add(new THREE.Vector3(0, 1.32, 0));
    look = pos.clone().addScaledVector(forward, 24).add(new THREE.Vector3(0, 1.1, 0));
    camPos.copy(desired);
  } else {
    // سينمائية جانبية
    desired = pos.clone()
      .addScaledVector(right, 7.5)
      .addScaledVector(forward, -4)
      .add(new THREE.Vector3(0, 2.2, 0));
    look = pos.clone().add(new THREE.Vector3(0, 1.1, 0));
    const k = 1 - Math.exp(-dt * 3);
    camPos.lerp(desired, k);
  }

  // اهتزاز خفيف مع السرعة
  const shake = Math.min(Math.abs(speed) / CONFIG.maxSpeed, 1) * 0.035;
  camPos.x += (Math.random() - 0.5) * shake;
  camPos.y += (Math.random() - 0.5) * shake;

  camera.position.copy(camPos);
  camLook.lerp(look, 1 - Math.exp(-dt * 6));
  camera.lookAt(camLook);

  // FOV مع إحساس السرعة
  const targetFov = 62 + clamp(Math.abs(speed) / CONFIG.maxSpeed, 0, 1) * 16;
  camera.fov = lerp(camera.fov, targetFov, 1 - Math.exp(-dt * 2.5));
  camera.updateProjectionMatrix();
}

// ---------------------- الفيزياء ----------------------
function resetCar() {
  carState.pos.set(-CONFIG.laneOffset, 0, carState.pos.z);
  carState.yaw = 0;
  carState.speed = 0;
  carState.steerAngle = 0;
}

function updatePhysics(dt) {
  const throttle = (keys['KeyW'] || keys['ArrowUp'] || touch.gas) ? 1
    : (keys['KeyS'] || keys['ArrowDown'] || touch.brake) ? -1 : 0;
  const steerIn = ((keys['KeyA'] || keys['ArrowLeft'] || touch.left) ? 1 : 0)
    - ((keys['KeyD'] || keys['ArrowRight'] || touch.right) ? 1 : 0);
  const handbrake = !!keys['Space'];

  const s = carState;
  const speedAbs = Math.abs(s.speed);
  const onRoad = Math.abs(s.pos.x) < CONFIG.roadHalfWidth + 0.4;
  s.onRoad = onRoad;

  // القوة المحركة
  let accel = 0;
  if (throttle > 0) {
    accel = CONFIG.enginePower * (1 - clamp(s.speed / CONFIG.maxSpeed, 0, 1));
  } else if (throttle < 0) {
    accel = s.speed > 0.4 ? -CONFIG.brakePower : -CONFIG.reversePower;
  }
  if (!onRoad) {
    accel *= 0.45;
  }
  // المقاومة
  const drag = 0.0006 * s.speed * speedAbs + (onRoad ? 0.22 : 1.9) * Math.sign(s.speed || 1);
  if (Math.abs(s.speed) < 0.05 && throttle === 0) {
    s.speed = 0;
  } else {
    s.speed += (accel - drag * (throttle !== 0 || Math.abs(s.speed) > 0.05 ? 1 : 0)) * dt;
    if (throttle > 0 && s.speed < 0) s.speed += CONFIG.brakePower * dt; // كبح قبل التراجع
  }
  if (handbrake) {
    s.speed *= (1 - dt * 1.35);
    if (Math.abs(s.speed) < 0.3) s.speed = 0;
  }
  s.speed = clamp(s.speed, -CONFIG.reversePower * 1.2, CONFIG.maxSpeed * 1.02);

  // التوجيه (نموذج الدراجة)
  const steerMax = 0.62 / (1 + speedAbs * 0.028);
  const steerTarget = steerIn * steerMax * (handbrake ? 1.55 : 1);
  s.steerAngle = lerp(s.steerAngle, steerTarget, 1 - Math.exp(-dt * 8));

  const grip = handbrake ? 1.7 : 1;
  const yawRate = (s.speed / CONFIG.wheelBase) * Math.tan(s.steerAngle) * grip;
  s.yaw += yawRate * dt;

  // الحركة
  s.pos.x += Math.sin(s.yaw) * s.speed * dt;
  s.pos.z += Math.cos(s.yaw) * s.speed * dt;

  // منع الخروج عن العالم
  const lim = CONFIG.terrainSize / 2 - 30;
  s.pos.x = clamp(s.pos.x, -lim, lim);
  s.pos.z = clamp(s.pos.z, -lim, lim);

  // ارتفاع فوق التضاريس مع نعومة
  const groundY = terrainHeight(s.pos.x, s.pos.z);
  s.pos.y = lerp(s.pos.y, groundY, 1 - Math.exp(-dt * 9));

  // ميلان الجسم
  // عند الانعطاف يميل الجسم إلى الخارج (الجهة المقابلة للانعطاف ترتفع)
  const rollTarget = s.steerAngle * clamp(speedAbs / 45, 0, 1) * 0.85;
  const pitchTarget = (-accel * 0.012) + (throttle < 0 && s.speed > 1 ? 0.028 : 0);
  s.roll = lerp(s.roll, rollTarget, 1 - Math.exp(-dt * 6));
  s.pitch = lerp(s.pitch, pitchTarget, 1 - Math.exp(-dt * 5));

  // تدوير العجلات
  s.wheelSpin += (s.speed / 0.37) * dt; // نصف قطر إطار M4 = 0.37م
  for (const w of playerCar.wheels) w.rotation.x = -s.wheelSpin;
  for (const g of playerCar.steerGroups) g.rotation.y = s.steerAngle;

  // تطبيق الحالة على النموذج
  playerCar.group.position.copy(s.pos);
  playerCar.group.rotation.y = s.yaw;
  playerCar.chassis.rotation.z = s.roll;
  playerCar.chassis.rotation.x = s.pitch;

  // المسافة المقطوعة
  s.distance += Math.abs(s.speed) * dt;

  // الصوت
  updateAudio(clamp(speedAbs / CONFIG.maxSpeed, 0, 1), throttle);

  return throttle;
}

// ---------------------- حركة المرور ----------------------
function updateTraffic(dt) {
  const p = carState.pos;
  for (const t of traffic) {
    t.model.group.position.z += t.dir * t.speed * dt;

    // إعادة التدوير عند البعد
    const rel = t.model.group.position.z - p.z;
    if (t.dir > 0 && rel > 620) {
      t.model.group.position.z = p.z - 420 - Math.random() * 160;
    } else if (t.dir < 0 && rel < -620) {
      t.model.group.position.z = p.z + 420 + Math.random() * 160;
    }

    // تدوير العجلات
    for (const w of t.model.wheels) w.rotation.x -= (t.speed / 0.43) * dt;

    // تصادم بسيط
    const dx = t.model.group.position.x - p.x;
    const dz = t.model.group.position.z - p.z;
    const distSq = dx * dx + dz * dz;
    if (distSq < 8.4) {
      const dist = Math.sqrt(distSq) || 0.01;
      const push = (2.9 - dist) * 0.9;
      p.x -= (dx / dist) * push;
      p.z -= (dz / dist) * push;
      carState.speed *= 0.55;
      t.speed *= 0.85;
    }
  }
}

// ---------------------- HUD ----------------------
const speedVal = document.getElementById('speedVal');
const needle = document.getElementById('needle');
const gearVal = document.getElementById('gearVal');
const distVal = document.getElementById('distVal');
const timeVal = document.getElementById('timeVal');
const roadVal = document.getElementById('roadVal');
const fpsEl = document.getElementById('fps');

let elapsed = 0, fpsTimer = 0, fpsCount = 0;
function updateHUD(dt) {
  const kmh = Math.abs(carState.speed) * 3.6;
  speedVal.textContent = Math.round(kmh);
  // المؤشر: من -130 إلى +130 درجة
  const ang = -130 + clamp(kmh / 220, 0, 1) * 260;
  needle.style.transform = `translate(-50%, -100%) rotate(${ang}deg)`;

  if (carState.speed < -0.3) gearVal.textContent = 'R';
  else if (carState.speed < 0.3) gearVal.textContent = 'N';
  else if (kmh < 45) gearVal.textContent = '1';
  else if (kmh < 85) gearVal.textContent = '2';
  else if (kmh < 130) gearVal.textContent = '3';
  else if (kmh < 180) gearVal.textContent = '4';
  else gearVal.textContent = '5';

  elapsed += dt;
  const mm = String(Math.floor(elapsed / 60)).padStart(2, '0');
  const ss = String(Math.floor(elapsed % 60)).padStart(2, '0');
  timeVal.textContent = `${mm}:${ss}`;
  distVal.textContent = `${(carState.distance / 1000).toFixed(2)} كم`;
  roadVal.textContent = carState.onRoad ? 'على الإسفلت' : 'خارج الطريق!';

  fpsCount++; fpsTimer += dt;
  if (fpsTimer >= 0.5) {
    fpsEl.textContent = `FPS: ${Math.round(fpsCount / fpsTimer)}`;
    fpsCount = 0; fpsTimer = 0;
  }
}

// ---------------------- الحلقة الرئيسية ----------------------
const clock = new THREE.Clock();
let started = false;

function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);

  if (started) {
    updatePhysics(dt);
    updateTraffic(dt);
    updateHUD(dt);
  }
  updateCamera(dt);

  // السماء والشمس تتبعان اللاعب
  sky.position.set(carState.pos.x, 0, carState.pos.z);
  sun.position.copy(carState.pos).addScaledVector(sunDir, 300);
  sun.target.position.copy(carState.pos);

  // الغيوم تتحرك ببطء
  for (const c of clouds) {
    c.position.x += dt * 3.2;
    if (c.position.x > 2200) c.position.x = -2200;
  }

  renderer.render(scene, camera);
}

// ---------------------- الإقلاع ----------------------
document.getElementById('startBtn').addEventListener('click', () => {
  document.getElementById('overlay').classList.add('hidden');
  initAudio();
  if (audioCtx && audioCtx.state === 'suspended') audioCtx.resume();
  started = true;
});
document.getElementById('muteBtn').addEventListener('click', toggleMute);

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

animate();
console.log('🏎️ Realistic Driving Simulator loaded');
