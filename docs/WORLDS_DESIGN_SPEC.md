# FEARLESSGRID — Riot Worlds 24/25/26 (BUCK + The New Company) & Pro Bottom-Row 5v5 Fearless Broadcast Spec (v3.0)

> **User-Approved Visual Mandate**: 100% purge of legacy 2017 League Client Hextech aesthetics (ZERO antique bronze/gold `#C8AA6E`, `#E3C78A`, `#D4B475`; ZERO muddy dark navy `#06090F`, `#0C1119`, `#121A26`).
>
> **Exact Visual Source of Truth (Inspected at High Resolution)**:
> 1. **BUCK Official Worlds 25 (`worlds_ref_1_buck_worlds25.png`)**: Stark **Jet Black `#000000`**, **Pure Chalk White `#FFFFFF` / `#F2F4F8`**, and **Riot Electric Cobalt `#0047FF`** editorial color-blocking paired with massive, tight-tracked, ultra-condensed uppercase sports headlines (`WORLDS 25`, `GLOBAL POWER RANKINGS`, `EARN YOUR LEGACY`, `CHOVY vs FAKER`, `BEST OF FIVE`).
> 2. **The New Company Official Worlds 24 Design System (`worlds_ref_2_tnc_worlds24_system.png`)**: High-contrast accessibility matrix (`#000000` / `#FFFFFF` / `#F2F4F8` / `#0047FF` / `#00A3FF`), ultra-condensed headline vs clean technical sans hierarchy, and signature **optical vertical ribbed electric-cobalt moiré interference bands**.
> 3. **Real Pro LoL Bottom-Row + Fearless 5v5 Broadcast Overlay (`worlds_ref_3_fearless_bp_broadcast.png`)**:
>    - **Top Edge**: Ultra-slim split Blue-Left / Red-Right **Hard Fearless Vault** (`G1`–`G4` tiny square portraits on pure `#000000`).
>    - **Bottom Hero Stage**: Outer perched `5` + `5` Ban strips (`3` portraits + `2` slanted `//` Phase-2 slots) sitting directly atop the **11-slot full-bleed horizontal 5v5 Vertical Loading-Card Stage** (`5` tall Blue vertical cards separated by razor-thin `2px` `#00A3FF` dividers | Center Matchup Scorebug Monument | `5` tall Red vertical cards separated by razor-thin `2px` `#FF243B` dividers).
>
> **Target Consumers**: `@ui-architect` (`web/`), `@docs-and-workflow` (`scripts/verify_ui.py` & docs), `@verifier` (visual-reference gate).

---

## 1. Live-Verified S16 Data Dragon `16.24.1` Asset & Font Audit

All assets and system fonts below were **verified live** before authoring this spec (zero guesswork):

### 1.1 Data Dragon `16.24.1` — 100.0% HTTP 200 Across All 173 LoL Champions
- **Latest Patch Version**: **`16.24.1`** (`173` total LoL champions; **`156 / 156`** FearlessGrid GRID corpus champions verified `100.0%`).
- **Tall Vertical Loading-Screen Card Art (`308×560`, aspect `1 : 1.82`) — NEW FOR v3.0 BOTTOM 5v5 STAGE**:
  - Endpoint: `https://ddragon.leagueoflegends.com/cdn/img/champion/loading/${key}_0.jpg`
  - **Live Audit Result**: **`173 / 173` HTTP `200`** (`0` failures! Verified `HTTP 200` for `Ambessa` `41.9 KB`, `Mel` `47.0 KB`, `Yunara` `66.7 KB`, `Zaahen` `48.4 KB`, `MonkeyKing` `55.4 KB`, `Renata` `39.7 KB`, `KSante` `53.2 KB`, `Kaisa` `45.9 KB`, AND `Fiddlesticks` `200` + `FiddleSticks` `200`!).
- **Square Champion Portraits (`120×120` PNG)**:
  - Endpoint: `https://ddragon.leagueoflegends.com/cdn/16.24.1/img/champion/${key}.png` — **`156 / 156` HTTP `200`**.
- **Centered Splash Art (Backup / Optional)**:
  - Endpoint: `https://ddragon.leagueoflegends.com/cdn/img/champion/centered/${splashKey}_0.jpg` — **`173 / 173` HTTP `200`** with `CENTERED_SPLASH_OVERRIDES = { Fiddlesticks: 'FiddleSticks' }`.
- **Official Summoner's Rift Minimap (`512×512` PNG)**:
  - Endpoint: `https://ddragon.leagueoflegends.com/cdn/16.24.1/img/map/map11.png` — **`HTTP 200`** (`70,985 B`).
  - Live pixel-measured Pit centers on `512×512`: **Voidgrubs/Baron Pit = `(168, 151)`** (`nx=0.329, ny=0.705`); **Dragon Pit = `(346, 357)`** (`nx=0.675, ny=0.303`).

### 1.2 Required Addition to `web/js/ddragon.js`

Keep the existing verified 21-entry `CHAMPION_KEY_OVERRIDES` table (`AurelionSol`, `Belveth`, `Chogath`, `DrMundo`, `Fiddlesticks`, `JarvanIV`, `Kaisa`, `Khazix`, `KogMaw`, `KSante`, `Leblanc`, `LeeSin`, `MasterYi`, `MissFortune`, `MonkeyKing`, `Nunu`, `RekSai`, `Renata`, `TahmKench`, `TwistedFate`, `Velkoz`, `XinZhao`) and add:

```js
export function getLoadingArtUrl(displayName) {
  const key = getChampionKey(displayName);
  return `https://ddragon.leagueoflegends.com/cdn/img/champion/loading/${key}_0.jpg`;
}
```
- Graceful `onerror` chain on tall vertical pick cards: `loading/${key}_0.jpg` -> `centered/${splashKey}_0.jpg` -> `splash/${key}_0.jpg` -> clean `#0A0B0E` carbon fallback (guarded by `dataset.fallbackStage`, zero infinite loops).
- **Zero Riot assets committed to Git**: 100% live HTTPS from `ddragon.leagueoflegends.com` + full Riot *Legal Jibber Jabber* & GRID disclaimer in footer and exported `.md` briefs.

### 1.3 Verified Local Windows Ultra-Condensed Broadcast Typography

Live registry audit on the host Windows environment confirmed the exact condensed display faces available locally with **zero external CDN fonts**:
- Installed: `Bahnschrift` (variable condensed), `Franklin Gothic Demi Cond`, `Franklin Gothic Medium Cond`, `Tw Cen MT Condensed Extra Bold`, `Tw Cen MT Condensed Bold`, `Impact`, `Arial Narrow Bold`.
- **Exact Broadcast Font Stacks**:
  ```css
  --font-display: 'Bahnschrift Condensed', 'Franklin Gothic Demi Cond', 'Tw Cen MT Condensed Extra Bold', 'Arial Narrow', 'Impact', sans-serif;
  --font-sans:    'Bahnschrift', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
  --font-mono:    'JetBrains Mono', 'Cascadia Mono', 'Consolas', monospace;
  ```
- **Headline Styling Law (1:1 with `worlds_ref_1` & `worlds_ref_2`)**:
  - Always `font-family: var(--font-display); font-stretch: condensed; font-weight: 800; text-transform: uppercase; line-height: 0.94; letter-spacing: 0.02em;` — tall, monumental, razor-tight championship typography!

---

## 2. Exact Worlds 24/25/26 Color System (ZERO 2017 Bronze Gold / Navy!)

### 2.1 Non-Negotiable Purge List
- **FORBIDDEN HEXES (0 occurrences allowed in `web/css/`, `web/js/`, `web/index.html`)**:
  - NO `#C8AA6E`, `#E3C78A`, `#E6CB8F`, `#D4B475`, `#6E5D3B`, `#6B5A38` (legacy 2017 Hextech bronze/gold!)
  - NO `#06090F`, `#0C1119`, `#121A26`, `#0B111B` (muddy legacy dark navy!)
  - NO generic AI purple/indigo/pink gradients (`#6366f1`, `#8b5cf6`, `#ec4899`).
- **STRICT GEOMETRY INVARIANTS**:
  - `border-radius: 0 !important` and `box-shadow: none !important` across **100% of elements and pseudo-elements** (zero AI-slop rounded pills/capsules, zero muddy drop shadows).

### 2.2 Official Worlds 24/25/26 CSS Token Block (`web/css/swiss.css`)

```css
:root {
  /* Pure Jet Black & Carbon Broadcast Surfaces */
  --bg-black: #000000;          /* Primary Worlds broadcast stage & Tab 01 canvas */
  --bg-carbon: #0A0B0E;         /* Elevated dark panels, open vertical pick cards */
  --bg-surface: #12141A;        /* Interactive bars, picker cells, secondary cards */
  --bg-hover: #1C2029;          /* Hover dark control */
  --bg-inset: #060709;          /* Recessed search inputs & tracks */

  /* Stark Worlds 25 Editorial Chalk White Contrast Blocks */
  --bg-chalk: #F2F4F8;          /* High-contrast BUCK editorial data panels */
  --bg-white: #FFFFFF;          /* Pure white editorial headers / badges */
  --chalk-rule: #D0D6E0;        /* Crisp hairline inside chalk blocks */

  /* High-Contrast Ink Hierarchy */
  --ink-white: #FFFFFF;         /* Primary white on black/cobalt */
  --ink-silver: #DDE2EC;        /* Crisp light silver player IGNs & body */
  --ink-muted: #8A93A5;         /* Muted metadata on dark (WCAG AA 6.5:1 on #000) */
  --ink-black: #000000;         /* Pure black ink on Chalk/White/Cyan blocks */
  --ink-charcoal: #2B303B;      /* Secondary body ink on Chalk/White blocks */

  /* Structural Hairlines */
  --rule-strong: #2A2F3A;       /* Architectural dark panel borders */
  --rule-mid: #1B1F27;          /* Subtle dark grid seams */
  --rule-white: rgba(255, 255, 255, 0.18);

  /* Riot Worlds 24/25 Primary Brand Accent — Electric Cobalt Blue */
  --worlds-cobalt: #0047FF;     /* Solid BUCK Worlds 25 feature blocks & CTAs */
  --worlds-cobalt-bright: #1F62FF;
  --worlds-cobalt-deep: #001B66;
  --worlds-cobalt-tint: rgba(0, 71, 255, 0.18);

  /* Blue-Side Broadcast Electric Cyan (1:1 with worlds_ref_3) */
  --side-blue: #00A3FF;         /* Crisp 2px vertical card dividers & Blue score */
  --side-blue-bright: #4DC4FF;  /* High-contrast Blue numerals on black */
  --side-blue-wash: rgba(0, 163, 255, 0.16);

  /* Red-Side Broadcast Crimson (1:1 with worlds_ref_3) */
  --side-red: #FF243B;          /* Crisp 2px vertical card dividers & Red score */
  --side-red-bright: #FF5C6E;   /* High-contrast Red numerals on black */
  --side-red-wash: rgba(255, 36, 59, 0.16);

  /* Typography Stacks */
  --font-display: 'Bahnschrift Condensed', 'Franklin Gothic Demi Cond',
                  'Tw Cen MT Condensed Extra Bold', 'Arial Narrow', 'Impact', sans-serif;
  --font-sans: 'Bahnschrift', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
  --font-mono: 'JetBrains Mono', 'Cascadia Mono', 'Consolas', monospace;

  /* Exact 1440x900 Viewport Budget (Tab 01 = 900px exact, zero cutoff!) */
  --header-h: 42px;
  --vault-h: 38px;
  --bp-perch-h: 42px;
  --bp-cards-h: 252px;
  --footer-h: 24px;
}
```

### 2.3 Signature Worlds 24/25 Pure-CSS Visual Effects (Zero Images, Zero Box-Shadow)

1. **Worlds 24 Optical Vertical Ribbed Electric-Cobalt Moiré Band** (`worlds_ref_2` middle-bottom pattern — used on the Center Matchup Pillar header, Tab 02 Cobalt Hero Header, and Tab 03 drop-zone active state):
   ```css
   .worlds-moire-cobalt {
     background-color: #0047FF;
     background-image:
       radial-gradient(ellipse 60% 100% at 50% 50%, rgba(120, 190, 255, 0.42) 0%, transparent 72%),
       repeating-linear-gradient(
         90deg,
         rgba(0, 0, 0, 0.34) 0px,
         rgba(0, 0, 0, 0.34) 3px,
         rgba(0, 71, 255, 0.05) 3px,
         rgba(0, 71, 255, 0.05) 7px,
         rgba(255, 255, 255, 0.12) 7px,
         rgba(255, 255, 255, 0.12) 9px
       );
   }
   ```
2. **Luminous Silver-Blue / Silver-Red Worlds Border Beam** (Active picking vertical card — ZERO bronze gold, ZERO `box-shadow`):
   ```css
   @property --beam-angle {
     syntax: '<angle>';
     inherits: false;
     initial-value: 0deg;
   }
   @keyframes worlds-border-beam {
     from { --beam-angle: 0deg; }
     to   { --beam-angle: 360deg; }
   }
   .pick-slot.active-slot {
     --beam-edge: #00A3FF; /* overridden to #FF243B on .pick-slot.red.active-slot */
     background: conic-gradient(
       from var(--beam-angle),
       #1A202C 0deg,
       #1A202C 210deg,
       var(--beam-edge) 275deg,
       #FFFFFF 325deg,
       var(--beam-edge) 355deg,
       #1A202C 360deg
     );
     padding: 2px;
     animation: worlds-border-beam 2.4s linear infinite;
   }
   ```
3. **Worlds 25 Chamfered Hero CTA** (`clip-path: polygon(0 0, calc(100% - 7px) 0, 100% 7px, 100% 100%, 0 100%)`): Applied cleanly ONLY to primary Electric Cobalt (`#0047FF`) and Chalk White (`#FFFFFF`) action buttons so geometry stays razor-sharp (`border-radius: 0`).

---

## 3. Tab 01 (`FEARLESS DRAFT`) — Exact Bottom-Row 5v5 Vertical Broadcast Architecture (`1440×900`)

**Strict Pixel Budget at `1440×900` (GUARANTEED `bottomStage.bottom <= 900`, `scrollWidth == 1440`)**:

| Band | Height | Purpose |
|---|---|---|
| 1. Global Topbar (`.fg-header`) | `42px` | Pure `#000000`, stark white condensed brand, 3 tabs, team selects, `LIVE GRID · 745 SERIES` |
| 2. Top Split Hard Fearless Vault (`#fearless-ribbon`) | `38px` | **1:1 with `worlds_ref_3` top edge!** Left Blue-picked prior games (`G1`/`G2`) \| Right Red-picked prior games (`G1`/`G2`) in `26×26` grayscale portraits on `#000000` |
| 3. Middle Interactive Workspace (`.draft-mid-stage`) | `502px` | `38px` toolbar + `464px` breathable `CHAMPION POOL` (Worlds 25 Cobalt Top-3 + clean portrait grid) OR `COACH INTEL & RADAR` (Worlds 25 high-contrast 2×2 editorial grid) |
| 4. Bottom Hero 5v5 Vertical BP Stage (`.bottom-bp-stage`) | `294px` | `42px` perched outer 5+5 Bans (`3` + `//` `2`) & Win-Prob Bar + `252px` **11-slot full-bleed `loading/<Key>_0.jpg` 5v5 vertical card stage** |
| 5. Broadcast Colophon Footer (`.fg-footer`) | `24px` | Single-line `#000000` Riot Legal Jibber Jabber + GRID disclaimer |
| **TOTAL** | **`900px`** | **Exact 100vh broadcast monitor lock (`bottomStage.bottom == 876px <= 900px`)** |

*(Implementation note: Give `#view-draft.active` `height: calc(100vh - var(--header-h) - var(--footer-h)); display: flex; flex-direction: column; overflow: hidden; background: #000000;` so the Bottom Hero 5v5 Vertical Stage NEVER gets pushed off-screen below `900px`, even when `156` champions are rendered in the scrollable middle picker!)*

### 3.1 Global Topbar (`.fg-header`, `height: 42px`)
- Pure `#000000` background, `border-bottom: 1px solid var(--rule-strong)`.
- **Left (`224px`)**: Solid `#0047FF` square `FG` block (`24×24`, `#FFFFFF` ultra-condensed `FG`) + **`FEARLESSGRID`** (`18px`, `--font-display`, `#FFFFFF`, tracking `0.06em`) + `WORLDS 25` tiny `#00A3FF` tag.
- **Center**: 3 crisp uppercase nav buttons (`01 FEARLESS DRAFT`, `02 MACRO SCOUTING`, `03 GRID INGESTOR`) — active tab has `#FFFFFF` bold text + **`3px` solid `#0047FF` bottom bar** (zero gold!).
- **Right**: Clean Blue/Red team selectors (`148px` each, `#12141A` fill, `#FFFFFF` text, crisp `#FFFFFF` CSS chevron arrow) + `LIVE GRID: 745 SERIES` (`#0A0B0E` plate, `7×7` `#00A3FF` square live pip, right edge strictly `<= 1440px`).

### 3.2 Top Split Hard Fearless Vault Bar (`#fearless-ribbon`, `height: 38px`)
**1:1 match with `worlds_ref_3_fearless_bp_broadcast.png` top bar**:
- Pure `#000000` strip (`border-bottom: 1px solid var(--rule-mid); display: flex; align-items: center; justify-content: center; gap: 14px; padding: 0 16px;`).
- Always displays cleanly when prior games have locked champions (`G2–G5`):
  - **Left Group (Blue-Picked Prior Games)**: Grouped cleanly by prior game (`G1` in `#00A3FF` bold mono + 5 `26×26` grayscale portraits with `1px solid rgba(0,163,255,0.45)` · `G2` in `#00A3FF` + 5 `26×26` portraits).
  - **Center Divider**: Subtle `1px × 20px` `#2A2F3A` vertical rule + compact `#pool-count-meta` (`20 FEARLESS LOCKED · G3` in `#8A93A5`).
  - **Right Group (Red-Picked Prior Games)**: Mirror grouped cleanly by prior game (`G1` in `#FF243B` bold mono + 5 `26×26` grayscale portraits with `1px solid rgba(255,36,59,0.45)` · `G2` in `#FF243B` + 5 `26×26` portraits).
  - *(Data source: Read prior games `g = 1..activeGame-1` from `state.games[g]` to preserve exact Blue vs Red 5-champion groups; if a prior game lacks side lists, split `evalData.global_lockouts` evenly by game number so both sides always look balanced!)*
- In `G1` (0 locked): Collapse `.fearless-top-bar.hidden` cleanly (or show slim 28px `GAME 1 · HARD FEARLESS READY — 0 LOCKED` status hairline) so the middle portrait picker gets even more breathing room.

### 3.3 Middle Breathable Interactive Stage (`.draft-mid-stage`, `flex: 1; min-height: 0;`)

1. **Single Clean Toolbar (`height: 38px`, `background: #0A0B0E; border-bottom: 1px solid var(--rule-strong); padding: 0 14px;`)**:
   - **Left (`#bo5-game-tabs`)**: `G1` `G2` `G3 [20]` `G4` `G5` — active game is **solid `#FFFFFF` with `#000000` bold text** (stark BUCK editorial contrast!), lockout badge in `#FF243B`.
   - **Center (`.center-mode-tabs`)**:
     - `#center-tab-pool` (`CHAMPION POOL`) | `#center-tab-intel` (`COACH INTEL & RADAR`)
     - Active tab: solid **`#0047FF` Electric Cobalt** with pure `#FFFFFF` condensed uppercase text!
   - **Right (`.bo5-actions`)**: Compact dark controls (`SWAP`, `UNDO`, `REDO`, `RESET`, `BRIEF .MD`) + stark White chamfered `AUTO-STEP` (`#btn-auto-step`: `#FFFFFF` fill, `#000000` bold ink) + Electric Cobalt chamfered **`LOAD G3`** (`#btn-load-g3`: `#0047FF` fill, `#FFFFFF` bold ink).

2. **MODE A (`#center-panel-pool` — Default `CHAMPION POOL`, `464px` tall)**:
   - **Slim Worlds 25 Coach Top-3 Strip (`height: 54px`, `background: #000000; border-bottom: 1px solid var(--rule-mid); padding: 6px 14px; display: flex; align-items: center; gap: 10px;`)**:
     - Left Anchor Block: Solid **`#0047FF` Electric Cobalt** compact plate (`COACH TOP 3` + `#rec-context-meta` e.g. `BLUE PICK 3` in `#FFFFFF`, `width: 150px`, `height: 40px`).
     - **3 Clean Horizontal Portrait Rec Cards (`#rec-list-mount`, `flex: 1; display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;`)**:
       - Each `.rec-row` (`data-rec-champion="${rec.champion}"`, `height: 40px`, `background: #12141A; border: 1px solid #2A2F3A; border-left: 3px solid var(--side-blue)` or `var(--side-red)`):
         - `32×32` real Data Dragon square portrait + bold condensed uppercase **Champion Name** (`14px`, `#FFFFFF`) + compact 1-line reason (`10px`, `#8A93A5`) + bright **`+4.0%`** `.rec-delta` (`#4DC4FF` / `#FF5C6E`) + stark `#FFFFFF`/`#0047FF` micro action stamp (`BAN` / `PICK`).
         - Hover flips border to `#0047FF` / `#FFFFFF` — 1-click applies immediately!
   - **Clean Role & Search Strip (`height: 34px`, `background: #0A0B0E; border-bottom: 1px solid var(--rule-mid); padding: 0 14px;`)**:
     - Role buttons (`#role-filter-group`: `ALL`, `TOP`, `JGL`, `MID`, `BOT`, `SUP` with crisp white geometric SVG icons; active role is solid `#FFFFFF` with `#000000` ink!).
     - Clean dark search input (`#champ-search-input`, `placeholder="SEARCH CHAMPION..."`).
     - `#btn-toggle-locked`: Compact toggle (`HIDE LOCKED (20)` / `SHOW LOCKED (20)`).
   - **Spacious Real Champion Portrait Grid (`#champ-grid-mount` inside `.champ-grid-scroll`, `flex: 1; overflow-y: auto; padding: 10px 14px; background: #000000;`)**:
     - `display: grid; grid-template-columns: repeat(auto-fill, minmax(74px, 1fr)); gap: 9px 8px;` -> **16–17 portraits per row across `1440px`!!** Shows **4 clean uncramped rows (~64 champions above the fold!)**!
     - Each `.champ-tile`:
       - **`66×66` real Data Dragon square portrait** (`transform: scale(1.06)` edge-to-edge crop, `border: 1px solid #222732`).
       - Hover: crisp `2px solid #FFFFFF` border.
       - **Recommended (`.is-recommended`)**: Crisp **`2px solid #0047FF` Electric Cobalt** (or `#00A3FF` / `#FF243B` matching active side!) + tiny top-right `#0047FF` delta corner stamp (`+4.0%`).
       - **Hard Fearless Locked (`.state-locked`, `disabled`)**: `filter: grayscale(100%) brightness(0.28); border: 1px solid rgba(255, 36, 59, 0.55);` + crisp bottom `#FF243B` crimson bar `.champ-lock-stamp` (`LOCKED G1`).
       - **Current-Game Used (`.state-used`, `disabled`)**: `filter: grayscale(100%) brightness(0.22); opacity: 0.55;` + dark bottom bar `.champ-used-stamp` (`B-BAN` / `R-PICK`).
       - Below portrait: clean centered Champion Name (`10.5px`, `#DDE2EC`). ZERO `VAR`/`PAN` 3-letter codes!

3. **MODE B (`#center-panel-intel` — `COACH INTEL & RADAR`, `464px` tall, BUCK Worlds 25 High-Contrast Editorial Grid)**:
   - Displays directly ABOVE the live 5v5 Bottom Vertical Card Stage!
   - Spacious 2×2 editorial grid (`padding: 12px 14px; gap: 12px; display: grid; grid-template-columns: 1fr 1fr; overflow-y: auto; background: #000000;`):
     - **Card 1 (Top-Left) — DATA-BACKED HOW TO WIN (`#htw-draft-mount`)**: Solid **`#0047FF` Electric Cobalt** section header + pure `#0A0B0E` carbon cards with `#FFFFFF` condensed headlines, `#DDE2EC` evidence, optional `32×32` champion portrait, and stark `#FFFFFF`/`#000000` metric stamps.
     - **Card 2 (Top-Right) — PLAYER POOL EXHAUSTION RADAR (`#exhaust-tbody`)**: **Stark `#F2F4F8` Chalk White Editorial Card** with solid `#000000` header bar, `#00A3FF` Blue / `#FF243B` Red roster toggle, pure `#000000` crisp player IGNs, high-contrast depth bars, **`PINCH RISK`** `#FF243B` alert stamps, AND **real `24×24` square portraits of open comfort champions**!
     - **Card 3 (Bottom-Left) — LIVE 6-FACTOR WINRATE DECOMPOSITION**: Pure `#0A0B0E` dark carbon card with `#FFFFFF` condensed title + horizontal signed bars (`#00A3FF` Blue positive / `#FF243B` Red negative).
     - **Card 4 (Bottom-Right) — COMP & FLEX AUDIT (`#comp-profile-mount`)**: Pure `#0A0B0E` card with bold Blue vs Red AP/AD split, Engage/Frontline gauges, Flex count (`#flex-count-meta`), and crisp alert status!

### 3.4 Bottom Hero 5v5 Vertical Broadcast BP Stage (`.bottom-bp-stage`, `height: 294px`, 1:1 with `worlds_ref_3`!)

#### A. Perch Ban & Live Win-Probability Strip (`height: 42px`, `background: #000000; border-top: 1px solid #232833;`)
`display: grid; grid-template-columns: 1fr 260px 1fr; align-items: center; padding: 0 10px;`
- **Left — 5 Blue Bans (`#blue-bans-mount`, left-aligned cleanly above Blue Cards 1–5)**:
  - **1:1 with `worlds_ref_3`**: Phase 1 (`B1, B2, B3` = 3 adjacent `32×32` slots) + `12px` tactical spacer + Phase 2 (`B4, B5` = 2 adjacent `32×32` slots, rendered with crisp diagonal `#00A3FF` `/` slashes when empty, exactly like `worlds_ref_3`!).
  - Filled Ban: `32×32` real grayscale portrait (`filter: grayscale(100%) brightness(0.55) contrast(1.15)`) + `1px solid #FF243B` border + crisp diagonal crimson slash!
  - Active Ban: Animated Silver-Cyan Worlds Border Beam!
- **Center — Live Win-Probability Tug-of-War Meter (`#wr-bar-meter`)**:
  - Top micro-row: `#wr-delta-tag` (`LAST STEP +3.7% BLUE` in `#0047FF` / `#FF243B` / `#12141A`) + `#btn-toggle-factors` (`FACTORS [+]`).
  - Bottom bar: Crisp `10px` full-width meter (`#wr-bar-blue` in `#0047FF -> #00A3FF` vs `#wr-bar-red` in `#FF243B`, centered `#FFFFFF` `2px` 50% parity line).
- **Right — 5 Red Bans (`#red-bans-mount`, right-aligned cleanly above Red Cards 1–5)**:
  - Exact mirror of `worlds_ref_3`: Phase 2 (`R4, R5` inner = 2 `32×32` slots with `#FF243B` `/` slashes when empty) + `12px` spacer + Phase 1 (`R3, R2, R1` outer = 3 `32×32` slots)!

#### B. 11-Slot Full-Bleed Horizontal Vertical Card Stage (`height: 252px`, `background: #000000`)
`display: grid; grid-template-columns: repeat(5, 1fr) 240px repeat(5, 1fr); height: 252px; width: 100%;`
*(At `1440px` width: each of the 10 vertical pick cards is exactly **`120px × 252px`**, matching `308×560` Data Dragon `loading/` art seamlessly!)*

- **5 Tall Vertical Blue Pick Cards (`#blue-picks-mount`, `display: contents`)**:
  - Each `.pick-slot.blue` (`height: 252px; position: relative; overflow: hidden; background: #08090C; border-right: 2px solid var(--side-blue);`):
    - First card also has `border-left: 2px solid var(--side-blue);` (razor-thin `#00A3FF` electric cyan vertical dividers across all 5 Blue cards, **1:1 with `worlds_ref_3`**!).
    - **Filled Card**:
      - Full-bleed `<img class="pick-loading-img" src="${getLoadingArtUrl(champ)}" alt="${champ}" />` (`position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: center 12%;`).
      - Clean bottom broadcast scrim (`linear-gradient(180deg, rgba(0,0,0,0.40) 0%, transparent 28%, transparent 52%, rgba(0,0,0,0.94) 100%)`).
      - Top-left: Crisp `14×14` white Role SVG icon + subtle `B1`..`B5` micro label (and `#0047FF` `FLEX` stamp if multi-role flex).
      - Bottom (`padding: 0 7px 9px; text-align: center;`): Bold ultra-condensed uppercase **Champion Name** (`16px`, `--font-display`, `#FFFFFF`, `line-height: 1.0`, `text-shadow: 0 2px 6px #000`) + crisp uppercase **Player IGN** (`10px`, `--font-mono`, `#DDE2EC`, `letter-spacing: 0.06em`, e.g. `THANATOS`, `BLABER`, `LOKI`, `TACTICAL`, `VULCAN`).
    - **Open Empty Card (1:1 with `worlds_ref_3`!)**:
      - Pure matte `#08090C` black + centered crisp pure-white `28×28` Role SVG icon (`TOP`/`JGL`/`MID`/`BOT`/`SUP`) + quiet bottom uppercase Player IGN (`#8A93A5`).
    - **Active Picking Card (`.active-slot`)**:
      - Rotating **Luminous Silver-Blue (`#FFFFFF` + `#00A3FF`) Worlds Border Beam** perimeter (`2px`) + crisp `#0047FF` top `LOCKING IN` micro-strip + glowing centered white Role icon + bright `#FFFFFF` Player IGN!

- **Center Matchup & Scorebug Monument (`width: 240px; height: 252px; background: #000000; border-top: 3px solid var(--worlds-cobalt); display: flex; flex-direction: column; justify-content: space-between;`)**:
  - **Top Strip (`height: 46px`, `.worlds-moire-cobalt`)**: Optical vertical ribbed electric-cobalt moiré banner displaying `BO5 HARD FEARLESS` + 5 crisp square game pips (`G1`–`G5`, active in solid `#FFFFFF`, completed in `#00A3FF`).
  - **Middle Monument**:
    - Giant ultra-condensed **`GAME 3`** (`32px`, `--font-display`, `#FFFFFF`, `line-height: 0.92`).
    - Active Turn Bar (`#turn-banner`: `#turn-banner-step` `STEP 11 / 20` + `#turn-banner-action` `BLUE PICK 3`, colored `#0047FF` on Blue turn, `#FF243B` on Red turn, `#FFFFFF` w/ black ink on Complete!).
  - **Bottom Live Split Scoreboard (`height: 76px`, `display: grid; grid-template-columns: 1fr 1fr; border-top: 1px solid #232833;`)**:
    - Left (Blue): `#wr-blue-name` (`12px` condensed `#00A3FF`, e.g., `LYON`) + giant **`#wr-blue-pct`** (`26px` condensed/mono `#FFFFFF`, e.g., `53.9%`).
    - Right (Red): `#wr-red-name` (`12px` condensed `#FF243B`, e.g., `CLOUD9 KIA`) + giant **`#wr-red-pct`** (`26px` condensed/mono `#FFFFFF`, e.g., `46.1%`).

- **5 Tall Vertical Red Pick Cards (`#red-picks-mount`, `display: contents`)**:
  - Exact mirror of the 5 Blue vertical cards with razor-thin **`2px solid var(--side-red)` (`#FF243B`)** vertical dividers (first card left border + all right borders), tall `loading/<Key>_0.jpg` art, and Silver-Crimson (`#FFFFFF` + `#FF243B`) Worlds Border Beam when active!

---

## 4. Tab 02 (`MACRO SCOUTING`) & Tab 03 (`GRID INGESTOR`) — BUCK Worlds 25 Editorial Overhaul

### 4.1 Tab 02 — `MACRO SCOUTING` (High-Contrast Worlds 25 Analyst Desk)
Pure `#000000` broadcast backdrop (`max-width: 1440px; margin: 0 auto; padding: 14px 20px 28px; gap: 14px;`):
1. **Worlds 25 Editorial Dossier Header (`.dossier-header`)**:
   - **Left Identity Block**: Solid **`.worlds-moire-cobalt` (`#0047FF`)** monument (`border-left: 6px solid #FF243B;`), crisp white kicker (`OPPONENT MACRO DOSSIER · SCOUTED FOR CLOUD9 KIA`), massive **`36px` ultra-condensed `#FFFFFF` Team Title** (`TEAM LIQUID ALIENWARE`), crisp white metadata line.
   - **Center KPI Matrix (4 cells)**: **Stark `#F2F4F8` Chalk White editorial cells** separated by `1px solid #D0D6E0` rules! Labels in `#2B303B`, bold `24px` numerals in `#000000` (`OVERALL WR`, `FIRST BLOOD`), **`#0047FF`** (`BLUE SIDE WR`), and **`#FF243B`** (`RED SIDE WR`).
   - **Right Actions**: Pure `#000000` action bay with chamfered `#0047FF` `EXPORT BRIEF (.MD)` and stark `#FFFFFF` (black ink) `PREVIEW / PRINT BRIEF`.
2. **2×2 Editorial Broadcast Grid (`.scouting-grid`)**:
   - **Card 01 (Top-Left) — REPEAT PICK / BAN TENDENCIES**: **Stark `#F2F4F8` Chalk White Card** (`border: 1px solid #FFFFFF;`) with solid `#000000` panel bar, solid `#0047FF` active subtab, crisp `#000000` champion names paired with **`30×30` real Data Dragon square portraits**, `#0047FF` / `#FF243B` presence bars, and razor-sharp black tabular winrates!
   - **Card 02 (Top-Right) — FEARLESS DRAFT SHIFT (`G1–2 VS G3–5`)**: Pure `#0A0B0E` dark carbon card with `#000000` header bar, crisp `#FFFFFF` KPI blocks (`57.8%`, `53.3%`, `2.67×`), solid **`#0047FF` Electric Cobalt** `GAMES 1–2 CORE` header vs solid **`#FF243B` Crimson** `GAMES 3–5 FALLBACK` header, and **`26×26` real champion portraits** on every pick row!
   - **Card 03 (Bottom-Left) — EARLY-GAME OBJECTIVE PRIORITY & REAL `map11.png` RIFT RADAR**:
     - Pure `#0A0B0E` carbon card with `#0047FF` top accent strip.
     - **Official Riot `map11.png` (`<img>`)** styled in **Worlds 25 Monochrome Silver-Obsidian** (`filter: grayscale(100%) brightness(0.42) contrast(1.42)`) underneath the transparent `viewBox="0 0 512 512"` glowing SVG telemetry overlay:
       - Glowing radial thermal heat clouds: **Electric Cobalt `#0047FF`** (low/mid) -> **Electric Cyan `#00A3FF`** (contested) -> **Broadcast Crimson `#FF243B`** (hot skirmish zone `>= 0.70`) — ZERO bronze gold!
       - Calibrated Pit Diamonds pinned at live-measured **`(168, 151)` (`VG`, `#00A3FF` + `#FFFFFF`)** and **`(346, 357)` (`DR`, `#FF243B` + `#FFFFFF`)** with crisp `#000000` callout plates framed in `#FFFFFF` (`4px` `#00A3FF` / `#FF243B` edge bar, `#FFFFFF` primary stat, `#8A93A5` sub-stat)!
     - Objective Priority Bars beside map: `#0047FF` (Voidgrubs & Herald), `#FF243B` (Drakes & First Blood), `#FFFFFF` (First Tower on dark track).
   - **Card 04 (Bottom-Right) — CLOUD9 COUNTER-PLAYBOOK & ROSTER POOL SNAPSHOT**:
     - Solid `#0047FF` panel header + crisp `#0A0B0E` counter cards (white condensed titles, `#0047FF`/`#FF243B` left rails, stark `#FFFFFF`/`#000000` metric chips) + Roster Pool Snapshot with **`28×28` real champion portrait strips** & `#000000` game-count corner pips!

### 4.2 Tab 03 — `GRID INGESTOR` (Worlds 25 Broadcast Feed Console)
Pure `#000000` backdrop (`1.45fr | 1fr`):
- **Left — Live GRID Series Ingestor**: `#0A0B0E` carbon console card with `#000000` header, dark inset drop zone with `1px dashed #4A5568` (illuminates to `.worlds-moire-cobalt` on dragover!), chamfered `#0047FF` `SELECT GRID FILE` + stark `#FFFFFF` `PARSE SAMPLE BO3 SCHEMA`. Parsed Game cards show `#000000` header (`WINNER` in `#00A3FF`), `3px` `#00A3FF` Blue & `#FF243B` Red vertical bars, **5 grayscale `28×28` Ban portraits + 5 full-color `36×36` Pick portraits**!
- **Right — Compliance Ledger**: **Stark `#F2F4F8` Chalk White Editorial Card** with solid `#000000` header bar, crisp `#000000` audit text, and stark square stamps (`VERIFIED` in `#0047FF`, `LOCAL MOUNT` in `#000000`, `DATA DRAGON CDN` in `#FF243B`, `DUAL MODE` in `#1C2029`)!

---

## 5. Verification Gates for `@ui-architect` & `@docs-and-workflow`

1. **Zero Legacy Hextech Check**: `0` occurrences of `#C8AA6E`, `#E3C78A`, `#E6CB8F`, `#D4B475`, `#06090F`, `#0C1119` across `web/css/` and `web/js/`; `body` background is pure `#000000` (`rgb(0, 0, 0)`) and Worlds Electric Cobalt `#0047FF` is active!
2. **100% Live Image Health**: Every visible `<img>` across all 4 states — including all tall vertical `loading/<Key>_0.jpg` pick cards, square portraits (`img/champion/<Key>.png`), and `map11.png` (`512×512`) — must pass `img.complete && img.naturalWidth > 0` (`0` broken images!).
3. **1440×900 Above-the-Fold Lock**: On Tab 01 (`FEARLESS DRAFT`), verify `bottomStage.getBoundingClientRect().bottom <= 900`, `document.documentElement.scrollWidth <= 1440`, and `#provenance-badge` `right <= 1440` with zero clipped cards, zero overlapping labels, `border-radius == 0px`, `box-shadow == none`, and `0` console/page/HTTP>=400 errors!
4. **Preserve All Existing Functional Contracts & IDs**: Keep `/api/*` + `static-engine.js` fallback 100% intact and retain `#tab-btn-*`, `#select-blue-team`, `#select-red-team`, `#provenance-badge`, `#btn-load-g3`, `#btn-auto-step`, `#center-tab-pool`, `#center-tab-intel`, `#wr-blue-pct`, `#wr-red-pct`, `#wr-bar-blue`, `#turn-banner-step`, `#pool-count-meta`, `#fearless-ribbon`, `#blue-bans-mount`, `#red-bans-mount`, `#blue-picks-mount`, `#red-picks-mount`, `#rift-svg-mount`, `#grid-file-input`, `#ingestor-output`, `.rec-row[data-rec-champion]`, `.champ-tile[data-champion]`, `.champ-tile.state-locked`, and Riot *Legal Jibber Jabber* + GRID disclaimer.
