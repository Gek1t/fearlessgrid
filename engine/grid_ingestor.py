"""FearlessGrid — Zero-Dependency GRID LoL Streaming Ingestor & Analytics Builder.

Streams official Sky's The Limit 2026 GRID League of Legends `.jsonl.zst` series
feeds + `meta/*.csv` lookup tables from an external, git-isolated checkout of
`cloud9esports/stl-hackathon-2026-grid-starter`, and produces a normalized
analytics cache at `local_cache/scouting_bundle.json` (strictly `.gitignore`d).

License Isolation Notice:
- Never commits or bundles raw GRID `.jsonl.zst` or `meta/*.csv` files.
- When raw GRID data is absent on a judge's machine, `build_fallback_bundle()`
  provides a lightweight synthetic illustrative bundle (`mode: "demo_fallback"`)
  containing zero GRID IDs or reconstructible match records.
- Match data is provided by GRID. League of Legends is a trademark of Riot
  Games, Inc. This project is not endorsed by Riot Games.
"""

from __future__ import annotations

import argparse
import csv
import io
import itertools
import json
import os
import pathlib
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from typing import Any, BinaryIO, Dict, Iterable, List, Optional, Sequence, Tuple, Union

SCHEMA_VERSION = "1.0.0"
ROLES: Tuple[str, ...] = ("TOP", "JGL", "MID", "BOT", "SUP")
EARLY_CUTOFF_SEC = 840  # First 14 minutes (turret plates / early macro window)
MAP_MAX_COORD = 15000.0

LICENSE_NOTICE = (
    "Match data is provided by GRID. League of Legends is a trademark of "
    "Riot Games, Inc. This project is not endorsed by Riot Games."
)

# Elemental / Elder drake event suffixes (avoid double-counting generic `slayDragon` in 2026)
SPECIFIC_DRAKE_TYPES = {
    "slayCloudDrake",
    "slayOceanDrake",
    "slayInfernalDrake",
    "slayMountainDrake",
    "slayHextechDrake",
    "slayChemtechDrake",
    "slayElderDragon",
}

SUPPORT_ITEMS = {
    "World Atlas",
    "Runic Compass",
    "Bounty of Worlds",
    "Solstice Sleigh",
    "Bloodsong",
    "Celestial Opposition",
    "Zaz'Zak's Realmspike",
    "Dream Maker",
}

ROLE_QUEST_ITEMS = {
    "Top Lane Quest Reward": "TOP",
    "Jungle Quest Reward": "JGL",
    "Mid Lane Quest Reward": "MID",
    "Bot Lane Quest Reward": "BOT",
    "Support Quest Reward": "SUP",
}

# Authoritative metadata for all 155 LoL champions observed in 2025-2026 pro GRID feeds:
# (primary_role, secondary_roles, damage_type, tags)
CHAMPION_META: Dict[str, Tuple[str, Tuple[str, ...], str, Tuple[str, ...]]] = {
    "Aatrox": ("TOP", (), "AD", ("FRONTLINE", "ENGAGE", "EARLY")),
    "Ahri": ("MID", (), "AP", ("ENGAGE", "EARLY")),
    "Akali": ("MID", ("TOP",), "AP", ("EARLY", "SPLIT")),
    "Alistar": ("SUP", (), "UTILITY", ("FRONTLINE", "ENGAGE", "PEEL")),
    "Ambessa": ("TOP", ("MID",), "AD", ("FRONTLINE", "ENGAGE")),
    "Amumu": ("JGL", ("SUP",), "AP", ("FRONTLINE", "ENGAGE")),
    "Anivia": ("MID", (), "AP", ("SCALING", "PEEL")),
    "Annie": ("MID", ("SUP",), "AP", ("ENGAGE", "EARLY")),
    "Aphelios": ("BOT", (), "AD", ("SCALING",)),
    "Ashe": ("BOT", ("SUP",), "AD", ("ENGAGE", "EARLY", "POKE")),
    "Aurelion Sol": ("MID", (), "AP", ("SCALING",)),
    "Aurora": ("MID", ("TOP",), "AP", ("ENGAGE", "FLEX")),
    "Azir": ("MID", (), "AP", ("SCALING", "ENGAGE")),
    "Bard": ("SUP", (), "UTILITY", ("ENGAGE", "PEEL")),
    "Blitzcrank": ("SUP", (), "UTILITY", ("ENGAGE", "EARLY")),
    "Brand": ("JGL", ("MID", "SUP"), "AP", ("POKE", "SCALING")),
    "Braum": ("SUP", (), "UTILITY", ("FRONTLINE", "PEEL")),
    "Caitlyn": ("BOT", (), "AD", ("EARLY", "POKE")),
    "Camille": ("TOP", ("SUP",), "AD", ("ENGAGE", "SPLIT")),
    "Cassiopeia": ("MID", ("BOT", "TOP"), "AP", ("SCALING",)),
    "Cho'Gath": ("TOP", ("MID",), "AP", ("FRONTLINE", "SCALING")),
    "Corki": ("BOT", ("MID",), "MIXED", ("POKE", "EARLY")),
    "Darius": ("TOP", ("JGL",), "AD", ("FRONTLINE", "EARLY")),
    "Diana": ("JGL", ("MID",), "AP", ("ENGAGE",)),
    "Dr. Mundo": ("TOP", ("JGL",), "AD", ("FRONTLINE", "SCALING")),
    "Draven": ("BOT", (), "AD", ("EARLY",)),
    "Ekko": ("JGL", ("MID",), "AP", ("SPLIT",)),
    "Elise": ("SUP", ("JGL",), "AP", ("EARLY", "ENGAGE")),
    "Ezreal": ("BOT", (), "MIXED", ("POKE", "EARLY")),
    "Fiddlesticks": ("JGL", ("SUP",), "AP", ("ENGAGE",)),
    "Fiora": ("TOP", (), "AD", ("SPLIT", "SCALING")),
    "Galio": ("MID", ("SUP",), "AP", ("FRONTLINE", "ENGAGE", "PEEL")),
    "Gangplank": ("TOP", (), "AD", ("SCALING", "POKE")),
    "Garen": ("TOP", (), "AD", ("FRONTLINE", "SPLIT")),
    "Gnar": ("TOP", (), "AD", ("FRONTLINE", "ENGAGE", "SPLIT")),
    "Gragas": ("TOP", ("JGL", "MID", "SUP"), "AP", ("FRONTLINE", "ENGAGE", "PEEL", "FLEX")),
    "Graves": ("JGL", ("TOP",), "AD", ("EARLY", "SCALING")),
    "Gwen": ("TOP", ("JGL",), "AP", ("SCALING", "SPLIT")),
    "Hecarim": ("JGL", (), "AD", ("ENGAGE", "EARLY")),
    "Hwei": ("MID", ("BOT", "SUP"), "AP", ("POKE", "SCALING")),
    "Irelia": ("TOP", ("MID",), "AD", ("EARLY", "SPLIT")),
    "Ivern": ("JGL", (), "UTILITY", ("PEEL",)),
    "Janna": ("SUP", (), "UTILITY", ("PEEL",)),
    "Jarvan IV": ("JGL", (), "AD", ("FRONTLINE", "ENGAGE", "EARLY")),
    "Jax": ("TOP", ("JGL",), "MIXED", ("FRONTLINE", "SPLIT", "SCALING")),
    "Jayce": ("TOP", ("MID",), "AD", ("POKE", "EARLY", "FLEX")),
    "Jhin": ("BOT", (), "AD", ("EARLY", "POKE", "ENGAGE")),
    "Jinx": ("BOT", (), "AD", ("SCALING",)),
    "K'Sante": ("TOP", (), "AD", ("FRONTLINE", "PEEL", "ENGAGE")),
    "Kai'Sa": ("BOT", (), "MIXED", ("SCALING",)),
    "Kalista": ("BOT", (), "AD", ("EARLY", "ENGAGE")),
    "Karma": ("SUP", ("MID", "TOP"), "AP", ("POKE", "PEEL", "EARLY", "FLEX")),
    "Karthus": ("JGL", (), "AP", ("SCALING",)),
    "Kassadin": ("MID", (), "AP", ("SCALING",)),
    "Kennen": ("TOP", (), "AP", ("ENGAGE",)),
    "Kha'Zix": ("JGL", (), "AD", ("EARLY",)),
    "Kindred": ("JGL", (), "AD", ("SCALING", "PEEL")),
    "Kled": ("TOP", (), "AD", ("ENGAGE", "EARLY")),
    "Kog'Maw": ("BOT", (), "MIXED", ("SCALING",)),
    "LeBlanc": ("MID", ("SUP",), "AP", ("EARLY",)),
    "Lee Sin": ("JGL", (), "AD", ("EARLY", "ENGAGE")),
    "Leona": ("SUP", (), "UTILITY", ("FRONTLINE", "ENGAGE")),
    "Lillia": ("JGL", (), "AP", ("SCALING", "ENGAGE")),
    "Lissandra": ("MID", (), "AP", ("ENGAGE", "PEEL")),
    "Locke": ("MID", (), "AP", ("EARLY", "ENGAGE")),
    "Lucian": ("BOT", ("MID",), "AD", ("EARLY",)),
    "Lulu": ("SUP", (), "UTILITY", ("PEEL",)),
    "Lux": ("SUP", ("MID",), "AP", ("POKE",)),
    "Malphite": ("TOP", (), "AP", ("FRONTLINE", "ENGAGE")),
    "Malzahar": ("MID", (), "AP", ("PEEL", "ENGAGE")),
    "Maokai": ("JGL", ("SUP", "TOP"), "AP", ("FRONTLINE", "ENGAGE", "FLEX")),
    "Mel": ("MID", ("BOT", "SUP"), "AP", ("POKE", "SCALING")),
    "Milio": ("SUP", (), "UTILITY", ("PEEL", "SCALING")),
    "Miss Fortune": ("BOT", (), "AD", ("EARLY",)),
    "Mordekaiser": ("TOP", (), "AP", ("FRONTLINE", "SPLIT")),
    "Morgana": ("SUP", ("JGL", "MID"), "AP", ("PEEL",)),
    "Naafiri": ("JGL", ("MID",), "AD", ("EARLY",)),
    "Nami": ("SUP", (), "UTILITY", ("PEEL", "EARLY")),
    "Nasus": ("TOP", (), "AD", ("FRONTLINE", "SCALING", "SPLIT")),
    "Nautilus": ("SUP", (), "UTILITY", ("FRONTLINE", "ENGAGE", "EARLY")),
    "Neeko": ("SUP", ("MID",), "AP", ("ENGAGE", "EARLY", "FLEX")),
    "Nidalee": ("JGL", ("TOP",), "AP", ("EARLY", "POKE")),
    "Nilah": ("BOT", (), "AD", ("SCALING", "ENGAGE")),
    "Nocturne": ("JGL", (), "AD", ("ENGAGE", "EARLY")),
    "Olaf": ("TOP", ("JGL",), "AD", ("FRONTLINE", "EARLY")),
    "Orianna": ("MID", (), "AP", ("SCALING", "ENGAGE")),
    "Ornn": ("TOP", (), "MIXED", ("FRONTLINE", "ENGAGE", "SCALING")),
    "Pantheon": ("JGL", ("SUP", "TOP", "MID"), "AD", ("EARLY", "ENGAGE", "FLEX")),
    "Poppy": ("SUP", ("JGL", "TOP"), "AD", ("FRONTLINE", "PEEL", "ENGAGE", "FLEX")),
    "Pyke": ("SUP", (), "AD", ("EARLY", "ENGAGE")),
    "Qiyana": ("JGL", ("MID",), "AD", ("EARLY", "ENGAGE")),
    "Quinn": ("TOP", (), "AD", ("EARLY", "SPLIT")),
    "Rakan": ("SUP", (), "UTILITY", ("ENGAGE", "PEEL")),
    "Rammus": ("JGL", (), "MIXED", ("FRONTLINE", "ENGAGE")),
    "Rek'Sai": ("TOP", ("JGL",), "AD", ("FRONTLINE", "EARLY")),
    "Rell": ("SUP", (), "UTILITY", ("FRONTLINE", "ENGAGE")),
    "Renata Glasc": ("SUP", (), "UTILITY", ("PEEL",)),
    "Renekton": ("TOP", (), "AD", ("FRONTLINE", "EARLY")),
    "Riven": ("TOP", (), "AD", ("EARLY", "SPLIT")),
    "Rumble": ("TOP", ("MID",), "AP", ("EARLY", "ENGAGE")),
    "Ryze": ("MID", ("TOP",), "AP", ("SCALING", "SPLIT")),
    "Sejuani": ("JGL", ("TOP",), "AP", ("FRONTLINE", "ENGAGE")),
    "Senna": ("BOT", ("SUP",), "AD", ("SCALING", "POKE", "PEEL")),
    "Seraphine": ("SUP", ("BOT", "MID"), "AP", ("PEEL", "SCALING", "ENGAGE")),
    "Sett": ("TOP", ("SUP",), "AD", ("FRONTLINE", "ENGAGE")),
    "Shen": ("TOP", ("SUP",), "MIXED", ("FRONTLINE", "PEEL", "SPLIT")),
    "Shyvana": ("JGL", (), "AP", ("SCALING", "POKE")),
    "Singed": ("TOP", (), "AP", ("FRONTLINE", "ENGAGE")),
    "Sion": ("TOP", (), "AD", ("FRONTLINE", "ENGAGE", "SCALING")),
    "Sivir": ("BOT", (), "AD", ("SCALING", "ENGAGE")),
    "Skarner": ("JGL", ("TOP",), "AD", ("FRONTLINE", "ENGAGE")),
    "Smolder": ("BOT", ("MID", "TOP"), "AD", ("SCALING",)),
    "Sona": ("SUP", (), "UTILITY", ("PEEL", "SCALING")),
    "Soraka": ("SUP", (), "UTILITY", ("PEEL", "SCALING")),
    "Swain": ("MID", ("BOT", "SUP", "TOP"), "AP", ("FRONTLINE",)),
    "Sylas": ("MID", ("TOP", "JGL"), "AP", ("ENGAGE", "FLEX")),
    "Syndra": ("MID", (), "AP", ("EARLY", "SCALING")),
    "Tahm Kench": ("SUP", ("TOP",), "AP", ("FRONTLINE", "PEEL")),
    "Taliyah": ("MID", ("JGL",), "AP", ("EARLY", "PEEL")),
    "Talon": ("JGL", ("MID",), "AD", ("EARLY",)),
    "Taric": ("SUP", (), "UTILITY", ("FRONTLINE", "PEEL")),
    "Thresh": ("SUP", (), "UTILITY", ("PEEL", "ENGAGE")),
    "Tristana": ("MID", ("BOT",), "AD", ("EARLY", "SCALING")),
    "Trundle": ("JGL", ("TOP",), "AD", ("FRONTLINE", "EARLY", "SPLIT")),
    "Tryndamere": ("TOP", (), "AD", ("SPLIT",)),
    "Twisted Fate": ("MID", ("TOP",), "AP", ("EARLY", "SPLIT")),
    "Twitch": ("BOT", (), "AD", ("SCALING",)),
    "Udyr": ("TOP", ("JGL",), "AP", ("FRONTLINE",)),
    "Urgot": ("TOP", (), "AD", ("FRONTLINE",)),
    "Varus": ("BOT", (), "MIXED", ("EARLY", "POKE", "ENGAGE")),
    "Vayne": ("BOT", ("TOP",), "AD", ("SCALING", "SPLIT")),
    "Veigar": ("MID", (), "AP", ("SCALING",)),
    "Vex": ("MID", (), "AP", ("ENGAGE",)),
    "Vi": ("JGL", (), "AD", ("FRONTLINE", "ENGAGE", "EARLY")),
    "Viego": ("JGL", (), "AD", ("SCALING",)),
    "Viktor": ("MID", (), "AP", ("SCALING", "POKE")),
    "Vladimir": ("TOP", ("MID",), "AP", ("SCALING",)),
    "Volibear": ("JGL", ("TOP",), "MIXED", ("FRONTLINE", "EARLY", "ENGAGE")),
    "Warwick": ("TOP", ("JGL",), "MIXED", ("FRONTLINE", "EARLY")),
    "Wukong": ("JGL", ("TOP",), "AD", ("FRONTLINE", "ENGAGE")),
    "Xayah": ("BOT", (), "AD", ("SCALING", "PEEL")),
    "Xerath": ("MID", ("SUP",), "AP", ("POKE",)),
    "Xin Zhao": ("JGL", (), "AD", ("FRONTLINE", "ENGAGE", "EARLY")),
    "Yasuo": ("MID", ("TOP", "BOT"), "AD", ("SCALING", "ENGAGE")),
    "Yone": ("MID", ("TOP",), "MIXED", ("SCALING", "ENGAGE", "FLEX")),
    "Yorick": ("TOP", (), "AD", ("SPLIT", "FRONTLINE")),
    "Yunara": ("BOT", (), "AD", ("SCALING",)),
    "Yuumi": ("SUP", (), "UTILITY", ("PEEL", "SCALING")),
    "Zaahen": ("TOP", ("JGL",), "AD", ("FRONTLINE", "ENGAGE")),
    "Zac": ("JGL", ("TOP", "SUP"), "AP", ("FRONTLINE", "ENGAGE")),
    "Zed": ("JGL", ("MID",), "AD", ("EARLY",)),
    "Zeri": ("BOT", (), "AD", ("SCALING",)),
    "Ziggs": ("BOT", ("MID",), "AP", ("POKE", "EARLY")),
    "Zilean": ("SUP", ("MID",), "UTILITY", ("PEEL", "SCALING")),
    "Zoe": ("MID", (), "AP", ("POKE", "EARLY")),
    "Zyra": ("JGL", ("SUP",), "AP", ("POKE", "PEEL")),
}

TEAM_SHORT_CODES: Dict[str, str] = {
    "Cloud9 Kia": "C9",
    "Team Liquid Alienware": "TL",
    "FlyQuest": "FLY",
    "100 Thieves": "100T",
    "Shopify Rebellion": "SR",
    "Dignitas": "DIG",
    "Disguised": "DSG",
    "LYON": "LYON",
    "Sentinels": "SEN",
    "Gen.G Esports": "GEN",
    "T1": "T1",
    "Hanwha Life Esports": "HLE",
    "Dplus KIA": "DK",
    "KT Rolster": "KT",
    "NONGSHIM RED FORCE": "NS",
    "BNK FearX": "BFX",
    "OKSavingsBank BRION": "BRO",
    "DRX": "DRX",
    "DN FREECS": "DNF",
    "G2 Esports": "G2",
    "Fnatic": "FNC",
    "Karmine Corp": "KC",
    "Karmine Corp Blue": "KCB",
    "Movistar KOI": "MKOI",
    "GIANTX": "GX",
    "Team Vitality": "VIT",
    "Team Heretics": "TH",
    "SK Gaming": "SK",
    "Rogue": "RGE",
    "Shifters": "SHF",
    "Natus Vincere": "NAVI",
    "Los Ratones": "LR",
    "LOUD": "LLL",
    "Pain Gaming": "PNG",
    "FURIA": "FUR",
    "RED Kalunga": "RED",
    "Vivo Keyd Stars": "VKS",
    "Fluxo W7M": "FXW",
    "LEVIATÁN": "LEV",
    "Isurus": "ISG",
}


def make_champ_code(name: str) -> str:
    """Create a crisp 3-character Swiss monogram code for a champion name."""
    cleaned = "".join(ch for ch in name.upper() if ch.isalnum())
    if len(cleaned) >= 3:
        return cleaned[:3]
    return cleaned.ljust(3, "X")


def make_team_code(name: str) -> str:
    """Create a crisp 2-4 character broadcast tag for a team name."""
    if name in TEAM_SHORT_CODES:
        return TEAM_SHORT_CODES[name]
    words = [w for w in name.replace("-", " ").split() if w]
    if len(words) >= 2:
        code = "".join(w[0].upper() for w in words[:4] if w[0].isalnum())
        if len(code) >= 2:
            return code[:4]
    cleaned = "".join(ch for ch in name.upper() if ch.isalnum())
    return (cleaned[:3] or "TM")


def infer_region(events: Iterable[str]) -> str:
    joined = " ".join(events).upper()
    if "LCK" in joined:
        return "LCK"
    if "LEC" in joined:
        return "LEC"
    if "LTA SOUTH" in joined:
        return "LTA-S"
    if "LCS" in joined or "LTA" in joined:
        return "LCS/LTA"
    return "PRO"


def classify_rift_zone(x: float, y: float) -> str:
    """Map Summoner's Rift (x, y) coordinates in [0..15000] to 7 tactical zones."""
    nx = max(0.0, min(1.0, x / MAP_MAX_COORD))
    ny = max(0.0, min(1.0, y / MAP_MAX_COORD))
    if (nx < 0.25 and ny > 0.28) or (ny > 0.75 and nx < 0.72):
        return "TOP_LANE"
    if (ny < 0.25 and nx > 0.28) or (nx > 0.75 and ny < 0.72):
        return "BOT_LANE"
    if abs(nx - ny) < 0.14 and 0.18 <= nx <= 0.82 and 0.18 <= ny <= 0.82:
        return "MID_LANE"
    if abs((nx + ny) - 1.0) < 0.18:
        return "TOP_RIVER_GRUBS" if nx < 0.50 else "BOT_RIVER_DRAKE"
    return "BLUE_JUNGLE" if (nx + ny) < 1.0 else "RED_JUNGLE"


def coord_to_grid(x: float, y: float) -> Tuple[int, int]:
    """Bin Rift coordinates into an 8x8 grid (gx=0..7 left->right, gy=0..7 bot->top)."""
    gx = min(7, max(0, int((x / MAP_MAX_COORD) * 8.0)))
    gy = min(7, max(0, int((y / MAP_MAX_COORD) * 8.0)))
    return gx, gy


def _open_zst_stream(source: Union[pathlib.Path, bytes]) -> Iterable[bytes]:
    """Yield binary lines from a `.zst` path or bytes buffer with zero external deps."""
    try:
        from compression import zstd as std_zstd  # Python 3.14+ stdlib

        if isinstance(source, bytes):
            raw_bytes = std_zstd.decompress(source)
            for line in raw_bytes.splitlines():
                if line:
                    yield line
            return
        with std_zstd.open(source, "rb") as fh:
            for line in fh:
                if line:
                    yield line
        return
    except ImportError:
        pass

    try:
        import zstandard  # type: ignore

        dctx = zstandard.ZstdDecompressor()
        if isinstance(source, bytes):
            with dctx.stream_reader(io.BytesIO(source)) as reader:
                text_stream = io.BufferedReader(reader)
                for line in text_stream:
                    if line:
                        yield line
            return
        with open(source, "rb") as raw_fh:
            with dctx.stream_reader(raw_fh) as reader:
                for line in io.BufferedReader(reader):
                    if line:
                        yield line
        return
    except ImportError:
        pass

    # Fallback to system `zstd` CLI if present
    if isinstance(source, bytes):
        proc = subprocess.run(
            ["zstd", "-dc"], input=source, capture_output=True, check=True
        )
        for line in proc.stdout.splitlines():
            if line:
                yield line
    else:
        proc = subprocess.Popen(
            ["zstd", "-dc", str(source)], stdout=subprocess.PIPE
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            if line:
                yield line
        proc.wait()


def _iter_source_lines(
    source: Union[pathlib.Path, str, bytes], filename: str = ""
) -> Tuple[str, Iterable[bytes]]:
    """Detect format (`.zst`, `.jsonl`, `.json`) and return `(kind, byte_lines)`."""
    if isinstance(source, (str, pathlib.Path)):
        p = pathlib.Path(source)
        name = (filename or p.name).lower()
        if name.endswith(".zst"):
            return "jsonl", _open_zst_stream(p)
        if name.endswith(".json") and not name.endswith(".jsonl"):
            return "json", [p.read_bytes()]
        return "jsonl", p.open("rb")

    data: bytes = source
    name = filename.lower()
    # Zstandard magic bytes: 28 B5 2F FD
    if data[:4] == b"\x28\xb5\x2f\xfd" or name.endswith(".zst"):
        return "jsonl", _open_zst_stream(data)
    stripped = data.lstrip()
    if name.endswith(".json") and not name.endswith(".jsonl"):
        # Could be single JSON object or JSONL saved with .json extension
        lines = [ln for ln in data.splitlines() if ln.strip()]
        if len(lines) == 1 or stripped.startswith(b"["):
            return "json", [data]
        return "jsonl", lines
    return "jsonl", [ln for ln in data.splitlines() if ln.strip()]


def resolve_data_dir(data_dir: Optional[Union[str, pathlib.Path]] = None) -> Optional[pathlib.Path]:
    """Locate the external `stl-hackathon-2026-grid-starter` directory if present."""
    candidates: List[pathlib.Path] = []
    if data_dir:
        candidates.append(pathlib.Path(data_dir))
    for env_key in ("STL_DATA_DIR", "GRID_DATA_DIR"):
        val = os.environ.get(env_key)
        if val:
            candidates.append(pathlib.Path(val))

    repo_root = pathlib.Path(__file__).resolve().parent.parent
    parent = repo_root.parent
    candidates.extend(
        [
            parent / "_external_grid_data" / "stl-hackathon-2026-grid-starter",
            parent / "stl-hackathon-2026-grid-starter",
        ]
    )
    for cand in candidates:
        if (cand / "lol" / "series.csv").is_file():
            return cand
    return None


def infer_team_roles(
    players: List[Dict[str, Any]],
    player_role_priors: Optional[Dict[str, str]] = None,
) -> List[str]:
    """Assign each of the 5 players to a unique role in `(TOP, JGL, MID, BOT, SUP)`.

    Combines explicit 2026 Lane Quest items, neutralMinion jungle signature,
    Support quest item + vision/economy profile, turret-plate lane clues,
    champion role priors, and optional corpus-level player consensus priors.
    """
    n = len(players)
    if n == 0:
        return []
    if n != 5:
        assigned: List[str] = []
        used = set()
        for pl in players:
            pid = pl.get("player_id", "")
            if player_role_priors and pid in player_role_priors and player_role_priors[pid] not in used:
                r = player_role_priors[pid]
            else:
                meta = CHAMPION_META.get(pl.get("champion", ""))
                r = meta[0] if meta and meta[0] not in used else next((x for x in ROLES if x not in used), "MID")
            assigned.append(r)
            used.add(r)
        return assigned

    # Precompute economy & vision ranks within the 5-man team
    min_nw = min(p.get("net_worth", 0) for p in players)
    max_vis = max(p.get("vision_score", 0.0) for p in players)

    scores: List[Dict[str, float]] = []
    for pl in players:
        s: Dict[str, float] = {r: 0.0 for r in ROLES}
        items = set(pl.get("items", []))
        objs = set(pl.get("objective_types", []))
        minions = pl.get("minions", 0)
        neutrals = pl.get("neutral_minions", 0)
        nw = pl.get("net_worth", 0)
        vis = pl.get("vision_score", 0.0)
        champ = pl.get("champion", "")
        pid = pl.get("player_id", "")

        # 1. Explicit 2026 Season Role Quest items (near-ground-truth)
        for item_name, role in ROLE_QUEST_ITEMS.items():
            if item_name in items:
                s[role] += 110.0

        # 2. Support quest items
        if items & SUPPORT_ITEMS:
            s["SUP"] += 95.0

        # 3. Jungle neutralMinion signature (works across 2025 & 2026)
        if neutrals >= 50 and neutrals > minions:
            s["JGL"] += 95.0
        elif neutrals >= 35 and neutrals > minions * 0.7:
            s["JGL"] += 45.0
        if any(o.startswith("slayRiftScuttler") or o == "slayVoidGrub" for o in objs):
            s["JGL"] += 16.0

        # 4. Support economy / low-CS / high-vision signature
        if minions < 85 and neutrals < 40:
            s["SUP"] += 42.0
            if nw == min_nw:
                s["SUP"] += 22.0
            if max_vis > 0 and vis >= max_vis * 0.85:
                s["SUP"] += 20.0
        elif minions >= 120:
            s["SUP"] -= 25.0

        # 5. Lane turret plate signals
        if any("TurretPlateTop" in o for o in objs):
            s["TOP"] += 7.0
        if any("TurretPlateMid" in o for o in objs):
            s["MID"] += 7.0
        if any("TurretPlateBot" in o for o in objs):
            s["BOT"] += 5.0
            s["SUP"] += 3.0

        # 6. Champion role priors
        meta = CHAMPION_META.get(champ)
        if meta:
            s[meta[0]] += 19.0
            for sec in meta[1]:
                s[sec] += 11.0

        # 7. Corpus-level player consensus prior (Pass 2)
        if player_role_priors and pid in player_role_priors:
            s[player_role_priors[pid]] += 42.0

        scores.append(s)

    best_perm: Tuple[str, ...] = ROLES
    best_total = -1e9
    for perm in itertools.permutations(ROLES):
        tot = sum(scores[i][perm[i]] for i in range(5))
        if tot > best_total:
            best_total = tot
            best_perm = perm
    return list(best_perm)


def _extract_team_objectives(team_obj_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Summarize final full-state team objectives cleanly across 2025 & 2026 patches."""
    by_type: Dict[str, Tuple[int, bool]] = {}
    for o in team_obj_list or []:
        otype = o.get("type", "")
        cnt = int(o.get("completionCount") or 0)
        first = bool(o.get("completedFirst"))
        by_type[otype] = (cnt, first)

    specific_drakes = sum(by_type.get(dt, (0, False))[0] for dt in SPECIFIC_DRAKE_TYPES)
    generic_drakes = by_type.get("slayDragon", (0, False))[0]
    # Never double-count `slayDragon` when specific elemental drake counters exist
    total_drakes = specific_drakes if specific_drakes > 0 else generic_drakes

    voidgrubs, voidgrub_first = by_type.get("slayVoidGrub", (0, False))
    herald, _ = by_type.get("slayRiftHerald", (0, False))
    barons, _ = by_type.get("slayBaron", (0, False))
    _, first_tower = by_type.get("destroyTower", (0, False))

    plates_top = sum(
        cnt
        for k, (cnt, _) in by_type.items()
        if k.startswith("destroyTurretPlateTop")
    )
    plates_mid = sum(
        cnt
        for k, (cnt, _) in by_type.items()
        if k.startswith("destroyTurretPlateMid")
    )
    plates_bot = sum(
        cnt
        for k, (cnt, _) in by_type.items()
        if k.startswith("destroyTurretPlateBot")
    )

    return {
        "voidgrubs": voidgrubs,
        "voidgrub_first": voidgrub_first,
        "herald": herald,
        "barons": barons,
        "total_drakes": total_drakes,
        "first_tower": first_tower,
        "plates_top": plates_top,
        "plates_mid": plates_mid,
        "plates_bot": plates_bot,
    }


def _extract_session_record(
    final_state: Dict[str, Any],
    early_events: Dict[str, Dict[str, Any]],
    rolled_back_games: set,
    player_role_priors: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Normalize one GRID feed session's final state + early-14m events."""
    series_id = str(final_state.get("id") or "")
    fmt = str(final_state.get("format") or "unknown")
    valid = bool(final_state.get("valid", True))
    finished = bool(final_state.get("finished", False))

    series_teams = []
    for t in final_state.get("teams", []):
        series_teams.append(
            {
                "id": str(t.get("id", "")),
                "name": str(t.get("name", "")).strip(),
                "score": int(t.get("score") or 0),
                "won": bool(t.get("won", False)),
            }
        )

    games_out = []
    all_picked_across_series: List[str] = []
    fearless_repeat = False
    seen_series_champs = set()

    for g in sorted(
        final_state.get("games", []),
        key=lambda x: int(x.get("sequenceNumber") or 0),
    ):
        gid = str(g.get("id") or "")
        if gid in rolled_back_games:
            continue
        g_num = int(g.get("sequenceNumber") or (len(games_out) + 1))
        g_finished = bool(g.get("finished", False))
        patch = str((g.get("titleVersion") or {}).get("name") or "")
        duration_sec = int((g.get("clock") or {}).get("currentSeconds") or 0)

        teams_by_side: Dict[str, Dict[str, Any]] = {}
        side_by_team_id: Dict[str, str] = {}
        winner_team_id = ""
        winner_side = ""

        for t in g.get("teams", []):
            side = str(t.get("side") or "").lower()
            tid = str(t.get("id") or "")
            if side not in ("blue", "red"):
                continue
            teams_by_side[side] = t
            side_by_team_id[tid] = side
            if t.get("won"):
                winner_team_id = tid
                winner_side = side

        if "blue" not in teams_by_side or "red" not in teams_by_side:
            continue

        # Parse draft actions sorted by sequenceNumber
        draft_actions = []
        blue_bans: List[str] = []
        red_bans: List[str] = []
        blue_picks_draft: List[str] = []
        red_picks_draft: List[str] = []

        for da in sorted(
            g.get("draftActions", []) or [],
            key=lambda x: int(x.get("sequenceNumber") or 0),
        ):
            step = int(da.get("sequenceNumber") or 0)
            dtype = str(da.get("type") or "").lower()
            drafter_id = str((da.get("drafter") or {}).get("id") or "")
            d_side = side_by_team_id.get(drafter_id, "")
            draftable = da.get("draftable") or {}
            champ_name = str(draftable.get("name") or "").strip()
            champ_id = str(draftable.get("id") or "")
            if not champ_name:
                continue
            draft_actions.append(
                {
                    "step": step,
                    "type": dtype,
                    "side": d_side,
                    "team_id": drafter_id,
                    "champion": champ_name,
                    "champion_id": champ_id,
                }
            )
            if dtype == "ban":
                if d_side == "blue":
                    blue_bans.append(champ_name)
                elif d_side == "red":
                    red_bans.append(champ_name)
            elif dtype == "pick":
                if d_side == "blue":
                    blue_picks_draft.append(champ_name)
                elif d_side == "red":
                    red_picks_draft.append(champ_name)

        # Parse rosters + raw role signals for each side
        rosters: Dict[str, List[Dict[str, Any]]] = {"blue": [], "red": []}
        game_champs: List[str] = []
        for side in ("blue", "red"):
            t = teams_by_side[side]
            raw_players = []
            for pl in t.get("players", []) or []:
                ch_obj = pl.get("character") or {}
                cname = str(ch_obj.get("name") or "").strip()
                cid = str(ch_obj.get("id") or "")
                uk = {u.get("unitName", ""): int(u.get("count") or 0) for u in (pl.get("unitKills") or [])}
                items = [
                    str(it.get("name") or "")
                    for it in ((pl.get("inventory") or {}).get("items") or [])
                    if it.get("name")
                ]
                obj_types = [
                    str(o.get("type") or "")
                    for o in (pl.get("objectives") or [])
                    if o.get("type")
                ]
                raw_players.append(
                    {
                        "player_id": str(pl.get("id") or ""),
                        "player_name": str(pl.get("name") or "").strip(),
                        "champion": cname,
                        "champion_id": cid,
                        "kills": int(pl.get("kills") or 0),
                        "deaths": int(pl.get("deaths") or 0),
                        "assists": int(pl.get("killAssistsGiven") or 0),
                        "net_worth": int(pl.get("netWorth") or 0),
                        "vision_score": round(float(pl.get("visionScore") or 0.0), 1),
                        "minions": uk.get("minion", 0),
                        "neutral_minions": uk.get("neutralMinion", 0),
                        "items": items,
                        "objective_types": obj_types,
                    }
                )
                if cname:
                    game_champs.append(cname)

            assigned_roles = infer_team_roles(raw_players, player_role_priors)
            for rp, role in zip(raw_players, assigned_roles):
                rp["role"] = role
            # Sort roster cleanly in standard TOP->SUP order
            role_order = {r: idx for idx, r in enumerate(ROLES)}
            raw_players.sort(key=lambda x: role_order.get(x["role"], 99))
            rosters[side] = raw_players

        if any(c in seen_series_champs for c in game_champs):
            fearless_repeat = True
        seen_series_champs.update(game_champs)
        all_picked_across_series.extend(game_champs)

        # Combine final-state objective totals with <=14m stream events
        ev_bucket = early_events.get(gid) or early_events.get(f"seq:{g_num}") or {}
        early_by_side: Dict[str, Dict[str, Any]] = {}
        for side in ("blue", "red"):
            t = teams_by_side[side]
            tid = str(t.get("id") or "")
            obj_sum = _extract_team_objectives(t.get("objectives", []))
            kills_14m = int(ev_bucket.get("kills_by_team", {}).get(tid, 0))
            deaths_14m = int(ev_bucket.get("deaths_by_team", {}).get(tid, 0))
            early_drakes = int(ev_bucket.get("drakes_14m_by_team", {}).get(tid, 0))
            early_by_side[side] = {
                "kills_14m": kills_14m,
                "deaths_14m": deaths_14m,
                "first_blood": bool(t.get("firstKill", False)),
                "first_tower": bool(obj_sum["first_tower"]),
                "voidgrubs": obj_sum["voidgrubs"],
                "voidgrub_first": obj_sum["voidgrub_first"],
                "early_drakes_14m": early_drakes,
                "total_drakes": obj_sum["total_drakes"],
                "herald": obj_sum["herald"],
                "barons": obj_sum["barons"],
                "towers": int(t.get("structuresDestroyed") or 0),
                "plates_top": obj_sum["plates_top"],
                "plates_mid": obj_sum["plates_mid"],
                "plates_bot": obj_sum["plates_bot"],
                "plates": obj_sum["plates_top"] + obj_sum["plates_mid"] + obj_sum["plates_bot"],
            }

        early_kills_list = []
        for k in ev_bucket.get("kills_14m", []):
            kside = side_by_team_id.get(k["killer_team_id"], k.get("killer_side", ""))
            early_kills_list.append(
                {
                    "sec": k["sec"],
                    "killer_team_id": k["killer_team_id"],
                    "victim_team_id": k["victim_team_id"],
                    "killer_side": kside,
                    "x": k["x"],
                    "y": k["y"],
                    "gx": k["gx"],
                    "gy": k["gy"],
                    "zone": k["zone"],
                }
            )

        games_out.append(
            {
                "game_id": gid,
                "game_number": g_num,
                "finished": g_finished,
                "patch": patch,
                "duration_sec": duration_sec,
                "blue_team_id": str(teams_by_side["blue"].get("id") or ""),
                "blue_team_name": str(teams_by_side["blue"].get("name") or "").strip(),
                "red_team_id": str(teams_by_side["red"].get("id") or ""),
                "red_team_name": str(teams_by_side["red"].get("name") or "").strip(),
                "winner_team_id": winner_team_id,
                "winner_side": winner_side,
                "blue_bans": blue_bans,
                "red_bans": red_bans,
                "blue_picks": [p["champion"] for p in rosters["blue"] if p["champion"]] or blue_picks_draft,
                "red_picks": [p["champion"] for p in rosters["red"] if p["champion"]] or red_picks_draft,
                "draft_actions": draft_actions,
                "rosters": rosters,
                "early_14m": early_by_side,
                "early_kills_14m": early_kills_list,
            }
        )

    return {
        "series_id": series_id,
        "format": fmt,
        "valid": valid,
        "finished": finished,
        "teams": series_teams,
        "is_fearless": (len(games_out) >= 2 and not fearless_repeat),
        "unique_champions_picked": len(seen_series_champs),
        "games": games_out,
    }


def _parse_series_stream(
    source: Union[pathlib.Path, str, bytes], filename: str = ""
) -> Dict[str, Any]:
    """Fast streaming parse of a single GRID LoL `.jsonl.zst`, `.jsonl`, or `.json` file."""
    kind, line_iter = _iter_source_lines(source, filename)

    if kind == "json":
        raw_blob = next(iter(line_iter))
        parsed = json.loads(raw_blob)
        # Support either a raw GRID seriesState object, an envelope, or a list of envelopes
        if isinstance(parsed, dict) and "games" in parsed and "teams" in parsed:
            rec = _extract_session_record(parsed, {}, set())
            rec["sessions_found"] = 1
            return rec
        if isinstance(parsed, dict) and "events" in parsed:
            parsed = [parsed]
        if isinstance(parsed, list):
            # Re-serialize envelopes through the same session collector
            line_iter = [json.dumps(item).encode("utf-8") for item in parsed]
        else:
            raise ValueError("Unsupported JSON payload: expected GRID seriesState or event envelope(s).")

    sessions: List[Tuple[Optional[bytes], Dict[str, Dict[str, Any]], set]] = []
    cur_last_full: Optional[bytes] = None
    cur_early: Dict[str, Dict[str, Any]] = {}
    cur_rolled_back: set = set()

    def _get_bucket(gid: str) -> Dict[str, Any]:
        b = cur_early.get(gid)
        if b is None:
            b = {
                "kills_by_team": defaultdict(int),
                "deaths_by_team": defaultdict(int),
                "drakes_14m_by_team": defaultdict(int),
                "kills_14m": [],
            }
            cur_early[gid] = b
        return b

    try:
        for raw in line_iter:
            if not raw or not raw.strip():
                continue

            if b'"grid-started-feed"' in raw:
                if cur_last_full is not None:
                    sessions.append((cur_last_full, cur_early, cur_rolled_back))
                cur_last_full = None
                cur_early = {}
                cur_rolled_back = set()

            if (
                (b'"includesFullState":true' in raw or b'"includesFullState": true' in raw)
                and (b'"seriesState":{' in raw or b'"seriesState": {' in raw)
            ):
                cur_last_full = raw

            # Only JSON-parse lightweight early-game kill, drake, or rollback envelopes
            needs_event_parse = (
                b'"type":"player-killed-player"' in raw
                or b'"type": "player-killed-player"' in raw
                or b'"type":"series-!started-game"' in raw
                or b'"type": "series-!started-game"' in raw
                or b'"type":"player-completed-slay' in raw
                or b'"type": "player-completed-slay' in raw
            )
            if not needs_event_parse:
                continue

            env = json.loads(raw)
            events = env.get("events") or []
            # Track per-envelope drake deduplication (2026 emits elemental + generic `slayDragon` together)
            env_has_specific_drake = any(
                e.get("type", "").replace("player-completed-", "") in SPECIFIC_DRAKE_TYPES
                for e in events
            )

            for ev in events:
                etype = ev.get("type", "")
                if etype == "series-!started-game":
                    tid = str((ev.get("target") or {}).get("id") or "")
                    if tid:
                        cur_rolled_back.add(tid)
                    continue

                if etype == "player-killed-player":
                    gs = (ev.get("seriesState") or {}).get("games") or []
                    if not gs:
                        continue
                    g0 = gs[0]
                    sec = (g0.get("clock") or {}).get("currentSeconds")
                    if sec is None or sec > EARLY_CUTOFF_SEC:
                        continue
                    gid = str(g0.get("id") or f"seq:{g0.get('sequenceNumber', 1)}")
                    actor_st = (ev.get("actor") or {}).get("state") or {}
                    target_st = (ev.get("target") or {}).get("state") or {}
                    ktid = str(actor_st.get("teamId") or "")
                    vtid = str(target_st.get("teamId") or "")
                    kside = str(actor_st.get("side") or "").lower()
                    pos = (target_st.get("game") or {}).get("position") or (
                        actor_st.get("game") or {}
                    ).get("position")
                    bucket = _get_bucket(gid)
                    if ktid:
                        bucket["kills_by_team"][ktid] += 1
                    if vtid:
                        bucket["deaths_by_team"][vtid] += 1
                    if pos and "x" in pos and "y" in pos:
                        px = float(pos["x"])
                        py = float(pos["y"])
                        gx, gy = coord_to_grid(px, py)
                        bucket["kills_14m"].append(
                            {
                                "sec": int(sec),
                                "killer_team_id": ktid,
                                "victim_team_id": vtid,
                                "killer_side": kside,
                                "x": round(px, 1),
                                "y": round(py, 1),
                                "gx": gx,
                                "gy": gy,
                                "zone": classify_rift_zone(px, py),
                            }
                        )
                    continue

                if etype.startswith("player-completed-"):
                    suffix = etype[len("player-completed-") :]
                    is_drake = suffix in SPECIFIC_DRAKE_TYPES or (
                        suffix == "slayDragon" and not env_has_specific_drake
                    )
                    if is_drake:
                        gs = (ev.get("seriesState") or {}).get("games") or []
                        if not gs:
                            continue
                        g0 = gs[0]
                        sec = (g0.get("clock") or {}).get("currentSeconds")
                        if sec is None or sec > EARLY_CUTOFF_SEC:
                            continue
                        gid = str(g0.get("id") or f"seq:{g0.get('sequenceNumber', 1)}")
                        actor_st = (ev.get("actor") or {}).get("state") or {}
                        ktid = str(actor_st.get("teamId") or "")
                        if ktid:
                            _get_bucket(gid)["drakes_14m_by_team"][ktid] += 1
    finally:
        if hasattr(line_iter, "close"):
            try:
                line_iter.close()  # type: ignore[attr-defined]
            except Exception:
                pass

    if cur_last_full is not None:
        sessions.append((cur_last_full, cur_early, cur_rolled_back))

    if not sessions:
        raise ValueError("No valid GRID full seriesState snapshot found in file.")

    # Convert each session and select the best valid session (handles 2-session file 2885343)
    parsed_sessions: List[Dict[str, Any]] = []
    for raw_full, early_map, rolled_back in sessions:
        if raw_full is None:
            continue
        env = json.loads(raw_full)
        final_state = None
        for ev in env.get("events", []):
            if ev.get("includesFullState") and ev.get("seriesState"):
                final_state = ev["seriesState"]
        if final_state:
            parsed_sessions.append(
                _extract_session_record(final_state, early_map, rolled_back)
            )

    if not parsed_sessions:
        raise ValueError("Failed to decode final seriesState from GRID file.")

    # Prefer valid session with most finished games
    parsed_sessions.sort(
        key=lambda s: (
            1 if s["valid"] else 0,
            sum(1 for g in s["games"] if g["finished"]),
            len(s["games"]),
        ),
        reverse=True,
    )
    best = parsed_sessions[0]
    best["sessions_found"] = len(parsed_sessions)
    return best


def _strip_internal_player_fields(parsed_series: Dict[str, Any]) -> Dict[str, Any]:
    """Return a clean public-API series breakdown without bulky raw item/objective lists."""
    out = dict(parsed_series)
    clean_games = []
    for g in parsed_series.get("games", []):
        cg = dict(g)
        cg["rosters"] = {
            side: [
                {
                    "role": p["role"],
                    "player_id": p["player_id"],
                    "player_name": p["player_name"],
                    "champion": p["champion"],
                    "champion_id": p["champion_id"],
                    "kills": p["kills"],
                    "deaths": p["deaths"],
                    "assists": p["assists"],
                    "net_worth": p["net_worth"],
                    "vision_score": p["vision_score"],
                }
                for p in g["rosters"][side]
            ]
            for side in ("blue", "red")
        }
        clean_games.append(cg)
    out["games"] = clean_games
    return out


def parse_series_file(
    source: Union[pathlib.Path, str, bytes], filename: str = ""
) -> Dict[str, Any]:
    """Parse a single GRID LoL `.jsonl.zst`, `.jsonl`, or `.json` file for UI upload or CLI."""
    raw_rec = _parse_series_stream(source, filename=filename)
    return _strip_internal_player_fields(raw_rec)


def _worker_parse_file(args: Tuple[str, Dict[str, str]]) -> Tuple[Dict[str, str], Optional[Dict[str, Any]], Optional[str]]:
    """Top-level picklable worker for `ProcessPoolExecutor`."""
    file_path, meta_row = args
    try:
        rec = _parse_series_stream(pathlib.Path(file_path))
        return meta_row, rec, None
    except Exception as exc:
        return meta_row, None, f"{type(exc).__name__}: {exc}"


def _build_bundle_from_parsed_series(
    parsed_items: List[Tuple[Dict[str, str], Dict[str, Any]]],
    meta_teams: Dict[str, Dict[str, str]],
    meta_chars: Dict[str, str],
    total_series_files: int,
    invalid_series_count: int,
    ingest_seconds: float,
) -> Dict[str, Any]:
    """Aggregate all parsed GRID series into the canonical `scouting_bundle.json` schema."""

    # --- PASS 2: Corpus-wide player role consensus refinement ---
    player_role_votes: Dict[str, Counter] = defaultdict(Counter)
    for _, rec in parsed_items:
        if not rec.get("valid"):
            continue
        for g in rec.get("games", []):
            if not g.get("finished"):
                continue
            for side in ("blue", "red"):
                for p in g["rosters"][side]:
                    if p.get("player_id") and p.get("role"):
                        player_role_votes[p["player_id"]][p["role"]] += 1

    player_primary_role: Dict[str, str] = {
        pid: votes.most_common(1)[0][0]
        for pid, votes in player_role_votes.items()
        if votes
    }

    role_order = {r: idx for idx, r in enumerate(ROLES)}
    for _, rec in parsed_items:
        for g in rec.get("games", []):
            for side in ("blue", "red"):
                pls = g["rosters"][side]
                refined = infer_team_roles(pls, player_primary_role)
                for p, role in zip(pls, refined):
                    p["role"] = role
                pls.sort(key=lambda x: role_order.get(x["role"], 99))

    # --- AGGREGATION ACCUMULATORS ---
    valid_series_count = 0
    total_valid_games = 0
    multi_game_series = 0
    fearless_series = 0
    g3_plus_series = 0
    g4_plus_series = 0
    g5_series = 0

    all_events = set()
    all_patches = set()
    all_dates: List[str] = []
    all_players_seen = set()

    global_blue_wins = 0
    global_duration_sum = 0
    global_voidgrubs_sum = 0
    global_early_drakes_sum = 0
    global_kills_14m_sum = 0
    g12_unique_per_series: List[int] = []
    g35_unique_per_series: List[int] = []

    # Champion accumulators
    champ_stats: Dict[str, Dict[str, Any]] = {}

    def _get_champ(cname: str, cid: str = "") -> Dict[str, Any]:
        c = champ_stats.get(cname)
        if c is None:
            meta = CHAMPION_META.get(cname, ("MID", (), "MIXED", ()))
            c = {
                "id": cid or meta_chars.get(cname, ""),
                "name": cname,
                "code": make_champ_code(cname),
                "role_counts": {r: 0 for r in ROLES},
                "games_picked": 0,
                "games_won": 0,
                "games_banned": 0,
                "phase1_pick_count": 0,
                "phase2_pick_count": 0,
                "phase1_ban_count": 0,
                "phase2_ban_count": 0,
                "blue_picks": 0,
                "blue_wins": 0,
                "red_picks": 0,
                "red_wins": 0,
                "g12_picks": 0,
                "g35_picks": 0,
                "damage_type": meta[2],
                "tags": list(meta[3]),
            }
            champ_stats[cname] = c
        elif cid and not c["id"]:
            c["id"] = cid
        return c

    # Seed all known characters from meta/characters.csv
    for cname, cid in meta_chars.items():
        _get_champ(cname, cid)

    synergy_acc: Dict[str, List[int]] = defaultdict(lambda: [0, 0])  # [games, wins]
    counter_acc: Dict[str, List[int]] = defaultdict(lambda: [0, 0])  # [games, a_wins]

    # Team accumulators
    team_acc: Dict[str, Dict[str, Any]] = {}

    def _get_team(tid: str, fallback_name: str = "") -> Dict[str, Any]:
        t = team_acc.get(tid)
        if t is None:
            mt = meta_teams.get(tid, {})
            canonical_name = (mt.get("name") or fallback_name or f"Team {tid}").strip()
            t = {
                "id": tid,
                "name": canonical_name,
                "short_code": make_team_code(canonical_name),
                "events": set(),
                "series_played": 0,
                "series_won": 0,
                "games_played": 0,
                "games_won": 0,
                "blue_games": 0,
                "blue_wins": 0,
                "red_games": 0,
                "red_wins": 0,
                "duration_sum": 0,
                "first_bloods": 0,
                "first_towers": 0,
                "voidgrubs": 0,
                "voidgrub_firsts": 0,
                "early_drakes_14m": 0,
                "total_drakes": 0,
                "heralds": 0,
                "barons": 0,
                "towers": 0,
                "plates_top": 0,
                "plates_mid": 0,
                "plates_bot": 0,
                "kills_14m": 0,
                "deaths_14m": 0,
                "grid_kills": defaultdict(lambda: [0, 0]),  # (gx, gy) -> [kills, deaths]
                "zone_pressure": {
                    z: [0, 0]
                    for z in (
                        "TOP_LANE",
                        "MID_LANE",
                        "BOT_LANE",
                        "TOP_RIVER_GRUBS",
                        "BOT_RIVER_DRAKE",
                        "BLUE_JUNGLE",
                        "RED_JUNGLE",
                    )
                },
                # Draft tendencies
                "picks": defaultdict(lambda: [0, 0, 0, 0, 0, 0]),  # [g, w, p1, p2, blue, red]
                "bans_by": defaultdict(lambda: [0, 0, 0]),  # [total, p1, p2]
                "bans_against": defaultdict(lambda: [0, 0, 0]),  # [total, p1, p2]
                "first_pick_b1": defaultdict(lambda: [0, 0]),  # [count, wins]
                "g12_games": 0,
                "g12_wins": 0,
                "g12_picks": defaultdict(lambda: [0, 0]),  # [g, w]
                "g35_games": 0,
                "g35_wins": 0,
                "g35_picks": defaultdict(lambda: [0, 0]),  # [g, w]
                # Player pools on this team: (role, pid) -> {name, games, wins, last_date, champs: {c: [g, w, g12, g35]}}
                "players_by_role": defaultdict(dict),
                "h2h": defaultdict(lambda: {"opponent_name": "", "series_played": 0, "series_won": 0, "games_played": 0, "games_won": 0}),
                "series_records": [],
            }
            team_acc[tid] = t
        return t

    # Sort parsed series chronologically so recent_series & current_roster reflect latest splits
    parsed_items.sort(key=lambda pair: pair[0].get("scheduled_start", ""))

    for meta_row, rec in parsed_items:
        if not rec.get("valid"):
            continue
        finished_games = [g for g in rec.get("games", []) if g.get("finished") and g.get("winner_team_id")]
        if not finished_games:
            continue

        valid_series_count += 1
        event_name = meta_row.get("event", "")
        sched_date = (meta_row.get("scheduled_start") or "")[:10]
        if event_name:
            all_events.add(event_name)
        if sched_date:
            all_dates.append(sched_date)

        ng = len(finished_games)
        if ng >= 2:
            multi_game_series += 1
            if rec.get("is_fearless"):
                fearless_series += 1
        if ng >= 3:
            g3_plus_series += 1
        if ng >= 4:
            g4_plus_series += 1
        if ng >= 5:
            g5_series += 1

        # Series-level win tracking from finished games
        s_scores: Counter = Counter()
        s_team_ids = set()
        for g in finished_games:
            s_team_ids.add(g["blue_team_id"])
            s_team_ids.add(g["red_team_id"])
            if g["winner_team_id"]:
                s_scores[g["winner_team_id"]] += 1

        s_team_list = list(s_team_ids)
        if len(s_team_list) == 2:
            t_a, t_b = s_team_list[0], s_team_list[1]
            ta = _get_team(t_a)
            tb = _get_team(t_b)
            ta["series_played"] += 1
            tb["series_played"] += 1
            if event_name:
                ta["events"].add(event_name)
                tb["events"].add(event_name)
            a_won_series = s_scores[t_a] > s_scores[t_b]
            b_won_series = s_scores[t_b] > s_scores[t_a]
            if a_won_series:
                ta["series_won"] += 1
            elif b_won_series:
                tb["series_won"] += 1

            # Head-to-head
            ha = ta["h2h"][t_b]
            ha["opponent_name"] = tb["name"]
            ha["series_played"] += 1
            ha["series_won"] += 1 if a_won_series else 0
            ha["games_played"] += ng
            ha["games_won"] += s_scores[t_a]

            hb = tb["h2h"][t_a]
            hb["opponent_name"] = ta["name"]
            hb["series_played"] += 1
            hb["series_won"] += 1 if b_won_series else 0
            hb["games_played"] += ng
            hb["games_won"] += s_scores[t_b]

            # Compact game history for recent_series & Fearless replay scenarios
            compact_games = [
                {
                    "game_number": g["game_number"],
                    "patch": g["patch"],
                    "blue_team_id": g["blue_team_id"],
                    "red_team_id": g["red_team_id"],
                    "winner_team_id": g["winner_team_id"],
                    "blue_picks": g["blue_picks"],
                    "red_picks": g["red_picks"],
                    "blue_bans": g["blue_bans"],
                    "red_bans": g["red_bans"],
                }
                for g in finished_games
            ]
            for own_t, opp_t in ((ta, tb), (tb, ta)):
                own_t["series_records"].append(
                    {
                        "series_id": rec["series_id"],
                        "date": sched_date,
                        "event": event_name,
                        "format": rec["format"],
                        "opponent_id": opp_t["id"],
                        "opponent_name": opp_t["name"],
                        "team_score": s_scores[own_t["id"]],
                        "opponent_score": s_scores[opp_t["id"]],
                        "games": compact_games,
                    }
                )

        # Series Fearless diversity tracking
        g12_set = set()
        g35_set = set()

        for g in finished_games:
            total_valid_games += 1
            gnum = g["game_number"]
            is_g35 = gnum >= 3
            if g["patch"]:
                all_patches.add(g["patch"])
            if g["winner_side"] == "blue":
                global_blue_wins += 1
            global_duration_sum += g["duration_sec"]

            btid = g["blue_team_id"]
            rtid = g["red_team_id"]
            bt = _get_team(btid, g["blue_team_name"])
            rt = _get_team(rtid, g["red_team_name"])
            team_by_side = {"blue": bt, "red": rt}
            opp_by_side = {"blue": rt, "red": bt}

            # Draft actions phase breakdown (steps 1..6 = Phase 1 Ban, 7..12 = Phase 1 Pick, 13..16 = Phase 2 Ban, 17..20 = Phase 2 Pick)
            pick_phase_map: Dict[Tuple[str, str], int] = {}
            for da in g.get("draft_actions", []):
                step = da["step"]
                dtype = da["type"]
                dside = da["side"]
                cname = da["champion"]
                if dside not in ("blue", "red") or not cname:
                    continue
                cs = _get_champ(cname, da.get("champion_id", ""))
                own = team_by_side[dside]
                opp = opp_by_side[dside]

                if dtype == "ban":
                    cs["games_banned"] += 1
                    is_p1 = step <= 6
                    if is_p1:
                        cs["phase1_ban_count"] += 1
                    else:
                        cs["phase2_ban_count"] += 1
                    own["bans_by"][cname][0] += 1
                    own["bans_by"][cname][1 if is_p1 else 2] += 1
                    opp["bans_against"][cname][0] += 1
                    opp["bans_against"][cname][1 if is_p1 else 2] += 1
                elif dtype == "pick":
                    is_p1 = step <= 12
                    pick_phase_map[(dside, cname)] = 1 if is_p1 else 2
                    if is_p1:
                        cs["phase1_pick_count"] += 1
                    else:
                        cs["phase2_pick_count"] += 1
                    if step == 7 and dside == "blue":
                        won_b1 = g["winner_side"] == "blue"
                        own["first_pick_b1"][cname][0] += 1
                        if won_b1:
                            own["first_pick_b1"][cname][1] += 1

            # Per-side game stats, rosters, champion stats, synergy & counters
            role_champs_by_side: Dict[str, Dict[str, str]] = {"blue": {}, "red": {}}
            for side in ("blue", "red"):
                tm = team_by_side[side]
                won = g["winner_side"] == side
                tm["games_played"] += 1
                if won:
                    tm["games_won"] += 1
                if side == "blue":
                    tm["blue_games"] += 1
                    if won:
                        tm["blue_wins"] += 1
                else:
                    tm["red_games"] += 1
                    if won:
                        tm["red_wins"] += 1
                tm["duration_sum"] += g["duration_sec"]

                e14 = g["early_14m"][side]
                tm["first_bloods"] += 1 if e14["first_blood"] else 0
                tm["first_towers"] += 1 if e14["first_tower"] else 0
                tm["voidgrubs"] += e14["voidgrubs"]
                tm["voidgrub_firsts"] += 1 if e14["voidgrub_first"] else 0
                tm["early_drakes_14m"] += e14["early_drakes_14m"]
                tm["total_drakes"] += e14["total_drakes"]
                tm["heralds"] += e14["herald"]
                tm["barons"] += e14["barons"]
                tm["towers"] += e14["towers"]
                tm["plates_top"] += e14["plates_top"]
                tm["plates_mid"] += e14["plates_mid"]
                tm["plates_bot"] += e14["plates_bot"]
                tm["kills_14m"] += e14["kills_14m"]
                tm["deaths_14m"] += e14["deaths_14m"]

                global_voidgrubs_sum += e14["voidgrubs"]
                global_early_drakes_sum += e14["early_drakes_14m"]
                global_kills_14m_sum += e14["kills_14m"]

                if is_g35:
                    tm["g35_games"] += 1
                    if won:
                        tm["g35_wins"] += 1
                else:
                    tm["g12_games"] += 1
                    if won:
                        tm["g12_wins"] += 1

                side_champs: List[str] = []
                for p in g["rosters"][side]:
                    cname = p["champion"]
                    role = p["role"]
                    pid = p["player_id"]
                    pname = p["player_name"]
                    if pid:
                        all_players_seen.add(pid)
                    if not cname:
                        continue
                    side_champs.append(cname)
                    role_champs_by_side[side][role] = cname
                    if is_g35:
                        g35_set.add(cname)
                    else:
                        g12_set.add(cname)

                    cs = _get_champ(cname, p.get("champion_id", ""))
                    cs["games_picked"] += 1
                    if won:
                        cs["games_won"] += 1
                    if role in cs["role_counts"]:
                        cs["role_counts"][role] += 1
                    if side == "blue":
                        cs["blue_picks"] += 1
                        if won:
                            cs["blue_wins"] += 1
                    else:
                        cs["red_picks"] += 1
                        if won:
                            cs["red_wins"] += 1
                    if is_g35:
                        cs["g35_picks"] += 1
                    else:
                        cs["g12_picks"] += 1

                    # Team pick tendencies
                    phase = pick_phase_map.get((side, cname), 1)
                    tp = tm["picks"][cname]
                    tp[0] += 1
                    if won:
                        tp[1] += 1
                    tp[2 if phase == 1 else 3] += 1
                    tp[4 if side == "blue" else 5] += 1

                    f_bucket = tm["g35_picks"] if is_g35 else tm["g12_picks"]
                    f_bucket[cname][0] += 1
                    if won:
                        f_bucket[cname][1] += 1

                    # Team player comfort pool
                    if pid and role in ROLES:
                        p_rec = tm["players_by_role"][role].get(pid)
                        if p_rec is None:
                            p_rec = {
                                "player_id": pid,
                                "name": pname,
                                "games": 0,
                                "wins": 0,
                                "last_date": sched_date,
                                "recent_games": 0,
                                "champs": defaultdict(lambda: [0, 0, 0, 0]),  # [g, w, g12, g35]
                            }
                            tm["players_by_role"][role][pid] = p_rec
                        p_rec["name"] = pname or p_rec["name"]
                        p_rec["games"] += 1
                        if won:
                            p_rec["wins"] += 1
                        if sched_date >= p_rec["last_date"]:
                            p_rec["last_date"] = sched_date
                        cp = p_rec["champs"][cname]
                        cp[0] += 1
                        if won:
                            cp[1] += 1
                        cp[3 if is_g35 else 2] += 1

                # Pairwise synergy (same team)
                uniq_side = sorted(set(side_champs))
                for i in range(len(uniq_side)):
                    for j in range(i + 1, len(uniq_side)):
                        pair_key = f"{uniq_side[i]}|{uniq_side[j]}"
                        synergy_acc[pair_key][0] += 1
                        if won:
                            synergy_acc[pair_key][1] += 1

            # Same-role counter matchups (Blue vs Red)
            blue_won = g["winner_side"] == "blue"
            for role in ROLES:
                bc = role_champs_by_side["blue"].get(role)
                rc = role_champs_by_side["red"].get(role)
                if bc and rc and bc != rc:
                    if bc < rc:
                        ckey = f"{bc}|{rc}"
                        counter_acc[ckey][0] += 1
                        if blue_won:
                            counter_acc[ckey][1] += 1
                    else:
                        ckey = f"{rc}|{bc}"
                        counter_acc[ckey][0] += 1
                        if not blue_won:
                            counter_acc[ckey][1] += 1

            # Early-14m kill heatmaps & zone pressure
            for k in g.get("early_kills_14m", []):
                gx, gy, zone = k["gx"], k["gy"], k["zone"]
                ktid = k["killer_team_id"]
                vtid = k["victim_team_id"]
                if ktid in team_acc:
                    team_acc[ktid]["grid_kills"][(gx, gy)][0] += 1
                    if zone in team_acc[ktid]["zone_pressure"]:
                        team_acc[ktid]["zone_pressure"][zone][0] += 1
                if vtid in team_acc:
                    team_acc[vtid]["grid_kills"][(gx, gy)][1] += 1
                    if zone in team_acc[vtid]["zone_pressure"]:
                        team_acc[vtid]["zone_pressure"][zone][1] += 1

        if ng >= 2 and g12_set:
            g12_unique_per_series.append(len(g12_set))
        if ng >= 3 and g35_set:
            g35_unique_per_series.append(len(g35_set))

    # --- FINALIZE CHAMPIONS ---
    champions_out: Dict[str, Any] = {}
    denom_games = max(1, total_valid_games)
    for cname in sorted(champ_stats.keys()):
        c = champ_stats[cname]
        picked = c["games_picked"]
        banned = c["games_banned"]
        rc = c["role_counts"]
        meta = CHAMPION_META.get(cname, ("MID", (), "MIXED", ()))
        if picked > 0:
            ranked_roles = sorted(ROLES, key=lambda r: rc[r], reverse=True)
            primary_role = ranked_roles[0]
            active_roles = [
                r
                for r in ranked_roles
                if rc[r] > 0 and (rc[r] / picked >= 0.12 or rc[r] >= 4)
            ] or [primary_role]
            is_flex = len(active_roles) >= 2 and (rc[active_roles[1]] / picked >= 0.15)
        else:
            primary_role = meta[0]
            active_roles = [meta[0], *meta[1]]
            is_flex = len(meta[1]) > 0

        tags = list(c["tags"])
        if is_flex and "FLEX" not in tags:
            tags.append("FLEX")

        champions_out[cname] = {
            "id": c["id"],
            "name": cname,
            "code": c["code"],
            "primary_role": primary_role,
            "roles": active_roles,
            "role_counts": rc,
            "is_flex": is_flex,
            "games_picked": picked,
            "games_won": c["games_won"],
            "win_rate": round(c["games_won"] / picked, 4) if picked else 0.5,
            "games_banned": banned,
            "ban_rate": round(banned / denom_games, 4),
            "presence_rate": round(min(1.0, (picked + banned) / denom_games), 4),
            "phase1_pick_count": c["phase1_pick_count"],
            "phase2_pick_count": c["phase2_pick_count"],
            "phase1_ban_count": c["phase1_ban_count"],
            "phase2_ban_count": c["phase2_ban_count"],
            "blue_picks": c["blue_picks"],
            "blue_wins": c["blue_wins"],
            "red_picks": c["red_picks"],
            "red_wins": c["red_wins"],
            "g12_picks": c["g12_picks"],
            "g35_picks": c["g35_picks"],
            "damage_type": c["damage_type"],
            "tags": tags,
        }

    # --- FINALIZE CHAMPION PAIRS (games >= 4 to stay compact & statistically grounded) ---
    synergy_out = {
        k: {"games": v[0], "wins": v[1]}
        for k, v in synergy_acc.items()
        if v[0] >= 4
    }
    counters_out = {
        k: {"games": v[0], "a_wins": v[1]}
        for k, v in counter_acc.items()
        if v[0] >= 4
    }

    # --- FINALIZE TEAMS ---
    teams_out: Dict[str, Any] = {}
    for tid, t in sorted(
        team_acc.items(),
        key=lambda kv: (-kv[1]["series_played"], kv[1]["name"]),
    ):
        gp = t["games_played"]
        if gp == 0:
            continue
        inv_gp = 1.0 / gp

        # Build 8x8 kill heatmap cells (only non-zero cells for compact JSON)
        heatmap_cells = []
        for (gx, gy), (k_cnt, d_cnt) in sorted(t["grid_kills"].items()):
            cx = (gx + 0.5) / 8.0 * MAP_MAX_COORD
            cy = (gy + 0.5) / 8.0 * MAP_MAX_COORD
            heatmap_cells.append(
                {
                    "gx": gx,
                    "gy": gy,
                    "kills": k_cnt,
                    "deaths": d_cnt,
                    "zone": classify_rift_zone(cx, cy),
                }
            )

        zone_pressure_out = {
            z: {"kills": vals[0], "deaths": vals[1]}
            for z, vals in t["zone_pressure"].items()
        }

        top_picks = [
            {
                "champion": ch,
                "games": v[0],
                "wins": v[1],
                "win_rate": round(v[1] / v[0], 4),
                "phase1": v[2],
                "phase2": v[3],
                "blue": v[4],
                "red": v[5],
            }
            for ch, v in sorted(t["picks"].items(), key=lambda x: (-x[1][0], -x[1][1], x[0]))[:20]
        ]

        top_bans_by = [
            {
                "champion": ch,
                "count": v[0],
                "phase1": v[1],
                "phase2": v[2],
                "rate": round(v[0] * inv_gp, 4),
            }
            for ch, v in sorted(t["bans_by"].items(), key=lambda x: (-x[1][0], x[0]))[:15]
        ]

        top_bans_against = [
            {
                "champion": ch,
                "count": v[0],
                "phase1": v[1],
                "phase2": v[2],
                "rate": round(v[0] * inv_gp, 4),
            }
            for ch, v in sorted(t["bans_against"].items(), key=lambda x: (-x[1][0], x[0]))[:15]
        ]

        first_pick_b1 = [
            {"champion": ch, "count": v[0], "wins": v[1]}
            for ch, v in sorted(t["first_pick_b1"].items(), key=lambda x: (-x[1][0], -x[1][1], x[0]))[:10]
        ]

        # Fearless G1-2 vs G3-5 shift
        g12_g = max(1, t["g12_games"])
        g35_g = t["g35_games"]
        g12_top = [
            {
                "champion": ch,
                "games": v[0],
                "wins": v[1],
                "rate": round(v[0] / g12_g, 4),
            }
            for ch, v in sorted(t["g12_picks"].items(), key=lambda x: (-x[1][0], x[0]))[:12]
        ]
        g35_top = [
            {
                "champion": ch,
                "games": v[0],
                "wins": v[1],
                "rate": round(v[0] / max(1, g35_g), 4),
            }
            for ch, v in sorted(t["g35_picks"].items(), key=lambda x: (-x[1][0], x[0]))[:12]
        ]
        emerging = []
        if g35_g > 0:
            for ch, v35 in t["g35_picks"].items():
                r35 = v35[0] / g35_g
                r12 = t["g12_picks"][ch][0] / g12_g if ch in t["g12_picks"] else 0.0
                delta = r35 - r12
                if delta > 0.02 and v35[0] >= 2:
                    emerging.append(
                        {
                            "champion": ch,
                            "g12_rate": round(r12, 4),
                            "g35_rate": round(r35, 4),
                            "delta": round(delta, 4),
                            "g35_games": v35[0],
                            "g35_wins": v35[1],
                        }
                    )
            emerging.sort(key=lambda x: (-x["delta"], -x["g35_games"]))

        # Active 5-player roster: pick primary starter in latest split (ignoring test/emergency subs)
        current_roster: Dict[str, Any] = {}
        for role in ROLES:
            candidates = list(t["players_by_role"][role].values())
            if not candidates:
                continue
            max_date = max(c["last_date"] for c in candidates)
            max_year = max_date[:4]
            candidates.sort(
                key=lambda c: (
                    0 if "test" in c["name"].lower() else 1,
                    1 if c["last_date"][:4] == max_year and c["games"] >= 6 else 0,
                    1 if c["last_date"][:7] == max_date[:7] and c["games"] >= 6 else 0,
                    c["games"],
                    c["last_date"],
                ),
                reverse=True,
            )
            starter = candidates[0]
            pool = [
                {
                    "champion": ch,
                    "games": cv[0],
                    "wins": cv[1],
                    "win_rate": round(cv[1] / cv[0], 4),
                    "g12": cv[2],
                    "g35": cv[3],
                }
                for ch, cv in sorted(
                    starter["champs"].items(), key=lambda x: (-x[1][0], -x[1][1], x[0])
                )[:18]
            ]
            current_roster[role] = {
                "player_id": starter["player_id"],
                "name": starter["name"],
                "games": starter["games"],
                "win_rate": round(starter["wins"] / max(1, starter["games"]), 4),
                "unique_champs": len(starter["champs"]),
                "pool": pool,
            }

        recent_series = list(reversed(t["series_records"][-10:]))

        teams_out[tid] = {
            "id": tid,
            "name": t["name"],
            "short_code": t["short_code"],
            "region": infer_region(t["events"]),
            "events": sorted(t["events"]),
            "series_played": t["series_played"],
            "series_won": t["series_won"],
            "games_played": gp,
            "games_won": t["games_won"],
            "win_rate": round(t["games_won"] * inv_gp, 4),
            "blue_games": t["blue_games"],
            "blue_wins": t["blue_wins"],
            "red_games": t["red_games"],
            "red_wins": t["red_wins"],
            "avg_game_duration_sec": round(t["duration_sum"] * inv_gp),
            "early_14m": {
                "first_blood_rate": round(t["first_bloods"] * inv_gp, 4),
                "first_tower_rate": round(t["first_towers"] * inv_gp, 4),
                "avg_voidgrubs": round(t["voidgrubs"] * inv_gp, 2),
                "voidgrub_first_rate": round(t["voidgrub_firsts"] * inv_gp, 4),
                "avg_early_drakes_14m": round(t["early_drakes_14m"] * inv_gp, 2),
                "avg_total_drakes": round(t["total_drakes"] * inv_gp, 2),
                "herald_rate": round(t["heralds"] * inv_gp, 4),
                "avg_barons": round(t["barons"] * inv_gp, 2),
                "avg_towers": round(t["towers"] * inv_gp, 2),
                "avg_plates_top": round(t["plates_top"] * inv_gp, 2),
                "avg_plates_mid": round(t["plates_mid"] * inv_gp, 2),
                "avg_plates_bot": round(t["plates_bot"] * inv_gp, 2),
                "avg_kills_14m": round(t["kills_14m"] * inv_gp, 2),
                "avg_deaths_14m": round(t["deaths_14m"] * inv_gp, 2),
                "kill_heatmap_14m": heatmap_cells,
                "zone_pressure_14m": zone_pressure_out,
            },
            "draft_tendencies": {
                "top_picks": top_picks,
                "top_bans_by_team": top_bans_by,
                "top_bans_against_team": top_bans_against,
                "first_pick_b1": first_pick_b1,
                "fearless_shift": {
                    "g12_games": t["g12_games"],
                    "g12_win_rate": round(t["g12_wins"] / max(1, t["g12_games"]), 4),
                    "g12_unique_champs": len(t["g12_picks"]),
                    "g12_top_picks": g12_top,
                    "g35_games": g35_g,
                    "g35_win_rate": round(t["g35_wins"] / max(1, g35_g), 4) if g35_g else 0.0,
                    "g35_unique_champs": len(t["g35_picks"]),
                    "g35_top_picks": g35_top,
                    "g35_emerging_picks": emerging[:10],
                },
            },
            "current_roster": current_roster,
            "head_to_head": dict(t["h2h"]),
            "recent_series": recent_series,
        }

    # --- FEATURED FEARLESS G3/G4 SCENARIOS (real BO5/BO3 matchups from parsed corpus!) ---
    featured_scenarios: List[Dict[str, Any]] = []
    c9_id = next(
        (tid for tid, t in teams_out.items() if "cloud9" in t["name"].lower()), ""
    )

    def _add_scenario_from_series(team_id: str, min_games: int, target_game: int, label_prefix: str) -> None:
        tm = teams_out.get(team_id)
        if not tm:
            return
        for sr in tm["recent_series"]:
            gs = sr["games"]
            if len(gs) >= min_games and all(len(g["blue_picks"]) == 5 and len(g["red_picks"]) == 5 for g in gs[: target_game - 1]):
                g_target = gs[target_game - 1]
                scen_id = f"grid_{sr['series_id']}_g{target_game}"
                if any(s["id"] == scen_id for s in featured_scenarios):
                    continue
                bname = teams_out.get(g_target["blue_team_id"], {}).get("short_code", "BLU")
                rname = teams_out.get(g_target["red_team_id"], {}).get("short_code", "RED")
                featured_scenarios.append(
                    {
                        "id": scen_id,
                        "label": f"{label_prefix}: {bname} vs {rname} — G{target_game} ({(target_game - 1) * 10} Locked)",
                        "description": f"{sr['event']} ({sr['date']}) — Entering Game {target_game} with {(target_game - 1) * 10} champions globally locked under Hard Fearless rules.",
                        "format": sr["format"],
                        "current_game_number": target_game,
                        "blue_team_id": g_target["blue_team_id"],
                        "red_team_id": g_target["red_team_id"],
                        "prior_games": gs[: target_game - 1],
                    }
                )
                return

    if c9_id:
        _add_scenario_from_series(c9_id, min_games=4, target_game=4, label_prefix="C9 BO5 G4")
        _add_scenario_from_series(c9_id, min_games=3, target_game=3, label_prefix="C9 FEARLESS G3")
    for icon_name, prefix in (("Gen.G Esports", "LCK BO5 G4"), ("G2 Esports", "LEC BO5 G4")):
        tid = next((k for k, v in teams_out.items() if v["name"] == icon_name), "")
        if tid:
            _add_scenario_from_series(tid, min_games=4, target_game=4, label_prefix=prefix)

    blue_wr = round(global_blue_wins / denom_games, 4)
    c9_series_count = teams_out[c9_id]["series_played"] if c9_id else 0

    return {
        "schema_version": SCHEMA_VERSION,
        "mode": "live_grid_745",
        "is_synthetic_fallback": False,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "license_notice": LICENSE_NOTICE,
        "summary": {
            "total_series_files": total_series_files,
            "valid_series_count": valid_series_count,
            "invalid_series_count": invalid_series_count,
            "total_valid_games": total_valid_games,
            "multi_game_series": multi_game_series,
            "fearless_series": fearless_series,
            "g3_plus_series": g3_plus_series,
            "g4_plus_series": g4_plus_series,
            "g5_series": g5_series,
            "teams_count": len(teams_out),
            "players_count": len(all_players_seen),
            "champions_count": len(champions_out),
            "events_count": len(all_events),
            "patches": sorted(all_patches),
            "date_range": [min(all_dates) if all_dates else "", max(all_dates) if all_dates else ""],
            "cloud9_series_count": c9_series_count,
            "cloud9_team_id": c9_id,
            "ingest_seconds": round(ingest_seconds, 2),
        },
        "global_stats": {
            "blue_win_rate": blue_wr,
            "red_win_rate": round(1.0 - blue_wr, 4),
            "avg_game_duration_sec": round(global_duration_sum / denom_games),
            "avg_voidgrubs_per_game": round(global_voidgrubs_sum / (denom_games * 2.0), 2),
            "avg_early_drakes_14m": round(global_early_drakes_sum / (denom_games * 2.0), 2),
            "avg_kills_14m": round(global_kills_14m_sum / (denom_games * 2.0), 2),
            "g12_avg_unique_champs_per_series": round(
                sum(g12_unique_per_series) / max(1, len(g12_unique_per_series)), 2
            ),
            "g35_avg_unique_champs_per_series": round(
                sum(g35_unique_per_series) / max(1, len(g35_unique_per_series)), 2
            ),
        },
        "champions": champions_out,
        "champion_pairs": {
            "synergy": synergy_out,
            "counters": counters_out,
        },
        "teams": teams_out,
        "featured_scenarios": featured_scenarios,
    }


def build_live_bundle(
    data_dir: Union[str, pathlib.Path],
    cache_path: Optional[Union[str, pathlib.Path]] = None,
    max_workers: Optional[int] = None,
) -> Dict[str, Any]:
    """Stream-parse all LoL `.jsonl.zst` files in `data_dir` and write local cache."""
    root = pathlib.Path(data_dir)
    series_csv = root / "lol" / "series.csv"
    if not series_csv.is_file():
        raise FileNotFoundError(f"GRID LoL index not found at {series_csv}")

    t0 = time.perf_counter()

    with open(series_csv, newline="", encoding="utf-8") as fh:
        series_rows = list(csv.DictReader(fh))

    meta_teams: Dict[str, Dict[str, str]] = {}
    teams_csv = root / "meta" / "teams.csv"
    if teams_csv.is_file():
        with open(teams_csv, newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if row.get("title") == "lol":
                    meta_teams[row["team_id"]] = row

    meta_chars: Dict[str, str] = {}
    chars_csv = root / "meta" / "characters.csv"
    if chars_csv.is_file():
        with open(chars_csv, newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if row.get("title") == "lol":
                    meta_chars[row["name"].strip()] = row["character_id"]

    tasks = [(str(root / row["file"]), row) for row in series_rows]
    workers = max_workers or min(12, max(2, (os.cpu_count() or 4) - 2))

    parsed_items: List[Tuple[Dict[str, str], Dict[str, Any]]] = []
    invalid_or_error = 0

    if workers <= 1:
        for item in tasks:
            meta_row, rec, err = _worker_parse_file(item)
            if err or rec is None or not rec.get("valid"):
                invalid_or_error += 1
            if rec is not None:
                parsed_items.append((meta_row, rec))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for meta_row, rec, err in pool.map(_worker_parse_file, tasks, chunksize=8):
                if err or rec is None or not rec.get("valid"):
                    invalid_or_error += 1
                if rec is not None:
                    parsed_items.append((meta_row, rec))

    dt = time.perf_counter() - t0
    bundle = _build_bundle_from_parsed_series(
        parsed_items=parsed_items,
        meta_teams=meta_teams,
        meta_chars=meta_chars,
        total_series_files=len(series_rows),
        invalid_series_count=invalid_or_error,
        ingest_seconds=dt,
    )

    if cache_path:
        cp = pathlib.Path(cache_path)
        cp.parent.mkdir(parents=True, exist_ok=True)
        tmp_cp = cp.with_suffix(".json.tmp")
        with open(tmp_cp, "w", encoding="utf-8") as fh:
            json.dump(bundle, fh, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp_cp, cp)

    return bundle


def build_fallback_bundle() -> Dict[str, Any]:
    """Return a 100% synthetic, license-compliant illustrative bundle (zero GRID data).

    Used ONLY when the external `stl-hackathon-2026-grid-starter` repository is not
    present locally (e.g., standalone GitHub Pages preview or fresh clone without data).
    Contains ZERO GRID IDs, ZERO GRID match records, and ZERO `meta/*.csv` rows.
    """
    # Curated illustrative 50-champion pool across all 5 roles
    demo_champ_names = [
        # TOP (10)
        "K'Sante", "Rumble", "Ambessa", "Jayce", "Gnar", "Renekton", "Jax", "Ornn", "Sion", "Gwen",
        # JGL (10)
        "Vi", "Skarner", "Sejuani", "Xin Zhao", "Jarvan IV", "Wukong", "Maokai", "Poppy", "Viego", "Nocturne",
        # MID (10)
        "Aurora", "Azir", "Orianna", "Ahri", "Taliyah", "Syndra", "Yone", "Sylas", "Galio", "Viktor",
        # BOT (10)
        "Varus", "Ezreal", "Corki", "Kai'Sa", "Ashe", "Kalista", "Jhin", "Xayah", "Jinx", "Lucian",
        # SUP (10)
        "Rell", "Alistar", "Nautilus", "Leona", "Braum", "Rakan", "Neeko", "Karma", "Renata Glasc", "Thresh",
    ]

    champions: Dict[str, Any] = {}
    for idx, cname in enumerate(demo_champ_names):
        prim, secs, dmg, tags = CHAMPION_META[cname]
        roles = [prim, *secs]
        is_flex = len(secs) > 0
        # Deterministic illustrative stats (purely synthetic!)
        picked = 24 + ((idx * 7) % 30)
        wr = round(0.47 + ((idx * 13) % 11) * 0.01, 4)
        won = round(picked * wr)
        banned = 10 + ((idx * 11) % 35)
        rc = {r: 0 for r in ROLES}
        if is_flex:
            rc[prim] = int(picked * 0.72)
            rc[secs[0]] = picked - rc[prim]
        else:
            rc[prim] = picked
        champions[cname] = {
            "id": f"demo-champ-{idx + 1:03d}",
            "name": cname,
            "code": make_champ_code(cname),
            "primary_role": prim,
            "roles": roles,
            "role_counts": rc,
            "is_flex": is_flex,
            "games_picked": picked,
            "games_won": won,
            "win_rate": round(won / picked, 4),
            "games_banned": banned,
            "ban_rate": round(banned / 120.0, 4),
            "presence_rate": round(min(1.0, (picked + banned) / 120.0), 4),
            "phase1_pick_count": int(picked * 0.65),
            "phase2_pick_count": picked - int(picked * 0.65),
            "phase1_ban_count": int(banned * 0.70),
            "phase2_ban_count": banned - int(banned * 0.70),
            "blue_picks": picked // 2,
            "blue_wins": won // 2,
            "red_picks": picked - picked // 2,
            "red_wins": won - won // 2,
            "g12_picks": int(picked * 0.72),
            "g35_picks": picked - int(picked * 0.72),
            "damage_type": dmg,
            "tags": list(tags) + (["FLEX"] if is_flex and "FLEX" not in tags else []),
        }

    def _make_demo_team(
        tid: str,
        name: str,
        code: str,
        region: str,
        wr: float,
        blue_bias: float,
        grub_focus: float,
        roster_spec: Dict[str, Tuple[str, List[str]]],
        bans_by: List[str],
        bans_against: List[str],
        emerging_g35: List[str],
    ) -> Dict[str, Any]:
        gp = 40
        gw = round(gp * wr)
        bg = 20
        bw = min(bg, max(0, round(bg * (wr + blue_bias))))
        rg = gp - bg
        rw = max(0, gw - bw)

        current_roster: Dict[str, Any] = {}
        top_picks = []
        g12_top = []
        g35_top = []
        for role in ROLES:
            pname, pool_names = roster_spec[role]
            pool = []
            for p_idx, ch in enumerate(pool_names):
                g_cnt = max(2, 9 - p_idx * 2)
                w_cnt = max(1, round(g_cnt * (wr + (0.06 if p_idx == 0 else -0.02))))
                g12_c = max(1, int(g_cnt * 0.7))
                g35_c = g_cnt - g12_c
                pool.append(
                    {
                        "champion": ch,
                        "games": g_cnt,
                        "wins": min(g_cnt, w_cnt),
                        "win_rate": round(min(g_cnt, w_cnt) / g_cnt, 4),
                        "g12": g12_c,
                        "g35": g35_c,
                    }
                )
                if p_idx < 2:
                    top_picks.append(
                        {
                            "champion": ch,
                            "games": g_cnt,
                            "wins": min(g_cnt, w_cnt),
                            "win_rate": round(min(g_cnt, w_cnt) / g_cnt, 4),
                            "phase1": max(1, g_cnt - 2),
                            "phase2": min(2, g_cnt - 1),
                            "blue": g_cnt // 2,
                            "red": g_cnt - g_cnt // 2,
                        }
                    )
                    g12_top.append({"champion": ch, "games": g12_c, "wins": max(1, w_cnt // 2), "rate": round(g12_c / 28.0, 4)})
                else:
                    g35_top.append({"champion": ch, "games": max(2, g35_c + 1), "wins": max(1, g35_c), "rate": round((g35_c + 1) / 12.0, 4)})
            current_roster[role] = {
                "player_id": f"{tid}-{role.lower()}",
                "name": pname,
                "games": gp,
                "win_rate": wr,
                "unique_champs": len(pool) + 3,
                "pool": pool,
            }

        top_picks.sort(key=lambda x: -x["games"])
        heatmap = [
            {"gx": 1, "gy": 6, "kills": round(10 * grub_focus), "deaths": 6, "zone": "TOP_LANE"},
            {"gx": 2, "gy": 5, "kills": round(14 * grub_focus), "deaths": 7, "zone": "TOP_RIVER_GRUBS"},
            {"gx": 3, "gy": 4, "kills": 12, "deaths": 9, "zone": "MID_LANE"},
            {"gx": 4, "gy": 3, "kills": 11, "deaths": 8, "zone": "MID_LANE"},
            {"gx": 5, "gy": 2, "kills": round(13 / grub_focus), "deaths": 9, "zone": "BOT_RIVER_DRAKE"},
            {"gx": 6, "gy": 1, "kills": round(15 / grub_focus), "deaths": 10, "zone": "BOT_LANE"},
            {"gx": 2, "gy": 2, "kills": 6, "deaths": 5, "zone": "BLUE_JUNGLE"},
            {"gx": 5, "gy": 5, "kills": 7, "deaths": 6, "zone": "RED_JUNGLE"},
        ]
        zone_pressure = {
            "TOP_LANE": {"kills": round(18 * grub_focus), "deaths": 11},
            "MID_LANE": {"kills": 23, "deaths": 17},
            "BOT_LANE": {"kills": round(24 / grub_focus), "deaths": 16},
            "TOP_RIVER_GRUBS": {"kills": round(19 * grub_focus), "deaths": 10},
            "BOT_RIVER_DRAKE": {"kills": round(17 / grub_focus), "deaths": 12},
            "BLUE_JUNGLE": {"kills": 8, "deaths": 7},
            "RED_JUNGLE": {"kills": 9, "deaths": 8},
        }
        return {
            "id": tid,
            "name": name,
            "short_code": code,
            "region": region,
            "events": ["Synthetic Demo Split (Attach GRID Data for Live 745 Series)"],
            "series_played": 16,
            "series_won": round(16 * wr),
            "games_played": gp,
            "games_won": gw,
            "win_rate": wr,
            "blue_games": bg,
            "blue_wins": bw,
            "red_games": rg,
            "red_wins": rw,
            "avg_game_duration_sec": 1940,
            "early_14m": {
                "first_blood_rate": round(0.45 + (wr - 0.5) * 0.5, 4),
                "first_tower_rate": round(0.48 + (wr - 0.5) * 0.6, 4),
                "avg_voidgrubs": round(2.8 * grub_focus, 2),
                "voidgrub_first_rate": round(min(0.85, 0.50 * grub_focus), 4),
                "avg_early_drakes_14m": round(0.95 / grub_focus, 2),
                "avg_total_drakes": round(2.35 / (grub_focus ** 0.4), 2),
                "herald_rate": round(min(0.8, 0.52 * grub_focus), 4),
                "avg_barons": round(0.8 + (wr - 0.5), 2),
                "avg_towers": round(6.4 + (wr - 0.5) * 4.0, 2),
                "avg_plates_top": round(1.5 * grub_focus, 2),
                "avg_plates_mid": 1.2,
                "avg_plates_bot": round(1.5 / grub_focus, 2),
                "avg_kills_14m": round(3.4 + (wr - 0.5) * 2.0, 2),
                "avg_deaths_14m": round(3.1 - (wr - 0.5) * 2.0, 2),
                "kill_heatmap_14m": heatmap,
                "zone_pressure_14m": zone_pressure,
            },
            "draft_tendencies": {
                "top_picks": top_picks[:12],
                "top_bans_by_team": [
                    {"champion": ch, "count": 9 - i * 2, "phase1": max(1, 7 - i * 2), "phase2": 2, "rate": round((9 - i * 2) / gp, 4)}
                    for i, ch in enumerate(bans_by)
                ],
                "top_bans_against_team": [
                    {"champion": ch, "count": 11 - i * 2, "phase1": max(1, 9 - i * 2), "phase2": 2, "rate": round((11 - i * 2) / gp, 4)}
                    for i, ch in enumerate(bans_against)
                ],
                "first_pick_b1": [
                    {"champion": top_picks[0]["champion"], "count": 6, "wins": 4},
                    {"champion": top_picks[1]["champion"], "count": 5, "wins": 3},
                ],
                "fearless_shift": {
                    "g12_games": 28,
                    "g12_win_rate": round(min(0.85, wr + 0.03), 4),
                    "g12_unique_champs": 26,
                    "g12_top_picks": g12_top[:8],
                    "g35_games": 12,
                    "g35_win_rate": round(max(0.25, wr - 0.05), 4),
                    "g35_unique_champs": 31,
                    "g35_top_picks": g35_top[:8],
                    "g35_emerging_picks": [
                        {"champion": ch, "g12_rate": 0.035, "g35_rate": 0.25 - i * 0.04, "delta": round(0.215 - i * 0.04, 4), "g35_games": 3, "g35_wins": 2}
                        for i, ch in enumerate(emerging_g35)
                    ],
                },
            },
            "current_roster": current_roster,
            "head_to_head": {},
            "recent_series": [],
        }

    teams = {
        "demo_c9": _make_demo_team(
            "demo_c9", "Cloud9 Kia (Demo)", "C9", "LCS/LTA", 0.625, 0.05, 1.18,
            {
                "TOP": ("Top Laner", ["Jayce", "K'Sante", "Rumble", "Ambessa", "Renekton"]),
                "JGL": ("Jungler", ["Vi", "Xin Zhao", "Skarner", "Wukong", "Poppy"]),
                "MID": ("Mid Laner", ["Aurora", "Azir", "Taliyah", "Syndra", "Orianna"]),
                "BOT": ("Bot Laner", ["Ezreal", "Varus", "Kai'Sa", "Ashe", "Xayah"]),
                "SUP": ("Support", ["Rell", "Leona", "Alistar", "Braum", "Rakan"]),
            },
            ["Skarner", "Aurora", "Rumble", "Kalista"],
            ["Vi", "Jayce", "Azir", "K'Sante"],
            ["Poppy", "Renekton", "Taliyah"],
        ),
        "demo_fly": _make_demo_team(
            "demo_fly", "FlyQuest (Demo)", "FLY", "LCS/LTA", 0.60, 0.04, 1.10,
            {
                "TOP": ("Top Laner", ["Gnar", "Ornn", "K'Sante", "Sion", "Gwen"]),
                "JGL": ("Jungler", ["Sejuani", "Maokai", "Skarner", "Viego", "Nocturne"]),
                "MID": ("Mid Laner", ["Orianna", "Yone", "Sylas", "Galio", "Viktor"]),
                "BOT": ("Bot Laner", ["Varus", "Corki", "Jhin", "Jinx", "Lucian"]),
                "SUP": ("Support", ["Nautilus", "Neeko", "Karma", "Renata Glasc", "Thresh"]),
            },
            ["Jayce", "Vi", "Aurora", "Varus"],
            ["Sejuani", "Orianna", "Gnar", "Neeko"],
            ["Nocturne", "Galio", "Renata Glasc"],
        ),
        "demo_tl": _make_demo_team(
            "demo_tl", "Team Liquid (Demo)", "TL", "LCS/LTA", 0.575, 0.06, 0.92,
            {
                "TOP": ("Top Laner", ["K'Sante", "Renekton", "Rumble", "Jax", "Ornn"]),
                "JGL": ("Jungler", ["Skarner", "Jarvan IV", "Sejuani", "Maokai", "Vi"]),
                "MID": ("Mid Laner", ["Azir", "Viktor", "Ahri", "Taliyah", "Syndra"]),
                "BOT": ("Bot Laner", ["Kalista", "Ashe", "Kai'Sa", "Ezreal", "Jinx"]),
                "SUP": ("Support", ["Alistar", "Rakan", "Braum", "Rell", "Thresh"]),
            },
            ["Aurora", "Ambessa", "Corki", "Rell"],
            ["Kalista", "Skarner", "Azir", "Rakan"],
            ["Jarvan IV", "Ahri", "Braum"],
        ),
        "demo_geng": _make_demo_team(
            "demo_geng", "Gen.G (Demo)", "GEN", "LCK", 0.725, 0.04, 1.05,
            {
                "TOP": ("Top Laner", ["K'Sante", "Rumble", "Ambessa", "Gnar", "Sion"]),
                "JGL": ("Jungler", ["Vi", "Skarner", "Xin Zhao", "Maokai", "Jarvan IV"]),
                "MID": ("Mid Laner", ["Aurora", "Orianna", "Azir", "Yone", "Sylas"]),
                "BOT": ("Bot Laner", ["Corki", "Ezreal", "Varus", "Kai'Sa", "Xayah"]),
                "SUP": ("Support", ["Rell", "Neeko", "Alistar", "Rakan", "Braum"]),
            },
            ["Kalista", "Jayce", "Taliyah", "Poppy"],
            ["Aurora", "K'Sante", "Corki", "Vi"],
            ["Sylas", "Sion", "Xayah"],
        ),
    }

    featured_scenarios = [
        {
            "id": "demo_c9_fly_g3",
            "label": "DEMO BO5 G3: C9 vs FLY — 20 Locked",
            "description": "Synthetic illustrative Hard Fearless Game 3 scenario (attach official GRID dataset for real 745-series replay).",
            "format": "best-of-5",
            "current_game_number": 3,
            "blue_team_id": "demo_c9",
            "red_team_id": "demo_fly",
            "prior_games": [
                {
                    "game_number": 1,
                    "patch": "demo",
                    "blue_team_id": "demo_c9",
                    "red_team_id": "demo_fly",
                    "winner_team_id": "demo_c9",
                    "blue_picks": ["K'Sante", "Vi", "Aurora", "Ezreal", "Rell"],
                    "red_picks": ["Gnar", "Sejuani", "Orianna", "Varus", "Nautilus"],
                    "blue_bans": ["Skarner", "Neeko", "Corki", "Yone", "Rumble"],
                    "red_bans": ["Jayce", "Azir", "Kalista", "Alistar", "Maokai"],
                },
                {
                    "game_number": 2,
                    "patch": "demo",
                    "blue_team_id": "demo_fly",
                    "red_team_id": "demo_c9",
                    "winner_team_id": "demo_fly",
                    "blue_picks": ["Ornn", "Skarner", "Yone", "Corki", "Neeko"],
                    "red_picks": ["Jayce", "Xin Zhao", "Azir", "Kai'Sa", "Leona"],
                    "blue_bans": ["Rumble", "Taliyah", "Ashe", "Poppy", "Ambessa"],
                    "red_bans": ["Maokai", "Kalista", "Syndra", "Karma", "Viego"],
                },
            ],
        }
    ]

    return {
        "schema_version": SCHEMA_VERSION,
        "mode": "demo_fallback",
        "is_synthetic_fallback": True,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "license_notice": LICENSE_NOTICE,
        "summary": {
            "total_series_files": 0,
            "valid_series_count": 0,
            "invalid_series_count": 0,
            "total_valid_games": 0,
            "multi_game_series": 0,
            "fearless_series": 0,
            "g3_plus_series": 0,
            "g4_plus_series": 0,
            "g5_series": 0,
            "teams_count": len(teams),
            "players_count": len(teams) * 5,
            "champions_count": len(champions),
            "events_count": 1,
            "patches": ["demo"],
            "date_range": ["synthetic", "synthetic"],
            "cloud9_series_count": 0,
            "cloud9_team_id": "demo_c9",
            "ingest_seconds": 0.0,
        },
        "global_stats": {
            "blue_win_rate": 0.532,
            "red_win_rate": 0.468,
            "avg_game_duration_sec": 1940,
            "avg_voidgrubs_per_game": 2.8,
            "avg_early_drakes_14m": 0.92,
            "avg_kills_14m": 3.4,
            "g12_avg_unique_champs_per_series": 19.5,
            "g35_avg_unique_champs_per_series": 14.8,
        },
        "champions": champions,
        "champion_pairs": {
            "synergy": {
                "Aurora|Vi": {"games": 14, "wins": 9},
                "K'Sante|Orianna": {"games": 12, "wins": 8},
                "Rell|Varus": {"games": 15, "wins": 9},
                "Sejuani|Yone": {"games": 11, "wins": 7},
                "Jarvan IV|Orianna": {"games": 13, "wins": 8},
                "Alistar|Kalista": {"games": 10, "wins": 6},
            },
            "counters": {
                "Ambessa|K'Sante": {"games": 12, "a_wins": 7},
                "Aurora|Azir": {"games": 14, "a_wins": 8},
                "Poppy|Vi": {"games": 11, "a_wins": 7},
                "Braum|Nautilus": {"games": 10, "a_wins": 6},
            },
        },
        "teams": teams,
        "featured_scenarios": featured_scenarios,
    }


def load_or_build_bundle(
    data_dir: Optional[Union[str, pathlib.Path]] = None,
    cache_path: Optional[Union[str, pathlib.Path]] = None,
    force_rebuild: bool = False,
) -> Dict[str, Any]:
    """Load cached `scouting_bundle.json`, build from local GRID data, or fall back."""
    repo_root = pathlib.Path(__file__).resolve().parent.parent
    cp = pathlib.Path(cache_path) if cache_path else (repo_root / "local_cache" / "scouting_bundle.json")

    if not force_rebuild and cp.is_file():
        try:
            with open(cp, "r", encoding="utf-8") as fh:
                cached = json.load(fh)
            if cached.get("schema_version") == SCHEMA_VERSION and cached.get("teams"):
                return cached
        except Exception:
            pass

    resolved = resolve_data_dir(data_dir)
    if resolved is not None:
        return build_live_bundle(resolved, cache_path=cp)

    return build_fallback_bundle()


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="FearlessGrid zero-dependency GRID LoL streaming ingestor."
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default=None,
        help="Path to local stl-hackathon-2026-grid-starter clone.",
    )
    parser.add_argument(
        "--cache-path",
        type=str,
        default=None,
        help="Output path for local scouting_bundle.json (gitignored).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force full re-ingestion even if local cache exists.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="Number of parallel worker processes (default: auto).",
    )
    args = parser.parse_args(argv)

    resolved = resolve_data_dir(args.data_dir)
    if resolved is None:
        print("GRID starter repository not found; generating synthetic fallback summary.")
        bundle = build_fallback_bundle()
    elif args.force or args.workers is not None:
        repo_root = pathlib.Path(__file__).resolve().parent.parent
        cp = pathlib.Path(args.cache_path) if args.cache_path else (repo_root / "local_cache" / "scouting_bundle.json")
        bundle = build_live_bundle(resolved, cache_path=cp, max_workers=args.workers)
    else:
        bundle = load_or_build_bundle(args.data_dir, args.cache_path, force_rebuild=False)

    s = bundle["summary"]
    print(
        f"[FearlessGrid Ingestor] mode={bundle['mode']} | "
        f"series={s['valid_series_count']}/{s['total_series_files']} | "
        f"games={s['total_valid_games']} | fearless={s['fearless_series']}/{s['multi_game_series']} | "
        f"teams={s['teams_count']} | players={s['players_count']} | champs={s['champions_count']} | "
        f"c9_series={s['cloud9_series_count']} | time={s['ingest_seconds']}s"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
