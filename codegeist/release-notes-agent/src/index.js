const api = require('@forge/api');
const { route } = api;
const { groupIssues, buildJql } = require('./notes');

const MAX_ISSUES = 500;

async function fetchAll(jql) {
  const issues = [];
  let nextPageToken;
  do {
    const body = { jql, maxResults: 100, fields: ['summary', 'issuetype', 'status', 'labels'] };
    if (nextPageToken) body.nextPageToken = nextPageToken;
    const res = await api.asUser().requestJira(route`/rest/api/3/search/jql`, {
      method: 'POST',
      headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error(`Jira search failed (${res.status}): ${await res.text()}`);
    const data = await res.json();
    issues.push(...(data.issues || []));
    nextPageToken = data.isLast ? undefined : data.nextPageToken;
  } while (nextPageToken && issues.length < MAX_ISSUES);
  return issues;
}

async function getReleaseIssues(payload) {
  try {
    const jql = buildJql(payload.projectKey, payload.versionName);
    const groups = groupIssues(await fetchAll(jql));
    const total = Object.values(groups).reduce((n, g) => n + g.length, 0);
    return { jql, total, ...groups };
  } catch (e) {
    return { error: e.message };
  }
}

module.exports = { getReleaseIssues };
