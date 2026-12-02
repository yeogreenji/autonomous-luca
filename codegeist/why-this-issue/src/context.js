'use strict';

// Pure logic: turns Jira + Confluence data into a "why does this issue exist" context card.

const DECISION_EN = /\b(decided|decision|we will|we'll|agreed|going with|chose|chosen|approved|rejected|signed off)\b/i;
const DECISION_KO = /(결정|합의|하기로|채택|승인|반려)/;
const REVERSAL_EN = /\b(revert(ed)?|reversed|no longer|scrap(ped)?|cancel(l?ed)?|changed our mind|superseded|deprecated|on hold|not doing|won't do)\b/i;
const REVERSAL_KO = /(번복|취소|철회|보류|더 이상|안 하기로|하지 않기로|폐기)/;
const ISSUE_KEY = /^[A-Z][A-Z0-9_]{0,19}-\d{1,9}$/;
const MAX_SNIPPET = 240;

function isIssueKey(key) {
  return typeof key === 'string' && ISSUE_KEY.test(key);
}

// Atlassian Document Format -> plain text with line breaks between blocks.
function adfToText(node) {
  if (!node) return '';
  if (typeof node === 'string') return node;
  if (Array.isArray(node)) return node.map(adfToText).join('');
  if (node.type === 'text') return node.text || '';
  if (node.type === 'hardBreak') return '\n';
  if (node.type === 'mention') return (node.attrs && node.attrs.text) || '';
  if (node.type === 'inlineCard' || node.type === 'blockCard') return ` ${(node.attrs && node.attrs.url) || ''} `;
  const inner = adfToText(node.content || []);
  const block = ['paragraph', 'heading', 'listItem', 'decisionItem', 'taskItem', 'blockquote', 'codeBlock', 'tableRow'];
  return block.includes(node.type) ? `${inner}\n` : inner;
}

// Confluence storage format -> { decisions: explicit decision items, text: plain text }.
function storageToText(html) {
  const s = String(html || '').replace(/<ac:adf-attribute[^>]*>[\s\S]*?<\/ac:adf-attribute>/g, '');
  const decisions = [];
  const re = /<ac:adf-node type="decision-item"[^>]*>([\s\S]*?)<\/ac:adf-node>/g;
  let m;
  while ((m = re.exec(s))) {
    const t = stripTags(m[1]);
    if (t) decisions.push(t);
  }
  const body = s
    .replace(/<ac:adf-node type="decision-list"[\s\S]*?<\/ac:adf-node>\s*<\/ac:adf-node>/g, '')
    .replace(/<h[1-6][^>]*>[\s\S]*?<\/h[1-6]>/g, '');
  const text = stripTags(body.replace(/<\/(p|li|tr|div)>/g, '\n').replace(/<br\s*\/?>/g, '\n'), true);
  return { decisions, text };
}

function stripTags(s, keepLines) {
  const out = String(s)
    .replace(/<[^>]+>/g, ' ')
    .replace(/&mdash;/g, '—').replace(/&ndash;/g, '–').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'");
  if (keepLines) return out.split('\n').map((l) => l.replace(/\s+/g, ' ').trim()).filter(Boolean).join('\n');
  return out.replace(/\s+/g, ' ').trim();
}

function sentences(text) {
  return String(text || '')
    .split(/\n+|(?<=[.!?])\s+|(?<=다\.)\s*/)
    .map((x) => x.trim())
    .filter((x) => x.length >= 8);
}

function snippet(t) {
  return t.length > MAX_SNIPPET ? `${t.slice(0, MAX_SNIPPET - 1)}…` : t;
}

function isDecision(t) {
  return DECISION_EN.test(t) || DECISION_KO.test(t);
}

function isReversal(t) {
  return REVERSAL_EN.test(t) || REVERSAL_KO.test(t);
}

function findStatements(text, meta) {
  const found = [];
  for (const s of sentences(text)) {
    if (/https?:\/\//.test(s)) continue; // a bare link is a pointer, not a decision
    const reversal = isReversal(s);
    if (reversal || isDecision(s)) found.push({ text: snippet(s), kind: reversal ? 'reversal' : 'decision', ...meta });
  }
  return found;
}

function ts(d) {
  const n = Date.parse(d);
  return Number.isNaN(n) ? 0 : n;
}

/**
 * @param {object} input
 * @param {object} input.issue   Jira issue JSON (fields: summary, description(ADF), status, reporter, assignee, created, updated, parent, issuelinks)
 * @param {Array}  input.comments Jira comments ({author, created, body(ADF)})
 * @param {Array}  input.pages   Confluence pages ({id, title, url, updated, author, storage})
 */
function buildContextCard({ issue, comments = [], pages = [] }) {
  const f = (issue && issue.fields) || {};
  const statusCat = (f.status && f.status.statusCategory && f.status.statusCategory.key) || 'new';
  const description = adfToText(f.description).trim();
  const statements = [];

  statements.push(...findStatements(description, { source: 'description', author: name(f.reporter), date: f.created }));
  for (const c of comments) {
    statements.push(...findStatements(adfToText(c.body), { source: 'comment', author: name(c.author), date: c.created }));
  }
  for (const p of pages) {
    const { decisions, text } = storageToText(p.storage);
    for (const d of decisions) statements.push({ text: snippet(d), kind: isReversal(d) ? 'reversal' : 'decision', source: 'page', page: p.title, url: p.url, author: p.author, date: p.updated, explicit: true });
    statements.push(...findStatements(text, { source: 'page', page: p.title, url: p.url, author: p.author, date: p.updated }));
  }

  // De-duplicate identical sentences, keep earliest, sort by time.
  const seen = new Set();
  const timeline = statements
    .filter((s) => { const k = s.text.toLowerCase(); if (seen.has(k)) return false; seen.add(k); return true; })
    .sort((a, b) => ts(a.date) - ts(b.date));

  const decisions = timeline.filter((s) => s.kind === 'decision');
  const reversals = timeline.filter((s) => s.kind === 'reversal');

  const why = pickWhy(description, decisions);
  const related = (f.issuelinks || []).map(linkInfo).filter(Boolean);
  const people = countPeople([name(f.reporter), ...comments.map((c) => name(c.author)), ...pages.map((p) => p.author)]);

  const warnings = [];
  const lastDecision = decisions.length ? ts(decisions[decisions.length - 1].date) : 0;
  const lateReversal = reversals.find((r) => ts(r.date) >= lastDecision && ts(r.date) > ts(f.created));
  if (lateReversal && statusCat !== 'done') {
    warnings.push({ type: 'possible-reversal', message: `A later ${lateReversal.source} may change the plan: "${lateReversal.text}"`, source: lateReversal });
  }
  for (const p of pages) {
    if (statusCat === 'indeterminate' && ts(p.updated) > ts(f.updated)) {
      warnings.push({ type: 'page-changed', message: `"${p.title}" was edited after the last update on this issue. Check that the work still matches it.`, url: p.url });
    }
  }
  for (const r of related) {
    if (/blocked by|depends on/i.test(r.relation) && r.statusCategory !== 'done') {
      warnings.push({ type: 'blocked', message: `Waiting on ${r.key} "${r.summary}", which is still ${r.status}.`, key: r.key });
    }
    if (r.resolution && /won.?t|duplicate|cancel/i.test(r.resolution) && /blocked by|depends on|implements|relates/i.test(r.relation)) {
      warnings.push({ type: 'linked-dropped', message: `${r.key} was closed as "${r.resolution}". This issue may no longer be needed.`, key: r.key });
    }
  }
  if (!why) {
    warnings.push({ type: 'no-why', message: `No recorded reason for this work. Ask ${name(f.reporter) || 'the reporter'} and write it down here.` });
  }

  return {
    key: issue && issue.key,
    summary: f.summary || '',
    status: (f.status && f.status.name) || '',
    statusCategory: statusCat,
    why,
    origin: { reporter: name(f.reporter), created: f.created, parent: f.parent ? { key: f.parent.key, summary: f.parent.fields && f.parent.fields.summary } : null },
    decisions,
    reversals,
    related,
    people,
    sources: pages.map((p) => ({ title: p.title, url: p.url, updated: p.updated })),
    warnings,
  };
}

function pickWhy(description, decisions) {
  const purpose = sentences(description).find((s) => /\b(so that|in order to|because|goal|why)\b/i.test(s) || /(위해|때문|목적|왜)/.test(s));
  if (purpose) return snippet(purpose);
  if (decisions.length) return decisions[0].text;
  const first = sentences(description)[0];
  return first ? snippet(first) : '';
}

function linkInfo(l) {
  const other = l.outwardIssue || l.inwardIssue;
  if (!other) return null;
  const relation = l.outwardIssue ? l.type && l.type.outward : l.type && l.type.inward;
  const fs = other.fields || {};
  return {
    key: other.key,
    summary: fs.summary || '',
    relation: relation || 'relates to',
    status: (fs.status && fs.status.name) || '',
    statusCategory: (fs.status && fs.status.statusCategory && fs.status.statusCategory.key) || '',
    resolution: (fs.resolution && fs.resolution.name) || '',
  };
}

function name(u) {
  if (!u) return '';
  return typeof u === 'string' ? u : u.displayName || '';
}

function countPeople(names) {
  const m = new Map();
  for (const n of names) if (n) m.set(n, (m.get(n) || 0) + 1);
  return [...m.entries()].map(([n, count]) => ({ name: n, count })).sort((a, b) => b.count - a.count);
}

// Confluence page ids referenced by remote links or URLs in text.
function confluencePageIds(urls) {
  const ids = new Set();
  for (const u of urls) {
    const s = String(u || '');
    if (!/\/wiki\//.test(s) && !/atlassian\.net/.test(s)) continue;
    const m = s.match(/\/pages\/(\d+)/) || s.match(/[?&]pageId=(\d+)/);
    if (m) ids.add(m[1]);
  }
  return [...ids];
}

module.exports = { buildContextCard, adfToText, storageToText, confluencePageIds, isIssueKey, findStatements };
