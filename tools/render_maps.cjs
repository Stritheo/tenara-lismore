// Static map PNGs from the offline HTML (file://). Usage: node tools/render_maps.cjs <html> <outdir>
const { chromium } = require('playwright');
(async () => {
  const [html, outdir] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 2 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  const shots = [
    ['map-F10-exposure', 'ev=F10&view=exp'], ['map-F100-exposure', 'ev=F100&view=exp'],
    ['map-F200-exposure', 'ev=F200&view=exp'], ['map-REPLAY-exposure', 'ev=REPLAY&view=exp'],
    ['map-REPLAY-diff-baseline-optout', 'ev=REPLAY&pa=baseline&pb=optout&view=diff&others=0'],
    ['map-REPLAY-diff-optin-optout', 'ev=REPLAY&pa=optin&pb=optout&view=diff&others=0'],
  ];
  for (const [name, h] of shots) {
    await p.goto('about:blank'); await p.goto('file://' + html + '#' + h); await p.waitForTimeout(600);
    await (await p.$('#mapwrap')).screenshot({ path: `${outdir}/${name}.png` });
  }
  console.log(JSON.stringify({ errs, n: shots.length }));
  await b.close();
})();
