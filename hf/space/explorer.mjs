// Artifact inspection only. The canonical scorer remains in pelicanbench.explorer.
// ponytail: bounded local batches; use explicit paged exports for larger runs.
export const MAX_BYTES = 2_000_000;
export const MAX_RECORDS = 1000;
export const MAX_DEPTH = 64;
export const MAX_NODES = 100_000;
const OUTCOMES = {passed: 'Passed recorded gates', failed: 'Failed recorded gates', unscored: 'Unscored trial'};

function object(value) {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) throw new Error('Expected a JSON object.');
  return value;
}

function boundedJSON(value) {
  const pending = [[value, 0]];
  let visited = 0;
  while (pending.length) {
    const [current, depth] = pending.pop();
    if (depth > MAX_DEPTH) throw new Error('Import exceeds the JSON depth limit.');
    if (++visited > MAX_NODES) throw new Error('Import exceeds the JSON node limit.');
    if (current !== null && typeof current === 'object') {
      const children = Object.values(current);
      if (visited + pending.length + children.length > MAX_NODES) throw new Error('Import exceeds the JSON node limit.');
      for (const child of children) pending.push([child, depth + 1]);
    }
  }
}

function record(value) {
  object(value);
  const nested = Object.hasOwn(value, 'scorecard');
  const card = nested ? value.scorecard : value;
  const trial = nested ? object(value.trial) : null;
  if (card !== null) {
    object(card);
    if (typeof card.valid !== 'boolean' || !Number.isFinite(card.aggregate)
        || card.aggregate < 0 || card.aggregate > 1 || !Array.isArray(card.dimensions)
        || !card.dimensions.length || Object.values(object(card.critical_gates)).some(gate => typeof gate !== 'boolean')) {
      throw new Error('Invalid scorecard values, dimensions or critical gates.');
    }
    if (card.evidence_level !== undefined && (typeof card.evidence_level !== 'string' || !/^E[0-5]$/.test(card.evidence_level))) throw new Error('Invalid reported evidence level.');
  } else if (!trial || typeof trial.status !== 'string') {
    throw new Error('An unscored record must retain its trial.');
  }
  const taskId = card?.task_id ?? trial?.task_id;
  if (typeof taskId !== 'string' || !taskId.trim() || (trial && trial.task_id !== taskId)) {
    throw new Error('Missing or inconsistent task identity.');
  }
  if (trial && (typeof trial.model_id !== 'string' || !trial.model_id.trim())) throw new Error('Missing model identity.');
  return {taskId, modelId: trial?.model_id ?? 'Unreported',
    outcome: card === null ? 'unscored' : card.valid ? 'passed' : 'failed',
    aggregate: card?.aggregate ?? null, evidence: card?.evidence_level ?? 'Unreported', original: value};
}

export function parseRecords(text) {
  if (typeof text !== 'string' || new TextEncoder().encode(text).length > MAX_BYTES) throw new Error('Import exceeds 2 MB.');
  if (!text.trim()) throw new Error('No records found.');
  let values;
  try {
    const value = JSON.parse(text);
    values = Array.isArray(value) ? value : [value];
  } catch {
    values = text.split(/\r?\n/).filter(line => line.trim()).map(line => JSON.parse(line));
  }
  if (!values.length || values.length > MAX_RECORDS) throw new Error('Import requires 1–1,000 records.');
  // Validate the whole parsed tree without recursive calls before keeping it.
  // This also bounds the native JSON serialization used by the Inspect action.
  boundedJSON(values);
  return values.map(record);
}

export function filterRecords(rows, {query = '', model = '', outcome = ''} = {}) {
  const needle = query.trim().toLowerCase();
  return rows.filter(row => (!model || row.modelId === model) && (!outcome || row.outcome === outcome)
    && `${row.taskId} ${row.modelId}`.toLowerCase().includes(needle));
}

if (typeof document !== 'undefined') {
  const byId = id => document.getElementById(id);
  let rows = [];
  let importVersion = 0;
  const textNode = (tag, text) => {
    const node = document.createElement(tag);
    node.textContent = text;
    return node;
  };
  function render() {
    const selected = filterRecords(rows, {query: byId('query').value, model: byId('model').value, outcome: byId('outcome').value});
    byId('records').replaceChildren(...selected.map(row => {
      const tr = document.createElement('tr');
      for (const text of [row.taskId, row.modelId, OUTCOMES[row.outcome], row.aggregate === null ? '—' : row.aggregate.toFixed(3), row.evidence]) {
        tr.append(textNode('td', text));
      }
      const button = textNode('button', 'Inspect');
      button.type = 'button';
      button.setAttribute('aria-label', `Inspect ${row.taskId} from ${row.modelId}`);
      button.addEventListener('click', () => {
        byId('details').textContent = JSON.stringify(row.original, null, 2);
        byId('details-heading').focus();
      });
      const td = document.createElement('td');
      td.append(button);
      tr.append(td);
      return tr;
    }));
    byId('count').textContent = rows.length
      ? `${selected.length} of ${rows.length} imported records shown; ${rows.filter(row => row.outcome === 'unscored').length} unscored trials retained.`
      : 'No artifacts loaded.';
  }
  function replaceRows(next) {
    rows = next;
    const choices = ['', ...new Set(rows.map(row => row.modelId))];
    byId('model').replaceChildren(...choices.map(value => {
      const option = textNode('option', value || 'All models');
      option.value = value;
      return option;
    }));
    byId('query').value = '';
    byId('outcome').value = '';
    byId('details').textContent = 'Choose a record to inspect its original JSON.';
    byId('error').textContent = '';
    render();
  }
  byId('files').addEventListener('change', async () => {
    const version = ++importVersion;
    try {
      const files = [...byId('files').files];
      if (!files.length) return;
      if (files.reduce((total, file) => total + file.size, 0) > MAX_BYTES) throw new Error('Import exceeds 2 MB.');
      const imported = (await Promise.all(files.map(async file => parseRecords(await file.text())))).flat();
      if (imported.length > MAX_RECORDS) throw new Error('Import exceeds 1,000 records.');
      if (version === importVersion) replaceRows(imported);
    } catch (error) {
      if (version === importVersion) byId('error').textContent = `Import rejected; previous records preserved. ${error.message}`;
    }
  });
  for (const id of ['query', 'model', 'outcome']) byId(id).addEventListener('input', render);
  byId('clear').addEventListener('click', () => {
    importVersion += 1;
    byId('files').value = '';
    replaceRows([]);
  });
}
