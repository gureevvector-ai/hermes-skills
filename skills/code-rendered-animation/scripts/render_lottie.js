// Render a Lottie file to PNG frames with Skia's Skottie (canvaskit-wasm), no browser needed.
// deps: npm i canvaskit-wasm   (Skottie only exists in the 'full' build)
// usage: node render_lottie.js <lottie.json> <outDir> <width> <height> [frames] [transparent]
const fs = require('fs');
const path = require('path');
const _ck = require('canvaskit-wasm/full');
const CanvasKitInit = _ck.default || _ck;

(async () => {
  const [, , lottiePath, outDir, wArg, hArg, framesArg, bgArg] = process.argv;
  if (!lottiePath || !outDir) { console.error('usage: node render_lottie.js <lottie.json> <outDir> <w> <h> [frames] [transparent]'); process.exit(64); }
  const W = parseInt(wArg || '1080', 10);
  const H = parseInt(hArg || '360', 10);
  const CK = await CanvasKitInit({
    locateFile: (f) => path.join(__dirname, 'node_modules/canvaskit-wasm/bin/full', f),
  });
  const json = fs.readFileSync(lottiePath, 'utf8');
  const anim = CK.MakeManagedAnimation(json, {});
  if (!anim) { console.error('MakeManagedAnimation failed'); process.exit(2); }
  const fps = anim.fps();
  const dur = anim.duration(); // seconds
  const total = framesArg ? parseInt(framesArg, 10) : Math.round(dur * fps);
  fs.mkdirSync(outDir, { recursive: true });
  const surface = CK.MakeSurface(W, H);
  const canvas = surface.getCanvas();
  const bg = bgArg === 'transparent' ? CK.TRANSPARENT : CK.Color(255, 255, 255, 1);
  for (let i = 0; i < total; i++) {
    canvas.clear(bg);
    anim.seekFrame(i);
    anim.render(canvas, CK.LTRBRect(0, 0, W, H));
    surface.flush();
    const img = surface.makeImageSnapshot();
    const png = img.encodeToBytes();
    fs.writeFileSync(path.join(outDir, String(i).padStart(4, '0') + '.png'), Buffer.from(png));
    img.delete();
  }
  console.log(JSON.stringify({ frames: total, fps, duration: dur }));
  anim.delete(); surface.delete();
})();
