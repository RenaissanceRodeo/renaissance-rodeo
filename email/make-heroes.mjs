import { chromium } from '/home/ubuntu/.openclaw/workspace/trips/node_modules/playwright/index.mjs';
import fs from 'fs';
const D = '/tmp/claude-1000/s/841455985362/scratchpad/em2';
const H = JSON.parse(fs.readFileSync(D + '/heroes.json'));
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1200, height: 800 } });
for (const [out, img, k, n, top] of H) {
  const q = new URLSearchParams({ img: `h-${img}.jpg`, k, n, top: String(top) });
  await p.goto(`file://${D}/hero.html?${q}`); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(150);
  await p.screenshot({ path: `${D}/out/${out.replace('.jpg', '.png')}` });
}
await b.close();
