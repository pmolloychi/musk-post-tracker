const { chromium } = require('playwright');
const fs = require('fs');
// Usage: node one_word/render.js out/one_word.json out/shots [concurrency]
// Screenshots X's own embed of each post at 2x, with the parent thread hidden. Re-run to retry failures; done posts are skipped.
const [idsPath, outDir, concStr] = process.argv.slice(2);
fs.mkdirSync(outDir, { recursive: true });
const ids = JSON.parse(fs.readFileSync(idsPath)).map(r => r.post_id);
const CONC = parseInt(concStr || '6');
const metaPath = `${outDir}/meta.jsonl`;
const done = new Set();
if (fs.existsSync(metaPath)) for (const l of fs.readFileSync(metaPath, 'utf8').split('\n')) if (l) { const m = JSON.parse(l); if (m.ok) done.add(m.id); }
const todo = ids.filter(id => !done.has(id));
console.log(`todo ${todo.length} of ${ids.length}`);
(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 600, height: 2400 }, deviceScaleFactor: 2, timezoneId: 'America/Chicago', locale: 'en-US' });
  let i = 0, n = 0, fails = 0;
  async function one(id) {
    for (let attempt = 1; attempt <= 3; attempt++) {
      const page = await ctx.newPage();
      try {
        await page.goto(`https://platform.twitter.com/embed/Tweet.html?id=${id}&theme=light&dnt=true&hideThread=true`, { waitUntil: 'networkidle', timeout: 45000 });
        const art = page.locator('article').first();
        await art.waitFor({ timeout: 15000 });
        await page.evaluate(async () => { await Promise.all([...document.images].map(im => im.complete ? 0 : new Promise(r => { im.onload = im.onerror = r; setTimeout(r, 8000); }))); });
        await page.waitForTimeout(300);
        const box = await art.boundingBox();
        await art.screenshot({ path: `${outDir}/${id}.png` });
        fs.appendFileSync(metaPath, JSON.stringify({ id, ok: true, w: box.width, h: box.height }) + '\n');
        await page.close();
        return;
      } catch (e) {
        const body = (await page.content().catch(() => '')).slice(0, 300).replace(/\s+/g, ' ');
        await page.close();
        if (attempt === 3) { fails++; fs.appendFileSync(metaPath, JSON.stringify({ id, ok: false, err: String(e).slice(0, 200), body }) + '\n'); }
        else await new Promise(r => setTimeout(r, 3000 * attempt));
      }
    }
  }
  async function worker() { while (i < todo.length) { const id = todo[i++]; await one(id); n++; if (n % 100 === 0) console.log(new Date().toISOString(), `${n}/${todo.length} fails=${fails}`); } }
  await Promise.all(Array.from({ length: CONC }, worker));
  console.log('DONE', n, 'fails', fails);
  await browser.close();
})();
