// Displayed figures against scenario.csv, for every event and policy pair on the default design and two
// other designs. The page's own formatter output is compared with the CSV value formatted the same way.
// Usage: node tools/verify_html.cjs <release dir>
const fs = require('fs'); const path = require('path'); const { chromium } = require('playwright');
const rel = process.argv[2];
const lines = fs.readFileSync(path.join(rel, 'scenario.csv'), 'utf8').trim().split('\n');
const hdr = lines[0].split(','); const rows = lines.slice(1).map(l => Object.fromEntries(l.split(',').map((v, i) => [hdr[i], v])));
const idx = Object.fromEntries(rows.map(r => [`${r.event}|${r.policy}|${r.accom_paths}|${r.payer}`, r]));
const fmtN = n => n === '' ? 'n/a' : Number(n).toLocaleString('en-AU');
function fmtAUD(c){ if(c==='') return 'n/a'; c=Number(c); const a=Math.abs(c)/100, s=c<0?'-':''; if(a>=1e6) return s+'$'+(a/1e6).toFixed(2)+'m'; return s+'$'+Math.round(a).toLocaleString('en-AU'); }
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + path.resolve(rel, 'Tenara-Lismore-simulator.html'));
  const D = await p.evaluate(() => ({ rows: D.summary_rows }));
  let checked = 0, bad = [];
  const designs = [['all', 'insurer'], ['rebuild_relocate', 'lender'], ['all', 'household']];
  for (const ev of ['F10', 'F100', 'F200', 'REPLAY']) for (const [acc, pay] of designs) for (const [pa, pb] of [['baseline', 'optout'], ['optin', 'optin_as'], ['hardship', 'optin']]) {
    await p.selectOption('#ev', ev); await p.selectOption('#acc', acc); await p.selectOption('#pay', pay);
    await p.selectOption('#pa', pa); await p.selectOption('#pb', pb);
    const cells = await p.$$eval('#sum tbody tr', trs => trs.map(tr => [...tr.children].map(td => td.childNodes[0] ? td.childNodes[0].textContent.trim() : '')));
    D.rows.forEach(([k, lab, unit], i) => {
      for (const [col, pol] of [[1, pa], [2, pb]]) {
        const want = unit === 'aud' ? fmtAUD(idx[`${ev}|${pol}|${acc}|${pay}`][k]) : fmtN(idx[`${ev}|${pol}|${acc}|${pay}`][k]);
        checked++; if (cells[i][col] !== want) bad.push([ev, acc, pay, pol, k, cells[i][col], want]);
      }
    });
  }
  console.log(JSON.stringify({ checked, mismatches: bad.length, sample: bad.slice(0, 5), errs }));
  await b.close(); process.exit(bad.length || errs.length ? 1 : 0);
})();
