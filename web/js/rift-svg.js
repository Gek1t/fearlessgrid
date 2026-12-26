/**
 * FearlessGrid — Worlds 25 Monochrome-Silver Summoner's Rift Radar (Official map11.png + Thermal Overlay)
 * - Official Riot Data Dragon map11.png (512x512) graded to monochrome silver-obsidian
 * - Translucent radial thermal glow: Electric Cobalt #0047FF -> Cyan #00A3FF -> Crimson #FF243B
 * - Pixel-calibrated Pit diamonds: Voidgrubs/Baron (168, 151) & Dragon (346, 357)
 */

import { getRiftMapUrl } from './ddragon.js';

const SVG_NS = 'http://www.w3.org/2000/svg';
const FONT_DISPLAY = "'Bahnschrift Condensed', 'Franklin Gothic Demi Cond', 'Impact', 'Arial Narrow', sans-serif";
const FONT_SANS = "'Bahnschrift', 'Segoe UI', system-ui, sans-serif";

function el(tag, attrs = {}, text = null) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== null && v !== undefined) {
      node.setAttribute(k, String(v));
    }
  }
  if (text !== null) {
    node.textContent = text;
  }
  return node;
}

function normalizeHeatCells(heatmapData) {
  if (!heatmapData) return [];

  const rawArr = Array.isArray(heatmapData)
    ? heatmapData
    : (Array.isArray(heatmapData.kill_heatmap_14m)
      ? heatmapData.kill_heatmap_14m
      : (Array.isArray(heatmapData.cells) ? heatmapData.cells : null));

  if (rawArr && rawArr.length > 0) {
    const maxCoord = Math.max(...rawArr.map((c) => Math.max(Number(c.gx ?? 0), Number(c.gy ?? 0))));
    const gridN = Number(heatmapData.grid_size || heatmapData.gridSize || (maxCoord > 5 ? 8 : 6));
    const maxVal = Math.max(1, ...rawArr.map((c) => Number(c.kills ?? c.count ?? c.value ?? c.intensity ?? 0)));
    return rawArr.map((c) => {
      const gx = Number(c.gx ?? c.col ?? c.x ?? 0);
      const gy = Number(c.gy ?? c.row ?? c.y ?? 0);
      const kills = Number(c.kills ?? c.count ?? c.value ?? 0);
      const deaths = Number(c.deaths ?? 0);
      const intensity = c.intensity !== undefined && c.intensity !== null
        ? Number(c.intensity)
        : (kills / maxVal);
      const zoneLabel = c.zone ? String(c.zone).replace(/_/g, ' ') : (c.label || `SECTOR ${gx + 1}-${gy + 1}`);
      return {
        gx,
        gy,
        gridN,
        count: kills,
        deaths,
        intensity: Math.max(0, Math.min(1, intensity)),
        label: zoneLabel,
      };
    });
  }

  const zones = heatmapData.zone_pressure_14m || heatmapData.zones || heatmapData;
  if (zones && typeof zones === 'object') {
    const zoneCoords = {
      TOP_LANE:        { gx: 1, gy: 6, label: 'TOP LANE' },
      TOP_RIVER_GRUBS: { gx: 2, gy: 5, label: 'TOP RIVER GRUBS' },
      MID_LANE:        { gx: 3, gy: 3, label: 'MID LANE' },
      BOT_RIVER_DRAKE: { gx: 5, gy: 2, label: 'BOT RIVER DRAKE' },
      BOT_LANE:        { gx: 6, gy: 1, label: 'BOT LANE' },
      BLUE_JUNGLE:     { gx: 2, gy: 2, label: 'BLUE JUNGLE' },
      RED_JUNGLE:      { gx: 5, gy: 5, label: 'RED JUNGLE' },
    };
    const entries = Object.entries(zones).filter(([k]) => k in zoneCoords);
    if (entries.length > 0) {
      const maxVal = Math.max(1, ...entries.map(([, v]) => Number(v || 0)));
      return entries.map(([k, v]) => ({
        gx: zoneCoords[k].gx,
        gy: zoneCoords[k].gy,
        gridN: 8,
        count: Number(v || 0),
        deaths: 0,
        intensity: Number(v || 0) / maxVal,
        label: zoneCoords[k].label,
      }));
    }
  }
  return [];
}

export function renderRiftSchematic(containerEl, telemetry = {}, activeLayer = 'all', onHoverZone = null) {
  if (!containerEl) return;
  containerEl.innerHTML = '';

  const SIZE = 512;
  const showObjectives = activeLayer === 'all' || activeLayer === 'objectives';
  const showHeat = activeLayer === 'all' || activeLayer === 'kills';

  const mapImg = document.createElement('img');
  mapImg.className = 'rift-map-img';
  mapImg.src = getRiftMapUrl();
  mapImg.alt = `Summoner's Rift official tactical minimap for ${telemetry.teamName || 'Team'}`;
  mapImg.loading = 'eager';
  mapImg.onerror = () => {
    mapImg.style.display = 'none';
  };
  containerEl.appendChild(mapImg);

  const svg = el('svg', {
    class: 'rift-overlay-svg',
    viewBox: `0 0 ${SIZE} ${SIZE}`,
    role: 'img',
    'aria-label': `First-14-minute tactical heatmap and objective overlay for ${telemetry.teamName || 'Team'}`,
  });

  const defs = el('defs');
  const addHeatGrad = (id, innerColor, midColor) => {
    const g = el('radialGradient', { id, cx: '50%', cy: '50%', r: '50%' });
    g.appendChild(el('stop', { offset: '0%', 'stop-color': innerColor }));
    g.appendChild(el('stop', { offset: '55%', 'stop-color': midColor }));
    g.appendChild(el('stop', { offset: '100%', 'stop-color': 'rgba(0,0,0,0)' }));
    defs.appendChild(g);
  };
  addHeatGrad('heat-low',  'rgba(0, 71, 255, 0.56)',  'rgba(0, 71, 255, 0.20)');
  addHeatGrad('heat-mid',  'rgba(0, 163, 255, 0.66)', 'rgba(0, 163, 255, 0.24)');
  addHeatGrad('heat-high', 'rgba(255, 36, 59, 0.80)', 'rgba(255, 36, 59, 0.34)');
  svg.appendChild(defs);

  const cells = normalizeHeatCells(telemetry.heatmap);
  const GRID = cells.length > 0 ? cells[0].gridN : 8;
  const step = SIZE / GRID;
  const gridGroup = el('g', { stroke: 'rgba(255, 255, 255, 0.08)', 'stroke-width': 0.75 });
  for (let i = 1; i < GRID; i++) {
    const pos = i * step;
    gridGroup.appendChild(el('line', { x1: pos, y1: 0, x2: pos, y2: SIZE }));
    gridGroup.appendChild(el('line', { x1: 0, y1: pos, x2: SIZE, y2: pos }));
  }
  svg.appendChild(gridGroup);

  if (showHeat) {
    const cloudGroup = el('g', { id: 'rift-heat-clouds' });
    const hitGroup = el('g', { id: 'rift-heat-hits' });

    cells.forEach((cell) => {
      if (cell.intensity <= 0.02) return;
      const x = cell.gx * step;
      const y = (cell.gridN - 1 - cell.gy) * step;
      const cx = x + step / 2;
      const cy = y + step / 2;

      const gradId = cell.intensity >= 0.7 ? 'heat-high' : cell.intensity >= 0.4 ? 'heat-mid' : 'heat-low';
      const radius = step * (0.64 + cell.intensity * 0.30);

      cloudGroup.appendChild(el('circle', {
        cx, cy, r: radius,
        fill: `url(#${gradId})`,
        'pointer-events': 'none',
      }));

      const hitRect = el('rect', {
        x: x + 2, y: y + 2, width: step - 4, height: step - 4,
        fill: 'transparent',
        stroke: cell.intensity >= 0.7
          ? 'rgba(255, 92, 110, 0.50)'
          : cell.intensity >= 0.4
            ? 'rgba(77, 196, 255, 0.28)'
            : 'rgba(0, 71, 255, 0.18)',
        'stroke-width': cell.intensity >= 0.7 ? 1.2 : 0.75,
        style: 'cursor: crosshair;',
      });

      const report = () => {
        if (onHoverZone) {
          onHoverZone(
            `${cell.label} · PRESSURE ${Math.round(cell.intensity * 100)}%`,
            `${cell.count} KILLS`
          );
        }
      };
      hitRect.addEventListener('mouseenter', report);
      hitRect.addEventListener('click', report);
      hitGroup.appendChild(hitRect);
    });

    svg.appendChild(cloudGroup);
    svg.appendChild(hitGroup);
  }

  const obj = telemetry.early_14m || telemetry.objectives || {};
  const grubVal = obj.avg_voidgrubs ?? obj.voidgrubs_avg ?? obj.voidgrub_first_rate ?? null;
  const heraldVal = obj.herald_rate ?? obj.rift_herald_rate ?? null;
  const drakeVal = obj.avg_early_drakes_14m ?? obj.early_drakes_avg ?? obj.avg_total_drakes ?? null;
  const baronVal = obj.avg_barons ?? obj.baron_rate ?? null;
  const ftVal = obj.first_tower_rate ?? obj.first_tower_pct ?? null;

  const fmtVal = (v, mode = 'pct') => {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return 'N/A';
    const n = Number(v);
    if (mode === 'pct') {
      const pct = n <= 1.001 && n >= 0 ? n * 100 : n;
      return `${pct.toFixed(0)}%`;
    }
    return `${n.toFixed(1)}/G`;
  };

  if (showObjectives) {
    const objGroup = el('g', { id: 'rift-objectives-layer' });

    // Top-River Pit (Voidgrubs / Herald / Baron) — calibrated (168, 151)
    const bx = 168;
    const by = 151;
    const topPit = el('g', { style: 'cursor: pointer;' });
    topPit.appendChild(el('polygon', {
      points: `${bx},${by - 19} ${bx + 19},${by} ${bx},${by + 19} ${bx - 19},${by}`,
      fill: '#000000',
      stroke: '#00A3FF',
      'stroke-width': 2.4,
    }));
    topPit.appendChild(el('text', {
      x: bx, y: by + 5, 'text-anchor': 'middle', fill: '#FFFFFF',
      'font-family': FONT_DISPLAY, 'font-size': '14', 'font-weight': '800',
    }, 'VG'));

    const grubLabel = grubVal !== null ? `GRUBS ${fmtVal(grubVal, obj.avg_voidgrubs !== undefined || obj.voidgrubs_avg !== undefined ? 'avg' : 'pct')}` : 'TOP PIT';
    const heraldLabel = heraldVal !== null ? `HERALD ${fmtVal(heraldVal, 'pct')}` : (baronVal !== null ? `BARON ${fmtVal(baronVal, 'avg')}` : 'TOP RIVER');

    topPit.appendChild(el('rect', { x: 194, y: 128, width: 138, height: 46, fill: 'rgba(0, 0, 0, 0.92)', stroke: 'rgba(255,255,255,0.45)', 'stroke-width': 1 }));
    topPit.appendChild(el('rect', { x: 194, y: 128, width: 4, height: 46, fill: '#00A3FF' }));
    topPit.appendChild(el('text', {
      x: 206, y: 147, fill: '#FFFFFF',
      'font-family': FONT_DISPLAY, 'font-size': '14.5', 'font-weight': '800', 'letter-spacing': '0.5',
    }, grubLabel));
    topPit.appendChild(el('text', {
      x: 206, y: 165, fill: '#939CAE',
      'font-family': FONT_SANS, 'font-size': '11.5', 'font-weight': '700',
    }, heraldLabel));

    topPit.addEventListener('mouseenter', () => {
      if (onHoverZone) onHoverZone(`VOIDGRUB PIT · ${grubLabel} · ${heraldLabel}`, 'TOP RIVER');
    });
    objGroup.appendChild(topPit);

    // Bot-River Pit (Dragon) — calibrated (346, 357)
    const dx = 346;
    const dy = 357;
    const botPit = el('g', { style: 'cursor: pointer;' });
    botPit.appendChild(el('polygon', {
      points: `${dx},${dy - 19} ${dx + 19},${dy} ${dx},${dy + 19} ${dx - 19},${dy}`,
      fill: '#000000',
      stroke: '#FF243B',
      'stroke-width': 2.4,
    }));
    botPit.appendChild(el('text', {
      x: dx, y: dy + 5, 'text-anchor': 'middle', fill: '#FFFFFF',
      'font-family': FONT_DISPLAY, 'font-size': '14', 'font-weight': '800',
    }, 'DR'));

    const drakeLabel = drakeVal !== null ? `DRAKE ${fmtVal(drakeVal, 'avg')}` : 'DRAGON PIT';
    const ftLabel = ftVal !== null ? `1ST TOWER ${fmtVal(ftVal, 'pct')}` : 'BOT RIVER';

    botPit.appendChild(el('rect', { x: 182, y: 334, width: 138, height: 46, fill: 'rgba(0, 0, 0, 0.92)', stroke: 'rgba(255,255,255,0.45)', 'stroke-width': 1 }));
    botPit.appendChild(el('rect', { x: 316, y: 334, width: 4, height: 46, fill: '#FF243B' }));
    botPit.appendChild(el('text', {
      x: 192, y: 353, fill: '#FFFFFF',
      'font-family': FONT_DISPLAY, 'font-size': '14.5', 'font-weight': '800', 'letter-spacing': '0.5',
    }, drakeLabel));
    botPit.appendChild(el('text', {
      x: 192, y: 371, fill: '#939CAE',
      'font-family': FONT_SANS, 'font-size': '11.5', 'font-weight': '700',
    }, ftLabel));

    botPit.addEventListener('mouseenter', () => {
      if (onHoverZone) onHoverZone(`DRAGON PIT · ${drakeLabel} · ${ftLabel}`, 'BOT RIVER');
    });
    objGroup.appendChild(botPit);

    svg.appendChild(objGroup);
  }

  // Stark Corner Side Labels
  svg.appendChild(el('rect', { x: 10, y: 480, width: 52, height: 22, fill: '#000000', stroke: '#00A3FF', 'stroke-width': 1.4 }));
  svg.appendChild(el('text', {
    x: 36, y: 496, 'text-anchor': 'middle', fill: '#4DC4FF',
    'font-family': FONT_DISPLAY, 'font-size': '12.5', 'font-weight': '800',
  }, 'BLUE'));

  svg.appendChild(el('rect', { x: 450, y: 10, width: 52, height: 22, fill: '#000000', stroke: '#FF243B', 'stroke-width': 1.4 }));
  svg.appendChild(el('text', {
    x: 476, y: 26, 'text-anchor': 'middle', fill: '#FF5C6E',
    'font-family': FONT_DISPLAY, 'font-size': '12.5', 'font-weight': '800',
  }, 'RED'));

  svg.appendChild(el('rect', { x: 10, y: 10, width: 108, height: 22, fill: '#0047FF' }));
  svg.appendChild(el('text', {
    x: 18, y: 25, fill: '#FFFFFF',
    'font-family': FONT_DISPLAY, 'font-size': '12', 'font-weight': '800', 'letter-spacing': '0.6',
  }, `14M · ${activeLayer.toUpperCase()}`));

  containerEl.appendChild(svg);
}
