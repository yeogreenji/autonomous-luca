'use strict';
const api = require('@forge/api');
const { route } = api;
const Resolver = require('@forge/resolver').default;
const { buildContextCard, confluencePageIds, adfToText, isIssueKey } = require('./context');

const MAX_PAGES = 5;
const MAX_COMMENTS = 100;

async function getJson(res, what) {
  if (!res.ok) throw new Error(`${what} failed (${res.status})`);
  return res.json();
}

async function fetchIssue(key) {
  const fields = 'summary,description,status,issuetype,reporter,assignee,created,updated,parent,issuelinks,resolution';
  const res = await api.asUser().requestJira(route`/rest/api/3/issue/${key}?fields=${fields}`, { headers: { Accept: 'application/json' } });
  return getJson(res, `Reading ${key}`);
}

async function fetchComments(key) {
  const res = await api.asUser().requestJira(route`/rest/api/3/issue/${key}/comment?maxResults=${MAX_COMMENTS}&orderBy=created`, { headers: { Accept: 'application/json' } });
  const data = await getJson(res, `Reading comments of ${key}`);
  return data.comments || [];
}

async function fetchRemoteLinkUrls(key) {
  const res = await api.asUser().requestJira(route`/rest/api/3/issue/${key}/remotelink`, { headers: { Accept: 'application/json' } });
  if (!res.ok) return [];
  const links = await res.json();
  return (links || []).map((l) => l.object && l.object.url).filter(Boolean);
}

async function fetchPage(id) {
  const res = await api.asUser().requestConfluence(route`/wiki/api/v2/pages/${id}?body-format=storage`, { headers: { Accept: 'application/json' } });
  if (!res.ok) return null; // no access or not a page: skip quietly
  const p = await res.json();
  const base = (p._links && p._links.base) || '';
  return {
    id: p.id,
    title: p.title,
    url: p._links && p._links.webui ? `${base}${p._links.webui}` : '',
    updated: p.version && p.version.createdAt,
    author: '',
    storage: p.body && p.body.storage && p.body.storage.value,
  };
}

async function collect(issueKey) {
  if (!isIssueKey(issueKey)) throw new Error(`"${issueKey}" is not a Jira issue key like APP-42.`);
  const [issue, comments, remoteUrls] = await Promise.all([fetchIssue(issueKey), fetchComments(issueKey), fetchRemoteLinkUrls(issueKey)]);
  const textUrls = [adfToText(issue.fields.description), ...comments.map((c) => adfToText(c.body))]
    .join(' ')
    .match(/https?:\/\/[^\s)>\]]+/g) || [];
  const ids = confluencePageIds([...remoteUrls, ...textUrls]).slice(0, MAX_PAGES);
  const pages = (await Promise.all(ids.map(fetchPage))).filter(Boolean);
  return buildContextCard({ issue, comments, pages });
}

// Rovo action: Rovo passes the inputs and, inside Jira, the current issue in payload.context.
async function getIssueContext(payload) {
  const key = (payload && (payload.issueKey || (payload.context && payload.context.jira && payload.context.jira.issueKey))) || '';
  try {
    return await collect(String(key).trim().toUpperCase());
  } catch (e) {
    return { error: e.message };
  }
}

// Issue panel resolver.
const resolver = new Resolver();
resolver.define('getContext', async ({ context }) => {
  const key = context && context.extension && context.extension.issue && context.extension.issue.key;
  try {
    return await collect(key);
  } catch (e) {
    return { error: e.message };
  }
});

module.exports = { getIssueContext, handler: resolver.getDefinitions() };
