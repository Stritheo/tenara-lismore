// Interaction check: select controls, click a home, keyboard, then screenshot the household panel.
const { chromium } = require('playwright');
(async () => {
  const [html, outdir] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type()==='error') errs.push(m.text()); });
  await p.goto('file://' + html);
  await p.click('#jExit'); await p.waitForTimeout(300);
  await p.evaluate(() => document.getElementById('hh').scrollIntoView());
  await p.screenshot({ path: outdir + '/exit.png' });
  await p.click('#jRepair'); await p.waitForTimeout(300);
  await p.evaluate(() => document.getElementById('hh').scrollIntoView());
  await p.screenshot({ path: outdir + '/repair.png' });
  await p.selectOption('#ev', 'F100'); await p.click('#vDiff'); await p.waitForTimeout(300);
  await p.evaluate(() => document.querySelector('aside').scrollTop = 0);
  await p.screenshot({ path: outdir + '/diff.png' });
  await p.focus('#map'); for (let i = 0; i < 3; i++) await p.keyboard.press('ArrowRight'); await p.keyboard.press('Enter');
  const hh = await p.textContent('#hh h2');
  console.log(JSON.stringify({ errs, keyboardSelected: hh }));
  await b.close();
})();
