"""Automated Macro Scouting Dossier & Pre-Match Tactical Brief Generator.

Grounded strictly in parsed GRID Esports LoL telemetry (`scouting_bundle.json`),
answering the exact Cloud9 Category 2 coaching questions:
  - What pick/ban tendencies repeat most often for this opponent?
  - How does the opponent's draft strategy shift in Hard Fearless Games 3-5?
  - Where is their Blue vs. Red side split and First-14m objective priority?
  - Which players/roles are vulnerable to Hard Fearless pool exhaustion?
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

from engine.fearless_engine import (
    DRAFT_SEQUENCE,
    ROLES,
    FearlessSeriesState,
    get_champion_profile,
    normalize_champion_name,
    normalize_role,
)
from engine.winrate_model import DraftWinrateModel


def _safe_rate(num: float, den: float, default: float = 0.0) -> float:
    return round(num / den, 4) if den > 0 else default


class ScoutingEngine:
    """Produces macro scouting dossiers, team catalogs, and Markdown briefs."""

    def __init__(self, bundle: Mapping[str, Any], winrate_model: DraftWinrateModel | None = None) -> None:
        self.bundle = bundle
        self.model = winrate_model or DraftWinrateModel(bundle)
        self.teams: dict[str, dict[str, Any]] = dict(bundle.get("teams") or {})
        self.summary: dict[str, Any] = dict(bundle.get("summary") or {})
        self.global_stats: dict[str, Any] = dict(bundle.get("global_stats") or {})
        self.mode: str = str(bundle.get("mode") or "demo_fallback")
        self.is_synthetic_fallback: bool = bool(bundle.get("is_synthetic_fallback", self.mode != "live_grid_745"))
        self.license_notice: str = str(
            bundle.get("license_notice")
            or "Match data is provided by GRID. League of Legends is a trademark of Riot Games, Inc. This project is not endorsed by Riot Games."
        )

    def _cloud9_id(self) -> str:
        cid = str(self.summary.get("cloud9_team_id") or "47351")
        if cid in self.teams:
            return cid
        for tid, t in self.teams.items():
            if "cloud9" in str(t.get("name", "")).lower():
                return tid
        return next(iter(self.teams.keys()), "47351")

    def list_teams_payload(self) -> dict[str, Any]:
        """Return bootstrap payload for `GET /api/teams`."""
        c9_id = self._cloud9_id()
        teams_list: list[dict[str, Any]] = []
        for tid, t in self.teams.items():
            bg = int(t.get("blue_games", 0))
            rg = int(t.get("red_games", 0))
            teams_list.append(
                {
                    "id": str(t.get("id", tid)),
                    "name": str(t.get("name", tid)),
                    "short_code": str(t.get("short_code", tid[:4].upper())),
                    "region": str(t.get("region", "PRO")),
                    "events": list(t.get("events") or []),
                    "series_played": int(t.get("series_played", 0)),
                    "series_won": int(t.get("series_won", 0)),
                    "games_played": int(t.get("games_played", 0)),
                    "games_won": int(t.get("games_won", 0)),
                    "win_rate": round(float(t.get("win_rate", 0.5)), 4),
                    "blue_win_rate": _safe_rate(float(t.get("blue_wins", 0)), bg, 0.5),
                    "red_win_rate": _safe_rate(float(t.get("red_wins", 0)), rg, 0.5),
                }
            )

        # Put Cloud9 Kia first, then sort by series_played desc
        teams_list.sort(key=lambda x: (0 if x["id"] == c9_id else 1, -x["series_played"], -x["games_played"], x["name"]))

        # Choose sensible default rival (Team Liquid / FlyQuest / highest-series non-C9 team)
        default_red = c9_id
        for preferred in ("47363", "340", "47380", "47558"):
            if preferred in self.teams and preferred != c9_id:
                default_red = preferred
                break
        if default_red == c9_id:
            for item in teams_list:
                if item["id"] != c9_id:
                    default_red = item["id"]
                    break

        champions_list = self.list_champions()
        featured = list(self.bundle.get("featured_scenarios") or [])
        if not featured:
            featured = self._build_default_featured_scenarios(c9_id, default_red)

        return {
            "mode": self.mode,
            "is_synthetic_fallback": self.is_synthetic_fallback,
            "license_notice": self.license_notice,
            "summary": self.summary,
            "global_stats": self.global_stats,
            "default_blue_team_id": c9_id,
            "default_red_team_id": default_red,
            "teams": teams_list,
            "champions": champions_list,
            "featured_scenarios": featured,
            "draft_sequence": [s.to_dict() for s in DRAFT_SEQUENCE],
        }

    def list_champions(self) -> list[dict[str, Any]]:
        """Return enriched champion catalog combining GRID stats + tactical profiles."""
        champs_out: list[dict[str, Any]] = []
        raw_champs = self.bundle.get("champions") or {}
        seen: set[str] = set()
        for raw_key, rec in raw_champs.items():
            cname = normalize_champion_name(str(rec.get("name") or raw_key))
            if not cname or cname in seen:
                continue
            seen.add(cname)
            inferred_roles = [r for r in (normalize_role(x) for x in (rec.get("roles") or [])) if r]
            prof = get_champion_profile(cname, inferred_roles=inferred_roles)
            # Blend GRID observed roles with canonical tactical roles
            merged_roles = list(dict.fromkeys(inferred_roles + list(prof.roles)))[:3] or list(prof.roles)
            champs_out.append(
                {
                    "name": cname,
                    "code": str(rec.get("code") or prof.code),
                    "primary_role": merged_roles[0],
                    "roles": merged_roles,
                    "is_flex": bool(rec.get("is_flex", len(merged_roles) >= 2)),
                    "damage": str(rec.get("damage_type") or prof.damage),
                    "archetype": prof.archetype,
                    "games_picked": int(rec.get("games_picked", 0)),
                    "games_won": int(rec.get("games_won", 0)),
                    "win_rate": round(float(rec.get("win_rate", 0.5)), 4),
                    "games_banned": int(rec.get("games_banned", 0)),
                    "ban_rate": round(float(rec.get("ban_rate", 0.0)), 4),
                    "presence_rate": round(float(rec.get("presence_rate", 0.0)), 4),
                    "phase1_pick_count": int(rec.get("phase1_pick_count", 0)),
                    "phase2_pick_count": int(rec.get("phase2_pick_count", 0)),
                    "g12_picks": int(rec.get("g12_picks", 0)),
                    "g35_picks": int(rec.get("g35_picks", 0)),
                }
            )

        champs_out.sort(key=lambda x: (-x["presence_rate"], -x["games_picked"], x["name"]))
        return champs_out

    def _build_default_featured_scenarios(self, blue_id: str, red_id: str) -> list[dict[str, Any]]:
        """Construct a crisp Game 3 Hard Fearless scenario if bundle did not include one."""
        return [
            {
                "id": "default_g3_fearless",
                "label": "Game 3 Hard Fearless (20 Locked)",
                "description": "BO5 tied 1-1 entering Game 3 with 20 meta picks globally locked from Games 1-2.",
                "format": "BO5",
                "current_game_number": 3,
                "blue_team_id": blue_id,
                "red_team_id": red_id,
                "prior_games": [
                    {
                        "game_number": 1,
                        "blue_team_id": blue_id,
                        "red_team_id": red_id,
                        "winner_team_id": blue_id,
                        "blue_bans": ["Skarner", "Aurora", "Kalista", "Rell", "Jayce"],
                        "red_bans": ["Sejuani", "Azir", "Varus", "Poppy", "Renekton"],
                        "blue_picks": ["K'Sante", "Vi", "Orianna", "Kai'Sa", "Nautilus"],
                        "red_picks": ["Rumble", "Maokai", "Taliyah", "Ezreal", "Rakan"],
                    },
                    {
                        "game_number": 2,
                        "blue_team_id": red_id,
                        "red_team_id": blue_id,
                        "winner_team_id": red_id,
                        "blue_bans": ["Skarner", "Kalista", "Aurora", "Leona", "Gnar"],
                        "red_bans": ["Varus", "Azir", "Sejuani", "Ambessa", "Corki"],
                        "blue_picks": ["Jax", "Xin Zhao", "Ahri", "Ashe", "Alistar"],
                        "red_picks": ["Renekton", "Wukong", "Sylas", "Jhin", "Braum"],
                    },
                ],
            }
        ]

    def _normalize_pick_list(self, items: list[Mapping[str, Any]], team_games: int) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for item in items:
            cname = normalize_champion_name(str(item.get("champion", "")))
            if not cname:
                continue
            games = int(item.get("games", item.get("count", 0)))
            wins = int(item.get("wins", round(games * float(item.get("win_rate", 0.5)))))
            wr = round(float(item.get("win_rate", _safe_rate(wins, games, 0.5))), 4)
            prof = get_champion_profile(cname)
            out.append(
                {
                    "champion": cname,
                    "code": prof.code,
                    "role": prof.primary_role,
                    "games": games,
                    "wins": wins,
                    "win_rate": wr,
                    "pick_rate": round(games / max(1, team_games), 4),
                    "phase1_rate": round(float(item.get("phase1_rate", 0.5)), 4),
                    "share_pct": round(100.0 * games / max(1, team_games), 1),
                }
            )
        return out

    def _normalize_ban_list(self, items: list[Mapping[str, Any]], team_games: int) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for item in items:
            cname = normalize_champion_name(str(item.get("champion", "")))
            if not cname:
                continue
            cnt = int(item.get("count", item.get("games", 0)))
            rate = float(item.get("ban_rate", item.get("rate", cnt / max(1, team_games))))
            prof = get_champion_profile(cname)
            out.append(
                {
                    "champion": cname,
                    "code": prof.code,
                    "role": prof.primary_role,
                    "count": cnt,
                    "ban_rate": round(rate, 4),
                    "ban_pct": round(rate * 100.0, 1),
                }
            )
        return out

    def build_scouting_dossier(self, team_id: str, vs_team_id: str | None = None) -> dict[str, Any]:
        """Build complete opponent macro scouting dossier for `GET /api/scout`."""
        team = self.model.get_team(team_id)
        resolved_id = str(team.get("id", team_id))
        c9_id = self._cloud9_id()
        vs_resolved_id = vs_team_id or (c9_id if resolved_id != c9_id else None)
        vs_team = self.model.get_team(vs_resolved_id) if vs_resolved_id else None

        games_played = int(team.get("games_played", 0))
        games_won = int(team.get("games_won", 0))
        blue_games = int(team.get("blue_games", 0))
        blue_wins = int(team.get("blue_wins", 0))
        red_games = int(team.get("red_games", 0))
        red_wins = int(team.get("red_wins", 0))
        blue_wr = _safe_rate(blue_wins, blue_games, 0.5)
        red_wr = _safe_rate(red_wins, red_games, 0.5)
        side_delta_pct = round((blue_wr - red_wr) * 100.0, 1)

        # Head-to-head lookup
        h2h_raw = None
        if vs_team is not None:
            h2h_raw = (team.get("head_to_head") or {}).get(str(vs_team.get("id")))
        head_to_head = None
        if h2h_raw:
            hg = int(h2h_raw.get("games_played", 0))
            hw = int(h2h_raw.get("games_won", 0))
            head_to_head = {
                "opponent_id": str(vs_team.get("id")) if vs_team else None,
                "opponent_name": str(h2h_raw.get("opponent_name") or (vs_team.get("name") if vs_team else "")),
                "series_played": int(h2h_raw.get("series_played", 0)),
                "series_won": int(h2h_raw.get("series_won", 0)),
                "games_played": hg,
                "games_won": hw,
                "win_rate": _safe_rate(hw, hg, 0.5),
            }

        # Repeat Pick / Ban Tendencies
        dt = team.get("draft_tendencies") or {}
        top_picks = self._normalize_pick_list(list(dt.get("top_picks") or []), games_played)[:10]
        first_pick_b1 = self._normalize_pick_list(list(dt.get("first_pick_b1") or []), max(1, blue_games))[:6]
        top_bans_by = self._normalize_ban_list(list(dt.get("top_bans_by_team") or []), games_played)[:8]
        top_bans_against = self._normalize_ban_list(list(dt.get("top_bans_against_team") or []), games_played)[:8]

        summary_bullets: list[str] = []
        if top_picks:
            tp = top_picks[0]
            summary_bullets.append(
                f"Primary draft anchor: {tp['champion']} ({tp['games']}g, {tp['pick_rate'] * 100:.1f}% pick rate, {tp['win_rate'] * 100:.1f}% WR)."
            )
        if first_pick_b1:
            b1 = first_pick_b1[0]
            summary_bullets.append(
                f"Most repeated Blue B1 opener: {b1['champion']} ({b1['games']} B1 locks, {b1['win_rate'] * 100:.1f}% WR)."
            )
        if top_bans_against:
            ba = top_bans_against[0]
            summary_bullets.append(
                f"Most respect-banned away by opponents: {ba['champion']} ({ba['count']} bans, {ba['ban_pct']:.1f}% of games)."
            )
        if top_bans_by:
            bb = top_bans_by[0]
            summary_bullets.append(
                f"Top self-ban priority: {bb['champion']} ({bb['count']} bans, {bb['ban_pct']:.1f}% of games)."
            )

        # Hard Fearless Shift: Games 1-2 vs Games 3-5
        fs_raw = dt.get("fearless_shift") or {}
        g12_games = int(fs_raw.get("g12_games", 0))
        g12_wr = round(float(fs_raw.get("g12_win_rate", team.get("win_rate", 0.5))), 4)
        g12_unique = int(fs_raw.get("g12_unique_champs", 0))
        g35_games = int(fs_raw.get("g35_games", 0))
        g35_wr = round(float(fs_raw.get("g35_win_rate", team.get("win_rate", 0.5))), 4)
        g35_unique = int(fs_raw.get("g35_unique_champs", 0))

        g12_top = self._normalize_pick_list(list(fs_raw.get("g12_top_picks") or []), max(1, g12_games))[:8]
        g35_top = self._normalize_pick_list(list(fs_raw.get("g35_top_picks") or []), max(1, g35_games))[:8]
        g35_emerging: list[dict[str, Any]] = []
        for item in (fs_raw.get("g35_emerging_picks") or [])[:8]:
            cname = normalize_champion_name(str(item.get("champion", "")))
            if not cname:
                continue
            g12_p = int(item.get("g12_picks", item.get("g12", 0)))
            g35_p = int(item.get("g35_picks", item.get("g35", item.get("games", 0))))
            g35_item_wr = round(float(item.get("g35_win_rate", item.get("win_rate", 0.5))), 4)
            g12_share = 100.0 * g12_p / max(1, g12_games)
            g35_share = 100.0 * g35_p / max(1, g35_games)
            prof = get_champion_profile(cname)
            g35_emerging.append(
                {
                    "champion": cname,
                    "code": prof.code,
                    "role": prof.primary_role,
                    "g12_picks": g12_p,
                    "g35_picks": g35_p,
                    "g35_win_rate": g35_item_wr,
                    "delta_share_pct": round(g35_share - g12_share, 1),
                }
            )

        wr_delta_pct = round((g35_wr - g12_wr) * 100.0, 1)
        # Normalize pool diversity per game to quantify genuine draft expansion
        g12_div = g12_unique / max(1, g12_games)
        g35_div = g35_unique / max(1, g35_games)
        expansion_ratio = round(g35_div / max(0.05, g12_div), 2) if (g12_games and g35_games) else 1.0

        if g35_games < 3:
            fatigue_cls = "SMALL_SAMPLE"
            shift_summary = f"Limited Game 3-5 sample ({g35_games} games); rely on role-level pool depth to plan late-series pinches."
        elif wr_delta_pct <= -5.0:
            fatigue_cls = "HIGH_G35_DROP"
            shift_summary = (
                f"Vulnerable to deep Fearless series: win rate drops {wr_delta_pct:+.1f}% from "
                f"{g12_wr * 100:.1f}% (G1-2, {g12_games}g) to {g35_wr * 100:.1f}% (G3-5, {g35_games}g) "
                f"as champion diversity expands {expansion_ratio:.2f}x."
            )
        elif wr_delta_pct >= 4.0:
            fatigue_cls = "DEEP_POOL_RISER"
            shift_summary = (
                f"Improves in Game 3-5 Fearless scenarios ({wr_delta_pct:+.1f}% WR delta across {g35_games}g); "
                f"pivots reliably into pocket picks ({', '.join(x['champion'] for x in g35_emerging[:3]) or 'deep pool'})."
            )
        else:
            fatigue_cls = "RESILIENT"
            shift_summary = (
                f"Maintains stable performance across Games 3-5 ({g35_wr * 100:.1f}% vs {g12_wr * 100:.1f}% in G1-2, "
                f"{wr_delta_pct:+.1f}% delta) while expanding per-game unique champion variety {expansion_ratio:.2f}x."
            )

        # First-14m Objective Control & SVG Rift Heatmap
        e14_raw = dict(team.get("early_14m") or {})
        raw_heat = list(e14_raw.get("kill_heatmap_14m") or [])
        max_activity = max((int(cell.get("kills", 0)) + int(cell.get("deaths", 0)) for cell in raw_heat), default=1)
        normalized_heat = [
            {
                "gx": int(cell.get("gx", 0)),
                "gy": int(cell.get("gy", 0)),
                "kills": int(cell.get("kills", 0)),
                "deaths": int(cell.get("deaths", 0)),
                "intensity": round((int(cell.get("kills", 0)) + int(cell.get("deaths", 0))) / max(1, max_activity), 3),
                "zone": str(cell.get("zone", "MID_LANE")),
            }
            for cell in raw_heat
        ]

        avg_grubs = round(float(e14_raw.get("avg_voidgrubs", 0.0)), 2)
        avg_drakes_14m = round(float(e14_raw.get("avg_early_drakes_14m", 0.0)), 2)
        vg_first = round(float(e14_raw.get("voidgrub_first_rate", 0.5)), 4)
        if avg_grubs >= 2.5 and vg_first >= 0.52:
            obj_identity = "VOIDGRUBS_TOP_PRESSURE"
        elif avg_drakes_14m >= 1.15:
            obj_identity = "DRAKE_BOT_CONTROL"
        else:
            obj_identity = "BALANCED_MAP"

        early_14m = {
            "first_blood_rate": round(float(e14_raw.get("first_blood_rate", 0.5)), 4),
            "first_tower_rate": round(float(e14_raw.get("first_tower_rate", 0.5)), 4),
            "avg_voidgrubs": avg_grubs,
            "voidgrub_first_rate": vg_first,
            "avg_early_drakes_14m": avg_drakes_14m,
            "avg_total_drakes": round(float(e14_raw.get("avg_total_drakes", 0.0)), 2),
            "herald_rate": round(float(e14_raw.get("herald_rate", 0.5)), 4),
            "avg_barons": round(float(e14_raw.get("avg_barons", 0.0)), 2),
            "avg_towers": round(float(e14_raw.get("avg_towers", 0.0)), 2),
            "avg_plates_top": round(float(e14_raw.get("avg_plates_top", 0.0)), 2),
            "avg_plates_mid": round(float(e14_raw.get("avg_plates_mid", 0.0)), 2),
            "avg_plates_bot": round(float(e14_raw.get("avg_plates_bot", 0.0)), 2),
            "avg_kills_14m": round(float(e14_raw.get("avg_kills_14m", 0.0)), 2),
            "avg_deaths_14m": round(float(e14_raw.get("avg_deaths_14m", 0.0)), 2),
            "objective_identity": obj_identity,
            "kill_heatmap_14m": normalized_heat,
            "zone_pressure_14m": dict(e14_raw.get("zone_pressure_14m") or {}),
        }

        # Roster champion pools per lane
        roster_raw = team.get("current_roster") or {}
        roster_pools: list[dict[str, Any]] = []
        for role in ROLES:
            pdata = roster_raw.get(role) or {}
            pool = list(pdata.get("pool") or [])
            uniq = int(pdata.get("unique_champs", len(pool)))
            depth_tier = "DEEP" if uniq >= 10 else ("MEDIUM" if uniq >= 6 else "NARROW")
            roster_pools.append(
                {
                    "role": role,
                    "player": str(pdata.get("name") or f"{team.get('short_code', 'TEAM')} {role}"),
                    "games": int(pdata.get("games", 0)),
                    "win_rate": round(float(pdata.get("win_rate", 0.5)), 4),
                    "unique_champs": uniq,
                    "depth_tier": depth_tier,
                    "pool": pool[:10],
                }
            )

        # Data-backed "How to Win" imperatives targeting `resolved_id`
        our_ref_id = str(vs_team.get("id")) if vs_team is not None else c9_id
        how_to_win = self.model.generate_how_to_win(our_ref_id, resolved_id, state=None)

        return {
            "mode": self.mode,
            "is_synthetic_fallback": self.is_synthetic_fallback,
            "license_notice": self.license_notice,
            "team": {
                "id": resolved_id,
                "name": str(team.get("name", resolved_id)),
                "short_code": str(team.get("short_code", resolved_id[:4].upper())),
                "region": str(team.get("region", "PRO")),
                "events": list(team.get("events") or []),
                "series_played": int(team.get("series_played", 0)),
                "series_won": int(team.get("series_won", 0)),
                "games_played": games_played,
                "games_won": games_won,
                "win_rate": round(float(team.get("win_rate", _safe_rate(games_won, games_played, 0.5))), 4),
                "blue_games": blue_games,
                "blue_wins": blue_wins,
                "blue_win_rate": blue_wr,
                "red_games": red_games,
                "red_wins": red_wins,
                "red_win_rate": red_wr,
                "side_delta_pct": side_delta_pct,
                "avg_game_duration_sec": int(round(float(team.get("avg_game_duration_sec", 1900)))),
            },
            "vs_team": (
                {
                    "id": str(vs_team.get("id")),
                    "name": str(vs_team.get("name")),
                    "short_code": str(vs_team.get("short_code")),
                }
                if vs_team
                else None
            ),
            "head_to_head": head_to_head,
            "repeat_tendencies": {
                "top_picks": top_picks,
                "first_pick_b1": first_pick_b1,
                "top_bans_by_team": top_bans_by,
                "top_bans_against_team": top_bans_against,
                "summary_bullets": summary_bullets,
            },
            "fearless_shift": {
                "g12_games": g12_games,
                "g12_win_rate": g12_wr,
                "g12_unique_champs": g12_unique,
                "g12_top_picks": g12_top,
                "g35_games": g35_games,
                "g35_win_rate": g35_wr,
                "g35_unique_champs": g35_unique,
                "g35_top_picks": g35_top,
                "g35_emerging_picks": g35_emerging,
                "win_rate_delta_pct": wr_delta_pct,
                "pool_expansion_ratio": expansion_ratio,
                "fatigue_classification": fatigue_cls,
                "strategic_summary": shift_summary,
            },
            "early_14m": early_14m,
            "roster_pools": roster_pools,
            "how_to_win": how_to_win,
            "recent_series": list(team.get("recent_series") or [])[:8],
        }

    def generate_tactical_brief_markdown(
        self,
        team_id: str,
        vs_team_id: str | None = None,
        draft_state: FearlessSeriesState | None = None,
    ) -> tuple[str, str]:
        """Generate a clean coach-ready Pre-Match Tactical Brief in Markdown.

        Returns `(filename, markdown_content)`.
        """
        dossier = self.build_scouting_dossier(team_id, vs_team_id)
        t = dossier["team"]
        vs = dossier["vs_team"]
        rt = dossier["repeat_tendencies"]
        fs = dossier["fearless_shift"]
        e14 = dossier["early_14m"]

        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        vs_code = vs["short_code"] if vs else "C9"
        game_suffix = f"_G{draft_state.active_game}" if draft_state else ""
        filename = f"FearlessGrid_Brief_{vs_code}_vs_{t['short_code']}{game_suffix}.md"

        lines: list[str] = [
            f"# FEARLESSGRID — PRE-MATCH TACTICAL BRIEF",
            f"",
            f"- **Target Opponent**: {t['name']} (`{t['short_code']}`) — {t['region']}",
            f"- **Prepared For**: {vs['name'] if vs else 'Cloud9 Kia'} (`{vs_code}`)",
            f"- **Dataset Provenance**: `{self.mode}` ({self.summary.get('total_series_files', 0)} series / {self.summary.get('total_valid_games', 0)} valid games)",
            f"- **Generated**: {now_utc}",
            f"",
            f"---",
            f"",
            f"## 01. Executive Profile & Side Split",
            f"",
            f"| Metric | Value |",
            f"| :--- | :--- |",
            f"| Series Record | {t['series_won']}W – {max(0, t['series_played'] - t['series_won'])}L ({t['series_played']} series) |",
            f"| Game Win Rate | {t['win_rate'] * 100:.1f}% ({t['games_won']}/{t['games_played']}) |",
            f"| Blue Side Win Rate | {t['blue_win_rate'] * 100:.1f}% ({t['blue_wins']}/{t['blue_games']}) |",
            f"| Red Side Win Rate | {t['red_win_rate'] * 100:.1f}% ({t['red_wins']}/{t['red_games']}) |",
            f"| Blue–Red Delta | {t['side_delta_pct']:+.1f}% |",
            f"| Avg Game Duration | {t['avg_game_duration_sec'] // 60}m {t['avg_game_duration_sec'] % 60:02d}s |",
            f"",
        ]

        if dossier["head_to_head"]:
            h2h = dossier["head_to_head"]
            lines.extend(
                [
                    f"**Head-to-Head vs {vs['name'] if vs else 'Opponent'}**: "
                    f"{t['short_code']} holds {h2h['series_won']}-{max(0, h2h['series_played'] - h2h['series_won'])} in series "
                    f"({h2h['games_won']}-{max(0, h2h['games_played'] - h2h['games_won'])} in games).",
                    "",
                ]
            )

        lines.extend(
            [
                f"## 02. Data-Backed \"How to Win\" Imperatives",
                f"",
            ]
        )
        for item in dossier["how_to_win"]:
            lines.append(f"### [{item['priority']}] {item['title']} (`{item['metric_badge']}`)")
            lines.append(f"- **Evidence**: {item['evidence']}")
            lines.append(f"- **Coaching Action**: {item['action']}")
            lines.append("")

        lines.extend(
            [
                f"## 03. Repeat Pick / Ban Tendencies",
                f"",
                f"| Top Priority Picks | Games | Win Rate | Pick Share |",
                f"| :--- | :---: | :---: | :---: |",
            ]
        )
        for p in rt["top_picks"][:6]:
            lines.append(f"| {p['champion']} ({p['role']}) | {p['games']} | {p['win_rate'] * 100:.1f}% | {p['share_pct']:.1f}% |")
        lines.append("")

        if rt["top_bans_against_team"]:
            lines.extend(
                [
                    f"**Most Respect-Banned Against {t['short_code']}**: "
                    + ", ".join(f"{b['champion']} ({b['count']}x / {b['ban_pct']:.0f}%)" for b in rt["top_bans_against_team"][:5]),
                    "",
                ]
            )
        if rt["top_bans_by_team"]:
            lines.extend(
                [
                    f"**Top Self-Bans By {t['short_code']}**: "
                    + ", ".join(f"{b['champion']} ({b['count']}x / {b['ban_pct']:.0f}%)" for b in rt["top_bans_by_team"][:5]),
                    "",
                ]
            )

        lines.extend(
            [
                f"## 04. Hard Fearless Draft Shift (Games 1–2 vs. Games 3–5)",
                f"",
                f"> {fs['strategic_summary']}",
                f"",
                f"| Split | Games | Win Rate | Unique Champions |",
                f"| :--- | :---: | :---: | :---: |",
                f"| Games 1–2 (Standard Meta) | {fs['g12_games']} | {fs['g12_win_rate'] * 100:.1f}% | {fs['g12_unique_champs']} |",
                f"| Games 3–5 (Deep Fearless) | {fs['g35_games']} | {fs['g35_win_rate'] * 100:.1f}% | {fs['g35_unique_champs']} |",
                f"| **Shift Delta** | — | **{fs['win_rate_delta_pct']:+.1f}%** | **{fs['pool_expansion_ratio']:.2f}x diversity** |",
                f"",
            ]
        )

        if fs["g35_emerging_picks"]:
            lines.append("**Emerging Game 3–5 Pocket Picks**: " + ", ".join(
                f"{e['champion']} (G3-5: {e['g35_picks']}g, {e['g35_win_rate'] * 100:.0f}% WR)" for e in fs["g35_emerging_picks"][:5]
            ))
            lines.append("")

        lines.extend(
            [
                f"## 05. First-14-Minute Macro & Objective Profile",
                f"",
                f"| Metric (<= 14:00) | Value |",
                f"| :--- | :--- |",
                f"| Objective Identity | `{e14['objective_identity']}` |",
                f"| First Blood Rate | {e14['first_blood_rate'] * 100:.1f}% |",
                f"| First Tower Rate | {e14['first_tower_rate'] * 100:.1f}% |",
                f"| Avg Voidgrubs / Game | {e14['avg_voidgrubs']:.2f} (First-Grubs: {e14['voidgrub_first_rate'] * 100:.1f}%) |",
                f"| Avg Early Drakes (<=14m) | {e14['avg_early_drakes_14m']:.2f} (Total/G: {e14['avg_total_drakes']:.2f}) |",
                f"| Rift Herald Control | {e14['herald_rate'] * 100:.1f}% |",
                f"| Early Kills / Deaths (<=14m) | {e14['avg_kills_14m']:.2f} K / {e14['avg_deaths_14m']:.2f} D |",
                f"",
                f"## 06. Roster Champion Pool Depth",
                f"",
                f"| Role | Player | Depth Tier | Unique Champs | Top Comfort Picks |",
                f"| :---: | :--- | :---: | :---: | :--- |",
            ]
        )
        for rp in dossier["roster_pools"]:
            top3 = ", ".join(f"{c['champion']} ({c['games']}g)" for c in rp["pool"][:3]) or "—"
            lines.append(f"| {rp['role']} | {rp['player']} | `{rp['depth_tier']}` | {rp['unique_champs']} | {top3} |")
        lines.append("")

        if draft_state is not None:
            eval_res = self.model.evaluate_draft(draft_state)
            wr = eval_res["winrate"]
            lines.extend(
                [
                    f"## 07. Live Hard Fearless BO5 Snapshot (Game {eval_res['active_game']})",
                    f"",
                    f"- **Matchup**: Blue `{eval_res['blue_team']['name']}` vs. Red `{eval_res['red_team']['name']}`",
                    f"- **Global Fearless Lockouts**: **{eval_res['global_lockout_count']}** champions locked from prior games",
                    f"- **Live Win Probability**: **Blue {wr['blue_win_prob']:.1f}% | Red {wr['red_win_prob']:.1f}%** ({wr['delta_label']})",
                    f"- **Blue Bans / Picks**: {', '.join(eval_res['blue_bans']) or '—'} | {', '.join(eval_res['blue_picks']) or '—'}",
                    f"- **Red Bans / Picks**: {', '.join(eval_res['red_bans']) or '—'} | {', '.join(eval_res['red_picks']) or '—'}",
                    f"",
                ]
            )
            recs = eval_res["recommendations"].get("top_actions") or []
            if recs:
                lines.append(
                    f"**Top Recommended Next Actions ({eval_res['recommendations']['slot_code']} — "
                    f"{eval_res['recommendations']['acting_team_name']} {eval_res['recommendations']['action_type'].upper()})**:"
                )
                for r in recs[:5]:
                    lines.append(f"1. **{r['champion']}** ({r['expected_delta_pct']:+.1f}% WR) — {r['reason']}")
                lines.append("")

        lines.extend(
            [
                f"---",
                f"*{self.license_notice}*",
                f"",
            ]
        )
        return filename, "\n".join(lines)
