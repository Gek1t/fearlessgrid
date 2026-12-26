"""Comprehensive unittest suite for FearlessGrid core engines & HTTP API.

Validates:
  - Exact 20-step pro BO5 draft sequence & Hard Fearless global lockouts (10/20/30/40)
  - Side swaps, transactional Undo/Redo, champion canonicalization
  - Flex-role ambiguity, comp profile auditing, and pool exhaustion / pinch detection
  - Live draft win-probability bounds, monotonicity, factor decomposition, & Top-5 recs
  - Macro scouting dossier & Markdown brief on real Cloud9 Kia GRID data + fallback
  - Live HTTP API smoke tests across all `/api/*` endpoints
"""

from __future__ import annotations

import json
import os
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from engine.fearless_engine import (
    DRAFT_SEQUENCE,
    DraftRuleError,
    FearlessSeriesState,
    all_known_champions,
    analyze_flex_ambiguity,
    analyze_pool_exhaustion,
    audit_comp_profile,
    normalize_champion_name,
)
from engine.scouting_engine import ScoutingEngine
from engine.winrate_model import DraftWinrateModel
from server import create_server


def _make_minimal_bundle() -> dict:
    """Deterministic self-contained bundle for fast pure-math unit assertions."""
    return {
        "schema_version": "1.0.0",
        "mode": "demo_fallback",
        "is_synthetic_fallback": True,
        "license_notice": "Match data is provided by GRID. League of Legends is a trademark of Riot Games, Inc. This project is not endorsed by Riot Games.",
        "summary": {
            "total_series_files": 10,
            "valid_series_count": 10,
            "total_valid_games": 30,
            "teams_count": 2,
            "champions_count": 30,
            "cloud9_team_id": "47351",
        },
        "global_stats": {
            "blue_win_rate": 0.535,
            "red_win_rate": 0.465,
            "avg_game_duration_sec": 1920,
        },
        "champions": {
            "Sejuani": {"name": "Sejuani", "roles": ["JGL"], "games_picked": 40, "games_won": 24, "win_rate": 0.60, "ban_rate": 0.20, "presence_rate": 0.45, "blue_picks": 20, "blue_wins": 13, "red_picks": 20, "red_wins": 11},
            "Vi": {"name": "Vi", "roles": ["JGL"], "games_picked": 45, "games_won": 24, "win_rate": 0.53, "ban_rate": 0.25, "presence_rate": 0.50, "blue_picks": 22, "blue_wins": 12, "red_picks": 23, "red_wins": 12},
            "Skarner": {"name": "Skarner", "roles": ["JGL", "TOP"], "games_picked": 38, "games_won": 22, "win_rate": 0.58, "ban_rate": 0.35, "presence_rate": 0.60},
            "Maokai": {"name": "Maokai", "roles": ["JGL", "SUP"], "games_picked": 30, "games_won": 16, "win_rate": 0.53, "ban_rate": 0.15, "presence_rate": 0.35},
            "K'Sante": {"name": "K'Sante", "roles": ["TOP"], "games_picked": 50, "games_won": 27, "win_rate": 0.54, "ban_rate": 0.22, "presence_rate": 0.55},
            "Rumble": {"name": "Rumble", "roles": ["TOP", "MID"], "games_picked": 40, "games_won": 23, "win_rate": 0.575, "ban_rate": 0.30, "presence_rate": 0.55},
            "Aurora": {"name": "Aurora", "roles": ["MID", "TOP"], "games_picked": 35, "games_won": 20, "win_rate": 0.57, "ban_rate": 0.32, "presence_rate": 0.54},
            "Azir": {"name": "Azir", "roles": ["MID"], "games_picked": 42, "games_won": 22, "win_rate": 0.52, "ban_rate": 0.18, "presence_rate": 0.45},
            "Orianna": {"name": "Orianna", "roles": ["MID"], "games_picked": 36, "games_won": 19, "win_rate": 0.53, "ban_rate": 0.12, "presence_rate": 0.36},
            "Varus": {"name": "Varus", "roles": ["BOT"], "games_picked": 48, "games_won": 25, "win_rate": 0.52, "ban_rate": 0.28, "presence_rate": 0.58},
            "Kai'Sa": {"name": "Kai'Sa", "roles": ["BOT"], "games_picked": 44, "games_won": 23, "win_rate": 0.52, "ban_rate": 0.14, "presence_rate": 0.44},
            "Ezreal": {"name": "Ezreal", "roles": ["BOT"], "games_picked": 34, "games_won": 16, "win_rate": 0.47, "ban_rate": 0.08, "presence_rate": 0.30},
            "Rell": {"name": "Rell", "roles": ["SUP"], "games_picked": 46, "games_won": 25, "win_rate": 0.54, "ban_rate": 0.20, "presence_rate": 0.50},
            "Nautilus": {"name": "Nautilus", "roles": ["SUP"], "games_picked": 40, "games_won": 20, "win_rate": 0.50, "ban_rate": 0.14, "presence_rate": 0.40},
            "Rakan": {"name": "Rakan", "roles": ["SUP"], "games_picked": 38, "games_won": 20, "win_rate": 0.53, "ban_rate": 0.12, "presence_rate": 0.38},
            "Poppy": {"name": "Poppy", "roles": ["JGL", "SUP", "TOP"], "games_picked": 32, "games_won": 18, "win_rate": 0.56, "ban_rate": 0.24, "presence_rate": 0.45},
            "Jayce": {"name": "Jayce", "roles": ["TOP", "MID"], "games_picked": 28, "games_won": 15, "win_rate": 0.54, "ban_rate": 0.18, "presence_rate": 0.36},
            "Renekton": {"name": "Renekton", "roles": ["TOP"], "games_picked": 30, "games_won": 15, "win_rate": 0.50, "ban_rate": 0.12, "presence_rate": 0.32},
            "Taliyah": {"name": "Taliyah", "roles": ["MID", "JGL"], "games_picked": 26, "games_won": 14, "win_rate": 0.54, "ban_rate": 0.10, "presence_rate": 0.28},
            "Alistar": {"name": "Alistar", "roles": ["SUP"], "games_picked": 25, "games_won": 13, "win_rate": 0.52, "ban_rate": 0.10, "presence_rate": 0.26},
        },
        "champion_pairs": {
            "synergy": {"Orianna|Vi": {"games": 14, "wins": 10}, "Kai'Sa|Rell": {"games": 16, "wins": 11}},
            "counters": {"Poppy|Vi": {"games": 12, "a_wins": 9}, "Rumble|K'Sante": {"games": 15, "a_wins": 10}},
        },
        "teams": {
            "47351": {
                "id": "47351",
                "name": "Cloud9 Kia",
                "short_code": "C9",
                "region": "LCS",
                "series_played": 20,
                "series_won": 13,
                "games_played": 50,
                "games_won": 31,
                "win_rate": 0.62,
                "blue_games": 26,
                "blue_wins": 17,
                "red_games": 24,
                "red_wins": 14,
                "avg_game_duration_sec": 1880,
                "early_14m": {
                    "first_blood_rate": 0.58,
                    "first_tower_rate": 0.62,
                    "avg_voidgrubs": 3.4,
                    "voidgrub_first_rate": 0.64,
                    "avg_early_drakes_14m": 1.1,
                    "avg_total_drakes": 2.5,
                    "herald_rate": 0.60,
                    "avg_barons": 0.9,
                    "avg_towers": 7.1,
                    "avg_plates_top": 1.8,
                    "avg_plates_mid": 1.2,
                    "avg_plates_bot": 1.5,
                    "avg_kills_14m": 4.2,
                    "avg_deaths_14m": 3.0,
                    "kill_heatmap_14m": [{"gx": 4, "gy": 11, "kills": 12, "deaths": 5, "zone": "TOP_RIVER_GRUBS"}],
                    "zone_pressure_14m": {"TOP_RIVER_GRUBS": 0.35, "BOT_RIVER_DRAKE": 0.25, "MID_LANE": 0.40},
                },
                "draft_tendencies": {
                    "top_picks": [
                        {"champion": "Vi", "games": 12, "wins": 9, "win_rate": 0.75},
                        {"champion": "Orianna", "games": 10, "wins": 7, "win_rate": 0.70},
                    ],
                    "first_pick_b1": [{"champion": "Vi", "games": 6, "wins": 5, "win_rate": 0.833}],
                    "top_bans_by_team": [{"champion": "Skarner", "count": 14, "ban_rate": 0.28}],
                    "top_bans_against_team": [{"champion": "Rumble", "count": 16, "ban_rate": 0.32}],
                    "fearless_shift": {
                        "g12_games": 34,
                        "g12_win_rate": 0.618,
                        "g12_unique_champs": 32,
                        "g12_top_picks": [{"champion": "Vi", "games": 9, "wins": 7, "win_rate": 0.778}],
                        "g35_games": 16,
                        "g35_win_rate": 0.625,
                        "g35_unique_champs": 38,
                        "g35_top_picks": [{"champion": "Poppy", "games": 4, "wins": 3, "win_rate": 0.75}],
                        "g35_emerging_picks": [{"champion": "Poppy", "g12_picks": 1, "g35_picks": 4, "g35_win_rate": 0.75}],
                    },
                },
                "current_roster": {
                    "TOP": {"name": "Thanatos", "games": 50, "win_rate": 0.62, "unique_champs": 12, "pool": [{"champion": "K'Sante", "games": 10, "wins": 7, "win_rate": 0.70}, {"champion": "Rumble", "games": 8, "wins": 6, "win_rate": 0.75}, {"champion": "Renekton", "games": 6, "wins": 4, "win_rate": 0.67}, {"champion": "Jayce", "games": 5, "wins": 3, "win_rate": 0.60}]},
                    "JGL": {"name": "Blaber", "games": 50, "win_rate": 0.62, "unique_champs": 11, "pool": [{"champion": "Vi", "games": 12, "wins": 9, "win_rate": 0.75}, {"champion": "Sejuani", "games": 9, "wins": 6, "win_rate": 0.67}, {"champion": "Maokai", "games": 7, "wins": 4, "win_rate": 0.57}, {"champion": "Poppy", "games": 6, "wins": 4, "win_rate": 0.67}]},
                    "MID": {"name": "Loki", "games": 50, "win_rate": 0.62, "unique_champs": 11, "pool": [{"champion": "Orianna", "games": 10, "wins": 7, "win_rate": 0.70}, {"champion": "Aurora", "games": 8, "wins": 6, "win_rate": 0.75}, {"champion": "Azir", "games": 7, "wins": 4, "win_rate": 0.57}, {"champion": "Taliyah", "games": 6, "wins": 4, "win_rate": 0.67}]},
                    "BOT": {"name": "Zven", "games": 50, "win_rate": 0.62, "unique_champs": 10, "pool": [{"champion": "Kai'Sa", "games": 11, "wins": 8, "win_rate": 0.73}, {"champion": "Varus", "games": 9, "wins": 6, "win_rate": 0.67}, {"champion": "Ezreal", "games": 7, "wins": 4, "win_rate": 0.57}]},
                    "SUP": {"name": "Vulcan", "games": 50, "win_rate": 0.62, "unique_champs": 11, "pool": [{"champion": "Rell", "games": 11, "wins": 8, "win_rate": 0.73}, {"champion": "Nautilus", "games": 9, "wins": 5, "win_rate": 0.56}, {"champion": "Rakan", "games": 8, "wins": 5, "win_rate": 0.63}, {"champion": "Alistar", "games": 6, "wins": 4, "win_rate": 0.67}]},
                },
                "head_to_head": {"47363": {"opponent_name": "Team Liquid", "series_played": 4, "series_won": 3, "games_played": 12, "games_won": 7}},
                "recent_series": [],
            },
            "47363": {
                "id": "47363",
                "name": "Team Liquid Alienware",
                "short_code": "TL",
                "region": "LCS",
                "series_played": 18,
                "series_won": 10,
                "games_played": 46,
                "games_won": 24,
                "win_rate": 0.522,
                "blue_games": 24,
                "blue_wins": 15,
                "red_games": 22,
                "red_wins": 9,
                "avg_game_duration_sec": 1980,
                "early_14m": {
                    "first_blood_rate": 0.48,
                    "first_tower_rate": 0.50,
                    "avg_voidgrubs": 2.9,
                    "voidgrub_first_rate": 0.57,
                    "avg_early_drakes_14m": 1.0,
                    "avg_total_drakes": 2.1,
                    "herald_rate": 0.48,
                    "avg_barons": 0.7,
                    "avg_towers": 5.8,
                    "avg_plates_top": 1.4,
                    "avg_plates_mid": 1.0,
                    "avg_plates_bot": 1.3,
                    "avg_kills_14m": 3.2,
                    "avg_deaths_14m": 3.5,
                    "kill_heatmap_14m": [{"gx": 11, "gy": 4, "kills": 9, "deaths": 7, "zone": "BOT_RIVER_DRAKE"}],
                    "zone_pressure_14m": {"TOP_RIVER_GRUBS": 0.28, "BOT_RIVER_DRAKE": 0.34, "MID_LANE": 0.38},
                },
                "draft_tendencies": {
                    "top_picks": [
                        {"champion": "Sejuani", "games": 14, "wins": 11, "win_rate": 0.786},
                        {"champion": "Azir", "games": 11, "wins": 7, "win_rate": 0.636},
                    ],
                    "first_pick_b1": [{"champion": "Sejuani", "games": 7, "wins": 6, "win_rate": 0.857}],
                    "top_bans_by_team": [{"champion": "Aurora", "count": 12, "ban_rate": 0.26}],
                    "top_bans_against_team": [{"champion": "Sejuani", "count": 18, "ban_rate": 0.39}],
                    "fearless_shift": {
                        "g12_games": 32,
                        "g12_win_rate": 0.562,
                        "g12_unique_champs": 29,
                        "g12_top_picks": [{"champion": "Sejuani", "games": 11, "wins": 9, "win_rate": 0.818}],
                        "g35_games": 14,
                        "g35_win_rate": 0.429,
                        "g35_unique_champs": 34,
                        "g35_top_picks": [{"champion": "Maokai", "games": 4, "wins": 2, "win_rate": 0.50}],
                        "g35_emerging_picks": [{"champion": "Maokai", "g12_picks": 1, "g35_picks": 4, "g35_win_rate": 0.50}],
                    },
                },
                "current_roster": {
                    "TOP": {"name": "Impact", "games": 46, "win_rate": 0.52, "unique_champs": 9, "pool": [{"champion": "K'Sante", "games": 12, "wins": 7, "win_rate": 0.58}, {"champion": "Renekton", "games": 9, "wins": 5, "win_rate": 0.56}, {"champion": "Rumble", "games": 6, "wins": 3, "win_rate": 0.50}]},
                    "JGL": {"name": "UmTi", "games": 46, "win_rate": 0.52, "unique_champs": 4, "pool": [{"champion": "Sejuani", "games": 14, "wins": 11, "win_rate": 0.79}, {"champion": "Skarner", "games": 10, "wins": 6, "win_rate": 0.60}, {"champion": "Maokai", "games": 8, "wins": 4, "win_rate": 0.50}, {"champion": "Vi", "games": 5, "wins": 2, "win_rate": 0.40}]},
                    "MID": {"name": "APA", "games": 46, "win_rate": 0.52, "unique_champs": 7, "pool": [{"champion": "Azir", "games": 11, "wins": 7, "win_rate": 0.64}, {"champion": "Taliyah", "games": 9, "wins": 5, "win_rate": 0.56}, {"champion": "Orianna", "games": 6, "wins": 3, "win_rate": 0.50}]},
                    "BOT": {"name": "Yeon", "games": 46, "win_rate": 0.52, "unique_champs": 8, "pool": [{"champion": "Varus", "games": 12, "wins": 7, "win_rate": 0.58}, {"champion": "Ezreal", "games": 8, "wins": 4, "win_rate": 0.50}, {"champion": "Kai'Sa", "games": 7, "wins": 4, "win_rate": 0.57}]},
                    "SUP": {"name": "CoreJJ", "games": 46, "win_rate": 0.52, "unique_champs": 10, "pool": [{"champion": "Rell", "games": 10, "wins": 6, "win_rate": 0.60}, {"champion": "Rakan", "games": 9, "wins": 5, "win_rate": 0.56}, {"champion": "Nautilus", "games": 7, "wins": 3, "win_rate": 0.43}, {"champion": "Alistar", "games": 6, "wins": 3, "win_rate": 0.50}]},
                },
                "head_to_head": {"47351": {"opponent_name": "Cloud9 Kia", "series_played": 4, "series_won": 1, "games_played": 12, "games_won": 5}},
                "recent_series": [],
            },
        },
        "featured_scenarios": [],
    }


class TestFearlessDraftStateMachine(unittest.TestCase):
    """Verify exact 20-step pro sequence, Hard Fearless lockouts, & Undo/Redo."""

    def test_exact_20_step_pro_sequence(self) -> None:
        self.assertEqual(len(DRAFT_SEQUENCE), 20)
        expected_codes = [
            "BB1", "RB1", "BB2", "RB2", "BB3", "RB3",
            "BP1", "RP1", "RP2", "BP2", "BP3", "RP3",
            "RB4", "BB4", "RB5", "BB5",
            "RP4", "BP4", "BP5", "RP5",
        ]
        self.assertEqual([s.code for s in DRAFT_SEQUENCE], expected_codes)

    def test_hard_fearless_lockout_invariants_10_20_30_40(self) -> None:
        state = FearlessSeriesState("47351", "47363")
        champs = all_known_champions()
        cursor = 0

        # Simulate Games 1 through 4 completely (20 steps each)
        for game_num in range(1, 5):
            state.set_active_game(game_num)
            expected_locked = (game_num - 1) * 10
            self.assertEqual(len(state.get_global_lockouts(game_num)), expected_locked)

            # Reuse a banned champion from Game 1 in Game 2 to verify prior BANS are NOT locked!
            if game_num == 2:
                g1_first_ban = state.game(1).blue_bans[0]
                ok, _ = state.is_legal_action(g1_first_ban, game_number=2)
                self.assertTrue(ok, "Prior-game bans must NOT carry over under Hard Fearless rules.")

            g1_first_pick = state.game(1).blue_picks[0] if game_num >= 2 else None
            if g1_first_pick:
                ok, reason = state.is_legal_action(g1_first_pick, game_number=game_num)
                self.assertFalse(ok)
                self.assertIn("globally locked", reason.lower())
                with self.assertRaises(DraftRuleError):
                    state.apply_action(g1_first_pick, game_number=game_num)

            # Complete all 20 actions of this game using distinct legal champions
            for _ in range(20):
                while not state.is_legal_action(champs[cursor], game_number=game_num)[0]:
                    cursor += 1
                state.apply_action(champs[cursor], game_number=game_num)
                cursor += 1

            self.assertTrue(state.game(game_num).is_complete)
            self.assertEqual(len(state.game(game_num).all_picks), 10)
            self.assertEqual(len(state.game(game_num).all_bans), 10)

        # Entering Game 5: exactly 40 unique champions must be globally locked!
        g5_lockouts = state.get_global_lockouts(5)
        self.assertEqual(len(g5_lockouts), 40)
        # Verify side swap in Game 5 does NOT alter global lockouts
        b_before, r_before = state.game(5).blue_team_id, state.game(5).red_team_id
        state.swap_sides(5)
        self.assertEqual(state.game(5).blue_team_id, r_before)
        self.assertEqual(state.game(5).red_team_id, b_before)
        self.assertEqual(len(state.get_global_lockouts(5)), 40)

    def test_transactional_undo_redo_and_canonicalization(self) -> None:
        self.assertEqual(normalize_champion_name("MonkeyKing"), "Wukong")
        self.assertEqual(normalize_champion_name("KSante"), "K'Sante")
        self.assertEqual(normalize_champion_name("Renata"), "Renata Glasc")

        state = FearlessSeriesState("47351", "47363")
        state.apply_action("KSante")
        state.apply_action("MonkeyKing")
        self.assertEqual(state.current_game.blue_bans, ["K'Sante"])
        self.assertEqual(state.current_game.red_bans, ["Wukong"])
        self.assertTrue(state.can_undo)

        self.assertTrue(state.undo())
        self.assertEqual(state.current_game.red_bans, [])
        self.assertTrue(state.can_redo)

        self.assertTrue(state.redo())
        self.assertEqual(state.current_game.red_bans, ["Wukong"])

    def test_flex_comp_audit_and_pinch_detection(self) -> None:
        flex = analyze_flex_ambiguity(["Aurora", "Poppy", "Jayce"])
        self.assertGreaterEqual(flex["ambiguous_count"], 2)
        self.assertGreater(flex["flex_score"], 40.0)

        heavy_ad = audit_comp_profile(["Jayce", "Vi", "Tristana", "Jinx", "Pyke"])
        self.assertGreaterEqual(heavy_ad["ad_pct"], 80.0)
        self.assertTrue(any("AD skew" in w for w in heavy_ad["warnings"]))
        self.assertTrue(any("frontline" in w.lower() for w in heavy_ad["warnings"]))

        # Pinch test: jungler has 4 proven picks; 2 locked in G1-2 + 1 banned -> 1 left => CRITICAL pinch!
        pools = {
            "JGL": [
                {"champion": "Sejuani", "games": 14, "wins": 10},
                {"champion": "Skarner", "games": 10, "wins": 6},
                {"champion": "Maokai", "games": 8, "wins": 4},
                {"champion": "Vi", "games": 5, "wins": 2},
            ]
        }
        unavail = {"Sejuani": "LOCKED_G1", "Skarner": "LOCKED_G2", "Maokai": "BANNED"}
        exhaust = analyze_pool_exhaustion(pools, unavail, team_picks_this_game=[], team_name="TL")
        jgl_row = next(r for r in exhaust["roles"] if r["role"] == "JGL")
        self.assertTrue(jgl_row["pinch_risk"])
        self.assertEqual(jgl_row["pinch_severity"], "CRITICAL")
        self.assertEqual(jgl_row["remaining_count"], 1)
        self.assertEqual(jgl_row["exhaustion_pct"], 75.0)

        # Once the team picks Vi (filling JGL), pinch clears
        exhaust_filled = analyze_pool_exhaustion(pools, unavail, team_picks_this_game=["Vi"], team_name="TL")
        jgl_filled = next(r for r in exhaust_filled["roles"] if r["role"] == "JGL")
        self.assertTrue(jgl_filled["role_filled"])
        self.assertFalse(jgl_filled["pinch_risk"])


class TestWinrateModelAndRecommendations(unittest.TestCase):
    """Validate winrate bounds, sensitivity, factor breakdown, & Top-5 recs."""

    def setUp(self) -> None:
        self.bundle = _make_minimal_bundle()
        self.model = DraftWinrateModel(self.bundle)

    def test_winrate_bounds_and_monotonic_sensitivity(self) -> None:
        # Step through Phase 1 bans then compare Blue getting signature Vi vs weak unknown
        state_strong = FearlessSeriesState("47351", "47363", active_game=1)
        for ban_champ in ["Skarner", "Rumble", "Azir", "Aurora", "Varus", "Kai'Sa"]:
            state_strong.apply_action(ban_champ)
        wr_before = self.model.predict_winrate(state_strong)
        self.assertGreaterEqual(wr_before["blue_win_prob"], 5.0)
        self.assertLessEqual(wr_before["blue_win_prob"], 95.0)
        self.assertAlmostEqual(wr_before["blue_win_prob"] + wr_before["red_win_prob"], 100.0, places=1)
        self.assertEqual(len(wr_before["factors"]), 6)

        # Blue picks Blaber's 75% WR signature Vi
        state_strong.apply_action("Vi")
        wr_after_vi = self.model.predict_winrate(state_strong)
        self.assertGreater(wr_after_vi["blue_win_prob"], wr_before["blue_win_prob"])
        self.assertGreater(wr_after_vi["delta_blue_pct"], 0.0)

        # Compare with Blue banning Opponent's 79% WR Sejuani vs random ban
        s_ban_sej = FearlessSeriesState("47351", "47363", active_game=3)
        s_ban_sej.apply_action("Sejuani")
        s_ban_rand = FearlessSeriesState("47351", "47363", active_game=3)
        s_ban_rand.apply_action("Teemo")
        self.assertGreater(
            self.model.predict_winrate(s_ban_sej)["blue_win_prob"],
            self.model.predict_winrate(s_ban_rand)["blue_win_prob"],
        )

    def test_recommendations_respect_fearless_lockouts_and_pinch_traps(self) -> None:
        payload = {
            "blue_team_id": "47351",
            "red_team_id": "47363",
            "active_game": 3,
            "games": [
                {
                    "game_number": 1,
                    "blue_team_id": "47351",
                    "red_team_id": "47363",
                    "blue_picks": ["K'Sante", "Vi", "Orianna", "Kai'Sa", "Nautilus"],
                    "red_picks": ["Rumble", "Sejuani", "Azir", "Varus", "Rakan"],
                },
                {
                    "game_number": 2,
                    "blue_team_id": "47363",
                    "red_team_id": "47351",
                    "blue_picks": ["Renekton", "Skarner", "Taliyah", "Ezreal", "Rell"],
                    "red_picks": ["Jayce", "Poppy", "Aurora", "Jhin", "Alistar"],
                },
                {
                    "game_number": 3,
                    "blue_team_id": "47351",
                    "red_team_id": "47363",
                    "actions": [],
                },
            ],
        }
        state = FearlessSeriesState.from_dict(payload)
        eval_res = self.model.evaluate_draft(state)
        self.assertEqual(eval_res["global_lockout_count"], 20)
        recs = eval_res["recommendations"]["top_actions"]
        self.assertEqual(len(recs), 5)
        locked = set(eval_res["global_lockouts"].keys())
        for r in recs:
            self.assertNotIn(r["champion"], locked, "Recommendations must NEVER include globally locked champions.")
            self.assertTrue(r["reason"])
        # TL's remaining JGL comfort pick (Maokai) should trigger pinch alert or high-priority ban
        red_jgl = next(r for r in eval_res["pool_exhaustion"]["red"]["roles"] if r["role"] == "JGL")
        self.assertTrue(red_jgl["pinch_risk"])
        self.assertLessEqual(red_jgl["remaining_count"], 2)


class TestScoutingAndLiveHTTPAPI(unittest.TestCase):
    """Integration tests against real GRID bundle (if present) + live HTTP API."""

    @classmethod
    def setUpClass(cls) -> None:
        os.environ["FEARLESSGRID_QUIET"] = "1"
        try:
            from engine.grid_ingestor import load_or_build_bundle

            cls.bundle = load_or_build_bundle()
        except Exception:
            cls.bundle = _make_minimal_bundle()

        cls.httpd, cls.ctx = create_server(host="127.0.0.1", port=0, bundle=cls.bundle)
        cls.port = cls.httpd.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _get_json(self, path: str) -> dict:
        with urllib.request.urlopen(f"{self.base_url}{path}", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            return json.loads(resp.read().decode("utf-8"))

    def _post_json(self, path: str, payload: dict) -> dict:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            self.assertEqual(resp.status, 200)
            return json.loads(resp.read().decode("utf-8"))

    def test_health_and_teams_endpoints(self) -> None:
        health = self._get_json("/api/health")
        self.assertEqual(health["status"], "ok")
        self.assertGreater(health["teams_count"], 0)
        self.assertIn("GRID", health["license_notice"])

        teams_resp = self._get_json("/api/teams")
        self.assertEqual(len(teams_resp["draft_sequence"]), 20)
        self.assertGreater(len(teams_resp["teams"]), 1)
        self.assertGreater(len(teams_resp["champions"]), 10)
        # Cloud9 Kia should be sorted first
        self.assertIn("cloud9", teams_resp["teams"][0]["name"].lower())

    def test_macro_scouting_cloud9_and_opponent(self) -> None:
        teams_resp = self._get_json("/api/teams")
        c9_id = teams_resp["default_blue_team_id"]
        opp_id = teams_resp["default_red_team_id"]

        dossier = self._get_json(f"/api/scout?team={opp_id}&vs={c9_id}")
        self.assertEqual(dossier["team"]["id"], opp_id)
        self.assertIn("repeat_tendencies", dossier)
        self.assertIn("fearless_shift", dossier)
        self.assertIn("early_14m", dossier)
        self.assertGreaterEqual(len(dossier["how_to_win"]), 2)
        self.assertEqual(len(dossier["roster_pools"]), 5)

        # If live GRID 745 corpus is loaded, verify real Cloud9 Kia series stats
        if self.bundle.get("mode") == "live_grid_745":
            c9_dossier = self._get_json(f"/api/scout?team={c9_id}&vs={opp_id}")
            self.assertGreaterEqual(c9_dossier["team"]["series_played"], 50)
            self.assertGreater(len(c9_dossier["early_14m"]["kill_heatmap_14m"]), 0)

    def test_draft_evaluate_and_brief_endpoints(self) -> None:
        teams_resp = self._get_json("/api/teams")
        c9_id = teams_resp["default_blue_team_id"]
        opp_id = teams_resp["default_red_team_id"]

        eval_payload = {
            "blue_team_id": c9_id,
            "red_team_id": opp_id,
            "active_game": 3,
            "games": [
                {
                    "game_number": 1,
                    "blue_team_id": c9_id,
                    "red_team_id": opp_id,
                    "blue_picks": ["K'Sante", "Vi", "Orianna", "Kai'Sa", "Nautilus"],
                    "red_picks": ["Rumble", "Sejuani", "Azir", "Varus", "Rakan"],
                },
                {
                    "game_number": 2,
                    "blue_team_id": opp_id,
                    "red_team_id": c9_id,
                    "blue_picks": ["Renekton", "Skarner", "Taliyah", "Ezreal", "Rell"],
                    "red_picks": ["Jayce", "Poppy", "Aurora", "Jhin", "Alistar"],
                },
                {
                    "game_number": 3,
                    "blue_team_id": c9_id,
                    "red_team_id": opp_id,
                    "actions": [{"champion": "Maokai"}, {"champion": "Kalista"}],
                },
            ],
        }
        res = self._post_json("/api/draft/evaluate", eval_payload)
        self.assertEqual(res["global_lockout_count"], 20)
        self.assertEqual(res["current_step_index"], 2)
        self.assertEqual(res["next_slot"]["code"], "BB2")
        self.assertEqual(len(res["winrate"]["timeline"]), 3)
        self.assertEqual(len(res["recommendations"]["top_actions"]), 5)

        brief = self._post_json("/api/draft/brief", eval_payload)
        self.assertTrue(brief["filename"].endswith(".md"))
        self.assertIn("FEARLESSGRID", brief["markdown"])
        self.assertIn("Hard Fearless", brief["markdown"])
        self.assertIn("Riot Games", brief["markdown"])

        # Raw markdown download variant
        req = urllib.request.Request(
            f"{self.base_url}/api/draft/brief?format=markdown",
            data=json.dumps(eval_payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("text/markdown", resp.headers.get("Content-Type", ""))
            self.assertIn("# FEARLESSGRID", resp.read().decode("utf-8"))

    def test_upload_endpoint_if_ingestor_available(self) -> None:
        try:
            import engine.grid_ingestor as gi
        except ImportError:
            self.skipTest("engine.grid_ingestor not yet present")

        # Check if a real .jsonl.zst file exists in external checkout for live upload test
        env_dir = os.environ.get("GRID_DATA_DIR") or os.environ.get("STL_DATA_DIR")
        data_root = (
            Path(env_dir)
            if env_dir
            else Path(__file__).resolve().parents[2] / "_external_grid_data" / "stl-hackathon-2026-grid-starter"
        )
        ext_lol = data_root / "lol"
        sample_zst = next(ext_lol.glob("events_*.jsonl.zst"), None) if ext_lol.exists() else None
        if sample_zst is not None:
            raw_bytes = sample_zst.read_bytes()
            req = urllib.request.Request(
                f"{self.base_url}/api/ingest/upload",
                data=raw_bytes,
                headers={
                    "Content-Type": "application/octet-stream",
                    "X-Filename": sample_zst.name,
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                self.assertEqual(resp.status, 200)
                parsed = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(parsed["status"], "ok")
                self.assertIn("parsed_series", parsed)
        else:
            # Verify fallback synthetic JSON upload path cleanly
            sample_json = json.dumps({"seriesId": "test-1", "games": []}).encode("utf-8")
            req = urllib.request.Request(
                f"{self.base_url}/api/ingest/upload",
                data=sample_json,
                headers={"Content-Type": "application/octet-stream", "X-Filename": "sample.json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                self.assertEqual(resp.status, 200)
                parsed = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(parsed["status"], "ok")


if __name__ == "__main__":
    unittest.main(verbosity=2)
