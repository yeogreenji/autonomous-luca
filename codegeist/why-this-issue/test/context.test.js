'use strict';
const test = require('node:test');
const assert = require('node:assert');
const { buildContextCard, adfToText, storageToText, confluencePageIds, isIssueKey } = require('../src/context');

const p = (t) => ({ type: 'paragraph', content: [{ type: 'text', text: t }] });
const doc = (...ps) => ({ type: 'doc', content: ps.map(p) });

function issue(overrides = {}) {
  return {
    key: 'APP-42',
    fields: {
      summary: 'Add export to CSV',
      description: doc('Finance asked for this so that month-end reports stop being copied by hand.', 'Use the existing table.'),
      status: { name: 'In Progress', statusCategory: { key: 'indeterminate' } },
      reporter: { displayName: 'Mina' },
      created: '2026-11-01T09:00:00.000Z',
      updated: '2026-11-10T09:00:00.000Z',
      issuelinks: [],
      ...overrides,
    },
  };
}

test('adfToText keeps paragraphs on separate lines', () => {
  assert.strictEqual(adfToText(doc('One line here.', 'Two line here.')), 'One line here.\nTwo line here.\n');
});

test('why comes from a purpose sentence in the description', () => {
  const card = buildContextCard({ issue: issue() });
  assert.strictEqual(card.why, 'Finance asked for this so that month-end reports stop being copied by hand.');
  assert.strictEqual(card.warnings.length, 0);
});

test('decisions from comments and pages are merged in time order', () => {
  const comments = [{ author: { displayName: 'Joon' }, created: '2026-11-05T00:00:00.000Z', body: doc('We decided to limit exports to 10k rows.') }];
  const pages = [{ id: '1', title: 'Export spec', url: 'https://x.atlassian.net/wiki/spaces/A/pages/1', updated: '2026-11-03T00:00:00.000Z', author: 'Sora',
    storage: '<ac:adf-node type="decision-list"><ac:adf-node type="decision-item" local-id="a"><ac:adf-content>CSV only, no Excel</ac:adf-content></ac:adf-node></ac:adf-node>' }];
  const card = buildContextCard({ issue: issue(), comments, pages });
  assert.deepStrictEqual(card.decisions.map((d) => d.text), [
    'CSV only, no Excel',
    'We decided to limit exports to 10k rows.',
  ]);
  assert.deepStrictEqual(card.people, [{ name: 'Mina', count: 1 }, { name: 'Joon', count: 1 }, { name: 'Sora', count: 1 }]);
});

test('a later reversal on an open issue raises a warning', () => {
  const comments = [
    { author: { displayName: 'Joon' }, created: '2026-11-05T00:00:00.000Z', body: doc('We agreed to ship this in December.') },
    { author: { displayName: 'Mina' }, created: '2026-11-20T00:00:00.000Z', body: doc('Finance no longer needs this report.') },
  ];
  const card = buildContextCard({ issue: issue(), comments });
  assert.strictEqual(card.warnings[0].type, 'possible-reversal');
  assert.match(card.warnings[0].message, /no longer needs/);
});

test('reversal on a done issue is not a warning', () => {
  const comments = [{ author: { displayName: 'Mina' }, created: '2026-11-20T00:00:00.000Z', body: doc('This approach was scrapped later.') }];
  const card = buildContextCard({ issue: issue({ status: { name: 'Done', statusCategory: { key: 'done' } } }), comments });
  assert.strictEqual(card.warnings.length, 0);
});

test('page edited after the issue update is flagged while in progress', () => {
  const pages = [{ id: '9', title: 'Export spec', url: 'u', updated: '2026-11-15T00:00:00.000Z', author: 'Sora', storage: '<p>Columns: date, amount.</p>' }];
  const card = buildContextCard({ issue: issue(), pages });
  assert.deepStrictEqual(card.warnings.map((w) => w.type), ['page-changed']);
});

test('open blocker and dropped dependency are flagged', () => {
  const links = [
    { type: { inward: 'is blocked by', outward: 'blocks' }, inwardIssue: { key: 'APP-7', fields: { summary: 'API', status: { name: 'To Do', statusCategory: { key: 'new' } } } } },
    { type: { inward: 'relates to', outward: 'relates to' }, outwardIssue: { key: 'APP-9', fields: { summary: 'Old report', status: { name: 'Closed', statusCategory: { key: 'done' } }, resolution: { name: "Won't Do" } } } },
  ];
  const card = buildContextCard({ issue: issue({ issuelinks: links }) });
  assert.deepStrictEqual(card.warnings.map((w) => w.type), ['blocked', 'linked-dropped']);
});

test('no description and no decisions asks the reporter', () => {
  const card = buildContextCard({ issue: issue({ description: null }) });
  assert.strictEqual(card.why, '');
  assert.strictEqual(card.warnings[0].type, 'no-why');
  assert.match(card.warnings[0].message, /Ask Mina/);
});

test('Korean purpose sentences are recognized', () => {
  const card = buildContextCard({ issue: issue({ description: doc('월말 정산 시간을 줄이기 위해 CSV 내보내기를 추가합니다.') }) });
  assert.strictEqual(card.why, '월말 정산 시간을 줄이기 위해 CSV 내보내기를 추가합니다.');
});

test('storageToText strips markup and keeps lines', () => {
  const r = storageToText('<h1>Spec</h1><p>Rows &amp; columns</p>');
  assert.deepStrictEqual(r, { decisions: [], text: 'Rows & columns' });
});

test('decision items ignore adf attributes (real Confluence storage)', () => {
  const s = '<ac:adf-node type="decision-list"><ac:adf-attribute key="local-id">d1</ac:adf-attribute><ac:adf-node type="decision-item"><ac:adf-attribute key="local-id">d2</ac:adf-attribute><ac:adf-attribute key="state">DECIDED</ac:adf-attribute><ac:adf-content>iOS first.</ac:adf-content></ac:adf-node></ac:adf-node>';
  assert.deepStrictEqual(storageToText(s).decisions, ['iOS first.']);
});

test('page text skips decision lists, headings and link-only lines', () => {
  const s = '<h2>Offline &mdash; decision log</h2><ac:adf-node type="decision-list"><ac:adf-node type="decision-item"><ac:adf-content>iOS first.</ac:adf-content></ac:adf-node></ac:adf-node><p>Android is no longer deferred.</p>';
  const card = buildContextCard({ issue: issue({ description: doc('Spec and decisions: https://x.atlassian.net/wiki/pages/1') }), pages: [{ id: '1', title: 'Offline', url: 'u', updated: '2026-11-02T00:00:00.000Z', author: '', storage: s }] });
  assert.deepStrictEqual(card.decisions.map((d) => d.text), ['iOS first.']);
  assert.deepStrictEqual(card.reversals.map((d) => d.text), ['Android is no longer deferred.']);
});

test('confluencePageIds reads both URL styles and ignores others', () => {
  assert.deepStrictEqual(confluencePageIds([
    'https://acme.atlassian.net/wiki/spaces/ENG/pages/12345/Export+spec',
    'https://acme.atlassian.net/wiki/pages/viewpage.action?pageId=678',
    'https://example.com/pages/999',
  ]), ['12345', '678']);
});

test('isIssueKey validates keys', () => {
  assert.ok(isIssueKey('APP-42'));
  assert.ok(!isIssueKey('app-42'));
  assert.ok(!isIssueKey('APP-42; DROP'));
});
