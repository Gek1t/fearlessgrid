"""Unit & integration tests for FearlessGrid GRID streaming ingestor."""

from __future__ import annotations

import json
import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.grid_ingestor import (  # noqa: E402
    LICENSE_NOTICE,
    ROLES,
    SCHEMA_VERSION,
    build_fallback_bundle,
    classify_rift_zone,
    coord_to_grid,
    infer_team_roles,
    load_or_build_bundle,
    parse_series_file,
    resolve_data_dir,
)

EXTERNAL_DATA_DIR = resolve_data_dir()


class TestLicenseAndHygiene(unittest.TestCase):
    def test_gitignore_blocks_grid_data_and_cache(self) -> None:
        gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
        for pattern in (
            "stl-hackathon-2026-grid-starter/",
            "*.zst",
            "*.jsonl",
            "local_cache/",
            "scouting_bundle.json",
            "meta/",
            "lol/",
            "val/",
        ):
            self.assertIn(pattern, gitignore, f"Missing critical .gitignore entry: {pattern}")

    def test_license_file_present_with_data_notice(self) -> None:
        lic = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", lic)
        self.assertIn("GRID", lic)
        self.assertIn("Riot Games", lic)

    def test_no_raw_grid_files_inside_repo(self) -> None:
        forbidden = []
        for path in REPO_ROOT.rglob("*"):
            if ".git" in path.parts:
                continue
            if path.is_file() and path.suffix.lower() in (".zst", ".jsonl"):
                forbidden.append(str(path))
            if path.is_file() and path.name == "series.csv":
                forbidden.append(str(path))
        self.assertEqual(forbidden, [], f"Forbidden GRID files found in repo: {forbidden}")


class TestGeometryAndRoleInference(unittest.TestCase):
    def test_rift_zone_classification(self) -> None:
        self.assertEqual(classify_rift_zone(2494.0, 13237.0), "TOP_LANE")
        self.assertEqual(classify_rift_zone(4702.0, 10002.0), "TOP_RIVER_GRUBS")
        self.assertEqual(classify_rift_zone(9800.0, 4400.0), "BOT_RIVER_DRAKE")
        self.assertEqual(classify_rift_zone(7500.0, 7500.0), "MID_LANE")
        self.assertEqual(classify_rift_zone(13200.0, 2200.0), "BOT_LANE")
        gx, gy = coord_to_grid(4702.0, 10002.0)
        self.assertTrue(0 <= gx <= 7 and 0 <= gy <= 7)

    def test_infer_team_roles_scrambled_order(self) -> None:
        scrambled = [
            {"player_id": "p5", "champion": "Karma", "minions": 33, "neutral_minions": 0, "net_worth": 9930, "vision_score": 151.4, "items": ["Dream Maker"], "objective_types": []},
            {"player_id": "p4", "champion": "Ezreal", "minions": 367, "neutral_minions": 20, "net_worth": 17418, "vision_score": 63.3, "items": ["Muramana"], "objective_types": ["destroyTurretPlateBot1"]},
            {"player_id": "p2", "champion": "Xin Zhao", "minions": 34, "neutral_minions": 246, "net_worth": 13512, "vision_score": 72.7, "items": ["Jungle Quest Reward"], "objective_types": ["slayVoidGrub"]},
            {"player_id": "p1", "champion": "K'Sante", "minions": 343, "neutral_minions": 4, "net_worth": 14418, "vision_score": 54.9, "items": ["Top Lane Quest Reward"], "objective_types": ["destroyTurretPlateTop1"]},
            {"player_id": "p3", "champion": "Syndra", "minions": 350, "neutral_minions": 5, "net_worth": 15753, "vision_score": 48.9, "items": ["Mid Lane Quest Reward"], "objective_types": ["destroyTurretPlateMid1"]},
        ]
        roles = infer_team_roles(scrambled)
        self.assertEqual(roles, ["SUP", "BOT", "JGL", "TOP", "MID"])


class TestFallbackBundle(unittest.TestCase):
    def test_fallback_bundle_schema_and_isolation(self) -> None:
        bundle = build_fallback_bundle()
        self.assertEqual(bundle["schema_version"], SCHEMA_VERSION)
        self.assertEqual(bundle["mode"], "demo_fallback")
        self.assertTrue(bundle["is_synthetic_fallback"])
        self.assertEqual(bundle["license_notice"], LICENSE_NOTICE)
        # Ensure zero GRID numeric team IDs leak into synthetic fallback
        self.assertNotIn("47351", bundle["teams"])
        self.assertIn("demo_c9", bundle["teams"])
        self.assertGreaterEqual(len(bundle["champions"]), 40)
        self.assertGreaterEqual(len(bundle["featured_scenarios"]), 1)

        c9 = bundle["teams"]["demo_c9"]
        for role in ROLES:
            self.assertIn(role, c9["current_roster"])
            self.assertGreaterEqual(len(c9["current_roster"][role]["pool"]), 3)
        self.assertGreater(len(c9["early_14m"]["kill_heatmap_14m"]), 0)
        self.assertEqual(set(c9["early_14m"]["zone_pressure_14m"].keys()), {
            "TOP_LANE", "MID_LANE", "BOT_LANE", "TOP_RIVER_GRUBS",
            "BOT_RIVER_DRAKE", "BLUE_JUNGLE", "RED_JUNGLE",
        })


@unittest.skipUnless(EXTERNAL_DATA_DIR is not None, "External GRID dataset not present locally")
class TestRealGridParsing(unittest.TestCase):
    def test_parse_real_cloud9_2025_bo3(self) -> None:
        assert EXTERNAL_DATA_DIR is not None
        path = EXTERNAL_DATA_DIR / "lol" / "events_2754509_grid.jsonl.zst"
        res = parse_series_file(path)
        self.assertEqual(res["series_id"], "2754509")
        self.assertTrue(res["valid"])
        self.assertEqual(res["sessions_found"], 1)
        self.assertTrue(res["is_fearless"])
        self.assertEqual(len(res["games"]), 3)
        self.assertEqual(res["unique_champions_picked"], 30)

        g1 = res["games"][0]
        self.assertEqual(len(g1["draft_actions"]), 20)
        self.assertGreater(len(g1["early_kills_14m"]), 0)
        c9_side = "blue" if g1["blue_team_id"] == "47351" else "red"
        c9_roles = {p["role"]: p["player_name"] for p in g1["rosters"][c9_side]}
        self.assertEqual(c9_roles["TOP"], "Thanatos")
        self.assertEqual(c9_roles["JGL"], "Blaber")
        self.assertEqual(c9_roles["MID"], "Loki")
        self.assertEqual(c9_roles["BOT"], "Zven")
        self.assertEqual(c9_roles["SUP"], "Vulcan")

    def test_parse_real_cloud9_2026_bo5_scrambled_roster_and_drake_dedup(self) -> None:
        assert EXTERNAL_DATA_DIR is not None
        path = EXTERNAL_DATA_DIR / "lol" / "events_3000372_grid.jsonl.zst"
        res = parse_series_file(path)
        self.assertEqual(res["series_id"], "3000372")
        self.assertTrue(res["valid"])
        self.assertTrue(res["is_fearless"])
        self.assertEqual(len(res["games"]), 4)
        self.assertEqual(res["unique_champions_picked"], 40)

        g1 = res["games"][0]
        c9_side = "blue" if g1["blue_team_id"] == "47351" else "red"
        c9_roles = {p["role"]: p["player_name"] for p in g1["rosters"][c9_side]}
        self.assertEqual(c9_roles["TOP"], "Thanatos")
        self.assertEqual(c9_roles["JGL"], "Blaber")
        self.assertEqual(c9_roles["MID"], "Loki")
        self.assertEqual(c9_roles["BOT"], "Tactical")
        self.assertEqual(c9_roles["SUP"], "Vulcan")
        # Ensure drakes aren't double-counted in 2026 feeds (max drakes per game is reasonable)
        total_drakes = g1["early_14m"]["blue"]["total_drakes"] + g1["early_14m"]["red"]["total_drakes"]
        self.assertGreater(total_drakes, 0)
        self.assertLessEqual(total_drakes, 8)

    def test_parse_real_two_session_series_2885343(self) -> None:
        assert EXTERNAL_DATA_DIR is not None
        path = EXTERNAL_DATA_DIR / "lol" / "events_2885343_grid.jsonl.zst"
        res = parse_series_file(path)
        self.assertEqual(res["sessions_found"], 2)
        self.assertTrue(res["valid"])
        self.assertEqual(len(res["games"]), 2)
        self.assertEqual(len(res["games"][0]["draft_actions"]), 20)

    def test_parse_real_trailing_started_feed_2885349(self) -> None:
        assert EXTERNAL_DATA_DIR is not None
        path = EXTERNAL_DATA_DIR / "lol" / "events_2885349_grid.jsonl.zst"
        res = parse_series_file(path)
        self.assertTrue(res["valid"])
        self.assertEqual(len(res["games"]), 3)
        self.assertTrue(res["is_fearless"])

    def test_parse_real_lck_and_lec_bo5_and_bytes_upload(self) -> None:
        assert EXTERNAL_DATA_DIR is not None
        # LCK Gen.G BO5 & LEC 5-game series
        lck_path = EXTERNAL_DATA_DIR / "lol" / "events_2847267_grid.jsonl.zst"
        lck_bytes = lck_path.read_bytes()
        lck_res = parse_series_file(lck_bytes, filename="events_2847267_grid.jsonl.zst")
        self.assertTrue(lck_res["valid"])
        self.assertEqual(len(lck_res["games"]), 4)
        self.assertTrue(lck_res["is_fearless"])

        lec_path = EXTERNAL_DATA_DIR / "lol" / "events_2950569_grid.jsonl.zst"
        lec_res = parse_series_file(lec_path)
        self.assertTrue(lec_res["valid"])
        self.assertEqual(len(lec_res["games"]), 5)
        self.assertEqual(lec_res["unique_champions_picked"], 50)

        # Also test direct JSON seriesState bytes upload
        sample_state = {
            "id": "demo-json-upload",
            "format": "best-of-1",
            "valid": True,
            "finished": True,
            "teams": [
                {"id": "t1", "name": "Blue Squad", "score": 1, "won": True},
                {"id": "t2", "name": "Red Squad", "score": 0, "won": False},
            ],
            "games": [
                {
                    "id": "g1",
                    "sequenceNumber": 1,
                    "finished": True,
                    "titleVersion": {"name": "16.17"},
                    "clock": {"currentSeconds": 1820},
                    "draftActions": [
                        {"sequenceNumber": 1, "type": "ban", "drafter": {"id": "t1"}, "draftable": {"id": "c1", "name": "Aurora"}},
                        {"sequenceNumber": 7, "type": "pick", "drafter": {"id": "t1"}, "draftable": {"id": "c2", "name": "Vi"}},
                    ],
                    "teams": [
                        {
                            "id": "t1", "name": "Blue Squad", "side": "blue", "won": True,
                            "firstKill": True, "structuresDestroyed": 9, "objectives": [],
                            "players": [
                                {"id": "1", "name": "Top1", "character": {"id": "a", "name": "K'Sante"}, "kills": 2, "deaths": 1, "killAssistsGiven": 5, "netWorth": 14000, "visionScore": 30, "unitKills": [{"unitName": "minion", "count": 280}]},
                                {"id": "2", "name": "Jgl1", "character": {"id": "b", "name": "Vi"}, "kills": 5, "deaths": 2, "killAssistsGiven": 8, "netWorth": 12000, "visionScore": 45, "unitKills": [{"unitName": "neutralMinion", "count": 210}, {"unitName": "minion", "count": 20}]},
                                {"id": "3", "name": "Mid1", "character": {"id": "c", "name": "Azir"}, "kills": 4, "deaths": 1, "killAssistsGiven": 6, "netWorth": 15000, "visionScore": 35, "unitKills": [{"unitName": "minion", "count": 310}]},
                                {"id": "4", "name": "Bot1", "character": {"id": "d", "name": "Varus"}, "kills": 6, "deaths": 0, "killAssistsGiven": 4, "netWorth": 16000, "visionScore": 28, "unitKills": [{"unitName": "minion", "count": 320}]},
                                {"id": "5", "name": "Sup1", "character": {"id": "e", "name": "Rell"}, "kills": 0, "deaths": 2, "killAssistsGiven": 14, "netWorth": 7500, "visionScore": 110, "unitKills": [{"unitName": "minion", "count": 35}], "inventory": {"items": [{"name": "Celestial Opposition"}]}},
                            ],
                        },
                        {
                            "id": "t2", "name": "Red Squad", "side": "red", "won": False,
                            "firstKill": False, "structuresDestroyed": 2, "objectives": [],
                            "players": [
                                {"id": "6", "name": "Top2", "character": {"id": "f", "name": "Rumble"}, "kills": 1, "deaths": 4, "killAssistsGiven": 2, "netWorth": 11000, "visionScore": 22, "unitKills": [{"unitName": "minion", "count": 250}]},
                                {"id": "7", "name": "Jgl2", "character": {"id": "g", "name": "Skarner"}, "kills": 1, "deaths": 4, "killAssistsGiven": 3, "netWorth": 9500, "visionScore": 40, "unitKills": [{"unitName": "neutralMinion", "count": 185}, {"unitName": "minion", "count": 18}]},
                                {"id": "8", "name": "Mid2", "character": {"id": "h", "name": "Orianna"}, "kills": 2, "deaths": 3, "killAssistsGiven": 2, "netWorth": 12000, "visionScore": 29, "unitKills": [{"unitName": "minion", "count": 290}]},
                                {"id": "9", "name": "Bot2", "character": {"id": "i", "name": "Ezreal"}, "kills": 2, "deaths": 3, "killAssistsGiven": 1, "netWorth": 13000, "visionScore": 25, "unitKills": [{"unitName": "minion", "count": 295}]},
                                {"id": "10", "name": "Sup2", "character": {"id": "j", "name": "Nautilus"}, "kills": 0, "deaths": 3, "killAssistsGiven": 4, "netWorth": 6500, "visionScore": 95, "unitKills": [{"unitName": "minion", "count": 30}], "inventory": {"items": [{"name": "Solstice Sleigh"}]}},
                            ],
                        },
                    ],
                }
            ],
        }
        json_res = parse_series_file(json.dumps(sample_state).encode("utf-8"), filename="sample.json")
        self.assertEqual(json_res["series_id"], "demo-json-upload")
        self.assertEqual(len(json_res["games"]), 1)

    def test_live_cached_bundle_integrity(self) -> None:
        bundle = load_or_build_bundle()
        self.assertEqual(bundle["mode"], "live_grid_745")
        self.assertFalse(bundle["is_synthetic_fallback"])

        s = bundle["summary"]
        self.assertEqual(s["total_series_files"], 745)
        self.assertGreaterEqual(s["valid_series_count"], 720)
        self.assertGreaterEqual(s["total_valid_games"], 1650)
        self.assertGreaterEqual(s["fearless_series"], 540)
        self.assertEqual(s["cloud9_team_id"], "47351")
        self.assertEqual(s["cloud9_series_count"], 53)
        self.assertEqual(bundle["teams"]["47380"]["current_roster"]["TOP"]["name"], "BrokenBlade")

        # No placeholder TBD-1 team in live bundle
        self.assertNotIn("48610", bundle["teams"])

        # Verify Cloud9 Kia + top opponents have complete 5-role active rosters & consistent invariants
        for tid in ("47351", "47363", "340", "47558", "47494", "47380"):
            self.assertIn(tid, bundle["teams"])
            tm = bundle["teams"][tid]
            self.assertEqual(tm["blue_games"] + tm["red_games"], tm["games_played"])
            fs = tm["draft_tendencies"]["fearless_shift"]
            self.assertEqual(fs["g12_games"] + fs["g35_games"], tm["games_played"])
            for role in ROLES:
                self.assertIn(role, tm["current_roster"], f"Missing {role} for {tm['name']}")
                self.assertGreater(len(tm["current_roster"][role]["pool"]), 0)
            self.assertGreater(len(tm["early_14m"]["kill_heatmap_14m"]), 10)

        self.assertGreater(len(bundle["champion_pairs"]["synergy"]), 50)
        self.assertGreater(len(bundle["champion_pairs"]["counters"]), 50)
        self.assertGreaterEqual(len(bundle["featured_scenarios"]), 2)


if __name__ == "__main__":
    unittest.main()
