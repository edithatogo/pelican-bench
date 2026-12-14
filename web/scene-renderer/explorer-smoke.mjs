// Reuse the locked Playwright installation; no hosted service or provider is contacted.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {createServer} from 'node:http';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {chromium} from 'playwright';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const output = join(root, 'artifacts/explorer-smoke');
mkdirSync(output, {recursive: true});
const canonical = execFileSync('python', ['-c', [
  'from pathlib import Path',
  'from pelicanbench.explorer import evaluate',
  'print(evaluate(Path("benchmark/fixtures/svg/pelican-bicycle-valid.svg").read_text(encoding="utf-8"))[1])',
].join('\n')], {cwd: root, encoding: 'utf8', timeout: 30_000});
const card = JSON.parse(canonical);
writeFileSync(join(output, 'scorecard.json'), canonical);
const literalTask = '<img src=x onerror="globalThis.injected=true">';
const results = [
  {trial: {task_id: card.task_id, model_id: 'fixture/scored', status: 'success'}, scorecard: card},
  {trial: {task_id: literalTask, model_id: 'fixture/failed', status: 'generation-failed'}, scorecard: null},
];
writeFileSync(join(output, 'results.jsonl'), results.map(JSON.stringify).join('\n') + '\n');
const assets = new Map([
  ['/', ['index.html', 'text/html']],
  ['/index.html', ['index.html', 'text/html']],
  ['/explorer.mjs', ['explorer.mjs', 'text/javascript']],
  ['/styles.css', ['styles.css', 'text/css']],
]);
const server = createServer((request, response) => {
  const asset = assets.get(request.url);
  if (!asset) { response.writeHead(404).end(); return; }
  response.writeHead(200, {'Content-Type': `${asset[1]}; charset=utf-8`});
  response.end(readFileSync(join(root, 'hf/space', asset[0])));
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const origin = `http://127.0.0.1:${server.address().port}`;
let browser;
try {
  browser = await chromium.launch({headless: true});
  const page = await browser.newPage({viewport: {width: 1280, height: 900}});
  const errors = [], requests = [], unexpected = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/*', route => {
    const url = route.request().url();
    requests.push(url);
    if (!url.startsWith(`${origin}/`)) { unexpected.push(url); return route.abort(); }
    return route.continue();
  });
  await page.goto(origin, {waitUntil: 'networkidle'});
  assert.equal(await page.locator('#count').textContent(), 'No artifacts loaded.');
  await page.locator('#files').setInputFiles(join(output, 'scorecard.json'));
  await page.waitForFunction(() => document.getElementById('count').textContent.startsWith('1 of 1'));
  await page.locator('#files').setInputFiles(join(output, 'results.jsonl'));
  await page.waitForFunction(() => document.getElementById('count').textContent.startsWith('2 of 2'));
  assert.match(await page.locator('#count').textContent(), /1 unscored trials retained/);
  assert.equal(await page.locator('#records tr').count(), 2);
  assert.equal(await page.locator('#records img').count(), 0);
  assert.equal(await page.evaluate(() => globalThis.injected), undefined);
  await page.locator('#model').selectOption('fixture/failed');
  assert.equal(await page.locator('#records tr').count(), 1);
  assert.equal(await page.locator('#records td').first().textContent(), literalTask);
  await page.getByRole('button', {name: `Inspect ${literalTask} from fixture/failed`}).click();
  assert.deepEqual(JSON.parse(await page.locator('#details').textContent()), results[1]);
  assert.equal(await page.locator('#details-heading').evaluate(node => node === document.activeElement), true);
  await page.locator('#model').selectOption('');
  await page.locator('#outcome').selectOption('unscored');
  assert.equal(await page.locator('#records tr').count(), 1);
  await page.locator('#outcome').selectOption('');
  await page.locator('#query').fill('fixture/scored');
  assert.equal(await page.locator('#records tr').count(), 1);
  await page.locator('#query').fill('');
  await page.locator('#files').setInputFiles({name: 'invalid.json', mimeType: 'application/json', buffer: Buffer.from('{}')});
  await page.waitForFunction(() => document.getElementById('error').textContent.startsWith('Import rejected'));
  assert.equal(await page.locator('#records tr').count(), 2);
  for (const [name, width, height] of [['desktop', 1280, 900], ['mobile', 390, 844]]) {
    await page.setViewportSize({width, height});
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
    assert.equal(await page.locator('#records button').evaluateAll(buttons => buttons.every(button => {
      const range = document.createRange();
      range.selectNodeContents(button);
      const rectangles = [...range.getClientRects()];
      return rectangles.length === 1 && rectangles[0].width <= button.clientWidth
        && button.scrollWidth <= button.clientWidth;
    })), true, `Inspect labels must stay on one unclipped line at ${width}px`);
    if (width === 390) {
      assert.equal(await page.locator('.table-scroll').evaluate(node => node.scrollWidth > node.clientWidth), true);
      await page.locator('#records button').first().scrollIntoViewIfNeeded();
    }
    await page.screenshot({path: join(output, `${name}.png`), fullPage: true});
  }
  await page.getByRole('button', {name: 'Clear view'}).click();
  assert.equal(await page.locator('#count').textContent(), 'No artifacts loaded.');
  assert.equal(await page.locator('#records tr').count(), 0);
  assert.deepEqual(errors, []);
  assert.deepEqual(unexpected, []);
  const report = {status: 'passed', evidence_level: 'E2', empirical_release_claim_permitted: false,
    browser: await browser.version(), requests, checks: [
      'canonical scorecard and scored/unscored runner imports', 'model/outcome/query filters',
      'literal HTML-safe identity and original JSON', 'inspection focus',
      'invalid import preserves previous rows', '390px contained horizontal scrolling',
      'single-line unclipped Inspect labels at desktop/mobile widths', 'clear view',
      'no page errors or external page requests',
    ]};
  writeFileSync(join(output, 'report.json'), JSON.stringify(report, null, 2) + '\n');
  console.log('STATIC_EXPLORER_BROWSER_OK');
} finally {
  if (browser) await browser.close();
  await new Promise(resolve => server.close(resolve));
}
