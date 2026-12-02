const test = require('node:test');
const assert = require('node:assert');
const { groupIssues, buildJql } = require('../src/notes');

const issue = (key, type, cat, summary = 'Do a thing', labels = []) => ({
  key, fields: { summary, issuetype: { name: type }, status: { name: cat, statusCategory: { key: cat } }, labels },
});

test('groups by type and done state', () => {
  const g = groupIssues([
    issue('WEB-2', 'Bug', 'done'),
    issue('WEB-10', 'Story', 'done'),
    issue('WEB-3', 'Task', 'done'),
    issue('WEB-4', 'Story', 'indeterminate'),
  ]);
  assert.deepStrictEqual(g.fixed.map((i) => i.key), ['WEB-2']);
  assert.deepStrictEqual(g.new.map((i) => i.key), ['WEB-10']);
  assert.deepStrictEqual(g.improved.map((i) => i.key), ['WEB-3']);
  assert.deepStrictEqual(g.notDone.map((i) => i.key), ['WEB-4']);
});

test('numeric key sort and skip label', () => {
  const g = groupIssues([
    issue('WEB-10', 'Bug', 'done'), issue('WEB-9', 'Bug', 'done'),
    issue('WEB-11', 'Bug', 'done', 'Hidden', ['No-Release-Notes']),
    issue('WEB-12', 'Bug', 'done', '   '),
  ]);
  assert.deepStrictEqual(g.fixed.map((i) => i.key), ['WEB-9', 'WEB-10']);
});

test('jql escaping and validation', () => {
  assert.strictEqual(buildJql('web', '2.4 "beta"'), 'project = "WEB" AND fixVersion = "2.4 \\"beta\\"" ORDER BY key ASC');
  assert.throws(() => buildJql('WEB" OR 1=1', '1'));
  assert.throws(() => buildJql('WEB', '  '));
});
