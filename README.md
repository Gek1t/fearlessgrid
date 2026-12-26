# FearlessGrid

**Hard Fearless BO5 Draft Organizer, Live Win-Probability Engine, and Automated Macro Scouting Terminal for League of Legends.**

Built for **Sky's The Limit 2026 — Cloud9 x JetBrains Hackathon** (Category 2: League of Legends — Macro Scouting & Draft Management System; also submitted for the **$1,000 Best AI-Powered Workflow Story** bonus prize — see [AI_SHOWCASE.md](AI_SHOWCASE.md)).

- **Live Static Demo (GitHub Pages):** `https://gek1t.github.io/fearlessgrid/` *(runs client-side on a license-clean synthetic demo bundle; clone the official GRID starter repo locally for full 745-series live telemetry)*
- **Zero External Dependencies:** Pure Python 3.14 standard library (`compression.zstd`, `http.server`, `unittest`) + vanilla ES modules + zero-build Worlds 25 broadcast CSS (`web/css/worlds25.css`). No `pip install` or `npm install` required to run the server or test suite.
- **License-First Data & Asset Isolation:** Zero raw GRID `.jsonl.zst` files, zero `meta/*.csv` extracts, zero reconstructible caches, and zero local Riot or team image binaries are committed to this repository. Tall vertical champion loading art (`308×560`), centered splashes, square portraits, official Summoner's Rift `map11.png` (`ddragon.leagueoflegends.com` `16.24.1`), and all 44 live team emblems (`static.lolesports.com/teams/...`, with automatic original procedural geometric SVG crest fallback in `web/js/team-crests.js`) load strictly over HTTPS under Riot's *Legal Jibber Jabber* policy.

---

## Why FearlessGrid

Under **Hard Fearless Draft** rules, every champion picked by either team in Games 1 through *k-1* is permanently locked out for the rest of the series (`10` locked in Game 2, `20` in Game 3, `30` in Game 4, `40` in Game 5). Across the official 2025–2026 GRID League of Legends corpus, **556 of 556** valid multi-game series (`100%`) follow Hard Fearless rules, and **307** series reach Game 3 or deeper (`76` reach Game 4+, `30` reach Game 5).

Most draft tools still model each game in isolation. FearlessGrid puts the coaching desk on an uncluttered **Worlds 25 / Pro Bottom-Row 5v5 Broadcast Desk** across three tabs:

1. **`DRAFT`** — Exact `1440×900` broadcast monitor layout with a collapsed 2-bar header: top split Blue-Left / Red-Right **Hard Fearless Vault** (`20` enlarged `36px` prior-game grayscale portraits flanking the fused `G1..G5` game switcher on one `48px` dark bar), single clean workspace bar (`CHAMPION SELECT` / `COACH INTEL`, role filters, search, `AUTO-STEP`, `LOAD G3`, and `⋯` overflow popover), dominant 8-column `82×82` borderless champion portraits on a brushed platinum-silver arena studio canvas beside a full-bleed TV **Coach Spotlight** featuring a wide cinematic `centered/` splash banner (`LOCK IN <CHAMP>` + 2 runner-ups), 1-click **`COACH INTEL`** editorial spread (`HOW TO WIN` + diverging 6-factor bars + elevated `ROSTER POOL DEPTH` with open comfort portraits + obsidian `COMP INTEGRITY` bar), and a **1:1 S16 Worlds 2026 Finals 5v5 Broadcast Lower-Third** — flush outer `#000000` `5+5` ban trays (`36px` dimmed portraits with `1px` crisp white diagonal slashes, zero `BLUE BANS`/`RED BANS` clutter) on a transparent perch strip above a continuous `5px` top win-probability line (no roof chimney) and 11 full-bleed slots: `5` tall Blue pick cards with rotated 90° vertical Player IGNs + bottom role icons, an expanding `.pick-card.expanded` spotlight card displaying live on-art `FEARLESS PB%` / `PICK` / `W-L` telemetry, and liquid volumetric radial edge glow on the active pick slot | pure `#000000` Center Matchup Block (`BLUE SIDE ◀ RED SIDE`, BO5 score boxes, live Riot CDN team logos, condensed tricodes, `53.9% · 46.1%`) | `5` tall Red pick cards.
2. **`SCOUTING`** — Cinematic Worlds 25 analyst desk: `132px` splash-backed cobalt-obsidian masthead pairing the opponent's live `72×72` official team logo with elevated white KPIs, left monochrome-silver official **`map11.png` Rift Telemetry** radar with glowing electric cobalt/cyan/crimson First-14m thermal heat and calibrated `VG` `(168, 151)` / `DR` `(346, 357)` pits above borderless objective bars, right open editorial switcher (`FEARLESS SHIFT` | `CHAMPION TENDENCIES` | `COUNTER-PLAYBOOK`) with real champion portraits and a bright `#FFFFFF` editorial counter-imperative strip, plus 1-click **Pre-Match Tactical Brief (.md)** export + print sheet.
3. **`MATCH FEED`** — Full-width horizontal broadcast timeline: bright `#FFFFFF` Worlds 26 architectural ingest bar (inline drop strip accepting real `.jsonl.zst` / `.jsonl` / `.json` feeds via local `server.py`, solid `#0047FF` `SELECT FILE` + `#000000` `LOAD SAMPLE SERIES`, and concise dark-slate GRID/CDN isolation colophon) above elevated horizontal `GAME 1` / `GAME 2` / `GAME 3` broadcast strips featuring live `36×36` team logos, `48×48` grayscale Ban and vivid Pick portraits, and right-edge winner plates.

---

## Visual Overview (`1440×900` Worlds 25 Pro Broadcast Desk)

| View | Screenshot |
|---|---|
| **DRAFT — Bottom-Row 5v5 Vertical Loading Stage & Focal Call** | ![Game 3 Hard Fearless Draft](docs/screenshots/01_fearless_draft_g3.png) |
| **DRAFT — 1-Click Coach Intel & Chalk Roster Pool Depth** | ![Coach Intel and Pool Exhaustion Radar](docs/screenshots/02_coach_intel_radar.png) |
| **SCOUTING — Worlds 25 Editorial Dossier & `map11.png` Rift Radar** | ![Macro Scouting and Rift Radar](docs/screenshots/03_macro_scouting_rift.png) |
| **MATCH FEED — Local `.jsonl.zst` Broadcast Portrait Timelines** | ![Live GRID Series Ingestor](docs/screenshots/04_grid_ingestor.png) |

Design discipline (full specification in [docs/WORLDS_DESIGN_SPEC.md](docs/WORLDS_DESIGN_SPEC.md)): built around Riot Games' **Worlds 25/26 Arena Broadcast** aesthetic — brushed platinum-silver stadium studio canvas (`#E8EEF6` with subtle volumetric cobalt-ice sheen, zero Swiss graph paper), metallic chrome specular bezels & elevated depth, high-voltage Riot Electric Cobalt (`#0047FF`–`#00C2FF`, strictly `<= 1` visible optical moiré accent per tab), grounded translucent obsidian Bottom-Row 5v5 Broadcast Lower-Third (`rgba(9, 12, 18, 0.96)` with glowing `#00A8FF`/`#FF243B` lane dividers), strict **`border-radius: 0px`** (zero rounded AI-SaaS pills), zero monospace UI clutter, zero external font CDNs, live official Riot Data Dragon `16.24.1` `loading/` art (`173/173` HTTP `200`), centered splashes, portraits, & `map11.png`, plus all 44 live official team logos (`static.lolesports.com/teams/...` with automatic procedural SVG fallback; zero local image binaries committed to Git).

---

## Verified GRID Corpus Metrics (`mode: "live_grid_745"`)

Measured locally against the official `cloud9esports/stl-hackathon-2026-grid-starter` LoL dataset (`2025-01-15` to `2026-10-12`, 20 events across LCK, LEC, LTA North/South/Cross-Conference 2025, and LCS/LEC 2026; 28 patches `15.1`–`16.17`):

| Metric | Verified Value |
|---|---|
| LoL `.jsonl.zst` files scanned | **745** (`728` valid series, `17` GRID-invalidated skipped) |
| Valid finished games | **1,697** (exact parity with `meta/games.csv`) |
| Hard Fearless multi-game series | **556 / 556** (`307` G3+, `76` G4+, `30` G5) |
| Active teams / players / champions | **44** teams (`TBD-1` filtered) · **282** players · **156** champions |
| Full-corpus streaming ingest time | **5.70 s** (Python 3.14 `compression.zstd`, 16 workers, 1.37 MB gitignored cache) |
| Global side win rates | Blue **52.68%** · Red **47.32%** (avg duration `1,978 s`) |
| Global First-14m baselines | `1.95` Voidgrubs/team · `0.79` Early Drakes · `2.90` Kills |
| Empirical pair tables (`games >= 4`) | **2,104** champion synergy pairs · **501** role counter pairs |

### Selected Verified Team Profiles

| Team | Series / Games | Overall WR | Blue / Red Split | G1–2 vs. G3–5 WR | Active 5-Role Roster (Inferred) |
|---|---:|---:|---:|---:|---|
| **Cloud9 Kia** (`47351`) | 53 / 142 | **63.4%** | 72.5% (50–19) / 54.8% (40–33) | 66.3% → 56.8% | Thanatos / Blaber / Loki / Tactical / Vulcan |
| **Team Liquid Alienware** (`47363`) | 46 / 113 | **56.6%** | 60.3% (41–27) / 51.1% (23–22) | 57.8% → 53.3% | Morgan / Josedeodo / Quid / Yeon / CoreJJ |
| **LYON** (`54198`) | 37 / 94 | **56.4%** | 54.8% (34–28) / 59.4% (19–13) | 55.2% → 59.3% | Dhokla / Inspired / Saint / Berserker / Isles |
| **FlyQuest** (`340`) | 44 / 113 | **66.4%** | — | — | Gakgos / Gryffinn / Quad / Massu / Cryogen |
| **Gen.G Esports** (`47558`) | 42 / 115 | **74.8%** | — | — | Kiin / Canyon / Chovy / Ruler / Duro |
| **G2 Esports** (`47380`) | 55 / 117 | **69.2%** | — | — | BrokenBlade / SkewMond / Caps / Hans Sama / Labrov |
| **T1** (`47494`) | 40 / 108 | **63.9%** | — | — | Doran / Oner / Faker / Gumayusi / Keria |

---

## Quickstart

### 1. Sparse-Checkout the Official GRID LoL Data (Outside This Repo)

To comply with the proprietary Sky's The Limit 2026 Data License, **clone the data starter repository next to `fearlessgrid/`, never inside it**. Sparse checkout skips VALORANT files and pulls only `lol/` and `meta/`:

```bash
# Run from the parent directory containing fearlessgrid/
git clone --filter=blob:none --sparse https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git
cd stl-hackathon-2026-grid-starter
git sparse-checkout set lol meta
```

Expected sibling layout:

```text
workspace/
├── stl-hackathon-2026-grid-starter/   # Official GRID data (NEVER committed)
└── fearlessgrid/                      # This repository (source code only)
```

> **No GRID data locally?** `server.py` automatically starts in `mode: "demo_fallback"` using a lightweight synthetic dataset (`is_synthetic_fallback: true`) containing zero GRID IDs or match records.

### 2. Run in PyCharm 2026.3 (Tracked Run Configurations)

Open `fearlessgrid/` in **PyCharm 2026.3** (with a Python 3.14 interpreter for native `compression.zstd`). Two shared run configurations are committed under `.idea/runConfigurations/`:

- **`Run_FearlessGrid_Server`** — Runs `server.py --port 8765` with `PYTHONUNBUFFERED=1`. Open `http://127.0.0.1:8765/` in your browser.
- **`Run_Unit_Tests`** — Runs `unittest` discovery on `tests/` (`test_*.py -v`).

### 3. Run from the Command Line

```bash
# Start server against a sibling stl-hackathon-2026-grid-starter checkout
python server.py --port 8765 --data-dir ../stl-hackathon-2026-grid-starter

# Force a fresh full-corpus streaming rebuild (writes gitignored local_cache/scouting_bundle.json)
python server.py --port 8765 --data-dir ../stl-hackathon-2026-grid-starter --rebuild

# Run unit and integration test suite
python -m unittest discover -s tests -v

# Run headless Playwright E2E + Worlds Broadcast style & geometry audit (requires playwright + Edge)
python scripts/verify_ui.py --data-dir ../stl-hackathon-2026-grid-starter
```

---

## Verification & Test Results

| Suite | Command | Result |
|---|---|---|
| **GRID Ingestor & License Hygiene** | `python -m unittest tests.test_grid_ingestor -v` | **12/12 PASS** (`0.61 s`) — gitignore/license scan, zero raw GRID files, Rift zone math, scrambled-order role inference, fallback isolation, real C9 BO3/BO5, 2-session `2885343`, trailing session `2885349`, LCK/LEC bytes upload |
| **Fearless Solver, Winrate Model & HTTP API** | `python -m unittest tests.test_engines -v` | **10/10 PASS** (`0.79 s`) — 20-step sequence, `10/20/30/40` Hard Fearless lockouts, Undo/Redo, pinch detection, winrate bounds/monotonicity, live C9/TL scouting, `/api/*` smoke tests |
| **Combined Unit Suite** | `python -m unittest discover -s tests -v` | **22/22 PASS** (`1.78 s`) |
| **End-to-End Browser, Image-Health & Worlds 26 Audit** | `python scripts/verify_ui.py` | **99/99 PASS** (`17.4 s`, headless Edge `1440×900`): `web/css/swiss.css` deleted & `worlds25.css` active, `0` legacy bronze/navy hexes, `0` local image binaries in `web/`, brushed platinum-silver `.worlds-arena-bg` canvas (`rgb(232, 238, 246)`, `0` Swiss graph paper) + `<= 1` visible optical moiré per tab + transparent ban-perch strip (`rgba(0, 0, 0, 0)`, zero roof chimney, flush `5px` `.bp-top-progress` bar) above pure `#000000` S16 Finals 5v5 lower-third + Electric Cobalt active, live `static.lolesports.com` team logos verified across Topbar, pure `#000000` Center Matchup Block, Scouting Masthead (`1080px`, `TEAM LIQUID ALIENWARE` untruncated), and Match Feed (`9/9` logos), enlarged hero portraits (`36px` top Fearless Vault with fused `G1..G5` bar, `36px` outer bans with `1px` white slashes, `82px` champion picker), `0` redundant `BLUE BANS`/`RED BANS` text, `#btn-draft-more` popover, TV Coach Spotlight `1280px` `centered/` splash (`Ambessa` ban shifts Blue WR `50.4% → 54.1%`), 10-step mid-draft state (`4` S16 pick cards: `3` `308×560` `loading/` + `1` expanded `1280×720` `centered/` spotlight card rendering live `13.7% FEARLESS PB% · 6.8% PICK · 67W - 49L CAITLYN` on-art telemetry, `5/5` unique rotated vertical Blue & Red Player IGNs, volumetric active edge glow with `0` `PICKING` stickers, `bottomStage=876px <= 900px`), bright `#FFFFFF` Tab 2 Counter-Imperative strip & Tab 3 Match Feed masthead, Scouting (`map11.png` `512×512` + `47` thermal glows + all 3 tabs + `.md` brief `5,289` chars), live 3-game `.jsonl.zst` horizontal strips (`events_2885349_grid.jsonl.zst`), **`377/377` visible images loaded (`0` broken)**, `0` monospace UI fonts, `0` dashed borders, `0` Swiss `01..05` prefixes, `border-radius == 0px` across all visible boxes, `0` console/page/network errors |

---

## Repository Architecture

```text
fearlessgrid/
├── server.py                         # Zero-dependency ThreadingHTTPServer (/api/* + static web/)
├── engine/
│   ├── grid_ingestor.py              # Streaming compression.zstd parser, 2-pass role inference, fallback generator
│   ├── fearless_engine.py            # 20-step BO5 state machine, Hard Fearless lockouts, pinch/flex/comp auditors
│   ├── winrate_model.py              # 6-factor additive-to-logistic win probability + counterfactual Top-5 solver
│   └── scouting_engine.py            # Opponent dossiers, G1-2 vs G3-5 Fearless shift, Markdown brief exporter
├── web/
│   ├── index.html                    # 3-tab Worlds 25 Pro Broadcast Desk shell (DRAFT / SCOUTING / MATCH FEED)
│   ├── css/worlds25.css              # From-scratch Worlds 25/26 arena system (#E8EEF6 brushed silver, metallic bezels, 0px radius)
│   └── js/                           # ddragon.js, team-crests.js (44 live Riot CDN logos + SVG fallback), app.js, draft-view.js, scouting-view.js, rift-svg.js, static-engine.js
├── tests/
│   ├── test_grid_ingestor.py         # 12 ingestor, edge-case & license compliance tests
│   └── test_engines.py               # 10 solver, winrate, scouting & HTTP API tests
├── scripts/
│   └── verify_ui.py                  # Playwright E2E + 377-image health + S16 Finals & real-logo verifier (99 checks)
├── .idea/runConfigurations/          # Tracked PyCharm 2026.3 run configs (Server + Unit Tests)
├── docs/
│   ├── WORLDS_DESIGN_SPEC.md         # v3.0 BUCK Worlds 25 + TNC Worlds 24 + Bottom-Row 5v5 design spec
│   └── screenshots/                  # Verified 1440×900 captures (4 frames)
├── AI_SHOWCASE.md                    # $1,000 Best AI-Powered Workflow Story submission
├── DEVPOST_SUBMISSION.md             # Ready-to-paste Devpost form copy & 2:30 demo storyboard
├── .gitignore                        # Blocks *.zst, *.jsonl, meta/, lol/, val/, local_cache/
└── LICENSE                           # MIT License + GRID / Riot data notice
```

---

## License & Data Attribution

- **Source code:** Released under the [MIT License](LICENSE).
- **GRID & Riot Games Legal Jibber Jabber notice:** Match data is provided by GRID. FearlessGrid isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
- **Hackathon data & asset compliance:** No files from `cloud9esports/stl-hackathon-2026-grid-starter` (`.jsonl.zst`, `.jsonl`, `meta/*.csv`, `series.csv`), derived reconstructible caches (`local_cache/scouting_bundle.json`), or Riot image files are committed to or redistributed by this repository. Tall vertical champion loading art (`loading/`), square portraits, and `map11.png` load live from `ddragon.leagueoflegends.com` (`16.24.1`) with graceful offline fallback.
