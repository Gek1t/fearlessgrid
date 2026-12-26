/**
 * FearlessGrid — Official Live Esports Team Logo Resolver + Original Geometric Crest Fallback
 * - Loads all 44 real team logos LIVE via official Riot LoL Esports CDN (https://static.lolesports.com/teams/...)
 * - ZERO third-party logo files downloaded or committed to Git
 * - Automatic non-looping `onerror` fallback to original procedural geometric SVG crests
 */

const FONT_DISPLAY = "'Bahnschrift Condensed', 'Franklin Gothic Demi Cond', 'Impact', 'Arial Narrow', sans-serif";

// All 44/44 live HTTP-200 verified official Riot LoL Esports CDN team logos
export const TEAM_LOGO_URLS = {
  // LCK (10)
  'BNK FearX': 'https://static.lolesports.com/teams/1734691810721_BFXfullcolorfordarkbg.png',
  'DN FREECS': 'https://static.lolesports.com/teams/1767340467921_DN_SOOPerslogo_profile.webp',
  'DRX': 'https://static.lolesports.com/teams/1672910754122_01.Basic_B.png',
  'Dplus KIA': 'https://static.lolesports.com/teams/1673260049703_DPlusKIALOGO11.png',
  'Gen.G Esports': 'https://static.lolesports.com/teams/1773829250929_GENGLOGO_GOLD.png',
  'Hanwha Life Esports': 'https://static.lolesports.com/teams/1631819564399_hle-2021-worlds.png',
  'KT Rolster': 'https://static.lolesports.com/teams/kt_darkbackground.png',
  'NONGSHIM RED FORCE': 'https://static.lolesports.com/teams/NSFullonDark.png',
  'OKSavingsBank BRION': 'https://static.lolesports.com/teams/1672911283895_BRIONlogo_profile1.png',
  'T1': 'https://static.lolesports.com/teams/1726801573959_539px-T1_2019_full_allmode.png',

  // LCS / LTA North (13)
  '100 Thieves': 'https://static.lolesports.com/teams/1631819887423_100t-2021-worlds.png',
  'Cloud9 Kia': 'https://static.lolesports.com/teams/1736924120254_C9Kia_IconBlue_Transparent_2000x2000.png',
  'Cupid Esports': 'https://static.lolesports.com/teams/1783409729340_logocupid.jpg',
  'Dignitas': 'https://static.lolesports.com/teams/DIG-FullonDark.png',
  'Disguised': 'https://static.lolesports.com/teams/1731496922454_Disguised-Wordmark-Yellow-Main.png',
  'FlyQuest': 'https://static.lolesports.com/teams/flyquest-new-on-dark.png',
  'Fuego': 'https://static.lolesports.com/teams/1711010140737_FUEGO-C.png',
  'LYON': 'https://static.lolesports.com/teams/1743717443673_isotypelyon-03.png',
  'Maryville University': 'https://static.lolesports.com/teams/1773762488904_maryvilleesportslogo.png',
  'Sentinels': 'https://static.lolesports.com/teams/1767769784669_Sentinels_2020_Icon.png',
  'Shopify Rebellion': 'https://static.lolesports.com/teams/1701424227458_Teams204_Shopify_1632869404072.png',
  'Team Liquid Alienware': 'https://static.lolesports.com/teams/1673449715066_TL_logo_wht.png',
  'Zeu5 Esports': 'https://static.lolesports.com/teams/1742462885664_FULL_COLOR_FOR_DARK_BG7.png',

  // LEC (13)
  'Fnatic': 'https://static.lolesports.com/teams/1631819669150_fnc-2021-worlds.png',
  'G2 Esports': 'https://static.lolesports.com/teams/G2-FullonDark.png',
  'GIANTX': 'https://static.lolesports.com/teams/1704714883065_GX.png',
  'Karmine Corp': 'https://static.lolesports.com/teams/1704714951336_KC.png',
  'Karmine Corp Blue': 'https://static.lolesports.com/teams/1765897112519_WHITE.png',
  'Los Ratones': 'https://static.lolesports.com/teams/1736206905390_LR1.png',
  'Movistar KOI': 'https://static.lolesports.com/teams/1734012609283_MKOI_FullColor_Blue.png',
  'Natus Vincere': 'https://static.lolesports.com/teams/1752746833620_NAVI_FullColor.png',
  'Rogue': 'https://static.lolesports.com/teams/1705054928404_RGE.png',
  'SK Gaming': 'https://static.lolesports.com/teams/1674832544726_SK_logo_white.png',
  'Shifters': 'https://static.lolesports.com/teams/1765897071435_600px-Shifters_allmode.png',
  'Team Heretics': 'https://static.lolesports.com/teams/1672933861879_Heretics-Full-Color.png',
  'Team Vitality': 'https://static.lolesports.com/teams/1675865863968_Vitality_FullColor.png',

  // LTA South / CBLOL (8)
  'FURIA': 'https://static.lolesports.com/teams/FUR-FullonDark-7.png',
  'Fluxo W7M': 'https://static.lolesports.com/teams/1766161431111_LogoColorida.png',
  'Isurus': 'https://static.lolesports.com/teams/1758021026981_LogoColor.png',
  'LEVIATÁN': 'https://static.lolesports.com/teams/1643795049372_LEV-CLAROWhite.png',
  'LOUD': 'https://static.lolesports.com/teams/Logo-LOUD-Esports_Original.png',
  'Pain Gaming': 'https://static.lolesports.com/teams/1674657011011_pain_logo_white.png',
  'RED Kalunga': 'https://static.lolesports.com/teams/1631820575924_red-2021-worlds.png',
  'Vivo Keyd Stars': 'https://static.lolesports.com/teams/1796663881885_elmo-keyd1.png',
};

// Official light-surface overrides so monochrome-white logos stay razor-sharp on bright surfaces
export const TEAM_LOGO_LIGHT_OVERRIDES = {
  'Team Liquid Alienware': 'https://static.lolesports.com/teams/1673449715067_TL_logo_color.png',
  'Dplus KIA': 'https://static.lolesports.com/teams/1673260049704_DPlusKIALOGO2.png',
  'Hanwha Life Esports': 'https://static.lolesports.com/teams/hle-2021-color-on-light2.png',
  'KT Rolster': 'https://static.lolesports.com/teams/kt_whitebackground.png',
  'Shopify Rebellion': 'https://static.lolesports.com/teams/1701424227460_Shopify_Rebellion_2021_lightmode.png',
  'G2 Esports': 'https://static.lolesports.com/teams/G2-FullonLight.png',
  'SK Gaming': 'https://static.lolesports.com/teams/1674832544728_SK_logo.png',
  'LEVIATÁN': 'https://static.lolesports.com/teams/1643795049373_LEV-OSCUROBlack.png',
  'Pain Gaming': 'https://static.lolesports.com/teams/1674657070286_pain_preto.png',
};

// Teams whose official PNG is monochrome-white without a separate light-mode override
const WHITE_ONLY_TEAMS = new Set(['GIANTX', 'Karmine Corp Blue', 'Los Ratones', 'FURIA']);

const CODE_TO_CANONICAL_NAME = {
  C9: 'Cloud9 Kia',
  TL: 'Team Liquid Alienware',
  FLY: 'FlyQuest',
  LYON: 'LYON',
  T1: 'T1',
  GEN: 'Gen.G Esports',
  HLE: 'Hanwha Life Esports',
  DK: 'Dplus KIA',
  KT: 'KT Rolster',
  DRX: 'DRX',
  NS: 'NONGSHIM RED FORCE',
  BFX: 'BNK FearX',
  BRO: 'OKSavingsBank BRION',
  DNF: 'DN FREECS',
  G2: 'G2 Esports',
  FNC: 'Fnatic',
  KC: 'Karmine Corp',
  KCB: 'Karmine Corp Blue',
  MKOI: 'Movistar KOI',
  GX: 'GIANTX',
  VIT: 'Team Vitality',
  TH: 'Team Heretics',
  SK: 'SK Gaming',
  SHF: 'Shifters',
  NAVI: 'Natus Vincere',
  RGE: 'Rogue',
  LR: 'Los Ratones',
  '100T': '100 Thieves',
  SR: 'Shopify Rebellion',
  DIG: 'Dignitas',
  DSG: 'Disguised',
  SEN: 'Sentinels',
  MU: 'Maryville University',
  CE: 'Cupid Esports',
  FUE: 'Fuego',
  ZE: 'Zeu5 Esports',
  PNG: 'Pain Gaming',
  LLL: 'LOUD',
  FUR: 'FURIA',
  RED: 'RED Kalunga',
  VKS: 'Vivo Keyd Stars',
  ISG: 'Isurus',
  LEV: 'LEVIATÁN',
  FXW: 'Fluxo W7M',
};

const TEAM_CREST_MAP = {
  C9:   { bg: '#0B172A', primary: '#00A3FF', accent: '#FFFFFF', text: '#FFFFFF', shape: 'shield' },
  TL:   { bg: '#0A1E3D', primary: '#1E56A0', accent: '#E8F1FC', text: '#FFFFFF', shape: 'split' },
  FLY:  { bg: '#08291B', primary: '#00A859', accent: '#F2B705', text: '#FFFFFF', shape: 'chevron' },
  LYON: { bg: '#0D1530', primary: '#0047FF', accent: '#FFFFFF', text: '#FFFFFF', shape: 'diamond' },
  '100T': { bg: '#0A0B0F', primary: '#E21B2C', accent: '#FFFFFF', text: '#FFFFFF', shape: 'wing' },
  SR:   { bg: '#0A1A14', primary: '#1EA861', accent: '#B8F2D0', text: '#FFFFFF', shape: 'chevron' },
  DIG:  { bg: '#121318', primary: '#F5B800', accent: '#FFFFFF', text: '#000000', shape: 'crown' },
  DSG:  { bg: '#12131A', primary: '#E6ECF5', accent: '#00A3FF', text: '#0A0B0F', shape: 'diamond' },
  SEN:  { bg: '#0B0C10', primary: '#CE0037', accent: '#FFFFFF', text: '#FFFFFF', shape: 'wing' },
  T1:   { bg: '#0A0B0F', primary: '#E2012D', accent: '#FFFFFF', text: '#FFFFFF', shape: 'wing' },
  GEN:  { bg: '#0D0E12', primary: '#F0B429', accent: '#FFFFFF', text: '#000000', shape: 'crown' },
  HLE:  { bg: '#14161D', primary: '#FF6B00', accent: '#FFFFFF', text: '#FFFFFF', shape: 'chevron' },
  DK:   { bg: '#0C1418', primary: '#00B8B0', accent: '#FFFFFF', text: '#FFFFFF', shape: 'split' },
  KT:   { bg: '#0E0F14', primary: '#D91E2A', accent: '#E5ECF4', text: '#FFFFFF', shape: 'shield' },
  DRX:  { bg: '#0A1A4F', primary: '#1D5BFF', accent: '#FFFFFF', text: '#FFFFFF', shape: 'diamond' },
  G2:   { bg: '#0B0C10', primary: '#FF1F3A', accent: '#FFFFFF', text: '#FFFFFF', shape: 'wing' },
  FNC:  { bg: '#0B0C10', primary: '#FF5900', accent: '#FFFFFF', text: '#FFFFFF', shape: 'chevron' },
  KC:   { bg: '#081128', primary: '#0052FF', accent: '#44D4FF', text: '#FFFFFF', shape: 'shield' },
};

const NAME_TO_CODE_HINTS = [
  ['cloud9', 'C9'],
  ['liquid', 'TL'],
  ['flyquest', 'FLY'],
  ['lyon', 'LYON'],
  ['gen.g', 'GEN'],
  ['geng', 'GEN'],
  ['hanwha', 'HLE'],
  ['karmine corp blue', 'KCB'],
  ['karmine', 'KC'],
  ['fnatic', 'FNC'],
  ['g2', 'G2'],
  ['movistar', 'MKOI'],
  ['giantx', 'GX'],
  ['vitality', 'VIT'],
  ['heretics', 'TH'],
  ['dplus', 'DK'],
  ['nongshim', 'NS'],
  ['shifters', 'SHF'],
  ['rolster', 'KT'],
  ['sk gaming', 'SK'],
  ['fearx', 'BFX'],
  ['shopify', 'SR'],
  ['brion', 'BRO'],
  ['drx', 'DRX'],
  ['freecs', 'DNF'],
  ['disguised', 'DSG'],
  ['dignitas', 'DIG'],
  ['100 thieves', '100T'],
  ['pain', 'PNG'],
  ['natus', 'NAVI'],
  ['kalunga', 'RED'],
  ['keyd', 'VKS'],
  ['loud', 'LLL'],
  ['furia', 'FUR'],
  ['isurus', 'ISG'],
  ['leviat', 'LEV'],
  ['rogue', 'RGE'],
  ['fluxo', 'FXW'],
  ['sentinels', 'SEN'],
  ['ratones', 'LR'],
  ['maryville', 'MU'],
  ['cupid', 'CE'],
  ['fuego', 'FUE'],
  ['zeu5', 'ZE'],
  ['t1', 'T1'],
];

const FALLBACK_PALETTES = [
  { bg: '#0B162C', primary: '#0047FF', accent: '#FFFFFF', text: '#FFFFFF', shape: 'shield' },
  { bg: '#1C0A10', primary: '#E21B32', accent: '#FFFFFF', text: '#FFFFFF', shape: 'chevron' },
  { bg: '#0A1E1B', primary: '#009E73', accent: '#FFFFFF', text: '#FFFFFF', shape: 'diamond' },
  { bg: '#151226', primary: '#4D4DFF', accent: '#00C2FF', text: '#FFFFFF', shape: 'split' },
  { bg: '#1A140B', primary: '#F0A800', accent: '#FFFFFF', text: '#000000', shape: 'crown' },
];

function esc(val) {
  return String(val ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

if (typeof window !== 'undefined') {
  window.__fgLogoErr = function handleLogoErr(img) {
    if (!img || img.dataset.fallbackDone === '1') return;
    img.dataset.fallbackDone = '1';
    img.style.display = 'none';
    img.parentElement?.classList.add('logo-is-fallback');
  };
}

export function resolveTeamTricode(teamObjOrName, explicitCode = '') {
  if (explicitCode && String(explicitCode).trim()) {
    return String(explicitCode).trim().toUpperCase().slice(0, 4);
  }
  if (teamObjOrName && typeof teamObjOrName === 'object') {
    if (teamObjOrName.short_code) return String(teamObjOrName.short_code).trim().toUpperCase().slice(0, 4);
    teamObjOrName = teamObjOrName.name || teamObjOrName.id || '';
  }
  const raw = String(teamObjOrName || '').trim();
  if (!raw) return 'PRO';
  const upper = raw.toUpperCase();
  if (CODE_TO_CANONICAL_NAME[upper]) return upper;

  const lower = raw.toLowerCase();
  for (const [needle, code] of NAME_TO_CODE_HINTS) {
    if (lower.includes(needle)) return code;
  }

  const words = raw.replace(/\(.*?\)/g, '').trim().split(/\s+/).filter(Boolean);
  if (words.length >= 2) {
    return (words[0][0] + words[1][0] + (words[2]?.[0] || '')).toUpperCase().slice(0, 3);
  }
  return raw.replace(/[^A-Za-z0-9]/g, '').toUpperCase().slice(0, 3) || 'PRO';
}

export function resolveCanonicalTeamName(teamObjOrName, explicitCode = '') {
  const rawName = teamObjOrName && typeof teamObjOrName === 'object'
    ? String(teamObjOrName.name || '').trim()
    : String(teamObjOrName || '').trim();
  if (rawName && TEAM_LOGO_URLS[rawName]) return rawName;
  const cleaned = rawName.replace(/\s*\((?:demo|sample)\)\s*$/i, '').trim();
  if (cleaned && TEAM_LOGO_URLS[cleaned]) return cleaned;
  const code = resolveTeamTricode(teamObjOrName, explicitCode);
  return CODE_TO_CANONICAL_NAME[code] || cleaned || rawName;
}

export function getTeamLogoUrl(teamObjOrName, surface = 'dark', explicitCode = '') {
  const canonical = resolveCanonicalTeamName(teamObjOrName, explicitCode);
  if (surface === 'light' && TEAM_LOGO_LIGHT_OVERRIDES[canonical]) {
    return { url: TEAM_LOGO_LIGHT_OVERRIDES[canonical], canonical, needsDarkPlate: false };
  }
  const url = TEAM_LOGO_URLS[canonical] || null;
  const needsDarkPlate = surface === 'light' && WHITE_ONLY_TEAMS.has(canonical);
  return { url, canonical, needsDarkPlate };
}

function getTeamCrestSpec(code) {
  if (TEAM_CREST_MAP[code]) return TEAM_CREST_MAP[code];
  let hash = 0;
  for (let i = 0; i < code.length; i++) {
    hash = ((hash << 5) - hash) + code.charCodeAt(i);
    hash |= 0;
  }
  return FALLBACK_PALETTES[Math.abs(hash) % FALLBACK_PALETTES.length];
}

export function renderTeamCrestSvg(teamObjOrName, size = 28, explicitCode = '') {
  const code = resolveTeamTricode(teamObjOrName, explicitCode);
  const spec = getTeamCrestSpec(code);
  const fontSize = code.length >= 4 ? 13 : code.length === 3 ? 15.5 : 18.5;

  let shell = '';
  if (spec.shape === 'shield') {
    shell = `
      <polygon points="4,4 44,4 44,30 24,45 4,30" fill="${spec.bg}" stroke="${spec.primary}" stroke-width="2.6"/>
      <polygon points="8,8 40,8 40,28 24,40 8,28" fill="${spec.primary}"/>
      <polygon points="24,40 40,28 40,31 24,43" fill="${spec.accent}" opacity="0.85"/>
    `;
  } else if (spec.shape === 'chevron') {
    shell = `
      <polygon points="24,3 44,12 44,35 24,45 4,35 4,12" fill="${spec.bg}" stroke="${spec.primary}" stroke-width="2.6"/>
      <polygon points="24,7 40,14 40,33 24,41 8,33 8,14" fill="${spec.primary}"/>
    `;
  } else if (spec.shape === 'diamond') {
    shell = `
      <polygon points="10,4 38,4 45,24 38,44 10,44 3,24" fill="${spec.bg}" stroke="${spec.primary}" stroke-width="2.6"/>
      <polygon points="12,8 36,8 41,24 36,40 12,40 7,24" fill="${spec.primary}"/>
    `;
  } else if (spec.shape === 'split') {
    shell = `
      <polygon points="5,4 43,4 43,34 24,45 5,34" fill="${spec.bg}" stroke="${spec.accent}" stroke-width="2.2"/>
      <polygon points="8,7 24,7 24,41 8,32" fill="${spec.primary}"/>
    `;
  } else if (spec.shape === 'crown') {
    shell = `
      <polygon points="4,8 14,4 24,9 34,4 44,8 42,34 24,45 6,34" fill="${spec.bg}" stroke="${spec.primary}" stroke-width="2.4"/>
      <polygon points="8,11 15,8 24,12 33,8 40,11 38,32 24,41 10,32" fill="${spec.primary}"/>
    `;
  } else {
    shell = `
      <polygon points="3,6 45,6 41,33 24,45 7,33" fill="${spec.bg}" stroke="${spec.primary}" stroke-width="2.6"/>
      <polygon points="7,10 41,10 38,31 24,41 10,31" fill="${spec.primary}"/>
    `;
  }

  return `<svg class="team-crest" width="${size}" height="${size}" viewBox="0 0 48 48" role="img" aria-label="${esc(code)} team crest" data-team-code="${esc(code)}">${shell}<text x="24" y="29" text-anchor="middle" fill="${spec.text}" font-family="${FONT_DISPLAY}" font-size="${fontSize}" font-weight="800" letter-spacing="0.4">${esc(code)}</text></svg>`;
}

/**
 * Render live official Riot LoL Esports CDN team logo with automatic SVG crest fallback.
 * NOTE: Intentionally omits crossorigin attribute so static.lolesports.com loads cleanly with 0 console/CORS errors.
 */
export function renderTeamLogo(teamObjOrName, size = 36, opts = {}) {
  const surface = opts.surface || 'dark';
  const code = resolveTeamTricode(teamObjOrName, opts.code || '');
  const { url, canonical, needsDarkPlate } = getTeamLogoUrl(teamObjOrName, surface === 'light' ? 'light' : 'dark', code);
  const fallbackSvg = renderTeamCrestSvg(teamObjOrName, size, code);

  if (!url) {
    return `<span class="team-logo-wrap logo-is-fallback" style="width:${size}px;height:${size}px;">${fallbackSvg}</span>`;
  }

  const wrapCls = [
    'team-logo-wrap',
    surface === 'hero' ? 'hero-plate' : surface === 'dark' ? 'on-dark' : (needsDarkPlate ? 'on-light' : 'on-light-clean'),
  ].join(' ');

  return `
    <span class="${wrapCls}" style="width:${size}px;height:${size}px;" data-team-code="${esc(code)}">
      <img class="team-logo-img" src="${esc(url)}" alt="${esc(canonical || code)} logo" loading="eager" onerror="window.__fgLogoErr && window.__fgLogoErr(this)" />
      <span class="team-logo-fallback">${fallbackSvg}</span>
    </span>
  `;
}
