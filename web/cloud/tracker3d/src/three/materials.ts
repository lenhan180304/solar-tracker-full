import * as THREE from 'three';
import { CONFIG } from '../config';

/** Shared PBR materials (created once, disposed with the scene). */
export function createMaterials() {
  const aluminium = new THREE.MeshStandardMaterial({ color: 0xc3c8cf, metalness: 0.92, roughness: 0.32 });
  const aluminiumBrushed = new THREE.MeshStandardMaterial({ color: 0xaeb4bc, metalness: 0.85, roughness: 0.42 });
  const slot = new THREE.MeshStandardMaterial({ color: 0x3b4048, metalness: 0.6, roughness: 0.6 });
  const steel = new THREE.MeshStandardMaterial({ color: 0x8d939b, metalness: 0.95, roughness: 0.22 });
  const steelPlate = new THREE.MeshStandardMaterial({ color: 0x3c434d, metalness: 0.7, roughness: 0.48 });
  const motorBody = new THREE.MeshStandardMaterial({ color: 0x16181c, metalness: 0.35, roughness: 0.5 });
  const motorCap = new THREE.MeshStandardMaterial({ color: 0x9ba1a9, metalness: 0.85, roughness: 0.3 });
  const plastic = new THREE.MeshStandardMaterial({ color: 0x1d2128, metalness: 0.05, roughness: 0.7 });
  const plasticWhite = new THREE.MeshStandardMaterial({ color: 0xe9e6dc, metalness: 0, roughness: 0.6 });
  const rubber = new THREE.MeshStandardMaterial({ color: 0x0d0f12, metalness: 0, roughness: 0.95 });
  const cable = new THREE.MeshStandardMaterial({ color: 0x22252b, metalness: 0.1, roughness: 0.55 });
  const pcb = new THREE.MeshStandardMaterial({ color: 0x1f6b3c, metalness: 0.2, roughness: 0.5 });
  const ldr = new THREE.MeshStandardMaterial({ color: 0xb4572a, metalness: 0.1, roughness: 0.35, emissive: 0x2a0d02 });
  const backsheet = new THREE.MeshStandardMaterial({ color: 0xd8dbde, metalness: 0, roughness: 0.85 });
  const label = new THREE.MeshStandardMaterial({ color: 0xc9ccd1, metalness: 0, roughness: 0.7 });
  const led = new THREE.MeshBasicMaterial({ color: 0x36c9a5 });
  const concrete = new THREE.MeshStandardMaterial({ color: 0x2a3343, metalness: 0, roughness: 0.92 });
  const printed = new THREE.MeshStandardMaterial({ color: 0x3a3f47, metalness: 0.05, roughness: 0.55 }); // PETG print
  const belt = new THREE.MeshStandardMaterial({ color: 0x141518, metalness: 0, roughness: 0.8, side: THREE.DoubleSide });
  const zinc = new THREE.MeshStandardMaterial({ color: 0xa7adb5, metalness: 0.75, roughness: 0.38 });
  const pcbBlue = new THREE.MeshStandardMaterial({ color: 0x1d4fa8, metalness: 0.2, roughness: 0.45 });
  const potBlue = new THREE.MeshStandardMaterial({ color: 0x2f6fe0, metalness: 0.05, roughness: 0.5 });
  const pcbRed = new THREE.MeshStandardMaterial({ color: 0xb3261e, metalness: 0.2, roughness: 0.5 });
  const heatsink = new THREE.MeshStandardMaterial({ color: 0x2a5bd7, metalness: 0.8, roughness: 0.3 });
  const terminal = new THREE.MeshStandardMaterial({ color: 0x1f8f4e, metalness: 0.05, roughness: 0.6 });
  const screen = new THREE.MeshStandardMaterial({ color: 0x0b0f14, metalness: 0.4, roughness: 0.15, emissive: 0x0a1a2a });

  const cellTex = createCellTexture();
  const cells = new THREE.MeshPhysicalMaterial({
    map: cellTex,
    metalness: 0.15,
    roughness: 0.18,
    clearcoat: 1,
    clearcoatRoughness: 0.04,
    reflectivity: 0.6,
  });

  return {
    aluminium, aluminiumBrushed, slot, steel, steelPlate, motorBody, motorCap, plastic, plasticWhite,
    rubber, cable, pcb, ldr, backsheet, label, led, concrete, cells, cellTex,
    printed, belt, zinc, pcbBlue, potBlue, pcbRed, heatsink, terminal, screen,
  };
}
export type Materials = ReturnType<typeof createMaterials>;

/**
 * Procedural texture of the real module: half-cut mono cells, black, in 18 columns along the axis
 * (the 45 cm side) and two halves across, on a white backsheet with a wide border.
 */
function createCellTexture(): THREE.CanvasTexture {
  const { cellsX, cellsY, widthM, heightM } = CONFIG.panel;
  const W = 2048;
  const H = Math.round((W * heightM) / widthM);
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const g = c.getContext('2d')!;
  g.fillStyle = '#e4e7ea';
  g.fillRect(0, 0, W, H);

  const mx = W * 0.05;
  const my = H * 0.075;
  const gapX = W * 0.0045;
  const gapY = H * 0.012;
  const cw = (W - 2 * mx - gapX * (cellsX - 1)) / cellsX;
  const ch = (H - 2 * my - gapY * (cellsY - 1)) / cellsY;
  const segs = 9; // finger groups along each strip

  for (let yi = 0; yi < cellsY; yi++) {
    for (let xi = 0; xi < cellsX; xi++) {
      const x = mx + xi * (cw + gapX);
      const y = my + yi * (ch + gapY);
      const grad = g.createLinearGradient(x, y, x + cw, y + ch);
      const t = (xi * 5 + yi * 3) % 4;
      grad.addColorStop(0, `rgb(${17 + t},${19 + t},${26 + t})`);
      grad.addColorStop(1, `rgb(${10 + t},${11 + t},${16 + t})`);
      g.fillStyle = grad;
      g.fillRect(x, y, cw, ch);
      // fine fingers along the strip
      g.strokeStyle = 'rgba(120,130,150,0.18)';
      g.lineWidth = 1;
      for (let f = 1; f < 24; f++) {
        const fx = x + (cw * f) / 24;
        g.beginPath();
        g.moveTo(fx, y + 1);
        g.lineTo(fx, y + ch - 1);
        g.stroke();
      }
      // segment lines with small solder marks
      g.fillStyle = 'rgba(200,206,214,0.55)';
      for (let k = 1; k < segs; k++) {
        const sy = y + (ch * k) / segs;
        g.fillRect(x, sy - 1, cw, 2);
        g.fillRect(x + cw / 2 - 3, sy - 4, 6, 8);
      }
    }
  }
  // ribbon busbars along the top and bottom border
  g.fillStyle = 'rgba(176,184,194,0.95)';
  g.fillRect(mx, my * 0.45, W - 2 * mx, my * 0.22);
  g.fillRect(mx, H - my * 0.67, W - 2 * mx, my * 0.22);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}

export function radialTexture(inner: string, outer: string, size = 256): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d')!;
  const grad = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  grad.addColorStop(0, inner);
  grad.addColorStop(1, outer);
  g.fillStyle = grad;
  g.fillRect(0, 0, size, size);
  return new THREE.CanvasTexture(c);
}

export function textSprite(text: string, color = '#94A3B8'): THREE.Sprite {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d')!;
  g.font = '600 64px "IBM Plex Mono", monospace';
  g.fillStyle = color;
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText(text, 64, 68);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
  s.scale.set(0.09, 0.09, 1);
  return s;
}
