// Screenshot and console check of the offline HTML (file://, no server). Usage: node tools/shot.mjs <html> <outdir> [hash...]
const { chromium } = require('playwright');
(async () => {
  const [html, outdir, ...hashes] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  const errs = [];
  p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errs.push(m.text()); });
  p.on('pageerror', e => errs.push(String(e)));
  p.on('request', r => { if (!r.url().startsWith('file:') && !r.url().startsWith('data:')) errs.push('NETWORK ' + r.url()); });
  for (const [i, h] of (hashes.length ? hashes : ['']).entries()) {
    await p.goto('about:blank'); await p.goto('file://' + html + (h ? '#' + h : ''));
    await p.waitForTimeout(600);
    await p.screenshot({ path: `${outdir}/shot-${i}.png` });
  }
  console.log(JSON.stringify({ errors: errs }));
  await b.close();
})();
