/**
 * FearlessGrid — Tab 1: Worlds 25/26 Arena Broadcast Draft Renderer
 * - Enlarged Top Split Fearless Vault (50px, 38x38 portraits, crisp "G3 · 20")
 * - CHAMPION SELECT: 8-col 82x82 dominant portraits | Full-bleed centered-splash TV Spotlight
 * - Bottom 5v5 Broadcast Lower-Third (302px, 1:1 worlds_ref_3):
 *   - Flush 40x40 outer ban portraits
 *   - Clean vertical loading/<Key>_0.jpg pick cards
 *   - Real Team Logos side-by-side in Centerpiece + luminous Worlds Border Beam on active slot
 */

import { DRAFT_SEQUENCE, getChampionMeta } from './static-engine.js';
import {
  getCenteredSplashUrl,
  getFallbackSplashUrl,
  getLoadingArtUrl,
  getPortraitUrl,
  getRoleIconSvg,
} from './ddragon.js';
import { renderTeamLogo, resolveTeamTricode } from './team-crests.js';

const ROLES_ORDER = ['TOP', 'JGL', 'MID', 'BOT', 'SUP'];

function esc(val) {
  return String(val ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function toPct(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return 50.0;
  const n = Number(val);
  return n >= 0 && n <= 1.0001 ? n * 100 : n;
}

function fmtSigned(val, suffix = '%') {
  const n = Number(val || 0);
  const sign = n > 0 ? '+' : '';
  return `${sign}${n.toFixed(1)}${suffix}`;
}

function teamDisplayName(teamField, fallback) {
  if (!teamField) return fallback;
  if (typeof teamField === 'string') return teamField;
  return teamField.name || teamField.short_code || fallback;
}

function normalizeNextSlot(rawNext, stepIndex) {
  if (!rawNext) return null;
  const seq = DRAFT_SEQUENCE[stepIndex] || {};
  const side = String(rawNext.side || seq.side || 'blue').toLowerCase();
  const type = String(rawNext.action || rawNext.type || seq.type || 'ban').toLowerCase();
  const step = Number(rawNext.step_number ?? rawNext.step ?? rawNext.sequence ?? (stepIndex + 1));
  const phase = Number(rawNext.phase ?? seq.phase ?? (step <= 12 ? 1 : 2));
  const slot = rawNext.slot_num !== undefined
    ? Number(rawNext.slot_num) - 1
    : Number(rawNext.slot ?? seq.slot ?? 0);
  const code = rawNext.code || rawNext.slot_code || seq.code || `${side[0].toUpperCase()}${step}`;
  const label = rawNext.label || seq.label || `${side.toUpperCase()} ${type.toUpperCase()} ${slot + 1}`;
  return { side, type, step, phase, slot, code, label };
}

function normalizeExhaustionRows(sideData) {
  if (!sideData) return [];
  if (Array.isArray(sideData)) return sideData;
  if (Array.isArray(sideData.roles)) return sideData.roles;
  if (Array.isArray(sideData.players)) return sideData.players;
  if (typeof sideData === 'object') {
    return ROLES_ORDER.filter((r) => sideData[r]).map((r) => ({ role: r, ...sideData[r] }));
  }
  return [];
}

function buildSidePlayerLookup(evalData, side) {
  const exhaustRoot = evalData.pool_exhaustion || evalData.exhaustion || {};
  const rows = normalizeExhaustionRows(exhaustRoot[side]);
  const byRole = {};
  const byPickedChamp = {};

  rows.forEach((r) => {
    const role = String(r.role || '').toUpperCase();
    const player = r.player || r.player_name || role;
    if (role) byRole[role] = player;
    if (r.picked_champion) {
      byPickedChamp[r.picked_champion] = { role, player };
    }
  });

  const assigned = evalData.flex_analysis?.[side]?.assigned_roles || {};
  Object.entries(assigned).forEach(([role, champ]) => {
    const r = String(role).toUpperCase();
    if (champ && !byPickedChamp[champ]) {
      byPickedChamp[champ] = { role: r, player: byRole[r] || r };
    }
  });

  return { rows, byRole, byPickedChamp };
}

function detectMentionedChampion(text, catalog) {
  if (!text || !Array.isArray(catalog)) return null;
  const hay = ` ${String(text).toLowerCase()} `;
  const sorted = [...catalog].sort((a, b) => b.name.length - a.name.length);
  for (const c of sorted) {
    const n = c.name.toLowerCase();
    if (n.length < 3) {
      if (hay.includes(` ${n} `) || hay.includes(` ${n},`) || hay.includes(` ${n}.`)) return c.name;
    } else if (hay.includes(n)) {
      return c.name;
    }
  }
  return null;
}

let roleIconsHydrated = false;
function hydrateRoleFilterIcons() {
  if (roleIconsHydrated) return;
  roleIconsHydrated = true;
  document.querySelectorAll('#role-filter-group .role-btn').forEach((btn) => {
    const role = btn.dataset.role;
    if (role && role !== 'ALL') {
      btn.innerHTML = `${getRoleIconSvg(role, 12)}<span>${role}</span>`;
    }
  });
}

export function renderDraftView(state, evalData, handlers) {
  if (!evalData) return;

  hydrateRoleFilterIcons();
  renderFearlessTopVault(state, evalData);
  renderBo5Controls(state, evalData);
  renderWinrateAndFactors(evalData);
  renderBottomVerticalStage(state, evalData);
  renderFocalCoachCard(evalData, handlers.onSelectChampion);
  renderChampionGrid(state, evalData, handlers.onSelectChampion);
  renderHowToWin(state, evalData);
  renderExhaustionRadar(state, evalData);
  renderCompIntegrity(evalData);
}

function renderFearlessTopVault(state, evalData) {
  const ribbon = document.getElementById('fearless-ribbon');
  const blueMount = document.getElementById('vault-blue-mount');
  const redMount = document.getElementById('vault-red-mount');
  const poolMeta = document.getElementById('pool-count-meta');
  const toggleBtn = document.getElementById('btn-toggle-locked');

  const lockedMap = evalData.global_lockouts || evalData.locked_champions || {};
  const lockedEntries = Object.entries(lockedMap);
  const count = lockedEntries.length;
  const activeGameNum = Number(evalData.active_game ?? evalData.game_number ?? 1);

  if (poolMeta) poolMeta.textContent = `G${activeGameNum} · ${count}`;
  if (toggleBtn) toggleBtn.textContent = toggleBtn.classList.contains('active') ? `SHOW LOCKED (${count})` : `HIDE LOCKED (${count})`;

  if (!ribbon || !blueMount || !redMount) return;
  ribbon.classList.remove('hidden');
  ribbon.classList.toggle('dense-vault', count > 20);
  if (count === 0) {
    blueMount.innerHTML = '';
    redMount.innerHTML = '';
    return;
  }

  const blueGroups = [];
  const redGroups = [];
  const placed = new Set();

  for (let gNum = 1; gNum < activeGameNum; gNum++) {
    const g = state.games[gNum];
    if (!g) continue;
    let bPicks = [];
    let rPicks = [];
    if (g.actions?.length) {
      bPicks = g.actions.filter((a) => (a.type === 'pick' || a.action === 'pick') && a.side === 'blue').map((a) => a.champion);
      rPicks = g.actions.filter((a) => (a.type === 'pick' || a.action === 'pick') && a.side === 'red').map((a) => a.champion);
    } else {
      bPicks = g.blue_picks || [];
      rPicks = g.red_picks || [];
    }
    const validBlue = bPicks.filter((c) => lockedMap[c]);
    const validRed = rPicks.filter((c) => lockedMap[c]);
    if (validBlue.length) {
      blueGroups.push({ gNum, champs: validBlue });
      validBlue.forEach((c) => placed.add(c));
    }
    if (validRed.length) {
      redGroups.push({ gNum, champs: validRed });
      validRed.forEach((c) => placed.add(c));
    }
  }

  const leftoverByGame = new Map();
  lockedEntries.forEach(([ch, gNum]) => {
    if (placed.has(ch)) return;
    const gn = Number(gNum || 1);
    if (!leftoverByGame.has(gn)) leftoverByGame.set(gn, []);
    leftoverByGame.get(gn).push(ch);
  });
  for (const [gn, list] of [...leftoverByGame.entries()].sort((a, b) => a[0] - b[0])) {
    const mid = Math.ceil(list.length / 2);
    if (mid > 0) blueGroups.push({ gNum: gn, champs: list.slice(0, mid) });
    if (list.length > mid) redGroups.push({ gNum: gn, champs: list.slice(mid) });
  }

  const renderGroupHtml = (groups) => groups.map((grp) => `
    <div class="vault-game-group">
      <span class="vault-game-label">G${grp.gNum}</span>
      ${grp.champs.map((ch) => {
        const meta = getChampionMeta(ch);
        return `<div class="vault-portrait" title="${esc(ch)} — Locked in Game ${grp.gNum}" data-fallback-code="${esc(meta.code)}">
          <img src="${esc(getPortraitUrl(ch))}" alt="${esc(ch)}" loading="eager" onerror="window.__fgPortraitErr && window.__fgPortraitErr(this)" />
        </div>`;
      }).join('')}
    </div>
  `).join('');

  blueMount.innerHTML = renderGroupHtml(blueGroups);
  redMount.innerHTML = renderGroupHtml(redGroups);
}

function renderBo5Controls(state, evalData) {
  document.querySelectorAll('#bo5-game-tabs .bo5-game-btn').forEach((btn) => {
    const gNum = Number(btn.dataset.game);
    btn.classList.toggle('active', gNum === state.activeGame);

    let priorLockCount = 0;
    for (let k = 1; k < gNum; k++) {
      const g = state.games[k];
      if (!g) continue;
      if (g.actions?.length) {
        priorLockCount += g.actions.filter((a) => a.type === 'pick' || a.action === 'pick').length;
      } else {
        priorLockCount += (g.blue_picks?.length || 0) + (g.red_picks?.length || 0);
      }
    }

    btn.textContent = `G${gNum}`;
    btn.title = gNum > 1 && priorLockCount > 0
      ? `Game ${gNum} · ${priorLockCount} Fearless locked`
      : `Game ${gNum}`;
  });

  const activeGameObj = state.games[state.activeGame] || { actions: [], redoStack: [] };
  const btnUndo = document.getElementById('btn-undo');
  const btnRedo = document.getElementById('btn-redo');
  const btnAuto = document.getElementById('btn-auto-step');
  if (btnUndo) btnUndo.disabled = (activeGameObj.actions || []).length === 0;
  if (btnRedo) btnRedo.disabled = (activeGameObj.redoStack || []).length === 0;
  if (btnAuto) btnAuto.disabled = Boolean(evalData.is_complete);
}

function renderWinrateAndFactors(evalData) {
  const wr = evalData.winrate || {};
  const bluePct = toPct(wr.blue_win_prob ?? wr.blue ?? 50);
  const redPct = wr.red_win_prob !== undefined ? toPct(wr.red_win_prob) : Number((100 - bluePct).toFixed(1));
  const delta = Number(wr.delta_blue_pct ?? wr.delta_blue ?? 0);

  const elBlueName = document.getElementById('wr-blue-name');
  const elRedName = document.getElementById('wr-red-name');
  const elBluePct = document.getElementById('wr-blue-pct');
  const elRedPct = document.getElementById('wr-red-pct');
  const elBarBlue = document.getElementById('wr-bar-blue');
  const elMeter = document.getElementById('wr-bar-meter');
  const elDelta = document.getElementById('wr-delta-tag');

  if (elBlueName) elBlueName.textContent = resolveTeamTricode(evalData.blue_team) || teamDisplayName(evalData.blue_team, 'BLUE');
  if (elRedName) elRedName.textContent = resolveTeamTricode(evalData.red_team) || teamDisplayName(evalData.red_team, 'RED');
  if (elBluePct) elBluePct.textContent = `${bluePct.toFixed(1)}%`;
  if (elRedPct) elRedPct.textContent = `${redPct.toFixed(1)}%`;
  if (elBarBlue) elBarBlue.style.width = `${Math.max(5, Math.min(95, bluePct))}%`;
  if (elMeter) elMeter.setAttribute('aria-valuenow', bluePct.toFixed(1));

  if (elDelta) {
    elDelta.classList.remove('delta-blue', 'delta-red');
    const stepIdx = Number(evalData.current_step_index ?? evalData.step_index ?? 0);
    if (delta > 0.05) {
      elDelta.textContent = wr.delta_label ? `${wr.delta_label}` : `${fmtSigned(delta)} BLUE`;
      elDelta.classList.add('delta-blue');
    } else if (delta < -0.05) {
      elDelta.textContent = wr.delta_label ? `${wr.delta_label}` : `+${Math.abs(delta).toFixed(1)}% RED`;
      elDelta.classList.add('delta-red');
    } else {
      elDelta.textContent = stepIdx > 0 ? '+0.0% EVEN' : 'PRE-DRAFT';
    }
  }

  let factorList = [];
  if (Array.isArray(wr.factors)) {
    factorList = wr.factors;
  } else if (wr.factors && typeof wr.factors === 'object') {
    factorList = Object.entries(wr.factors).map(([k, v]) => ({
      key: k,
      label: k.replace(/_/g, ' ').toUpperCase(),
      blue_delta_pct: Number(v || 0),
      detail: '',
    }));
  }

  const drawer = document.getElementById('wr-factors-drawer');
  if (drawer) {
    drawer.innerHTML = factorList.map((fac) => {
      const val = Number(fac.blue_delta_pct ?? fac.value ?? 0);
      const cls = val > 0.05 ? 'pos' : val < -0.05 ? 'neg' : '';
      return `
        <div class="wr-factor-cell" title="${esc(fac.detail || fac.label)}">
          <span class="wr-factor-label">${esc(fac.label || fac.key)}</span>
          <span class="wr-factor-val ${cls}">${fmtSigned(val)} BLUE</span>
          ${fac.detail ? `<span class="wr-factor-detail">${esc(fac.detail)}</span>` : ''}
        </div>
      `;
    }).join('');
  }

  const intelFactors = document.getElementById('intel-factors-mount');
  if (intelFactors) {
    intelFactors.innerHTML = factorList.map((fac) => {
      const val = Number(fac.blue_delta_pct ?? fac.value ?? 0);
      const mag = Math.min(50, Math.abs(val) * 3.2);
      const isPos = val >= 0;
      const barStyle = isPos
        ? `left:50%;width:${mag.toFixed(1)}%;background:var(--cobalt);`
        : `right:50%;width:${mag.toFixed(1)}%;background:var(--red-accent);`;
      const valColor = val > 0.05 ? 'var(--cobalt)' : val < -0.05 ? 'var(--red-accent)' : 'var(--ink-slate)';
      return `
        <div class="intel-factor-row" title="${esc(fac.detail || fac.label)}">
          <div class="intel-factor-top">
            <span class="intel-factor-name">${esc(fac.label || fac.key)}</span>
            <span class="intel-factor-val" style="color:${valColor};">${fmtSigned(val)}</span>
          </div>
          <div class="intel-factor-track">
            <div class="intel-factor-mid"></div>
            <div class="intel-factor-fill" style="${barStyle}"></div>
          </div>
        </div>
      `;
    }).join('');
  }
}

/**
 * Right Column (384px): Full-Bleed Worlds TV Hero Splash Spotlight + 2 Runner-Ups
 */
function renderFocalCoachCard(evalData, onSelectChampion) {
  const mount = document.getElementById('coach-focal-mount');
  if (!mount) return;

  const recObj = evalData.recommendations || {};
  const recs = Array.isArray(recObj.top_actions) ? recObj.top_actions : (Array.isArray(recObj) ? recObj : []);
  const stepIdx = Number(evalData.current_step_index ?? evalData.step_index ?? 0);
  const nextSlot = normalizeNextSlot(evalData.next_slot || evalData.next_step, stepIdx);

  if (!nextSlot || recs.length === 0) {
    mount.innerHTML = `
      <div class="focal-tv-card">
        <div class="focal-tv-content" style="margin-top:auto;padding-top:24px;">
          <div class="focal-champ-headline">DRAFT LOCKED</div>
          <div class="focal-reason">Select the next game tab above to carry all 10 picked champions into Hard Fearless lockout.</div>
        </div>
      </div>
    `;
    return;
  }

  const isRed = nextSlot.side === 'red';
  const redCls = isRed ? 'for-red' : '';
  const top = recs[0];
  const topDelta = Number(top.expected_delta_pct ?? top.delta_wr ?? 0);
  const runners = recs.slice(1, 3);
  const centeredUrl = getCenteredSplashUrl(top.champion);
  const fallbackUrl = getFallbackSplashUrl(top.champion);

  mount.innerHTML = `
    <div class="focal-tv-card ${redCls}">
      <img class="focal-splash-img" src="${esc(centeredUrl)}" alt="${esc(top.champion)}" loading="eager" onerror="window.__fgLoadingErr && window.__fgLoadingErr(this, '${esc(fallbackUrl)}', '')" />
      <div class="focal-tv-scrim"></div>

      <div class="focal-tv-top">
        <span class="focal-slot-badge ${redCls}">${esc(nextSlot.label)}</span>
      </div>

      <div class="focal-tv-content">
        <div class="focal-title-row">
          <div class="focal-champ-headline" title="${esc(top.champion)}">${esc(top.champion)}</div>
          <div class="focal-impact-num ${redCls}">+${topDelta.toFixed(1)}%</div>
        </div>

        <div class="focal-reason">${esc(top.reason || 'Top data-backed action for current draft state.')}</div>

        <button type="button" class="focal-lock-btn" id="btn-lock-top-rec" data-rec-champion="${esc(top.champion)}">
          LOCK IN ${esc(top.champion)}
        </button>
      </div>
    </div>

    <div class="focal-runners">
      ${runners.map((rec, i) => {
        const meta = getChampionMeta(rec.champion);
        const delta = Number(rec.expected_delta_pct ?? rec.delta_wr ?? 0);
        return `
          <button type="button" class="runner-row ${redCls}" data-rec-champion="${esc(rec.champion)}">
            <span class="runner-rank">#${i + 2}</span>
            <div class="runner-portrait" data-fallback-code="${esc(meta.code)}">
              <img src="${esc(getPortraitUrl(rec.champion))}" alt="${esc(rec.champion)}" loading="eager" onerror="window.__fgPortraitErr && window.__fgPortraitErr(this)" />
            </div>
            <div class="runner-info">
              <div class="runner-name">${esc(rec.champion)}</div>
              <div class="runner-reason" title="${esc(rec.reason)}">${esc(rec.reason)}</div>
            </div>
            <span class="runner-delta">+${delta.toFixed(1)}%</span>
          </button>
        `;
      }).join('')}
    </div>
  `;

  mount.querySelectorAll('[data-rec-champion]').forEach((btn) => {
    btn.addEventListener('click', () => onSelectChampion(btn.dataset.recChampion));
  });
}

function renderChampionGrid(state, evalData, onSelectChampion) {
  const mount = document.getElementById('champ-grid-mount');
  if (!mount) return;

  const catalog = state.champions || [];
  const lockedMap = evalData.global_lockouts || evalData.locked_champions || {};
  const usedMap = new Map();
  (evalData.blue_bans || []).forEach((c) => usedMap.set(c, 'BAN'));
  (evalData.red_bans || []).forEach((c) => usedMap.set(c, 'BAN'));
  (evalData.blue_picks || []).forEach((c) => usedMap.set(c, 'PICK'));
  (evalData.red_picks || []).forEach((c) => usedMap.set(c, 'PICK'));

  const recList = evalData.recommendations?.top_actions || (Array.isArray(evalData.recommendations) ? evalData.recommendations : []);
  const recMap = new Map();
  recList.slice(0, 3).forEach((r) => recMap.set(r.champion, r));

  const query = (state.searchQuery || '').trim().toLowerCase();
  const roleFilter = state.roleFilter || 'ALL';
  const hideLocked = Boolean(state.hideLocked);
  const stepIdx = Number(evalData.current_step_index ?? evalData.step_index ?? 0);
  const nextSlot = normalizeNextSlot(evalData.next_slot || evalData.next_step, stepIdx);
  const nextSide = nextSlot?.side || 'blue';
  const isComplete = Boolean(evalData.is_complete);

  const filtered = catalog.filter((ch) => {
    const isLocked = Boolean(lockedMap[ch.name]);
    if (hideLocked && isLocked) return false;
    const pRole = ch.primary_role || ch.role || 'MID';
    if (roleFilter !== 'ALL') {
      const roles = ch.roles || [pRole];
      if (!roles.includes(roleFilter) && pRole !== roleFilter) return false;
    }
    if (query) {
      const hay = `${ch.name} ${pRole}`.toLowerCase();
      if (!hay.includes(query)) return false;
    }
    return true;
  });

  filtered.sort((a, b) => {
    const rank = (c) => {
      if (lockedMap[c.name]) return 3;
      if (usedMap.has(c.name)) return 2;
      if (recMap.has(c.name)) return 0;
      return 1;
    };
    const diff = rank(a) - rank(b);
    if (diff !== 0) return diff;
    if (recMap.has(a.name) && recMap.has(b.name)) {
      const da = Number(recMap.get(a.name).expected_delta_pct ?? recMap.get(a.name).delta_wr ?? 0);
      const db = Number(recMap.get(b.name).expected_delta_pct ?? recMap.get(b.name).delta_wr ?? 0);
      return db - da;
    }
    const presA = Number(a.presence_rate ?? a.games_picked ?? 0);
    const presB = Number(b.presence_rate ?? b.games_picked ?? 0);
    if (presB !== presA) return presB - presA;
    return a.name.localeCompare(b.name);
  });

  if (filtered.length === 0) {
    mount.innerHTML = `<div class="comp-warn-line ok" style="grid-column: 1 / -1;">NO CHAMPIONS MATCH CURRENT FILTER.</div>`;
    return;
  }

  const frag = document.createDocumentFragment();
  filtered.forEach((ch) => {
    const meta = getChampionMeta(ch.name);
    const role = ch.primary_role || ch.role || meta.role;
    const lockGame = lockedMap[ch.name];
    const usedLabel = usedMap.get(ch.name);
    const rec = recMap.get(ch.name);
    const disabled = Boolean(lockGame || usedLabel || isComplete);

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'champ-tile';
    btn.dataset.role = role;
    btn.dataset.champion = ch.name;
    btn.title = lockGame ? `${ch.name} — Hard Fearless Locked (Game ${lockGame})` : `${ch.name} (${role})`;

    if (lockGame) btn.classList.add('state-locked');
    else if (usedLabel) btn.classList.add('state-used');
    else if (rec) {
      btn.classList.add('is-recommended');
      if (nextSide === 'red') btn.classList.add('rec-red');
    }
    if (disabled) btn.disabled = true;

    const deltaVal = Number(rec?.expected_delta_pct ?? rec?.delta_wr ?? 0);
    const overlayBadge = lockGame
      ? `<span class="champ-lock-stamp">G${lockGame}</span>`
      : usedLabel
        ? `<span class="champ-used-stamp">${esc(usedLabel)}</span>`
        : rec
          ? `<span class="champ-rec-corner">+${deltaVal.toFixed(1)}%</span>`
          : '';

    btn.innerHTML = `
      <div class="champ-portrait-wrap" data-fallback-code="${esc(meta.code)}">
        <img class="champ-portrait-img" src="${esc(getPortraitUrl(ch.name))}" alt="${esc(ch.name)}" loading="eager" onerror="window.__fgPortraitErr && window.__fgPortraitErr(this)" />
        ${overlayBadge}
      </div>
      <span class="champ-tile-name">${esc(ch.name)}</span>
    `;

    if (!disabled) {
      btn.addEventListener('click', () => onSelectChampion(ch.name));
    }
    frag.appendChild(btn);
  });

  mount.innerHTML = '';
  mount.appendChild(frag);
}

/**
 * Bottom 5v5 Vertical Broadcast Lower-Third (1:1 S16 Worlds 2026 Finals GEN vs BLG):
 * - Flush outer 5+5 full-color ban portraits with 1px white diagonal slashes + team strip
 * - Continuous 5px flush top win-prob line + Pure #000000 Center Matchup Block
 * - Rotated vertical player IGNs + bottom role icons on uniform baseline
 * - Expanding spotlight pick card (.pick-card.expanded) with live on-art Fearless PB% telemetry
 * - Authentic S16 liquid volumetric edge glow on active picking slot
 */
function renderBottomVerticalStage(state, evalData) {
  const stepIdx = Number(evalData.current_step_index ?? evalData.step_index ?? 0);
  const nextSlot = normalizeNextSlot(evalData.next_slot || evalData.next_step, stepIdx);
  const activeGameNum = Number(evalData.active_game ?? evalData.game_number ?? 1);

  const monumentTitle = document.getElementById('monument-game-title');
  if (monumentTitle) monumentTitle.textContent = `GAME ${activeGameNum}`;

  const banner = document.getElementById('turn-banner');
  const actionText = document.getElementById('turn-banner-action');
  const turnArrow = document.getElementById('s16-turn-arrow');
  if (banner && actionText) {
    banner.classList.remove('turn-blue', 'turn-red', 'turn-complete');
    if (evalData.is_complete || !nextSlot) {
      banner.classList.add('turn-complete');
      actionText.textContent = 'LOCKED IN';
      if (turnArrow) turnArrow.textContent = '◆';
    } else {
      banner.classList.add(nextSlot.side === 'blue' ? 'turn-blue' : 'turn-red');
      actionText.textContent = nextSlot.label;
      if (turnArrow) turnArrow.textContent = nextSlot.side === 'blue' ? '◀' : '▶';
    }
  }

  // Ban tray team headers (zero generic side-ban clutter)
  const blueTrayLbl = document.getElementById('blue-ban-tray-label');
  const redTrayLbl = document.getElementById('red-ban-tray-label');
  if (blueTrayLbl) blueTrayLbl.textContent = teamDisplayName(evalData.blue_team, 'BLUE').toUpperCase();
  if (redTrayLbl) redTrayLbl.textContent = teamDisplayName(evalData.red_team, 'RED').toUpperCase();

  // Real Team Logos in Pure #000000 Centerpiece (48x48)
  const blueCrestMount = document.getElementById('center-blue-crest');
  const redCrestMount = document.getElementById('center-red-crest');
  const blueCode = resolveTeamTricode(evalData.blue_team);
  const redCode = resolveTeamTricode(evalData.red_team);
  if (blueCrestMount) blueCrestMount.innerHTML = renderTeamLogo(evalData.blue_team, 48, { surface: 'dark', code: blueCode });
  if (redCrestMount) redCrestMount.innerHTML = renderTeamLogo(evalData.red_team, 48, { surface: 'dark', code: redCode });

  const blueId = String(evalData.blue_team?.id || state.blueTeamId || '');
  const redId = String(evalData.red_team?.id || state.redTeamId || '');
  let blueWins = 0;
  let redWins = 0;
  for (let gNum = 1; gNum < activeGameNum; gNum++) {
    const g = state.games[gNum];
    if (!g) continue;
    const w = String(g.winner || '');
    if (w && w === blueId) blueWins += 1;
    else if (w && w === redId) redWins += 1;
    else if (gNum % 2 === 1) blueWins += 1;
    else redWins += 1;
  }
  const renderPips = (wins) => [0, 1, 2].map((i) => `<span class="side-pip ${i < wins ? 'lit' : ''}"></span>`).join('');
  const elBluePips = document.getElementById('blue-bo5-pips');
  const elRedPips = document.getElementById('red-bo5-pips');
  if (elBluePips) elBluePips.innerHTML = renderPips(Math.min(3, blueWins));
  if (elRedPips) elRedPips.innerHTML = renderPips(Math.min(3, redWins));

  const blueBans = evalData.blue_bans || [];
  const redBans = evalData.red_bans || [];

  const renderBanSlotHtml = (side, idx, bans) => {
    const champ = bans[idx];
    const isActive = nextSlot && nextSlot.type === 'ban' && nextSlot.side === side && nextSlot.slot === idx;
    const isPhase2Empty = !champ && !isActive && idx >= 3;
    const cls = ['ban-slot', champ ? 'filled' : '', isActive ? 'active-slot' : '', isPhase2Empty ? 'phase2-empty' : ''].filter(Boolean).join(' ');
    if (champ) {
      const meta = getChampionMeta(champ);
      return `<div class="${cls}" title="${esc(champ)} (Banned)" data-champion="${esc(champ)}" data-fallback-code="${esc(meta.code)}">
        <img class="ban-portrait-img" src="${esc(getPortraitUrl(champ))}" alt="${esc(champ)}" loading="eager" onerror="window.__fgPortraitErr && window.__fgPortraitErr(this)" />
      </div>`;
    }
    if (isActive) {
      return `<div class="${cls}" title="${side.toUpperCase()} Ban ${idx + 1}">
        <div class="ban-slot-active-inner">BAN</div>
      </div>`;
    }
    return `<div class="${cls}" title="${side.toUpperCase()} Ban ${idx + 1}"></div>`;
  };

  const blueBansMount = document.getElementById('blue-bans-mount');
  if (blueBansMount) {
    blueBansMount.innerHTML = [0, 1, 2, 3, 4].map((i) => renderBanSlotHtml('blue', i, blueBans)).join('');
  }

  const redBansMount = document.getElementById('red-bans-mount');
  if (redBansMount) {
    redBansMount.innerHTML = [4, 3, 2, 1, 0].map((i) => renderBanSlotHtml('red', i, redBans)).join('');
  }

  // Champion telemetry lookup for S16 expanded card overlay (live GRID presence_rate, pick%, W-L)
  const champStatsMap = new Map();
  (state.champions || []).forEach((ch) => {
    if (ch && ch.name) champStatsMap.set(ch.name.toLowerCase(), ch);
  });

  // Identify the most recently locked pick across the current draft for default S16 expanded spotlight
  const activeGameActions = state.games?.[state.activeGame]?.actions || evalData.actions || [];
  let lastPickedSide = null;
  let lastPickedChamp = null;
  for (let idx = activeGameActions.length - 1; idx >= 0; idx--) {
    const act = activeGameActions[idx];
    const kind = String(act.type || act.action || '').toLowerCase();
    if (kind === 'pick' && act.champion) {
      lastPickedSide = String(act.side || '').toLowerCase();
      lastPickedChamp = act.champion;
      break;
    }
  }
  const bPicksArr = evalData.blue_picks || [];
  const rPicksArr = evalData.red_picks || [];
  if (!lastPickedChamp) {
    if (bPicksArr.length > 0 && bPicksArr.length >= rPicksArr.length) {
      lastPickedSide = 'blue';
      lastPickedChamp = bPicksArr[bPicksArr.length - 1];
    } else if (rPicksArr.length > 0) {
      lastPickedSide = 'red';
      lastPickedChamp = rPicksArr[rPicksArr.length - 1];
    }
  }

  const buildChampTelemetry = (champName) => {
    const rec = champStatsMap.get(String(champName || '').toLowerCase()) || {};
    const pbPct = rec.presence_rate !== undefined ? toPct(rec.presence_rate) : 24.5;
    const hasBanRate = rec.ban_rate !== undefined && rec.ban_rate !== null;
    const banPct = hasBanRate ? toPct(rec.ban_rate) : pbPct * 0.42;
    const pickPct = Math.max(0.4, Number((pbPct - banPct).toFixed(1)));
    const played = Number(rec.games_picked || 0);
    const won = Number(rec.games_won || 0);
    const wrPct = rec.win_rate !== undefined ? toPct(rec.win_rate) : 51.0;
    const recordStr = played > 0
      ? `${won}W - ${Math.max(0, played - won)}L`
      : `${wrPct.toFixed(0)}% WR`;
    return { pbPct, pickPct, recordStr };
  };

  const renderVerticalPicks = (side, picks, mountId) => {
    const mount = document.getElementById(mountId);
    if (!mount) return;
    const lookup = buildSidePlayerLookup(evalData, side);
    const usedRoles = new Set();

    const resolvedPicks = picks.map((champ) => {
      const meta = getChampionMeta(champ);
      const mapped = lookup.byPickedChamp[champ];
      const role = mapped?.role || (!usedRoles.has(meta.role) ? meta.role : ROLES_ORDER.find((r) => !usedRoles.has(r)) || meta.role);
      usedRoles.add(role);
      const playerIgn = mapped?.player || lookup.byRole[role] || role;
      return { champ, meta, role, playerIgn };
    });

    const remainingOpenRoles = ROLES_ORDER.filter((r) => !usedRoles.has(r));
    let openCursor = 0;

    let html = '';
    for (let i = 0; i < 5; i++) {
      const filled = resolvedPicks[i];
      const isActive = nextSlot && nextSlot.type === 'pick' && nextSlot.side === side && nextSlot.slot === i;
      const isExpanded = Boolean(filled && side === lastPickedSide && filled.champ === lastPickedChamp);
      const cls = [
        'pick-slot',
        'pick-card',
        side,
        i === 0 ? 'first-slot' : '',
        i === 4 ? 'last-slot' : '',
        filled ? 'filled' : '',
        isExpanded ? 'expanded' : '',
        isActive ? 'active-slot' : '',
      ].filter(Boolean).join(' ');

      if (filled) {
        const { champ, role, playerIgn } = filled;
        const loadingUrl = getLoadingArtUrl(champ);
        const centeredUrl = getCenteredSplashUrl(champ);
        const splashUrl = getFallbackSplashUrl(champ);
        const artSrc = isExpanded ? centeredUrl : loadingUrl;
        const fallback1 = isExpanded ? loadingUrl : centeredUrl;
        const tel = buildChampTelemetry(champ);
        const edgeFooter = side === 'blue'
          ? `<span class="pick-ign-vertical">${esc(playerIgn)}</span><span class="pick-role-bottom">${getRoleIconSvg(role, 18)}</span>`
          : `<span class="pick-role-bottom">${getRoleIconSvg(role, 18)}</span><span class="pick-ign-vertical">${esc(playerIgn)}</span>`;

        html += `
          <div class="${cls}" data-champion="${esc(champ)}" title="${esc(champ)} — ${esc(playerIgn)} (${esc(role)})">
            <div class="pick-slot-inner">
              <img class="pick-loading-img" src="${esc(artSrc)}" alt="${esc(champ)}" loading="eager" onerror="window.__fgLoadingErr && window.__fgLoadingErr(this, '${esc(fallback1)}', '${esc(splashUrl)}')" />
              <div class="pick-scrim"></div>
              <div class="pick-telemetry-overlay">
                <div class="s16-tel-primary">
                  <span class="s16-pb-val">${tel.pbPct.toFixed(1)}%</span>
                  <span class="s16-pb-lbl">FEARLESS PB%</span>
                </div>
                <div class="s16-tel-secondary">
                  <span class="s16-sub-val">${tel.pickPct.toFixed(1)}%</span>
                  <span class="s16-sub-lbl">PICK</span>
                </div>
                <div class="s16-record">${esc(tel.recordStr)}</div>
                <div class="s16-champ-tag">${esc(champ)}</div>
              </div>
              <div class="pick-edge-footer">${edgeFooter}</div>
            </div>
          </div>
        `;
      } else {
        const openRole = remainingOpenRoles[openCursor++] || ROLES_ORDER[i] || 'MID';
        const openIgn = lookup.byRole[openRole] || openRole;
        const edgeFooter = side === 'blue'
          ? `<span class="pick-ign-vertical">${esc(openIgn)}</span><span class="pick-role-bottom">${getRoleIconSvg(openRole, 18)}</span>`
          : `<span class="pick-role-bottom">${getRoleIconSvg(openRole, 18)}</span><span class="pick-ign-vertical">${esc(openIgn)}</span>`;

        html += `
          <div class="${cls}" title="${esc(openIgn)} (${esc(openRole)})">
            <div class="pick-slot-inner">
              <div class="pick-edge-footer">${edgeFooter}</div>
            </div>
          </div>
        `;
      }
    }
    mount.innerHTML = html;
  };

  renderVerticalPicks('blue', bPicksArr, 'blue-picks-mount');
  renderVerticalPicks('red', rPicksArr, 'red-picks-mount');
}

function renderHowToWin(state, evalData) {
  const mount = document.getElementById('htw-draft-mount');
  if (!mount) return;
  const items = evalData.how_to_win || [];
  if (items.length === 0) {
    mount.innerHTML = `<div class="htw-open-item no-img"><span class="htw-accent-tick"></span><div class="htw-headline">AWAITING TELEMETRY</div></div>`;
    return;
  }

  mount.innerHTML = items.slice(0, 3).map((item) => {
    const pri = String(item.priority || item.severity || '').toLowerCase();
    const isCrit = pri.includes('crit') || pri.includes('p1') || pri === 'high';
    const title = item.title || item.headline || 'TACTICAL CALL';
    const detail = item.evidence || item.detail || item.action || '';
    const badge = item.metric_badge || item.metric || '';
    const champ = detectMentionedChampion(title, state.champions);
    const thumb = champ
      ? `<div class="htw-thumb"><img src="${esc(getPortraitUrl(champ))}" alt="${esc(champ)}" loading="eager" onerror="window.__fgPortraitErr && window.__fgPortraitErr(this)" /></div>`
      : '';

    return `
      <div class="htw-open-item ${isCrit ? 'critical' : ''} ${champ ? '' : 'no-img'}">
        <span class="htw-accent-tick" aria-hidden="true"></span>
        ${thumb}
        <div style="min-width:0;">
          <div class="htw-headline-row">
            <span class="htw-headline">${esc(title)}</span>
            ${badge ? `<span class="htw-metric-inline">${esc(badge)}</span>` : ''}
          </div>
          <div class="htw-detail">${esc(detail)}</div>
        </div>
      </div>
    `;
  }).join('');
}

function renderExhaustionRadar(state, evalData) {
  const tbody = document.getElementById('exhaust-tbody');
  const alertMeta = document.getElementById('pinch-alert-meta');
  const intelBadge = document.getElementById('intel-pinch-badge');
  const tabBlue = document.getElementById('exhaust-tab-blue');
  const tabRed = document.getElementById('exhaust-tab-red');
  if (!tbody) return;

  const side = state.exhaustSide || 'red';
  const bLabel = teamDisplayName(evalData.blue_team, 'BLUE');
  const rLabel = teamDisplayName(evalData.red_team, 'RED');

  if (tabBlue) {
    tabBlue.innerHTML = `${renderTeamLogo(evalData.blue_team, 17, { surface: side === 'blue' ? 'dark' : 'light' })}<span>${esc(bLabel.slice(0, 12))}</span>`;
    tabBlue.classList.toggle('active', side === 'blue');
  }
  if (tabRed) {
    tabRed.innerHTML = `${renderTeamLogo(evalData.red_team, 17, { surface: side === 'red' ? 'dark' : 'light' })}<span>${esc(rLabel.slice(0, 12))}</span>`;
    tabRed.classList.toggle('active', side === 'red');
  }

  const exhaustRoot = evalData.pool_exhaustion || evalData.exhaustion || {};
  const blueRows = normalizeExhaustionRows(exhaustRoot.blue);
  const redRows = normalizeExhaustionRows(exhaustRoot.red);
  const rows = side === 'blue' ? blueRows : redRows;

  const countPinches = (list) => list.filter((r) => Boolean(r.pinch_risk || r.pinch_threat || (!r.already_picked && !r.role_filled && r.remaining_count !== undefined && r.remaining_count <= 2))).length;
  const totalPinches = countPinches(blueRows) + countPinches(redRows);
  const sidePinches = countPinches(rows);

  if (intelBadge) {
    intelBadge.textContent = `${totalPinches} PINCH`;
    intelBadge.classList.toggle('hidden', totalPinches === 0);
  }
  if (alertMeta) {
    alertMeta.textContent = sidePinches > 0 ? `${sidePinches} PINCH RISK` : 'POOLS STABLE';
    alertMeta.style.color = sidePinches > 0 ? 'var(--red-accent)' : 'var(--ink-slate)';
  }

  tbody.innerHTML = rows.map((r) => {
    const total = Math.max(1, Number(r.proven_pool_size ?? r.total_comfort ?? r.total_pool ?? r.pool_size ?? 5));
    const rem = Number(r.remaining_count ?? r.remaining_pool ?? r.remaining ?? 0);
    const alreadyPicked = Boolean(r.already_picked || r.role_filled);
    const pinchRisk = Boolean(r.pinch_risk || r.pinch_threat || (!alreadyPicked && rem <= 2));
    const statusHtml = alreadyPicked
      ? `<span class="status-tag-picked">PICKED</span>`
      : pinchRisk
        ? `<span class="status-tag-pinch">PINCH RISK</span>`
        : `<span class="status-tag-ok">OPEN</span>`;

    const remChamps = Array.isArray(r.remaining_top)
      ? r.remaining_top.slice(0, 5).map((c) => (typeof c === 'string' ? c : c.champion))
      : Array.isArray(r.remaining_champions)
        ? r.remaining_champions.slice(0, 5)
        : [];

    const portraitsHtml = remChamps.length > 0
      ? `<div class="mini-portrait-strip">${remChamps.map((ch) => `
          <div class="mini-portrait" title="${esc(ch)}">
            <img src="${esc(getPortraitUrl(ch))}" alt="${esc(ch)}" loading="eager" onerror="window.__fgPortraitErr && window.__fgPortraitErr(this)" />
          </div>`).join('')}</div>`
      : `<span style="color:var(--ink-slate);font-weight:700;">—</span>`;

    return `
      <tr class="${pinchRisk ? 'is-pinch' : ''}">
        <td><span class="role-chip-inline">${getRoleIconSvg(r.role, 12)} ${esc(r.role)}</span></td>
        <td style="font-weight:800;color:var(--ink-black);">${esc(r.player || r.player_name || r.role)}</td>
        <td>${portraitsHtml}</td>
        <td class="tabular" style="font-weight:800;color:var(--ink-black);">${rem} / ${total}</td>
        <td>${statusHtml}</td>
      </tr>
    `;
  }).join('');
}

function renderCompIntegrity(evalData) {
  const mount = document.getElementById('comp-profile-mount');
  const flexMeta = document.getElementById('flex-count-meta');
  if (!mount) return;

  const audit = evalData.comp_audit || evalData.comp || {};
  const flex = evalData.flex_analysis || {};
  const bc = audit.blue || {};
  const rc = audit.red || {};

  const bFlex = flex.blue?.flex_count ?? flex.blue?.ambiguous_count ?? bc.flex_count ?? 0;
  const rFlex = flex.red?.flex_count ?? flex.red?.ambiguous_count ?? rc.flex_count ?? 0;
  if (flexMeta) flexMeta.textContent = `FLEX B ${bFlex} / R ${rFlex}`;

  const fmtDmg = (c) => {
    if (c.ap_pct !== undefined && c.ad_pct !== undefined && (c.pick_count ?? 0) > 0) {
      return `${Math.round(c.ap_pct)}% AP · ${Math.round(c.ad_pct)}% AD`;
    }
    if (c.damage_split) return `${c.damage_split.AP ?? c.damage_split.ap ?? 0} AP · ${c.damage_split.AD ?? c.damage_split.ad ?? 0} AD`;
    return `${c.ap ?? c.ap_count ?? 0} AP · ${c.ad ?? c.ad_count ?? 0} AD`;
  };
  const fmtVal = (c, keys) => {
    for (const k of keys) {
      if (c[k] !== undefined && c[k] !== null) {
        const n = Number(c[k]);
        return Number.isInteger(n) ? `${n}` : n.toFixed(1);
      }
    }
    return '0';
  };

  const warnings = [
    ...(bc.warnings || []).map((w) => `BLUE: ${w}`),
    ...(rc.warnings || []).map((w) => `RED: ${w}`),
  ];

  if (flexMeta) {
    flexMeta.textContent = warnings.length > 0
      ? `FLEX B ${bFlex} / R ${rFlex}`
      : `FLEX B ${bFlex} / R ${rFlex} · BALANCED`;
  }

  mount.innerHTML = `
    <div class="comp-metrics-row">
      <div class="comp-metric-cell">
        <span class="comp-metric-label">AP / AD SPLIT</span>
        <div class="comp-metric-pair">
          <span class="comp-val-blue">${esc(fmtDmg(bc))}</span>
          <span class="comp-val-red">${esc(fmtDmg(rc))}</span>
        </div>
      </div>
      <div class="comp-metric-cell">
        <span class="comp-metric-label">ENGAGE SCORE</span>
        <div class="comp-metric-pair">
          <span class="comp-val-blue">B ${esc(fmtVal(bc, ['engage', 'engage_score', 'engage_count']))}</span>
          <span class="comp-val-red">R ${esc(fmtVal(rc, ['engage', 'engage_score', 'engage_count']))}</span>
        </div>
      </div>
      <div class="comp-metric-cell">
        <span class="comp-metric-label">FRONTLINE</span>
        <div class="comp-metric-pair">
          <span class="comp-val-blue">B ${esc(fmtVal(bc, ['frontline', 'frontline_score', 'frontline_count']))}</span>
          <span class="comp-val-red">R ${esc(fmtVal(rc, ['frontline', 'frontline_score', 'frontline_count']))}</span>
        </div>
      </div>
    </div>
    ${warnings.length > 0 ? `<div style="margin-top:4px;"><div class="comp-warn-line">${esc(warnings[0])}</div></div>` : ''}
  `;
}
