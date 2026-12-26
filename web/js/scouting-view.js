/**
 * FearlessGrid — Tab 2: Worlds 25/26 Arena Broadcast Scouting Desk
 * - Cinematic splash-backed Cobalt/Obsidian masthead with Real 72x72 Team Logo
 * - Metallic silver-white stat bar + glowing broadcast-bezel official map11.png Rift Radar
 * - Clean uncluttered Worlds broadcast analyst layout (FEARLESS SHIFT | TENDENCIES | PLAYBOOK)
 */

import { getChampionMeta } from './static-engine.js';
import { getCenteredSplashUrl, getFallbackSplashUrl, getPortraitUrl, getRoleIconSvg } from './ddragon.js';
import { renderRiftSchematic } from './rift-svg.js';
import { renderTeamLogo } from './team-crests.js';

function esc(val) {
  return String(val ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function toPct(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return 0;
  const n = Number(val);
  return n >= 0 && n <= 1.0001 ? n * 100 : n;
}

function fmtDur(sec) {
  const s = Math.round(Number(sec || 0));
  if (!s) return '--:--';
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${m}:${String(rem).padStart(2, '0')}`;
}

function detectChampInText(text, catalog) {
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

export function renderScoutingView(state, scoutData) {
  if (!scoutData) return;

  renderHeroBanner(scoutData);
  renderRiftAndObjectives(state, scoutData);
  renderFearlessShiftPanel(state, scoutData);
  renderTendenciesPanel(state, scoutData);
  renderPlaybookPanel(state, scoutData);
}

function renderHeroBanner(scoutData) {
  const t = scoutData.team || {};
  const vs = scoutData.vs_team || {};
  const e14 = scoutData.early_14m || {};
  const h2h = scoutData.head_to_head;

  const teamName = t.name || 'UNKNOWN TEAM';
  const vsName = typeof vs === 'string' ? vs : (vs.name || 'OPPONENT');

  // Atmospheric signature champion centered splash backdrop behind the Scouting Masthead
  const splashImg = document.getElementById('scout-hero-splash');
  const topChamp = scoutData.repeat_tendencies?.top_picks?.[0]?.champion || 'Azir';
  if (splashImg) {
    splashImg.src = getCenteredSplashUrl(topChamp);
    splashImg.alt = `${topChamp} backdrop`;
    splashImg.onerror = () => {
      if (splashImg.dataset.fb !== '1') {
        splashImg.dataset.fb = '1';
        splashImg.src = getFallbackSplashUrl(topChamp);
      } else {
        splashImg.style.display = 'none';
      }
    };
  }

  // Real 72x72 Team Logo on dark hero plate
  const crestMount = document.getElementById('scout-team-crest');
  if (crestMount) {
    crestMount.innerHTML = renderTeamLogo(t, 72, { surface: 'hero' });
  }

  const setText = (id, text) => {
    const n = document.getElementById(id);
    if (n) n.textContent = text;
  };

  setText('scout-kicker', `OPPONENT DOSSIER · VS ${vsName.toUpperCase()}`);
  setText('scout-team-name', teamName);

  const h2hStr = h2h && h2h.games_played
    ? ` · H2H ${h2h.games_won}W-${h2h.games_played - h2h.games_won}L`
    : '';
  setText(
    'scout-team-meta',
    `${(t.region || 'PRO CIRCUIT').toUpperCase()} · ${t.series_played ?? 0} SERIES · ${t.games_played ?? 0} GAMES${h2hStr}`
  );

  const wr = toPct(t.win_rate);
  const blueWr = toPct(t.blue_win_rate);
  const redWr = toPct(t.red_win_rate);
  const fb = toPct(e14.first_blood_rate);

  setText('kpi-overall-wr', `${wr.toFixed(1)}%`);
  setText('kpi-games-count', `${t.games_won ?? 0}W – ${(t.games_played ?? 0) - (t.games_won ?? 0)}L`);
  setText('kpi-blue-wr', `${blueWr.toFixed(1)}%`);
  setText('kpi-blue-record', `${t.blue_wins ?? 0}W – ${(t.blue_games ?? 0) - (t.blue_wins ?? 0)}L`);
  setText('kpi-red-wr', `${redWr.toFixed(1)}%`);
  setText('kpi-red-record', `${t.red_wins ?? 0}W – ${(t.red_games ?? 0) - (t.red_wins ?? 0)}L`);
  setText('kpi-fb-rate', `${fb.toFixed(1)}%`);
  setText('kpi-avg-dur', `${fmtDur(t.avg_game_duration_sec)} AVG`);
}

function renderRiftAndObjectives(state, scoutData) {
  const e14 = scoutData.early_14m || {};
  const svgMount = document.getElementById('rift-svg-mount');
  const readout = document.getElementById('rift-readout-bar');
  const barsMount = document.getElementById('objective-bars-mount');

  document.querySelectorAll('#rift-layer-controls .rift-layer-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.layer === state.riftLayer);
  });

  if (svgMount) {
    renderRiftSchematic(
      svgMount,
      {
        teamName: scoutData.team?.name || 'Opponent',
        early_14m: e14,
        heatmap: e14.kill_heatmap_14m?.length ? e14.kill_heatmap_14m : e14.zone_pressure_14m,
      },
      state.riftLayer || 'all',
      (leftTxt, rightTxt) => {
        if (readout) {
          readout.innerHTML = `<span>${esc(leftTxt)}</span><span>${esc(rightTxt)}</span>`;
        }
      }
    );
  }

  if (!barsMount) return;

  const avgGrubs = Number(e14.avg_voidgrubs ?? 0);
  const grubPct = Math.min(100, (avgGrubs / 6) * 100);
  const grubFirst = toPct(e14.voidgrub_first_rate);
  const earlyDrakes = Number(e14.avg_early_drakes_14m ?? 0);
  const drakePct = Math.min(100, (earlyDrakes / 2.5) * 100);
  const herald = toPct(e14.herald_rate);
  const firstTower = toPct(e14.first_tower_rate);
  const platesTop = Number(e14.avg_plates_top ?? 0);
  const platesMid = Number(e14.avg_plates_mid ?? 0);
  const platesBot = Number(e14.avg_plates_bot ?? 0);
  const objIdentity = e14.objective_identity ? String(e14.objective_identity).replace(/_/g, ' ') : '';

  barsMount.innerHTML = `
    ${objIdentity ? `<div class="obj-identity-line">${esc(objIdentity)}</div>` : ''}

    <div class="obj-row">
      <div class="obj-row-top">
        <span>VOIDGRUBS</span>
        <span>${avgGrubs.toFixed(2)} / G · ${grubFirst.toFixed(0)}% FIRST</span>
      </div>
      <div class="obj-track"><div class="obj-fill" style="width:${grubPct.toFixed(1)}%"></div></div>
    </div>

    <div class="obj-row">
      <div class="obj-row-top">
        <span>EARLY DRAKES</span>
        <span>${earlyDrakes.toFixed(2)} / G · ${Number(e14.avg_total_drakes ?? earlyDrakes).toFixed(1)} TOTAL</span>
      </div>
      <div class="obj-track"><div class="obj-fill red" style="width:${drakePct.toFixed(1)}%"></div></div>
    </div>

    <div class="obj-row">
      <div class="obj-row-top">
        <span>HERALD</span>
        <span>${herald.toFixed(1)}%</span>
      </div>
      <div class="obj-track"><div class="obj-fill cyan" style="width:${herald.toFixed(1)}%"></div></div>
    </div>

    <div class="obj-row">
      <div class="obj-row-top">
        <span>FIRST TOWER</span>
        <span>${firstTower.toFixed(1)}%</span>
      </div>
      <div class="obj-track"><div class="obj-fill black" style="width:${firstTower.toFixed(1)}%"></div></div>
      <div class="obj-note">14M PLATES · TOP ${platesTop.toFixed(1)} · MID ${platesMid.toFixed(1)} · BOT ${platesBot.toFixed(1)}</div>
    </div>
  `;
}

function renderFearlessShiftPanel(state, scoutData) {
  const mount = document.getElementById('fearless-shift-mount');
  const htwMount = document.getElementById('scout-shift-htw-mount');
  if (!mount) return;

  const fs = scoutData.fearless_shift || {};
  const g12Wr = toPct(fs.g12_win_rate);
  const g35Wr = toPct(fs.g35_win_rate);
  const delta = fs.win_rate_delta_pct !== undefined
    ? Number(fs.win_rate_delta_pct)
    : Number((g35Wr - g12Wr).toFixed(1));
  const g12Games = Number(fs.g12_games ?? 0);
  const g35Games = Number(fs.g35_games ?? 0);
  const g12Uniq = Number(fs.g12_unique_champs ?? 0);
  const g35Uniq = Number(fs.g35_unique_champs ?? 0);
  const expRatio = fs.pool_expansion_ratio ? `${Number(fs.pool_expansion_ratio).toFixed(2)}×` : `${g35Uniq} UNIQ`;
  const fatigueLabel = String(fs.fatigue_classification || 'DEEP-SERIES PROFILE')
    .replace(/G35/g, 'G3–5')
    .replace(/_/g, ' ');

  const renderPickList = (list) => {
    if (!Array.isArray(list) || list.length === 0) {
      return `<div class="shift-champ-row"><span class="shift-champ-meta">NO SAMPLE DATA</span></div>`;
    }
    return list.slice(0, 5).map((item) => {
      const name = typeof item === 'string' ? item : (item.champion || item.name);
      const meta = getChampionMeta(name);
      const count = typeof item === 'object' ? (item.games ?? item.count ?? 0) : null;
      const wr = typeof item === 'object' && (item.win_rate !== undefined || item.wr !== undefined)
        ? `${toPct(item.win_rate ?? item.wr).toFixed(0)}%`
        : '';
      return `
        <div class="shift-champ-row">
          <div class="champ-inline-cell">
            <div class="shift-portrait" data-fallback-code="${esc(meta.code)}">
              <img src="${esc(getPortraitUrl(name))}" alt="${esc(name)}" loading="eager" onerror="window.__fgPortraitErr && window.__fgPortraitErr(this)" />
            </div>
            <span class="shift-champ-name">${esc(name)}</span>
          </div>
          <span class="shift-champ-meta">${count !== null ? `${count}G` : ''}${wr ? ` · ${esc(wr)}` : ''}</span>
        </div>
      `;
    }).join('');
  };

  mount.innerHTML = `
    <div class="shift-open-stats">
      <div class="shift-mon-cell">
        <span class="shift-mon-k">GAMES 1–2</span>
        <span class="shift-mon-v">${g12Wr.toFixed(1)}%</span>
        <span class="shift-mon-d">${g12Games}G · ${g12Uniq} CHAMPIONS</span>
      </div>
      <div class="shift-mon-cell">
        <span class="shift-mon-k">GAMES 3–5</span>
        <span class="shift-mon-v ${delta < -2 ? 'drop' : 'gain'}">${g35Wr.toFixed(1)}%</span>
        <span class="shift-mon-d">${delta >= 0 ? '+' : ''}${delta.toFixed(1)}% SHIFT · ${g35Games}G</span>
      </div>
      <div class="shift-mon-cell">
        <span class="shift-mon-k">EXPANSION</span>
        <span class="shift-mon-v">${esc(expRatio)}</span>
        <span class="shift-mon-d">${esc(fatigueLabel)}</span>
      </div>
    </div>

    <div class="shift-compare-grid">
      <div>
        <div class="shift-col-hdr early">GAMES 1–2 CORE</div>
        ${renderPickList(fs.g12_top_picks)}
      </div>
      <div>
        <div class="shift-col-hdr deep">GAMES 3–5 EMERGING</div>
        ${renderPickList(fs.g35_top_picks?.length ? fs.g35_top_picks : fs.g35_emerging_picks)}
      </div>
    </div>
  `;

  if (htwMount) {
    const topItem = (scoutData.how_to_win || [])[0];
    if (!topItem) {
      htwMount.innerHTML = '';
      return;
    }
    const title = topItem.title || topItem.headline || 'COUNTER CALL';
    const detail = topItem.evidence || topItem.detail || '';
    const action = topItem.action ? ` ${topItem.action}` : '';
    const badge = topItem.metric_badge || topItem.metric || 'PRIORITY';
    const champ = detectChampInText(title, state.champions);
    const thumb = champ
      ? `<div class="scout-counter-thumb"><img src="${esc(getPortraitUrl(champ))}" alt="${esc(champ)}" loading="eager" onerror="window.__fgPortraitErr && window.__fgPortraitErr(this)" /></div>`
      : '';

    htwMount.innerHTML = `
      <div class="scout-counter-strip ${champ ? '' : 'no-img'}">
        ${thumb}
        <div style="min-width:0;">
          <div class="scout-counter-title">${esc(title)}</div>
          <div class="scout-counter-detail">${esc(detail)}${esc(action)}</div>
        </div>
        <span class="scout-counter-badge">${esc(badge)}</span>
      </div>
    `;
  }
}

function renderTendenciesPanel(state, scoutData) {
  const tbody = document.getElementById('tendencies-tbody');
  if (!tbody) return;

  const rt = scoutData.repeat_tendencies || {};
  const tab = state.tendencyTab || 'picks';
  const totalGames = Math.max(1, Number(scoutData.team?.games_played || 1));

  document.querySelectorAll('#tendencies-subtabs .subtab-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.tendency === tab);
  });

  let rows = [];
  let barClass = 'blue';
  if (tab === 'picks') {
    rows = rt.top_picks || [];
    barClass = 'blue';
  } else if (tab === 'phase1') {
    rows = rt.first_pick_b1 || rt.top_picks || [];
    barClass = 'blue';
  } else if (tab === 'bans_against') {
    rows = rt.top_bans_against_team || [];
    barClass = 'red';
  } else {
    rows = rt.top_bans_by_team || [];
    barClass = '';
  }

  if (!Array.isArray(rows) || rows.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="color:var(--ink-slate);font-weight:700;">NO TENDENCY DATA IN CURRENT SAMPLE.</td></tr>`;
    return;
  }

  tbody.innerHTML = rows.slice(0, 8).map((row, idx) => {
    const champ = row.champion || row.name || '-';
    const meta = getChampionMeta(champ);
    const role = row.role || row.primary_role || meta.role;
    const count = Number(row.games ?? row.count ?? row.picks ?? row.bans ?? row.phase1_count ?? 0);
    const rate = row.share_pct !== undefined
      ? Number(row.share_pct)
      : row.ban_pct !== undefined
        ? Number(row.ban_pct)
        : row.presence_rate !== undefined
          ? toPct(row.presence_rate)
          : row.pick_rate !== undefined
            ? toPct(row.pick_rate)
            : row.ban_rate !== undefined
              ? toPct(row.ban_rate)
              : row.rate !== undefined
                ? toPct(row.rate)
                : Math.min(100, (count / totalGames) * 100);
    const wr = row.win_rate !== undefined || row.winrate !== undefined
      ? `${toPct(row.win_rate ?? row.winrate).toFixed(1)}%`
      : '—';

    return `
      <tr>
        <td class="rank-num">${idx + 1}</td>
        <td>
          <div class="champ-inline-cell">
            <div class="table-champ-portrait" data-fallback-code="${esc(meta.code)}">
              <img src="${esc(getPortraitUrl(champ))}" alt="${esc(champ)}" loading="eager" onerror="window.__fgPortraitErr && window.__fgPortraitErr(this)" />
            </div>
            <span class="table-champ-name">${esc(champ)}</span>
          </div>
        </td>
        <td><span class="role-chip-inline">${getRoleIconSvg(role, 12)} ${esc(role)}</span></td>
        <td class="num-col" style="font-weight:800;">${count}</td>
        <td>
          <div class="inline-bar-cell">
            <div class="mini-bar-track">
              <div class="mini-bar-fill ${barClass}" style="width:${Math.max(4, Math.min(100, rate))}%"></div>
            </div>
            <span class="bar-pct-num">${rate.toFixed(1)}%</span>
          </div>
        </td>
        <td class="num-col" style="font-weight:800;font-size:15px;">${esc(wr)}</td>
      </tr>
    `;
  }).join('');
}

function renderPlaybookPanel(state, scoutData) {
  const htwMount = document.getElementById('htw-scouting-mount');
  const rosterTbody = document.getElementById('scout-roster-tbody');

  if (htwMount) {
    const items = scoutData.how_to_win || [];
    htwMount.innerHTML = items.length > 0
      ? items.slice(0, 3).map((item) => {
          const pri = String(item.priority || item.severity || '').toLowerCase();
          const isCrit = pri.includes('crit') || pri.includes('p1') || pri === 'high';
          const title = item.title || item.headline || 'TACTICAL CALL';
          const detail = `${item.evidence || item.detail || ''}${item.action ? ` ${item.action}` : ''}`;
          const badge = item.metric_badge || item.metric || '';
          const champ = detectChampInText(title, state.champions);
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
                <div class="htw-detail" style="-webkit-line-clamp:2;">${esc(detail)}</div>
              </div>
            </div>
          `;
        }).join('')
      : `<div class="htw-open-item no-img"><span class="htw-accent-tick"></span><div class="htw-headline">NO MATCHUP IMPERATIVES COMPUTED</div></div>`;
  }

  if (rosterTbody) {
    const pools = scoutData.roster_pools || [];
    if (pools.length === 0) {
      rosterTbody.innerHTML = `<tr><td colspan="4" style="color:var(--ink-slate);font-weight:700;">NO ROSTER DATA AVAILABLE.</td></tr>`;
      return;
    }
    rosterTbody.innerHTML = pools.map((r) => {
      const topPool = (r.pool || []).slice(0, 6);
      const portraitsHtml = topPool.length > 0
        ? `<div class="roster-sig-strip">${topPool.map((p) => {
            const chName = typeof p === 'string' ? p : p.champion;
            const games = typeof p === 'object' ? (p.games ?? 0) : null;
            return `
              <div class="sig-portrait" title="${esc(chName)}${games !== null ? ` (${games}G)` : ''}">
                <img src="${esc(getPortraitUrl(chName))}" alt="${esc(chName)}" loading="eager" onerror="window.__fgPortraitErr && window.__fgPortraitErr(this)" />
                ${games !== null ? `<span class="sig-count-pip">${games}</span>` : ''}
              </div>
            `;
          }).join('')}</div>`
        : '—';
      return `
        <tr>
          <td><span class="role-chip-inline">${getRoleIconSvg(r.role, 12)} ${esc(r.role)}</span></td>
          <td style="font-weight:800;font-size:15px;">${esc(r.player || r.name || r.role)}</td>
          <td>${portraitsHtml}</td>
          <td class="num-col" style="font-weight:800;font-size:18px;color:var(--cobalt);">${r.unique_champs ?? (r.pool?.length || 0)}</td>
        </tr>
      `;
    }).join('');
  }
}
