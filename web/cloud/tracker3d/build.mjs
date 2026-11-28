import * as esbuild from 'esbuild';
import path from 'node:path';
const src = process.argv[2], out = process.argv[3];
const r = await esbuild.build({
  entryPoints: [src], bundle: true, minify: true, format: 'iife', target: 'es2020', outfile: out,
  nodePaths: [path.resolve('node_modules')], legalComments: 'none', metafile: true,
  banner: { js: '/* Solar Tracker Cloud - mo hinh 3D (three.js 0.169.0, MIT). Nguon: web/cloud/tracker3d/src */' },
});
console.log('bytes', (await import('node:fs')).statSync(out).size);
