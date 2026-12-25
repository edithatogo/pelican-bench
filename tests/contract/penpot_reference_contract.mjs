// Mock API contracts only. These tests do not qualify a live Penpot application.
import assert from 'node:assert/strict';
import test from 'node:test';
import {createReference, editReference, inspectReference, createPrototypeReference,
  inspectPrototypeReference} from '../../adapters/penpot/qualification/reference.mjs';

function fixture() {
  const shapes = new Map();
  let count = 0;
  const effects = {exports: 0, transactions: 0, saves: 0};
  const make = (type) => {
    const shape = {id: `shape-${count++}`, type, name: '', parent: null, children: [],
      x: 0, y: 0, width: 0, height: 0, fills: [], strokes: [], interactions: [],
      addInteraction(trigger, action, delay) { this.interactions.push({trigger, action, delay}); },
      resize(width, height) { this.width = width; this.height = height; },
      appendChild(child) { child.parent = this; this.children.push(child); }};
    shapes.set(shape.id, shape);
    return shape;
  };
  const penpot = {
    currentFile: {id: 'file'}, version: 'mock-contract-only',
    currentPage: {id: 'page', getShapeById: (id) => shapes.get(id) ?? null,
      findShapes: ({name}) => [...shapes.values()].filter((shape) => shape.name === name)},
    createBoard: () => make('board'), createEllipse: () => make('ellipse'),
    createPath: () => make('path'),
    history: {undoBlockBegin: () => ++effects.transactions, undoBlockFinish() {}},
    waitForSave: async (timeout) => { assert.equal(timeout, 60000); effects.saves++; },
    generateMarkup: (items) => { assert.equal(items.length, 1); effects.exports++; return '<svg/>'; },
  };
  return {penpot, shapes, effects, make};
}

test('native prototype reference records a separate delayed board transition', async () => {
  const f = fixture();
  const initial = await createPrototypeReference(f.penpot);
  assert.equal(initial.application_qualified, false);
  assert.equal(initial.attempt_id, 'native-prototype-transition');
  assert.equal(f.shapes.size, 2);
  assert.deepEqual(initial.boards[0].interactions, [{trigger: 'after-delay', delay: 600,
    action: {type: 'navigate-to', destination: initial.board_ids[1], preserveScrollPosition: false,
      animation: {type: 'dissolve', duration: 250, easing: 'linear'}}}]);
  assert.deepEqual(inspectPrototypeReference(f.penpot, initial), initial);
  const before = {...f.effects};
  await assert.rejects(createPrototypeReference(f.penpot), /already exists/);
  assert.deepEqual(f.effects, before);
});

test('prototype readback rejects wrong identity, altered timing and unexpected transitions', async () => {
  for (const change of [
    (f, c) => { c.page_id = 'another-page'; },
    (f, c) => { c.board_ids[1] = c.board_ids[0]; },
    (f, c) => { f.shapes.get(c.board_ids[0]).interactions[0].delay = 601; },
    (f, c) => { f.shapes.get(c.board_ids[0]).interactions[0].action.destination = f.shapes.get(c.board_ids[0]); },
    (f, c) => { f.shapes.get(c.board_ids[0]).interactions[0].action.animation.duration = 0.25; },
    (f, c) => { f.shapes.get(c.board_ids[1]).interactions.push(f.shapes.get(c.board_ids[0]).interactions[0]); },
    (f, c) => { f.shapes.get(c.board_ids[1]).x += 1; },
  ]) {
    const f = fixture();
    const checkpoint = await createPrototypeReference(f.penpot);
    change(f, checkpoint);
    const before = {...f.effects};
    assert.throws(() => inspectPrototypeReference(f.penpot, checkpoint));
    assert.deepEqual(f.effects, before);
  }
});

for (const scenario of [null, 'beach-footpath', 'velodrome', 'enduro-world-championships', 'belgian-cobbled-classic']) {
  test(`native reference shape membership: ${scenario ?? 'plain'}`, async () => {
    const f = fixture();
    const checkpoint = await createReference(f.penpot, 'attempt-1', scenario);
    const before = inspectReference(f.penpot, checkpoint);
    assert.equal(before.application_qualified, false);
    assert.equal(before.evidence_kind, 'reference-fixture');
    const after = await editReference(f.penpot, checkpoint);
    assert.equal(after.frame_id, before.frame_id);
    const changed = after.shapes.filter((shape, i) => JSON.stringify(shape) !== JSON.stringify(before.shapes[i]));
    assert.deepEqual(changed.map((shape) => shape.id), [checkpoint.frame_id]);
    assert.equal(changed[0].strokes[0].strokeColor, '#db3545');
    await assert.rejects(createReference(f.penpot, 'attempt-1', scenario), /already exists/);
  });
}

test('grouping inside the original board preserves valid ancestry', async () => {
  const f = fixture();
  const checkpoint = await createReference(f.penpot, 'attempt-1');
  const group = f.make('group');
  f.shapes.get(checkpoint.board_id).appendChild(group);
  group.appendChild(f.shapes.get(checkpoint.frame_id));
  assert.equal(inspectReference(f.penpot, checkpoint).frame_id, checkpoint.frame_id);
});

const malformed = {
  'missing checkpoint': (f, c) => null,
  'unknown schema': (f, c) => ({...c, schema_version: '99'}),
  'wrong condition': (f, c) => ({...c, condition_id: 'other'}),
  'missing shape list': (f, c) => ({...c, shape_ids: undefined}),
  'empty shape list': (f, c) => ({...c, shape_ids: []}),
  'duplicate shape IDs': (f, c) => ({...c, shape_ids: [...c.shape_ids, c.shape_ids[0]]}),
  'non-string shape ID': (f, c) => ({...c, shape_ids: [3, ...c.shape_ids]}),
  'excessive shape list': (f, c) => ({...c, shape_ids: Array.from({length: 1025}, (_, i) => String(i))}),
  'frame absent from inventory': (f, c) => ({...c, frame_id: f.make('path').id}),
  'board in its own inventory': (f, c) => ({...c, shape_ids: [...c.shape_ids, c.board_id]}),
  'wrong file': (f, c) => ({...c, file_id: 'other'}),
  'wrong page': (f, c) => ({...c, page_id: 'other'}),
  'missing board': (f, c) => { f.shapes.delete(c.board_id); return c; },
  'wrong board type': (f, c) => { f.shapes.get(c.board_id).type = 'path'; return c; },
  'wrong attempt board': (f, c) => { f.shapes.get(c.board_id).name = 'unrelated'; return c; },
  'missing shape': (f, c) => { f.shapes.delete(c.shape_ids[0]); return c; },
  'shape moved to another board': (f, c) => { f.make('board').appendChild(f.shapes.get(c.shape_ids[0])); return c; },
  'frame changed type': (f, c) => { f.shapes.get(c.frame_id).type = 'ellipse'; return c; },
  'frame misdirected to another path': (f, c) => ({...c, frame_id: c.shapes.find((s) => s.type === 'path' && s.id !== c.frame_id).id}),
  'parent cycle': (f, c) => { const s = f.shapes.get(c.shape_ids[0]); s.parent = s; return c; },
  'excessive ancestry': (f, c) => { let parent = f.shapes.get(c.board_id); for(let i=0;i<65;i++){const group=f.make('group');parent.appendChild(group);parent=group;}parent.appendChild(f.shapes.get(c.frame_id));return c; },
};

for (const [name, mutate] of Object.entries(malformed)) {
  test(`rejects ${name} before export or edit`, async () => {
    const f = fixture();
    const checkpoint = await createReference(f.penpot, 'attempt-1');
    const candidate = mutate(f, checkpoint);
    const before = {...f.effects};
    assert.throws(() => inspectReference(f.penpot, candidate));
    await assert.rejects(editReference(f.penpot, candidate));
    assert.deepEqual(f.effects, before);
  });
}
