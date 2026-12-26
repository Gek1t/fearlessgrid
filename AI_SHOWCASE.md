# Building FearlessGrid: Contract-First Multi-Agent Engineering in PyCharm 2026.3 & JetBrains Air

**Submission for the $1,000 `Best AI-Powered Workflow Story` Bonus Prize — Sky's The Limit 2026 (Cloud9 x JetBrains Hackathon)**

---

## 1. The Thesis: AI Accelerates Drafting, Deterministic Invariants Decide Whether It Ships

When a hackathon corpus contains **745 compressed esports event feeds** (`1,741` raw games, 50–150× compression ratio) under a strict proprietary data license, the failure mode of casual "vibe coding" is predictable: an AI writes a plausible-looking parser against the first file it opens, misses five subtle schema edge cases hidden in later tournaments, accidentally dumps cached data into git, and ships a flashy UI with invented statistics.

To build **FearlessGrid** — a zero-dependency Hard Fearless BO5 draft organizer, live win-probability solver, and macro scouting terminal — we ran an engineering workflow combining **PyCharm 2026.3**, **JetBrains Air** (installed on Windows alongside PyCharm 2026.3), and a **contract-first multi-agent pipeline** where every AI-generated module had to satisfy hard, locally executed invariants (`unittest` + headless Playwright + real GRID corpus parity against `meta/games.csv`).

This document is a candid record of how the work was split, where AI genuinely saved hours, and — more importantly — **six concrete real-data, UI, and art-direction lessons that deterministic tests and visual inspection caught after initial drafts looked right**.

---

## 2. Toolchain & Environment (What Actually Ran)

We stick strictly to tools that ran on our development machine:

- **PyCharm 2026.3 (`PyCharm2026.3`)** — Primary Python 3.14 IDE for inspecting `engine/` modules, stepping through `FearlessSeriesState` and `DraftWinrateModel`, verifying zero-dependency stdlib imports, and committing reproducible project run configurations under `.idea/runConfigurations/`:
  - `Run_FearlessGrid_Server.xml` (`server.py --port 8765`, `PYTHONUNBUFFERED=1`)
  - `Run_Unit_Tests.xml` (`unittest` discovery on `tests/` with `-v`)
- **JetBrains Air (`air-mobile` / JetBrains agent tooling)** & **multi-agent coding orchestration** — Used to split FearlessGrid into isolated, non-overlapping file ownership slices communicating over explicit interface contracts instead of one giant chat thread.
- **Python 3.14 standard library** — Built-in `compression.zstd` streamed all 745 `.jsonl.zst` files directly in memory without decompressing gigabytes to disk and without adding a single `pip` dependency.
- **Playwright + headless Microsoft Edge (`scripts/verify_ui.py`)** — Acted as an automated visual and DOM gatekeeper at `1440×900`, verifying real interactive draft states, live `.jsonl.zst` uploads, zero console/network errors, and strict CSS geometry (`border-radius == 0px`, `box-shadow == none`).

---

## 3. Step Zero: Reading `AGENTS.md` and `LICENSE.md` Before Writing Code

Cloud9 and JetBrains shipped `AGENTS.md` inside `stl-hackathon-2026-grid-starter` specifically for AI coding agents. Making `AGENTS.md` and `LICENSE.md` the mandatory first read changed three architectural decisions immediately:

1. **Git-isolated sibling checkout:** We cloned `stl-hackathon-2026-grid-starter` outside `fearlessgrid/` with sparse checkout (`git sparse-checkout set lol meta`), skipping ~857 VALORANT feeds and ability supplements entirely.
2. **Test-enforced license hygiene:** Rather than relying on memory before `git push`, `tests/test_grid_ingestor.py` includes `TestLicenseAndHygiene`, which fails the build if `.gitignore` drops any GRID exclusion pattern or if any `.zst`, `.jsonl`, or `series.csv` file appears anywhere inside the repository tree.
3. **Strict dual-mode isolation:** Static GitHub Pages hosting cannot redistribute GRID-derived per-series data. We designed `engine/grid_ingestor.py` and `web/js/static-engine.js` around an explicit mode flag: `mode: "live_grid_745"` locally (writing gitignored `local_cache/scouting_bundle.json`) versus `mode: "demo_fallback"` (`is_synthetic_fallback: true`, zero GRID numeric team IDs) for static demos.

---

## 4. Contract-First Parallel Architecture

Instead of letting one agent edit backend, frontend, and parser simultaneously (which typically causes schema drift), we froze two JSON contracts on a shared coordination log before downstream coding started:

```text
Phase 1: Schema & License Audit (grid-data-engineer)
   └─► Freezes `scouting_bundle.json` v1.0.0 contract (summary, global_stats,
       champions, champion_pairs, teams, current_roster, early_14m, featured_scenarios)

Phase 2: Parallel Implementation with Strict File Ownership
   ├─► engine/grid_ingestor.py + tests/test_grid_ingestor.py  (2,454 + 276 lines)
   ├─► engine/fearless_engine.py + winrate_model.py +
   │   scouting_engine.py + server.py + tests/test_engines.py (4,036 lines)
   ├─► web/ (index.html, worlds25.css, 7 vanilla ES modules
   │   incl. ddragon.js & team-crests.js) + .idea/*.xml       (8,585 lines)
   ├─► docs/WORLDS_DESIGN_SPEC.md (v3.0)                      (325 lines)
   └─► scripts/verify_ui.py + README / AI_SHOWCASE / DEVPOST  (906-line E2E + docs)

Phase 3: Human Visual Critique, Clean-Slate Worlds 25/26 Rebuild & Independent Gate
   ├─► Live Riot CDN audits (173/173 loading/, 44/44 team logos, map11.png)
   └─► Full unittest suite (22/22) + Playwright E2E (99/99, 377/377 images) + Ref audit
```

**Why this worked:** Once `scouting_bundle.json` and the six `/api/*` endpoints (`/api/health`, `/api/teams`, `/api/scout`, `/api/draft/evaluate`, `/api/draft/brief`, `/api/ingest/upload`) were frozen, backend and frontend modules integrated on the first run with zero schema mismatches.

---

## 5. Where AI Accelerated Work vs. Where Deterministic Tests Caught Real Bugs

AI dramatically compressed boilerplate and cross-domain work: writing the 156-champion tactical metadata table, scaffolding `ThreadingHTTPServer` multipart upload handling without Python's removed `cgi` module, porting the 20-step BO5 state machine to `web/js/static-engine.js` for static fallback parity, and generating the `0..15000` Summoner's Rift coordinate-to-`8×8` SVG thermal overlay (later layered directly over official `map11.png` in v2.0).

Every single hard correctness problem, however, surfaced only when we ran assertions against **all 745 real GRID series** and rendered the UI in a real browser. Six specific catches illustrate the before/after loop:

### Catch 1 — Trailing `grid-started-feed` Sessions Dropped 5 Real Matches (Including 2 Cloud9 Kia Series)
- **Initial AI assumption:** Take the final feed session in each `.jsonl.zst` file and read its last `includesFullState: true` snapshot.
- **What `meta/games.csv` parity exposed:** Our count of valid series came up 5 short of `meta/games.csv` (`723` instead of `728`). Inspecting series `2885349` (a real Cloud9 Kia series) and `2885343` (Team Liquid Alienware 2–0) showed that GRID feeds can contain **two sessions** where session 1 holds the complete valid match and session 2 is a trailing `grid-started-feed` fragment with an empty `games[]` list or `valid: false`, plus `grid-ended-feed` events carrying `includesFullState: true` with `seriesState: null`.
- **Fix & PyCharm regression lock:** We tracked every session independently, ignored null `seriesState` snapshots, and selected the valid finished session with completed games. Locked permanently via `test_parse_real_two_session_series_2885343` and `test_parse_real_trailing_started_feed_2885349`, bringing valid series to **728** and valid games to **1,697** (100% parity with `meta/games.csv`).

### Catch 2 — 2026 Elemental Drake Co-Emission Silently Doubled Drake Averages
- **Initial AI assumption:** Count every event whose type mentions `Dragon` or `Drake` before 14 minutes.
- **What real 2026 feed inspection exposed:** In 2026 LCS/LEC feeds, GRID emits *both* a generic `player-completed-slayDragon` event and a specific elemental event (`slayInfernalDrake`, `slayCloudDrake`, etc.) for the same kill. Counting both nearly doubled early drake averages (`~1.5+` instead of `0.79` per team by 14 minutes).
- **Fix & regression lock:** Added explicit `SPECIFIC_DRAKE_TYPES` deduplication per event envelope/timestamp, verified on a real 2026 Cloud9 Kia BO5 in `test_parse_real_cloud9_2026_bo5_scrambled_roster_and_drake_dedup`.

### Catch 3 — Scrambled `players[]` Ordering & Test Accounts Polluting Roster Pools
- **Initial AI assumption:** Map `team.players[0..4]` positionally to `[TOP, JGL, MID, BOT, SUP]`.
- **What cross-league testing exposed:** While some 2025 feeds follow standard lane order, 2026 LCS, LCK, and LEC feeds frequently scramble `players[]` order. Worse, a G2 Esports feed contained a temporary test handle (`LECTest1`) in top lane. Left unfixed, a jungler's champions would corrupt the support's Fearless pool exhaustion radar.
- **Fix & regression lock:** Built a 2-pass role inference engine (`infer_team_roles`) combining 2026 Lane Quest Reward items (`Top Lane Quest Reward`, etc.), support quest items (`Dream Maker`, `Solstice Sleigh`), neutral minion kills, lane turret plates, and champion priors with player-level majority consensus, plus test-account filtering (`BrokenBlade` cleanly retained on G2). Verified in `test_infer_team_roles_scrambled_order`.

### Catch 4 — Hard Fearless Ban Unlocking, Alias Drift, and Game 3–5 Flex Exhaustion
- **Initial AI assumption:** Simple set-union of all champions mentioned in Games 1–2 as locked out in Game 3, plus string-equality lookup on champion names.
- **What `test_engines.py` invariants enforced:**
  1. **Picks lock; bans unlock.** Under Hard Fearless, a champion *banned* in Game 1 must remain legal in Game 2, while all 10 *picked* champions lock (`10` in G2, `20` in G3, `30` in G4, `40` in G5). Asserted explicitly in `test_hard_fearless_lockout_invariants_10_20_30_40`.
  2. **Riot/GRID name drift.** Feeds and drafts mix internal keys (`MonkeyKing`, `KSante`, `Renata`, `Kaisa`) with display names (`Wukong`, `K'Sante`, `Renata Glasc`, `Kai'Sa`). Without canonicalization, `KSante` picked in Game 1 wouldn't block `K'Sante` in Game 2. Asserted in `test_transactional_undo_redo_and_canonicalization`.
  3. **Game 4 pinch math.** Counterfactual recommendations needed to look past raw pick rate and evaluate remaining comfort depth: in the real `grid_3000378_g4` scenario (LYON vs. Cloud9 Kia, 30 champions locked), the solver surfaces banning `Aatrox` (`+4.1% WR`) specifically because it squeezes LYON Top to `2` proven picks remaining.

### Catch 5 — Playwright E2E + Visual Inspection Caught Subtle UI & Console Defects
- **Initial AI assumption:** Clean CSS and working interactive clicks meant the frontend was done.
- **What `scripts/verify_ui.py` + high-resolution screenshot inspection caught on the first full run:**
  1. **Hidden 404 console error:** Every single page load emitted `Failed to load resource: 404 (Not Found) @ /favicon.ico` — invisible in static code review, immediately caught by Playwright's `console` listener.
  2. **1440px header right-edge clipping:** Inspecting the rendered `1440×900` PNGs revealed that long team names (`Team Liquid Alienware [TL]`) pushed the provenance pill past the viewport right border (`LIVE GRID: 745 SERIE` clipped).
  3. **Illegible micro-labels inside the SVG Rift:** Text annotations inside the `0..15000` schematic rendered at ~5 px height on a `1440×900` screen, unreadable without zooming.
  4. **Geometry discipline mathematically verified:** Fixing those three items brought our first visual pass to 48/48 assertions with `border-radius: 0px` and `box-shadow: none` across every rendered box — while high-resolution review of those same screenshots surfaced two subtle micro-defects that motivated our final visual pass below.

### Catch 6 — The Hardest AI Lesson: "Delete the v1 Skeleton, Don't Reskin It" (Clean-Slate Worlds 25 Broadcast Rebuild)
- **What reskinning an existing CSS file actually produces:** Our first two frontend passes both checked every technical box (`48/48` and `61/61` Playwright checks) yet failed human visual review. Why? Because editing an existing `web/css/swiss.css` file in place creates structural inertia — even after adding live Data Dragon portraits, the page still carried v1 developer-terminal residue: `01/02/03/04` numbered box headers, `Consolas` monospace labels, a sprawling 22-button admin toolbar, dashed terminal upload boxes, 2×2 boxed dashboard cards, and dated 2017 Hextech navy/bronze-gold (`#06090F` / `#C8AA6E`) instead of modern Riot Worlds 24/25 broadcast design.
- **Visual-reference anchoring + live Data Dragon `16.24.1` asset audit:** Rather than writing another color tweak prompt, we inspected four real official broadcast references (BUCK Worlds 25 *"Earn Your Legacy"* / *"Global Power Rankings"* + architectural blueprint grid, The New Company Worlds 24 light-dominant design system with optical moiré curtains and ghost layered typography, and the Pro Bottom-Row 5v5 Fearless Draft broadcast layout), wrote a tight 325-line clean-slate spec (`docs/WORLDS_DESIGN_SPEC.md` v3.0), and live-tested every single Riot Data Dragon `16.24.1` endpoint over HTTPS before coding:
  - Tall vertical loading art (`cdn/img/champion/loading/<Key>_0.jpg`, `308×560`): **`173 / 173` (100%) `HTTP 200`** across the full LoL roster (including all `156/156` FearlessGrid corpus champions — `Ambessa`, `Mel`, `Yunara`, `Zaahen`, `MonkeyKing`, `Renata`, `KSante`, `Kaisa`, `Fiddlesticks`).
  - Centered splash fallback audit: caught that **`172/173`** use `${key}_0.jpg` while **only `Fiddlesticks`** returns `HTTP 403` and requires legacy casing **`centered/FiddleSticks_0.jpg`** (`HTTP 200`).
  - Official Summoner's Rift `map11.png` (`512×512`): live pixel measurement locked pit centers to **`(168, 151)`** (Voidgrubs/Baron) and **`(346, 357)`** (Dragon).
- **Physical deletion + S16 Worlds 2026 Finals broadcast fidelity + live official team logos (`99/99 PASS`):** We physically **deleted `web/css/swiss.css`**, authored `web/css/worlds25.css` (`3,666` lines) and clean HTML/JS views from scratch, and executed five focused human-feedback passes: (1) flipping from a 75% dark cave to a light-balanced brushed platinum-silver arena studio backdrop (`.worlds-arena-bg`, `#E8EEF6` with volumetric cobalt-ice sheen, dropping flat Swiss graph-paper lines while preserving `border-radius: 0px`), (2) eliminating AI "element repetition" and text bloat (`<= 1` visible optical moiré element per tab, removing `BLUE BANS`/`RED BANS` and `B1..B5` slot clutter, enlarging Fearless Vault to `36px`, outer bans to `36px`, and champion picker tiles to dominant 8-column `82×82` portraits, plus full-bleed `centered/` splash backdrops on the Coach Spotlight and Scouting Masthead), (3) live-verifying all **44/44** official team logo URLs (+ 9 light-surface overrides) on Riot's `static.lolesports.com/teams/...` CDN inside `web/js/team-crests.js` (`345` lines, automatic original geometric SVG fallback if offline, zero image binaries committed in `web/`), (4) collapsing the top draft chrome from four bars down to two by fusing the `G1..G5` switcher into the Hard Fearless Vault and clearing `.bp-perch-bar` to `rgba(0, 0, 0, 0)`, and (5) matching real S16 Worlds 2026 Finals (`GEN vs BLG`) broadcast frames directly — deleting the floating `.bp-winprob-center` roof chimney in favor of a flush `5px` top win-probability line, turning the Center Matchup Block pure `#000000` (`BLUE SIDE ◀ RED SIDE`, white BO5 pips, live logos, condensed tricodes), rotating all 10 Player IGNs 90° vertically (`writing-mode: vertical-rl`) beside bottom role icons, expanding `.pick-card.expanded` (`flex: 1.95`) to render live on-art `FEARLESS PB%` / `PICK` / `W-L` telemetry, replacing stiff border beams with an organic radial volumetric glow on the active open slot, and turning the Tab 2 Counter-Imperative strip and Tab 3 Match Feed masthead bright `#FFFFFF`. Every rule is locked in `scripts/verify_ui.py` (`906` lines): **`99/99 PASS`** (`17.4 s`) asserting `swiss.css` absent, `0` local image binaries in `web/`, `0` legacy bronze/navy hexes, `0` `BLUE BANS`/`RED BANS` strings, `0` `.bp-winprob-center` roof chimney, pure `#000000` `#winrate-strip`, rotated vertical Player IGNs, `.pick-card.expanded` live `FEARLESS PB%` telemetry, bright `#FFFFFF` Tab 2 Counter & Tab 3 Match Feed headers, `<= 1` visible moiré per tab, live Riot CDN team logos across all views, `border-radius == 0px` across all visible boxes, `bottomStage=876px <= 900px`, **`377/377` live images loaded (`0` broken)**, and `0` console/page/network errors.

---

## 6. Reproducible Engineering Artifacts

Any judge can reproduce the exact verification loop in PyCharm 2026.3 or a terminal:

1. **Full corpus ingestion (5.70 s across 745 `.jsonl.zst` files):**
   ```bash
   python engine/grid_ingestor.py --data-dir ../stl-hackathon-2026-grid-starter --rebuild
   ```
2. **All 22 unit & integration invariants (1.78 s):**
   Run `Run_Unit_Tests` in PyCharm 2026.3, or:
   ```bash
   python -m unittest discover -s tests -v
   ```
3. **End-to-end browser verification + 4 screenshots:**
   ```bash
   python scripts/verify_ui.py --data-dir ../stl-hackathon-2026-grid-starter
   ```

---

## 7. Takeaways for AI-Assisted Systems Engineering

- **Write the data contract and license test first.** Giving AI agents explicit schema keys and a failing test for forbidden files prevents silent drift far better than prose reminders.
- **Never trust a parser on one sample file.** Running full-corpus parity checks against `meta/games.csv` exposed every multi-session, drake co-emission, and roster-ordering quirk across 2025–2026 patches in under six seconds.
- **When an AI-built UI looks fundamentally wrong, delete the CSS skeleton instead of reskinning it.** Prompting an agent to "restyle" a file preserves every underlying layout habit (numbered box headers, monospace fonts, toolbar bloat). Spawning a clean-slate pass against real visual references and enforcing anti-residue gates in Playwright (`0` monospace fonts, `0` dashed borders, `0` legacy hexes) produced a night-and-day leap in broadcast craft.
- **Zero-dependency Python 3.14 is a superpower for hackathons.** Relying on stdlib `compression.zstd`, `http.server`, and `unittest` eliminated environment setup friction between local terminal runs, PyCharm 2026.3 run configurations, and judge machines.

---

*Match data is provided by GRID. FearlessGrid isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.*
