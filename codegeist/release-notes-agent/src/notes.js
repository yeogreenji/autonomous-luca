// Pure helpers: no Forge imports, so they can be unit-tested locally.
const FIX_TYPES = new Set(['bug', 'defect', 'incident']);
const NEW_TYPES = new Set(['story', 'feature', 'new feature', 'epic']);
const DONE_CATEGORY = 'done';

function bucketOf(issue) {
  if ((issue.statusCategory || '').toLowerCase() !== DONE_CATEGORY) return 'notDone';
  const t = (issue.type || '').toLowerCase();
  if (FIX_TYPES.has(t)) return 'fixed';
  if (NEW_TYPES.has(t)) return 'new';
  return 'improved';
}

function simplify(raw) {
  const f = raw.fields || {};
  return {
    key: raw.key,
    summary: (f.summary || '').trim(),
    type: f.issuetype ? f.issuetype.name : '',
    status: f.status ? f.status.name : '',
    statusCategory: f.status && f.status.statusCategory ? f.status.statusCategory.key : '',
    labels: f.labels || [],
  };
}

function groupIssues(rawIssues) {
  const groups = { new: [], improved: [], fixed: [], notDone: [] };
  for (const raw of rawIssues) {
    const issue = simplify(raw);
    if (!issue.key || !issue.summary) continue;
    if (issue.labels.map((l) => l.toLowerCase()).includes('no-release-notes')) continue;
    groups[bucketOf(issue)].push(issue);
  }
  for (const k of Object.keys(groups)) groups[k].sort((a, b) => a.key.localeCompare(b.key, 'en', { numeric: true }));
  return groups;
}

function escapeJqlString(s) {
  return String(s).replace(/\\/g, '\\\\').replace(/"/g, '\\"');
}

function buildJql(projectKey, versionName) {
  const key = String(projectKey || '').trim().toUpperCase();
  if (!/^[A-Z][A-Z0-9_]{0,19}$/.test(key)) throw new Error(`Invalid project key: ${projectKey}`);
  const v = String(versionName || '').trim();
  if (!v) throw new Error('Fix version is required');
  return `project = "${key}" AND fixVersion = "${escapeJqlString(v)}" ORDER BY key ASC`;
}

module.exports = { groupIssues, buildJql, bucketOf, simplify, escapeJqlString };
