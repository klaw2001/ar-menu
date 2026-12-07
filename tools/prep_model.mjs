// Usage: node prep_model.mjs in.glb out.glb widthMetres [triangleRatio]
// Scales a dish model to real size, sits it on the table (y=0), centres it,
// simplifies the mesh and turns textures into 2048px JPEGs for fast mobile AR.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { weld, simplify, textureCompress, prune, dedup, getBounds } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';
const [inp, out, widthArg, ratioArg] = process.argv.slice(2);
const width = parseFloat(widthArg), ratio = parseFloat(ratioArg || '0.25');
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(inp);
await MeshoptSimplifier.ready;
const tris = () => doc.getRoot().listMeshes().flatMap(m => m.listPrimitives()).reduce((n, p) => n + (p.getIndices() ? p.getIndices().getCount() : p.getAttribute('POSITION').getCount()) / 3, 0);
console.log('triangles before', tris());
await doc.transform(
  weld(),
  simplify({ simplifier: MeshoptSimplifier, ratio, error: 0.0015 }),
  textureCompress({ encoder: sharp, targetFormat: 'jpeg', resize: [2048, 2048], quality: 86 }),
  prune(), dedup()
);
console.log('triangles after', tris());
const scene = doc.getRoot().getDefaultScene() || doc.getRoot().listScenes()[0];
const b = getBounds(scene);
const s = width / (b.max[0] - b.min[0]);
const wrap = doc.createNode('dish');
for (const n of scene.listChildren()) { scene.removeChild(n); wrap.addChild(n); }
scene.addChild(wrap);
wrap.setScale([s, s, s]).setTranslation([-(b.min[0] + b.max[0]) / 2 * s, -b.min[1] * s, -(b.min[2] + b.max[2]) / 2 * s]);
const nb = getBounds(scene);
console.log('real size (cm): W', ((nb.max[0]-nb.min[0])*100).toFixed(1), 'H', ((nb.max[1]-nb.min[1])*100).toFixed(1), 'D', ((nb.max[2]-nb.min[2])*100).toFixed(1), ' floor y', nb.min[1].toFixed(4));
await io.write(out, doc);
