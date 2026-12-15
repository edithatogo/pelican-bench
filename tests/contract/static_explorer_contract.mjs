import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {MAX_BYTES, MAX_RECORDS, MAX_DEPTH, MAX_NODES, parseRecords, filterRecords} from '../../hf/space/explorer.mjs';

// This is an actual canonical fixture scorecard supplied by the Python check.
const card = JSON.parse(readFileSync(process.argv[2], 'utf8'));
assert.equal(parseRecords(JSON.stringify(card))[0].original.aggregate, card.aggregate);
const scored = {scorecard: card, trial: {task_id: card.task_id, model_id: 'model/a', status: 'success'}};
const failed = {scorecard: null, trial: {task_id: 'task/failed', model_id: 'model/b', status: 'generation-failed'}};
const source = `${JSON.stringify(scored)}\n\n${JSON.stringify(failed)}\n`;
const records = parseRecords(source);
assert.equal(records.length, 2);
assert.equal(records[1].outcome, 'unscored');
assert.equal(filterRecords(records, {outcome: 'unscored'})[0].modelId, 'model/b');
assert.equal(filterRecords(records, {query: 'MODEL/A', model: 'model/a', outcome: 'failed'}).length, 1);
assert.equal(filterRecords(records, {query: 'missing'}).length, 0);
assert.deepEqual(parseRecords(JSON.stringify([scored, failed])), records);

const hostile = {...card, task_id: '<img src=x onerror="globalThis.executed=true">'};
assert.equal(parseRecords(JSON.stringify(hostile))[0].taskId, hostile.task_id);
assert.equal(globalThis.executed, undefined);
for (const source of ['', '[]', '{}', 'null', 'false', '[', `${JSON.stringify(card)}\n{"bad":`,
  JSON.stringify({...card, valid: 'false'}), JSON.stringify({...card, aggregate: '1'}),
  JSON.stringify({...card, aggregate: 1.01}), JSON.stringify({...card, evidence_level: ['E3']}),
  JSON.stringify({...card, critical_gates: {safe: 'true'}}),
  JSON.stringify({...failed, trial: {task_id: 'task/failed'}}),
  JSON.stringify({...scored, trial: {...scored.trial, task_id: 'wrong-task'}}),
  ' '.repeat(MAX_BYTES + 1)]) {
  assert.throws(() => parseRecords(source));
}
assert.throws(() => parseRecords(JSON.stringify(Array(MAX_RECORDS + 1).fill(failed))), /records/);
const nested = JSON.stringify({...card, metadata: null}).replace('"metadata":null',
  '"metadata":' + '['.repeat(15_000) + '0' + ']'.repeat(15_000));
assert.ok(Buffer.byteLength(nested) < MAX_BYTES);
assert.throws(() => parseRecords(nested), /depth/, 'Deep metadata must be rejected before Inspect serializes it.');
const expanded = JSON.stringify({...card, metadata: Array(MAX_NODES + 1).fill(null)});
assert.ok(Buffer.byteLength(expanded) < MAX_BYTES);
assert.throws(() => parseRecords(expanded), /node/, 'Small byte payloads may still exceed the node budget.');
let boundary = 0;
for (let depth = 0; depth < MAX_DEPTH - 2; depth++) boundary = [boundary];
const nestedBoundary = {...card, metadata: boundary};
assert.deepEqual(JSON.parse(JSON.stringify(parseRecords(JSON.stringify(nestedBoundary))[0].original, null, 2)), nestedBoundary);
assert.throws(() => parseRecords(JSON.stringify({...card, metadata: [boundary]})), /depth/);
assert.equal(parseRecords(JSON.stringify(Array(MAX_RECORDS).fill(failed))).length, MAX_RECORDS);
assert.equal(records.length, 2, 'Rejected imports must not mutate the accepted records.');
console.log('STATIC_EXPLORER_CONTRACT_OK');
