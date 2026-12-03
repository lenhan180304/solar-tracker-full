import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js';
import { CONFIG } from '../config';
import { DEG, clampTracker, dirFromAngles, sunPosition } from '../lib/solar';
import { buildTracker, type TrackerRig } from './buildTracker';
import { createMaterials, radialTexture, textSprite, type Materials } from './materials';

export interface SceneOptions {
  grid: boolean;
  axes: boolean;
  lighting: boolean;
}

const CAM_HOME = new THREE.Vector3(1.3, 0.8, 1.4);
const CAM_TARGET = new THREE.Vector3(0, 0.26, 0);
const SUN_R = 2.6;

/** Imperative Three.js scene; React only calls the public methods. */
export class TrackerScene {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera: THREE.PerspectiveCamera;
  private controls: OrbitControls;
  private M: Materials;
  private rig: TrackerRig;
  private sunLight: THREE.DirectionalLight;
  private hemi: THREE.HemisphereLight;
  private ambient: THREE.AmbientLight;
  private sunMesh: THREE.Group;
  private sunPath: THREE.Line;
  private sunOn = true;
  private grid: THREE.GridHelper;
  private envTex: THREE.Texture;
  private raf = 0;
  private clock = new THREE.Clock();
  private ro: ResizeObserver;
  private io: IntersectionObserver;
  private visible = true;
  private opts: SceneOptions = { grid: true, axes: true, lighting: true };
  private sunEl = 45;

  /** current (displayed) and target angles, degrees */
  private cur = { ...CONFIG.home };
  private tgt = { ...CONFIG.home };

  constructor(private container: HTMLElement) {
    const w = container.clientWidth || 800;
    const h = container.clientHeight || 500;

    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(w, h);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.05;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.setClearColor(0x000000, 0);
    container.appendChild(this.renderer.domElement);

    this.camera = new THREE.PerspectiveCamera(36, w / h, 0.05, 40);
    this.camera.position.copy(CAM_HOME);

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.target.copy(CAM_TARGET);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;
    this.controls.minDistance = 0.6;
    this.controls.maxDistance = 5;
    this.controls.maxPolarAngle = Math.PI * 0.495;
    this.controls.enablePan = false;
    this.controls.update();

    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    pmrem.dispose();
    this.scene.environment = this.envTex;
    this.scene.fog = new THREE.Fog(0x0b1220, 3.2, 7.5);

    this.M = createMaterials();
    this.M.cellTex.anisotropy = this.renderer.capabilities.getMaxAnisotropy();

    // Ground: large disc fading into the background
    const groundMat = new THREE.MeshStandardMaterial({
      color: 0x16233a,
      roughness: 0.95,
      metalness: 0,
      transparent: true,
      alphaMap: radialTexture('#ffffff', '#000000'),
    });
    const ground = new THREE.Mesh(new THREE.CircleGeometry(3.4, 96), groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    this.scene.add(ground);

    this.grid = new THREE.GridHelper(3, 30, 0x2c3d57, 0x1c2a40);
    (this.grid.material as THREE.Material).transparent = true;
    (this.grid.material as THREE.Material).opacity = 0.55;
    this.grid.position.y = 0.001;
    this.scene.add(this.grid);

    // Compass
    const compass: [string, number, number][] = [['E', 1, 0], ['S', 0, 1], ['W', -1, 0], ['N', 0, -1]];
    for (const [t, x, z] of compass) {
      const s = textSprite(t);
      s.position.set(x * 0.72, 0.05, z * 0.72);
      this.scene.add(s);
    }

    this.rig = buildTracker(this.M);
    this.scene.add(this.rig.root);
    this.loadShaftClamp();

    // Lights
    this.hemi = new THREE.HemisphereLight(0x9db8e8, 0x0f1726, 0.45);
    this.ambient = new THREE.AmbientLight(0xffffff, 0);
    this.sunLight = new THREE.DirectionalLight(0xfff1d6, 2.6);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(2048, 2048);
    const sc = this.sunLight.shadow.camera;
    sc.left = -0.9; sc.right = 0.9; sc.top = 0.9; sc.bottom = -0.9; sc.near = 0.5; sc.far = 6;
    this.sunLight.shadow.bias = -0.0004;
    this.sunLight.shadow.normalBias = 0.015;
    this.sunLight.target.position.copy(CAM_TARGET);
    this.scene.add(this.hemi, this.ambient, this.sunLight, this.sunLight.target);

    // Visible sun + glow + daily path
    this.sunMesh = new THREE.Group();
    const core = new THREE.Mesh(new THREE.SphereGeometry(0.055, 24, 24), new THREE.MeshBasicMaterial({ color: 0xffd58a, fog: false }));
    const glow = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: radialTexture('rgba(255,210,130,0.9)', 'rgba(255,170,60,0)'),
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        transparent: true,
        fog: false,
      }),
    );
    glow.scale.set(0.75, 0.75, 1);
    this.sunMesh.add(core, glow);
    this.scene.add(this.sunMesh);

    const pathPts: THREE.Vector3[] = [];
    for (let h = 6; h <= 18.001; h += 0.25) {
      const p = sunPosition(h);
      const d = dirFromAngles(p.azimuth, p.elevation);
      pathPts.push(new THREE.Vector3(d[0] * SUN_R, d[1] * SUN_R + CAM_TARGET.y * 0.3, d[2] * SUN_R));
    }
    this.sunPath = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(pathPts),
      new THREE.LineDashedMaterial({ color: 0xf5a623, dashSize: 0.05, gapSize: 0.05, transparent: true, opacity: 0.35, fog: false }),
    );
    this.sunPath.computeLineDistances();
    this.scene.add(this.sunPath);

    this.setSun(90, 60);
    this.applyAngles();

    this.ro = new ResizeObserver(() => this.resize());
    this.ro.observe(container);
    this.io = new IntersectionObserver((e) => {
      this.visible = e[0]?.isIntersecting ?? true;
    });
    this.io.observe(container);

    this.loop();
  }

  /** Swap the stand-in for the real 3D-printed clamp (KT-08-2040) from its STL file. */
  private loadShaftClamp() {
    const loader = new STLLoader();
    const place = (geo: THREE.BufferGeometry) => {
        geo.computeVertexNormals();
        const m = new THREE.Mesh(geo, this.M.printed);
        m.castShadow = true;
        m.receiveShadow = true;
        const holder = this.rig.shaftClamp;
        holder.children.slice().forEach((c) => holder.remove(c));
        holder.add(m);
    };
    // A page may embed the STL as base64 (single-file builds); otherwise load the file next to the page.
    const embedded = (window as unknown as { __CLAMP_STL_B64?: string }).__CLAMP_STL_B64;
    if (embedded) {
      const bin = Uint8Array.from(atob(embedded), (ch) => ch.charCodeAt(0));
      place(loader.parse(bin.buffer));
      return;
    }
    loader.load(CONFIG.models.shaftClampStl, place, undefined, () =>
      console.warn('Shaft clamp STL not found, keeping the simple stand-in'),
    );
    this.loadSwitchHolders(loader);
  }

  /** Printed limit-switch holders v3 (base + tray) for CT1 and CT2; keeps the simple stand-in if the files are missing. */
  private loadSwitchHolders(loader: STLLoader): void {
    const parts: THREE.BufferGeometry[] = [];
    const done = () => {
      if (parts.length < 2) return;
      for (const h of this.rig.switchHolders) {
        const fb = h.getObjectByName('fallback');
        if (fb) h.remove(fb);
        for (const geo of parts) {
          const m = new THREE.Mesh(geo, this.M.printed);
          m.castShadow = true;
          m.receiveShadow = true;
          h.add(m);
        }
      }
    };
    for (const url of [CONFIG.models.switchBaseStl, CONFIG.models.switchTrayStl]) {
      loader.load(url, (geo) => { geo.computeVertexNormals(); parts.push(geo); done(); }, undefined,
        () => console.warn('Switch holder STL not found: ' + url));
    }
  }

  /** New angle setpoint (degrees). The model slews towards it smoothly. */
  setTarget(azimuth: number, elevation: number) {
    this.tgt = clampTracker(azimuth, elevation);
  }

  /** Jump straight to an angle (first data packet: no slewing from the home position). */
  snapTo(azimuth: number, elevation: number) {
    this.tgt = clampTracker(azimuth, elevation);
    this.cur = { ...this.tgt };
    this.applyAngles();
  }

  getCurrent() {
    return { ...this.cur };
  }

  setSun(azimuth: number, elevation: number) {
    this.sunEl = elevation;
    const d = dirFromAngles(azimuth, elevation);
    this.sunMesh.position.set(d[0] * SUN_R, d[1] * SUN_R + CAM_TARGET.y * 0.3, d[2] * SUN_R);
    this.sunLight.position.set(d[0] * 3 + CAM_TARGET.x, d[1] * 3 + CAM_TARGET.y, d[2] * 3 + CAM_TARGET.z);
    this.sunMesh.visible = this.sunOn && elevation > -1;
    this.updateLighting();
  }

  /** Sun on: sun, its daily path and sun lighting (dark at night). Off: no sun, even studio lighting. */
  setSunEnabled(on: boolean) {
    this.sunOn = on;
    this.sunPath.visible = on;
    this.sunMesh.visible = on && this.sunEl > -1;
    this.setOptions({ lighting: on });
  }

  /** Replace the dashed daily path with real sun positions (scene azimuth/elevation, degrees). */
  setSunPath(points: { azimuth: number; elevation: number }[]) {
    const pts = points
      .filter((p) => p.elevation > -1)
      .map((p) => {
        const d = dirFromAngles(p.azimuth, p.elevation);
        return new THREE.Vector3(d[0] * SUN_R, d[1] * SUN_R + CAM_TARGET.y * 0.3, d[2] * SUN_R);
      });
    if (pts.length < 2) {
      this.sunPath.geometry.setFromPoints([]);
      return;
    }
    this.sunPath.geometry.dispose();
    this.sunPath.geometry = new THREE.BufferGeometry().setFromPoints(pts);
    this.sunPath.computeLineDistances();
  }

  setOptions(o: Partial<SceneOptions>) {
    this.opts = { ...this.opts, ...o };
    this.grid.visible = this.opts.grid;
    for (const p of this.rig.axes.userData.parts as THREE.Object3D[]) p.visible = this.opts.axes;
    this.updateLighting();
  }

  resetCamera() {
    this.camera.position.copy(CAM_HOME);
    this.controls.target.copy(CAM_TARGET);
    this.controls.update();
  }

  zoom(factor: number) {
    const off = this.camera.position.clone().sub(this.controls.target).multiplyScalar(factor);
    const len = THREE.MathUtils.clamp(off.length(), this.controls.minDistance, this.controls.maxDistance);
    off.setLength(len);
    this.camera.position.copy(this.controls.target).add(off);
  }

  private updateLighting() {
    const day = THREE.MathUtils.clamp(this.sunEl / 25, 0, 1);
    if (this.opts.lighting) {
      this.sunLight.intensity = 2.8 * day;
      this.sunLight.castShadow = day > 0.02;
      this.hemi.intensity = 0.18 + 0.32 * day;
      this.ambient.intensity = 0.04;
      this.scene.environmentIntensity = 0.12 + 0.3 * day;
    } else {
      // Flat studio lighting for inspecting the mechanism
      this.sunLight.intensity = 0;
      this.sunLight.castShadow = false;
      this.hemi.intensity = 0.9;
      this.ambient.intensity = 0.5;
      this.scene.environmentIntensity = 0.6;
    }
  }

  private applyAngles() {
    // Parent–child: azimuth turns the whole upper assembly, elevation tilts only the panel group.
    // Sign = -1 mirrors the axis (180 - angle) when the model turns the other way from the real machine.
    const az = CONFIG.azimuthSign > 0 ? this.cur.azimuth : 180 - this.cur.azimuth;
    const el = CONFIG.elevationSign > 0 ? this.cur.elevation : 180 - this.cur.elevation;
    this.rig.azimuthGroup.rotation.y = -(az + CONFIG.azimuthOffsetDeg) * DEG; // offset: hướng lắp thật so với la bàn
    this.rig.elevationGroup.rotation.z = el * DEG; // 90 = panel flat, facing up
    // Belt drive 20T → 60T: the motor pulley turns shaftTeeth/motorTeeth times the azimuth angle.
    const ratio = CONFIG.azimuthDrive.shaftTeeth / CONFIG.azimuthDrive.motorTeeth;
    this.rig.motorPulley.rotation.y = -az * DEG * ratio;
  }

  private step(dt: number) {
    const approach = (c: number, t: number, slew: number) => {
      const err = t - c;
      if (Math.abs(err) < 0.01) return t;
      // critically-damped style approach, capped at the real motor speed of that axis
      const v = THREE.MathUtils.clamp(err * 4, -slew, slew);
      const next = c + v * dt;
      return Math.abs(t - next) > Math.abs(err) ? t : next;
    };
    this.cur.azimuth = approach(this.cur.azimuth, this.tgt.azimuth, CONFIG.slewAzimuthDegPerSec);
    this.cur.elevation = approach(this.cur.elevation, this.tgt.elevation, CONFIG.slewElevationDegPerSec);
    this.applyAngles();
  }

  private loop = () => {
    this.raf = requestAnimationFrame(this.loop);
    // Follow wall-clock time even at a low frame rate (slow phone, software GL): integrate in ≤ 50 ms
    // sub-steps so the model turns at the real motor speed instead of slowing down with the FPS.
    let dt = Math.min(0.5, this.clock.getDelta());
    if (!this.visible) return;
    while (dt > 1e-6) {
      const h = Math.min(0.05, dt);
      this.step(h);
      dt -= h;
    }
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  };

  private resize() {
    const w = this.container.clientWidth;
    const h = this.container.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  dispose() {
    cancelAnimationFrame(this.raf);
    this.ro.disconnect();
    this.io.disconnect();
    this.controls.dispose();
    this.scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.geometry) m.geometry.dispose();
      const mat = m.material as THREE.Material | THREE.Material[] | undefined;
      if (Array.isArray(mat)) mat.forEach((x) => x.dispose());
      else mat?.dispose();
    });
    Object.values(this.M).forEach((v) => (v as { dispose?: () => void }).dispose?.());
    this.envTex.dispose();
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }
}
