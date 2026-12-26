/**
 * FearlessGrid — Application Controller (Dual-Mode Live Python API + Static Fallback)
 * Coordinates:
 * - Backend detection (GET /api/health, GET /api/teams) with seamless static-engine fallback
 * - Bespoke geometric team crests in Topbar, Draft 5v5 Centerpiece, Scouting Masthead & Match Feed
 * - Tab 1 (DRAFT): BO5 Hard Fearless, ⋯ popover controls, CHAMPION SELECT vs COACH INTEL
 * - Tab 2 (SCOUTING): Full-bleed magazine editorial switcher (FEARLESS SHIFT | CHAMPION TENDENCIES | COUNTER-PLAYBOOK)
 * - Tab 3 (MATCH FEED): Full-width horizontal broadcast ingest masthead + edge-to-edge horizontal game strips
 */

import {
  CHAMPION_CATALOG,
  DRAFT_SEQUENCE,
  buildStaticBriefMarkdown,
  evaluateDraftStatic,
  getSampleSeriesObject,
  getStaticGame3Scenario,
  getStaticHealth,
  getStaticScouting,
  getStaticTeams,
  parseGridTextClientSide,
  registerChampionsFromBackend,
} from './static-engine.js';
import { LEGAL_DISCLAIMER, getPortraitUrl } from './ddragon.js';
import { renderTeamLogo } from './team-crests.js';
import { renderDraftView } from './draft-view.js';
import { renderScoutingView } from './scouting-view.js';

function esc(val) {
  return String(val ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function createEmptyGames() {
  const games = {};
  for (let i = 1; i <= 5; i++) {
    games[i] = {
      game_number: i,
      actions: [],
      redoStack: [],
      swapped: false,
      blue_picks: [],
      red_picks: [],
      blue_bans: [],
      red_bans: [],
    };
  }
  return games;
}

const state = {
  isLiveBackend: false,
  mode: 'demo_fallback',
  health: null,
  activeTab: 'draft',
  centerMode: 'pool',
  scoutPanel: 'shift',
  teams: [],
  champions: CHAMPION_CATALOG.slice(),
  featuredScenarios: [],
  blueTeamId: 'demo-c9',
  redTeamId: 'demo-tl',
  activeGame: 1,
  games: createEmptyGames(),
  searchQuery: '',
  roleFilter: 'ALL',
  hideLocked: false,
  exhaustSide: 'red',
  tendencyTab: 'picks',
  riftLayer: 'all',
  lastEval: null,
  lastScout: null,
  isEvaluating: false,
  lastBriefMarkdown: '',
  lastBriefFilename: 'fearlessgrid_brief.md',
  hasIngestedFeed: false,
};

// ============================================================================
// API ADAPTER WITH ZERO-ERROR STATIC FALLBACK
// ============================================================================

async function fetchJson(url, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4500);
  try {
    const res = await fetch(url, { ...options, signal: controller.signal });
    clearTimeout(timer);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (err) {
    clearTimeout(timer);
    throw err;
  }
}

async function apiBootstrap() {
  try {
    const health = await fetchJson('./api/health');
    const teamsResp = await fetchJson('./api/teams');
    state.isLiveBackend = true;
    state.health = health;
    state.mode = health.mode || teamsResp.mode || 'live_grid_745';
    state.teams = teamsResp.teams || [];
    state.featuredScenarios = teamsResp.featured_scenarios || [];
    if (Array.isArray(teamsResp.champions) && teamsResp.champions.length > 0) {
      registerChampionsFromBackend(teamsResp.champions);
      state.champions = teamsResp.champions;
    }
    state.blueTeamId = teamsResp.default_blue_team_id || health.cloud9_team_id || state.teams[0]?.id || 'demo-c9';
    state.redTeamId = teamsResp.default_red_team_id || state.teams.find((t) => t.id !== state.blueTeamId)?.id || state.teams[0]?.id || 'demo-tl';
  } catch {
    state.isLiveBackend = false;
    state.health = getStaticHealth();
    state.mode = 'demo_fallback';
    const teamsResp = getStaticTeams();
    state.teams = teamsResp.teams;
    state.champions = teamsResp.champions;
    state.featuredScenarios = teamsResp.featured_scenarios;
    state.blueTeamId = teamsResp.default_blue_team_id;
    state.redTeamId = teamsResp.default_red_team_id;
  }
}

function findTeamById(id) {
  return state.teams.find((t) => String(t.id) === String(id)) || { id, name: String(id) };
}

function getGameSides(gameNum) {
  const g = state.games[gameNum];
  if (g && g.swapped) {
    return { blue: state.redTeamId, red: state.blueTeamId };
  }
  return { blue: state.blueTeamId, red: state.redTeamId };
}

function buildEvaluateRequestPayload() {
  const { blue, red } = getGameSides(state.activeGame);
  const gamesList = [];
  for (let i = 1; i <= 5; i++) {
    const g = state.games[i];
    const sides = getGameSides(i);
    gamesList.push({
      game_number: i,
      blue_team_id: sides.blue,
      red_team_id: sides.red,
      winner: g.winner || null,
      actions: g.actions || [],
      blue_picks: g.actions?.length ? undefined : g.blue_picks,
      red_picks: g.actions?.length ? undefined : g.red_picks,
      blue_bans: g.actions?.length ? undefined : g.blue_bans,
      red_bans: g.actions?.length ? undefined : g.red_bans,
    });
  }
  return {
    blue_team_id: blue,
    red_team_id: red,
    active_game: state.activeGame,
    games: gamesList,
  };
}

async function evaluateAndRenderDraft() {
  const payload = buildEvaluateRequestPayload();
  let evalData;
  if (state.isLiveBackend) {
    try {
      evalData = await fetchJson('./api/draft/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
    } catch {
      evalData = evaluateDraftStatic(payload);
    }
  } else {
    evalData = evaluateDraftStatic(payload);
  }
  state.lastEval = evalData;
  renderDraftView(state, evalData, {
    onSelectChampion: handleSelectChampion,
  });
}

async function fetchAndRenderScouting() {
  const opponentId = state.redTeamId;
  const homeId = state.blueTeamId;
  let scoutData;
  if (state.isLiveBackend) {
    try {
      const qs = new URLSearchParams({ team: opponentId, vs: homeId }).toString();
      scoutData = await fetchJson(`./api/scout?${qs}`);
    } catch {
      scoutData = getStaticScouting(opponentId, homeId);
    }
  } else {
    scoutData = getStaticScouting(opponentId, homeId);
  }
  state.lastScout = scoutData;
  renderScoutingView(state, scoutData);
}

// ============================================================================
// HEADER CHROME, BESPOKE TOPBAR CRESTS & TOAST
// ============================================================================

function renderTopbarCrests() {
  const bSlot = document.getElementById('topbar-blue-crest');
  const rSlot = document.getElementById('topbar-red-crest');
  if (bSlot) bSlot.innerHTML = renderTeamLogo(findTeamById(state.blueTeamId), 24, { surface: 'light' });
  if (rSlot) rSlot.innerHTML = renderTeamLogo(findTeamById(state.redTeamId), 24, { surface: 'light' });
}

function renderHeaderChrome() {
  const badge = document.getElementById('provenance-badge');
  const text = document.getElementById('provenance-text');
  const footerNotice = document.getElementById('footer-license-notice');
  const runtimeNote = document.getElementById('compliance-runtime-note');

  const isLiveGrid = state.isLiveBackend && state.mode === 'live_grid_745';
  const seriesCount = state.health?.series_count ?? state.health?.summary?.valid_series_count ?? 745;
  const gamesCount = state.health?.valid_games_count ?? state.health?.summary?.total_valid_games ?? 0;

  if (badge && text) {
    badge.classList.toggle('mode-static', !isLiveGrid);
    if (isLiveGrid) {
      text.textContent = 'LIVE';
    } else if (state.isLiveBackend) {
      text.textContent = 'DEMO FALLBACK';
    } else {
      text.textContent = 'STATIC DEMO MODE';
    }
  }

  if (footerNotice) {
    footerNotice.textContent = LEGAL_DISCLAIMER;
  }

  if (runtimeNote) {
    runtimeNote.textContent = isLiveGrid
      ? `${seriesCount} SERIES · ${gamesCount.toLocaleString()} GAMES · ${state.teams.length} TEAMS`
      : `STATIC DEMO`;
  }

  const selBlue = document.getElementById('select-blue-team');
  const selRed = document.getElementById('select-red-team');
  if (selBlue && selRed) {
    const opts = state.teams.map((t) => `<option value="${esc(t.id)}">${esc(t.name)}</option>`).join('');
    selBlue.innerHTML = opts;
    selRed.innerHTML = opts;
    selBlue.value = state.blueTeamId;
    selRed.value = state.redTeamId;
  }

  renderTopbarCrests();
}

let toastTimer = null;
function showToast(msg, isError = false) {
  const el = document.getElementById('fg-toast');
  if (!el) return;
  el.textContent = msg;
  el.classList.toggle('toast-error', isError);
  el.classList.remove('hidden');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add('hidden'), 1800);
}

// ============================================================================
// POPOVER CONTROL (#btn-draft-more)
// ============================================================================

function setMoreMenuOpen(open) {
  const btn = document.getElementById('btn-draft-more');
  const menu = document.getElementById('draft-more-menu');
  if (!btn || !menu) return;
  menu.classList.toggle('hidden', !open);
  btn.setAttribute('aria-expanded', String(open));
}

// ============================================================================
// DRAFT WORKSPACE HANDLERS
// ============================================================================

async function handleSelectChampion(championName) {
  if (state.isEvaluating) return;
  const g = state.games[state.activeGame];
  if (!g) return;
  const evalData = state.lastEval;
  if (evalData?.is_complete) return;

  const locks = evalData?.global_lockouts || {};
  if (locks[championName]) {
    showToast(`LOCKED IN GAME ${locks[championName]} — HARD FEARLESS`, true);
    return;
  }
  if ((g.actions || []).some((a) => a.champion === championName)) return;

  const nextIdx = (g.actions || []).length;
  const seq = DRAFT_SEQUENCE[nextIdx];
  if (!seq) return;

  state.isEvaluating = true;
  try {
    g.actions.push({
      sequence: seq.sequence,
      side: seq.side,
      type: seq.type,
      action: seq.type,
      champion: championName,
    });
    g.redoStack = [];
    await evaluateAndRenderDraft();
  } finally {
    state.isEvaluating = false;
  }
}

async function handleUndo() {
  setMoreMenuOpen(false);
  const g = state.games[state.activeGame];
  if (!g || g.actions.length === 0) return;
  g.redoStack.push(g.actions.pop());
  await evaluateAndRenderDraft();
}

async function handleRedo() {
  setMoreMenuOpen(false);
  const g = state.games[state.activeGame];
  if (!g || g.redoStack.length === 0) return;
  g.actions.push(g.redoStack.pop());
  await evaluateAndRenderDraft();
}

async function handleAutoStep() {
  if (state.isEvaluating) return;
  const g = state.games[state.activeGame];
  const used = new Set((g?.actions || []).map((a) => a.champion));
  const recs = state.lastEval?.recommendations?.top_actions || [];
  const top = recs.find((r) => r && r.champion && !used.has(r.champion));
  if (!top) return;
  await handleSelectChampion(top.champion);
}

async function handleSwapSides() {
  setMoreMenuOpen(false);
  const g = state.games[state.activeGame];
  if (!g) return;
  g.swapped = !g.swapped;
  await evaluateAndRenderDraft();
  showToast(`GAME ${state.activeGame} SIDES SWAPPED`);
}

async function handleResetSeries() {
  setMoreMenuOpen(false);
  state.games = createEmptyGames();
  state.activeGame = 1;
  await evaluateAndRenderDraft();
  showToast('BO5 SERIES RESET');
}

async function handleLoadGame3Scenario() {
  setMoreMenuOpen(false);
  const scenario =
    state.featuredScenarios.find((s) => Number(s.current_game_number) === 3 && (s.prior_games?.length || 0) >= 2) ||
    state.featuredScenarios.find((s) => Number(s.current_game_number) >= 3 && (s.prior_games?.length || 0) >= 2) ||
    state.featuredScenarios[0] ||
    getStaticGame3Scenario();

  state.games = createEmptyGames();

  const hasBlue = state.teams.some((t) => String(t.id) === String(scenario.blue_team_id));
  const hasRed = state.teams.some((t) => String(t.id) === String(scenario.red_team_id));
  if (hasBlue && hasRed) {
    state.blueTeamId = String(scenario.blue_team_id);
    state.redTeamId = String(scenario.red_team_id);
    const selBlue = document.getElementById('select-blue-team');
    const selRed = document.getElementById('select-red-team');
    if (selBlue) selBlue.value = state.blueTeamId;
    if (selRed) selRed.value = state.redTeamId;
    renderTopbarCrests();
  }

  const priorGames = scenario.prior_games || [];
  priorGames.forEach((pg, idx) => {
    const gNum = Number(pg.game_number || (idx + 1));
    if (gNum < 1 || gNum > 5) return;
    const bBans = pg.blue_bans || [];
    const rBans = pg.red_bans || [];
    const bPicks = pg.blue_picks || [];
    const rPicks = pg.red_picks || [];

    const actions = [];
    let bb = 0, rb = 0, bp = 0, rp = 0;
    DRAFT_SEQUENCE.forEach((seq) => {
      let ch = null;
      if (seq.type === 'ban') {
        ch = seq.side === 'blue' ? bBans[bb++] : rBans[rb++];
      } else {
        ch = seq.side === 'blue' ? bPicks[bp++] : rPicks[rp++];
      }
      if (ch) {
        actions.push({ sequence: seq.sequence, side: seq.side, type: seq.type, action: seq.type, champion: ch });
      }
    });

    state.games[gNum] = {
      game_number: gNum,
      actions,
      redoStack: [],
      swapped: String(pg.blue_team_id) === String(state.redTeamId),
      blue_picks: bPicks,
      red_picks: rPicks,
      blue_bans: bBans,
      red_bans: rBans,
      winner: pg.winner_team_id || null,
    };
  });

  const targetGame = Math.min(5, Math.max(3, Number(scenario.current_game_number || (priorGames.length + 1))));
  state.activeGame = targetGame;

  if (Array.isArray(scenario.seed_actions) && scenario.seed_actions.length > 0) {
    state.games[targetGame].actions = scenario.seed_actions.map((a) => ({ ...a }));
  }

  await evaluateAndRenderDraft();
  await fetchAndRenderScouting();
  const lockCount = state.lastEval?.global_lockout_count ?? 20;
  showToast(`GAME ${targetGame} LOADED · ${lockCount} LOCKED`);
}

// ============================================================================
// PRE-MATCH BRIEF EXPORT & PRINT MODAL
// ============================================================================

async function generateBriefMarkdown() {
  if (state.isLiveBackend) {
    try {
      const payload = {
        team_id: state.redTeamId,
        vs_team_id: state.blueTeamId,
        ...buildEvaluateRequestPayload(),
      };
      const resp = await fetchJson('./api/draft/brief', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (resp && resp.markdown) {
        state.lastBriefMarkdown = resp.markdown;
        state.lastBriefFilename = resp.filename || 'fearlessgrid_tactical_brief.md';
        return resp;
      }
    } catch {
      // fall through to static generator
    }
  }
  const md = buildStaticBriefMarkdown(state.lastScout || getStaticScouting(state.redTeamId, state.blueTeamId), state.lastEval);
  const oppCode = (state.lastScout?.team?.short_code || 'OPP').toLowerCase();
  const filename = `fearlessgrid_brief_vs_${oppCode}.md`;
  state.lastBriefMarkdown = md;
  state.lastBriefFilename = filename;
  return { filename, markdown: md };
}

function downloadMarkdownFile(filename, content) {
  const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function handleExportBrief() {
  setMoreMenuOpen(false);
  const { filename, markdown } = await generateBriefMarkdown();
  downloadMarkdownFile(filename, markdown);
  showToast(`EXPORTED ${filename}`);
}

async function handlePreviewBrief() {
  const { filename, markdown } = await generateBriefMarkdown();
  const modal = document.getElementById('brief-modal');
  const title = document.getElementById('brief-modal-title');
  const body = document.getElementById('brief-modal-content');
  if (title) title.textContent = `PRE-MATCH BRIEF · ${filename.toUpperCase()}`;
  if (body) body.textContent = markdown;
  if (modal) modal.classList.remove('hidden');
}

// ============================================================================
// TAB 3 — MATCH FEED (FULL-WIDTH HORIZONTAL BROADCAST GAME STRIPS)
// ============================================================================

function renderIngestResult(result, isSamplePreview = false) {
  const out = document.getElementById('ingestor-output');
  const titleEl = document.getElementById('ingestor-series-title');
  const metaEl = document.getElementById('ingestor-series-meta');
  if (!out) return;

  const series = result.parsed_series || result;
  const games = series.games || [];
  const teamObjs = Array.isArray(series.teams) && series.teams.length > 0
    ? series.teams.map((t) => (typeof t === 'string' ? { name: t } : t))
    : [];

  const seenPicks = new Set();
  let repeatPicks = 0;
  games.forEach((g) => {
    [...(g.blue_picks || []), ...(g.red_picks || [])].forEach((p) => {
      if (seenPicks.has(p)) repeatPicks += 1;
      seenPicks.add(p);
    });
  });

  const fearlessTag = games.length >= 2
    ? (repeatPicks === 0 ? 'HARD FEARLESS · 0 REPEATS' : `${repeatPicks} REPEAT PICKS`)
    : 'SINGLE GAME';

  if (titleEl) {
    if (teamObjs.length >= 2) {
      titleEl.innerHTML = `
        ${renderTeamLogo(teamObjs[0], 34, { surface: 'light' })}
        <span>${esc(teamObjs[0].name || teamObjs[0].id)}</span>
        <span style="color:var(--ink-slate);font-size:18px;">VS</span>
        ${renderTeamLogo(teamObjs[1], 34, { surface: 'light' })}
        <span>${esc(teamObjs[1].name || teamObjs[1].id)}</span>
      `;
    } else {
      titleEl.textContent = 'MATCH TIMELINE';
    }
  }

  if (metaEl) {
    const srcLabel = isSamplePreview ? 'SAMPLE' : (result.filename || series.series_id || 'UPLOAD');
    metaEl.title = srcLabel;
    metaEl.textContent = `${games.length} GAMES · ${seenPicks.size} UNIQUE · ${fearlessTag}`;
  }

  const gamesHtml = games.map((g, idx) => {
    const gNum = g.game_number || (idx + 1);
    const bName = g.blue_team_name || g.blue_team || 'BLUE SIDE';
    const rName = g.red_team_name || g.red_team || 'RED SIDE';
    const winnerName = g.winner_team_name || (g.winner_side === 'blue' ? bName : g.winner_side === 'red' ? rName : g.winner) || 'TBD';
    const winnerSide = g.winner_side || (winnerName === bName ? 'blue' : winnerName === rName ? 'red' : 'neutral');

    const mkBans = (arr) => (arr || []).map((ch) => `
      <div class="broadcast-ban-tile" title="${esc(ch)} (Banned)">
        <img src="${esc(getPortraitUrl(ch))}" alt="${esc(ch)}" loading="eager" onerror="window.__fgPortraitErr && window.__fgPortraitErr(this)" />
      </div>
    `).join('');

    const mkPicks = (arr) => (arr || []).map((ch) => `
      <div class="broadcast-pick-tile" title="${esc(ch)}">
        <img src="${esc(getPortraitUrl(ch))}" alt="${esc(ch)}" loading="eager" onerror="window.__fgPortraitErr && window.__fgPortraitErr(this)" />
      </div>
    `).join('');

    return `
      <article class="broadcast-game-strip">
        <div class="game-strip-pillar">
          <span class="game-strip-label">BO${games.length >= 4 ? 5 : 3} SERIES</span>
          <span class="game-strip-num">GAME ${gNum}</span>
        </div>

        <div class="game-strip-rows">
          <div class="broadcast-side-row blue">
            <div class="broadcast-side-identity">
              ${renderTeamLogo(bName, 36, { surface: 'light' })}
              <span class="broadcast-side-team" title="${esc(bName)}">${esc(bName)}</span>
            </div>
            <div class="broadcast-portrait-group">
              <span class="broadcast-group-tag">BANS</span>
              ${mkBans(g.blue_bans)}
            </div>
            <div class="broadcast-portrait-group">
              <span class="broadcast-group-tag">PICKS</span>
              ${mkPicks(g.blue_picks)}
            </div>
          </div>
          <div class="broadcast-side-row red">
            <div class="broadcast-side-identity">
              ${renderTeamLogo(rName, 36, { surface: 'light' })}
              <span class="broadcast-side-team" title="${esc(rName)}">${esc(rName)}</span>
            </div>
            <div class="broadcast-portrait-group">
              <span class="broadcast-group-tag">BANS</span>
              ${mkBans(g.red_bans)}
            </div>
            <div class="broadcast-portrait-group">
              <span class="broadcast-group-tag">PICKS</span>
              ${mkPicks(g.red_picks)}
            </div>
          </div>
        </div>

        <div class="game-strip-winner ${winnerSide === 'red' ? 'red' : winnerSide === 'blue' ? '' : 'neutral'}">
          <span class="winner-kicker">WINNER</span>
          ${renderTeamLogo(winnerName, 44, { surface: 'hero' })}
          <span class="winner-team-label">${esc(winnerName)}</span>
        </div>
      </article>
    `;
  }).join('');

  out.innerHTML = gamesHtml || '<div class="comp-warn-line">NO DRAFT GAMES FOUND IN UPLOADED FILE.</div>';
}

async function handleIngestFile(file) {
  if (!file) return;
  const filename = file.name || 'upload.json';
  const out = document.getElementById('ingestor-output');
  if (out) out.innerHTML = `<div class="comp-warn-line ok">PARSING ${esc(filename)}...</div>`;

  if (state.isLiveBackend) {
    try {
      const buf = await file.arrayBuffer();
      const res = await fetch('./api/ingest/upload', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/octet-stream',
          'X-Filename': filename,
        },
        body: buf,
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = await res.json();
      state.hasIngestedFeed = true;
      renderIngestResult(json, false);
      showToast(`INGESTED ${filename}`);
      return;
    } catch (err) {
      if (filename.toLowerCase().endsWith('.zst')) {
        if (out) {
          out.innerHTML = `<div class="comp-warn-line">ZSTD PARSE ERROR (${esc(err.message)}): Ensure local server.py is running for compressed .jsonl.zst files.</div>`;
        }
        showToast('FAILED TO PARSE .ZST FILE', true);
        return;
      }
    }
  }

  if (filename.toLowerCase().endsWith('.zst')) {
    if (out) {
      out.innerHTML = `<div class="comp-warn-line">STATIC DEMO MODE: Compressed .jsonl.zst files require running local server.py. Plain .jsonl and .json files parse directly in browser.</div>`;
    }
    showToast('RUN SERVER.PY FOR .JSONL.ZST', true);
    return;
  }

  try {
    const text = await file.text();
    const parsed = parseGridTextClientSide(filename, text);
    state.hasIngestedFeed = true;
    renderIngestResult(parsed, false);
    showToast(`PARSED ${filename}`);
  } catch (err) {
    if (out) out.innerHTML = `<div class="comp-warn-line">PARSE FAILED: ${esc(err.message)}</div>`;
    showToast('INVALID JSON / JSONL FORMAT', true);
  }
}

async function handleLoadSampleIngest(silent = false) {
  const sample = getSampleSeriesObject();
  const payloadStr = JSON.stringify(sample);
  if (state.isLiveBackend) {
    try {
      const resp = await fetchJson('./api/ingest/upload', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename: 'sample_fearless_bo3.json', content: payloadStr }),
      });
      state.hasIngestedFeed = true;
      renderIngestResult(resp, silent);
      if (!silent) showToast('LOADED SAMPLE BO3 SERIES');
      return;
    } catch {
      // fall through to client parser
    }
  }
  const parsed = parseGridTextClientSide('sample_fearless_bo3.json', payloadStr);
  state.hasIngestedFeed = true;
  renderIngestResult(parsed, silent);
  if (!silent) showToast('LOADED SAMPLE BO3 SERIES');
}

// ============================================================================
// NAVIGATION & EVENT WIRING
// ============================================================================

function switchTab(tabName) {
  state.activeTab = tabName;
  setMoreMenuOpen(false);
  document.querySelectorAll('.fg-tab').forEach((btn) => {
    const active = btn.dataset.tab === tabName;
    btn.classList.toggle('active', active);
    btn.setAttribute('aria-selected', String(active));
  });
  document.querySelectorAll('.fg-view').forEach((view) => {
    view.classList.toggle('active', view.id === `view-${tabName}`);
  });
  if (tabName === 'scouting' && !state.lastScout) {
    fetchAndRenderScouting();
  }
  if (tabName === 'ingestor' && !state.hasIngestedFeed) {
    handleLoadSampleIngest(true);
  }
}

function switchCenterMode(mode) {
  state.centerMode = mode;
  document.querySelectorAll('.center-mode-btn').forEach((btn) => {
    const active = btn.dataset.centerMode === mode;
    btn.classList.toggle('active', active);
    btn.setAttribute('aria-selected', String(active));
  });
  document.getElementById('center-panel-pool')?.classList.toggle('hidden', mode !== 'pool');
  document.getElementById('center-panel-intel')?.classList.toggle('hidden', mode !== 'intel');
  document.querySelectorAll('.pool-only-ctrl').forEach((el) => {
    el.classList.toggle('hidden', mode !== 'pool');
  });
}

function switchScoutPanel(panel) {
  state.scoutPanel = panel;
  document.querySelectorAll('#scout-editorial-tabs .scout-ed-tab').forEach((btn) => {
    const active = btn.dataset.scoutPanel === panel;
    btn.classList.toggle('active', active);
    btn.setAttribute('aria-selected', String(active));
  });
  document.getElementById('scout-panel-shift')?.classList.toggle('hidden', panel !== 'shift');
  document.getElementById('scout-panel-tendencies')?.classList.toggle('hidden', panel !== 'tendencies');
  document.getElementById('scout-panel-playbook')?.classList.toggle('hidden', panel !== 'playbook');
}

function wireEvents() {
  document.querySelectorAll('.fg-tab').forEach((btn) => {
    btn.addEventListener('click', () => switchTab(btn.dataset.tab));
  });

  document.querySelectorAll('.center-mode-btn').forEach((btn) => {
    btn.addEventListener('click', () => switchCenterMode(btn.dataset.centerMode));
  });

  document.querySelectorAll('#scout-editorial-tabs .scout-ed-tab').forEach((btn) => {
    btn.addEventListener('click', () => switchScoutPanel(btn.dataset.scoutPanel));
  });

  const selBlue = document.getElementById('select-blue-team');
  const selRed = document.getElementById('select-red-team');
  if (selBlue) {
    selBlue.addEventListener('change', async () => {
      state.blueTeamId = selBlue.value;
      renderTopbarCrests();
      await evaluateAndRenderDraft();
      await fetchAndRenderScouting();
    });
  }
  if (selRed) {
    selRed.addEventListener('change', async () => {
      state.redTeamId = selRed.value;
      renderTopbarCrests();
      await evaluateAndRenderDraft();
      await fetchAndRenderScouting();
    });
  }

  const btnMore = document.getElementById('btn-draft-more');
  const moreMenu = document.getElementById('draft-more-menu');
  if (btnMore && moreMenu) {
    btnMore.addEventListener('click', (e) => {
      e.stopPropagation();
      const willOpen = moreMenu.classList.contains('hidden');
      setMoreMenuOpen(willOpen);
    });
    document.addEventListener('click', (e) => {
      if (!moreMenu.classList.contains('hidden') && !moreMenu.contains(e.target) && e.target !== btnMore) {
        setMoreMenuOpen(false);
      }
    });
  }

  const btnFactors = document.getElementById('btn-toggle-factors');
  const drawer = document.getElementById('wr-factors-drawer');
  if (btnFactors && drawer) {
    btnFactors.addEventListener('click', () => {
      const open = drawer.classList.toggle('hidden') === false;
      btnFactors.setAttribute('aria-expanded', String(open));
      btnFactors.textContent = open ? 'HIDE FACTORS' : 'FACTORS';
    });
  }

  document.querySelectorAll('#bo5-game-tabs .bo5-game-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      state.activeGame = Number(btn.dataset.game);
      await evaluateAndRenderDraft();
    });
  });

  document.getElementById('btn-swap-sides')?.addEventListener('click', handleSwapSides);
  document.getElementById('btn-undo')?.addEventListener('click', handleUndo);
  document.getElementById('btn-redo')?.addEventListener('click', handleRedo);
  document.getElementById('btn-auto-step')?.addEventListener('click', handleAutoStep);
  document.getElementById('btn-load-g3')?.addEventListener('click', handleLoadGame3Scenario);
  document.getElementById('btn-reset-series')?.addEventListener('click', handleResetSeries);
  document.getElementById('btn-export-brief-draft')?.addEventListener('click', handleExportBrief);
  document.getElementById('btn-export-brief-scout')?.addEventListener('click', handleExportBrief);
  document.getElementById('btn-preview-brief')?.addEventListener('click', handlePreviewBrief);

  const searchInput = document.getElementById('champ-search-input');
  if (searchInput) {
    searchInput.addEventListener('input', () => {
      state.searchQuery = searchInput.value;
      if (state.lastEval) renderDraftView(state, state.lastEval, { onSelectChampion: handleSelectChampion });
    });
  }

  document.querySelectorAll('#role-filter-group .role-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.roleFilter = btn.dataset.role;
      document.querySelectorAll('#role-filter-group .role-btn').forEach((b) => b.classList.toggle('active', b === btn));
      if (state.lastEval) renderDraftView(state, state.lastEval, { onSelectChampion: handleSelectChampion });
    });
  });

  const btnToggleLocked = document.getElementById('btn-toggle-locked');
  if (btnToggleLocked) {
    btnToggleLocked.addEventListener('click', () => {
      state.hideLocked = !state.hideLocked;
      btnToggleLocked.classList.toggle('active', state.hideLocked);
      if (state.lastEval) renderDraftView(state, state.lastEval, { onSelectChampion: handleSelectChampion });
    });
  }

  document.getElementById('exhaust-tab-blue')?.addEventListener('click', () => {
    state.exhaustSide = 'blue';
    if (state.lastEval) renderDraftView(state, state.lastEval, { onSelectChampion: handleSelectChampion });
  });
  document.getElementById('exhaust-tab-red')?.addEventListener('click', () => {
    state.exhaustSide = 'red';
    if (state.lastEval) renderDraftView(state, state.lastEval, { onSelectChampion: handleSelectChampion });
  });

  document.querySelectorAll('#tendencies-subtabs .subtab-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.tendencyTab = btn.dataset.tendency;
      if (state.lastScout) renderScoutingView(state, state.lastScout);
    });
  });

  document.querySelectorAll('#rift-layer-controls .rift-layer-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.riftLayer = btn.dataset.layer;
      if (state.lastScout) renderScoutingView(state, state.lastScout);
    });
  });

  const modal = document.getElementById('brief-modal');
  const closeModal = () => modal?.classList.add('hidden');
  document.getElementById('btn-close-modal')?.addEventListener('click', closeModal);
  modal?.addEventListener('click', (e) => {
    if (e.target === modal) closeModal();
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      setMoreMenuOpen(false);
      if (modal && !modal.classList.contains('hidden')) closeModal();
    }
  });
  document.getElementById('btn-copy-brief')?.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(state.lastBriefMarkdown);
      showToast('COPIED BRIEF TO CLIPBOARD');
    } catch {
      showToast('CLIPBOARD UNAVAILABLE — USE DOWNLOAD .MD', true);
    }
  });
  document.getElementById('btn-print-brief')?.addEventListener('click', () => window.print());
  document.getElementById('btn-download-brief-modal')?.addEventListener('click', () => {
    downloadMarkdownFile(state.lastBriefFilename, state.lastBriefMarkdown);
    showToast(`DOWNLOADED ${state.lastBriefFilename}`);
  });

  const dropZone = document.getElementById('grid-drop-zone');
  const fileInput = document.getElementById('grid-file-input');
  document.getElementById('btn-pick-grid-file')?.addEventListener('click', () => fileInput?.click());
  document.getElementById('btn-load-sample-ingest')?.addEventListener('click', () => handleLoadSampleIngest(false));

  fileInput?.addEventListener('change', () => {
    if (fileInput.files?.[0]) {
      handleIngestFile(fileInput.files[0]);
      fileInput.value = '';
    }
  });

  if (dropZone) {
    ['dragenter', 'dragover'].forEach((evName) => {
      dropZone.addEventListener(evName, (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
      });
    });
    ['dragleave', 'drop'].forEach((evName) => {
      dropZone.addEventListener(evName, (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
      });
    });
    dropZone.addEventListener('drop', (e) => {
      const f = e.dataTransfer?.files?.[0];
      if (f) handleIngestFile(f);
    });
  }
}

async function init() {
  wireEvents();
  await apiBootstrap();
  renderHeaderChrome();
  await evaluateAndRenderDraft();
  await fetchAndRenderScouting();
}

init();
