"""FearlessGrid end-to-end UI verification (Playwright + Microsoft Edge, headless).

Verifies the from-scratch BUCK Worlds 25 + TNC Worlds 24 + Pro Bottom-Row 5v5
Vertical Loading-Card Broadcast UI (`web/css/worlds25.css`, live Data Dragon
`16.24.1` loading art, portraits, and official `map11.png`):
  1. Static anti-residue check: `web/css/swiss.css` deleted, `web/css/worlds25.css`
     loaded, 0 legacy Hextech bronze/navy hexes across `web/`.
  2. Boots `server.py` on a free local port and waits for `/api/health`.
  3. Drives all three tabs + interactive sub-modes at 1440x900:
       DRAFT (CHAMPION SELECT) -> load Game 3 Hard Fearless (20 split Blue/Red
                                  vault portraits on 1 top row), test `#btn-draft-more`
                                  popover open + Escape close, click `#btn-lock-top-rec`
                                  focal card + 9 AUTO-STEP clicks (6 portrait bans +
                                  4 tall vertical `loading/<Key>_0.jpg` pick cards,
                                  Blue Pick 3 illuminated with Border Beam), verify
                                  live winrate updates, locked tiles stay unclickable,
                                  `#bottom-bp-stage` bottom <= 900px, 0 broken images.
       DRAFT (COACH INTEL)     -> toggle to COACH INTEL editorial spread, verify
                                  How-to-Win, Chalk Roster Pool Depth with open
                                  comfort portraits, 6-factor bars, Comp Integrity,
                                  and 0 broken images.
       SCOUTING                -> switch opponent (Cloud9 Kia vs Team Liquid
                                  Alienware), verify official `map11.png` (512x512)
                                  + glowing cobalt/cyan/crimson thermal heatmap +
                                  calibrated VG/DR pits, test all 3 editorial tabs
                                  (`FEARLESS SHIFT`, `CHAMPION TENDENCIES`,
                                  `COUNTER-PLAYBOOK`), export Markdown brief.
       MATCH FEED              -> upload a real local 3-game `.jsonl.zst` Cloud9
                                  series (or synthetic fallback), verify broadcast
                                  portrait game cards and GRID + Riot Legal Jibber
                                  Jabber footer notice.
  4. Global Worlds 25/26 arena broadcast & anti-residue audit across every tab:
       - Brushed platinum-silver arena canvas (`rgb(232, 238, 246)` + `.worlds-arena-bg`),
         dark obsidian `#bottom-bp-stage` lower-third, max 1 visible optical
         moire element per tab, live official `static.lolesports.com` team logos
         (0 local image binaries in `web/`), and Riot Electric Cobalt (`rgb(0, 71, 255)`)
       - Enlarged hero game elements: Fearless Vault portraits >= 34px, Ban
         portraits >= 36px, Champion Picker portraits >= 74px
       - ZERO redundant "BLUE BANS" / "RED BANS" text anywhere in DOM
       - `border-radius == 0px` on all visible boxes (zero rounded AI-SaaS pills)
       - `0` monospace computed font families on visible UI elements
       - `0` dashed borders & `0` `01/02/03/04` numbered panel prefixes
       - `0` rounded SVG rects, `scrollWidth <= 1440`, header right <= 1440
       - `0` console errors, `0` page errors, `0` failed requests, `0` HTTP >= 400
       - `0` broken images (`img.complete && img.naturalWidth > 0`)
       - `0` local OS username / path leaks
  5. Saves four 1440x900 screenshots to `docs/screenshots/`:
       - 01_fearless_draft_g3.png
       - 02_coach_intel_radar.png
       - 03_macro_scouting_rift.png
       - 04_grid_ingestor.png

Usage:
    python scripts/verify_ui.py
    python scripts/verify_ui.py --data-dir ../_external_grid_data/stl-hackathon-2026-grid-starter
    python scripts/verify_ui.py --copy-to <extra screenshot dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
SHOT_DIR = REPO_ROOT / "docs" / "screenshots"
VIEWPORT = {"width": 1440, "height": 900}
GRID_NOTICE = "Match data is provided by GRID"
RIOT_NOTICE = "isn't endorsed by Riot Games"
LEGACY_HEXES = (
    "#C8AA6E", "#E3C78A", "#E6CB8F", "#D4B475", "#6E5D3B", "#6B5A38",
    "#06090F", "#0C1119", "#121A26", "#0B111B",
)
SUPERSEDED_SHOTS = ("02_macro_scouting_c9.png", "03_fearless_shift_rift.png")


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
class Check:
    def __init__(self) -> None:
        self.results: list[tuple[bool, str]] = []

    def __call__(self, ok: bool, label: str) -> bool:
        self.results.append((bool(ok), label))
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}", flush=True)
        return bool(ok)

    @property
    def failed(self) -> list[str]:
        return [label for ok, label in self.results if not ok]


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_for_health(base: str, timeout: float = 120.0) -> dict:
    deadline = time.time() + timeout
    last_err: Exception | None = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{base}/api/health", timeout=3) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as exc:
            last_err = exc
            time.sleep(0.4)
    raise RuntimeError(f"server.py did not become healthy within {timeout}s: {last_err}")


def default_data_dir(cli_value: str | None) -> Path | None:
    candidates = [
        cli_value,
        os.environ.get("GRID_DATA_DIR"),
        os.environ.get("STL_DATA_DIR"),
        str(REPO_ROOT.parent / "_external_grid_data" / "stl-hackathon-2026-grid-starter"),
        str(REPO_ROOT.parent / "stl-hackathon-2026-grid-starter"),
    ]
    for c in candidates:
        if c and (Path(c) / "lol" / "series.csv").is_file():
            return Path(c).resolve()
    return None


def pick_real_cloud9_file(data_dir: Path | None) -> Path | None:
    """Smallest 3-game Cloud9 Kia LoL series in the local (never committed) checkout."""
    if data_dir is None:
        return None
    games_per_series: dict[str, int] = {}
    games_csv = data_dir / "meta" / "games.csv"
    if games_csv.is_file():
        with open(games_csv, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("title") == "lol" and row.get("session_valid", "").lower() == "true":
                    games_per_series[row["series_id"]] = games_per_series.get(row["series_id"], 0) + 1
    best_bo3: tuple[int, Path] | None = None
    best_any: tuple[int, Path] | None = None
    with open(data_dir / "lol" / "series.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if "Cloud9" not in row.get("teams", ""):
                continue
            p = data_dir / row["file"]
            if not p.is_file():
                continue
            size = p.stat().st_size
            if best_any is None or size < best_any[0]:
                best_any = (size, p)
            if games_per_series.get(row["series_id"]) == 3 and (best_bo3 is None or size < best_bo3[0]):
                best_bo3 = (size, p)
    chosen = best_bo3 or best_any
    return chosen[1] if chosen else None


def write_synthetic_upload(tmp_dir: Path) -> Path:
    """Tiny synthetic 2-game series in GRID envelope shape (no real GRID content)."""
    def draft(picks_b, picks_r, bans_b, bans_r):
        acts, seq = [], 0
        order = (
            [("ban", "b"), ("ban", "r")] * 3
            + [("pick", "b"), ("pick", "r"), ("pick", "r"), ("pick", "b"), ("pick", "b"), ("pick", "r")]
            + [("ban", "r"), ("ban", "b"), ("ban", "r"), ("ban", "b")]
            + [("pick", "r"), ("pick", "b"), ("pick", "b"), ("pick", "r")]
        )
        it = {"pick_b": iter(picks_b), "pick_r": iter(picks_r), "ban_b": iter(bans_b), "ban_r": iter(bans_r)}
        for kind, side in order:
            seq += 1
            acts.append({
                "sequenceNumber": seq,
                "type": kind,
                "drafter": {"id": "T1" if side == "b" else "T2"},
                "draftable": {"name": next(it[f"{kind}_{side}"])},
            })
        return acts

    g1 = draft(["Ambessa", "Vi", "Azir", "Varus", "Rell"], ["Rumble", "XinZhao", "Taliyah", "Ezreal", "Alistar"],
               ["Yone", "Skarner", "Corki", "Kalista", "Nautilus"], ["Jax", "Sejuani", "Orianna", "Xayah", "Rakan"])
    g2 = draft(["Gnar", "Wukong", "Viktor", "Jhin", "Leona"], ["KSante", "Pantheon", "Sylas", "Kaisa", "Braum"],
               ["Yone", "Skarner", "Corki", "Kalista", "Nautilus"], ["Jax", "Sejuani", "Orianna", "Xayah", "Rakan"])
    teams = [{"id": "T1", "name": "Synthetic Blue", "won": True}, {"id": "T2", "name": "Synthetic Red", "won": False}]
    state = {
        "id": "SYNTH-0001",
        "format": "best-of-3",
        "finished": True,
        "valid": True,
        "teams": teams,
        "games": [
            {"id": "G1", "sequenceNumber": 1, "finished": True, "draftActions": g1,
             "teams": [{"id": "T1", "name": "Synthetic Blue", "side": "blue", "won": True},
                       {"id": "T2", "name": "Synthetic Red", "side": "red", "won": False}]},
            {"id": "G2", "sequenceNumber": 2, "finished": True, "draftActions": g2,
             "teams": [{"id": "T1", "name": "Synthetic Blue", "side": "red", "won": True},
                       {"id": "T2", "name": "Synthetic Red", "side": "blue", "won": False}]},
        ],
    }
    envelope = {"id": "env-1", "seriesId": "SYNTH-0001", "sequenceNumber": 1,
                "occurredAt": "2026-01-01T00:00:00Z",
                "events": [{"id": "e1", "type": "grid-ended-feed", "includesFullState": True, "seriesState": state}]}
    path = tmp_dir / "synthetic_series_upload.json"
    path.write_text(json.dumps(envelope), encoding="utf-8")
    return path


def text(page: Page, selector: str) -> str:
    return (page.locator(selector).first.text_content() or "").strip()


def pct(raw: str) -> float:
    try:
        return float(raw.replace("%", "").strip())
    except ValueError:
        return float("nan")


def scan_legacy_hexes() -> list[str]:
    hits: list[str] = []
    web_root = REPO_ROOT / "web"
    for p in web_root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in (".css", ".html", ".js"):
            continue
        content = p.read_text(encoding="utf-8", errors="replace")
        for hx in LEGACY_HEXES:
            if re.search(re.escape(hx), content, re.IGNORECASE):
                hits.append(f"{p.relative_to(REPO_ROOT).as_posix()}:{hx}")
    return hits


def wait_and_audit_images(page: Page, root_selector: str, timeout_ms: int = 20000) -> dict:
    """Wait for all visible <img> elements inside `root_selector` to finish loading, then audit them."""
    page.evaluate(
        """(sel) => {
            const root = document.querySelector(sel) || document.body;
            for (const img of root.querySelectorAll('img')) {
                if (img.loading === 'lazy') img.loading = 'eager';
            }
        }""",
        root_selector,
    )
    page.wait_for_function(
        """(sel) => {
            const root = document.querySelector(sel) || document.body;
            const imgs = [...root.querySelectorAll('img')].filter(el => el.offsetParent !== null);
            return imgs.every(el => el.complete);
        }""",
        arg=root_selector,
        timeout=timeout_ms,
    )
    page.wait_for_timeout(150)
    return page.evaluate(
        """(sel) => {
            const root = document.querySelector(sel) || document.body;
            const imgs = [...root.querySelectorAll('img')].filter(el => el.offsetParent !== null);
            const broken = [];
            for (const img of imgs) {
                if (!img.complete || img.naturalWidth <= 0) {
                    broken.push({ alt: img.alt || '', src: (img.currentSrc || img.src || '').slice(0, 120) });
                }
            }
            return { total: imgs.length, loaded: imgs.length - broken.length, broken: broken.slice(0, 10) };
        }""",
        root_selector,
    )


WORLDS25_AUDIT_JS = r"""
() => {
  const radiusOffenders = [];
  const shadowOffenders = [];
  const dashedOffenders = [];
  const monoOffenders = [];
  const numberedHeaders = [];
  let checked = 0;
  const radiusProps = ['borderTopLeftRadius','borderTopRightRadius','borderBottomLeftRadius','borderBottomRightRadius'];
  const borderStyleProps = ['borderTopStyle','borderRightStyle','borderBottomStyle','borderLeftStyle'];
  const monoRe = /(consolas|courier|jetbrains\s*mono|cascadia\s*mono|sfmono|monospace)/i;
  const numHdrRe = /^0[1-5]\s+[A-Z]/;
  const describe = (el, pseudo) => {
    const id = el.id ? '#' + el.id : '';
    const cls = (typeof el.className === 'string' && el.className.trim())
      ? '.' + el.className.trim().split(/\s+/).slice(0, 3).join('.') : '';
    return el.tagName.toLowerCase() + id + cls + (pseudo || '');
  };
  for (const el of document.querySelectorAll('*')) {
    if (el.offsetParent === null && el !== document.body && el !== document.documentElement) continue;
    const tag = el.tagName.toLowerCase();
    for (const pseudo of [null, '::before', '::after']) {
      const cs = getComputedStyle(el, pseudo);
      if (pseudo && (cs.content === 'none' || cs.content === 'normal')) continue;
      checked++;
      for (const p of radiusProps) {
        if (cs[p] !== '0px') { radiusOffenders.push(describe(el, pseudo) + ' ' + p + '=' + cs[p]); break; }
      }
      if (cs.boxShadow && cs.boxShadow !== 'none') {
        shadowOffenders.push(describe(el, pseudo) + ' box-shadow=' + cs.boxShadow);
      }
      if (!pseudo) {
        for (const bp of borderStyleProps) {
          if (cs[bp] === 'dashed') { dashedOffenders.push(describe(el) + ' ' + bp + '=dashed'); break; }
        }
        if (tag !== 'pre' && tag !== 'code' && monoRe.test(cs.fontFamily || '')) {
          monoOffenders.push(describe(el) + ' font=' + cs.fontFamily);
        }
      }
    }
    if (['h1','h2','h3','button','span','div'].includes(tag) && el.children.length <= 1) {
      const t = (el.textContent || '').trim();
      if (t.length <= 48 && numHdrRe.test(t)) numberedHeaders.push(describe(el) + ' :: ' + t);
    }
  }
  const roundedRects = [...document.querySelectorAll('svg rect')]
    .filter(r => Number(r.getAttribute('rx') || 0) > 0 || Number(r.getAttribute('ry') || 0) > 0)
    .map(r => 'svg rect rx=' + r.getAttribute('rx'));
  return {
    checked,
    radiusCount: radiusOffenders.length, radiusOffenders: radiusOffenders.slice(0, 10),
    shadowCount: shadowOffenders.length, shadowOffenders: shadowOffenders.slice(0, 10),
    dashedCount: dashedOffenders.length, dashedOffenders: dashedOffenders.slice(0, 10),
    monoCount: monoOffenders.length, monoOffenders: monoOffenders.slice(0, 10),
    numberedCount: numberedHeaders.length, numberedHeaders: numberedHeaders.slice(0, 10),
    roundedRectCount: roundedRects.length, roundedRects: roundedRects.slice(0, 10),
  };
}
"""


# --------------------------------------------------------------------------- #
# Main flow
# --------------------------------------------------------------------------- #
def run(args: argparse.Namespace) -> int:
    check = Check()
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = REPO_ROOT / "local_cache" / "verify_tmp"  # gitignored
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # ---------------- Static anti-residue gates ----------------
    print("[static] Worlds 25 filesystem & palette purge gates", flush=True)
    check(not (REPO_ROOT / "web" / "css" / "swiss.css").exists(), "legacy web/css/swiss.css is physically deleted")
    check((REPO_ROOT / "web" / "css" / "worlds25.css").is_file(), "brand-new web/css/worlds25.css exists")
    legacy_hits = scan_legacy_hexes()
    check(len(legacy_hits) == 0, f"0 legacy bronze/navy hexes in web/ ({legacy_hits[:5]})")
    local_img_bins = [
        p.relative_to(REPO_ROOT).as_posix()
        for p in (REPO_ROOT / "web").rglob("*")
        if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico")
    ]
    check(len(local_img_bins) == 0, f"0 local Riot/trademark image binaries committed in web/ ({local_img_bins[:5]})")

    data_dir = default_data_dir(args.data_dir)
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    cmd = [sys.executable, str(REPO_ROOT / "server.py"), "--port", str(port)]
    if data_dir:
        cmd += ["--data-dir", str(data_dir)]
    env = dict(os.environ, FEARLESSGRID_QUIET="1", PYTHONUNBUFFERED="1")
    print(f"[boot] server.py --port {port}" + (" --data-dir <local GRID starter checkout>" if data_dir else ""),
          flush=True)
    t_boot = time.perf_counter()
    server = subprocess.Popen(cmd, cwd=str(REPO_ROOT), env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    console_errors: list[str] = []
    page_errors: list[str] = []
    failed_requests: list[str] = []
    bad_responses: list[str] = []
    shots: list[Path] = []
    t_flow = 0.0

    try:
        health = wait_for_health(base)
        boot_s = time.perf_counter() - t_boot
        print(f"[boot] healthy in {boot_s:.2f}s  mode={health.get('mode')}  "
              f"series={health.get('series_count')}  teams={health.get('teams_count')}", flush=True)

        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="msedge", headless=True)
            context = browser.new_context(viewport=VIEWPORT, device_scale_factor=1, accept_downloads=True)
            page = context.new_page()
            page.on("console", lambda m: console_errors.append(
                f"{m.text} @ {(m.location or {}).get('url', '')}") if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.on("requestfailed", lambda r: failed_requests.append(f"{r.method} {r.url} :: {r.failure}")
                    if not r.url.startswith(("blob:", "data:")) else None)
            page.on("response", lambda r: bad_responses.append(f"{r.status} {r.url}") if r.status >= 400 else None)

            t0 = time.perf_counter()
            page.goto(base + "/", wait_until="networkidle")
            page.wait_for_function(
                "() => !document.getElementById('provenance-text').textContent.includes('CONNECTING')", timeout=20000)
            css_hrefs = page.evaluate("() => [...document.querySelectorAll('link[rel=stylesheet]')].map(l => l.href)")
            check(any("worlds25.css" in h for h in css_hrefs) and not any("swiss.css" in h for h in css_hrefs),
                  f"worlds25.css loaded (sheets={css_hrefs})")
            prov = text(page, "#provenance-text")
            check(bool(prov), f"live provenance rendered: '{prov}'")
            check(page.locator(".champ-tile").count() > 0, "champion portrait matrix rendered")

            # ---------------- TAB 1: DRAFT (CHAMPION SELECT) ----------------
            print("[tab 1] DRAFT (CHAMPION SELECT + 5v5 BOTTOM VERTICAL STAGE)", flush=True)
            page.click("#btn-load-g3")
            page.wait_for_function(
                "() => /20/.test(document.getElementById('pool-count-meta').textContent || '')", timeout=20000)
            toast = text(page, "#fg-toast")
            active_game = text(page, ".bo5-game-btn.active")
            lock_meta = text(page, "#pool-count-meta")
            check(active_game.startswith(("G3", "G4", "G5")), f"deep-series game active after LOAD G3: '{active_game}'")
            check("20" in lock_meta, f"global Hard Fearless lockouts == 20 ('{lock_meta}'; toast: '{toast}')")

            # Top Split Fearless Vault (enlarged 38x38 portraits on 1 ~50px row)
            vb_imgs = page.locator("#vault-blue-mount img").count()
            vr_imgs = page.locator("#vault-red-mount img").count()
            vault_h = page.locator("#fearless-ribbon").evaluate("el => Math.round(el.getBoundingClientRect().height)")
            vault_w = page.locator("#vault-blue-mount img").first.evaluate("el => Math.round(el.getBoundingClientRect().width)")
            check(vb_imgs == 10 and vr_imgs == 10 and vault_h <= 56 and vault_w >= 34,
                  f"top split Fearless Vault renders 10+10 enlarged {vault_w}px portraits on 1 row (height={vault_h}px)")

            # Secondary popover menu (#btn-draft-more) open & Escape close
            page.click("#btn-draft-more")
            page.wait_for_selector("#draft-more-menu:not(.hidden)", timeout=3000)
            pop_items = page.locator("#draft-more-menu .popover-item").count()
            check(pop_items == 5, f"#btn-draft-more popover opens cleanly with {pop_items} secondary controls")
            page.keyboard.press("Escape")
            page.wait_for_selector("#draft-more-menu", state="hidden", timeout=3000)
            check(True, "#draft-more-menu closes cleanly on Escape")

            # Worlds 25 Focal Call Card (#coach-focal-mount) w/ centered/ splash banner
            wr_before = pct(text(page, "#wr-blue-pct"))
            step_before = text(page, "#turn-banner-action")
            focal_btn = page.locator("#btn-lock-top-rec")
            runner_count = page.locator("#coach-focal-mount .runner-row").count()
            check(focal_btn.count() == 1 and runner_count == 2,
                  f"Coach Focal Call Card renders 1 primary lock CTA + {runner_count} runner-ups")
            page.wait_for_function(
                "() => { const img = document.querySelector('#coach-focal-mount img.focal-splash-img'); return img && img.complete && img.naturalWidth > 0; }",
                timeout=15000,
            )
            focal_splash = page.evaluate("""() => {
                const img = document.querySelector('#coach-focal-mount img.focal-splash-img');
                if (!img) return null;
                return { alt: img.alt, src: img.currentSrc || img.src || '', complete: img.complete, w: img.naturalWidth };
            }""")
            check(focal_splash is not None and "/centered/" in focal_splash["src"] and focal_splash["w"] > 0,
                  f"Focal Call Card centered/ splash banner loaded ({focal_splash['alt'] if focal_splash else None}, w={focal_splash['w'] if focal_splash else 0})")
            rec_champ = focal_btn.get_attribute("data-rec-champion") or ""
            focal_btn.click()
            page.wait_for_function(
                "(prev) => document.getElementById('turn-banner-action').textContent.trim() !== prev",
                arg=step_before, timeout=15000)
            step_after = text(page, "#turn-banner-action")
            check(step_after != step_before,
                  f"focal recommendation applied: {rec_champ} '{step_before}' -> '{step_after}'")
            check(page.locator(f'.champ-tile[data-champion="{rec_champ}"]:not([disabled])').count() == 0,
                  f"applied champion '{rec_champ}' is no longer selectable")

            wr_after_1 = pct(text(page, "#wr-blue-pct"))
            wr_red_1 = pct(text(page, "#wr-red-pct"))
            delta_tag = text(page, "#wr-delta-tag")
            check(abs(wr_after_1 - wr_before) >= 0.05,
                  f"live win probability updated: BLUE {wr_before:.1f}% -> {wr_after_1:.1f}% ('{delta_tag}')")
            check(abs((wr_after_1 + wr_red_1) - 100.0) < 0.15, f"BLUE + RED = {wr_after_1 + wr_red_1:.1f}%")
            bar_w = page.locator("#wr-bar-blue").evaluate("el => el.style.width")
            check(abs(pct(bar_w) - wr_after_1) < 0.6, f"winrate bar width tracks readout ({bar_w})")

            # Locked portraits: visible, disabled, force-click blocked, HIDE LOCKED toggles
            locked_tiles = page.locator(".champ-tile.state-locked")
            n_locked = locked_tiles.count()
            check(n_locked >= 20, f"{n_locked} LOCKED portrait tiles visible in picker")
            check(page.locator(".champ-tile.state-locked:not([disabled])").count() == 0,
                  "every locked portrait tile is disabled")
            stamp = text(page, ".champ-tile.state-locked .champ-lock-stamp")
            check(bool(re.match(r"^(LOCKED\s+)?G\d+$", stamp)), f"lock stamp present: '{stamp}'")
            locked_name = locked_tiles.first.get_attribute("data-champion") or ""
            step_pre_force = text(page, "#turn-banner-action")
            locked_tiles.first.click(force=True)
            page.wait_for_timeout(350)
            check(text(page, "#turn-banner-action") == step_pre_force,
                  f"force-click on locked '{locked_name}' did not advance draft")
            page.click("#btn-toggle-locked")
            page.wait_for_timeout(200)
            check(page.locator(".champ-tile.state-locked").count() == 0, "HIDE LOCKED toggle hides locked portraits")
            page.click("#btn-toggle-locked")
            page.wait_for_timeout(200)

            # Drive 9 more AUTO-STEP actions -> 10 total (6 bans + 4 tall vertical loading/ picks, BP3 active!)
            for _ in range(9):
                prev = text(page, "#turn-banner-action")
                page.click("#btn-auto-step")
                page.wait_for_function(
                    "(p) => document.getElementById('turn-banner-action').textContent.trim() !== p",
                    arg=prev, timeout=15000)

            blue_bans_imgs = page.locator("#blue-bans-mount .ban-slot.filled img").count()
            red_bans_imgs = page.locator("#red-bans-mount .ban-slot.filled img").count()
            ban_w = page.locator("#blue-bans-mount .ban-slot.filled img").first.evaluate(
                "el => Math.round(el.getBoundingClientRect().width)")
            champ_w = page.locator(".champ-tile .champ-portrait-wrap").first.evaluate(
                "el => Math.round(el.getBoundingClientRect().width)")
            check(blue_bans_imgs == 3 and red_bans_imgs == 3 and ban_w >= 36,
                  f"6 enlarged {ban_w}px perched portrait bans rendered ({blue_bans_imgs} Blue, {red_bans_imgs} Red)")
            check(champ_w >= 74, f"dominant champion picker portraits >= 74px (actual={champ_w}px)")
            draft_text = page.evaluate("() => document.body.innerText.toUpperCase()")
            check("BLUE BANS" not in draft_text and "RED BANS" not in draft_text,
                  "0 redundant 'BLUE BANS' / 'RED BANS' labels anywhere in DOM")

            # Assert 100% loaded S16 Finals pick art (3 tall vertical loading/ + 1 expanded centered/ spotlight card)
            img_pool = wait_and_audit_images(page, "#view-draft")
            loading_audit = page.evaluate("""() => {
                const imgs = [...document.querySelectorAll('#bottom-bp-stage img.pick-loading-img')];
                return imgs.map(img => {
                    const src = img.currentSrc || img.src || '';
                    return {
                        alt: img.alt,
                        expanded: !!img.closest('.pick-card.expanded'),
                        isLoadingArt: src.includes('/loading/'),
                        isCenteredArt: src.includes('/centered/'),
                        complete: img.complete,
                        w: img.naturalWidth,
                        h: img.naturalHeight,
                    };
                });
            }""")
            check(len(loading_audit) == 4
                  and all((x["isLoadingArt"] or x["isCenteredArt"]) and x["complete"] and x["w"] > 0 for x in loading_audit)
                  and sum(1 for x in loading_audit if x["expanded"]) == 1,
                  f"4 S16 vertical/spotlight pick cards loaded ({[(x['alt'], 'EXP' if x['expanded'] else 'STD', x['w'], x['h']) for x in loading_audit]})")

            # Assert S16 expanded spotlight card carries live on-art FEARLESS PB% telemetry
            exp_tele = page.evaluate("""() => {
                const card = document.querySelector('#bottom-bp-stage .pick-card.expanded');
                if (!card) return null;
                const tele = card.querySelector('.pick-telemetry-overlay');
                return {
                    w: Math.round(card.getBoundingClientRect().width),
                    text: tele ? (tele.innerText || '').replace(/\\s+/g, ' ').trim() : '',
                };
            }""")
            check(exp_tele is not None and "FEARLESS PB%" in exp_tele["text"] and "%" in exp_tele["text"],
                  f"S16 .pick-card.expanded renders live on-art telemetry (w={exp_tele['w'] if exp_tele else 0}px, '{exp_tele['text'] if exp_tele else ''}')")

            # Assert rotated 90-deg vertical Player IGNs + 0 PICKING sticker + 0 roof chimney
            ign_audit = page.evaluate("""() => {
                const grab = (sel) => [...document.querySelectorAll(sel)].map(slot => {
                    const el = slot.querySelector('.pick-ign-vertical');
                    return el ? { text: (el.textContent || '').trim(), wm: getComputedStyle(el).writingMode } : null;
                }).filter(x => x && x.text);
                const b = grab('#blue-picks-mount .pick-slot');
                const r = grab('#red-picks-mount .pick-slot');
                return {
                    bCount: b.length, bUnique: new Set(b.map(x => x.text)).size,
                    rCount: r.length, rUnique: new Set(r.map(x => x.text)).size,
                    allVertical: [...b, ...r].every(x => x.wm === 'vertical-rl'),
                };
            }""")
            check(ign_audit["bCount"] == 5 and ign_audit["bUnique"] == 5
                  and ign_audit["rCount"] == 5 and ign_audit["rUnique"] == 5
                  and ign_audit["allVertical"],
                  f"all 5 Blue & 5 Red rotated vertical Player IGNs unique ({ign_audit})")
            check(page.locator("#bottom-bp-stage .pick-slot.active-slot").count() == 1
                  and page.locator("#bottom-bp-stage .pick-active-indicator").count() == 0,
                  "active vertical pick slot uses S16 volumetric edge wash (0 PICKING text sticker)")
            check(page.locator(".bp-winprob-center").count() == 0
                  and page.locator(".bp-top-progress").evaluate("el => Math.round(el.getBoundingClientRect().height)") <= 8,
                  "0 floating .bp-winprob-center roof chimney; flush 5px .bp-top-progress line active")
            center_bg = page.locator("#winrate-strip").evaluate("el => getComputedStyle(el).backgroundColor")
            check(center_bg == "rgb(0, 0, 0)",
                  f"S16 pure #000000 Center Matchup Block active (#winrate-strip bg={center_bg})")
            draft_logos = page.evaluate("""() => {
                const ok = (sel) => {
                    const img = document.querySelector(sel);
                    return !!(img && img.complete && img.naturalWidth > 0 && (img.currentSrc || img.src || '').includes('static.lolesports.com/teams/'));
                };
                return {
                    topbarBlue: ok('#topbar-blue-crest img.team-logo-img'),
                    topbarRed: ok('#topbar-red-crest img.team-logo-img'),
                    centerBlue: ok('#center-blue-crest img.team-logo-img'),
                    centerRed: ok('#center-red-crest img.team-logo-img'),
                };
            }""")
            check(all(draft_logos.values()),
                  f"live Riot CDN team logos loaded in Topbar & Bottom 5v5 Centerpiece ({draft_logos})")

            # Exact 1440x900 above-the-fold lock on Bottom 5v5 Stage
            bottom_rect = page.locator("#bottom-bp-stage").evaluate("el => Math.round(el.getBoundingClientRect().bottom)")
            footer_rect = page.locator("footer.fg-footer").evaluate("el => Math.round(el.getBoundingClientRect().bottom)")
            check(bottom_rect <= VIEWPORT["height"] and footer_rect <= VIEWPORT["height"],
                  f"entire Bottom-Row 5v5 stage fits in 1440x900 (bottomStage={bottom_rect}px, footer={footer_rect}px)")
            check(img_pool["total"] >= 100 and len(img_pool["broken"]) == 0,
                  f"Tab 1 Draft images loaded: {img_pool['loaded']}/{img_pool['total']} (broken={img_pool['broken']})")

            page.evaluate("""() => {
                window.scrollTo(0, 0);
                document.querySelectorAll('.champ-grid-scroll').forEach(el => el.scrollTop = 0);
            }""")
            page.wait_for_function("() => document.getElementById('fg-toast').classList.contains('hidden')",
                                   timeout=6000)
            p1 = SHOT_DIR / "01_fearless_draft_g3.png"
            page.screenshot(path=str(p1))
            shots.append(p1)

            # ---------------- TAB 1: COACH INTEL EDITORIAL SPREAD ----------------
            print("[tab 1] COACH INTEL (WORLDS 25 EDITORIAL SPREAD)", flush=True)
            page.click("#center-tab-intel")
            page.wait_for_selector("#center-panel-intel:not(.hidden)", timeout=5000)
            check(page.locator("#htw-draft-mount .htw-open-item").count() >= 1,
                  "Coach Intel unboxed HOW TO WIN items rendered")
            check(page.locator("#exhaust-tbody tr").count() == 5, "Chalk ROSTER POOL DEPTH renders all 5 roles")
            check(page.locator("#exhaust-tbody img").count() >= 5,
                  f"ROSTER POOL DEPTH renders open comfort portraits ({page.locator('#exhaust-tbody img').count()})")
            check(page.locator("#intel-factors-mount > *").count() >= 4, "WIN PROBABILITY FACTORS rendered")
            check(page.locator("#comp-profile-mount .comp-metric-cell").count() == 3, "COMP INTEGRITY metrics rendered")
            intel_bottom = page.locator("#bottom-bp-stage").evaluate("el => Math.round(el.getBoundingClientRect().bottom)")
            check(intel_bottom <= VIEWPORT["height"], f"Bottom 5v5 stage stays <= 900px in Coach Intel ({intel_bottom}px)")
            img_intel = wait_and_audit_images(page, "#view-draft")
            check(img_intel["total"] >= 35 and len(img_intel["broken"]) == 0,
                  f"Tab 1 Coach Intel images loaded: {img_intel['loaded']}/{img_intel['total']} (broken={img_intel['broken']})")
            page.evaluate("window.scrollTo(0, 0)")
            p2 = SHOT_DIR / "02_coach_intel_radar.png"
            page.screenshot(path=str(p2))
            shots.append(p2)
            page.click("#center-tab-pool")
            page.wait_for_selector("#center-panel-pool:not(.hidden)", timeout=5000)

            # ---------------- TAB 2: SCOUTING ----------------
            print("[tab 2] SCOUTING (BUCK WORLDS 25 EDITORIAL ANALYST DESK)", flush=True)
            page.click("#tab-btn-scouting")
            page.wait_for_selector("#view-scouting.active", timeout=5000)
            page.wait_for_function(
                "() => !document.getElementById('scout-team-name').textContent.includes('LOADING')", timeout=15000)
            name_a = text(page, "#scout-team-name")

            blue_opts = page.locator("#select-blue-team option")
            c9_value = None
            for i in range(blue_opts.count()):
                if "cloud9" in (blue_opts.nth(i).text_content() or "").lower():
                    c9_value = blue_opts.nth(i).get_attribute("value")
                    break
            if c9_value and page.locator("#select-blue-team").input_value() != c9_value:
                page.select_option("#select-blue-team", c9_value)
                page.wait_for_timeout(350)
            red_values = [v for v in page.locator("#select-red-team option").evaluate_all(
                "os => os.map(o => o.value)") if v and v != c9_value]
            current_red = page.locator("#select-red-team").input_value()
            preferred = [v for v in red_values if v != current_red]
            target_red = None
            for want in ("team liquid", "flyquest", "gen.g", "g2"):
                for i in range(page.locator("#select-red-team option").count()):
                    opt = page.locator("#select-red-team option").nth(i)
                    if want in (opt.text_content() or "").lower() and opt.get_attribute("value") in preferred:
                        target_red = opt.get_attribute("value")
                        break
                if target_red:
                    break
            target_red = target_red or (preferred[0] if preferred else None)
            check(target_red is not None, f"alternative opponent available ({len(red_values)} options)")
            if target_red:
                page.select_option("#select-red-team", target_red)
                page.wait_for_function(
                    "(prev) => { const t = document.getElementById('scout-team-name').textContent;"
                    " return t && !t.includes('LOADING') && t.trim() !== prev; }",
                    arg=name_a, timeout=15000)
            name_b = text(page, "#scout-team-name")
            kicker = text(page, "#scout-kicker")
            check(name_b != name_a, f"opponent switched: '{name_a}' -> '{name_b}' ({kicker})")

            # Official Riot map11.png + glowing SVG thermal overlay
            rift_map = page.evaluate("""() => {
                const img = document.querySelector('#rift-svg-mount img.rift-map-img');
                if (!img) return null;
                return { src: img.src, complete: img.complete, w: img.naturalWidth, h: img.naturalHeight };
            }""")
            check(rift_map is not None and rift_map["complete"] and rift_map["w"] == 512 and rift_map["h"] == 512
                  and "map11.png" in rift_map["src"],
                  f"official Riot map11.png loaded in RIFT TELEMETRY ({rift_map})")
            svg_circles = page.locator("#rift-svg-mount svg circle").count()
            svg_rects = page.locator("#rift-svg-mount svg rect").count()
            svg_text = (page.locator("#rift-svg-mount svg").text_content() or "")
            check(svg_circles >= 5 and svg_rects >= 20 and "VG" in svg_text and "DR" in svg_text,
                  f"glowing SVG thermal overlay + VG/DR pits mounted ({svg_circles} thermal glows, {svg_rects} rects)")

            # Sub-tab 1: FEARLESS SHIFT (default) -> shoot 03_macro_scouting_rift.png here
            img_shift = wait_and_audit_images(page, "#view-scouting")
            scout_logo = page.evaluate("""() => {
                const img = document.querySelector('#scout-team-crest img.team-logo-img');
                return img ? { src: img.currentSrc || img.src || '', complete: img.complete, w: img.naturalWidth } : null;
            }""")
            check(scout_logo is not None and scout_logo["complete"] and scout_logo["w"] > 0
                  and "static.lolesports.com/teams/" in scout_logo["src"],
                  f"Scouting Masthead renders live official team logo ({scout_logo['w'] if scout_logo else 0}px)")
            title_fit = page.evaluate("""() => {
                const el = document.getElementById('scout-team-name');
                return el ? { sw: Math.round(el.scrollWidth), cw: Math.round(el.clientWidth) } : null;
            }""")
            check(title_fit is not None and title_fit["sw"] <= title_fit["cw"] + 2,
                  f"Scouting Masthead team title untruncated ({title_fit})")
            check(page.locator("#fearless-shift-mount img").count() >= 6
                  and page.locator("#scout-shift-htw-mount > *").count() >= 1,
                  "FEARLESS SHIFT renders G1-2 vs G3-5 champion portraits & counter imperative strip")
            counter_bg = page.locator("#scout-shift-htw-mount .scout-counter-strip").evaluate(
                "el => getComputedStyle(el).backgroundColor")
            check(counter_bg == "rgb(255, 255, 255)",
                  f"Tab 2 Counter-Imperative strip uses bright #FFFFFF editorial card (bg={counter_bg})")
            check(img_shift["total"] >= 10 and len(img_shift["broken"]) == 0,
                  f"Scouting [FEARLESS SHIFT] images loaded: {img_shift['loaded']}/{img_shift['total']} (broken={img_shift['broken']})")
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_function("() => document.getElementById('fg-toast').classList.contains('hidden')",
                                   timeout=6000)
            p3 = SHOT_DIR / "03_macro_scouting_rift.png"
            page.screenshot(path=str(p3))
            shots.append(p3)

            # Sub-tab 2: CHAMPION TENDENCIES
            page.click("#scout-tab-tendencies")
            page.wait_for_selector("#scout-panel-tendencies:not(.hidden)", timeout=5000)
            img_tend = wait_and_audit_images(page, "#view-scouting")
            check(page.locator("#tendencies-tbody img").count() >= 5 and len(img_tend["broken"]) == 0,
                  f"Scouting [CHAMPION TENDENCIES] portraits loaded: {img_tend['loaded']}/{img_tend['total']} (broken={img_tend['broken']})")

            # Sub-tab 3: COUNTER-PLAYBOOK
            page.click("#scout-tab-playbook")
            page.wait_for_selector("#scout-panel-playbook:not(.hidden)", timeout=5000)
            img_play = wait_and_audit_images(page, "#view-scouting")
            check(page.locator("#htw-scouting-mount > *").count() >= 1
                  and page.locator("#scout-roster-tbody img").count() >= 10
                  and len(img_play["broken"]) == 0,
                  f"Scouting [COUNTER-PLAYBOOK] imperatives & roster portraits loaded: {img_play['loaded']}/{img_play['total']} (broken={img_play['broken']})")

            # Restore default FEARLESS SHIFT tab & export Markdown brief
            page.click("#scout-tab-shift")
            page.wait_for_selector("#scout-panel-shift:not(.hidden)", timeout=5000)
            with page.expect_download(timeout=15000) as dl_info:
                page.click("#btn-export-brief-scout")
            dl = dl_info.value
            brief_path = tmp_dir / dl.suggested_filename
            dl.save_as(str(brief_path))
            brief = brief_path.read_text(encoding="utf-8")
            check(dl.suggested_filename.endswith(".md") and len(brief) > 400,
                  f"brief exported: {dl.suggested_filename} ({len(brief):,} chars)")
            check(brief.lstrip().startswith("#"), "brief is Markdown (starts with a heading)")
            check(GRID_NOTICE in brief, "brief carries the GRID disclaimer")

            # ---------------- TAB 3: MATCH FEED ----------------
            print("[tab 3] MATCH FEED (WORLDS 25 BROADCAST IMPORTER)", flush=True)
            page.click("#tab-btn-ingestor")
            page.wait_for_selector("#view-ingestor.active", timeout=5000)
            feed_hdr_bg = page.locator(".feed-masthead").evaluate("el => getComputedStyle(el).backgroundColor")
            check(feed_hdr_bg == "rgb(255, 255, 255)",
                  f"Tab 3 Match Feed masthead uses bright #FFFFFF Worlds 26 bar (bg={feed_hdr_bg})")
            upload = pick_real_cloud9_file(data_dir) or write_synthetic_upload(tmp_dir)
            is_real = upload.suffix == ".zst"
            print(f"  upload: {'real local GRID series' if is_real else 'synthetic'} "
                  f"{upload.name} ({upload.stat().st_size:,} B)", flush=True)
            with page.expect_response(lambda r: "/api/ingest/upload" in r.url, timeout=60000) as resp_info:
                page.set_input_files("#grid-file-input", str(upload))
            resp = resp_info.value
            check(resp.status == 200, f"POST /api/ingest/upload -> HTTP {resp.status}")
            page.wait_for_selector("#ingestor-output .broadcast-game-strip", timeout=30000)
            n_games = page.locator("#ingestor-output .broadcast-game-strip").count()
            series_meta = text(page, "#ingestor-series-meta")
            check(n_games >= 1, f"parsed Worlds 25 horizontal game strips rendered for {n_games} game(s) ('{series_meta}')")
            img_ingest = wait_and_audit_images(page, "#view-ingestor")
            feed_logos = page.evaluate("""() => {
                const imgs = [...document.querySelectorAll('#ingestor-output img.team-logo-img')];
                return {
                    total: imgs.length,
                    loaded: imgs.filter(i => i.complete && i.naturalWidth > 0 && (i.currentSrc || i.src || '').includes('static.lolesports.com/teams/')).length,
                };
            }""")
            check(feed_logos["total"] >= 2 * n_games and feed_logos["loaded"] == feed_logos["total"],
                  f"Match Feed renders {feed_logos['loaded']}/{feed_logos['total']} live official team logos")
            check(img_ingest["total"] >= 20 and len(img_ingest["broken"]) == 0,
                  f"Tab 3 Match Feed images loaded: {img_ingest['loaded']}/{img_ingest['total']} (broken={img_ingest['broken']})")
            footer_text = page.locator("footer").text_content() or ""
            check(GRID_NOTICE in footer_text and RIOT_NOTICE in footer_text,
                  "footer carries GRID + Riot Legal Jibber Jabber disclaimer")
            page.wait_for_function("() => document.getElementById('fg-toast').classList.contains('hidden')",
                                   timeout=6000)
            page.evaluate("window.scrollTo(0, 0)")
            p4 = SHOT_DIR / "04_grid_ingestor.png"
            page.screenshot(path=str(p4))
            shots.append(p4)

            # ---------------- Global Worlds 25/26 arena broadcast & hygiene audits ----------------
            print("[audit] Worlds 25/26 arena immersion, anti-residue & hygiene", flush=True)
            stage_bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
            check(stage_bg == "rgb(232, 238, 246)",
                  f"Brushed platinum-silver Worlds 25 arena canvas active (body bg={stage_bg})")

            page.click("#tab-btn-draft")
            page.wait_for_timeout(150)
            cobalt_style = page.locator("#btn-load-g3").evaluate(
                "el => { const cs = getComputedStyle(el); return cs.backgroundColor + ' ' + cs.backgroundImage; }")
            check(any(c in cobalt_style for c in ("0, 71, 255", "22, 91, 255", "0, 66, 235")),
                  f"Riot Electric Cobalt active on #btn-load-g3 ({cobalt_style[:90]})")
            perch_bg = page.locator(".bp-perch-bar").evaluate("el => getComputedStyle(el).backgroundColor")
            check(perch_bg == "rgba(0, 0, 0, 0)",
                  f"Transparent ban-perch strip (0 dead black moat; .bp-perch-bar bg={perch_bg})")
            lower_third_bg = page.locator(".bp-vertical-grid").evaluate("el => getComputedStyle(el).backgroundColor")
            lt_rgb = [int(x) for x in re.findall(r"\d+", lower_third_bg)[:3]]
            check(len(lt_rgb) >= 3 and max(lt_rgb) <= 24,
                  f"Dark obsidian 5v5 broadcast lower-third active (.bp-vertical-grid bg={lower_third_bg})")
            moire_ok = page.evaluate("""() => {
                const els = [...document.querySelectorAll('.worlds-moire-cobalt')];
                return els.some(el => (getComputedStyle(el).backgroundImage || '').includes('linear-gradient'));
            }""")
            check(moire_ok, "Worlds 24/25 luminous optical moire accent active")
            arena_ok = page.evaluate("""() => {
                const els = [...document.querySelectorAll('.worlds-arena-bg')];
                const hasArena = els.some(el => (getComputedStyle(el).backgroundImage || '').includes('radial-gradient'));
                const hasOldGrid = document.querySelectorAll('.worlds-blueprint-bg').length > 0;
                return hasArena && !hasOldGrid;
            }""")
            check(arena_ok, "Worlds 25 volumetric arena studio backdrop active (0 Swiss graph-paper grid)")

            for tab_id, tab_label in (("#tab-btn-draft", "draft"), ("#tab-btn-scouting", "scouting"), ("#tab-btn-ingestor", "match-feed")):
                page.click(tab_id)
                page.wait_for_timeout(200)
                audit = page.evaluate(WORLDS25_AUDIT_JS)
                check(audit["radiusCount"] == 0,
                      f"{tab_label}: border-radius == 0px on all {audit['checked']} visible boxes (offenders={audit['radiusOffenders'][:3]})")
                check(audit["dashedCount"] == 0,
                      f"{tab_label}: 0 dashed borders (offenders={audit['dashedOffenders'][:3]})")
                check(audit["monoCount"] == 0,
                      f"{tab_label}: 0 monospace fonts on visible UI (offenders={audit['monoOffenders'][:3]})")
                check(audit["numberedCount"] == 0,
                      f"{tab_label}: 0 Swiss 01/02/03/04 numbered prefixes (offenders={audit['numberedHeaders'][:3]})")
                check(audit["roundedRectCount"] == 0, f"{tab_label}: 0 rounded SVG rects")
                overflow = page.evaluate("() => document.documentElement.scrollWidth")
                check(overflow <= VIEWPORT["width"], f"{tab_label}: no horizontal overflow (scrollWidth={overflow})")
                vis_moire = page.evaluate("""() => {
                    return [...document.querySelectorAll('.worlds-moire-cobalt, .worlds-moire-crimson')]
                        .filter(el => el.offsetParent !== null).length;
                }""")
                check(vis_moire <= 1, f"{tab_label}: anti-repetition moire cap <= 1 visible (found={vis_moire})")
                bad_img_hosts = page.evaluate("""() => {
                    return [...document.querySelectorAll('img')]
                        .map(i => i.currentSrc || i.src || '')
                        .filter(s => s && !s.startsWith('data:')
                                  && !s.includes('ddragon.leagueoflegends.com')
                                  && !s.includes('static.lolesports.com'));
                }""")
                check(len(bad_img_hosts) == 0,
                      f"{tab_label}: 100% official Riot CDN images (unexpected={bad_img_hosts[:3]})")

            prov_right = page.locator("#provenance-badge").evaluate("el => Math.round(el.getBoundingClientRect().right)")
            check(prov_right <= VIEWPORT["width"], f"header provenance fits within 1440px (right={prov_right})")
            body_text = page.evaluate("() => document.body.innerText")
            local_user = (os.environ.get("USERNAME") or os.environ.get("USER") or "").strip()
            user_leaked = bool(local_user and len(local_user) >= 3 and local_user in body_text)
            path_leaked = ("C:\\Users" in body_text) or ("/Users/" in body_text)
            check(not user_leaked and not path_leaked, "no local OS username / path leaks")

            t_flow = time.perf_counter() - t0
            context.close()
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()

    check(not console_errors, f"0 console errors ({len(console_errors)}: {console_errors[:3]})")
    check(not page_errors, f"0 page errors ({len(page_errors)}: {page_errors[:3]})")
    check(not failed_requests, f"0 failed requests ({len(failed_requests)}: {failed_requests[:3]})")
    check(not bad_responses, f"0 HTTP >= 400 responses ({len(bad_responses)}: {bad_responses[:3]})")

    copy_dir = Path(args.copy_to).resolve() if args.copy_to else None
    for old_name in SUPERSEDED_SHOTS:
        for base_dir in ([SHOT_DIR, copy_dir] if copy_dir else [SHOT_DIR]):
            stale = base_dir / old_name
            if stale.is_file():
                stale.unlink()
    for p in shots:
        print(f"  saved {p.relative_to(REPO_ROOT).as_posix()} ({p.stat().st_size:,} B)")
        if copy_dir:
            copy_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, copy_dir / p.name)

    total = len(check.results)
    passed = total - len(check.failed)
    print(f"\nRESULT: {passed}/{total} checks passed; browser flow {t_flow:.2f}s")
    if check.failed:
        print("FAILED:\n  - " + "\n  - ".join(check.failed))
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="FearlessGrid Playwright E2E verification")
    parser.add_argument("--data-dir", default=None, help="Local stl-hackathon-2026-grid-starter checkout")
    parser.add_argument("--copy-to", default=None, help="Optional extra directory to copy screenshots into")
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
