// usage: node record.mjs <agent> <outName> "message 1" ["message 2" ...]
// Records the real OpenClaw Control UI (new session, typed prompts, full replies) to ../ui/<outName>.webm
import { chromium } from 'playwright';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const [agent, outName, ...messages] = process.argv.slice(2);
const outDir = path.resolve('../ui');
fs.mkdirSync(outDir, { recursive: true });
const d = JSON.parse(execFileSync('openclaw', ['dashboard', '--json', '--no-open'], { encoding: 'utf8' }));
const browser = await chromium.launch({ executablePath: process.env.HOME + '/.cache/ms-playwright/chromium-1234/chrome-linux64/chrome' });
const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1,
  recordVideo: { dir: outDir, size: { width: 1600, height: 900 } } });
const page = await ctx.newPage();
const marks = [];
const t0 = Date.now();
const mark = (label) => { marks.push({ t: (Date.now() - t0) / 1000, label }); console.log(`[${((Date.now() - t0) / 1000).toFixed(1)}s] ${label}`); };

await page.goto(d.browserUrl);
await page.waitForTimeout(3000);
await page.goto(`http://127.0.0.1:18789/chat/${agent}`);
await page.waitForTimeout(3000);
await page.getByRole('button', { name: 'New session' }).first().click().catch(() => {});
await page.waitForTimeout(2500);
// Fresh conversation: OpenClaw's /new resets the session (cut out of the edit).
{
  const box = page.getByRole('textbox').last();
  await box.click();
  await page.keyboard.type('/new');
  await page.keyboard.press('Enter');
  await page.waitForTimeout(12000);
}
mark('ready');

const transcript = () => page.evaluate(() => document.querySelector('main')?.innerText || document.body.innerText);
for (const msg of messages) {
  const box = page.getByRole('textbox').last();
  await box.click();
  await page.keyboard.type(msg, { delay: 35 });
  await page.waitForTimeout(600);
  await page.keyboard.press('Enter');
  mark(`sent: ${msg}`);
  // Done = transcript stable for 25 s after it started changing (max 12 min).
  let last = await transcript(), stableSince = Date.now(), changed = false;
  const deadline = Date.now() + 12 * 60 * 1000;
  while (Date.now() < deadline) {
    await page.waitForTimeout(2000);
    const now = await transcript();
    if (now !== last) { last = now; stableSince = Date.now(); changed = true; }
    if (changed && Date.now() - stableSince > 25000) break;
  }
  mark('reply done');
  await page.waitForTimeout(3000);
}
await page.screenshot({ path: `${outDir}/${outName}-final.png` });
const video = page.video();
await ctx.close();
await video.saveAs(`${outDir}/${outName}.webm`);
await video.delete();
fs.writeFileSync(`${outDir}/${outName}.marks.json`, JSON.stringify(marks, null, 1));
fs.writeFileSync(`${outDir}/${outName}.transcript.txt`, '(see final screenshot)');
await browser.close();
console.log('saved', `${outDir}/${outName}.webm`);
