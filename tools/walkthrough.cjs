// Records a short offline walkthrough of the HTML (Playwright video, WebM), converted to H.264 MP4 by ffmpeg.
// Usage: node tools/walkthrough.cjs <html> <outdir>
const { chromium } = require('playwright');
(async () => {
  const [html, outdir] = process.argv.slice(2);
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1600, height: 900 }, recordVideo: { dir: outdir, size: { width: 1600, height: 900 } } });
  const p = await ctx.newPage(); const w = ms => p.waitForTimeout(ms);
  await p.goto('file://' + html + '#ev=F10&pa=baseline&pb=optout'); await w(2500);
  for (const ev of ['F100', 'F200', 'REPLAY']) { await p.selectOption('#ev', ev); await w(2200); }
  await p.click('#vDiff'); await w(3000);
  await p.click('#jRepair'); await w(1000); await p.evaluate(() => document.getElementById('hh').scrollIntoView({behavior:'smooth'})); await w(4500);
  await p.click('#jExit'); await w(1000); await p.evaluate(() => document.getElementById('hh').scrollIntoView({behavior:'smooth'})); await w(5000);
  await p.evaluate(() => document.querySelector('aside').scrollTo({top:0,behavior:'smooth'})); await w(1500);
  await p.selectOption('#pa', 'optin'); await w(2500);
  await p.selectOption('#pay', 'lender'); await w(2500);
  await p.click('#vExp'); await w(1500);
  await ctx.close(); const v = await p.video().path(); console.log(v); await b.close();
})();
