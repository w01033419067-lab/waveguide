// 사용설명서 점검: node _tools/manual/qa.mjs [스크린샷 폴더] [검사할 폴더, 기본 preview]
// 모든 페이지를 여러 폭과 좁은 창으로 열어 가로 넘침·깨진 그림·스크립트 오류를 찾고, 검색·복사를 시험한다.
import fs from 'fs'; import path from 'path';
let chromium; try { ({ chromium } = await import('playwright')); } catch { ({ chromium } = await import('/opt/node22/lib/node_modules/playwright/index.mjs')); }
const dir = path.resolve(process.argv[3] || 'preview'), shots = process.argv[2], bad = [];
const files = fs.readdirSync(dir).filter(f => f.endsWith('.html') && f !== 'demo.html');
const b = await chromium.launch();
await Promise.all([[1366, ''], [800, ''], [390, ''], [420, '?view=panel']].map(async ([w, qs]) => {
  const c = await b.newContext({ viewport: { width: w, height: 850 }, reducedMotion: 'reduce', permissions: ['clipboard-read', 'clipboard-write'] });
  const p = await c.newPage(); let at = '';
  p.on('pageerror', e => bad.push(`${at} 오류 ${e.message}`));
  for (const f of files) {
    at = `${f}${qs} ${w}px`;
    await p.goto('file://' + dir + '/' + f + qs); await p.waitForTimeout(80);
    const r = await p.evaluate(() => ({ over: document.documentElement.scrollWidth > innerWidth + 1, img: [...document.images].filter(i => !i.naturalWidth).length }));
    if (r.over) bad.push(at + ' 가로 넘침'); if (r.img) bad.push(at + ' 깨진 그림');
    if (shots) await p.screenshot({ path: `${shots}/${f.replace('.html', '')}-${qs ? 'panel' : w}.png`, fullPage: true });
  }
  if (w === 1366) {
    for (const [h, u] of [['#/i2', 'history.html#which'], ['#s0', 'manual.html#map'], ['#/fq', 'messages.html']]) {
      await p.goto('about:blank'); await p.goto('file://' + dir + '/index.html' + h); await p.waitForTimeout(250);
      if (!p.url().endsWith(u)) bad.push('예전 주소 연결 실패: ' + h);
    }
    await p.goto('file://' + dir + '/forms.html');
    for (const el of await p.$$('.copy')) {
      await el.click(); const got = await p.evaluate(() => navigator.clipboard.readText()), want = await el.evaluate(e => e.nextElementSibling.value);
      if (!want || got !== want) bad.push('복사 내용 다름');
    }
    for (const [q, u] of [['주민번호 못읽음', 'auto.html'], ['가족동판', 'usim.html'], ['당일', 'pay.html'], ['삼성물류', 'forms.html'], ['이메일', 'manual.html']]) {
      await p.goto('file://' + dir + '/index.html'); await p.fill('#q', q);
      const hrefs = await p.$$eval('#res a', a => a.map(x => x.getAttribute('href')));
      console.log('검색', q, '→', hrefs.slice(0, 3).join(' '));
      if (!hrefs.some(h => h.startsWith(u))) bad.push('검색 실패: ' + q);
      await p.press('#q', 'Enter'); await p.waitForURL(/#/);
    }
  }
}));
await b.close();
console.log(bad.length ? bad.join('\n') : `이상 없음 (${files.length}장 × 4가지 폭)`); process.exit(bad.length ? 1 : 0);
