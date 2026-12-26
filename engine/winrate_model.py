"""Live Draft Win-Probability Model & Data-Backed "How to Win" Counter Engine.

Computes transparent, additive-to-logistic Blue vs. Red win probabilities at
every step (0..20) of a Hard Fearless BO5 draft, decomposing each prediction into
six coach-auditable factors:
  1. Side Selection Bias (real GRID Blue vs. Red baseline + team side split)
  2. Team Baseline Form (shrunk historical team win rate + head-to-head signal)
  3. Champion & Roster Mastery (GRID champion win rate + player-specific comfort)
  4. Synergy & Matchup Counters (real GRID pair synergy & head-to-head counters)
  5. Composition Balance (AP/AD split, Engage, Frontline, Scaling, Flex value)
  6. Hard Fearless Pool Pressure (Games 2-5 pool exhaustion & pinch-trap squeeze)

Also ranks Top-5 Ban / Pick recommendations by expected +Δ% win-probability
impact and generates numeric, data-grounded "How to Win" coaching callouts.
"""

from __future__ import annotations

import math
from typing import Any, Mapping

from engine.fearless_engine import (
    DRAFT_SEQUENCE,
    ROLES,
    FearlessSeriesState,
    all_known_champions,
    analyze_flex_ambiguity,
    analyze_pool_exhaustion,
    assign_roles,
    audit_comp_profile,
    get_champion_profile,
    normalize_champion_name,
    normalize_role,
)


def _sigmoid(x: float) -> float:
    x_clamped = max(-12.0, min(12.0, x))
    return 1.0 / (1.0 + math.exp(-x_clamped))


def _logit(p: float) -> float:
    p_clamped = max(0.02, min(0.98, p))
    return math.log(p_clamped / (1.0 - p_clamped))


def _shrunk_wr(wins: float, games: float, prior: float = 0.50, prior_weight: float = 8.0) -> float:
    """Empirical Bayes shrinkage toward `prior` so 1-0 picks don't dominate."""
    return (wins + prior * prior_weight) / max(1.0, games + prior_weight)


def _pair_key(a: str, b: str) -> str:
    ca, cb = normalize_champion_name(a), normalize_champion_name(b)
    return f"{ca}|{cb}" if ca <= cb else f"{cb}|{ca}"


class DraftWinrateModel:
    """Live win-probability & counterfactual draft recommendation engine."""

    def __init__(self, bundle: Mapping[str, Any]) -> None:
        self.bundle = bundle
        self.teams: dict[str, dict[str, Any]] = dict(bundle.get("teams") or {})
        self.global_stats: dict[str, Any] = dict(bundle.get("global_stats") or {})
        self.champions_raw: dict[str, dict[str, Any]] = {}
        for k, v in (bundle.get("champions") or {}).items():
            canon = normalize_champion_name(str(v.get("name") or k))
            if canon:
                self.champions_raw[canon] = v

        pairs = bundle.get("champion_pairs") or {}
        self.synergy_pairs: dict[str, dict[str, Any]] = {}
        for raw_key, stats in (pairs.get("synergy") or {}).items():
            parts = raw_key.split("|")
            if len(parts) == 2:
                self.synergy_pairs[_pair_key(parts[0], parts[1])] = stats

        # Counters: key "A|B" stores {games, a_wins} where A is left, B is right
        self.counter_pairs: dict[tuple[str, str], tuple[int, int]] = {}
        for raw_key, stats in (pairs.get("counters") or {}).items():
            parts = raw_key.split("|")
            if len(parts) == 2:
                ca, cb = normalize_champion_name(parts[0]), normalize_champion_name(parts[1])
                games = int(stats.get("games", 0))
                a_wins = int(stats.get("a_wins", 0))
                if games > 0:
                    self.counter_pairs[(ca, cb)] = (games, a_wins)
                    self.counter_pairs[(cb, ca)] = (games, games - a_wins)

        self.blue_global_wr = float(self.global_stats.get("blue_win_rate", 0.525))
        # Precompute team helper indices for fast recommendation scoring
        self._team_pools_cache: dict[str, dict[str, list[dict[str, Any]]]] = {}
        self._team_player_names_cache: dict[str, dict[str, str]] = {}
        self._team_champ_stats_cache: dict[str, dict[str, dict[str, Any]]] = {}
        self._build_team_caches()

    def _build_team_caches(self) -> None:
        for tid, team in self.teams.items():
            roster = team.get("current_roster") or {}
            role_pools: dict[str, list[dict[str, Any]]] = {r: [] for r in ROLES}
            player_names: dict[str, str] = {}
            champ_stats: dict[str, dict[str, Any]] = {}

            for raw_role, pdata in roster.items():
                role = normalize_role(raw_role)
                if not role or not isinstance(pdata, Mapping):
                    continue
                player_names[role] = str(pdata.get("name") or f"{team.get('short_code', 'TEAM')} {role}")
                entries: list[dict[str, Any]] = []
                for item in pdata.get("pool") or []:
                    cname = normalize_champion_name(str(item.get("champion", "")))
                    if not cname:
                        continue
                    games = int(item.get("games", 1))
                    wins = int(item.get("wins", round(games * float(item.get("win_rate", 0.5)))))
                    wr = float(item.get("win_rate", wins / max(1, games)))
                    rec = {
                        "champion": cname,
                        "games": games,
                        "wins": wins,
                        "win_rate": round(wr, 4),
                        "g12": int(item.get("g12", 0)),
                        "g35": int(item.get("g35", 0)),
                    }
                    entries.append(rec)
                    # Track best player mastery for this champion on this team
                    prev = champ_stats.get(cname)
                    if prev is None or games > prev["games"]:
                        champ_stats[cname] = {**rec, "role": role, "player": player_names[role]}
                role_pools[role] = sorted(entries, key=lambda x: (-x["games"], -x["win_rate"]))

            # Also merge team-level top_picks into champ_stats if missing
            dt = team.get("draft_tendencies") or {}
            for item in dt.get("top_picks") or []:
                cname = normalize_champion_name(str(item.get("champion", "")))
                if cname and cname not in champ_stats:
                    games = int(item.get("games", item.get("count", 1)))
                    wins = int(item.get("wins", round(games * float(item.get("win_rate", 0.5)))))
                    champ_stats[cname] = {
                        "champion": cname,
                        "games": games,
                        "wins": wins,
                        "win_rate": round(wins / max(1, games), 4),
                        "role": get_champion_profile(cname).primary_role,
                        "player": team.get("short_code") or team.get("name") or "Roster",
                    }

            self._team_pools_cache[tid] = role_pools
            self._team_player_names_cache[tid] = player_names
            self._team_champ_stats_cache[tid] = champ_stats

    def get_team(self, team_id: str) -> dict[str, Any]:
        if team_id in self.teams:
            return self.teams[team_id]
        # Allow lookup by name or short_code
        needle = team_id.strip().lower()
        for t in self.teams.values():
            if str(t.get("name", "")).lower() == needle or str(t.get("short_code", "")).lower() == needle:
                return t
        return {
            "id": team_id,
            "name": team_id,
            "short_code": team_id[:4].upper(),
            "games_played": 0,
            "games_won": 0,
            "win_rate": 0.50,
            "blue_games": 0,
            "blue_wins": 0,
            "red_games": 0,
            "red_wins": 0,
            "draft_tendencies": {},
            "current_roster": {},
            "head_to_head": {},
        }

    def get_team_role_pools(self, team_id: str) -> dict[str, list[dict[str, Any]]]:
        t = self.get_team(team_id)
        return self._team_pools_cache.get(str(t.get("id")), {r: [] for r in ROLES})

    def get_team_player_names(self, team_id: str) -> dict[str, str]:
        t = self.get_team(team_id)
        return self._team_player_names_cache.get(str(t.get("id")), {})

    def get_team_champ_stats(self, team_id: str) -> dict[str, dict[str, Any]]:
        t = self.get_team(team_id)
        return self._team_champ_stats_cache.get(str(t.get("id")), {})

    def _champion_global_wr(self, champ: str, side: str | None = None) -> tuple[float, int]:
        rec = self.champions_raw.get(normalize_champion_name(champ))
        if not rec:
            return 0.50, 0
        if side == "blue" and int(rec.get("blue_picks", 0)) >= 8:
            g = int(rec["blue_picks"])
            w = int(rec.get("blue_wins", round(g * 0.5)))
            return _shrunk_wr(w, g, prior=self.blue_global_wr, prior_weight=12.0), g
        if side == "red" and int(rec.get("red_picks", 0)) >= 8:
            g = int(rec["red_picks"])
            w = int(rec.get("red_wins", round(g * 0.5)))
            return _shrunk_wr(w, g, prior=1.0 - self.blue_global_wr, prior_weight=12.0), g
        g = int(rec.get("games_picked", 0))
        w = int(rec.get("games_won", round(g * float(rec.get("win_rate", 0.5)))))
        return _shrunk_wr(w, g, prior=0.50, prior_weight=14.0), g

    def _team_champ_edge(self, team_id: str, champ: str, side: str, game_number: int) -> float:
        """Compute logit contribution of a picked champion for `team_id` on `side`."""
        canon = normalize_champion_name(champ)
        global_wr, _ = self._champion_global_wr(canon, side=side)
        # Base champion strength centered on expected side WR
        side_baseline = self.blue_global_wr if side == "blue" else (1.0 - self.blue_global_wr)
        meta_edge = (global_wr - side_baseline) * 1.6

        # Team/player mastery signal from real GRID history
        t_stats = self.get_team_champ_stats(team_id).get(canon)
        mastery_edge = 0.0
        if t_stats:
            g = int(t_stats.get("games", 0))
            w = int(t_stats.get("wins", 0))
            shrunk = _shrunk_wr(w, g, prior=0.50, prior_weight=6.0)
            comfort_bonus = min(0.08, math.log1p(g) * 0.028)
            mastery_edge = (shrunk - 0.50) * 1.45 + comfort_bonus
            # Extra Fearless reward if player has proven Games 3-5 success on this pick
            if game_number >= 3 and int(t_stats.get("g35", 0)) >= 2:
                mastery_edge += 0.03
        else:
            # Slight unfamiliarity penalty in Games 3-5 if forced off proven pool
            if game_number >= 3 and self.get_team_champ_stats(team_id):
                mastery_edge = -0.055

        return meta_edge + mastery_edge

    def _ban_denial_value(self, target_team_id: str, banned_champ: str, game_number: int) -> float:
        """Positive logit edge gained by banning a high-impact comfort pick of `target_team_id`."""
        canon = normalize_champion_name(banned_champ)
        t_stats = self.get_team_champ_stats(target_team_id).get(canon)
        team = self.get_team(target_team_id)
        dt = team.get("draft_tendencies") or {}
        # Check if historically target-banned against this team
        target_ban_count = 0
        for item in dt.get("top_bans_against_team") or []:
            if normalize_champion_name(str(item.get("champion", ""))) == canon:
                target_ban_count = int(item.get("count", item.get("games", 0)))
                break

        val = 0.0
        if t_stats:
            g = int(t_stats.get("games", 0))
            w = int(t_stats.get("wins", 0))
            shrunk = _shrunk_wr(w, g, prior=0.50, prior_weight=6.0)
            # High-frequency + high-WR comfort ban creates real draft advantage
            val += min(0.085, math.log1p(g) * 0.022) + max(0.0, shrunk - 0.50) * 0.55
        if target_ban_count >= 3:
            val += min(0.05, target_ban_count * 0.004)
        # Global presence bonus (denying S-tier contested pick)
        champ_rec = self.champions_raw.get(canon)
        if champ_rec:
            pres = float(champ_rec.get("presence_rate", 0.0))
            if pres >= 0.35:
                val += 0.025
        # Fearless G3-5 bans hurt slightly more because pool is already narrow
        if game_number >= 3 and val > 0:
            val *= 1.15
        return min(0.14, val)

    def _comp_balance_logit(self, picks: list[str], flex_info: Mapping[str, Any]) -> float:
        if not picks:
            return 0.0
        audit = audit_comp_profile(picks)
        n = audit["pick_count"]
        score = 0.0
        # Reward balanced AD/AP spread once >=3 picks exist
        if n >= 3:
            imbalance = abs(audit["ad_pct"] - 50.0)
            if imbalance <= 20.0:
                score += 0.05
            elif imbalance >= 32.0:
                score -= 0.11
            elif imbalance >= 25.0:
                score -= 0.05
        # Reward engage + frontline reliability as draft crystallizes
        if n >= 3:
            if audit["engage_score"] >= 70.0:
                score += 0.06
            elif audit["engage_score"] < 45.0 and n >= 4:
                score -= 0.09
            if audit["frontline_score"] >= 65.0:
                score += 0.05
            elif audit["frontline_score"] < 42.0 and n >= 4:
                score -= 0.10
        # Reward active flex ambiguity during unfinished drafts (Phase 1 / early Phase 2)
        if n < 5:
            score += min(0.07, float(flex_info.get("flex_score", 0.0)) * 0.0012)
        # Penalize duplicate single-role lockouts (e.g., drafting two pure ADCs accidentally)
        assigned = assign_roles(picks)
        if len(assigned) < len(picks):
            score -= 0.25 * (len(picks) - len(assigned))
        return score

    def _synergy_and_counter_logit(self, blue_picks: list[str], red_picks: list[str]) -> tuple[float, str]:
        """Compute logit delta from real GRID champion synergy & matchup counters."""
        blue_syn = 0.0
        red_syn = 0.0
        counter_delta = 0.0
        notes: list[str] = []

        for i in range(len(blue_picks)):
            for j in range(i + 1, len(blue_picks)):
                stats = self.synergy_pairs.get(_pair_key(blue_picks[i], blue_picks[j]))
                if stats:
                    g = int(stats.get("games", 0))
                    w = int(stats.get("wins", 0))
                    edge = (_shrunk_wr(w, g, 0.50, 10.0) - 0.50) * 1.15
                    blue_syn += edge
                    if abs(edge) >= 0.04 and len(notes) < 2:
                        notes.append(f"Blue duo {blue_picks[i]}+{blue_picks[j]} ({w}/{g}W)")

        for i in range(len(red_picks)):
            for j in range(i + 1, len(red_picks)):
                stats = self.synergy_pairs.get(_pair_key(red_picks[i], red_picks[j]))
                if stats:
                    g = int(stats.get("games", 0))
                    w = int(stats.get("wins", 0))
                    edge = (_shrunk_wr(w, g, 0.50, 10.0) - 0.50) * 1.15
                    red_syn += edge
                    if abs(edge) >= 0.04 and len(notes) < 3:
                        notes.append(f"Red duo {red_picks[i]}+{red_picks[j]} ({w}/{g}W)")

        for bp in blue_picks:
            for rp in red_picks:
                pair = self.counter_pairs.get((bp, rp))
                if pair:
                    g, b_wins = pair
                    edge = (_shrunk_wr(b_wins, g, 0.50, 10.0) - 0.50) * 0.95
                    counter_delta += edge
                    if abs(edge) >= 0.045 and len(notes) < 4:
                        notes.append(f"{bp} vs {rp} ({b_wins}/{g} Blue)")

        total = max(-0.55, min(0.55, (blue_syn - red_syn) + counter_delta))
        detail = "; ".join(notes) if notes else "Neutral pairwise synergy & matchup history so far."
        return total, detail

    def _compute_snapshot_winrate(
        self,
        blue_team_id: str,
        red_team_id: str,
        game_number: int,
        blue_bans: list[str],
        red_bans: list[str],
        blue_picks: list[str],
        red_picks: list[str],
        unavailable_map: Mapping[str, str],
    ) -> dict[str, Any]:
        """Core single-point winrate calculation with transparent factor decomposition."""
        blue_team = self.get_team(blue_team_id)
        red_team = self.get_team(red_team_id)

        # 1. Side Selection Bias (global GRID blue side WR + team side splits)
        b_blue_wr = _shrunk_wr(
            float(blue_team.get("blue_wins", 0)),
            float(blue_team.get("blue_games", 0)),
            prior=self.blue_global_wr,
            prior_weight=16.0,
        )
        r_red_wr = _shrunk_wr(
            float(red_team.get("red_wins", 0)),
            float(red_team.get("red_games", 0)),
            prior=1.0 - self.blue_global_wr,
            prior_weight=16.0,
        )
        # Combine global blue edge with relative side comfort
        side_logit = _logit(self.blue_global_wr) + ((b_blue_wr - self.blue_global_wr) - (r_red_wr - (1.0 - self.blue_global_wr))) * 1.15
        side_logit = max(-0.35, min(0.35, side_logit))

        # 2. Team Baseline Form + H2H
        b_wr = _shrunk_wr(float(blue_team.get("games_won", 0)), float(blue_team.get("games_played", 0)), 0.50, 14.0)
        r_wr = _shrunk_wr(float(red_team.get("games_won", 0)), float(red_team.get("games_played", 0)), 0.50, 14.0)
        baseline_logit = (b_wr - r_wr) * 2.1
        # Head-to-head tie-breaker
        h2h = (blue_team.get("head_to_head") or {}).get(str(red_team.get("id")))
        h2h_note = ""
        if h2h and int(h2h.get("games_played", 0)) >= 2:
            h_g = int(h2h["games_played"])
            h_w = int(h2h.get("games_won", 0))
            baseline_logit += (_shrunk_wr(h_w, h_g, 0.50, 8.0) - 0.50) * 0.9
            h2h_note = f" | H2H {h_w}-{h_g - h_w}"
        baseline_logit = max(-0.55, min(0.55, baseline_logit))

        # 3. Champion Mastery & Ban Denial
        blue_pick_logit = sum(self._team_champ_edge(blue_team_id, c, "blue", game_number) for c in blue_picks)
        red_pick_logit = sum(self._team_champ_edge(red_team_id, c, "red", game_number) for c in red_picks)
        blue_ban_logit = sum(self._ban_denial_value(red_team_id, c, game_number) for c in blue_bans)
        red_ban_logit = sum(self._ban_denial_value(blue_team_id, c, game_number) for c in red_bans)
        mastery_logit = max(-0.90, min(0.90, (blue_pick_logit - red_pick_logit) + (blue_ban_logit - red_ban_logit)))

        # 4. Synergy & Matchup Counters
        synergy_logit, synergy_detail = self._synergy_and_counter_logit(blue_picks, red_picks)

        # 5. Composition Balance & Flex Ambiguity
        blue_flex = analyze_flex_ambiguity(blue_picks)
        red_flex = analyze_flex_ambiguity(red_picks)
        comp_logit = max(-0.45, min(0.45, self._comp_balance_logit(blue_picks, blue_flex) - self._comp_balance_logit(red_picks, red_flex)))

        # 6. Hard Fearless Fatigue & Pool Exhaustion Pressure
        blue_exhaust = analyze_pool_exhaustion(
            self.get_team_role_pools(blue_team_id),
            unavailable_map,
            blue_picks,
            team_name=str(blue_team.get("name", blue_team_id)),
            player_names=self.get_team_player_names(blue_team_id),
        )
        red_exhaust = analyze_pool_exhaustion(
            self.get_team_role_pools(red_team_id),
            unavailable_map,
            red_picks,
            team_name=str(red_team.get("name", red_team_id)),
            player_names=self.get_team_player_names(red_team_id),
        )

        # Historical G3-5 Fearless resilience delta
        b_fs = (blue_team.get("draft_tendencies") or {}).get("fearless_shift") or {}
        r_fs = (red_team.get("draft_tendencies") or {}).get("fearless_shift") or {}
        g35_resilience = 0.0
        if game_number >= 3:
            b_g35_g = int(b_fs.get("g35_games", 0))
            r_g35_g = int(r_fs.get("g35_games", 0))
            b_g35_wr = _shrunk_wr(b_g35_g * float(b_fs.get("g35_win_rate", 0.5)), b_g35_g, b_wr, 10.0)
            r_g35_wr = _shrunk_wr(r_g35_g * float(r_fs.get("g35_win_rate", 0.5)), r_g35_g, r_wr, 10.0)
            g35_resilience = ((b_g35_wr - b_wr) - (r_g35_wr - r_wr)) * 1.4

        # Live pinch-trap pressure: every unfilled lane pinched hurts that team
        pinch_delta = (red_exhaust["pinch_count"] - blue_exhaust["pinch_count"]) * 0.095
        exhaust_delta = (red_exhaust["overall_exhaustion_pct"] - blue_exhaust["overall_exhaustion_pct"]) * 0.0055
        fearless_logit = max(-0.50, min(0.50, g35_resilience + pinch_delta + exhaust_delta))

        total_logit = side_logit + baseline_logit + mastery_logit + synergy_logit + comp_logit + fearless_logit
        blue_prob = _sigmoid(total_logit)
        # Keep display probability cleanly bounded within [5.0, 95.0]
        blue_pct = round(max(5.0, min(95.0, blue_prob * 100.0)), 1)
        red_pct = round(100.0 - blue_pct, 1)

        # Decompose exact percentage points proportionally to each factor's logit share
        raw_factors = [
            (
                "side_bias",
                "Side Selection Bias",
                side_logit,
                f"GRID Blue baseline {self.blue_global_wr * 100:.1f}% | {blue_team.get('short_code', 'BLU')} Blue {b_blue_wr * 100:.1f}% vs {red_team.get('short_code', 'RED')} Red {r_red_wr * 100:.1f}%",
            ),
            (
                "team_baseline",
                "Team Baseline Form",
                baseline_logit,
                f"{blue_team.get('short_code', 'BLU')} {b_wr * 100:.1f}% WR vs {red_team.get('short_code', 'RED')} {r_wr * 100:.1f}% WR{h2h_note}",
            ),
            (
                "roster_mastery",
                "Champion Mastery & Bans",
                mastery_logit,
                f"Picks ({len(blue_picks)}v{len(red_picks)}) + Ban denial ({len(blue_bans)}v{len(red_bans)}) grounded in GRID player histories",
            ),
            (
                "synergy_counter",
                "Synergy & Counters",
                synergy_logit,
                synergy_detail,
            ),
            (
                "comp_balance",
                "Comp Balance & Flex",
                comp_logit,
                f"Blue flex {blue_flex['flex_score']:.0f} vs Red flex {red_flex['flex_score']:.0f}; AD/AP, engage & frontline profile",
            ),
            (
                "fearless_fatigue",
                "Fearless Pool Pressure",
                fearless_logit,
                f"Game {game_number}: Blue {blue_exhaust['overall_exhaustion_pct']:.0f}% exhausted ({blue_exhaust['pinch_count']} pinch) vs Red {red_exhaust['overall_exhaustion_pct']:.0f}% ({red_exhaust['pinch_count']} pinch)",
            ),
        ]

        total_shift_pct = blue_pct - 50.0
        sum_logits = sum(f[2] for f in raw_factors)
        factors_out: list[dict[str, Any]] = []
        for key, label, f_logit, detail in raw_factors:
            if abs(sum_logits) > 1e-6:
                contrib_pct = round(total_shift_pct * (f_logit / sum_logits), 1)
            else:
                contrib_pct = round(f_logit * 25.0, 1)
            factors_out.append(
                {
                    "key": key,
                    "label": label,
                    "blue_delta_pct": contrib_pct,
                    "detail": detail,
                }
            )

        return {
            "blue_win_prob": blue_pct,
            "red_win_prob": red_pct,
            "total_logit": round(total_logit, 4),
            "factors": factors_out,
            "pool_exhaustion": {"blue": blue_exhaust, "red": red_exhaust},
            "flex_analysis": {"blue": blue_flex, "red": red_flex},
        }

    def predict_winrate(self, state: FearlessSeriesState, include_timeline: bool = True) -> dict[str, Any]:
        """Predict live Blue vs. Red win probability + step-over-step delta & timeline."""
        game = state.current_game
        lockouts = state.get_global_lockouts(game.game_number)

        # Replay step-by-step from step 0..current to build exact delta & timeline
        base_unavail = {c: f"LOCKED_G{gn}" for c, gn in lockouts.items()}
        timeline: list[dict[str, Any]] = []

        b_bans: list[str] = []
        r_bans: list[str] = []
        b_picks: list[str] = []
        r_picks: list[str] = []
        unavail = dict(base_unavail)

        snap_prev: dict[str, Any] | None = None
        snap_curr = self._compute_snapshot_winrate(
            game.blue_team_id,
            game.red_team_id,
            game.game_number,
            b_bans,
            r_bans,
            b_picks,
            r_picks,
            unavail,
        )
        if include_timeline:
            timeline.append({"step": 0, "label": "START", "blue_win_prob": snap_curr["blue_win_prob"]})

        for idx, act in enumerate(game.actions):
            snap_prev = snap_curr
            if act.action == "ban":
                if act.side == "blue":
                    b_bans.append(act.champion)
                else:
                    r_bans.append(act.champion)
                unavail[act.champion] = "BANNED"
            else:
                if act.side == "blue":
                    b_picks.append(act.champion)
                else:
                    r_picks.append(act.champion)
                unavail[act.champion] = f"PICKED_{act.side.upper()}"

            # Compute intermediate timeline steps (fast) or final two steps
            if include_timeline or idx >= len(game.actions) - 2:
                snap_curr = self._compute_snapshot_winrate(
                    game.blue_team_id,
                    game.red_team_id,
                    game.game_number,
                    b_bans,
                    r_bans,
                    b_picks,
                    r_picks,
                    unavail,
                )
                if include_timeline:
                    timeline.append(
                        {
                            "step": idx + 1,
                            "label": f"{act.slot_code} {act.champion}",
                            "side": act.side,
                            "action": act.action,
                            "champion": act.champion,
                            "blue_win_prob": snap_curr["blue_win_prob"],
                        }
                    )

        prev_blue = snap_prev["blue_win_prob"] if snap_prev else snap_curr["blue_win_prob"]
        delta_blue = round(snap_curr["blue_win_prob"] - prev_blue, 1)
        if delta_blue > 0:
            delta_label = f"+{delta_blue:.1f}% BLUE"
        elif delta_blue < 0:
            delta_label = f"+{abs(delta_blue):.1f}% RED"
        else:
            delta_label = "0.0% EVEN"

        last_action = game.actions[-1].to_dict() if game.actions else None
        return {
            "blue_win_prob": snap_curr["blue_win_prob"],
            "red_win_prob": snap_curr["red_win_prob"],
            "prev_blue_win_prob": prev_blue,
            "delta_blue_pct": delta_blue,
            "delta_label": delta_label,
            "last_action": last_action,
            "factors": snap_curr["factors"],
            "timeline": timeline,
            "_pool_exhaustion": snap_curr["pool_exhaustion"],
            "_flex_analysis": snap_curr["flex_analysis"],
        }

    def recommend_next_actions(
        self,
        state: FearlessSeriesState,
        top_k: int = 5,
    ) -> dict[str, Any]:
        """Rank Top-K optimal bans or picks for the next slot by counterfactual +Δ% WR."""
        game = state.current_game
        next_slot = game.next_slot
        if next_slot is None:
            return {
                "acting_side": None,
                "acting_team_name": None,
                "action_type": "complete",
                "slot_code": "DONE",
                "top_actions": [],
            }

        acting_side = next_slot.side
        opp_side = "red" if acting_side == "blue" else "blue"
        acting_team_id = game.blue_team_id if acting_side == "blue" else game.red_team_id
        opp_team_id = game.red_team_id if acting_side == "blue" else game.blue_team_id
        acting_team = self.get_team(acting_team_id)
        opp_team = self.get_team(opp_team_id)

        unavail = state.get_unavailable_map(game.game_number)
        base_snap = self._compute_snapshot_winrate(
            game.blue_team_id,
            game.red_team_id,
            game.game_number,
            list(game.blue_bans),
            list(game.red_bans),
            list(game.blue_picks),
            list(game.red_picks),
            unavail,
        )
        base_blue = base_snap["blue_win_prob"]
        base_acting = base_blue if acting_side == "blue" else base_snap["red_win_prob"]

        # Build high-signal candidate set (up to ~42 strong legal candidates for <15ms runtime)
        candidates: list[str] = []
        seen: set[str] = set()

        def _add_cand(name: str) -> None:
            c = normalize_champion_name(name)
            if c and c not in unavail and c not in seen:
                seen.add(c)
                candidates.append(c)

        acting_picks = game.blue_picks if acting_side == "blue" else game.red_picks
        opp_picks = game.red_picks if acting_side == "blue" else game.blue_picks
        acting_filled_roles = set(assign_roles(acting_picks).keys())
        opp_filled_roles = set(assign_roles(opp_picks).keys())
        acting_open_roles = [r for r in ROLES if r not in acting_filled_roles]
        opp_open_roles = [r for r in ROLES if r not in opp_filled_roles]

        if next_slot.action == "ban":
            # Prioritize opponent's open-role comfort picks, target bans against opp, & high-presence meta
            opp_pools = self.get_team_role_pools(opp_team_id)
            for role in opp_open_roles:
                for entry in opp_pools.get(role, [])[:6]:
                    _add_cand(entry["champion"])
            opp_dt = opp_team.get("draft_tendencies") or {}
            for item in (opp_dt.get("top_bans_against_team") or [])[:10]:
                _add_cand(str(item.get("champion", "")))
            for item in (opp_dt.get("first_pick_b1") or [])[:6]:
                _add_cand(str(item.get("champion", "")))
            for item in (opp_dt.get("top_picks") or [])[:10]:
                _add_cand(str(item.get("champion", "")))
        else:
            # Prioritize acting team's open-role comfort picks + strong meta picks for open roles
            acting_pools = self.get_team_role_pools(acting_team_id)
            for role in acting_open_roles:
                for entry in acting_pools.get(role, [])[:7]:
                    _add_cand(entry["champion"])
            acting_dt = acting_team.get("draft_tendencies") or {}
            for item in (acting_dt.get("top_picks") or [])[:12]:
                _add_cand(str(item.get("champion", "")))

        # Top global presence champions matching open roles
        target_open_roles = set(opp_open_roles if next_slot.action == "ban" else acting_open_roles)
        sorted_meta = sorted(
            self.champions_raw.values(),
            key=lambda x: (-float(x.get("presence_rate", 0.0)), -int(x.get("games_picked", 0))),
        )
        for rec in sorted_meta:
            if len(candidates) >= 40:
                break
            cname = normalize_champion_name(str(rec.get("name", "")))
            prof = get_champion_profile(cname)
            if not target_open_roles or (set(prof.roles) & target_open_roles):
                _add_cand(cname)

        # Fallback to full canonical LoL roster if bundle pool is heavily depleted (e.g. G4-5 or minimal bundle)
        if len(candidates) < 20:
            for cname in all_known_champions():
                if len(candidates) >= 35:
                    break
                prof = get_champion_profile(cname)
                if not target_open_roles or (set(prof.roles) & target_open_roles):
                    _add_cand(cname)

        # Evaluate counterfactual win probability for every candidate
        scored: list[dict[str, Any]] = []
        opp_exhaust_base = base_snap["pool_exhaustion"][opp_side]
        opp_role_rem_before = {r["role"]: r["remaining_count"] for r in opp_exhaust_base["roles"]}

        for champ in candidates:
            b_bans = list(game.blue_bans)
            r_bans = list(game.red_bans)
            b_picks = list(game.blue_picks)
            r_picks = list(game.red_picks)
            next_unavail = dict(unavail)

            if next_slot.action == "ban":
                if acting_side == "blue":
                    b_bans.append(champ)
                else:
                    r_bans.append(champ)
                next_unavail[champ] = "BANNED"
            else:
                if acting_side == "blue":
                    b_picks.append(champ)
                else:
                    r_picks.append(champ)
                next_unavail[champ] = f"PICKED_{acting_side.upper()}"

            # Skip picks that duplicate an already filled single-role slot
            if next_slot.action == "pick":
                new_picks = b_picks if acting_side == "blue" else r_picks
                if len(assign_roles(new_picks)) < len(new_picks):
                    continue
                # Ensure candidate actually fits an open role (via profile or team history)
                prof_check = get_champion_profile(champ)
                t_c = self.get_team_champ_stats(acting_team_id).get(champ)
                cand_roles = set(prof_check.roles)
                if t_c and t_c.get("role"):
                    cand_roles.add(str(t_c["role"]))
                if acting_open_roles and not (cand_roles & set(acting_open_roles)):
                    continue

            proj = self._compute_snapshot_winrate(
                game.blue_team_id,
                game.red_team_id,
                game.game_number,
                b_bans,
                r_bans,
                b_picks,
                r_picks,
                next_unavail,
            )
            proj_blue = proj["blue_win_prob"]
            proj_acting = proj_blue if acting_side == "blue" else proj["red_win_prob"]
            delta_acting = round(proj_acting - base_acting, 1)

            # Tie-breaker score using exact logit delta so ordering is crisp even at 0.1% ties
            logit_delta = (proj["total_logit"] - base_snap["total_logit"]) * (1.0 if acting_side == "blue" else -1.0)
            prof = get_champion_profile(champ)
            tags, reason = self._explain_recommendation(
                champ=champ,
                action_type=next_slot.action,
                acting_team_id=acting_team_id,
                opp_team_id=opp_team_id,
                acting_team_name=str(acting_team.get("short_code") or acting_team.get("name")),
                opp_team_name=str(opp_team.get("short_code") or opp_team.get("name")),
                proj_opp_exhaust=proj["pool_exhaustion"][opp_side],
                opp_role_rem_before=opp_role_rem_before,
                game_number=game.game_number,
                existing_allies=acting_picks,
                existing_enemies=opp_picks,
            )

            scored.append(
                {
                    "champion": champ,
                    "code": prof.code,
                    "role": prof.primary_role,
                    "roles": list(prof.roles),
                    "action": next_slot.action,
                    "expected_delta_pct": delta_acting,
                    "projected_blue_win_prob": proj_blue,
                    "projected_acting_win_prob": proj_acting,
                    "tags": tags[:3],
                    "reason": reason,
                    "_sort_key": logit_delta,
                }
            )

        scored.sort(key=lambda x: (-x["_sort_key"], -x["expected_delta_pct"], x["champion"]))
        top_actions: list[dict[str, Any]] = []
        for rank, item in enumerate(scored[:top_k], start=1):
            clean = {k: v for k, v in item.items() if k != "_sort_key"}
            clean["rank"] = rank
            top_actions.append(clean)

        return {
            "acting_side": acting_side,
            "acting_team_name": str(acting_team.get("name", acting_team_id)),
            "action_type": next_slot.action,
            "slot_code": next_slot.code,
            "top_actions": top_actions,
        }

    def _explain_recommendation(
        self,
        champ: str,
        action_type: str,
        acting_team_id: str,
        opp_team_id: str,
        acting_team_name: str,
        opp_team_name: str,
        proj_opp_exhaust: Mapping[str, Any],
        opp_role_rem_before: Mapping[str, int],
        game_number: int,
        existing_allies: list[str],
        existing_enemies: list[str],
    ) -> tuple[list[str], str]:
        prof = get_champion_profile(champ)
        tags: list[str] = []
        reasons: list[str] = []

        if action_type == "ban":
            opp_stat = self.get_team_champ_stats(opp_team_id).get(champ)
            # Check if this ban triggers a new pinch threat on opponent
            for r_row in proj_opp_exhaust["roles"]:
                role = r_row["role"]
                if not r_row["role_filled"] and r_row["remaining_count"] < opp_role_rem_before.get(role, 99) and r_row["remaining_count"] <= 2:
                    tags.append(f"PINCH {role}")
                    reasons.append(f"squeezes {opp_team_name} {role} to {r_row['remaining_count']} proven pick(s)")
                    break
            if opp_stat:
                g = int(opp_stat["games"])
                wr_pct = float(opp_stat["win_rate"]) * 100.0
                tags.append(f"{wr_pct:.0f}% OPP WR")
                reasons.append(f"denies {opp_stat.get('player', opp_team_name)}'s comfort {champ} ({g}g, {wr_pct:.0f}% WR)")
            champ_rec = self.champions_raw.get(champ)
            if champ_rec and float(champ_rec.get("presence_rate", 0.0)) >= 0.35:
                tags.append(f"{float(champ_rec['presence_rate']) * 100:.0f}% PRES")
                if not reasons:
                    reasons.append(f"removes high-priority meta pick ({float(champ_rec['presence_rate']) * 100:.0f}% GRID presence)")
            if prof.is_flex:
                tags.append("FLEX DENIAL")
            if not reasons:
                reasons.append(f"disrupts {opp_team_name}'s {prof.primary_role} drafting flexibility in Game {game_number}")
            joined = "; ".join(reasons)
            text = (joined[0].upper() + joined[1:] + ".") if joined else ""
        else:
            own_stat = self.get_team_champ_stats(acting_team_id).get(champ)
            if own_stat:
                g = int(own_stat["games"])
                wr_pct = float(own_stat["win_rate"]) * 100.0
                tags.append(f"{wr_pct:.0f}% WR ({g}G)")
                reasons.append(f"{own_stat.get('player', acting_team_name)} signature pick ({g}g, {wr_pct:.0f}% WR)")
            # Best synergy or counter note
            for ally in existing_allies:
                syn = self.synergy_pairs.get(_pair_key(champ, ally))
                if syn and int(syn.get("games", 0)) >= 5:
                    g, w = int(syn["games"]), int(syn["wins"])
                    if w / g >= 0.56:
                        tags.append(f"SYN +{ally.upper()[:3]}")
                        reasons.append(f"strong {w}/{g} ({w / g * 100:.0f}%) GRID synergy with {ally}")
                        break
            for enemy in existing_enemies:
                ctr = self.counter_pairs.get((champ, enemy))
                if ctr and ctr[0] >= 5 and ctr[1] / ctr[0] >= 0.56:
                    tags.append(f"VS {enemy.upper()[:3]}")
                    reasons.append(f"favorable {ctr[1]}/{ctr[0]} ({ctr[1] / ctr[0] * 100:.0f}%) GRID matchup vs {enemy}")
                    break
            if prof.is_flex and len(existing_allies) < 3:
                tags.append("FLEX")
                reasons.append(f"preserves {'/'.join(prof.roles[:2])} flex ambiguity")
            if game_number >= 3 and own_stat and int(own_stat.get("g35", 0)) >= 2:
                tags.append("G3-5 PROVEN")
            if not reasons:
                g_wr, g_cnt = self._champion_global_wr(champ)
                reasons.append(f"stabilizes {prof.primary_role} ({prof.archetype}, {g_wr * 100:.1f}% GRID WR over {g_cnt}g)")
            joined = "; ".join(reasons)
            text = (joined[0].upper() + joined[1:] + ".") if joined else ""

        return tags, text

    def generate_how_to_win(
        self,
        our_team_id: str,
        opp_team_id: str,
        state: FearlessSeriesState | None = None,
    ) -> list[dict[str, Any]]:
        """Generate concrete, numeric data-backed 'How to Win' counter-strategies."""
        our_team = self.get_team(our_team_id)
        opp_team = self.get_team(opp_team_id)
        opp_name = str(opp_team.get("name", opp_team_id))
        opp_code = str(opp_team.get("short_code", opp_name[:3].upper()))
        our_name = str(our_team.get("name", our_team_id))

        callouts: list[dict[str, Any]] = []
        opp_dt = opp_team.get("draft_tendencies") or {}
        opp_games = max(1, int(opp_team.get("games_played", 0)))
        opp_wr = float(opp_team.get("win_rate", 0.50))

        # 1. Signature Ban / Denial Imperative (grounded in real GRID opponent pick WR + frequency)
        top_picks = list(opp_dt.get("top_picks") or [])
        best_ban_target: dict[str, Any] | None = None
        best_score = -1.0
        unavail = state.get_unavailable_map(state.active_game) if state else {}
        for item in top_picks:
            cname = normalize_champion_name(str(item.get("champion", "")))
            if not cname or cname in unavail:
                continue
            g = int(item.get("games", item.get("count", 0)))
            wr = float(item.get("win_rate", 0.50))
            if g >= 3:
                score = g * (wr + 0.15)
                if score > best_score:
                    best_score = score
                    best_ban_target = {**item, "champion": cname, "games": g, "win_rate": wr}

        if best_ban_target:
            c = best_ban_target["champion"]
            g = best_ban_target["games"]
            wr = best_ban_target["win_rate"]
            pick_rate = 100.0 * g / opp_games
            est_drop = max(2.2, round((wr - opp_wr) * 100.0 + pick_rate * 0.18, 1))
            callouts.append(
                {
                    "id": "HTW-01",
                    "priority": "CRITICAL",
                    "category": "BAN_TARGET",
                    "title": f"Phase 1 Deny {c} vs {opp_code}",
                    "metric_badge": f"{wr * 100:.0f}% WR / {g}G",
                    "evidence": (
                        f"{opp_name} drafts {c} in {pick_rate:.1f}% of games ({g}/{opp_games}) "
                        f"with a {wr * 100:.1f}% win rate (baseline {opp_wr * 100:.1f}%)."
                    ),
                    "action": (
                        f"Allocate Phase 1 Ban to {c} (or first-pick deny on Blue) — projected "
                        f"+{est_drop:.1f}% draft edge by forcing {opp_code} onto secondary comfort."
                    ),
                }
            )

        # 2. Hard Fearless Game 3-5 Pinch-Trap Strategy
        fs = opp_dt.get("fearless_shift") or {}
        g12_wr = float(fs.get("g12_win_rate", opp_wr))
        g35_wr = float(fs.get("g35_win_rate", opp_wr))
        g35_games = int(fs.get("g35_games", 0))
        wr_drop_pct = round((g35_wr - g12_wr) * 100.0, 1)

        # Find narrowest remaining/historical role pool on opponent
        opp_pools = self.get_team_role_pools(opp_team_id)
        opp_players = self.get_team_player_names(opp_team_id)
        narrowest_role = None
        narrowest_len = 999
        narrowest_names: list[str] = []
        for role in ROLES:
            pool = [e for e in opp_pools.get(role, []) if e["champion"] not in unavail]
            if pool and len(pool) < narrowest_len:
                narrowest_len = len(pool)
                narrowest_role = role
                narrowest_names = [e["champion"] for e in pool[:3]]

        if narrowest_role:
            p_name = opp_players.get(narrowest_role, f"{opp_code} {narrowest_role}")
            badge = f"{wr_drop_pct:+.1f}% G3-5 WR" if g35_games >= 4 else f"{narrowest_len} {narrowest_role} LEFT"
            callouts.append(
                {
                    "id": "HTW-02",
                    "priority": "CRITICAL" if (narrowest_len <= 3 or wr_drop_pct <= -4.0) else "HIGH",
                    "category": "FEARLESS_PINCH",
                    "title": f"Pinch {p_name} ({narrowest_role}) in Games 3-5",
                    "metric_badge": badge,
                    "evidence": (
                        f"In Hard Fearless G3-5 ({g35_games}g), {opp_code} win rate shifts from "
                        f"{g12_wr * 100:.1f}% (G1-2) to {g35_wr * 100:.1f}% ({wr_drop_pct:+.1f}%). "
                        f"{p_name} has {narrowest_len} proven {narrowest_role} pick(s) open ({', '.join(narrowest_names)})."
                    ),
                    "action": (
                        f"Burn high-priority {narrowest_role} trades in Games 1-2, then stack Phase 2 bans "
                        f"on {', '.join(narrowest_names[:2])} to trigger a Critical Fearless Pinch."
                    ),
                }
            )

        # 3. Side-Selection Leverage (Blue vs Red WR Split)
        b_g = int(opp_team.get("blue_games", 0))
        r_g = int(opp_team.get("red_games", 0))
        b_wr = float(opp_team.get("blue_wins", 0)) / max(1, b_g) if b_g else 0.50
        r_wr = float(opp_team.get("red_wins", 0)) / max(1, r_g) if r_g else 0.50
        side_gap = round((b_wr - r_wr) * 100.0, 1)
        if abs(side_gap) >= 4.0 and b_g >= 5 and r_g >= 5:
            weak_side = "Red" if side_gap > 0 else "Blue"
            strong_side = "Blue" if side_gap > 0 else "Red"
            callouts.append(
                {
                    "id": "HTW-03",
                    "priority": "HIGH",
                    "category": "SIDE_SELECTION",
                    "title": f"Force {opp_code} onto {weak_side} Side",
                    "metric_badge": f"{abs(side_gap):.1f}% SIDE GAP",
                    "evidence": (
                        f"{opp_name} wins {b_wr * 100:.1f}% on Blue ({b_g}g) vs {r_wr * 100:.1f}% on Red ({r_g}g) — "
                        f"a {abs(side_gap):.1f}% performance drop when forced onto {weak_side}."
                    ),
                    "action": (
                        f"{our_name} should claim {strong_side} side on every side-selection game to strip "
                        f"{opp_code}'s preferred B1/R5 draft tempo."
                    ),
                }
            )

        # 4. Early-14m Objective Counter-Plan (Voidgrubs vs Early Drakes / First Tower)
        e14 = opp_team.get("early_14m") or {}
        if e14:
            grubs = float(e14.get("avg_voidgrubs", 0.0))
            drakes = float(e14.get("avg_early_drakes_14m", 0.0))
            ft_rate = float(e14.get("first_tower_rate", 0.50))
            fb_rate = float(e14.get("first_blood_rate", 0.50))
            if grubs >= 2.6 or float(e14.get("voidgrub_first_rate", 0.5)) >= 0.55:
                callouts.append(
                    {
                        "id": "HTW-04",
                        "priority": "HIGH",
                        "category": "EARLY_MACRO",
                        "title": f"Contest Top-River Voidgrubs vs {opp_code}",
                        "metric_badge": f"{grubs:.2f} GRUBS/G",
                        "evidence": (
                            f"{opp_code} averages {grubs:.2f} Voidgrubs/game ({float(e14.get('voidgrub_first_rate', 0.5)) * 100:.0f}% first-grubs) "
                            f"and converts into {ft_rate * 100:.0f}% First Tower rate."
                        ),
                        "action": (
                            f"Draft winning Top/Mid push priority before 6:00 or intentionally cross-map "
                            f"Early Drakes (opp avg {drakes:.2f} at 14m) with bot-lane dive tempo."
                        ),
                    }
                )
            else:
                callouts.append(
                    {
                        "id": "HTW-04",
                        "priority": "MEDIUM",
                        "category": "EARLY_MACRO",
                        "title": f"Punish {opp_code} Early Bot-River Tempo",
                        "metric_badge": f"{drakes:.2f} DRK @14M",
                        "evidence": (
                            f"{opp_code} posts {drakes:.2f} Drakes by 14m, {fb_rate * 100:.0f}% First Blood, "
                            f"and {ft_rate * 100:.0f}% First Tower control."
                        ),
                        "action": (
                            f"Prioritize bot-lane push & Level-6 engage support to deny early dragon stacking "
                            f"while trading Voidgrubs ({grubs:.2f}/g opponent baseline)."
                        ),
                    }
                )

        # 5. Live Draft Tactical Alert (when evaluating an active in-progress game)
        if state is not None:
            game = state.current_game
            our_is_blue = str(our_team.get("id")) == str(game.blue_team_id)
            opp_picks = game.red_picks if our_is_blue else game.blue_picks
            if len(opp_picks) >= 3:
                opp_audit = audit_comp_profile(opp_picks)
                if opp_audit["ad_pct"] >= 75.0 or opp_audit["ap_pct"] >= 75.0:
                    skew_type = "AD" if opp_audit["ad_pct"] >= 75.0 else "AP"
                    callouts.insert(
                        0,
                        {
                            "id": "HTW-LIVE",
                            "priority": "CRITICAL",
                            "category": "COUNTER_DRAFT",
                            "title": f"Exploit {opp_code} Heavy-{skew_type} Draft Skew",
                            "metric_badge": f"{max(opp_audit['ad_pct'], opp_audit['ap_pct']):.0f}% {skew_type}",
                            "evidence": f"{opp_code}'s current Game {game.game_number} picks skew {opp_audit['ad_pct']:.0f}% AD / {opp_audit['ap_pct']:.0f}% AP.",
                            "action": (
                                f"Lock a durable {'armor-scaling tank (K\'Sante/Ornn/Malphite/Rammus)' if skew_type == 'AD' else 'anti-magic bruiser (Galio/Maokai/K\'Sante)'} "
                                f"to neutralize mid-game teamfights."
                            ),
                        },
                    )

        return callouts[:5]

    def evaluate_draft(self, state: FearlessSeriesState) -> dict[str, Any]:
        """Full evaluation response for `POST /api/draft/evaluate`."""
        game = state.current_game
        blue_team = self.get_team(game.blue_team_id)
        red_team = self.get_team(game.red_team_id)

        wr_full = self.predict_winrate(state, include_timeline=True)
        pool_exhaustion = wr_full.pop("_pool_exhaustion")
        flex_analysis = wr_full.pop("_flex_analysis")
        recommendations = self.recommend_next_actions(state, top_k=5)
        lockouts = state.get_global_lockouts(game.game_number)
        unavail = state.get_unavailable_map(game.game_number)
        legal_list = state.legal_champions(self.champions_raw.keys() or None, game.game_number)

        comp_audit = {
            "blue": audit_comp_profile(game.blue_picks),
            "red": audit_comp_profile(game.red_picks),
        }

        # Frame "How to Win" from Cloud9's perspective if C9 is in the match, else Blue side
        c9_id = str((self.bundle.get("summary") or {}).get("cloud9_team_id") or "47351")
        if str(red_team.get("id")) == c9_id:
            htw = self.generate_how_to_win(red_team["id"], blue_team["id"], state=state)
        else:
            htw = self.generate_how_to_win(blue_team["id"], red_team["id"], state=state)

        return {
            "active_game": game.game_number,
            "blue_team": {
                "id": str(blue_team.get("id", game.blue_team_id)),
                "name": str(blue_team.get("name", game.blue_team_id)),
                "short_code": str(blue_team.get("short_code", "BLU")),
            },
            "red_team": {
                "id": str(red_team.get("id", game.red_team_id)),
                "name": str(red_team.get("name", game.red_team_id)),
                "short_code": str(red_team.get("short_code", "RED")),
            },
            "current_step_index": game.current_step_index,
            "total_steps": len(DRAFT_SEQUENCE),
            "is_complete": game.is_complete,
            "next_slot": game.next_slot.to_dict() if game.next_slot else None,
            "actions": [a.to_dict() for a in game.actions],
            "blue_bans": game.blue_bans,
            "red_bans": game.red_bans,
            "blue_picks": game.blue_picks,
            "red_picks": game.red_picks,
            "global_lockouts": lockouts,
            "global_lockout_count": len(lockouts),
            "unavailable_map": unavail,
            "legal_champions_count": len(legal_list),
            "winrate": wr_full,
            "recommendations": recommendations,
            "pool_exhaustion": pool_exhaustion,
            "flex_analysis": flex_analysis,
            "comp_audit": comp_audit,
            "how_to_win": htw,
        }
