// node render.cjs W H in1.html out1.png [in2.html out2.png ...]
const { chromium } = require('playwright');
(async () => {
  const [w, h, s, ...pairs] = process.argv.slice(2);
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +s });
  for (let i = 0; i < pairs.length; i += 2) {
    await pg.goto('file://' + pairs[i]);
    await pg.evaluate(() => document.fonts.ready);
    await pg.waitForTimeout(150);
    await pg.screenshot({ path: pairs[i + 1] });
  }
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
