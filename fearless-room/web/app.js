/* Fearless Room - draft prep for Fearless series.
 * Reads data/aggregates.json (team-level aggregates built by pipeline/aggregate.py).
 * No framework, no build step: open via any static server.
 */
"use strict";

const ROLES = ["TOP", "JNG", "MID", "BOT", "SUP"];
const ROLE_NAME = { TOP: "Top", JNG: "Jungle", MID: "Mid", BOT: "Bot", SUP: "Support" };
const BO = 5;
let D = null;          // aggregates
let CMIN = 3;          // comfort threshold (prior pro games on a champion)
let S = null;          // series state

const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pct = (w, n) => (n ? Math.round((100 * w) / n) : 0);
const teamById = (id) => D.teams.find((t) => t.id === id);
const mmss = (s) => (s == null ? "-" : `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`);

/* ---------------- storage (per-viewer convenience only) ---------------- */
const store = {
  get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } },
};

/* ---------------- model ---------------- */
function rosterByRole(team) {
  const out = {};
  for (const p of team.roster) {
    const games = Object.values(p.pool).reduce((a, v) => a + v[0], 0);
    if (!out[p.role] || games > out[p.role]._g) out[p.role] = { ...p, _g: games };
  }
  return out;
}
function playerGames(p) { return Object.values(p.pool).reduce((a, v) => a + v[0], 0); }

function emptyGame() {
  const side = () => ({ picks: Object.fromEntries(ROLES.map((r) => [r, ""])), bans: ["", "", "", "", ""] });
  return { us: side(), them: side(), winner: null, locked: false };
}
function newSeries(us, them) { return { us, them, current: 0, games: Array.from({ length: BO }, emptyGame) }; }
function seriesKey() { return `fr:${S.us}:${S.them}`; }
function save() { store.set(seriesKey(), S); store.set("fr:last", { us: S.us, them: S.them }); }

const norm = (c) => (c || "").trim();
function picksOf(g) { return [...Object.values(g.us.picks), ...Object.values(g.them.picks)].map(norm).filter(Boolean); }
function burnedBefore(idx) {
  const b = new Map();
  for (let i = 0; i < idx; i++) for (const c of picksOf(S.games[i])) b.set(c, i + 1);
  return b; // champ -> game number it was burned in
}
function unavailable(idx) {
  const u = new Set(burnedBefore(idx).keys());
  const g = S.games[idx];
  for (const c of picksOf(g)) u.add(c);
  for (const c of [...g.us.bans, ...g.them.bans].map(norm)) if (c) u.add(c);
  return u;
}
const gamesLeft = (idx) => {
  const w = winsSoFar(idx);
  const need = Math.ceil(BO / 2);
  return Math.min(BO - idx, (need - w.us) + (need - w.them) - 1);
};
function winsSoFar(idx) {
  const w = { us: 0, them: 0 };
  for (let i = 0; i < idx; i++) if (S.games[i].winner) w[S.games[i].winner]++;
  return w;
}

function comfortLeft(p, unav) {
  return Object.entries(p.pool).filter(([c, v]) => v[0] >= CMIN && !unav.has(c)).sort((a, b) => b[1][0] - a[1][0]);
}

/** Likely picks for one player: recency-weighted volume x win rate, still available. */
function likelyPicks(p, unav, k = 3) {
  return Object.entries(p.pool)
    .filter(([c]) => !unav.has(c))
    .map(([c, v]) => ({ c, g: v[0], w: v[1], r: v[2], s: (v[0] + 1.5 * v[2]) * (0.6 + v[1] / Math.max(1, v[0])) }))
    .sort((a, b) => b.s - a.s)
    .slice(0, k);
}

/** Pool-pressure ban ranking: how much of a player's remaining comfort a ban removes,
 *  weighted by volume, win rate and recency, and amplified when the pool is already shallow. */
function banCalls(enemy, unav, idx, enemySide) {
  const byRole = rosterByRole(enemy);
  const lockedRoles = new Set(ROLES.filter((r) => norm(S.games[idx][enemySide].picks[r])));
  const left = gamesLeft(idx);
  const calls = [];
  for (const r of ROLES) {
    const p = byRole[r];
    if (!p || lockedRoles.has(r)) continue;
    const total = playerGames(p) || 1;
    const comfort = comfortLeft(p, unav);
    const depth = comfort.length;
    for (const [c, v] of comfort.slice(0, 4)) {
      const share = v[0] / total;
      const wr = v[1] / v[0];
      const pressure = depth <= left ? 1.6 : depth <= left + 2 ? 1.25 : 1;
      calls.push({ c, p, r, g: v[0], wr, recent: v[2], depth, left,
        s: share * (0.6 + wr) * (1 + v[2] / Math.max(1, v[0])) * pressure });
    }
  }
  calls.sort((a, b) => b.s - a.s);
  const seen = new Set();
  return calls.filter((x) => !seen.has(x.c) && seen.add(x.c)).slice(0, 5);
}

function denyCalls(us, them, unav) {
  const a = rosterByRole(us), b = rosterByRole(them);
  const out = [];
  for (const r of ROLES) {
    if (!a[r] || !b[r]) continue;
    for (const [c, v] of comfortLeft(a[r], unav)) {
      const o = b[r].pool[c];
      if (o && o[0] >= CMIN) out.push({ c, r, us: a[r], them: b[r], ug: v[0], uw: v[1], tg: o[0], tw: o[1], s: Math.min(v[0], o[0]) });
    }
  }
  return out.sort((x, y) => y.s - x.s).slice(0, 6);
}

/* ---------------- board rendering ---------------- */
function render() {
  const us = teamById(S.us), them = teamById(S.them);
  const idx = S.current;
  const g = S.games[idx];
  const unav = unavailable(idx);
  const burned = burnedBefore(idx);

  // game tabs
  const w = winsSoFar(BO);
  $("#gameTabs").innerHTML = S.games.map((gm, i) => {
    const res = gm.winner ? `<span class="res">${gm.winner === "us" ? "W" : "L"}</span>` : "";
    return `<button class="${i === idx ? "active" : ""} ${gm.locked ? "done" : ""}" data-g="${i}">Game ${i + 1}${res}</button>`;
  }).join("") + `<span class="chip">Series ${w.us}-${w.them}</span>`;
  $("#draftTitle").textContent = `Game ${idx + 1} - up to ${gamesLeft(idx)} game(s) left incl. this one`;

  // draft inputs
  const sideHTML = (key, team) => {
    const gs = g[key];
    const slots = ROLES.map((r) => {
      const v = gs.picks[r];
      const bad = v && burned.has(norm(v));
      return `<div class="slot"><span class="role">${r}</span><input list="champList" data-side="${key}" data-role="${r}" value="${esc(v)}" placeholder="${esc(ROLE_NAME[r])} pick" class="${bad ? "bad" : ""}" ${bad ? `title="Burned in Game ${burned.get(norm(v))}"` : ""} ${gs === g.us || gs === g.them ? "" : ""}></div>`;
    }).join("");
    const bans = gs.bans.map((v, i) => `<input list="champList" data-side="${key}" data-ban="${i}" value="${esc(v)}" placeholder="B${i + 1}">`).join("");
    return `<h3>${esc(team.name)}</h3>${slots}<div class="label-sm">Bans</div><div class="bans">${bans}</div>`;
  };
  $("#draftUs").className = "side us"; $("#draftUs").innerHTML = sideHTML("us", us);
  $("#draftThem").className = "side them"; $("#draftThem").innerHTML = sideHTML("them", them) +
    `<div class="winner">Result: <button data-win="us" class="${g.winner === "us" ? "on" : ""}">${esc(us.name)} won</button><button data-win="them" class="${g.winner === "them" ? "on" : ""}">${esc(them.name)} won</button></div>`;
  if (g.locked) document.querySelectorAll("#draftUs input, #draftThem input").forEach((el) => (el.disabled = true));

  // burned
  $("#burnCount").textContent = `${burned.size} champions`;
  $("#burned").innerHTML = burned.size ? [...burned].map(([c, n]) => `<span class="chip burn">${esc(c)}<span class="g">G${n}</span></span>`).join("") : `<span class="empty">Nothing burned yet - Game 1 has the full pool.</span>`;

  // ban calls
  const bans = banCalls(them, unav, idx, "them");
  $("#banCalls").innerHTML = bans.length ? bans.map((b) => `<li><b>${esc(b.c)}</b> <span class="chip them">${esc(b.p.name)} · ${b.r}</span>
    <span class="why">${b.g} pro games on it, ${pct(b.wr * b.g, b.g)}% WR, ${b.recent} in the last ${D.meta.recentDays} days.
    Banning it leaves ${esc(b.p.name)} ${b.depth - 1} comfort pick(s) for up to ${b.left} game(s)${b.depth - 1 < b.left ? " - <b>pool runs out</b>" : ""}.</span></li>`).join("")
    : `<li class="empty">No comfort picks left to target - their remaining picks are all low-sample.</li>`;

  // their likely picks
  const rr = rosterByRole(them);
  $("#theirPicks").innerHTML = ROLES.map((r) => {
    const p = rr[r];
    if (!p) return "";
    const locked = norm(g.them.picks[r]);
    const body = locked ? `<span class="chip them">${esc(locked)} <span class="g">locked</span></span>` :
      likelyPicks(p, unav).map((x) => `<span class="chip them" title="${esc(p.name)}: ${x.g} games, ${pct(x.w, x.g)}% WR, ${x.r} recent">${esc(x.c)} <span class="g">${x.g}g · ${pct(x.w, x.g)}%</span></span>`).join("") || `<span class="empty">pool exhausted</span>`;
    return `<div class="r"><span class="role">${r}</span><div><div class="muted" style="font-size:12px">${esc(p.name)}</div><div class="chips">${body}</div></div></div>`;
  }).join("");

  // pool health
  const left = gamesLeft(idx);
  const health = (team) => {
    const r = rosterByRole(team);
    return ROLES.map((role) => {
      const p = r[role];
      if (!p) return "";
      const c = comfortLeft(p, unav);
      const all = Object.values(p.pool).filter((v) => v[0] >= CMIN).length || 1;
      const cls = c.length < left ? "dry" : c.length < left + 2 ? "tight" : "";
      return `<div class="ph ${cls}"><div class="row"><span>${role} ${esc(p.name)}</span><span>${c.length}/${all}</span></div>
        <div class="bar"><i style="width:${Math.round((100 * c.length) / all)}%"></i></div>
        <div class="left">${c.slice(0, 4).map(([n]) => esc(n)).join(", ") || "no comfort picks left"}</div></div>`;
    }).join("");
  };
  $("#usHealthTitle").textContent = us.name; $("#themHealthTitle").textContent = them.name;
  $("#usHealth").innerHTML = health(us); $("#themHealth").innerHTML = health(them);

  // deny
  const deny = denyCalls(us, them, unav);
  $("#denyCalls").innerHTML = deny.length ? deny.map((d) => `<li><b>${esc(d.c)}</b> <span class="muted">${d.r}</span>
    <span class="why">${esc(d.us.name)} ${d.ug}g/${pct(d.uw, d.ug)}% · ${esc(d.them.name)} ${d.tg}g/${pct(d.tw, d.tg)}%</span></li>`).join("")
    : `<li class="empty">No shared comfort picks left in any role.</li>`;
}

/* ---------------- auto-draft (demo / what-if) ---------------- */
function autoDraft() {
  const idx = S.current, g = S.games[idx];
  if (g.locked) return;
  const us = teamById(S.us), them = teamById(S.them);
  // bans: each side bans the other's top pool-pressure targets
  const fillBans = (sideKey, enemy, enemySide) => {
    const calls = banCalls(enemy, unavailable(idx), idx, enemySide);
    g[sideKey].bans = g[sideKey].bans.map((b, i) => b || (calls[i] ? calls[i].c : ""));
  };
  fillBans("us", them, "them"); fillBans("them", us, "us");
  // picks: alternate roles, best available for each player
  for (const r of ROLES) for (const [key, team] of [["us", us], ["them", them]]) {
    if (norm(g[key].picks[r])) continue;
    const p = rosterByRole(team)[r];
    const best = p && likelyPicks(p, unavailable(idx), 1)[0];
    if (best) g[key].picks[r] = best.c;
  }
  save(); render();
}

/* ---------------- scout view ---------------- */
function renderScout() {
  const t = teamById(S.them);
  const bg = (n) => t.byGame[n] || [0, 0];
  const late = ["3", "4", "5"].reduce((a, n) => [a[0] + bg(n)[0], a[1] + bg(n)[1]], [0, 0]);
  const early = ["1", "2"].reduce((a, n) => [a[0] + bg(n)[0], a[1] + bg(n)[1]], [0, 0]);
  $("#scoutHead").innerHTML = `<span class="big">${esc(t.name)}</span>
    ${stat(`${t.wins}-${t.games - t.wins}`, `games (${pct(t.wins, t.games)}%)`)}
    ${stat(`${pct(t.side.blue[1], t.side.blue[0])}%`, `blue WR, n=${t.side.blue[0]}`)}
    ${stat(`${pct(t.side.red[1], t.side.red[0])}%`, `red WR, n=${t.side.red[0]}`)}
    ${stat(`${pct(early[1], early[0])}%`, `G1-2 WR, n=${early[0]}`)}
    ${stat(`${pct(late[1], late[0])}%`, `G3+ WR, n=${late[0]}`)}
    ${stat(t.league, `last seen ${t.lastDate}`)}`;

  // key facts with evidence
  const facts = [];
  const fp = Object.entries(t.firstPick);
  const fpN = fp.reduce((a, [, n]) => a + n, 0);
  if (fp.length) facts.push({ s: fp[0][1] / Math.max(1, fpN), html: `<b>First pick goes to ${esc(fp[0][0])}</b><span class="why">${fp[0][1]} of their ${fpN} first picks. Next: ${fp.slice(1, 3).map(([c, n]) => `${esc(c)} (${n})`).join(", ")}.</span>` });
  if (late[0] >= 4) {
    const d = pct(late[1], late[0]) - pct(early[1], early[0]);
    facts.push({ s: Math.abs(d) / 40, html: `<b>${d < 0 ? "They fade" : "They get stronger"} deep in Fearless series</b><span class="why">G3+ win rate ${pct(late[1], late[0])}% (n=${late[0]}) vs ${pct(early[1], early[0])}% in G1-2 (n=${early[0]}).</span>` });
  }
  const sd = pct(t.side.blue[1], t.side.blue[0]) - pct(t.side.red[1], t.side.red[0]);
  facts.push({ s: Math.abs(sd) / 40, html: `<b>${sd >= 0 ? "Better on blue" : "Better on red"} by ${Math.abs(sd)} pts</b><span class="why">Blue ${pct(t.side.blue[1], t.side.blue[0])}% (n=${t.side.blue[0]}), red ${pct(t.side.red[1], t.side.red[0])}% (n=${t.side.red[0]}). Use side selection when you have it.</span>` });
  for (const k of ["firstGrub", "firstDragon", "firstHerald"]) {
    const [tk, n] = t.obj[k];
    if (n >= 8) facts.push({ s: Math.abs(tk / n - 0.5) * 1.6, html: `<b>${label(k)}: ${pct(tk, n)}%</b><span class="why">Took it first in ${tk} of ${n} games${tk ? `, avg ${mmss(t.obj[k][2] / tk)} (league ${mmss(D.meta.leagueObj[k])})` : ""}.</span>` });
  }
  const shallow = t.roster.map((p) => ({ p, n: Object.values(p.pool).filter((v) => v[0] >= CMIN).length })).sort((a, b) => a.n - b.n)[0];
  if (shallow) facts.push({ s: shallow.n <= 6 ? 0.9 : 0.2, html: `<b>Shallowest pool: ${esc(shallow.p.name)} (${shallow.p.role})</b><span class="why">Only ${shallow.n} champions with ${CMIN}+ pro games. Fearless pressure there first.</span>` });
  facts.sort((a, b) => b.s - a.s);
  $("#keyFacts").innerHTML = facts.slice(0, 3).map((f) => `<li>${f.html}</li>`).join("");

  $("#prioPicks").innerHTML = table(["Champion", "Games", "WR", "Recent"], Object.entries(t.picks).slice(0, 12).map(([c, v]) => [esc(c), v[0], `${pct(v[1], v[0])}%`, v[2]]));
  $("#banTables").innerHTML = table(["They ban", "P1", "All"], Object.entries(t.bans).sort((a, b) => b[1][1] - a[1][1]).slice(0, 6).map(([c, v]) => [esc(c), v[1], v[0]]))
    + `<div style="height:10px"></div>` + table(["Banned vs them (P1)", "n"], Object.entries(t.bansVs).slice(0, 6).map(([c, n]) => [esc(c), n]));
  $("#pools").innerHTML = t.roster.map((p) => `<div class="pool"><div class="who">${esc(p.name)} <span>${p.role} · ${playerGames(p)} games</span></div>
    <div class="chips">${Object.entries(p.pool).slice(0, 10).map(([c, v]) => `<span class="chip ${v[0] >= CMIN ? "them" : ""}">${esc(c)} <span class="g">${v[0]}g · ${pct(v[1], v[0])}%</span></span>`).join("")}</div></div>`).join("");
  $("#objectives").innerHTML = table(["Objective", "First-to", "Avg time", "League"], Object.entries(t.obj).map(([k, v]) =>
    [label(k), `${pct(v[0], v[1])}% <span class="muted">(${v[0]}/${v[1]})</span>`, v[0] ? mmss(v[2] / v[0]) : "-", mmss(D.meta.leagueObj[k])]));
  const lateCounts = {};
  for (const n of ["3", "4", "5"]) for (const [c, k] of Object.entries(t.pickByGame[n] || {})) lateCounts[c] = (lateCounts[c] || 0) + k;
  const lt = Object.entries(lateCounts).sort((a, b) => b[1] - a[1]).slice(0, 12);
  $("#lateSeries").innerHTML = lt.length ? `<div class="chips">${lt.map(([c, n]) => `<span class="chip">${esc(c)} <span class="g">${n}</span></span>`).join("")}</div><p class="hint" style="margin-top:8px">What they fall back to once their first-choice picks are burned (n = ${late[0]} games).</p>` : `<p class="empty">No Game 3+ data.</p>`;
}
const stat = (v, k) => `<div class="stat"><span class="v">${esc(v)}</span><span class="k">${esc(k)}</span></div>`;
const label = (k) => ({ firstBlood: "First blood", firstGrub: "First voidgrub", firstDragon: "First dragon", firstHerald: "First herald", firstTower: "First tower", firstBaron: "First baron" }[k] || k);
function table(head, rows) {
  return `<table><thead><tr>${head.map((h, i) => `<th class="${i ? "num" : ""}">${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((c, i) => `<td class="${i ? "num" : ""}">${c}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}

/* ---------------- insights view ---------------- */
function renderInsights() {
  const bg = D.insights.byGame;
  const ns = Object.keys(bg);
  const edge = ns.map((n) => ({ n, v: pct(bg[n].edgeWins, bg[n].edgeGames), k: bg[n].edgeGames }));
  const nw = ns.map((n) => ({ n, v: Math.round((1000 * bg[n].newPicks) / bg[n].picks) / 10, k: bg[n].picks }));
  const cf = ns.map((n) => ({ n, v: Math.round((1000 * bg[n].comfortPicks) / bg[n].picks) / 10, k: bg[n].picks }));
  const g5 = bg["5"], g1 = bg["1"], g3 = bg["3"];
  $("#edgeText").innerHTML = `Win rate of the team that fielded more comfort picks (${CMIN}+ prior pro games on that champion, counted only from games before the match). Game 1: <b>${pct(g1.edgeWins, g1.edgeGames)}%</b> (n=${g1.edgeGames}), Game 3: <b>${pct(g3.edgeWins, g3.edgeGames)}%</b> (n=${g3.edgeGames}), Game 5: <b>${pct(g5.edgeWins, g5.edgeGames)}%</b> (n=${g5.edgeGames} - too few to call). Dashed line = 50%. Comfort is worth a few points in every game, so spending it early is a real trade-off.`;
  $("#edgeChart").innerHTML = bars(edge, 100, "%", 50);
  $("#newText").innerHTML = `Share of picks on a champion the player had <b>never</b> played in a pro game in this data set: ${nw[0].v}% in Game 1 rising to ${nw[nw.length - 1].v}% in Game 5. Comfort-pick share falls from ${cf[0].v}% to ${cf[cf.length - 1].v}%.`;
  $("#newChart").innerHTML = bars(nw, 40, "%");
  const leagues = Object.keys(D.insights.edgeByLeague).filter((l) => l !== "LTA" && l !== "Other");
  $("#leagueTable").innerHTML = table(["League", ...ns.map((n) => `G${n}`)], leagues.map((l) => [l, ...ns.map((n) => {
    const v = D.insights.edgeByLeague[l][n]; return v ? `${pct(v[1], v[0])}% <span class="muted">n=${v[0]}</span>` : "-";
  })]));
  $("#method").textContent = `Data: ${D.meta.games} games / ${D.meta.series} series, ${D.meta.first} to ${D.meta.last} (LCK, LEC, LCS, LTA). Insight window starts ${D.insights.from} so players have history. Games where both teams had equal comfort counts are excluded from the edge rate. Roles inferred from laning positions (90-420 s).`;
}
function bars(data, max, unit, ref) {
  const W = 520, H = 200, pad = 28, bw = (W - pad * 2) / data.length;
  const y = (v) => H - pad - ((H - pad * 2) * v) / max;
  const refLine = ref != null ? `<line x1="${pad}" x2="${W - pad}" y1="${y(ref)}" y2="${y(ref)}" stroke="#3a4a5a" stroke-dasharray="4 4"/>` : "";
  return `<svg viewBox="0 0 ${W} ${H}" role="img">${refLine}${data.map((d, i) => {
    const x = pad + i * bw + bw * 0.18, w = bw * 0.64;
    return `<rect x="${x}" y="${y(d.v)}" width="${w}" height="${H - pad - y(d.v)}" rx="4" fill="#38b6ff" opacity="${0.55 + (0.45 * i) / data.length}"/>
      <text x="${x + w / 2}" y="${y(d.v) - 6}" text-anchor="middle" style="fill:#e6edf3;font-weight:600">${d.v}${unit}</text>
      <text x="${x + w / 2}" y="${H - pad + 14}" text-anchor="middle">Game ${d.n}</text>
      <text x="${x + w / 2}" y="${H - pad + 26}" text-anchor="middle">n=${d.k}</text>`;
  }).join("")}</svg>`;
}

/* ---------------- wiring ---------------- */
function loadSeries(us, them) {
  const saved = store.get(`fr:${us}:${them}`);
  S = saved && saved.games && saved.games.length === BO ? saved : newSeries(us, them);
  render(); renderScout();
}

function bind() {
  document.addEventListener("click", (e) => {
    const t = e.target.closest("button");
    if (!t) return;
    if (t.dataset.view) {
      document.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-selected", String(b === t)));
      document.querySelectorAll(".view").forEach((v) => (v.hidden = v.id !== `view-${t.dataset.view}`));
      store.set("fr:view", t.dataset.view);
    } else if (t.dataset.g != null) { S.current = +t.dataset.g; save(); render(); }
    else if (t.dataset.win) { const g = S.games[S.current]; g.winner = g.winner === t.dataset.win ? null : t.dataset.win; save(); render(); }
    else if (t.id === "nextGame") {
      S.games[S.current].locked = true;
      const w = winsSoFar(BO);
      if (S.current < BO - 1 && Math.max(w.us, w.them) < Math.ceil(BO / 2)) S.current++;
      save(); render();
    } else if (t.id === "resetSeries") { S = newSeries(S.us, S.them); save(); render(); }
    else if (t.id === "autoGame") autoDraft();
  });
  document.addEventListener("change", (e) => {
    const el = e.target;
    if (el.id === "us" || el.id === "them") {
      if ($("#us").value === $("#them").value) return;
      loadSeries($("#us").value, $("#them").value); save();
      return;
    }
    if (!el.dataset.side) return;
    const gs = S.games[S.current][el.dataset.side];
    const v = canonical(el.value);
    if (el.dataset.role) gs.picks[el.dataset.role] = v; else gs.bans[+el.dataset.ban] = v;
    save(); render();
  });
}
function canonical(v) {
  const s = norm(v).toLowerCase();
  return D.meta.champions.find((c) => c.toLowerCase() === s) || norm(v);
}

async function main() {
  try {
    D = await (await fetch("data/aggregates.json")).json();
  } catch (err) {
    document.querySelector("main").innerHTML = `<div class="panel"><h2>No data yet</h2><p>Run <code>python pipeline/extract.py</code> then <code>python pipeline/aggregate.py</code> to build <code>web/data/aggregates.json</code> from your local GRID data clone, then serve <code>web/</code>.</p></div>`;
    return;
  }
  CMIN = D.insights.comfortMin;
  document.querySelectorAll(".cmin").forEach((e) => (e.textContent = CMIN));
  $("#fearlessCheck").textContent = D.meta.fearlessRepeats;
  $("#champList").innerHTML = D.meta.champions.map((c) => `<option value="${esc(c)}">`).join("");
  const teams = [...D.teams].sort((a, b) => a.name.localeCompare(b.name));
  const opts = teams.map((t) => `<option value="${t.id}">${esc(t.name)} (${t.league})</option>`).join("");
  $("#us").innerHTML = opts; $("#them").innerHTML = opts;
  const last = store.get("fr:last");
  const c9 = teams.find((t) => /cloud9/i.test(t.name)) || teams[0];
  const us = last && teamById(last.us) ? last.us : c9.id;
  const sameLeague = teams.filter((t) => t.league === teamById(us).league && t.id !== us).sort((a, b) => b.games - a.games);
  const them = last && teamById(last.them) ? last.them : (sameLeague[0] || teams.find((t) => t.id !== us)).id;
  $("#us").value = us; $("#them").value = them;
  bind();
  loadSeries(us, them);
  renderInsights();
  const v = store.get("fr:view");
  if (v) document.querySelector(`.tabs button[data-view="${v}"]`)?.click();
  $("#foot").textContent = `${D.meta.source} ${D.meta.games} games, ${D.meta.first} to ${D.meta.last}. Built with JetBrains tools for Sky's The Limit 2026.`;
}
main();
