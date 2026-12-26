/**
 * FearlessGrid — Standalone Client-Side Static Engine (Dual-Mode Fallback)
 * Mirrors the exact frozen HTTP /api/* contract (#60) so GitHub Pages static hosting
 * works 100% standalone with zero server dependency and ZERO raw GRID files.
 * Strictly license-compliant synthetic/illustrative demo mode (is_synthetic_fallback: true).
 */

export const LICENSE_NOTICE =
  "Match data is provided by GRID. FearlessGrid isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.";

export const DRAFT_SEQUENCE = [
  { step: 1,  sequence: 1,  side: 'blue', type: 'ban',  slot: 0, phase: 1, label: 'BLUE BAN 1',  code: 'BB1' },
  { step: 2,  sequence: 2,  side: 'red',  type: 'ban',  slot: 0, phase: 1, label: 'RED BAN 1',   code: 'RB1' },
  { step: 3,  sequence: 3,  side: 'blue', type: 'ban',  slot: 1, phase: 1, label: 'BLUE BAN 2',  code: 'BB2' },
  { step: 4,  sequence: 4,  side: 'red',  type: 'ban',  slot: 1, phase: 1, label: 'RED BAN 2',   code: 'RB2' },
  { step: 5,  sequence: 5,  side: 'blue', type: 'ban',  slot: 2, phase: 1, label: 'BLUE BAN 3',  code: 'BB3' },
  { step: 6,  sequence: 6,  side: 'red',  type: 'ban',  slot: 2, phase: 1, label: 'RED BAN 3',   code: 'RB3' },
  { step: 7,  sequence: 7,  side: 'blue', type: 'pick', slot: 0, phase: 1, label: 'BLUE PICK 1', code: 'B1' },
  { step: 8,  sequence: 8,  side: 'red',  type: 'pick', slot: 0, phase: 1, label: 'RED PICK 1',  code: 'R1' },
  { step: 9,  sequence: 9,  side: 'red',  type: 'pick', slot: 1, phase: 1, label: 'RED PICK 2',  code: 'R2' },
  { step: 10, sequence: 10, side: 'blue', type: 'pick', slot: 1, phase: 1, label: 'BLUE PICK 2', code: 'B2' },
  { step: 11, sequence: 11, side: 'blue', type: 'pick', slot: 2, phase: 1, label: 'BLUE PICK 3', code: 'B3' },
  { step: 12, sequence: 12, side: 'red',  type: 'pick', slot: 2, phase: 1, label: 'RED PICK 3',  code: 'R3' },
  { step: 13, sequence: 13, side: 'red',  type: 'ban',  slot: 3, phase: 2, label: 'RED BAN 4',   code: 'RB4' },
  { step: 14, sequence: 14, side: 'blue', type: 'ban',  slot: 3, phase: 2, label: 'BLUE BAN 4',  code: 'BB4' },
  { step: 15, sequence: 15, side: 'red',  type: 'ban',  slot: 4, phase: 2, label: 'RED BAN 5',   code: 'RB5' },
  { step: 16, sequence: 16, side: 'blue', type: 'ban',  slot: 4, phase: 2, label: 'BLUE BAN 5',  code: 'BB5' },
  { step: 17, sequence: 17, side: 'red',  type: 'pick', slot: 3, phase: 2, label: 'RED PICK 4',  code: 'R4' },
  { step: 18, sequence: 18, side: 'blue', type: 'pick', slot: 3, phase: 2, label: 'BLUE PICK 4', code: 'B4' },
  { step: 19, sequence: 19, side: 'blue', type: 'pick', slot: 4, phase: 2, label: 'BLUE PICK 5', code: 'B5' },
  { step: 20, sequence: 20, side: 'red',  type: 'pick', slot: 4, phase: 2, label: 'RED PICK 5',  code: 'R5' },
];

export const CHAMPION_CATALOG = [
  // TOP
  { name: "K'Sante",      code: 'KS', primary_role: 'TOP', roles: ['TOP'],        damage: 'AD',    engage: 2, frontline: 3, scaling: 2, win_rate: 51.4, presence_rate: 44.2, is_flex: false },
  { name: 'Rumble',       code: 'RU', primary_role: 'TOP', roles: ['TOP', 'MID'], damage: 'AP',    engage: 2, frontline: 1, scaling: 2, win_rate: 52.8, presence_rate: 48.0, is_flex: true  },
  { name: 'Ambessa',      code: 'AM', primary_role: 'TOP', roles: ['TOP', 'MID'], damage: 'AD',    engage: 2, frontline: 2, scaling: 3, win_rate: 52.1, presence_rate: 39.5, is_flex: true  },
  { name: 'Gnar',         code: 'GN', primary_role: 'TOP', roles: ['TOP'],        damage: 'AD',    engage: 3, frontline: 2, scaling: 2, win_rate: 50.9, presence_rate: 35.1, is_flex: false },
  { name: 'Renekton',     code: 'RN', primary_role: 'TOP', roles: ['TOP'],        damage: 'AD',    engage: 2, frontline: 2, scaling: 1, win_rate: 50.4, presence_rate: 33.4, is_flex: false },
  { name: 'Jayce',        code: 'JY', primary_role: 'TOP', roles: ['TOP', 'MID'], damage: 'AD',    engage: 0, frontline: 0, scaling: 2, win_rate: 51.7, presence_rate: 36.2, is_flex: true  },
  { name: 'Jax',          code: 'JX', primary_role: 'TOP', roles: ['TOP'],        damage: 'MIXED', engage: 2, frontline: 2, scaling: 3, win_rate: 51.2, presence_rate: 31.0, is_flex: false },
  { name: 'Ornn',         code: 'OR', primary_role: 'TOP', roles: ['TOP'],        damage: 'AP',    engage: 3, frontline: 3, scaling: 3, win_rate: 50.8, presence_rate: 26.5, is_flex: false },
  { name: 'Sion',         code: 'SI', primary_role: 'TOP', roles: ['TOP'],        damage: 'AD',    engage: 2, frontline: 3, scaling: 2, win_rate: 50.1, presence_rate: 22.8, is_flex: false },
  { name: 'Gwen',         code: 'GW', primary_role: 'TOP', roles: ['TOP'],        damage: 'AP',    engage: 1, frontline: 1, scaling: 3, win_rate: 51.9, presence_rate: 28.9, is_flex: false },
  { name: 'Aatrox',       code: 'AA', primary_role: 'TOP', roles: ['TOP'],        damage: 'AD',    engage: 1, frontline: 2, scaling: 2, win_rate: 49.8, presence_rate: 24.0, is_flex: false },
  { name: 'Camille',      code: 'CA', primary_role: 'TOP', roles: ['TOP'],        damage: 'AD',    engage: 2, frontline: 1, scaling: 3, win_rate: 50.5, presence_rate: 21.4, is_flex: false },
  { name: 'Gragas',       code: 'GR', primary_role: 'TOP', roles: ['TOP', 'JGL'], damage: 'AP',    engage: 2, frontline: 2, scaling: 2, win_rate: 50.6, presence_rate: 25.7, is_flex: true  },
  { name: 'Yorick',       code: 'YO', primary_role: 'TOP', roles: ['TOP'],        damage: 'AD',    engage: 0, frontline: 2, scaling: 2, win_rate: 49.7, presence_rate: 16.0, is_flex: false },

  // JGL
  { name: 'Sejuani',      code: 'SJ', primary_role: 'JGL', roles: ['JGL', 'TOP'], damage: 'AP',    engage: 3, frontline: 3, scaling: 2, win_rate: 52.6, presence_rate: 49.0, is_flex: true  },
  { name: 'Vi',           code: 'VI', primary_role: 'JGL', roles: ['JGL'],        damage: 'AD',    engage: 3, frontline: 2, scaling: 2, win_rate: 51.8, presence_rate: 46.5, is_flex: false },
  { name: 'Maokai',       code: 'MK', primary_role: 'JGL', roles: ['JGL', 'SUP'], damage: 'AP',    engage: 3, frontline: 3, scaling: 2, win_rate: 52.0, presence_rate: 42.1, is_flex: true  },
  { name: 'Xin Zhao',     code: 'XZ', primary_role: 'JGL', roles: ['JGL'],        damage: 'AD',    engage: 2, frontline: 2, scaling: 1, win_rate: 51.5, presence_rate: 38.0, is_flex: false },
  { name: 'Skarner',      code: 'SK', primary_role: 'JGL', roles: ['JGL'],        damage: 'AD',    engage: 3, frontline: 3, scaling: 2, win_rate: 52.9, presence_rate: 58.2, is_flex: false },
  { name: 'Viego',        code: 'VG', primary_role: 'JGL', roles: ['JGL'],        damage: 'AD',    engage: 1, frontline: 1, scaling: 2, win_rate: 51.1, presence_rate: 32.5, is_flex: false },
  { name: 'Wukong',       code: 'WK', primary_role: 'JGL', roles: ['JGL', 'TOP'], damage: 'AD',    engage: 3, frontline: 2, scaling: 2, win_rate: 51.6, presence_rate: 34.4, is_flex: true  },
  { name: 'Zyra',         code: 'ZY', primary_role: 'JGL', roles: ['JGL', 'SUP'], damage: 'AP',    engage: 1, frontline: 0, scaling: 2, win_rate: 50.7, presence_rate: 28.0, is_flex: true  },
  { name: 'Nocturne',     code: 'NC', primary_role: 'JGL', roles: ['JGL'],        damage: 'AD',    engage: 3, frontline: 1, scaling: 1, win_rate: 50.9, presence_rate: 26.2, is_flex: false },
  { name: 'Poppy',        code: 'PP', primary_role: 'JGL', roles: ['JGL', 'SUP', 'TOP'], damage: 'AD', engage: 2, frontline: 2, scaling: 2, win_rate: 51.4, presence_rate: 37.8, is_flex: true },
  { name: 'Ivern',        code: 'IV', primary_role: 'JGL', roles: ['JGL'],        damage: 'AP',    engage: 1, frontline: 1, scaling: 2, win_rate: 50.8, presence_rate: 24.5, is_flex: false },
  { name: 'Nidalee',      code: 'NI', primary_role: 'JGL', roles: ['JGL'],        damage: 'AP',    engage: 0, frontline: 0, scaling: 1, win_rate: 49.9, presence_rate: 23.0, is_flex: false },
  { name: 'Pantheon',     code: 'PA', primary_role: 'JGL', roles: ['JGL', 'SUP'], damage: 'AD',    engage: 2, frontline: 1, scaling: 1, win_rate: 51.0, presence_rate: 25.1, is_flex: true  },
  { name: 'Lee Sin',      code: 'LS', primary_role: 'JGL', roles: ['JGL'],        damage: 'AD',    engage: 2, frontline: 1, scaling: 1, win_rate: 50.2, presence_rate: 22.0, is_flex: false },

  // MID
  { name: 'Azir',         code: 'AZ', primary_role: 'MID', roles: ['MID'],        damage: 'AP',    engage: 2, frontline: 0, scaling: 3, win_rate: 52.3, presence_rate: 48.8, is_flex: false },
  { name: 'Orianna',      code: 'OI', primary_role: 'MID', roles: ['MID'],        damage: 'AP',    engage: 2, frontline: 0, scaling: 3, win_rate: 51.9, presence_rate: 45.2, is_flex: false },
  { name: 'Aurora',       code: 'AU', primary_role: 'MID', roles: ['MID', 'TOP'], damage: 'AP',    engage: 2, frontline: 0, scaling: 2, win_rate: 52.4, presence_rate: 54.0, is_flex: true  },
  { name: 'Yone',         code: 'YN', primary_role: 'MID', roles: ['MID', 'TOP'], damage: 'MIXED', engage: 2, frontline: 1, scaling: 3, win_rate: 51.6, presence_rate: 40.3, is_flex: true  },
  { name: 'Taliyah',      code: 'TL', primary_role: 'MID', roles: ['MID', 'JGL'], damage: 'AP',    engage: 1, frontline: 0, scaling: 2, win_rate: 51.7, presence_rate: 41.0, is_flex: true  },
  { name: 'Ahri',         code: 'AH', primary_role: 'MID', roles: ['MID'],        damage: 'AP',    engage: 2, frontline: 0, scaling: 2, win_rate: 51.1, presence_rate: 32.0, is_flex: false },
  { name: 'Corki',        code: 'CK', primary_role: 'MID', roles: ['MID', 'BOT'], damage: 'AD',    engage: 0, frontline: 0, scaling: 2, win_rate: 51.5, presence_rate: 38.6, is_flex: true  },
  { name: 'Sylas',        code: 'SY', primary_role: 'MID', roles: ['MID'],        damage: 'AP',    engage: 2, frontline: 1, scaling: 2, win_rate: 51.3, presence_rate: 33.5, is_flex: false },
  { name: 'Viktor',       code: 'VK', primary_role: 'MID', roles: ['MID'],        damage: 'AP',    engage: 0, frontline: 0, scaling: 3, win_rate: 51.2, presence_rate: 29.4, is_flex: false },
  { name: 'Hwei',         code: 'HW', primary_role: 'MID', roles: ['MID'],        damage: 'AP',    engage: 1, frontline: 0, scaling: 2, win_rate: 50.6, presence_rate: 24.8, is_flex: false },
  { name: 'Galio',        code: 'GA', primary_role: 'MID', roles: ['MID', 'SUP'], damage: 'AP',    engage: 3, frontline: 2, scaling: 2, win_rate: 51.4, presence_rate: 27.9, is_flex: true  },
  { name: 'Akali',        code: 'AK', primary_role: 'MID', roles: ['MID', 'TOP'], damage: 'AP',    engage: 1, frontline: 0, scaling: 2, win_rate: 50.5, presence_rate: 22.1, is_flex: true  },
  { name: 'Smolder',      code: 'SM', primary_role: 'MID', roles: ['MID', 'BOT'], damage: 'AD',    engage: 0, frontline: 0, scaling: 3, win_rate: 50.8, presence_rate: 26.7, is_flex: true  },
  { name: 'Ryze',         code: 'RY', primary_role: 'MID', roles: ['MID'],        damage: 'AP',    engage: 1, frontline: 1, scaling: 3, win_rate: 50.4, presence_rate: 21.0, is_flex: false },

  // BOT
  { name: 'Varus',        code: 'VA', primary_role: 'BOT', roles: ['BOT'],        damage: 'MIXED', engage: 2, frontline: 0, scaling: 2, win_rate: 52.1, presence_rate: 51.2, is_flex: false },
  { name: 'Kalista',      code: 'KL', primary_role: 'BOT', roles: ['BOT'],        damage: 'AD',    engage: 2, frontline: 0, scaling: 1, win_rate: 52.2, presence_rate: 50.4, is_flex: false },
  { name: 'Ezreal',       code: 'EZ', primary_role: 'BOT', roles: ['BOT'],        damage: 'AD',    engage: 0, frontline: 0, scaling: 2, win_rate: 51.4, presence_rate: 43.0, is_flex: false },
  { name: "Kai'Sa",       code: 'KA', primary_role: 'BOT', roles: ['BOT'],        damage: 'MIXED', engage: 1, frontline: 0, scaling: 3, win_rate: 51.8, presence_rate: 44.5, is_flex: false },
  { name: 'Miss Fortune', code: 'MF', primary_role: 'BOT', roles: ['BOT'],        damage: 'AD',    engage: 1, frontline: 0, scaling: 2, win_rate: 51.3, presence_rate: 36.8, is_flex: false },
  { name: 'Ashe',         code: 'AS', primary_role: 'BOT', roles: ['BOT'],        damage: 'AD',    engage: 3, frontline: 0, scaling: 2, win_rate: 51.5, presence_rate: 39.2, is_flex: false },
  { name: 'Xayah',        code: 'XY', primary_role: 'BOT', roles: ['BOT'],        damage: 'AD',    engage: 0, frontline: 0, scaling: 3, win_rate: 50.9, presence_rate: 29.0, is_flex: false },
  { name: 'Jhin',         code: 'JH', primary_role: 'BOT', roles: ['BOT'],        damage: 'AD',    engage: 1, frontline: 0, scaling: 2, win_rate: 51.0, presence_rate: 31.2, is_flex: false },
  { name: 'Caitlyn',      code: 'CT', primary_role: 'BOT', roles: ['BOT'],        damage: 'AD',    engage: 0, frontline: 0, scaling: 2, win_rate: 50.7, presence_rate: 26.0, is_flex: false },
  { name: 'Lucian',       code: 'LU', primary_role: 'BOT', roles: ['BOT'],        damage: 'AD',    engage: 0, frontline: 0, scaling: 1, win_rate: 50.6, presence_rate: 25.4, is_flex: false },
  { name: 'Ziggs',        code: 'ZG', primary_role: 'BOT', roles: ['BOT', 'MID'], damage: 'AP',    engage: 0, frontline: 0, scaling: 2, win_rate: 51.2, presence_rate: 34.0, is_flex: true  },
  { name: 'Jinx',         code: 'JN', primary_role: 'BOT', roles: ['BOT'],        damage: 'AD',    engage: 0, frontline: 0, scaling: 3, win_rate: 51.1, presence_rate: 27.3, is_flex: false },
  { name: 'Zeri',         code: 'ZR', primary_role: 'BOT', roles: ['BOT'],        damage: 'AD',    engage: 0, frontline: 0, scaling: 3, win_rate: 50.8, presence_rate: 24.5, is_flex: false },
  { name: 'Sivir',        code: 'SV', primary_role: 'BOT', roles: ['BOT'],        damage: 'AD',    engage: 1, frontline: 0, scaling: 3, win_rate: 50.3, presence_rate: 19.8, is_flex: false },

  // SUP
  { name: 'Rell',         code: 'RL', primary_role: 'SUP', roles: ['SUP'],        damage: 'UTILITY', engage: 3, frontline: 3, scaling: 2, win_rate: 52.3, presence_rate: 49.6, is_flex: false },
  { name: 'Rakan',        code: 'RK', primary_role: 'SUP', roles: ['SUP'],        damage: 'UTILITY', engage: 3, frontline: 2, scaling: 2, win_rate: 51.9, presence_rate: 44.1, is_flex: false },
  { name: 'Nautilus',     code: 'NA', primary_role: 'SUP', roles: ['SUP'],        damage: 'UTILITY', engage: 3, frontline: 3, scaling: 1, win_rate: 51.6, presence_rate: 41.5, is_flex: false },
  { name: 'Alistar',      code: 'AL', primary_role: 'SUP', roles: ['SUP'],        damage: 'UTILITY', engage: 3, frontline: 3, scaling: 2, win_rate: 51.5, presence_rate: 38.0, is_flex: false },
  { name: 'Leona',        code: 'LE', primary_role: 'SUP', roles: ['SUP'],        damage: 'UTILITY', engage: 3, frontline: 3, scaling: 1, win_rate: 51.2, presence_rate: 35.4, is_flex: false },
  { name: 'Renata Glasc', code: 'RG', primary_role: 'SUP', roles: ['SUP'],        damage: 'UTILITY', engage: 1, frontline: 0, scaling: 3, win_rate: 51.7, presence_rate: 33.2, is_flex: false },
  { name: 'Braum',        code: 'BR', primary_role: 'SUP', roles: ['SUP'],        damage: 'UTILITY', engage: 2, frontline: 3, scaling: 2, win_rate: 51.4, presence_rate: 34.0, is_flex: false },
  { name: 'Neeko',        code: 'NE', primary_role: 'SUP', roles: ['SUP', 'MID'], damage: 'AP',      engage: 3, frontline: 0, scaling: 2, win_rate: 51.8, presence_rate: 36.1, is_flex: true  },
  { name: 'Nami',         code: 'NM', primary_role: 'SUP', roles: ['SUP'],        damage: 'UTILITY', engage: 2, frontline: 0, scaling: 2, win_rate: 51.0, presence_rate: 25.0, is_flex: false },
  { name: 'Lulu',         code: 'LL', primary_role: 'SUP', roles: ['SUP'],        damage: 'UTILITY', engage: 0, frontline: 0, scaling: 3, win_rate: 50.9, presence_rate: 24.4, is_flex: false },
  { name: 'Bard',         code: 'BD', primary_role: 'SUP', roles: ['SUP'],        damage: 'UTILITY', engage: 2, frontline: 1, scaling: 2, win_rate: 51.1, presence_rate: 21.5, is_flex: false },
  { name: 'Tahm Kench',   code: 'TK', primary_role: 'SUP', roles: ['SUP'],        damage: 'UTILITY', engage: 1, frontline: 3, scaling: 2, win_rate: 50.8, presence_rate: 20.1, is_flex: false },
  { name: 'Karma',        code: 'KM', primary_role: 'SUP', roles: ['SUP', 'MID'], damage: 'AP',      engage: 0, frontline: 0, scaling: 1, win_rate: 50.7, presence_rate: 23.8, is_flex: true  },
  { name: 'Elise',        code: 'EL', primary_role: 'SUP', roles: ['SUP', 'JGL'], damage: 'AP',      engage: 2, frontline: 0, scaling: 1, win_rate: 51.3, presence_rate: 26.2, is_flex: true  },
];

const dynamicChampionMap = new Map(CHAMPION_CATALOG.map((c) => [c.name, c]));

export function registerChampionsFromBackend(championsList = []) {
  if (!Array.isArray(championsList)) return;
  championsList.forEach((ch) => {
    if (!ch || !ch.name) return;
    const existing = dynamicChampionMap.get(ch.name) || {};
    const cleanCode = ch.code || existing.code || String(ch.name).replace(/[^A-Za-z]/g, '').toUpperCase().slice(0, 2) || 'CH';
    dynamicChampionMap.set(ch.name, {
      ...existing,
      ...ch,
      code: cleanCode,
      primary_role: ch.primary_role || ch.role || existing.primary_role || 'MID',
      role: ch.primary_role || ch.role || existing.primary_role || 'MID',
      roles: Array.isArray(ch.roles) && ch.roles.length > 0 ? ch.roles : (existing.roles || [ch.primary_role || 'MID']),
      is_flex: Boolean(ch.is_flex ?? existing.is_flex),
      damage: ch.damage || ch.damage_type || existing.damage || 'MIXED',
    });
  });
}

export function getChampionMeta(name) {
  if (!name) {
    return { name: '', code: '--', primary_role: 'FLEX', role: 'FLEX', roles: ['MID'], damage: 'MIXED', engage: 1, frontline: 1, scaling: 2, win_rate: 50.0, is_flex: false };
  }
  const hit = dynamicChampionMap.get(name);
  if (hit) {
    return {
      ...hit,
      role: hit.primary_role || hit.role || 'MID',
      flex: Boolean(hit.is_flex ?? hit.flex),
      dmg: hit.damage || hit.damage_type || 'MIXED',
      baseWr: Number(hit.win_rate <= 1.001 && hit.win_rate > 0 ? hit.win_rate * 100 : (hit.win_rate ?? 50)),
    };
  }
  const clean = String(name).replace(/[^A-Za-z]/g, '').toUpperCase();
  return {
    name,
    code: clean.slice(0, 2) || 'CH',
    primary_role: 'FLEX',
    role: 'FLEX',
    roles: ['MID'],
    damage: 'MIXED',
    dmg: 'MIXED',
    engage: 1,
    frontline: 1,
    scaling: 2,
    win_rate: 50.0,
    baseWr: 50.0,
    is_flex: false,
    flex: false,
  };
}

// Synthetic Demo Teams (ZERO GRID IDs, ZERO raw GRID series data — safe for static GitHub Pages)
const DEMO_TEAMS = {
  'demo-c9': {
    id: 'demo-c9',
    name: 'Cloud9 Kia (Demo)',
    short_code: 'C9',
    region: 'LCS / LTA North',
    series_played: 18,
    series_won: 12,
    games_played: 46,
    games_won: 29,
    blue_games: 24,
    blue_wins: 17,
    red_games: 22,
    red_wins: 12,
    elo: 1585,
    avg_game_duration_sec: 1875,
    early_14m: {
      first_blood_rate: 56.5,
      first_tower_rate: 60.9,
      avg_voidgrubs: 3.8,
      voidgrub_first_rate: 65.2,
      avg_early_drakes_14m: 1.4,
      avg_total_drakes: 2.6,
      herald_rate: 63.0,
      avg_barons: 0.9,
      avg_towers: 7.4,
      avg_plates_top: 1.9,
      avg_plates_mid: 1.3,
      avg_plates_bot: 1.6,
      avg_kills_14m: 4.8,
      avg_deaths_14m: 3.6,
      objective_identity: 'TOP-RIVER VOIDGRUB & HERALD TEMPO',
      kill_heatmap_14m: [
        { gx: 0, gy: 5, kills: 19, deaths: 11, intensity: 0.62, zone: 'TOP_LANE' },
        { gx: 2, gy: 4, kills: 31, deaths: 15, intensity: 0.95, zone: 'TOP_RIVER_GRUBS' },
        { gx: 2, gy: 2, kills: 24, deaths: 17, intensity: 0.74, zone: 'MID_LANE' },
        { gx: 4, gy: 1, kills: 21, deaths: 16, intensity: 0.65, zone: 'BOT_RIVER_DRAKE' },
        { gx: 5, gy: 0, kills: 18, deaths: 14, intensity: 0.54, zone: 'BOT_LANE' },
        { gx: 1, gy: 3, kills: 12, deaths: 9,  intensity: 0.38, zone: 'BLUE_JUNGLE' },
      ],
      zone_pressure_14m: { TOP_LANE: 19, MID_LANE: 24, BOT_LANE: 18, TOP_RIVER_GRUBS: 31, BOT_RIVER_DRAKE: 21, BLUE_JUNGLE: 12, RED_JUNGLE: 10 },
    },
    roster: [
      { role: 'TOP', player: 'Top Starter',     games: 46, win_rate: 63.0, pool: ["K'Sante", 'Ambessa', 'Rumble', 'Jax', 'Gnar', 'Renekton'] },
      { role: 'JGL', player: 'Jungle Starter',  games: 46, win_rate: 63.0, pool: ['Sejuani', 'Vi', 'Xin Zhao', 'Wukong', 'Nocturne', 'Skarner'] },
      { role: 'MID', player: 'Mid Starter',     games: 46, win_rate: 63.0, pool: ['Azir', 'Orianna', 'Aurora', 'Taliyah', 'Yone', 'Ahri'] },
      { role: 'BOT', player: 'Bot Starter',     games: 46, win_rate: 63.0, pool: ['Varus', 'Ezreal', 'Kalista', "Kai'Sa", 'Ashe', 'Miss Fortune'] },
      { role: 'SUP', player: 'Support Starter', games: 46, win_rate: 63.0, pool: ['Rell', 'Nautilus', 'Rakan', 'Alistar', 'Braum', 'Renata Glasc'] },
    ],
    top_picks: [
      { champion: 'Rumble',   role: 'TOP', games: 11, wins: 8, win_rate: 72.7, presence_rate: 48.0, phase1_count: 8 },
      { champion: 'Sejuani',  role: 'JGL', games: 10, wins: 7, win_rate: 70.0, presence_rate: 43.5, phase1_count: 7 },
      { champion: 'Azir',     role: 'MID', games: 10, wins: 6, win_rate: 60.0, presence_rate: 41.3, phase1_count: 7 },
      { champion: 'Varus',    role: 'BOT', games: 9,  wins: 6, win_rate: 66.7, presence_rate: 39.1, phase1_count: 6 },
      { champion: 'Rell',     role: 'SUP', games: 9,  wins: 6, win_rate: 66.7, presence_rate: 37.0, phase1_count: 5 },
      { champion: "K'Sante",  role: 'TOP', games: 8,  wins: 5, win_rate: 62.5, presence_rate: 34.8, phase1_count: 5 },
    ],
    bans_against: [
      { champion: 'Skarner', role: 'JGL', games: 14, ban_rate: 30.4, win_rate: 75.0 },
      { champion: 'Aurora',  role: 'MID', games: 12, ban_rate: 26.1, win_rate: 66.7 },
      { champion: 'Kalista', role: 'BOT', games: 11, ban_rate: 23.9, win_rate: 71.4 },
      { champion: 'Rumble',  role: 'TOP', games: 10, ban_rate: 21.7, win_rate: 72.7 },
      { champion: 'Vi',      role: 'JGL', games: 8,  ban_rate: 17.4, win_rate: 62.5 },
    ],
    bans_by: [
      { champion: "K'Sante", role: 'TOP', games: 11, ban_rate: 23.9, win_rate: 58.0 },
      { champion: 'Maokai',  role: 'JGL', games: 10, ban_rate: 21.7, win_rate: 60.0 },
      { champion: 'Corki',   role: 'MID', games: 9,  ban_rate: 19.6, win_rate: 55.6 },
      { champion: 'Poppy',   role: 'JGL', games: 8,  ban_rate: 17.4, win_rate: 62.5 },
      { champion: 'Neeko',   role: 'SUP', games: 7,  ban_rate: 15.2, win_rate: 57.1 },
    ],
    fearless_shift: {
      g12_games: 30, g12_win_rate: 66.7, g12_unique_champs: 24,
      g35_games: 16, g35_win_rate: 56.3, g35_unique_champs: 34,
      win_rate_delta_pct: -10.4,
      pool_expansion_ratio: 1.42,
      fatigue_classification: 'MODERATE DEEP-SERIES EXPANSION',
      strategic_summary: 'Opens BO5 series around Rumble/Sejuani/Azir teamfight cores, pivoting in Games 3-5 toward Wukong/Taliyah skirmish flexes.',
      g12_top_picks: [
        { champion: 'Rumble', games: 8, win_rate: 75.0 },
        { champion: 'Sejuani', games: 7, win_rate: 71.4 },
        { champion: 'Azir', games: 7, win_rate: 57.1 },
        { champion: 'Varus', games: 6, win_rate: 66.7 },
      ],
      g35_top_picks: [
        { champion: 'Wukong', games: 5, win_rate: 60.0 },
        { champion: 'Taliyah', games: 5, win_rate: 60.0 },
        { champion: 'Braum', games: 4, win_rate: 50.0 },
        { champion: 'Jax', games: 4, win_rate: 75.0 },
      ],
      g35_emerging_picks: ['Wukong', 'Taliyah', 'Jax', 'Braum'],
    },
  },
  'demo-tl': {
    id: 'demo-tl',
    name: 'Team Liquid (Demo)',
    short_code: 'TL',
    region: 'LCS / LTA North',
    series_played: 17,
    series_won: 11,
    games_played: 44,
    games_won: 27,
    blue_games: 23,
    blue_wins: 16,
    red_games: 21,
    red_wins: 11,
    elo: 1570,
    avg_game_duration_sec: 1945,
    early_14m: {
      first_blood_rate: 52.3,
      first_tower_rate: 63.6,
      avg_voidgrubs: 3.3,
      voidgrub_first_rate: 54.5,
      avg_early_drakes_14m: 1.7,
      avg_total_drakes: 3.1,
      herald_rate: 54.5,
      avg_barons: 0.85,
      avg_towers: 7.2,
      avg_plates_top: 1.4,
      avg_plates_mid: 1.5,
      avg_plates_bot: 2.2,
      avg_kills_14m: 4.3,
      avg_deaths_14m: 3.7,
      objective_identity: 'BOT-RIVER DRAKE STACKING & FIRST TOWER SIEGE',
      kill_heatmap_14m: [
        { gx: 0, gy: 5, kills: 13, deaths: 12, intensity: 0.41, zone: 'TOP_LANE' },
        { gx: 2, gy: 4, kills: 18, deaths: 14, intensity: 0.56, zone: 'TOP_RIVER_GRUBS' },
        { gx: 2, gy: 2, kills: 22, deaths: 16, intensity: 0.68, zone: 'MID_LANE' },
        { gx: 4, gy: 1, kills: 33, deaths: 14, intensity: 0.98, zone: 'BOT_RIVER_DRAKE' },
        { gx: 5, gy: 0, kills: 27, deaths: 15, intensity: 0.82, zone: 'BOT_LANE' },
        { gx: 3, gy: 1, kills: 16, deaths: 10, intensity: 0.48, zone: 'BLUE_JUNGLE' },
      ],
      zone_pressure_14m: { TOP_LANE: 13, MID_LANE: 22, BOT_LANE: 27, TOP_RIVER_GRUBS: 18, BOT_RIVER_DRAKE: 33, BLUE_JUNGLE: 16, RED_JUNGLE: 12 },
    },
    roster: [
      { role: 'TOP', player: 'Top Laner',     games: 44, win_rate: 61.4, pool: ["K'Sante", 'Ornn', 'Renekton', 'Gnar', 'Sion'] },
      { role: 'JGL', player: 'Jungler',       games: 44, win_rate: 61.4, pool: ['Sejuani', 'Maokai', 'Skarner', 'Vi', 'Poppy'] },
      { role: 'MID', player: 'Mid Laner',     games: 44, win_rate: 61.4, pool: ['Ziggs', 'Taliyah', 'Corki', 'Orianna', 'Neeko'] },
      { role: 'BOT', player: 'Bot Carry',     games: 44, win_rate: 61.4, pool: ['Varus', 'Kalista', 'Ezreal', "Kai'Sa", 'Ashe', 'Miss Fortune'] },
      { role: 'SUP', player: 'Support',       games: 44, win_rate: 61.4, pool: ['Rell', 'Rakan', 'Alistar', 'Nautilus', 'Renata Glasc'] },
    ],
    top_picks: [
      { champion: 'Sejuani', role: 'JGL', games: 11, wins: 8, win_rate: 72.7, presence_rate: 50.0, phase1_count: 8 },
      { champion: "K'Sante", role: 'TOP', games: 10, wins: 7, win_rate: 70.0, presence_rate: 47.7, phase1_count: 7 },
      { champion: 'Ziggs',   role: 'BOT', games: 9,  wins: 7, win_rate: 77.8, presence_rate: 43.2, phase1_count: 6 },
      { champion: 'Varus',   role: 'BOT', games: 9,  wins: 6, win_rate: 66.7, presence_rate: 40.9, phase1_count: 6 },
      { champion: 'Rell',    role: 'SUP', games: 8,  wins: 5, win_rate: 62.5, presence_rate: 36.4, phase1_count: 5 },
      { champion: 'Maokai',  role: 'JGL', games: 8,  wins: 5, win_rate: 62.5, presence_rate: 34.1, phase1_count: 5 },
    ],
    bans_against: [
      { champion: 'Ziggs',   role: 'BOT', games: 16, ban_rate: 36.4, win_rate: 77.8 },
      { champion: 'Kalista', role: 'BOT', games: 13, ban_rate: 29.5, win_rate: 69.2 },
      { champion: 'Skarner', role: 'JGL', games: 12, ban_rate: 27.3, win_rate: 70.0 },
      { champion: 'Taliyah', role: 'MID', games: 10, ban_rate: 22.7, win_rate: 66.7 },
      { champion: 'Rumble',  role: 'TOP', games: 9,  ban_rate: 20.5, win_rate: 62.5 },
    ],
    bans_by: [
      { champion: 'Aurora',  role: 'MID', games: 12, ban_rate: 27.3, win_rate: 58.3 },
      { champion: 'Ambessa', role: 'TOP', games: 10, ban_rate: 22.7, win_rate: 60.0 },
      { champion: 'Vi',      role: 'JGL', games: 9,  ban_rate: 20.5, win_rate: 55.6 },
      { champion: 'Azir',    role: 'MID', games: 8,  ban_rate: 18.2, win_rate: 62.5 },
      { champion: 'Yone',    role: 'MID', games: 7,  ban_rate: 15.9, win_rate: 57.1 },
    ],
    fearless_shift: {
      g12_games: 28, g12_win_rate: 67.9, g12_unique_champs: 21,
      g35_games: 16, g35_win_rate: 50.0, g35_unique_champs: 32,
      win_rate_delta_pct: -17.9,
      pool_expansion_ratio: 1.52,
      fatigue_classification: 'HIGH FEARLESS FATIGUE (-17.9% G3-5)',
      strategic_summary: 'Dominant on G1-2 Sejuani/K\'Sante/Ziggs front-to-back drafts; winrate drops sharply once tank junglers and siege mages lock out in G3+.',
      g12_top_picks: [
        { champion: 'Sejuani', games: 8, win_rate: 75.0 },
        { champion: "K'Sante", games: 7, win_rate: 71.4 },
        { champion: 'Varus',   games: 6, win_rate: 66.7 },
        { champion: 'Ziggs',   games: 6, win_rate: 83.3 },
      ],
      g35_top_picks: [
        { champion: 'Ornn',         games: 5, win_rate: 40.0 },
        { champion: 'Poppy',        games: 5, win_rate: 60.0 },
        { champion: 'Renata Glasc', games: 4, win_rate: 50.0 },
        { champion: 'Ashe',         games: 4, win_rate: 50.0 },
      ],
      g35_emerging_picks: ['Ornn', 'Poppy', 'Renata Glasc', 'Ashe'],
    },
  },
  'demo-fly': {
    id: 'demo-fly',
    name: 'FlyQuest (Demo)',
    short_code: 'FLY',
    region: 'LCS / LTA North',
    series_played: 19,
    series_won: 13,
    games_played: 48,
    games_won: 31,
    blue_games: 25,
    blue_wins: 18,
    red_games: 23,
    red_wins: 13,
    elo: 1592,
    avg_game_duration_sec: 1905,
    early_14m: {
      first_blood_rate: 56.3,
      first_tower_rate: 58.3,
      avg_voidgrubs: 4.1,
      voidgrub_first_rate: 68.8,
      avg_early_drakes_14m: 1.4,
      avg_total_drakes: 2.7,
      herald_rate: 64.6,
      avg_barons: 0.94,
      avg_towers: 7.5,
      avg_plates_top: 2.1,
      avg_plates_mid: 1.4,
      avg_plates_bot: 1.5,
      avg_kills_14m: 4.9,
      avg_deaths_14m: 3.5,
      objective_identity: 'CREATIVE JUNGLE PATHING & VOIDGRUB DOMINATION',
      kill_heatmap_14m: [
        { gx: 0, gy: 5, kills: 25, deaths: 12, intensity: 0.76, zone: 'TOP_LANE' },
        { gx: 2, gy: 4, kills: 34, deaths: 14, intensity: 1.00, zone: 'TOP_RIVER_GRUBS' },
        { gx: 2, gy: 2, kills: 23, deaths: 15, intensity: 0.68, zone: 'MID_LANE' },
        { gx: 4, gy: 1, kills: 19, deaths: 14, intensity: 0.56, zone: 'BOT_RIVER_DRAKE' },
        { gx: 5, gy: 0, kills: 17, deaths: 13, intensity: 0.50, zone: 'BOT_LANE' },
        { gx: 4, gy: 4, kills: 18, deaths: 10, intensity: 0.53, zone: 'RED_JUNGLE' },
      ],
      zone_pressure_14m: { TOP_LANE: 25, MID_LANE: 23, BOT_LANE: 17, TOP_RIVER_GRUBS: 34, BOT_RIVER_DRAKE: 19, BLUE_JUNGLE: 14, RED_JUNGLE: 18 },
    },
    roster: [
      { role: 'TOP', player: 'Top Laner', games: 48, win_rate: 64.6, pool: ['Rumble', 'Renekton', 'Gragas', 'Gnar', 'Sion', 'Ambessa'] },
      { role: 'JGL', player: 'Jungler',   games: 48, win_rate: 64.6, pool: ['Ivern', 'Zyra', 'Skarner', 'Viego', 'Sejuani', 'Nidalee'] },
      { role: 'MID', player: 'Mid Laner', games: 48, win_rate: 64.6, pool: ['Orianna', 'Azir', 'Hwei', 'Viktor', 'Aurora', 'Taliyah'] },
      { role: 'BOT', player: 'Bot Carry', games: 48, win_rate: 64.6, pool: ["Kai'Sa", 'Ezreal', 'Varus', 'Xayah', 'Kalista', 'Jhin'] },
      { role: 'SUP', player: 'Support',   games: 48, win_rate: 64.6, pool: ['Rell', 'Rakan', 'Nautilus', 'Bard', 'Leona', 'Alistar'] },
    ],
    top_picks: [
      { champion: 'Orianna',  role: 'MID', games: 11, wins: 8, win_rate: 72.7, presence_rate: 47.9, phase1_count: 8 },
      { champion: "Kai'Sa",   role: 'BOT', games: 10, wins: 7, win_rate: 70.0, presence_rate: 45.8, phase1_count: 6 },
      { champion: 'Skarner',  role: 'JGL', games: 9,  wins: 6, win_rate: 66.7, presence_rate: 43.8, phase1_count: 7 },
      { champion: 'Renekton', role: 'TOP', games: 9,  wins: 6, win_rate: 66.7, presence_rate: 39.6, phase1_count: 5 },
      { champion: 'Ivern',    role: 'JGL', games: 8,  wins: 6, win_rate: 75.0, presence_rate: 35.4, phase1_count: 4 },
      { champion: 'Rell',     role: 'SUP', games: 8,  wins: 5, win_rate: 62.5, presence_rate: 35.4, phase1_count: 5 },
    ],
    bans_against: [
      { champion: 'Ivern',   role: 'JGL', games: 15, ban_rate: 31.3, win_rate: 75.0 },
      { champion: 'Zyra',    role: 'JGL', games: 12, ban_rate: 25.0, win_rate: 71.4 },
      { champion: 'Orianna', role: 'MID', games: 11, ban_rate: 22.9, win_rate: 72.7 },
      { champion: 'Aurora',  role: 'MID', games: 10, ban_rate: 20.8, win_rate: 66.7 },
      { champion: 'Rumble',  role: 'TOP', games: 9,  ban_rate: 18.8, win_rate: 66.7 },
    ],
    bans_by: [
      { champion: 'Kalista', role: 'BOT', games: 13, ban_rate: 27.1, win_rate: 61.5 },
      { champion: 'Azir',    role: 'MID', games: 11, ban_rate: 22.9, win_rate: 63.6 },
      { champion: 'Sejuani', role: 'JGL', games: 10, ban_rate: 20.8, win_rate: 60.0 },
      { champion: "K'Sante", role: 'TOP', games: 9,  ban_rate: 18.8, win_rate: 66.7 },
      { champion: 'Vi',      role: 'JGL', games: 8,  ban_rate: 16.7, win_rate: 62.5 },
    ],
    fearless_shift: {
      g12_games: 30, g12_win_rate: 66.7, g12_unique_champs: 26,
      g35_games: 18, g35_win_rate: 61.1, g35_unique_champs: 39,
      win_rate_delta_pct: -5.6,
      pool_expansion_ratio: 1.50,
      fatigue_classification: 'RESILIENT FEARLESS ADAPTER',
      strategic_summary: 'Maintains high deep-series resilience by unlocking off-meta Jungle/Support pocket picks (Nidalee, Bard, Gragas) in Games 3-5.',
      g12_top_picks: [
        { champion: 'Orianna',  games: 8, win_rate: 75.0 },
        { champion: 'Skarner',  games: 7, win_rate: 71.4 },
        { champion: "Kai'Sa",   games: 7, win_rate: 71.4 },
        { champion: 'Renekton', games: 6, win_rate: 66.7 },
      ],
      g35_top_picks: [
        { champion: 'Nidalee', games: 5, win_rate: 60.0 },
        { champion: 'Bard',    games: 4, win_rate: 75.0 },
        { champion: 'Gragas',  games: 4, win_rate: 50.0 },
        { champion: 'Hwei',    games: 4, win_rate: 50.0 },
      ],
      g35_emerging_picks: ['Nidalee', 'Bard', 'Gragas', 'Hwei'],
    },
  },
  'demo-geng': {
    id: 'demo-geng',
    name: 'Gen.G Esports (Demo)',
    short_code: 'GEN',
    region: 'LCK',
    series_played: 21,
    series_won: 17,
    games_played: 54,
    games_won: 41,
    blue_games: 28,
    blue_wins: 23,
    red_games: 26,
    red_wins: 18,
    elo: 1645,
    avg_game_duration_sec: 1895,
    early_14m: {
      first_blood_rate: 61.1,
      first_tower_rate: 68.5,
      avg_voidgrubs: 4.3,
      voidgrub_first_rate: 72.2,
      avg_early_drakes_14m: 1.8,
      avg_total_drakes: 3.3,
      herald_rate: 70.4,
      avg_barons: 1.05,
      avg_towers: 8.4,
      avg_plates_top: 1.9,
      avg_plates_mid: 2.0,
      avg_plates_bot: 1.9,
      avg_kills_14m: 5.1,
      avg_deaths_14m: 3.0,
      objective_identity: 'MID-LANE PRIO INTO DUAL RIVER CONTROL',
      kill_heatmap_14m: [
        { gx: 0, gy: 5, kills: 21, deaths: 10, intensity: 0.62, zone: 'TOP_LANE' },
        { gx: 2, gy: 4, kills: 32, deaths: 11, intensity: 0.94, zone: 'TOP_RIVER_GRUBS' },
        { gx: 2, gy: 2, kills: 34, deaths: 12, intensity: 1.00, zone: 'MID_LANE' },
        { gx: 4, gy: 1, kills: 29, deaths: 11, intensity: 0.85, zone: 'BOT_RIVER_DRAKE' },
        { gx: 5, gy: 0, kills: 24, deaths: 11, intensity: 0.70, zone: 'BOT_LANE' },
      ],
      zone_pressure_14m: { TOP_LANE: 21, MID_LANE: 34, BOT_LANE: 24, TOP_RIVER_GRUBS: 32, BOT_RIVER_DRAKE: 29, BLUE_JUNGLE: 15, RED_JUNGLE: 15 },
    },
    roster: [
      { role: 'TOP', player: 'Top Laner', games: 54, win_rate: 75.9, pool: ["K'Sante", 'Rumble', 'Jax', 'Jayce', 'Gnar', 'Ambessa'] },
      { role: 'JGL', player: 'Jungler',   games: 54, win_rate: 75.9, pool: ['Skarner', 'Nidalee', 'Zyra', 'Sejuani', 'Vi', 'Maokai'] },
      { role: 'MID', player: 'Mid Laner', games: 54, win_rate: 75.9, pool: ['Azir', 'Corki', 'Yone', 'Aurora', 'Smolder', 'Taliyah'] },
      { role: 'BOT', player: 'Bot Carry', games: 54, win_rate: 75.9, pool: ['Varus', "Kai'Sa", 'Ezreal', 'Xayah', 'Ashe', 'Zeri'] },
      { role: 'SUP', player: 'Support',   games: 54, win_rate: 75.9, pool: ['Rell', 'Rakan', 'Alistar', 'Nautilus', 'Braum', 'Poppy'] },
    ],
    top_picks: [
      { champion: "K'Sante", role: 'TOP', games: 13, wins: 10, win_rate: 76.9, presence_rate: 53.7, phase1_count: 9 },
      { champion: 'Azir',    role: 'MID', games: 12, wins: 10, win_rate: 83.3, presence_rate: 51.9, phase1_count: 8 },
      { champion: 'Skarner', role: 'JGL', games: 11, wins: 8,  win_rate: 72.7, presence_rate: 48.1, phase1_count: 8 },
      { champion: 'Varus',   role: 'BOT', games: 10, wins: 7,  win_rate: 70.0, presence_rate: 44.4, phase1_count: 7 },
      { champion: 'Corki',   role: 'MID', games: 9,  wins: 7,  win_rate: 77.8, presence_rate: 40.7, phase1_count: 6 },
      { champion: 'Rell',    role: 'SUP', games: 9,  wins: 7,  win_rate: 77.8, presence_rate: 38.9, phase1_count: 6 },
    ],
    bans_against: [
      { champion: 'Aurora',  role: 'MID', games: 17, ban_rate: 31.5, win_rate: 80.0 },
      { champion: 'Smolder', role: 'MID', games: 15, ban_rate: 27.8, win_rate: 83.3 },
      { champion: 'Nidalee', role: 'JGL', games: 14, ban_rate: 25.9, win_rate: 75.0 },
      { champion: "K'Sante", role: 'TOP', games: 13, ban_rate: 24.1, win_rate: 76.9 },
      { champion: 'Kalista', role: 'BOT', games: 11, ban_rate: 20.4, win_rate: 72.7 },
    ],
    bans_by: [
      { champion: 'Rumble', role: 'TOP', games: 14, ban_rate: 25.9, win_rate: 71.4 },
      { champion: 'Vi',     role: 'JGL', games: 12, ban_rate: 22.2, win_rate: 75.0 },
      { champion: 'Neeko',  role: 'SUP', games: 11, ban_rate: 20.4, win_rate: 72.7 },
      { champion: 'Maokai', role: 'JGL', games: 9,  ban_rate: 16.7, win_rate: 77.8 },
      { champion: 'Ashe',   role: 'BOT', games: 8,  ban_rate: 14.8, win_rate: 75.0 },
    ],
    fearless_shift: {
      g12_games: 34, g12_win_rate: 79.4, g12_unique_champs: 25,
      g35_games: 20, g35_win_rate: 70.0, g35_unique_champs: 40,
      win_rate_delta_pct: -9.4,
      pool_expansion_ratio: 1.60,
      fatigue_classification: 'DEEP SCALING RESILIENCE',
      strategic_summary: 'Transitions smoothly from Azir/K\'Sante lane control into late-game Smolder/Zeri/Jax carries in Game 3-5 lockouts.',
      g12_top_picks: [
        { champion: "K'Sante", games: 9, win_rate: 77.8 },
        { champion: 'Azir',    games: 8, win_rate: 87.5 },
        { champion: 'Skarner', games: 8, win_rate: 75.0 },
        { champion: 'Varus',   games: 7, win_rate: 71.4 },
      ],
      g35_top_picks: [
        { champion: 'Jax',     games: 5, win_rate: 80.0 },
        { champion: 'Smolder', games: 5, win_rate: 80.0 },
        { champion: 'Zyra',    games: 4, win_rate: 75.0 },
        { champion: 'Zeri',    games: 4, win_rate: 75.0 },
      ],
      g35_emerging_picks: ['Jax', 'Smolder', 'Zyra', 'Zeri'],
    },
  },
};

function sigmoid(x) {
  return 1 / (1 + Math.exp(-x));
}

function getTeamData(teamId) {
  if (DEMO_TEAMS[teamId]) return DEMO_TEAMS[teamId];
  const byName = Object.values(DEMO_TEAMS).find((t) => t.name === teamId || t.short_code === teamId);
  return byName || DEMO_TEAMS['demo-tl'];
}

export function getStaticHealth() {
  return {
    status: 'ok',
    mode: 'demo_fallback',
    is_synthetic_fallback: true,
    license_notice: LICENSE_NOTICE,
    series_count: 0,
    valid_games_count: Object.values(DEMO_TEAMS).reduce((acc, t) => acc + t.games_played, 0),
    teams_count: Object.keys(DEMO_TEAMS).length,
    champions_count: CHAMPION_CATALOG.length,
    cloud9_team_id: 'demo-c9',
    summary: {
      valid_series_count: 0,
      total_valid_games: Object.values(DEMO_TEAMS).reduce((acc, t) => acc + t.games_played, 0),
      teams_count: Object.keys(DEMO_TEAMS).length,
      champions_count: CHAMPION_CATALOG.length,
    },
  };
}

export function getStaticTeams() {
  return {
    mode: 'demo_fallback',
    is_synthetic_fallback: true,
    license_notice: LICENSE_NOTICE,
    default_blue_team_id: 'demo-c9',
    default_red_team_id: 'demo-tl',
    teams: Object.values(DEMO_TEAMS).map((t) => ({
      id: t.id,
      name: t.name,
      short_code: t.short_code,
      region: t.region,
      series_played: t.series_played,
      games_played: t.games_played,
      win_rate: Number(((t.games_won / Math.max(1, t.games_played)) * 100).toFixed(1)),
      blue_win_rate: Number(((t.blue_wins / Math.max(1, t.blue_games)) * 100).toFixed(1)),
      red_win_rate: Number(((t.red_wins / Math.max(1, t.red_games)) * 100).toFixed(1)),
    })),
    champions: CHAMPION_CATALOG,
    featured_scenarios: [getStaticGame3Scenario()],
    draft_sequence: DRAFT_SEQUENCE,
  };
}

export function getStaticGame3Scenario() {
  return {
    id: 'demo-g3-fearless',
    label: 'BO5 Game 3 — 20 Champions Locked (Hard Fearless)',
    description: 'High-pressure Game 3 Hard Fearless state after two full games of standard meta picks are globally removed.',
    format: 'BO5',
    current_game_number: 3,
    blue_team_id: 'demo-c9',
    red_team_id: 'demo-tl',
    prior_games: [
      {
        game_number: 1,
        blue_team_id: 'demo-c9',
        red_team_id: 'demo-tl',
        winner_team_id: 'demo-c9',
        blue_bans: ['Ziggs', 'Skarner', 'Kalista', 'Rakan', 'Ornn'],
        red_bans: ['Aurora', 'Rumble', 'Vi', 'Renata Glasc', 'Ashe'],
        blue_picks: ["K'Sante", 'Sejuani', 'Azir', 'Varus', 'Rell'],
        red_picks: ['Renekton', 'Maokai', 'Taliyah', 'Ezreal', 'Alistar'],
      },
      {
        game_number: 2,
        blue_team_id: 'demo-tl',
        red_team_id: 'demo-c9',
        winner_team_id: 'demo-tl',
        blue_bans: ['Rumble', 'Aurora', 'Skarner', 'Jax', 'Braum'],
        red_bans: ['Ziggs', 'Kalista', 'Corki', 'Poppy', 'Nautilus'],
        blue_picks: ['Gnar', 'Vi', 'Orianna', "Kai'Sa", 'Rakan'],
        red_picks: ['Ambessa', 'Xin Zhao', 'Yone', 'Miss Fortune', 'Leona'],
      },
    ],
    seed_actions: [
      { sequence: 1, side: 'blue', type: 'ban', champion: 'Skarner' },
      { sequence: 2, side: 'red',  type: 'ban', champion: 'Aurora' },
      { sequence: 3, side: 'blue', type: 'ban', champion: 'Ziggs' },
      { sequence: 4, side: 'red',  type: 'ban', champion: 'Rumble' },
      { sequence: 5, side: 'blue', type: 'ban', champion: 'Kalista' },
      { sequence: 6, side: 'red',  type: 'ban', champion: 'Corki' },
      { sequence: 7, side: 'blue', type: 'pick', champion: 'Wukong' },
    ],
  };
}

function analyzeComp(picks) {
  let ap = 0, ad = 0, engage = 0, frontline = 0, scaling = 0, flexCount = 0;
  picks.forEach((name) => {
    const m = getChampionMeta(name);
    if (m.dmg === 'AP') ap += 1;
    else if (m.dmg === 'AD') ad += 1;
    else if (m.dmg === 'MIXED') { ap += 0.5; ad += 0.5; }
    engage += m.engage || 1;
    frontline += m.frontline || 1;
    scaling += m.scaling || 2;
    if (m.flex) flexCount += 1;
  });
  const warnings = [];
  if (picks.length >= 4 && ap < 0.8) warnings.push('LOW AP PROFILE — ARMOR STACK RISK');
  if (picks.length >= 4 && ad < 0.8) warnings.push('LOW AD PROFILE — MR STACK RISK');
  if (picks.length >= 4 && engage < 4) warnings.push('LOW HARD ENGAGE — RELY ON POKE/PICK');
  if (picks.length >= 4 && frontline < 3) warnings.push('FRAGILE FRONTLINE — OBJECTIVE CONTEST RISK');
  return { ap: Number(ap.toFixed(1)), ad: Number(ad.toFixed(1)), engage, frontline, scaling, flex_count: flexCount, warnings };
}

function computePoolExhaustion(teamData, lockMap, currentUsed, sidePicks) {
  const pickedRoles = new Set(sidePicks.map((p) => getChampionMeta(p).role));
  return teamData.roster.map((slot) => {
    const total = slot.pool.length;
    const lockedOut = slot.pool.filter((c) => Boolean(lockMap[c]));
    const remaining = slot.pool.filter((c) => !lockMap[c] && !currentUsed.has(c));
    const alreadyPicked = pickedRoles.has(slot.role);
    const pinchRisk = !alreadyPicked && remaining.length <= 2;
    return {
      role: slot.role,
      player: slot.player,
      total_comfort: total,
      remaining_count: remaining.length,
      remaining_champions: remaining,
      locked_champions: lockedOut,
      exhaustion_pct: Math.round(((total - remaining.length) / Math.max(1, total)) * 100),
      already_picked: alreadyPicked,
      pinch_risk: pinchRisk,
    };
  });
}

function scoreState(blueTeam, redTeam, bluePicks, redPicks, blueExhaust, redExhaust, activeGame) {
  const sideBias = 0.085;
  const eloDiff = (((blueTeam.elo || 1550) - (redTeam.elo || 1550)) / 400) * 0.45;

  const blueComfort = new Set(blueTeam.roster.flatMap((r) => r.pool));
  const redComfort = new Set(redTeam.roster.flatMap((r) => r.pool));

  const mastery = (picks, comfort) => picks.reduce((sum, ch) => {
    const m = getChampionMeta(ch);
    return sum + (m.baseWr - 50) * 0.022 + (comfort.has(ch) ? 0.048 : -0.014);
  }, 0);
  const masteryDiff = mastery(bluePicks, blueComfort) - mastery(redPicks, redComfort);

  const bc = analyzeComp(bluePicks);
  const rc = analyzeComp(redPicks);
  const compVal = (c, n) => {
    if (n === 0) return 0;
    let s = Math.min(c.engage, 10) * 0.008 + Math.min(c.frontline, 9) * 0.008 + c.flex_count * 0.014;
    if (n >= 3 && c.ap >= 1 && c.ad >= 1) s += 0.035;
    if (n >= 4 && c.warnings.length > 0) s -= c.warnings.length * 0.028;
    return s;
  };
  const compDiff = compVal(bc, bluePicks.length) - compVal(rc, redPicks.length);

  const synergyDiff =
    (bc.engage > rc.frontline + 2 ? 0.03 : 0) -
    (rc.engage > bc.frontline + 2 ? 0.03 : 0) +
    (bluePicks.length && redPicks.length ? (bc.scaling - rc.scaling) * 0.006 : 0);

  const bluePinches = blueExhaust.filter((r) => r.pinch_risk).length;
  const redPinches = redExhaust.filter((r) => r.pinch_risk).length;
  const fearlessDiff = activeGame > 1 ? (redPinches - bluePinches) * 0.055 : 0;

  const logit = sideBias + eloDiff + masteryDiff + compDiff + synergyDiff + fearlessDiff;
  const blueProb = Number((Math.max(0.18, Math.min(0.82, sigmoid(logit))) * 100).toFixed(1));
  const redProb = Number((100 - blueProb).toFixed(1));
  const scale = 25;

  return {
    blue_win_prob: blueProb,
    red_win_prob: redProb,
    factors: [
      { key: 'side_bias',        label: 'SIDE BIAS',         blue_delta_pct: Number((sideBias * scale).toFixed(1)),    detail: 'Pro Blue-side first-pick advantage' },
      { key: 'team_elo',         label: 'TEAM BASELINE',     blue_delta_pct: Number((eloDiff * scale).toFixed(1)),     detail: `${blueTeam.short_code} vs ${redTeam.short_code} series form` },
      { key: 'roster_mastery',   label: 'ROSTER MASTERY',    blue_delta_pct: Number((masteryDiff * scale).toFixed(1)), detail: 'Comfort pool alignment on drafted picks' },
      { key: 'synergy_counter',  label: 'SYNERGY / COUNTER', blue_delta_pct: Number((synergyDiff * scale).toFixed(1)), detail: 'Engage vs frontline & scaling curve' },
      { key: 'comp_balance',     label: 'COMP BALANCE',      blue_delta_pct: Number((compDiff * scale).toFixed(1)),    detail: 'AP/AD split, frontline & flex ambiguity' },
      { key: 'fearless_fatigue', label: 'FEARLESS FATIGUE',  blue_delta_pct: Number((fearlessDiff * scale).toFixed(1)),detail: `Game ${activeGame} comfort pool squeeze` },
    ],
    blue_comp: bc,
    red_comp: rc,
  };
}

/**
 * Mirrors POST /api/draft/evaluate exactly
 */
export function evaluateDraftStatic(req) {
  const blueTeam = getTeamData(req.blue_team_id || 'demo-c9');
  const redTeam = getTeamData(req.red_team_id || 'demo-tl');
  const activeGame = Number(req.active_game || 1);
  const games = Array.isArray(req.games) ? req.games : [];

  const globalLockouts = {};
  games.forEach((g) => {
    const gNum = Number(g.game_number || 0);
    if (gNum >= activeGame || gNum < 1) return;
    const picks = [
      ...(g.blue_picks || []),
      ...(g.red_picks || []),
      ...(g.actions || []).filter((a) => a.type === 'pick').map((a) => a.champion),
    ];
    picks.forEach((ch) => {
      if (ch && !globalLockouts[ch]) globalLockouts[ch] = gNum;
    });
  });

  const activeObj = games.find((g) => Number(g.game_number) === activeGame) || { actions: [] };
  const actions = (activeObj.actions || []).slice(0, 20);

  const blueBans = [];
  const redBans = [];
  const bluePicks = [];
  const redPicks = [];
  const currentUsed = new Set();
  const unavailableMap = {};

  Object.entries(globalLockouts).forEach(([ch, gNum]) => {
    unavailableMap[ch] = `LOCKED_G${gNum}`;
  });

  actions.forEach((act, idx) => {
    const seq = DRAFT_SEQUENCE[idx];
    if (!seq || !act || !act.champion) return;
    currentUsed.add(act.champion);
    if (seq.type === 'ban') {
      unavailableMap[act.champion] = 'BANNED';
      if (seq.side === 'blue') blueBans.push(act.champion);
      else redBans.push(act.champion);
    } else {
      unavailableMap[act.champion] = seq.side === 'blue' ? 'PICKED_BLUE' : 'PICKED_RED';
      if (seq.side === 'blue') bluePicks.push(act.champion);
      else redPicks.push(act.champion);
    }
  });

  const blueExhaust = computePoolExhaustion(blueTeam, globalLockouts, currentUsed, bluePicks);
  const redExhaust = computePoolExhaustion(redTeam, globalLockouts, currentUsed, redPicks);
  const nowEval = scoreState(blueTeam, redTeam, bluePicks, redPicks, blueExhaust, redExhaust, activeGame);

  let prevBlue = nowEval.blue_win_prob;
  if (actions.length > 0) {
    const pB = bluePicks.slice();
    const pR = redPicks.slice();
    const lastSeq = DRAFT_SEQUENCE[actions.length - 1];
    if (lastSeq?.type === 'pick') {
      if (lastSeq.side === 'blue') pB.pop();
      else pR.pop();
    }
    const prevUsed = new Set(currentUsed);
    prevUsed.delete(actions[actions.length - 1].champion);
    const pBe = computePoolExhaustion(blueTeam, globalLockouts, prevUsed, pB);
    const pRe = computePoolExhaustion(redTeam, globalLockouts, prevUsed, pR);
    prevBlue = scoreState(blueTeam, redTeam, pB, pR, pBe, pRe, activeGame).blue_win_prob;
  }

  const deltaBlue = Number((nowEval.blue_win_prob - prevBlue).toFixed(1));
  const deltaLabel = deltaBlue > 0.05
    ? `+${deltaBlue.toFixed(1)}% BLUE`
    : deltaBlue < -0.05
      ? `+${Math.abs(deltaBlue).toFixed(1)}% RED`
      : '0.0% NEUTRAL';

  const nextSlot = DRAFT_SEQUENCE[actions.length] || null;
  const legalChamps = CHAMPION_CATALOG.filter((c) => !globalLockouts[c.name] && !currentUsed.has(c.name));

  let topActions = [];
  if (nextSlot) {
    const actingTeam = nextSlot.side === 'blue' ? blueTeam : redTeam;
    const oppTeam = nextSlot.side === 'blue' ? redTeam : blueTeam;
    const actingPicks = nextSlot.side === 'blue' ? bluePicks : redPicks;
    const actingExhaust = nextSlot.side === 'blue' ? blueExhaust : redExhaust;
    const oppExhaust = nextSlot.side === 'blue' ? redExhaust : blueExhaust;
    const filledRoles = new Set(actingPicks.map((p) => getChampionMeta(p).role));

    const scored = legalChamps.map((ch) => {
      let score = 0;
      let reason = '';
      const tags = [];

      if (nextSlot.type === 'ban') {
        const oppTop = oppTeam.top_picks.find((p) => p.champion === ch.name);
        const oppSlot = oppExhaust.find((r) => r.remaining_champions.includes(ch.name) && !r.already_picked);
        score = (ch.win_rate - 49.5) * 0.4;
        if (oppTop) {
          score += oppTop.presence_rate * 0.06 + (oppTop.win_rate - 50) * 0.05;
          tags.push('PRIORITY DENY');
          reason = `${oppTeam.short_code} ${oppTop.presence_rate.toFixed(0)}% presence (${oppTop.win_rate.toFixed(0)}% WR)`;
        }
        if (oppSlot && oppSlot.remaining_count <= 3) {
          score += 2.2;
          tags.push('PINCH TARGET');
          reason = `Squeezes ${oppTeam.short_code} ${oppSlot.role} down to ${oppSlot.remaining_count - 1} comfort picks`;
        }
        if (!reason) {
          if (ch.is_flex) tags.push('FLEX DENY');
          reason = ch.is_flex ? `Removes ${ch.roles.join('/')} flex ambiguity` : `High meta denial (${ch.win_rate.toFixed(1)}% WR)`;
        }
      } else {
        const needRole = !filledRoles.has(ch.primary_role);
        const comfortSlot = actingExhaust.find((r) => r.remaining_champions.includes(ch.name) && !r.already_picked);
        const simBlue = nextSlot.side === 'blue' ? [...bluePicks, ch.name] : bluePicks;
        const simRed = nextSlot.side === 'red' ? [...redPicks, ch.name] : redPicks;
        const simEval = scoreState(blueTeam, redTeam, simBlue, simRed, blueExhaust, redExhaust, activeGame);
        const sideDelta = nextSlot.side === 'blue'
          ? simEval.blue_win_prob - nowEval.blue_win_prob
          : simEval.red_win_prob - nowEval.red_win_prob;

        score = sideDelta * 1.4 + (needRole ? 1.8 : -4.5);
        if (comfortSlot) { score += 1.6; tags.push('COMFORT'); }
        if (ch.is_flex && actingPicks.length < 3) { score += 0.9; tags.push('FLEX'); }

        if (comfortSlot?.pinch_risk) {
          tags.push('ANTI-PINCH');
          reason = `Secures ${actingTeam.short_code} ${ch.primary_role} before Game ${activeGame} lockout pinch`;
        } else if (comfortSlot) {
          reason = `${actingTeam.short_code} ${ch.primary_role} comfort pick; stabilizes comp balance`;
        } else {
          reason = `Fills ${ch.primary_role} (${ch.damage} profile, ${ch.win_rate.toFixed(1)}% base WR)`;
        }
      }

      const expDelta = Number(Math.max(0.4, Math.min(4.6, 0.7 + score * 0.42)).toFixed(1));
      const projBlue = nextSlot.side === 'blue'
        ? Math.min(82, Number((nowEval.blue_win_prob + expDelta).toFixed(1)))
        : Math.max(18, Number((nowEval.blue_win_prob - expDelta).toFixed(1)));

      return {
        champion: ch.name,
        code: ch.code,
        role: ch.primary_role,
        action: nextSlot.type,
        expected_delta_pct: expDelta,
        projected_blue_win_prob: projBlue,
        projected_acting_win_prob: nextSlot.side === 'blue' ? projBlue : Number((100 - projBlue).toFixed(1)),
        tags: tags.slice(0, 2),
        reason,
        _score: score,
      };
    });

    scored.sort((a, b) => b._score - a._score);
    topActions = scored.slice(0, 5).map((item, idx) => ({ rank: idx + 1, ...item }));
  }

  const oppTeam = blueTeam.id === 'demo-c9' ? redTeam : blueTeam;
  const oppExhaust = blueTeam.id === 'demo-c9' ? redExhaust : blueExhaust;
  const topPick = oppTeam.top_picks[0];
  const pinched = oppExhaust.filter((r) => r.pinch_risk);

  const howToWin = [
    {
      id: 'htw-1',
      priority: 'CRITICAL',
      category: 'PHASE 1 BAN',
      title: `REMOVE ${topPick.champion.toUpperCase()} IN PHASE 1`,
      metric_badge: `${topPick.win_rate.toFixed(1)}% WR · ${topPick.presence_rate.toFixed(0)}% PRESENCE`,
      evidence: `${oppTeam.name} converts ${topPick.win_rate.toFixed(1)}% of games when securing ${topPick.champion} (${topPick.games} games).`,
      action: `Prioritize ${topPick.champion} ban or Blue B1 takeaway.`,
    },
    {
      id: 'htw-2',
      priority: pinched.length > 0 ? 'CRITICAL' : 'HIGH',
      category: 'FEARLESS EXPLOIT',
      title: pinched.length > 0
        ? `PINCH ${oppTeam.short_code} ${pinched[0].role} POOL (${pinched[0].remaining_count} LEFT)`
        : `PUSH SERIES TO GAMES 3–5 (${oppTeam.fearless_shift.win_rate_delta_pct}% DROP)`,
      metric_badge: pinched.length > 0 ? `${pinched[0].remaining_count} COMFORT LEFT` : `${oppTeam.fearless_shift.win_rate_delta_pct}% G3–5 SHIFT`,
      evidence: pinched.length > 0
        ? `${oppTeam.short_code} ${pinched[0].role} has only ${pinched[0].remaining_count} proven picks remaining under Game ${activeGame} Hard Fearless lockouts.`
        : `${oppTeam.name} drops from ${oppTeam.fearless_shift.g12_win_rate}% WR (G1–2) to ${oppTeam.fearless_shift.g35_win_rate}% WR (G3–5).`,
      action: 'Spend Phase-2 bans on remaining lane comfort picks.',
    },
    {
      id: 'htw-3',
      priority: 'MEDIUM',
      category: 'EARLY MACRO',
      title: oppTeam.early_14m.avg_voidgrubs >= 3.8 ? 'CONTEST 6-MIN VOIDGRUBS SPAWN' : 'DENY BOT-RIVER DRAKE STACKING',
      metric_badge: `GRUBS ${oppTeam.early_14m.avg_voidgrubs}/G · DRAKES ${oppTeam.early_14m.avg_early_drakes_14m}/G`,
      evidence: `${oppTeam.early_14m.objective_identity} — First Tower rate ${oppTeam.early_14m.first_tower_rate}%.`,
      action: 'Draft winning jungle/lane skirmish for first neutral objective.',
    },
  ];

  return {
    mode: 'demo_fallback',
    active_game: activeGame,
    blue_team: { id: blueTeam.id, name: blueTeam.name, short_code: blueTeam.short_code },
    red_team: { id: redTeam.id, name: redTeam.name, short_code: redTeam.short_code },
    current_step_index: actions.length,
    is_complete: actions.length >= 20,
    next_slot: nextSlot,
    actions,
    blue_bans: blueBans,
    red_bans: redBans,
    blue_picks: bluePicks,
    red_picks: redPicks,
    global_lockouts: globalLockouts,
    global_lockout_count: Object.keys(globalLockouts).length,
    unavailable_map: unavailableMap,
    legal_champions_count: legalChamps.length,
    winrate: {
      blue_win_prob: nowEval.blue_win_prob,
      red_win_prob: nowEval.red_win_prob,
      prev_blue_win_prob: prevBlue,
      delta_blue_pct: deltaBlue,
      delta_label: deltaLabel,
      last_action: actions[actions.length - 1] || null,
      factors: nowEval.factors,
      timeline: [{ step: actions.length, label: nextSlot ? nextSlot.code : 'END', blue_win_prob: nowEval.blue_win_prob }],
    },
    recommendations: {
      acting_side: nextSlot?.side || null,
      acting_team_name: nextSlot ? (nextSlot.side === 'blue' ? blueTeam.name : redTeam.name) : null,
      action_type: nextSlot?.type || null,
      slot_code: nextSlot?.code || null,
      top_actions: topActions,
    },
    pool_exhaustion: { blue: blueExhaust, red: redExhaust },
    flex_analysis: { blue: { flex_count: nowEval.blue_comp.flex_count }, red: { flex_count: nowEval.red_comp.flex_count } },
    comp_audit: { blue: nowEval.blue_comp, red: nowEval.red_comp },
    how_to_win: howToWin,
  };
}

/**
 * Mirrors GET /api/scout?team=<id>&vs=<id>
 */
export function getStaticScouting(teamId, vsTeamId = 'demo-c9') {
  const t = getTeamData(teamId);
  const vs = getTeamData(vsTeamId);
  const winRate = Number(((t.games_won / Math.max(1, t.games_played)) * 100).toFixed(1));
  const blueWr = Number(((t.blue_wins / Math.max(1, t.blue_games)) * 100).toFixed(1));
  const redWr = Number(((t.red_wins / Math.max(1, t.red_games)) * 100).toFixed(1));
  const draftSample = evaluateDraftStatic({ blue_team_id: vs.id, red_team_id: t.id, active_game: 3, games: [] });

  return {
    mode: 'demo_fallback',
    license_notice: LICENSE_NOTICE,
    team: {
      id: t.id,
      name: t.name,
      short_code: t.short_code,
      region: t.region,
      series_played: t.series_played,
      series_won: t.series_won,
      games_played: t.games_played,
      games_won: t.games_won,
      win_rate: winRate,
      blue_games: t.blue_games,
      blue_wins: t.blue_wins,
      blue_win_rate: blueWr,
      red_games: t.red_games,
      red_wins: t.red_wins,
      red_win_rate: redWr,
      side_delta_pct: Number((blueWr - redWr).toFixed(1)),
      avg_game_duration_sec: t.avg_game_duration_sec,
    },
    vs_team: { id: vs.id, name: vs.name, short_code: vs.short_code },
    head_to_head: null,
    repeat_tendencies: {
      top_picks: t.top_picks,
      first_pick_b1: [...t.top_picks].sort((a, b) => (b.phase1_count || 0) - (a.phase1_count || 0)),
      top_bans_against_team: t.bans_against,
      top_bans_by_team: t.bans_by,
      summary_bullets: [
        `${t.name} opens with ${t.top_picks[0].champion} (${t.top_picks[0].presence_rate}% presence, ${t.top_picks[0].win_rate}% WR).`,
      ],
    },
    fearless_shift: t.fearless_shift,
    early_14m: t.early_14m,
    roster_pools: t.roster.map((r) => ({
      role: r.role,
      player: r.player,
      games: r.games,
      win_rate: r.win_rate,
      unique_champs: r.pool.length,
      depth_tier: r.pool.length >= 6 ? 'DEEP' : 'TARGETABLE',
      pool: r.pool.map((ch) => ({ champion: ch, games: 4, win_rate: 60.0 })),
    })),
    how_to_win: draftSample.how_to_win,
    recent_series: [],
  };
}

export function buildStaticBriefMarkdown(scoutData, evalData) {
  const t = scoutData?.team || {};
  const e14 = scoutData?.early_14m || {};
  const fs = scoutData?.fearless_shift || {};
  const locks = Object.entries(evalData?.global_lockouts || {});
  const blueName = evalData?.blue_team?.name || scoutData?.vs_team?.name || 'Blue Side';
  const redName = evalData?.red_team?.name || t.name || 'Red Side';

  const lines = [
    `# FEARLESSGRID — PRE-MATCH TACTICAL BRIEF`,
    ``,
    `- **Matchup**: ${blueName} (Blue) vs ${redName} (Red)`,
    `- **Telemetry Mode**: ${scoutData?.mode || 'demo_fallback'}`,
    `- **Active BO5 State**: Game ${evalData?.active_game || 1} (${locks.length} Prior Champions Globally Locked)`,
    `- **Live Win Probability**: Blue ${evalData?.winrate?.blue_win_prob ?? 50}% | Red ${evalData?.winrate?.red_win_prob ?? 50}%`,
    ``,
    `## 01. Opponent Macro Profile (${t.name || redName})`,
    `- **Record**: ${t.games_won ?? 0}W - ${(t.games_played ?? 0) - (t.games_won ?? 0)}L (${t.win_rate ?? 0}% WR across ${t.games_played ?? 0} games)`,
    `- **Side Split**: Blue ${t.blue_win_rate ?? 0}% (${t.blue_wins ?? 0}/${t.blue_games ?? 0}) | Red ${t.red_win_rate ?? 0}% (${t.red_wins ?? 0}/${t.red_games ?? 0})`,
    `- **First-14m Objectives**: Voidgrubs ${e14.avg_voidgrubs ?? 'N/A'}/G | Early Drakes ${e14.avg_early_drakes_14m ?? 'N/A'}/G | Herald ${e14.herald_rate ?? 'N/A'}% | First Tower ${e14.first_tower_rate ?? 'N/A'}%`,
    ``,
    `## 02. Data-Backed "How to Win" Imperatives`,
    ...(scoutData?.how_to_win || []).map((item, i) => `${i + 1}. **${item.title}** [${item.metric_badge || item.priority}] — ${item.evidence} ${item.action || ''}`),
    ``,
    `## 03. Fearless Draft Shift (Games 1–2 vs Games 3–5)`,
    `- **Games 1–2**: ${fs.g12_win_rate ?? 'N/A'}% WR (${fs.g12_games ?? 0} games, ${fs.g12_unique_champs ?? 0} unique champions)`,
    `- **Games 3–5**: ${fs.g35_win_rate ?? 'N/A'}% WR (${fs.g35_games ?? 0} games, ${fs.g35_unique_champs ?? 0} unique champions)`,
    `- **Strategic Assessment**: ${fs.strategic_summary || fs.fatigue_classification || 'N/A'}`,
    ``,
    `## 04. Top Repeat Priority Picks`,
    `| Champion | Games | Presence | Winrate |`,
    `|---|---:|---:|---:|`,
    ...(scoutData?.repeat_tendencies?.top_picks || []).slice(0, 6).map(
      (p) => `| ${p.champion} | ${p.games ?? p.count ?? 0} | ${Number(p.presence_rate ?? p.presence ?? 0).toFixed(1)}% | ${Number(p.win_rate ?? p.winrate ?? 0).toFixed(1)}% |`
    ),
    ``,
  ];

  if (locks.length > 0) {
    lines.push(`## 05. Active Hard Fearless Lockout Ledger (${locks.length} Champions)`);
    lines.push(locks.map(([ch, g]) => `- ${ch} (Locked G${g})`).join('\n'));
    lines.push('');
  }

  lines.push(`---`);
  lines.push(`*${LICENSE_NOTICE}*`);
  return lines.join('\n');
}

/**
 * Client-side parser for plain .json / .jsonl GRID-style files (static fallback)
 */
export function parseGridTextClientSide(filename, text) {
  const trimmed = text.trim();
  const events = [];

  if (trimmed.startsWith('{') && !trimmed.includes('\n{')) {
    const obj = JSON.parse(trimmed);
    const root = obj.seriesState && Array.isArray(obj.seriesState.games) ? obj.seriesState : obj;
    if (Array.isArray(root.games)) {
      const teamNameById = {};
      (root.teams || []).forEach((t) => {
        if (typeof t === 'object' && t.id) teamNameById[String(t.id)] = t.name || String(t.id);
      });
      const games = root.games.map((g, idx) => {
        if (Array.isArray(g.blue_picks) || Array.isArray(g.red_picks)) {
          return g;
        }
        const gTeams = g.teams || [];
        const bTeam = gTeams.find((t) => t.side === 'blue') || gTeams[0] || {};
        const rTeam = gTeams.find((t) => t.side === 'red') || gTeams[1] || {};
        const bId = String(bTeam.id || 'blue');
        const rId = String(rTeam.id || 'red');
        const bBans = [], rBans = [], bPicks = [], rPicks = [];
        (g.draftActions || []).forEach((da) => {
          const dId = String(da.drafter?.id || '');
          const ch = da.draftable?.name || da.champion || '';
          if (!ch) return;
          const isBlue = dId === bId;
          if (da.type === 'ban') (isBlue ? bBans : rBans).push(ch);
          else if (da.type === 'pick') (isBlue ? bPicks : rPicks).push(ch);
        });
        const winnerSide = bTeam.won ? 'blue' : (rTeam.won ? 'red' : '');
        return {
          game_number: g.sequenceNumber || g.game_number || (idx + 1),
          blue_team_name: bTeam.name || teamNameById[bId] || 'Blue Side',
          red_team_name: rTeam.name || teamNameById[rId] || 'Red Side',
          winner_side: winnerSide,
          winner_team_name: winnerSide === 'blue' ? (bTeam.name || 'Blue Side') : (winnerSide === 'red' ? (rTeam.name || 'Red Side') : 'TBD'),
          blue_bans: bBans,
          red_bans: rBans,
          blue_picks: bPicks,
          red_picks: rPicks,
        };
      });
      return {
        status: 'ok',
        filename,
        parsed_series: {
          parser: 'CLIENT-SIDE GRID JSON PARSER',
          series_id: root.id || root.series_id || 'LOCAL-JSON',
          teams: (root.teams || []).map((t) => (typeof t === 'string' ? t : (t.name || t.id))),
          format: root.format || `best-of-${games.length >= 4 ? 5 : 3}`,
          games,
        },
      };
    }
    if (Array.isArray(obj.events)) events.push(...obj.events);
  } else {
    for (const line of trimmed.split(/\r?\n/)) {
      const l = line.trim();
      if (!l) continue;
      try {
        const parsed = JSON.parse(l);
        if (Array.isArray(parsed.events)) events.push(...parsed.events);
        else events.push(parsed);
      } catch {
        // ignore non-JSON line
      }
    }
  }

  const gamesMap = new Map();
  const teamNames = new Set();

  for (const ev of events) {
    const type = String(ev.type || ev.eventType || '').toLowerCase();
    const gNum = Number(ev.gameNumber || ev.game || ev.actor?.state?.gameNumber || 1);
    if (!gamesMap.has(gNum)) {
      gamesMap.set(gNum, {
        game_number: gNum,
        blue_team: 'Blue Side',
        red_team: 'Red Side',
        winner: 'TBD',
        blue_bans: [],
        red_bans: [],
        blue_picks: [],
        red_picks: [],
        objectives: { voidgrubs: 0, drakes: 0, towers: 0 },
      });
    }
    const g = gamesMap.get(gNum);
    const side = String(ev.side || ev.actor?.state?.side || '').toLowerCase();
    const champ = ev.champion || ev.target?.state?.name || ev.target?.id || '';
    const tName = ev.team || ev.actor?.state?.name;
    if (tName) {
      teamNames.add(tName);
      if (side === 'blue') g.blue_team = tName;
      if (side === 'red') g.red_team = tName;
    }
    if (type.includes('banned') || type === 'ban') {
      if (side === 'red') g.red_bans.push(champ);
      else g.blue_bans.push(champ);
    } else if (type.includes('picked') || type === 'pick') {
      if (side === 'red') g.red_picks.push(champ);
      else g.blue_picks.push(champ);
    } else if (type.includes('won-game') || type === 'game_win') {
      g.winner = tName || side.toUpperCase();
    } else if (type.includes('grub') || type.includes('horde')) {
      g.objectives.voidgrubs += 1;
    } else if (type.includes('drake') || type.includes('dragon')) {
      g.objectives.drakes += 1;
    } else if (type.includes('tower') || type.includes('turret')) {
      g.objectives.towers += 1;
    }
  }

  const games = Array.from(gamesMap.values()).sort((a, b) => a.game_number - b.game_number);
  return {
    status: 'ok',
    filename,
    parsed_series: {
      parser: 'CLIENT-SIDE JSONL PARSER',
      series_id: filename.replace(/\.[^.]+$/, ''),
      teams: Array.from(teamNames).slice(0, 2),
      format: `BO${games.length >= 4 ? 5 : 3}`,
      event_count: events.length,
      games,
    },
  };
}

export function getSampleSeriesObject() {
  const mkActions = (bId, rId, bBans, rBans, bPicks, rPicks) => {
    const out = [];
    let bb = 0, rb = 0, bp = 0, rp = 0;
    DRAFT_SEQUENCE.forEach((seq) => {
      const ch = seq.type === 'ban'
        ? (seq.side === 'blue' ? bBans[bb++] : rBans[rb++])
        : (seq.side === 'blue' ? bPicks[bp++] : rPicks[rp++]);
      if (ch) {
        out.push({
          sequenceNumber: seq.sequence,
          type: seq.type,
          drafter: { id: seq.side === 'blue' ? bId : rId, type: 'team' },
          draftable: { id: ch.toLowerCase(), name: ch, type: 'champion' },
        });
      }
    });
    return out;
  };
  const mkPlayers = (prefix, picks) => picks.map((ch, idx) => ({
    id: `${prefix}-p${idx + 1}`,
    name: `${prefix}_Player_${idx + 1}`,
    character: { id: ch.toLowerCase(), name: ch },
    kills: 3,
    deaths: 2,
    assists: 6,
  }));

  const g1BluePicks = ["K'Sante", 'Sejuani', 'Azir', 'Varus', 'Rell'];
  const g1RedPicks = ['Renekton', 'Maokai', 'Taliyah', 'Ezreal', 'Alistar'];
  const g2BluePicks = ['Gnar', 'Vi', 'Orianna', "Kai'Sa", 'Rakan'];
  const g2RedPicks = ['Ambessa', 'Xin Zhao', 'Yone', 'Miss Fortune', 'Leona'];

  return {
    id: 'SYNTHETIC-BO3-SCHEMA-DEMO',
    format: 'best-of-3',
    started: true,
    finished: true,
    valid: true,
    teams: [
      { id: 'demo-c9', name: 'Cloud9 Kia (Sample)', won: true },
      { id: 'demo-tl', name: 'Team Liquid (Sample)', won: false },
    ],
    games: [
      {
        id: 'demo-g1',
        sequenceNumber: 1,
        started: true,
        finished: true,
        clock: { currentSeconds: 1890 },
        teams: [
          { id: 'demo-c9', name: 'Cloud9 Kia (Sample)', side: 'blue', won: true, players: mkPlayers('C9', g1BluePicks) },
          { id: 'demo-tl', name: 'Team Liquid (Sample)', side: 'red', won: false, players: mkPlayers('TL', g1RedPicks) },
        ],
        draftActions: mkActions(
          'demo-c9', 'demo-tl',
          ['Ziggs', 'Skarner', 'Kalista', 'Rakan', 'Ornn'],
          ['Aurora', 'Rumble', 'Vi', 'Renata Glasc', 'Ashe'],
          g1BluePicks, g1RedPicks
        ),
      },
      {
        id: 'demo-g2',
        sequenceNumber: 2,
        started: true,
        finished: true,
        clock: { currentSeconds: 1965 },
        teams: [
          { id: 'demo-tl', name: 'Team Liquid (Sample)', side: 'blue', won: true, players: mkPlayers('TL', g2BluePicks) },
          { id: 'demo-c9', name: 'Cloud9 Kia (Sample)', side: 'red', won: false, players: mkPlayers('C9', g2RedPicks) },
        ],
        draftActions: mkActions(
          'demo-tl', 'demo-c9',
          ['Rumble', 'Aurora', 'Skarner', 'Jax', 'Braum'],
          ['Ziggs', 'Kalista', 'Corki', 'Poppy', 'Nautilus'],
          g2BluePicks, g2RedPicks
        ),
      },
    ],
  };
}
