// Render every <section class="slide"> in the given HTML files to a
// 1080 × 1440 PNG in out/.  Usage: node render.js next-post.html slides.html
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const files = process.argv.slice(2);
  if (!files.length) { console.error('usage: node render.js <file.html> [...]'); process.exit(1); }
  const outDir = path.join(__dirname, 'out');
  fs.mkdirSync(outDir, { recursive: true });

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 1600 }, deviceScaleFactor: 1 });

  for (const file of files) {
    await page.goto('file://' + path.resolve(file));
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(() => (window.RELAYOUT || []).forEach(f => f()));
    await page.waitForLoadState('networkidle');
    const base = path.basename(file, '.html');
    const slides = page.locator('section.slide');
    const n = await slides.count();
    for (let i = 0; i < n; i++) {
      const id = await slides.nth(i).getAttribute('id');
      // animated slides: capture their final state
      await page.evaluate(i => window.SEEK && window.SEEK[i] && window.SEEK[i](window.DURATION[i]), id);
      const name = `${base}-${String(i + 1).padStart(2, '0')}${id ? '-' + id : ''}.png`;
      await slides.nth(i).screenshot({ path: path.join(outDir, name) });
      console.log('wrote out/' + name);
    }
  }
  await browser.close();
})();
