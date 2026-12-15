// Reuse the locked Playwright installation; no hosted service or provider is contacted.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdirSync, mkdtempSync, readFileSync, writeFileSync, unlinkSync} from 'node:fs';
import {createServer} from 'node:http';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {chromium} from 'playwright';
import {MAX_BYTES, MAX_RECORDS, parseRecords, filterRecords} from '../../hf/space/explorer.mjs';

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
const maximumRecords = Array.from({length: MAX_RECORDS}, (_, index) => ({
  trial: {task_id: `fixture/task-${index}`, model_id: `fixture/model-${index % 5}`, status: 'generation-failed'},
  scorecard: null,
}));
const maximumSource = JSON.stringify(maximumRecords);
const parseFilterMilliseconds = [];
for (let run = 0; run < 20; run++) {
  const started = performance.now();
  const parsed = parseRecords(maximumSource);
  assert.equal(parsed.length, MAX_RECORDS);
  assert.equal(filterRecords(parsed, {model: 'fixture/model-3', outcome: 'unscored'}).length, 200);
  parseFilterMilliseconds.push(performance.now() - started);
}
assert.ok(Math.max(...parseFilterMilliseconds) < 2000, 'Maximum-record parsing/filtering exceeded the declared 2 s runtime budget.');
let random = 0x50454c49;
const randomIndex = limit => {
  random ^= random << 13; random ^= random >>> 17; random ^= random << 5;
  return (random >>> 0) % limit;
};
const tokens = ['{', '}', '[', ']', '"', '\\', '\n', '<', '0', '*'];
const mutationSource = JSON.stringify(results[0]);
let accepted = 0, rejected = 0;
for (let index = 0; index < 256; index++) {
  const position = randomIndex(mutationSource.length);
  const mutant = mutationSource.slice(0, position) + tokens[randomIndex(tokens.length)] + mutationSource.slice(position + 1);
  let parsed;
  try { parsed = parseRecords(mutant); } catch { rejected++; continue; }
  accepted++;
  for (const row of parsed) assert.deepEqual(JSON.parse(JSON.stringify(row.original, null, 2)), row.original);
}
assert.ok(accepted > 0 && rejected > 0, 'The seeded mutation campaign must exercise acceptance and rejection.');
const sourceFiles = new Map(['README.md', 'index.html', 'explorer.mjs', 'styles.css']
  .map(name => [name, readFileSync(join(root, 'hf/space', name))]));
const sha256 = data => createHash('sha256').update(data).digest('hex');
const recoveryDirectory = mkdtempSync(join(output, 'recovered-'));
for (const [name, bytes] of sourceFiles) writeFileSync(join(recoveryDirectory, name), bytes);
writeFileSync(join(recoveryDirectory, 'explorer.mjs'), '// synthetic local corruption\n');
unlinkSync(join(recoveryDirectory, 'styles.css'));
const recoveryFailures = [];
for (const [name, bytes] of sourceFiles) {
  try {
    if (sha256(readFileSync(join(recoveryDirectory, name))) !== sha256(bytes)) recoveryFailures.push(`changed:${name}`);
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    recoveryFailures.push(`missing:${name}`);
  }
}
assert.deepEqual(recoveryFailures, ['changed:explorer.mjs', 'missing:styles.css']);
for (const [name, bytes] of sourceFiles) writeFileSync(join(recoveryDirectory, name), bytes);
for (const [name, bytes] of sourceFiles) assert.equal(sha256(readFileSync(join(recoveryDirectory, name))), sha256(bytes));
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
  response.end(readFileSync(join(recoveryDirectory, asset[0])));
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
  const browserMilliseconds = {};
  let started = performance.now();
  await page.locator('#files').setInputFiles({name: 'maximum-records.json', mimeType: 'application/json', buffer: Buffer.from(maximumSource)});
  await page.waitForFunction(() => document.querySelectorAll('#records tr').length === 1000);
  browserMilliseconds.maximumRecordImport = performance.now() - started;
  started = performance.now();
  await page.locator('#model').selectOption('fixture/model-3');
  assert.equal(await page.locator('#records tr').count(), 200);
  browserMilliseconds.maximumRecordFilter = performance.now() - started;
  const nearByteLimit = {...card, notes: 'x'.repeat(1_900_000)};
  const largeSource = JSON.stringify(nearByteLimit);
  assert.ok(Buffer.byteLength(largeSource) < MAX_BYTES);
  await page.locator('#files').setInputFiles({name: 'near-byte-limit.json', mimeType: 'application/json', buffer: Buffer.from(largeSource)});
  await page.waitForFunction(() => document.querySelectorAll('#records tr').length === 1);
  started = performance.now();
  await page.locator('#records button').click();
  await page.waitForFunction(() => document.getElementById('details').textContent.length > 1_900_000);
  browserMilliseconds.nearByteLimitInspect = performance.now() - started;
  assert.deepEqual(JSON.parse(await page.locator('#details').textContent()), nearByteLimit);
  assert.ok(Object.values(browserMilliseconds).every(value => value < 5000), 'Browser operation exceeded the declared 5 s runtime budget.');
  await page.locator('#files').setInputFiles(join(output, 'results.jsonl'));
  await page.waitForFunction(() => document.getElementById('count').textContent.startsWith('2 of 2'));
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
  const previousDetails = await page.locator('#details').textContent();
  const nested = JSON.stringify({...card, metadata: null}).replace('"metadata":null',
    '"metadata":' + '['.repeat(15_000) + '0' + ']'.repeat(15_000));
  for (const [name, source, rejected] of [
    ['deep.json', nested, 'depth'],
    ['wide.json', JSON.stringify({...card, metadata: Array(100_001).fill(null)}), 'node'],
  ]) {
    await page.locator('#files').setInputFiles({name, mimeType: 'application/json', buffer: Buffer.from(source)});
    await page.waitForFunction(kind => document.getElementById('error').textContent.includes(`JSON ${kind} limit`), rejected);
    assert.equal(await page.locator('#records tr').count(), 2);
    assert.equal(await page.locator('#details').textContent(), previousDetails);
  }
  await page.getByRole('button', {name: `Inspect ${literalTask} from fixture/failed`}).click();
  assert.deepEqual(JSON.parse(await page.locator('#details').textContent()), results[1]);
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
    browser: await browser.version(), node: process.version, requests,
    source_files: Object.fromEntries([...sourceFiles].map(([name, bytes]) => [name, {bytes: bytes.length, sha256: sha256(bytes)}])),
    resource_checks: {node_parse_filter_runs: parseFilterMilliseconds, node_budget_ms: 2000,
      browser_operations_ms: browserMilliseconds, browser_budget_ms: 5000,
      maximum_records: maximumRecords.length, near_byte_limit_bytes: Buffer.byteLength(largeSource)},
    mutation_campaign: {seed: '0x50454c49', cases: 256, accepted, rejected, accepted_serialization_failures: 0},
    recovery: {scope: 'offline-current-payload-restoration', detected: recoveryFailures,
      restored_files: sourceFiles.size, restored_hashes_match: true, browser_checks_use_restored_payload: true,
      remote_rollback_performed: false},
    human_usability_evidence: false, publication_performed: false, checks: [
      'canonical scorecard and scored/unscored runner imports', 'model/outcome/query filters',
      'literal HTML-safe identity and original JSON', 'inspection focus',
      'invalid import preserves previous rows', 'deep/node-heavy imports preserve rows and inspected JSON',
      'maximum-record and near-byte-limit operation budgets', 'seeded bounded JSON mutations',
      'changed/missing static payload detected and exact offline recovery replayed',
      '390px contained horizontal scrolling',
      'single-line unclipped Inspect labels at desktop/mobile widths', 'clear view',
      'no page errors or external page requests',
    ]};
  writeFileSync(join(output, 'report.json'), JSON.stringify(report, null, 2) + '\n');
  console.log('STATIC_EXPLORER_BROWSER_OK');
} finally {
  if (browser) await browser.close();
  await new Promise(resolve => server.close(resolve));
}
