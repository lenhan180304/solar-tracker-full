import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { CONFIG } from '../config';
import type { Materials } from './materials';

/**
 * Model of the real prototype (photos 23/11/2026). Units: metres, +X East, +Y Up, +Z South.
 *
 *   rig (fixed)        2040 base frame on feet, 3 inner 2020 rails, motor plate, flange bearing,
 *                      MOTOR 1 (azimuth) offset beside the shaft with a GT2 20T pulley, belt to a 60T
 *                      pulley on the azimuth shaft (ratio 20:60 = 1:3, motor turns 3× the shaft angle)
 *   └─ azimuthGroup    rotation.y — hub, 2040 crossbar, two 2040 uprights (20 cm, hidden corner
 *      │               connectors at the foot, 2 die-cast brackets under each top arm), top arms,
 *      │               KP08 pillow blocks, MOTOR 2 + planetary gearbox + flexible coupling
 *      └─ elevationGroup  rotation.z — 8 mm shaft, shaft supports, PV panel 45 × 35 cm,
 *                         4 LDR modules on the 4 corners
 *
 * The elevation axis runs along the panel's 45 cm side, through the middle of the 35 cm side.
 * At azimuth θ and elevation φ the panel normal points to (cos θ·cos φ, sin φ, sin θ·cos φ).
 */
export interface TrackerRig {
  root: THREE.Group;
  azimuthGroup: THREE.Group;
  elevationGroup: THREE.Group;
  axes: THREE.Group;
  /** 20T pulley on motor 1 — spins 3× the azimuth angle */
  motorPulley: THREE.Group;
  /** Holder for the 3D-printed Ø8 shaft clamp (KT-08-2040). TrackerScene swaps in the real STL. */
  shaftClamp: THREE.Group;
  /** 2 limit-switch holders (CT1, CT2), each in the STL frame of pcb/gia_cong_tac_v3 (mm). TrackerScene swaps in the STLs. */
  switchHolders: THREE.Group[];
  pivotWorldY: number;
}

const mesh = (geo: THREE.BufferGeometry, mat: THREE.Material | THREE.Material[], shadow = true) => {
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = shadow;
  m.receiveShadow = true;
  return m;
};

/** Aluminium T-slot extrusion (2020 or 2040), length along Y, centred at origin. */
function extrusion(len: number, M: Materials, sx = 0.02, sz = 0.02): THREE.Group {
  const g = new THREE.Group();
  g.add(mesh(new RoundedBoxGeometry(sx, len, sz, 2, 0.0015), M.aluminiumBrushed));
  const slot = 0.006;
  const gx = new THREE.BoxGeometry(0.0008, len * 0.998, slot);
  const gz = new THREE.BoxGeometry(slot, len * 0.998, 0.0008);
  const slotsX = Math.round(sz / 0.02);
  const slotsZ = Math.round(sx / 0.02);
  for (const s of [-1, 1]) {
    for (let k = 0; k < slotsX; k++) {
      const a = mesh(gx, M.slot, false);
      a.position.set(s * (sx / 2 - 0.0002), 0, -sz / 2 + 0.01 + k * 0.02);
      g.add(a);
    }
    for (let k = 0; k < slotsZ; k++) {
      const b = mesh(gz, M.slot, false);
      b.position.set(-sx / 2 + 0.01 + k * 0.02, 0, s * (sz / 2 - 0.0002));
      g.add(b);
    }
  }
  return g;
}

/** Hidden (slot) corner connector: small zinc L sitting in a T-slot, legs along +X and +Y of its origin. */
function hiddenConnector(M: Materials): THREE.Group {
  const g = new THREE.Group();
  const a = mesh(new THREE.BoxGeometry(0.018, 0.005, 0.006), M.zinc, false);
  a.position.set(0.009, 0.0025, 0);
  const b = mesh(new THREE.BoxGeometry(0.005, 0.018, 0.006), M.zinc, false);
  b.position.set(0.0025, 0.009, 0);
  const grub = new THREE.CylinderGeometry(0.0015, 0.0015, 0.0055, 6);
  const s1 = mesh(grub, M.motorBody, false);
  s1.position.set(0.012, 0.0026, 0);
  const s2 = mesh(grub, M.motorBody, false);
  s2.rotation.z = Math.PI / 2;
  s2.position.set(0.0026, 0.012, 0);
  g.add(a, b, s1, s2);
  return g;
}

/** Die-cast corner bracket for 2020 profile, sitting in the +X/+Y quadrant of its origin. */
function cornerBracket(M: Materials): THREE.Group {
  const g = new THREE.Group();
  const a = mesh(new THREE.BoxGeometry(0.02, 0.003, 0.018), M.zinc);
  a.position.set(0.01, 0.0015, 0);
  const b = mesh(new THREE.BoxGeometry(0.003, 0.02, 0.018), M.zinc);
  b.position.set(0.0015, 0.01, 0);
  const shape = new THREE.Shape([new THREE.Vector2(0, 0), new THREE.Vector2(0.018, 0), new THREE.Vector2(0, 0.018)]);
  const web = mesh(new THREE.ExtrudeGeometry(shape, { depth: 0.002, bevelEnabled: false }), M.zinc);
  web.position.z = -0.001;
  g.add(a, b, web);
  return g;
}

/** NEMA 17 stepper (42.3 mm square, 48 mm body). Origin at the flange face, shaft along +Y. */
function nema17(M: Materials, shaftLen = 0.022): THREE.Group {
  const g = new THREE.Group();
  const s = 0.0423;
  const cap = 0.008;
  const stack = 0.032;
  const top = mesh(new RoundedBoxGeometry(s, cap, s, 2, 0.004), M.motorCap);
  top.position.y = -cap / 2;
  const mid = mesh(new RoundedBoxGeometry(s * 0.985, stack, s * 0.985, 2, 0.005), M.motorBody);
  mid.position.y = -cap - stack / 2;
  const bot = mesh(new RoundedBoxGeometry(s, cap, s, 2, 0.004), M.motorCap);
  bot.position.y = -cap - stack - cap / 2;
  g.add(top, mid, bot);
  const boss = mesh(new THREE.CylinderGeometry(0.011, 0.011, 0.002, 32), M.motorCap);
  boss.position.y = 0.001;
  const shaft = mesh(new THREE.CylinderGeometry(0.0025, 0.0025, shaftLen, 16), M.steel);
  shaft.position.y = shaftLen / 2;
  g.add(boss, shaft);
  const screwGeo = new THREE.CylinderGeometry(0.0017, 0.0017, 0.0012, 12);
  for (const x of [-1, 1]) for (const z of [-1, 1]) {
    const sc = mesh(screwGeo, M.steel, false);
    sc.position.set(x * 0.0155, 0.0006, z * 0.0155);
    g.add(sc);
  }
  const lab = mesh(new THREE.PlaneGeometry(0.028, 0.018), M.label, false);
  lab.position.set(0, -cap - stack / 2, (s / 2) * 0.985 + 0.0003);
  g.add(lab);
  const conn = mesh(new THREE.BoxGeometry(0.016, 0.006, 0.008), M.plasticWhite);
  conn.position.set(0, -cap - stack - cap + 0.004, -s / 2 - 0.003);
  g.add(conn);
  return g;
}

/** Planetary gearbox (Ø36 mm) in front of a NEMA 17. Origin at the motor flange, output along +Y. */
function gearbox(M: Materials, len = 0.04): THREE.Group {
  const g = new THREE.Group();
  const body = mesh(new THREE.CylinderGeometry(0.018, 0.019, len, 40), M.motorBody);
  body.position.y = len / 2;
  const ring = mesh(new THREE.CylinderGeometry(0.0195, 0.0195, 0.004, 40), M.motorCap);
  ring.position.y = 0.002;
  const nose = mesh(new THREE.CylinderGeometry(0.011, 0.012, 0.006, 32), M.motorCap);
  nose.position.y = len + 0.003;
  const out = mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.02, 16), M.steel);
  out.position.y = len + 0.016;
  g.add(body, ring, nose, out);
  return g;
}

/** Aluminium jaw/beam flexible coupling, axis along Y, centred. */
function flexCoupling(M: Materials): THREE.Group {
  const g = new THREE.Group();
  const body = mesh(new THREE.CylinderGeometry(0.0095, 0.0095, 0.025, 28), M.aluminium);
  g.add(body);
  for (const y of [-0.006, -0.002, 0.002, 0.006]) {
    const groove = mesh(new THREE.CylinderGeometry(0.0097, 0.0097, 0.0012, 28), M.slot, false);
    groove.position.y = y;
    g.add(groove);
  }
  return g;
}

/** GT2 timing pulley, axis along Y, centred on the belt line. Teeth drawn as grooves. */
function gt2Pulley(M: Materials, teeth: number, flanged: boolean): THREE.Group {
  const g = new THREE.Group();
  const r = (teeth * 0.002) / (2 * Math.PI) - 0.0004; // outside diameter ≈ pitch − 0.76 mm
  const belt = 0.007;
  const body = mesh(new THREE.CylinderGeometry(r, r, belt, Math.max(32, teeth * 2)), M.aluminium);
  g.add(body);
  const toothGeo = new THREE.BoxGeometry(0.0008, belt * 1.001, 0.0008);
  for (let k = 0; k < teeth; k++) {
    const a = (k / teeth) * Math.PI * 2;
    const t = mesh(toothGeo, M.slot, false);
    t.position.set(Math.cos(a) * r, 0, Math.sin(a) * r);
    t.rotation.y = -a;
    g.add(t);
  }
  if (flanged) {
    for (const s of [-1, 1]) {
      const f = mesh(new THREE.CylinderGeometry(r + 0.0025, r + 0.0025, 0.001, 32), M.aluminium);
      f.position.y = s * (belt / 2 + 0.0005);
      g.add(f);
    }
  }
  const hubR = Math.min(r * 0.8, 0.011);
  const hub = mesh(new THREE.CylinderGeometry(hubR, hubR, 0.007, 32), M.aluminium);
  hub.position.y = belt / 2 + (flanged ? 0.001 : 0) + 0.0035;
  g.add(hub);
  const screw = mesh(new THREE.BoxGeometry(0.003, 0.003, 0.002), M.steel, false);
  screw.position.set(hubR, hub.position.y, 0);
  g.add(screw);
  return g;
}

/** Closed GT2 belt (6 mm wide) wrapped on two pulleys in the XZ plane: big at x=0, small at x=d. */
function gt2Belt(M: Materials, rBig: number, rSmall: number, d: number, y: number): THREE.Mesh {
  // Belt path = convex hull of both pitch circles.
  const pts: [number, number][] = [];
  for (let k = 0; k < 180; k++) {
    const a = (k / 180) * Math.PI * 2;
    pts.push([Math.cos(a) * (rBig + 0.0007), Math.sin(a) * (rBig + 0.0007)]);
    pts.push([d + Math.cos(a) * (rSmall + 0.0007), Math.sin(a) * (rSmall + 0.0007)]);
  }
  pts.sort((p, q) => p[0] - q[0] || p[1] - q[1]);
  const cross = (o: number[], a: number[], b: number[]) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower: [number, number][] = [];
  for (const p of pts) { while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop(); lower.push(p); }
  const upper: [number, number][] = [];
  for (const p of [...pts].reverse()) { while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop(); upper.push(p); }
  const hull = lower.slice(0, -1).concat(upper.slice(0, -1));
  const w = 0.006;
  const pos: number[] = [];
  const idx: number[] = [];
  hull.forEach(([x, z], i) => {
    pos.push(x, y - w / 2, z, x, y + w / 2, z);
    const j = (i + 1) % hull.length;
    idx.push(2 * i, 2 * j, 2 * i + 1, 2 * i + 1, 2 * j, 2 * j + 1);
  });
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  const m = new THREE.Mesh(geo, M.belt);
  m.castShadow = true;
  return m;
}

/** Simple stand-in for clamp KT-08-2040 (mm, STL axes) shown until the STL loads. */
function clampFallback(M: Materials): THREE.Group {
  const g = new THREE.Group();
  // KT-08-2040 v2: flange 70 × 40 × 12 mm, square tube 24 mm up to 60 mm
  const base = mesh(new RoundedBoxGeometry(70, 40, 12, 2, 3), M.printed);
  base.position.z = 6;
  const tube = mesh(new RoundedBoxGeometry(24, 24, 48, 2, 2), M.printed);
  tube.position.z = 36;
  g.add(base, tube);
  return g;
}

/** SK8 shaft support hanging DOWN from y = 0: 42 mm along the bar (Z), 14 mm thick (X), 32.8 mm tall, Ø8 hole across. */
function sk8(M: Materials): THREE.Group {
  const g = new THREE.Group();
  const flange = mesh(new THREE.BoxGeometry(0.014, 0.006, 0.042), M.aluminium);
  flange.position.y = -0.003;
  const body = mesh(new THREE.BoxGeometry(0.014, 0.0268, 0.022), M.aluminium);
  body.position.y = -0.006 - 0.0134;
  const hole = mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.0145, 20), M.motorBody, false);
  hole.rotation.z = Math.PI / 2;
  hole.position.y = -0.0328 + 0.012;
  g.add(flange, body, hole);
  for (const z of [-0.016, 0.016]) {
    const bolt = mesh(new THREE.CylinderGeometry(0.0025, 0.0025, 0.004, 12), M.steel, false);
    bolt.position.set(0, -0.004, z);
    g.add(bolt);
  }
  return g;
}

/** Stand-in for the printed switch holder v3 until the STLs load (STL frame, mm). */
function switchFallback(M: Materials): THREE.Group {
  const g = new THREE.Group();
  g.name = 'fallback';
  const base = mesh(new THREE.BoxGeometry(24, 47, 5), M.printed);
  base.position.set(0, -11.5, 2.5);
  const post = mesh(new THREE.BoxGeometry(12, 6, 40), M.printed);
  post.position.set(0, -9, 25);
  const tray = mesh(new THREE.BoxGeometry(20, 14, 30), M.printed);
  tray.position.set(1, 0, 20);
  g.add(base, post, tray);
  return g;
}

/** KW micro switch (27.8 x 15.9 x 10.3 mm) with a long flat lever pointing up, in the holder tray (STL frame, mm). */
function kwSwitch(): THREE.Group {
  const g = new THREE.Group();
  g.name = 'kwSwitch';
  const red = new THREE.MeshStandardMaterial({ color: 0xd8302a, roughness: 0.5 });
  const black = new THREE.MeshStandardMaterial({ color: 0x1b1d21, roughness: 0.6 });
  const steel = new THREE.MeshStandardMaterial({ color: 0xc9ccd1, metalness: 0.9, roughness: 0.3 });
  const z0 = 8;
  const bottom = mesh(new THREE.BoxGeometry(15.9, 5.2, 27.8), black);
  bottom.position.set(0, -1.2, z0 + 13.9);
  const top = mesh(new THREE.BoxGeometry(15.9, 5.1, 27.8), red);
  top.position.set(0, 3.95, z0 + 13.9);
  const lever = mesh(new THREE.BoxGeometry(5, 0.6, 50), steel);   // lever 0.5 cm wide, 5 cm long
  lever.position.set(6, 6.8, z0 + 27.8 + 25);
  g.add(bottom, top, lever);
  return g;
}

/** KP08 zinc pillow block, bearing axis along Z, base on y = 0. */
function pillowBlock(M: Materials): THREE.Group {
  const g = new THREE.Group();
  const base = mesh(new RoundedBoxGeometry(0.055, 0.008, 0.013, 2, 0.002), M.zinc);
  base.position.y = 0.004;
  const pedestal = mesh(new THREE.BoxGeometry(0.03, 0.022, 0.013), M.zinc);
  pedestal.position.y = 0.017;
  const ring = mesh(new THREE.CylinderGeometry(0.016, 0.016, 0.013, 32), M.zinc);
  ring.rotation.x = Math.PI / 2;
  ring.position.y = 0.03;
  const bearing = mesh(new THREE.CylinderGeometry(0.009, 0.009, 0.0135, 24), M.steel);
  bearing.rotation.x = Math.PI / 2;
  bearing.position.y = 0.03;
  g.add(base, pedestal, ring, bearing);
  return g;
}

/** Blue LDR module (photoresistor + trimmer + LM393), board in the XZ plane, LDR at +X end. */
function ldrModule(M: Materials): THREE.Group {
  const g = new THREE.Group();
  const board = mesh(new THREE.BoxGeometry(0.032, 0.0016, 0.014), M.pcbBlue);
  g.add(board);
  const pot = mesh(new THREE.BoxGeometry(0.0065, 0.005, 0.0065), M.potBlue);
  pot.position.set(-0.002, 0.003, 0);
  const potKnob = mesh(new THREE.CylinderGeometry(0.0018, 0.0018, 0.001, 12), M.plasticWhite, false);
  potKnob.position.set(-0.002, 0.0058, 0);
  const ic = mesh(new THREE.BoxGeometry(0.005, 0.0015, 0.004), M.plastic, false);
  ic.position.set(0.006, 0.0015, 0);
  const ldr = mesh(new THREE.CylinderGeometry(0.0025, 0.0025, 0.002, 20), M.ldr, false);
  ldr.position.set(0.0135, 0.0022, 0);
  const pins = mesh(new THREE.BoxGeometry(0.003, 0.0025, 0.009), M.plastic, false);
  pins.position.set(-0.0145, 0.0015, 0);
  g.add(pot, potKnob, ic, ldr, pins);
  return g;
}

export function buildTracker(M: Materials): TrackerRig {
  const root = new THREE.Group();
  root.name = 'tracker';

  const P = 0.02; // 2020 profile
  const rig = new THREE.Group();
  root.add(rig);

  // ---------- Fixed base: 2040 perimeter frame on levelling feet ----------
  // Base: 4 x 2020 bars, 50 cm each. The 2 bars along X sit outside the ends of the 2 bars along Z -> outer 50 (X) x 54 (Z).
  const BX = 0.5, BZ = 0.54;
  const B = BX;
  const feetH = 0.034;
  const baseY = feetH + P / 2; // centre of the 2020 perimeter bars
  for (const [x, z] of [[-1, -1], [1, -1], [-1, 1], [1, 1]] as const) {
    const foot = mesh(new THREE.CylinderGeometry(0.012, 0.014, feetH, 20), M.rubber);
    foot.position.set(x * (BX / 2 - 0.02), feetH / 2, z * (BZ / 2 - 0.02));
    rig.add(foot);
  }
  for (const s of [-1, 1]) {
    const fx = extrusion(BX, M); // along X, 50 cm, outside the ends of the Z bars
    fx.rotation.z = Math.PI / 2;
    fx.position.set(0, baseY, s * (BZ / 2 - P / 2));
    rig.add(fx);
    const fz = extrusion(BZ - 2 * P, M); // along Z, 50 cm, between the X bars
    fz.rotation.x = Math.PI / 2;
    fz.position.set(s * (BX / 2 - P / 2), baseY, 0);
    rig.add(fz);
  }
  // three inner 2020 rails along Z carrying the motor plate
  const railTop = baseY + P / 2; // rails flush with the 2020 perimeter
  for (const x of [-0.03, 0.03, 0.12]) {
    const r = extrusion(BZ - 2 * P, M);
    r.rotation.x = Math.PI / 2;
    r.position.set(x, railTop - P / 2, 0);
    rig.add(r);
  }

  const plate = mesh(new RoundedBoxGeometry(0.17, 0.005, 0.07, 2, 0.002), M.aluminiumBrushed);
  plate.position.set(0.045, railTop + 0.0025, 0);
  rig.add(plate);
  const plateTop = railTop + 0.005;

  const flangeBrg = mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.008, 32), M.zinc);
  flangeBrg.position.y = plateTop + 0.004;
  rig.add(flangeBrg);

  // MOTOR 1 — azimuth, beside the shaft (centre distance 75 mm), hanging under the plate between
  // the rails, shaft up through the plate into a GT2 20T pulley.
  const { motorTeeth, shaftTeeth, centreDistanceM } = CONFIG.azimuthDrive;
  const pulleyY = plateTop + 0.016;
  const motor1 = nema17(M, 0.03);
  motor1.name = 'motor1';
  motor1.position.set(centreDistanceM, railTop, 0);
  rig.add(motor1);
  const motorPulley = gt2Pulley(M, motorTeeth, true);
  motorPulley.position.set(centreDistanceM, pulleyY, 0);
  rig.add(motorPulley);
  const rSmall = (motorTeeth * 0.002) / (2 * Math.PI);
  const rLarge = (shaftTeeth * 0.002) / (2 * Math.PI);
  rig.add(gt2Belt(M, rLarge, rSmall, centreDistanceM, pulleyY));


  // ---------- Azimuth (rotates about Y) ----------
  const azimuthGroup = new THREE.Group();
  azimuthGroup.name = 'azimuthAxis';
  azimuthGroup.position.y = plateTop;
  rig.add(azimuthGroup);

  // The lower 2040 bar lies flat (40 mm face down). The printed clamp KT-08-2040 is bolted under
  // that face with 4 × M5 + T-nuts; the Ø8 shaft goes up its 60 mm tube and bears on the aluminium.
  const barBottom = 0.105;
  const barH = P; // 20 mm tall, 40 mm wide
  const vShaft = mesh(new THREE.CylinderGeometry(0.004, 0.004, barBottom + 0.02, 16), M.steel);
  vShaft.position.y = (barBottom - 0.02) / 2;
  azimuthGroup.add(vShaft);
  // GT2 60T pulley clamped on the azimuth shaft, just above the flange bearing
  const shaftPulley = gt2Pulley(M, shaftTeeth, false);
  shaftPulley.position.y = pulleyY - plateTop;
  azimuthGroup.add(shaftPulley);

  // Shaft clamp: STL axes are x = 44 mm side, y = 40 mm side, z = height (base at z = 0).
  // Mounted upside down: STL x → along the bar (Z), STL y → −X, STL z → down (−Y).
  const shaftClamp = new THREE.Group();
  shaftClamp.name = 'shaftClamp';
  shaftClamp.position.y = barBottom;
  shaftClamp.setRotationFromMatrix(new THREE.Matrix4().makeBasis(
    new THREE.Vector3(0, 0, 1), new THREE.Vector3(-1, 0, 0), new THREE.Vector3(0, -1, 0)));
  shaftClamp.scale.setScalar(0.001); // STL is in mm
  shaftClamp.add(clampFallback(M)); // replaced by the real STL once it loads
  azimuthGroup.add(shaftClamp);
  // v2: 4 × M5 under the 12 mm flange (holes ±27 mm along the bar, ±10 mm across) and 4 × M4 set screws
  // in brass inserts: 40 mm high on the long-rib faces (±Z), 28 mm high on the short-rib faces (±X)
  const m5 = new THREE.CylinderGeometry(0.0042, 0.0042, 0.003, 6);
  for (const z of [-0.027, 0.027]) for (const x of [-0.01, 0.01]) {
    const h = mesh(m5, M.steel, false);
    h.position.set(x, barBottom - 0.0115, z);
    azimuthGroup.add(h);
  }
  const m4 = new THREE.CylinderGeometry(0.0022, 0.0022, 0.002, 6);
  for (const s of [-1, 1]) {
    const sz = mesh(m4, M.motorBody, false);
    sz.rotation.x = Math.PI / 2;
    sz.position.set(0, barBottom - 0.04, s * 0.0125);
    const sx = mesh(m4, M.motorBody, false);
    sx.rotation.z = Math.PI / 2;
    sx.position.set(s * 0.0125, barBottom - 0.028, 0);
    azimuthGroup.add(sz, sx);
  }

  // Lower 2040 crossbar between the uprights, lying flat (40 mm face down onto the clamp)
  const armZ = 0.26; // crossbar 2040 = 2*armZ - P = 50 cm
  const crossbar = extrusion(2 * armZ - P, M, 0.04, barH);
  crossbar.rotation.x = Math.PI / 2; // along Z, 40 mm across (X), 20 mm tall
  crossbar.position.y = barBottom + barH / 2;
  azimuthGroup.add(crossbar);

  // Uprights: 2040, 20 cm from the bottom of the crossbar, standing outside the crossbar ends with the
  // 40 mm side ACROSS the axis (X, same as the crossbar's 40 mm width), 20 mm thick along the axis.
  // Inner face touches the crossbar end (z = ±(armZ − P/2)).
  const upH = 0.2;
  const upTop = barBottom + upH;
  const upZ = armZ; // centre of the 20 mm thickness
  const armLen = 0.15; // top bars: 20×60 profile, 15 cm each, laid flat (60 mm across)
  for (const s of [-1, 1]) {
    const up = extrusion(upH, M, 0.04, P);
    up.position.set(0, barBottom + upH / 2, s * upZ);
    azimuthGroup.add(up);
    // foot: 2 hidden corner connectors, one in each of the 2 slots (x = ±10 mm) shared by crossbar top and upright face
    for (const xs of [-1, 1]) {
      const hc = hiddenConnector(M);
      hc.rotation.y = s > 0 ? Math.PI / 2 : -Math.PI / 2; // leg +X → toward the crossbar centre
      hc.position.set(xs * P / 2, barBottom + barH, s * (armZ - P / 2));
      azimuthGroup.add(hc);
    }
    // head: 2 die-cast 2020 brackets side by side (x = ±10 mm) on the upright's outer 40 mm face, under the top arm
    for (const xo of [-0.01, 0.01]) {
      const holder = new THREE.Group();
      holder.position.set(xo, upTop, s * (upZ + P / 2));
      holder.rotation.y = s > 0 ? -Math.PI / 2 : Math.PI / 2; // bracket +X → outward along the axis
      const cb = cornerBracket(M);
      cb.rotation.x = Math.PI; // vertical leg down the upright, horizontal leg under the arm
      holder.add(cb);
      azimuthGroup.add(holder);
    }
    if (s > 0) {
      // motor side: bar runs outward along the axis (Z) to carry the bearing, gearbox and motor
      const arm = extrusion(armLen, M, 0.06, P);
      arm.rotation.x = Math.PI / 2;
      arm.position.set(0, upTop + P / 2, armZ - P / 2 + armLen / 2); // starts at the upright's inner face
      azimuthGroup.add(arm);
    } else {
      // opposite side: bar lies across the axis (along X), centred on the upright, 60 mm face up
      const arm = extrusion(armLen, M, P, 0.06);
      arm.rotation.z = Math.PI / 2;
      arm.position.set(0, upTop + P / 2, -(armZ + 0.01));
      azimuthGroup.add(arm);
    }
  }
  const armTop = upTop + P;

  // Pillow blocks on the arms, just outside the uprights
  const brgZ = armZ + 0.012;
  // Motor side: one KP08. Opposite side: two KP08 side by side on the cross bar (same shaft line).
  const pbMotor = pillowBlock(M);
  pbMotor.position.set(0, armTop, brgZ);
  azimuthGroup.add(pbMotor);
  const oppZ = [-(armZ - 0.007), -(armZ + 0.027)];
  for (const z of oppZ) {
    const pb = pillowBlock(M);
    pb.position.set(0, armTop, z);
    azimuthGroup.add(pb);
  }
  const pivotY = armTop + 0.03;

  // MOTOR 2 — on the +Z arm: coupling, planetary gearbox, NEMA 17 (moves with azimuth only)
  const coupling = flexCoupling(M);
  coupling.rotation.x = Math.PI / 2;
  coupling.position.set(0, pivotY, brgZ + 0.03);
  azimuthGroup.add(coupling);
  const drive = new THREE.Group();
  drive.name = 'motor2';
  drive.position.set(0, pivotY, brgZ + 0.096);
  drive.rotation.x = -Math.PI / 2; // +Y (output) → −Z, toward the panel
  drive.add(gearbox(M, 0.04));
  drive.add(nema17(M, 0.001)); // body behind the flange, away from the panel
  azimuthGroup.add(drive);
  const mBracket = mesh(new THREE.BoxGeometry(0.05, 0.004, 0.05), M.aluminiumBrushed);
  mBracket.position.set(0, armTop + 0.002, brgZ + 0.115);
  azimuthGroup.add(mBracket);
  const mPost = mesh(new THREE.BoxGeometry(0.05, 0.056, 0.004), M.aluminiumBrushed);
  mPost.position.set(0, armTop + 0.028, brgZ + 0.094);
  azimuthGroup.add(mPost);

  // ---------- Elevation (rotates about local Z) ----------
  const elevationGroup = new THREE.Group();
  elevationGroup.name = 'elevationAxis';
  elevationGroup.position.y = pivotY;
  azimuthGroup.add(elevationGroup);

  const { widthM: PW, heightM: PH } = CONFIG.panel; // PW along the axis (Z), PH across (Y)
  const shaftFar = -(armZ + 0.027) - 0.012; // end beyond the outer pillow block
  const shaftNear = brgZ + 0.037; // end inside the coupling
  const shaftLen = shaftNear - shaftFar;
  const shaft = mesh(new THREE.CylinderGeometry(0.004, 0.004, shaftLen, 20), M.steel);
  shaft.rotation.x = Math.PI / 2;
  shaft.position.z = (shaftNear + shaftFar) / 2;
  elevationGroup.add(shaft);

  const D = 0.025; // frame depth
  const b = 0.018; // frame lip width
  // Shaft supports bolted to the frame's short sides
  for (const s of [-1, 1]) {
    const sup = mesh(new RoundedBoxGeometry(0.03, 0.03, 0.024, 2, 0.003), M.plasticWhite);
    sup.position.set(0, 0, s * (PW / 2 + 0.012));
    elevationGroup.add(sup);
  }

  const panel = new THREE.Group();
  panel.name = 'pvPanel';
  elevationGroup.add(panel);
  const barLong = new RoundedBoxGeometry(D, b, PW, 2, 0.002); // edges parallel to the axis
  const barShort = new RoundedBoxGeometry(D, PH - 2 * b, b, 2, 0.002);
  for (const s of [-1, 1]) {
    const tb = mesh(barLong, M.aluminium);
    tb.position.y = s * (PH / 2 - b / 2);
    panel.add(tb);
    const lr = mesh(barShort, M.aluminium);
    lr.position.z = s * (PW / 2 - b / 2);
    panel.add(lr);
  }
  // Laminate: faces +X, −X, +Y, −Y, +Z, −Z
  const lam = mesh(new THREE.BoxGeometry(0.0035, PH - 2 * b + 0.006, PW - 2 * b + 0.006), [
    M.cells, M.backsheet, M.backsheet, M.backsheet, M.backsheet, M.backsheet,
  ]);
  lam.position.x = D / 2 - 0.003;
  panel.add(lam);
  const jbox = mesh(new RoundedBoxGeometry(0.01, 0.05, 0.055, 2, 0.003), M.plastic);
  jbox.position.set(0.0025, 0.02, -0.12);
  panel.add(jbox);
  const sticker = mesh(new THREE.PlaneGeometry(0.06, 0.085), M.label, false);
  sticker.rotation.y = -Math.PI / 2;
  sticker.position.set(0.0073, 0.0, 0.03);
  panel.add(sticker);

  // 4 LDR modules, one on each corner, mounted on the outer face of the 45 cm edges (as on the
  // real panel), lying along the edge: long side parallel to the edge, components facing outward.
  for (const y of [1, -1]) for (const z of [-1, 1]) {
    const mod = ldrModule(M);
    mod.rotation.set(y > 0 ? 0 : Math.PI, Math.PI / 2, 0); // long axis X → along Z; bottom ones face −Y
    mod.position.set(0, y * (PH / 2 + 0.0008), z * (PW / 2 - 0.035));
    panel.add(mod);
  }

  // ---------- Axis indicators ----------
  const axes = new THREE.Group();
  axes.name = 'axisIndicators';
  const amber = 0xf5a623;
  const teal = 0x36c9a5;
  const dashed = (pts: THREE.Vector3[], color: number) => {
    const line = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(pts),
      new THREE.LineDashedMaterial({ color, dashSize: 0.02, gapSize: 0.012, transparent: true, opacity: 0.9 }),
    );
    line.computeLineDistances();
    return line;
  };
  const arcEnd = Math.PI * 1.6;
  const azAxis = dashed([new THREE.Vector3(0, 0.0, 0), new THREE.Vector3(0, 1.0, 0)], amber);
  const azRing = new THREE.Mesh(new THREE.TorusGeometry(0.06, 0.0016, 8, 64, arcEnd), new THREE.MeshBasicMaterial({ color: amber }));
  azRing.rotation.x = Math.PI / 2;
  azRing.position.y = plateTop + 0.05;
  const azAxisGroup = new THREE.Group();
  azAxisGroup.add(azAxis, azRing);
  rig.add(azAxisGroup);

  const elAxis = dashed([new THREE.Vector3(0, pivotY, -0.45), new THREE.Vector3(0, pivotY, 0.55)], teal);
  const elRing = new THREE.Mesh(new THREE.TorusGeometry(0.045, 0.0016, 8, 64, arcEnd), new THREE.MeshBasicMaterial({ color: teal }));
  elRing.position.set(0, pivotY, -(brgZ + 0.06));
  const elAxisGroup = new THREE.Group();
  elAxisGroup.add(elAxis, elRing);
  azimuthGroup.add(elAxisGroup);
  axes.userData.parts = [azAxisGroup, elAxisGroup];

  // ---------- Limit switches of M2 + SK8 strikers ----------
  // 2 SK8 shaft supports hang under the crossbar at the MOTOR-1 end: "left" 2 cm from the end (CT2), "right" 6.5 cm (CT1),
  // in the two bottom slots of the 2040. Turning to M2 = 0 the right SK8 presses CT1; to M2 = 180 the left one presses CT2.
  const barEnd = armZ - P / 2;
  for (const [fromEnd, slotX] of [[0.02, 0.01], [0.065, -0.01]] as const) {   // slot side chosen so each SK8 passes over rail A when it reaches its switch
    const sk = sk8(M);
    sk.position.set(slotX, barBottom, barEnd - fromEnd);
    azimuthGroup.add(sk);
  }
  // Both switches on rail A (x = -0.03). Gap from the inside of the X frame bar to the holder edge: CT1 3 cm, CT2 1.5 cm.
  // CT1 sits where the motor-1 end of the crossbar points at M2 = 0 (same rotation as TrackerScene: -(az + offset)).
  const az0 = CONFIG.azimuthSign > 0 ? 0 : 180;          // model azimuth at M2 = 0 (TrackerScene: az = sign>0 ? M2 : 180 - M2)
  const phi0 = -(az0 + CONFIG.azimuthOffsetDeg) * Math.PI / 180;
  const sgnCt1 = Math.cos(phi0) >= 0 ? 1 : -1;
  const frameIn = BZ / 2 - P;
  const switchHolders: THREE.Group[] = [];
  // Both holders face the SAME way (as on the real machine): their screw end (STL -Y) points to the motor-1 end at M2 = 0.
  const sigma = -sgnCt1;                                   // STL +Y -> world sigma*Z
  for (const [end, gap, name] of [[sgnCt1, 0.03, 'CT1'], [-sgnCt1, 0.015, 'CT2']] as const) {
    const h = new THREE.Group();
    h.name = name;
    // STL frame: rail along Y, Z up, rail top z = 0, mm (base spans y = -35 ... +12, screws at the -Y end).
    h.setRotationFromMatrix(new THREE.Matrix4().makeBasis(
      new THREE.Vector3(-sigma, 0, 0), new THREE.Vector3(0, 0, sigma), new THREE.Vector3(0, 1, 0)));
    h.scale.setScalar(0.001);
    const edgeY = end * sigma > 0 ? 12 : -35;              // holder edge nearest to this end of the frame
    h.position.set(-0.03, railTop, end * (frameIn - gap) - sigma * edgeY * 0.001);
    h.add(switchFallback(M));
    h.add(kwSwitch());
    rig.add(h);
    switchHolders.push(h);
  }

  return { root, azimuthGroup, elevationGroup, axes, motorPulley, shaftClamp, switchHolders, pivotWorldY: plateTop + pivotY };
}
