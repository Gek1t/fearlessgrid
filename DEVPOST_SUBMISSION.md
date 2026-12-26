# FearlessGrid — Devpost Submission Packet

Ready-to-paste copy for **Sky's The Limit 2026 — Cloud9 x JetBrains Hackathon**.

---

## 1. Form Metadata Fields

- **Project Name:** `FearlessGrid`
- **Tagline (106 / 120 chars):** `Hard Fearless BO5 draft solver, live win-probability engine & macro scouting terminal on 745 GRID LoL feeds`
- **Primary Track / Category:** `Category 2 — League of Legends: Macro Scouting & Draft Management System`
- **Bonus Prize Entry:** `Best AI-Powered Workflow Story ($1,000)` — documented in `AI_SHOWCASE.md`
- **Built With:** `python-3.14`, `pycharm`, `jetbrains-air`, `grid-esports-data`, `riot-data-dragon`, `zstandard`, `javascript`, `svg`, `css3`, `html5`, `playwright`
- **Live Demo URL (Static Fallback Mode):** `https://gek1t.github.io/fearlessgrid/`
- **Repository URL:** `https://github.com/Gek1t/fearlessgrid` *(update if hosted under another handle)*
- **License:** `MIT` (source code only; zero raw GRID data committed or redistributed)

---

## 2. Project Story (Copy-Paste into Devpost "About the Project")

### Inspiration

Hard Fearless Draft changed best-of-five League of Legends from five isolated drafts into a single resource-depletion war. Across the 2025–2026 GRID pro dataset (`745` LoL series across LCK, LEC, LTA, and LCS), **556 of 556** valid multi-game series follow Hard Fearless rules, and **307** reach Game 3 or deeper (`76` reach Game 4+, `30` reach Game 5). Once 20 to 40 champions are permanently locked out across prior maps, a coach's hardest problem is no longer "what is strong on this patch?" — it is "which Phase 1 ban pinches the opponent's remaining comfort pool two games from now, and how much win probability does that move right now?"

We built **FearlessGrid** to give Cloud9 Kia's coaching staff a single, broadcast-grade tactical terminal that combines real-time Hard Fearless draft optimization with automated macro scouting grounded directly in GRID telemetry.

### What It Does

FearlessGrid runs as a zero-dependency local Python 3.14 server (`server.py` + `engine/`) paired with a **Worlds 25 / Pro Bottom-Row 5v5 Broadcast Desk** web interface (`web/`) — and ships a client-side static fallback (`static-engine.js`) so judges can test every workflow directly on GitHub Pages without installing anything.

1. **`DRAFT` — Pro Bottom-Row 5v5 Vertical Broadcast BP Stage & Live Win Probability**
   - Matches official S16 Worlds 2026 Finals Bottom-Row Fearless broadcast layout inside an exact `1440×900` frame with a collapsed 2-bar header: top split Blue-Left / Red-Right **Hard Fearless Vault** (`20` enlarged `36px` prior-game grayscale portraits flanking the fused `G1..G5` switcher on one `48px` bar), clean workspace bar (`CHAMPION SELECT` / `COACH INTEL`, role filters, search, `AUTO-STEP`, `LOAD G3`, plus a `⋯` overflow popover for Swap/Undo/Redo/Reset/Brief), dominant 8-column `82×82` borderless champion portraits on a brushed platinum-silver arena canvas beside a full-bleed TV **Coach Spotlight** (`centered/` splash art + `LOCK IN <CHAMP>` + 2 runner-ups), and a **1:1 S16 Worlds 2026 Finals 5v5 Lower-Third**: flush outer `#000000` `5+5` ban trays (`36px` dimmed portraits with `1px` crisp white diagonal slashes, zero `BLUE BANS`/`RED BANS` clutter) on a transparent perch strip directly above a continuous `5px` top win-probability line (no floating roof chimney) and 11 horizontal full-bleed slots — **5 tall Blue pick cards** with rotated 90° vertical Player IGNs + bottom role icons, an expanding `.pick-card.expanded` spotlight card overlaying live GRID `FEARLESS PB%` / `PICK` / `W-L` telemetry right onto centered splash art, and a liquid volumetric sapphire glow on the active pick slot | **pure `#000000` Center Matchup Block** (`BLUE SIDE ◀ RED SIDE`, white BO5 score boxes, live side-by-side Riot CDN team logos, condensed tricodes, and `53.9% · 46.1%`) | **5 tall Red pick cards**.
   - Enforces the exact 20-step pro tournament draft order (`BB1..RP5`) with side swaps, transactional Undo/Redo, automatic cross-game Hard Fearless global lockouts (`10 / 20 / 30 / 40` locked picks while prior bans unlock cleanly), and 1-click **`LOAD G3`** jump straight into a real Cloud9 Kia BO5 Game 3 state.
   - Clicking **`COACH INTEL`** flips the middle workspace (while keeping the live 5v5 vertical pick stage visible below!) into a clean broadcast spread: hairline-divided **How to Win** imperatives, bare 2×3 diverging **Win Probability Factors**, elevated **Roster Pool Depth** (showing each player's open comfort champion portraits and `PINCH RISK` alerts with live team logo toggles), and a sleek obsidian **Comp Integrity** strip.

2. **`SCOUTING` — Worlds 25 Arena Analyst Desk & Official `map11.png` Rift Telemetry**
   - Full-bleed `132px` splash-backed cobalt-obsidian masthead pairing each opponent's live `72×72` official team logo with elevated white giant KPIs across all **44** active teams in the GRID corpus.
   - Left `42%`: monochrome-silver official Summoner's Rift **`map11.png` (`512×512`)** radar beneath glowing electric cobalt/cyan/crimson First-14m thermal heat clouds and pixel-calibrated `(168, 151)` `VG` and `(346, 357)` `DR` pit nodes, directly above borderless objective bars (`VOIDGRUBS`, `EARLY DRAKES`, `HERALD`, `FIRST TOWER`).
   - Right `58%`: open editorial switcher (`FEARLESS SHIFT` | `CHAMPION TENDENCIES` | `COUNTER-PLAYBOOK`) with real champion portraits across G1–2 vs. G3–5 Fearless shift lists, ranked pick/ban tables, a bright `#FFFFFF` editorial counter-imperative strip, and Roster Pool signature strips — plus 1-click **Pre-Match Tactical Brief (`.md`)** export and print sheet.

3. **`MATCH FEED` — Full-Width Horizontal Broadcast `.jsonl.zst` Portrait Timeline**
   - Full-width bright `#FFFFFF` Worlds 26 architectural ingest bar (inline drop strip accepting `.jsonl.zst`, `.jsonl`, or `.json` GRID feeds via Python 3.14's built-in `compression.zstd`, solid `#0047FF` `SELECT FILE` + `#000000` `LOAD SAMPLE SERIES`, and quiet dark-slate GRID Isolation & Data Dragon CDN colophon) above elevated horizontal `GAME 1` / `GAME 2` / `GAME 3` broadcast strips featuring live `36×36` team logos, `48×48` grayscale Ban portraits, vivid Pick portraits, and right-edge winner plates.

### How We Built It

- **Streaming Ingestion (`engine/grid_ingestor.py`):** Uses Python 3.14's built-in `compression.zstd` across 16 worker processes to parse all **745** LoL `.jsonl.zst` files (up to ~1 GB uncompressed each) plus `meta/*.csv` in **5.70 seconds**, producing a gitignored `1.37 MB` `local_cache/scouting_bundle.json` cache with **100% parity** against `meta/games.csv` (`728` valid series, `1,697` valid finished games, `282` players, `156` champions, `2,104` synergy pairs, `501` role counter pairs).
- **Draft & Scouting Engines (`engine/fearless_engine.py`, `winrate_model.py`, `scouting_engine.py`):** Pure Python stdlib state machine, Empirical Bayes shrunk win-rate model (`_shrunk_wr` preventing 1–0 noise from dominating), exact minimum-cost role assignment, flex-role ambiguity scoring, and counterfactual action evaluation.
- **Zero-Dependency Server (`server.py`):** `ThreadingHTTPServer` exposing 7 JSON endpoints (`/api/health`, `/api/teams`, `/api/champions`, `/api/scout`, `/api/draft/evaluate`, `/api/draft/brief`, `/api/ingest/upload`) and serving `web/`.
- **Worlds 25/26 Pro Arena Broadcast UI (`web/` + `docs/WORLDS_DESIGN_SPEC.md` v3.0):** Vanilla ES modules (`web/js/ddragon.js` live-verified against Data Dragon `16.24.1`: `173/173` `HTTP 200` on tall vertical `loading/` cards, `173/173` portraits, `Fiddlesticks -> FiddleSticks` centered splash fallback, and `512×512` `map11.png`; plus `web/js/team-crests.js` wiring all `44/44` live Riot CDN team logos on `static.lolesports.com/teams/...` with automatic original geometric SVG crest fallback and zero image binaries committed to Git) paired with `web/css/worlds25.css` (brushed platinum-silver `.worlds-arena-bg` stadium canvas, metallic specular chrome bezels, luminous optical moiré capped strictly to `<= 1` per tab, grounded obsidian `rgba(9, 12, 18, 0.96)` Bottom-Row 5v5 Lower-Third with glowing `#00A8FF`/`#FF243B` lane dividers, zero monospace UI clutter, `border-radius: 0px`), zero third-party JS frameworks, and zero external font CDNs.
- **JetBrains Workflow:** Developed and debugged in **PyCharm 2026.3** (with tracked `.idea/runConfigurations/` for both `Run_FearlessGrid_Server` and `Run_Unit_Tests`) alongside **JetBrains Air** and contract-first multi-agent orchestration (full write-up in `AI_SHOWCASE.md`).

### Challenges We Ran Into

1. **Multi-session and trailing-feed quirks in real GRID files:** Five valid series (including two Cloud9 Kia matches such as `2885349`) ended with a trailing `grid-started-feed` empty fragment, and series `2885343` contained two sessions days apart. Parity checks against `meta/games.csv` caught every case and drove dedicated regression tests.
2. **2026 drake event co-emission:** In 2026 LCS/LEC feeds, `player-completed-slayDragon` fired alongside specific elemental drake events, initially inflating early drake stats until we added envelope-level deduplication.
3. **Unordered `players[]` arrays across 2026/LCK/LEC:** Positional `[TOP..SUP]` indexing broke on scrambled rosters and test accounts (`LECTest1` on G2). We replaced it with a 2-pass role inference solver combining Lane Quest Rewards, support items, jungle neutral kills, lane plates, champion priors, and player-majority consensus.
4. **Strict GRID license isolation:** We enforced a zero-leak boundary via `.gitignore`, an external sibling sparse checkout, automated `TestLicenseAndHygiene` checks, and a completely synthetic `demo_fallback` bundle for static GitHub Pages hosting.

### Accomplishments We're Proud Of

- **5.70-second full-corpus ingestion** of all 745 real LoL `.jsonl.zst` series using zero external Python packages.
- **22/22 unit and integration tests passing in 1.78s** covering Hard Fearless `10/20/30/40` invariants, real Cloud9 Kia BO3/BO5 feeds, multi-session edge cases, winrate monotonicity, and live HTTP API endpoints.
- **Automated Playwright E2E + 377-Image Health, Live-Logo & S16 Finals Broadcast Audit (`scripts/verify_ui.py`)** passing **99/99 checks** (`17.4 s`) — verifying `web/css/swiss.css` removed & `worlds25.css` active, `0` legacy bronze/navy hexes, `0` local image binaries in `web/`, brushed platinum-silver `.worlds-arena-bg` canvas (`rgb(232, 238, 246)`, `0` Swiss graph paper) + `<= 1` visible optical moiré per tab + transparent ban-perch strip (`rgba(0, 0, 0, 0)`, zero roof chimney, flush `5px` `.bp-top-progress` bar) above pure `#000000` S16 Finals 5v5 cards + Electric Cobalt active, live official `static.lolesports.com` team logos across Topbar, pure `#000000` Center Matchup Block, Scouting Masthead (`1080px`, `TEAM LIQUID ALIENWARE` untruncated), and Match Feed (`9/9` logos), enlarged hero portraits (`36px` top Fearless Vault with fused `G1..G5` bar, `36px` outer bans with `1px` white slashes, `82px` champion picker), `0` redundant `BLUE BANS`/`RED BANS` labels, `#btn-draft-more` popover, TV Coach Spotlight `1280px` `centered/` splash (`50.4% → 54.1%` live winrate update), 10-step mid-draft state (`4` S16 pick cards: `3` `308×560` `loading/` + `1` expanded `1280×720` `centered/` spotlight card showing live `13.7% FEARLESS PB% · 6.8% PICK · 67W - 49L CAITLYN` on-art telemetry, `5/5` unique rotated vertical Blue & Red Player IGNs, volumetric active edge glow with `0` `PICKING` stickers, `bottomStage=876px <= 900px`), bright `#FFFFFF` Tab 2 Counter-Imperative strip & Tab 3 Match Feed masthead, Scouting (`map11.png` `512×512` + `47` thermal glows + all 3 tabs + `.md` brief export `5,289` chars), live 3-game `.jsonl.zst` horizontal game strips (`events_2885349_grid.jsonl.zst`), **`377/377` visible images loaded (`0` broken)**, `0` monospace UI fonts, `0` dashed borders, `0` `01..05` prefixes, `border-radius: 0px` on all visible boxes, and `0` console, page, or network errors.

### What We Learned

- Reading `AGENTS.md` and `LICENSE.md` before writing code saved hours of rework and made license compliance testable instead of manual.
- Coaches do not trust black-box win-probability numbers; decomposing every prediction into six transparent deltas (side, baseline, mastery, synergy/counter, comp balance, Fearless fatigue) makes recommendations immediately actionable between games.

### What's Next

- Live LCU / tournament-realm WebSocket feed adapter for real-time scrim draft ingestion.
- Patch-window weighting controls (`last 30 days` vs. `full split`) and coach-editable champion tier overrides.

---

## 3. Methodology & Mathematical Transparency Write-Up

FearlessGrid's live win-probability model (`engine/winrate_model.py`) maps draft state $S_t$ at step $t \in [0, 20]$ into Blue-side win probability via an additive log-odds formulation:

$$P(\text{Blue Win} \mid S_t) = \sigma\!\left(\Delta_{\text{side}} + \Delta_{\text{team}} + \Delta_{\text{mastery}} + \Delta_{\text{pairs}} + \Delta_{\text{comp}} + \Delta_{\text{fearless}}\right)$$

clamped to `[5.0%, 95.0%]`, where every rate estimate uses Empirical Bayes shrinkage:

$$\widehat{\text{WR}} = \frac{w + p_0 \cdot m}{n + m}$$

so small-sample `1–0` picks never override proven comfort pools.

- **Side Selection Bias ($\Delta_{\text{side}}$):** Anchored to the real corpus Blue/Red baseline (`52.68%` vs. `47.32%`) blended with each team's shrunk side split (e.g., Team Liquid Alienware's `60.3%` Blue vs. `51.1%` Red `9.2%` gap).
- **Team Baseline Form ($\Delta_{\text{team}}$):** Shrunk historical win rate plus head-to-head series/game signal (e.g., Cloud9 Kia `14W–10L` vs. Team Liquid Alienware).
- **Champion & Roster Mastery ($\Delta_{\text{mastery}}$):** Combines global GRID champion win rate with player-specific role pool proficiency (`games`, `win_rate`) inferred across 282 players.
- **Synergy & Counters ($\Delta_{\text{pairs}}$):** Evaluated against the `2,104` observed same-team synergy pairs and `501` opposing role-matchup counter pairs (`games >= 4`).
- **Composition Balance ($\Delta_{\text{comp}}$):** Scores AP/AD damage balance, Engage, Frontline, Early/Mid/Late curve, and multi-lane Flex ambiguity.
- **Hard Fearless Pool Pressure ($\Delta_{\text{fearless}}$):** Tracks each unfilled role's remaining proven comfort pool after subtracting prior-game global lockouts (`10/20/30/40`) and current-game bans/picks, penalizing lanes squeezed to `<= 2` proven picks (`PINCH RISK`).
- **Counterfactual Top-5 Recommendations:** For each legal candidate champion at step $t$, the solver simulates applying the candidate ban or pick (evaluating opponent comfort loss + pinch induction for bans, and direct state delta for picks) and ranks the top five actions by expected `+Δ% WR`.

---

## 4. JetBrains Tools Used

- **PyCharm 2026.3** — Core Python 3.14 development, debugging `engine/` state transitions, running the 22-test `unittest` suite, and shipping tracked `.idea/runConfigurations/Run_FearlessGrid_Server.xml` and `.idea/runConfigurations/Run_Unit_Tests.xml` so judges can boot the server or test suite with one click.
- **JetBrains Air** — Installed alongside PyCharm 2026.3 on Windows as part of the AI-assisted multi-agent workflow documented in `AI_SHOWCASE.md`.

---

## 5. Category 2 Judge Question Alignment Matrix

| Cloud9 Judge Question | How FearlessGrid Answers It | Concrete Real GRID Example (`live_grid_745`) |
|---|---|---|
| **What pick/ban tendencies repeat most often for this opponent?** | `SCOUTING` -> `CHAMPION TENDENCIES` breaks down Top Picks, Phase-1 Priority, Target Bans Received, and Bans Issued on a Chalk White ranked sheet with real champion portraits, pick share, and win rate. | **Team Liquid Alienware** (`113` games): Rumble (`19g, 16.8% pick rate, 57.9% WR`), Renekton (`18g, 61.1% WR`), Xin Zhao (`18g, 44.4% WR`). |
| **How does the opponent's draft strategy shift in a Fearless Draft Game 3, 4, or 5?** | `SCOUTING` -> `FEARLESS SHIFT` compares Games 1–2 vs. Games 3–5 win rate, unique-champion expansion ratio, fatigue tier, and emerging picks with real portraits. | **TL**: `57.8%` WR in G1–2 (`83g, 82 unique`) → `53.3%` in G3–5 (`30g`, `-4.5%`, `2.67×` expansion, `RESILIENT`). **LYON**: `55.2%` G1–2 → `59.3%` G3–5 (`+4.0%`). **Cloud9 Kia**: `66.3%` G1–2 (`98g`) → `56.8%` G3–5 (`44g`). |
| **How does each pick/ban move live win probability and what should we do next?** | `DRAFT` updates the bottom live win-probability tug-of-war meter and Worlds 25 Matchup Monument on every step + Electric Cobalt Focal Call Card (`LOCK IN RECOMMENDATION` + 2 runner-ups) and 6-factor breakdown. | In real Cloud9 BO5 Game 3 (`grid_3000378_g3`, `20` locked), banning **Ambessa** (Thanatos `16g, 69% WR`) moves Blue WR from **`50.4%` → `54.1%` (`+3.7%`)**; in Game 4 (`30` locked), banning **Aatrox** yields **`+4.1%`** by pinching LYON Top to `2` proven picks. |
| **What are the opponent's side splits and early-game objective priorities?** | `SCOUTING` Chalk White Hero KPIs + `RIFT TELEMETRY` (First-14m Voidgrubs, Early Drakes, Herald, First Tower, lane plates, First Blood + monochrome `map11.png` Rift radar with glowing cobalt/cyan/crimson thermal overlay and calibrated `VG`/`DR` pits). | **TL** shows a **`9.2%` side gap** (`60.3%` Blue vs. `51.1%` Red), `2.00` Voidgrubs/g, `0.78` Early Drakes @14m, `66.4%` Herald, `67.3%` First Tower, `55.8%` First Blood. |
| **Can coaches hand this to players before stage / ingest a new scrim or match?** | 1-click **`EXPORT BRIEF`** downloads a structured Pre-Match Tactical Brief; `MATCH FEED` parses any uploaded `.jsonl.zst` / `.jsonl` / `.json` series into broadcast portrait game cards on the spot. | Exporting Cloud9 vs. TL generates `FearlessGrid_Brief_C9_vs_TL_G3.md` (`5,289` chars) with full tendencies, Fearless shift, and imperatives; uploading a real Cloud9 `.jsonl.zst` parses all 3 games (60 portraits) in under a second. |

---

## 6. Tight 2:30 Demo Video Storyboard

Total runtime: **2:30 (150 seconds)** — recorded at `1440×900`, crisp voiceover, zero filler.

| Timestamp | Screen / Action | Spoken Script (Concise) |
|---|---|---|
| **0:00–0:20** | **PyCharm 2026.3 -> Terminal / Browser Opening** — Show `.idea/runConfigurations/Run_FearlessGrid_Server`, hit Run, show terminal printout: `mode=live_grid_745 \| series=745 \| teams=44`. Open `http://127.0.0.1:8765/`. | "In pro League of Legends, Hard Fearless Draft locks out up to 40 champions by Game 5 — and across all 556 multi-game series in the official GRID corpus, every single one is Hard Fearless. This is FearlessGrid: a zero-dependency Python 3.14 draft solver and macro scouting terminal built in PyCharm 2026.3." |
| **0:20–0:55** | **Tab 1 (`DRAFT`) — 1-Click Game 3 Scenario & Bottom-Row 5v5 Vertical Stage** — Click **`LOAD G3`**. Point to the top split Blue/Red 20-portrait **Hard Fearless Vault**, Electric Cobalt **Coach Focal Call Card** (`Ambessa +3.7%`), and bottom Worlds 25 Matchup Monument (`50.4% vs 49.6%`). Click **`LOCK IN RECOMMENDATION`** and drive `AUTO-STEP` into Phase-1 picks so tall vertical `loading/` cards (`YONE`, `CAITLYN`, `NEEKO`, `RENEKTON`) and the rotating **Worlds Border Beam** light up across the bottom 5v5 stage. | "With one click on Load G3, we jump into Game 3 of a real Cloud9 Kia BO5 with 20 champions locked across Games 1 and 2 — split cleanly across the top Fearless Vault and disabled in the picker. Locking the Cobalt Focal Call shifts Blue win probability from 50.4% to 54.1%, while full-bleed vertical loading cards, Pro Player IGNs, and the Worlds Border Beam light up across the bottom 5v5 broadcast stage." |
| **0:55–1:20** | **Tab 1 — 1-Click `COACH INTEL` Spread & `⋯` Popover** — Click **`COACH INTEL`** (keeping the live 5v5 vertical cards anchored below!) to show Electric Cobalt **How to Win**, diverging **Win Probability Factors**, Chalk White **Roster Pool Depth** with open comfort portraits, and **Comp Integrity**. Flash the clean `⋯` popover for Swap/Undo/Export. | "To keep the draft clean, deep analytics sit one click away in Coach Intel: How to Win imperatives, six diverging win-probability factors, Chalk White Roster Pool Depth showing every player's open comfort champions, and Comp Integrity — without ever leaving the live 5v5 stage." |
| **1:20–1:55** | **Tab 2 (`SCOUTING`) — Full-Bleed Worlds 25 Dossier & `map11.png` Rift Telemetry** — Switch to `SCOUTING`, select `Cloud9 Kia` vs `Team Liquid Alienware`. Highlight the Chalk White KPI strip (`60.3%` Blue vs `51.1%` Red, `9.2%` side gap), monochrome-silver official `map11.png` Rift radar with glowing cobalt/cyan/crimson thermal heat and calibrated `VG`/`DR` pits, toggle `FEARLESS SHIFT` -> `CHAMPION TENDENCIES` -> `COUNTER-PLAYBOOK`, and click **`EXPORT BRIEF`**. | "Switching to Scouting builds a full-bleed opponent dossier straight from 745 GRID feeds. Against Team Liquid Alienware, FearlessGrid flags a 9.2% Blue-over-Red gap, overlays first-14-minute thermal heat and objective control onto Summoner's Rift, tracks their 2.67× Game 3–5 pool expansion, and exports a Markdown brief in one click." |
| **1:55–2:15** | **Tab 3 (`MATCH FEED`) — Live `.jsonl.zst` Portrait Timeline** — Switch to `MATCH FEED`, drop a real 3-game Cloud9 Kia vs FlyQuest `.jsonl.zst` file (`events_2885349_grid.jsonl.zst`) onto the Electric Cobalt dropzone, watch all 60 Ban/Pick portraits render across Games 1–3 with `WINNER · CLOUD9 KIA` ribbons. | "Need to scout a new match? Drop any compressed `.jsonl.zst` GRID file directly onto Match Feed. Python 3.14 streams it natively with built-in zstd — zero pip installs — rendering full portrait timelines while keeping zero raw GRID files or Riot images in Git." |
| **2:15–2:30** | **PyCharm `Run_Unit_Tests` (`22/22 PASS`) + `verify_ui.py` (`99/99 PASS, 377/377 images`)** — Flash green unittest runner + E2E summary + GitHub Pages live demo URL. | "Backed by 22 unit tests, 99 automated Playwright, live-logo, and image-health checks, and a zero-server GitHub Pages fallback, FearlessGrid turns 745 GRID series into decisions coaches can act on in 30 seconds between games." |

---

*Match data is provided by GRID. FearlessGrid isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.*
