"""Hard Fearless Draft (BO5) state machine, role solver, and tactical auditors.

Pure Python standard-library implementation powering FearlessGrid's pro BO5 draft
simulation, global champion lockouts (10/20/30/40 across Games 2-5), player pool
exhaustion & pinch-trap detection, flex-role ambiguity analysis, and composition
auditing.
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

ROLES: tuple[str, ...] = ("TOP", "JGL", "MID", "BOT", "SUP")

ROLE_ALIASES: dict[str, str] = {
    "TOP": "TOP",
    "TOPLANE": "TOP",
    "JGL": "JGL",
    "JNG": "JGL",
    "JG": "JGL",
    "JUNGLE": "JGL",
    "JUNGLER": "JGL",
    "MID": "MID",
    "MIDDLE": "MID",
    "MIDLANE": "MID",
    "BOT": "BOT",
    "BOTTOM": "BOT",
    "ADC": "BOT",
    "CARRY": "BOT",
    "MARKSMAN": "BOT",
    "SUP": "SUP",
    "SUPP": "SUP",
    "SUPPORT": "SUP",
    "UTILITY": "SUP",
}


def normalize_role(role: str | None) -> str | None:
    """Normalize role labels across GRID, Riot API, and UI conventions."""
    if not role:
        return None
    cleaned = re.sub(r"[^A-Za-z]", "", role).upper()
    return ROLE_ALIASES.get(cleaned)


@dataclass(frozen=True)
class DraftSlotSpec:
    """Specification for a single step in the 20-step pro tournament draft."""

    step_index: int  # 0..19
    step_number: int  # 1..20
    side: str  # "blue" | "red"
    action: str  # "ban" | "pick"
    phase: int  # 1 | 2
    slot_num: int  # 1..5 per side per action
    code: str  # e.g. "BB1", "RP2", "RB4", "BP5"

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_index": self.step_index,
            "step_number": self.step_number,
            "side": self.side,
            "action": self.action,
            "phase": self.phase,
            "slot_num": self.slot_num,
            "code": self.code,
        }


# Exact Pro LoL BO5 Tournament Draft sequence (20 steps):
# Phase 1 Bans:  B1-R1-B2-R2-B3-R3
# Phase 1 Picks: B1-R1R2-B2B3-R3
# Phase 2 Bans:  R4-B4-R5-B5
# Phase 2 Picks: R4-B4B5-R5
DRAFT_SEQUENCE: tuple[DraftSlotSpec, ...] = (
    DraftSlotSpec(0, 1, "blue", "ban", 1, 1, "BB1"),
    DraftSlotSpec(1, 2, "red", "ban", 1, 1, "RB1"),
    DraftSlotSpec(2, 3, "blue", "ban", 1, 2, "BB2"),
    DraftSlotSpec(3, 4, "red", "ban", 1, 2, "RB2"),
    DraftSlotSpec(4, 5, "blue", "ban", 1, 3, "BB3"),
    DraftSlotSpec(5, 6, "red", "ban", 1, 3, "RB3"),
    DraftSlotSpec(6, 7, "blue", "pick", 1, 1, "BP1"),
    DraftSlotSpec(7, 8, "red", "pick", 1, 1, "RP1"),
    DraftSlotSpec(8, 9, "red", "pick", 1, 2, "RP2"),
    DraftSlotSpec(9, 10, "blue", "pick", 1, 2, "BP2"),
    DraftSlotSpec(10, 11, "blue", "pick", 1, 3, "BP3"),
    DraftSlotSpec(11, 12, "red", "pick", 1, 3, "RP3"),
    DraftSlotSpec(12, 13, "red", "ban", 2, 4, "RB4"),
    DraftSlotSpec(13, 14, "blue", "ban", 2, 4, "BB4"),
    DraftSlotSpec(14, 15, "red", "ban", 2, 5, "RB5"),
    DraftSlotSpec(15, 16, "blue", "ban", 2, 5, "BB5"),
    DraftSlotSpec(16, 17, "red", "pick", 2, 4, "RP4"),
    DraftSlotSpec(17, 18, "blue", "pick", 2, 4, "BP4"),
    DraftSlotSpec(18, 19, "blue", "pick", 2, 5, "BP5"),
    DraftSlotSpec(19, 20, "red", "pick", 2, 5, "RP5"),
)


@dataclass(frozen=True)
class ChampionProfile:
    """Tactical metadata for a League of Legends champion."""

    name: str
    code: str
    roles: tuple[str, ...]
    damage: str  # "AD" | "AP" | "MIXED" | "TANK" | "UTILITY"
    engage: float  # 0.0..1.0
    frontline: float  # 0.0..1.0
    early: float  # 0.0..1.0
    mid: float  # 0.0..1.0
    late: float  # 0.0..1.0
    archetype: str

    @property
    def primary_role(self) -> str:
        return self.roles[0] if self.roles else "MID"

    @property
    def is_flex(self) -> bool:
        return len(self.roles) >= 2

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "code": self.code,
            "roles": list(self.roles),
            "primary_role": self.primary_role,
            "is_flex": self.is_flex,
            "damage": self.damage,
            "engage": self.engage,
            "frontline": self.frontline,
            "early": self.early,
            "mid": self.mid,
            "late": self.late,
            "archetype": self.archetype,
        }


# Compact tactical table covering the modern League of Legends champion pool.
# Format: name -> (roles, damage, engage, frontline, early, mid, late, archetype)
_RAW_CHAMPION_SPECS: dict[str, tuple[tuple[str, ...], str, float, float, float, float, float, str]] = {
    # --- TOP / FLEX ---
    "Aatrox": (("TOP",), "AD", 0.55, 0.72, 0.65, 0.85, 0.60, "Juggernaut"),
    "Ambessa": (("TOP", "JGL"), "AD", 0.78, 0.68, 0.62, 0.86, 0.76, "Dive Fighter"),
    "Camille": (("TOP", "SUP"), "AD", 0.80, 0.55, 0.55, 0.80, 0.88, "Diver"),
    "Cho'Gath": (("TOP", "MID"), "AP", 0.45, 0.92, 0.50, 0.72, 0.82, "Vanguard Tank"),
    "Darius": (("TOP",), "AD", 0.35, 0.75, 0.84, 0.74, 0.52, "Juggernaut"),
    "Dr. Mundo": (("TOP", "JGL"), "TANK", 0.25, 0.92, 0.40, 0.75, 0.85, "Juggernaut Tank"),
    "Fiora": (("TOP",), "AD", 0.20, 0.45, 0.65, 0.78, 0.92, "Split-Push Duelist"),
    "Gangplank": (("TOP", "MID"), "AD", 0.35, 0.35, 0.60, 0.78, 0.90, "Scaling Specialist"),
    "Garen": (("TOP", "MID"), "AD", 0.35, 0.75, 0.60, 0.78, 0.65, "Juggernaut"),
    "Gnar": (("TOP",), "AD", 0.85, 0.72, 0.68, 0.85, 0.72, "Transform Bruiser"),
    "Gragas": (("TOP", "JGL", "MID", "SUP"), "AP", 0.82, 0.74, 0.62, 0.84, 0.70, "Disruptor Flex"),
    "Gwen": (("TOP", "JGL"), "AP", 0.35, 0.55, 0.45, 0.78, 0.94, "AP Skirmisher"),
    "Heimerdinger": (("TOP", "SUP", "MID"), "AP", 0.30, 0.20, 0.88, 0.68, 0.58, "Lane Bully"),
    "Illaoi": (("TOP",), "AD", 0.20, 0.74, 0.68, 0.82, 0.55, "Juggernaut"),
    "Irelia": (("TOP", "MID"), "AD", 0.65, 0.52, 0.74, 0.82, 0.60, "Dive Skirmisher"),
    "Jax": (("TOP", "JGL"), "MIXED", 0.68, 0.68, 0.58, 0.80, 0.90, "Scaling Duelist"),
    "Jayce": (("TOP", "MID"), "AD", 0.30, 0.35, 0.86, 0.84, 0.64, "Poke Flex"),
    "K'Sante": (("TOP", "MID"), "TANK", 0.74, 0.94, 0.58, 0.84, 0.82, "Warden Skirmisher"),
    "Kayle": (("TOP", "MID"), "MIXED", 0.20, 0.30, 0.25, 0.65, 0.98, "Hypercarry"),
    "Kennen": (("TOP", "MID"), "AP", 0.90, 0.30, 0.72, 0.86, 0.76, "Flank Engage Mage"),
    "Kled": (("TOP",), "AD", 0.88, 0.62, 0.84, 0.76, 0.48, "Dive Fighter"),
    "Malphite": (("TOP", "MID"), "TANK", 0.94, 0.88, 0.52, 0.82, 0.74, "Hard Engage Tank"),
    "Mordekaiser": (("TOP",), "AP", 0.48, 0.76, 0.62, 0.80, 0.68, "AP Juggernaut"),
    "Nasus": (("TOP", "MID"), "AD", 0.25, 0.78, 0.35, 0.84, 0.74, "Scaling Juggernaut"),
    "Olaf": (("TOP", "JGL"), "AD", 0.58, 0.68, 0.86, 0.78, 0.48, "All-In Fighter"),
    "Ornn": (("TOP",), "TANK", 0.92, 0.96, 0.52, 0.82, 0.92, "Scaling Vanguard"),
    "Pantheon": (("TOP", "JGL", "SUP", "MID"), "AD", 0.78, 0.55, 0.88, 0.76, 0.55, "Pick Flex"),
    "Poppy": (("TOP", "JGL", "SUP"), "TANK", 0.72, 0.86, 0.74, 0.82, 0.66, "Anti-Dash Flex"),
    "Quinn": (("TOP",), "AD", 0.45, 0.20, 0.82, 0.76, 0.62, "Roam Marksman"),
    "Renekton": (("TOP", "MID"), "AD", 0.68, 0.74, 0.88, 0.80, 0.48, "Early Bruiser"),
    "Riven": (("TOP",), "AD", 0.58, 0.52, 0.72, 0.84, 0.72, "Skirmisher"),
    "Rumble": (("TOP", "MID", "JGL"), "AP", 0.74, 0.48, 0.88, 0.88, 0.68, "Teamfight AP Flex"),
    "Sett": (("TOP", "SUP"), "AD", 0.78, 0.78, 0.80, 0.76, 0.60, "Brawler"),
    "Shen": (("TOP", "SUP"), "TANK", 0.72, 0.86, 0.72, 0.78, 0.66, "Global Warden"),
    "Singed": (("TOP",), "AP", 0.65, 0.76, 0.52, 0.82, 0.72, "Disruptor"),
    "Sion": (("TOP",), "TANK", 0.82, 0.94, 0.55, 0.78, 0.80, "Frontline Tank"),
    "Teemo": (("TOP",), "AP", 0.15, 0.20, 0.76, 0.68, 0.68, "Zone Specialist"),
    "Trundle": (("TOP", "JGL"), "AD", 0.48, 0.76, 0.78, 0.78, 0.66, "Anti-Tank Bruiser"),
    "Tryndamere": (("TOP", "MID"), "AD", 0.38, 0.45, 0.68, 0.78, 0.76, "Split-Pusher"),
    "Udyr": (("TOP", "JGL"), "MIXED", 0.52, 0.84, 0.74, 0.82, 0.64, "Tank Juggernaut"),
    "Urgot": (("TOP",), "AD", 0.55, 0.78, 0.60, 0.84, 0.72, "Juggernaut"),
    "Vladimir": (("TOP", "MID"), "AP", 0.42, 0.56, 0.42, 0.76, 0.94, "Scaling Battlemage"),
    "Volibear": (("TOP", "JGL"), "MIXED", 0.74, 0.82, 0.84, 0.76, 0.54, "Dive Juggernaut"),
    "Yorick": (("TOP",), "AD", 0.25, 0.72, 0.58, 0.82, 0.70, "Split-Pusher"),
    "Zaahen": (("TOP", "JGL"), "AD", 0.65, 0.70, 0.70, 0.82, 0.74, "Fighter"),
    # --- JUNGLE ---
    "Amumu": (("JGL", "SUP"), "TANK", 0.94, 0.84, 0.56, 0.84, 0.74, "Hard Engage Tank"),
    "Bel'Veth": (("JGL",), "AD", 0.55, 0.48, 0.76, 0.82, 0.80, "Skirmisher"),
    "Brand": (("JGL", "SUP", "MID"), "AP", 0.30, 0.22, 0.68, 0.86, 0.78, "Burn Mage"),
    "Briar": (("JGL",), "AD", 0.76, 0.56, 0.72, 0.80, 0.62, "Diver"),
    "Diana": (("JGL", "MID"), "AP", 0.82, 0.52, 0.64, 0.86, 0.70, "AP Diver"),
    "Ekko": (("JGL", "MID"), "AP", 0.52, 0.36, 0.62, 0.82, 0.80, "AP Assassin"),
    "Elise": (("JGL", "SUP"), "AP", 0.66, 0.30, 0.92, 0.68, 0.42, "Early Dive Jungler"),
    "Evelynn": (("JGL",), "AP", 0.42, 0.20, 0.45, 0.82, 0.82, "Stealth Assassin"),
    "Fiddlesticks": (("JGL", "SUP"), "AP", 0.88, 0.35, 0.56, 0.86, 0.78, "Ambush Mage"),
    "Graves": (("JGL",), "AD", 0.28, 0.48, 0.76, 0.82, 0.78, "Carry Jungler"),
    "Hecarim": (("JGL",), "AD", 0.84, 0.62, 0.70, 0.84, 0.62, "Tempo Diver"),
    "Ivern": (("JGL",), "UTILITY", 0.48, 0.32, 0.68, 0.84, 0.80, "Support Jungler"),
    "Jarvan IV": (("JGL",), "AD", 0.90, 0.74, 0.82, 0.84, 0.60, "Engage Fighter"),
    "Karthus": (("JGL", "BOT"), "AP", 0.18, 0.20, 0.60, 0.82, 0.92, "Power-Farm AP"),
    "Kayn": (("JGL",), "AD", 0.60, 0.62, 0.50, 0.82, 0.78, "Transform Fighter"),
    "Kha'Zix": (("JGL",), "AD", 0.42, 0.25, 0.72, 0.84, 0.70, "Isolation Assassin"),
    "Kindred": (("JGL",), "AD", 0.32, 0.26, 0.78, 0.82, 0.84, "Marksman Jungler"),
    "Lee Sin": (("JGL",), "AD", 0.78, 0.56, 0.90, 0.80, 0.52, "Playmaking Fighter"),
    "Lillia": (("JGL", "TOP"), "AP", 0.72, 0.46, 0.56, 0.84, 0.82, "AP Skirmisher"),
    "Maokai": (("JGL", "SUP", "TOP"), "TANK", 0.90, 0.88, 0.66, 0.86, 0.78, "Zone Engage Flex"),
    "Master Yi": (("JGL",), "AD", 0.25, 0.30, 0.54, 0.78, 0.88, "Melee Carry"),
    "Nidalee": (("JGL",), "AP", 0.24, 0.22, 0.94, 0.76, 0.48, "Early Tempo AP"),
    "Nocturne": (("JGL", "MID"), "AD", 0.88, 0.58, 0.68, 0.86, 0.60, "Global Dive"),
    "Nunu & Willump": (("JGL",), "TANK", 0.76, 0.80, 0.76, 0.76, 0.62, "Objective Tank"),
    "Rammus": (("JGL",), "TANK", 0.82, 0.90, 0.64, 0.80, 0.72, "Anti-AD Tank"),
    "Rek'Sai": (("JGL", "TOP"), "AD", 0.70, 0.62, 0.86, 0.74, 0.50, "Early Skirmisher"),
    "Rengar": (("JGL", "TOP"), "AD", 0.56, 0.36, 0.76, 0.82, 0.68, "Pick Assassin"),
    "Sejuani": (("JGL", "TOP"), "TANK", 0.92, 0.92, 0.68, 0.86, 0.74, "Engage Tank"),
    "Shaco": (("JGL", "SUP"), "AD", 0.40, 0.20, 0.84, 0.70, 0.54, "Disruptor Assassin"),
    "Shyvana": (("JGL",), "MIXED", 0.48, 0.60, 0.52, 0.82, 0.74, "Dragon Bruiser"),
    "Skarner": (("JGL", "TOP"), "TANK", 0.92, 0.94, 0.70, 0.88, 0.78, "Vanguard Pick Tank"),
    "Taliyah": (("JGL", "MID"), "AP", 0.68, 0.28, 0.72, 0.86, 0.76, "Control Roam Flex"),
    "Vi": (("JGL",), "AD", 0.94, 0.72, 0.74, 0.88, 0.66, "Point-Click Dive"),
    "Viego": (("JGL", "MID"), "AD", 0.56, 0.54, 0.68, 0.86, 0.80, "Reset Skirmisher"),
    "Warwick": (("JGL", "TOP"), "MIXED", 0.72, 0.70, 0.82, 0.72, 0.52, "Diver"),
    "Wukong": (("JGL", "TOP"), "AD", 0.88, 0.72, 0.70, 0.88, 0.70, "Teamfight Diver"),
    "Xin Zhao": (("JGL",), "AD", 0.84, 0.72, 0.88, 0.82, 0.56, "Early Skirmisher"),
    "Zac": (("JGL", "TOP", "SUP"), "TANK", 0.92, 0.90, 0.58, 0.84, 0.80, "Engage Tank Flex"),
    "Zed": (("JGL", "MID"), "AD", 0.35, 0.22, 0.72, 0.84, 0.68, "AD Assassin"),
    "Zyra": (("JGL", "SUP"), "AP", 0.56, 0.20, 0.80, 0.82, 0.68, "Zone Control Mage"),
    # --- MID ---
    "Ahri": (("MID",), "AP", 0.74, 0.28, 0.74, 0.86, 0.70, "Pick Mobility Mage"),
    "Akali": (("MID", "TOP"), "AP", 0.54, 0.36, 0.64, 0.88, 0.72, "AP Assassin"),
    "Akshan": (("MID", "TOP"), "AD", 0.30, 0.22, 0.84, 0.78, 0.64, "Roam Marksman"),
    "Anivia": (("MID",), "AP", 0.42, 0.32, 0.56, 0.84, 0.84, "Control Mage"),
    "Annie": (("MID", "SUP"), "AP", 0.86, 0.28, 0.70, 0.84, 0.68, "Burst Engage Mage"),
    "Aurelion Sol": (("MID",), "AP", 0.62, 0.32, 0.38, 0.74, 0.96, "Hyper-Scaling Mage"),
    "Aurora": (("MID", "TOP"), "AP", 0.78, 0.34, 0.76, 0.88, 0.78, "Teamfight AP Flex"),
    "Azir": (("MID",), "AP", 0.80, 0.30, 0.58, 0.82, 0.94, "DPS Control Mage"),
    "Cassiopeia": (("MID", "TOP"), "AP", 0.58, 0.44, 0.66, 0.84, 0.90, "DPS Battlemage"),
    "Corki": (("MID", "BOT"), "MIXED", 0.30, 0.28, 0.76, 0.84, 0.78, "Burst Marksman Flex"),
    "Fizz": (("MID",), "AP", 0.68, 0.28, 0.66, 0.84, 0.64, "AP Assassin"),
    "Galio": (("MID", "SUP"), "AP", 0.88, 0.82, 0.68, 0.86, 0.72, "Anti-AP Engage"),
    "Hwei": (("MID", "BOT", "SUP"), "AP", 0.46, 0.22, 0.72, 0.84, 0.82, "Artillery Control"),
    "Kassadin": (("MID",), "AP", 0.46, 0.36, 0.30, 0.72, 0.96, "Scaling Assassin"),
    "Katarina": (("MID",), "AP", 0.36, 0.24, 0.56, 0.84, 0.72, "Reset Assassin"),
    "LeBlanc": (("MID", "SUP"), "AP", 0.60, 0.22, 0.84, 0.84, 0.62, "Pick Assassin"),
    "Lissandra": (("MID",), "AP", 0.90, 0.44, 0.66, 0.86, 0.72, "Lockdown Mage"),
    "Lux": (("MID", "SUP"), "AP", 0.54, 0.18, 0.78, 0.80, 0.72, "Burst Artillery"),
    "Malzahar": (("MID",), "AP", 0.72, 0.26, 0.58, 0.84, 0.74, "Suppression Mage"),
    "Mel": (("MID", "SUP", "BOT"), "AP", 0.44, 0.22, 0.74, 0.84, 0.82, "Control Execute Mage"),
    "Naafiri": (("MID", "JGL"), "AD", 0.62, 0.42, 0.74, 0.84, 0.68, "Pack Assassin"),
    "Neeko": (("MID", "SUP"), "AP", 0.92, 0.36, 0.82, 0.86, 0.68, "Engage Mage Flex"),
    "Orianna": (("MID",), "AP", 0.78, 0.26, 0.72, 0.86, 0.88, "Control Mage"),
    "Qiyana": (("MID", "JGL"), "AD", 0.82, 0.26, 0.72, 0.86, 0.66, "Teamfight Assassin"),
    "Ryze": (("MID", "TOP"), "AP", 0.60, 0.46, 0.60, 0.84, 0.88, "Tempo Battlemage"),
    "Smolder": (("MID", "BOT", "TOP"), "AD", 0.22, 0.20, 0.40, 0.72, 0.96, "Stacking Carry Flex"),
    "Swain": (("MID", "SUP", "BOT"), "AP", 0.60, 0.72, 0.64, 0.86, 0.74, "Drain Battlemage"),
    "Sylas": (("MID", "TOP", "JGL"), "AP", 0.74, 0.56, 0.66, 0.88, 0.78, "Skirmish AP Flex"),
    "Syndra": (("MID",), "AP", 0.60, 0.20, 0.76, 0.86, 0.84, "Burst Control Mage"),
    "Talon": (("MID", "JGL"), "AD", 0.42, 0.28, 0.82, 0.82, 0.56, "Roam Assassin"),
    "Tristana": (("MID", "BOT"), "AD", 0.36, 0.24, 0.78, 0.82, 0.86, "Tower Marksman Flex"),
    "Twisted Fate": (("MID", "TOP"), "AP", 0.78, 0.28, 0.74, 0.86, 0.68, "Global Pick Mage"),
    "Veigar": (("MID", "BOT"), "AP", 0.56, 0.24, 0.44, 0.78, 0.92, "Zone Scaling Mage"),
    "Vel'Koz": (("MID", "SUP"), "AP", 0.26, 0.16, 0.68, 0.80, 0.80, "Artillery Mage"),
    "Vex": (("MID",), "AP", 0.84, 0.30, 0.70, 0.86, 0.68, "Anti-Mobility Mage"),
    "Viktor": (("MID",), "AP", 0.44, 0.26, 0.66, 0.84, 0.92, "Control Battlemage"),
    "Xerath": (("MID", "SUP"), "AP", 0.26, 0.14, 0.74, 0.82, 0.80, "Siege Artillery"),
    "Yasuo": (("MID", "TOP", "BOT"), "AD", 0.56, 0.42, 0.68, 0.82, 0.80, "Combo Skirmisher"),
    "Yone": (("MID", "TOP"), "MIXED", 0.82, 0.46, 0.58, 0.84, 0.88, "Engage Skirmisher Flex"),
    "Zoe": (("MID",), "AP", 0.56, 0.18, 0.84, 0.84, 0.64, "Poke Pick Mage"),
    # --- BOT (ADC / AP CARRY) ---
    "Aphelios": (("BOT",), "AD", 0.30, 0.18, 0.58, 0.80, 0.94, "Hypercarry Marksman"),
    "Ashe": (("BOT", "SUP"), "AD", 0.84, 0.18, 0.84, 0.80, 0.72, "Utility Marksman"),
    "Caitlyn": (("BOT",), "AD", 0.26, 0.16, 0.90, 0.68, 0.88, "Siege Marksman"),
    "Draven": (("BOT",), "AD", 0.28, 0.20, 0.94, 0.80, 0.62, "Snowball Marksman"),
    "Ezreal": (("BOT", "MID"), "AD", 0.20, 0.22, 0.74, 0.88, 0.74, "Poke Marksman"),
    "Jhin": (("BOT",), "AD", 0.62, 0.18, 0.78, 0.82, 0.76, "Pick Utility Marksman"),
    "Jinx": (("BOT",), "AD", 0.24, 0.16, 0.54, 0.78, 0.96, "Reset Hypercarry"),
    "Kai'Sa": (("BOT",), "MIXED", 0.44, 0.24, 0.64, 0.86, 0.90, "Dive Hypercarry"),
    "Kalista": (("BOT",), "AD", 0.74, 0.22, 0.94, 0.78, 0.52, "Early Objective Marksman"),
    "Kog'Maw": (("BOT",), "MIXED", 0.14, 0.16, 0.50, 0.78, 0.96, "Tank-Shred Hypercarry"),
    "Lucian": (("BOT", "MID"), "AD", 0.30, 0.22, 0.88, 0.84, 0.66, "Burst Tempo Marksman"),
    "Miss Fortune": (("BOT",), "AD", 0.48, 0.18, 0.84, 0.84, 0.74, "Teamfight Marksman"),
    "Nilah": (("BOT",), "AD", 0.68, 0.44, 0.56, 0.82, 0.88, "Melee Carry"),
    "Samira": (("BOT",), "AD", 0.50, 0.32, 0.68, 0.84, 0.78, "All-In Marksman"),
    "Senna": (("BOT", "SUP"), "AD", 0.42, 0.18, 0.70, 0.78, 0.92, "Scaling Utility Marksman"),
    "Sivir": (("BOT",), "AD", 0.56, 0.18, 0.64, 0.78, 0.90, "Waveclear Marksman"),
    "Twitch": (("BOT",), "AD", 0.36, 0.16, 0.54, 0.82, 0.92, "Ambush Hypercarry"),
    "Varus": (("BOT", "TOP"), "MIXED", 0.76, 0.18, 0.88, 0.82, 0.72, "Lane Priority Marksman"),
    "Vayne": (("BOT", "TOP"), "AD", 0.24, 0.22, 0.48, 0.78, 0.94, "Anti-Tank Marksman"),
    "Xayah": (("BOT",), "AD", 0.38, 0.24, 0.66, 0.82, 0.88, "Anti-Dive Marksman"),
    "Yunara": (("BOT",), "AD", 0.34, 0.18, 0.66, 0.82, 0.86, "Marksman"),
    "Zeri": (("BOT",), "AD", 0.32, 0.22, 0.52, 0.80, 0.94, "Mobility Hypercarry"),
    "Ziggs": (("BOT", "MID"), "AP", 0.22, 0.16, 0.80, 0.86, 0.78, "Siege AP Carry"),
    # --- SUPPORT ---
    "Alistar": (("SUP",), "TANK", 0.94, 0.90, 0.72, 0.86, 0.74, "Engage Tank Support"),
    "Bard": (("SUP",), "UTILITY", 0.80, 0.44, 0.74, 0.84, 0.78, "Roam Playmaker"),
    "Blitzcrank": (("SUP",), "TANK", 0.88, 0.68, 0.78, 0.80, 0.66, "Hook Pick Support"),
    "Braum": (("SUP",), "TANK", 0.66, 0.90, 0.72, 0.84, 0.78, "Anti-Engage Warden"),
    "Janna": (("SUP",), "UTILITY", 0.32, 0.20, 0.74, 0.82, 0.84, "Disengage Enchanter"),
    "Karma": (("SUP", "MID", "TOP"), "AP", 0.42, 0.28, 0.90, 0.80, 0.66, "Lane Priority Enchanter"),
    "Leona": (("SUP",), "TANK", 0.96, 0.88, 0.78, 0.86, 0.70, "Hard Engage Support"),
    "Lulu": (("SUP",), "UTILITY", 0.30, 0.20, 0.76, 0.82, 0.90, "Hypercarry Enchanter"),
    "Milio": (("SUP",), "UTILITY", 0.26, 0.20, 0.68, 0.80, 0.92, "Cleanse Enchanter"),
    "Morgana": (("SUP", "MID"), "AP", 0.62, 0.26, 0.72, 0.78, 0.72, "Anti-CC Catcher"),
    "Nami": (("SUP",), "UTILITY", 0.64, 0.20, 0.84, 0.82, 0.74, "Tempo Enchanter"),
    "Nautilus": (("SUP",), "TANK", 0.96, 0.84, 0.82, 0.84, 0.66, "Point-Click Engage"),
    "Pyke": (("SUP",), "AD", 0.82, 0.24, 0.90, 0.78, 0.48, "Pick Assassin Support"),
    "Rakan": (("SUP",), "TANK", 0.94, 0.62, 0.72, 0.88, 0.80, "Mobility Engage Support"),
    "Rell": (("SUP", "JGL"), "TANK", 0.96, 0.88, 0.74, 0.88, 0.76, "Wombo Engage Tank"),
    "Renata Glasc": (("SUP",), "UTILITY", 0.66, 0.28, 0.72, 0.84, 0.86, "Counter-Engage Support"),
    "Seraphine": (("SUP", "BOT", "MID"), "AP", 0.74, 0.24, 0.66, 0.84, 0.88, "Teamfight Enchanter"),
    "Sona": (("SUP",), "UTILITY", 0.64, 0.16, 0.50, 0.78, 0.92, "Scaling Enchanter"),
    "Soraka": (("SUP",), "UTILITY", 0.20, 0.20, 0.74, 0.82, 0.86, "Sustain Enchanter"),
    "Tahm Kench": (("SUP", "TOP"), "TANK", 0.60, 0.92, 0.72, 0.82, 0.76, "Save Warden"),
    "Taric": (("SUP",), "TANK", 0.64, 0.78, 0.56, 0.84, 0.90, "Invulnerability Warden"),
    "Thresh": (("SUP",), "TANK", 0.84, 0.66, 0.80, 0.84, 0.74, "Playmaker Warden"),
    "Yuumi": (("SUP",), "UTILITY", 0.36, 0.12, 0.54, 0.76, 0.90, "Attach Enchanter"),
    "Zilean": (("SUP", "MID"), "UTILITY", 0.42, 0.24, 0.56, 0.80, 0.90, "Revive Utility"),
}


def _make_code(name: str) -> str:
    """Create a deterministic 3-4 character Swiss monogram code."""
    cleaned = re.sub(r"[^A-Za-z]", "", name).upper()
    if len(cleaned) <= 3:
        return cleaned.ljust(3, "X")
    # Preserve distinctive consonant clusters when two words exist
    parts = [re.sub(r"[^A-Za-z]", "", p).upper() for p in re.split(r"[\s'&.]+", name) if p]
    if len(parts) >= 2 and parts[0] and parts[1]:
        return (parts[0][:2] + parts[1][:2])[:3]
    return cleaned[:3]


CHAMPION_PROFILES: dict[str, ChampionProfile] = {
    name: ChampionProfile(
        name=name,
        code=_make_code(name),
        roles=spec[0],
        damage=spec[1],
        engage=spec[2],
        frontline=spec[3],
        early=spec[4],
        mid=spec[5],
        late=spec[6],
        archetype=spec[7],
    )
    for name, spec in _RAW_CHAMPION_SPECS.items()
}

# Build fast canonical name lookup (handles GRID/Riot internal names & punctuation variants)
_CANONICAL_CHAMPION_MAP: dict[str, str] = {}
for _champ_name in CHAMPION_PROFILES:
    _key = re.sub(r"[^a-z0-9]", "", _champ_name.lower())
    _CANONICAL_CHAMPION_MAP[_key] = _champ_name

_EXTRA_ALIASES: dict[str, str] = {
    "monkeyking": "Wukong",
    "wukong": "Wukong",
    "renata": "Renata Glasc",
    "renataglasc": "Renata Glasc",
    "nunu": "Nunu & Willump",
    "nunuwillump": "Nunu & Willump",
    "ksante": "K'Sante",
    "kaisa": "Kai'Sa",
    "khazix": "Kha'Zix",
    "reksai": "Rek'Sai",
    "belveth": "Bel'Veth",
    "chogath": "Cho'Gath",
    "kogmaw": "Kog'Maw",
    "velkoz": "Vel'Koz",
    "drmundo": "Dr. Mundo",
    "mundo": "Dr. Mundo",
    "jarvaniv": "Jarvan IV",
    "jarvan": "Jarvan IV",
    "j4": "Jarvan IV",
    "tf": "Twisted Fate",
    "mf": "Miss Fortune",
    "tk": "Tahm Kench",
    "asol": "Aurelion Sol",
    "leblanc": "LeBlanc",
    "xinzhao": "Xin Zhao",
    "masteryi": "Master Yi",
    "leesin": "Lee Sin",
    "fiddlesticks": "Fiddlesticks",
}
_CANONICAL_CHAMPION_MAP.update(_EXTRA_ALIASES)


def normalize_champion_name(name: str) -> str:
    """Resolve any GRID/Riot/UI champion spelling to canonical display form."""
    raw = (name or "").strip()
    if not raw:
        return ""
    key = re.sub(r"[^a-z0-9]", "", raw.lower())
    if key in _CANONICAL_CHAMPION_MAP:
        return _CANONICAL_CHAMPION_MAP[key]
    return raw


def get_champion_profile(name: str, inferred_roles: Iterable[str] | None = None) -> ChampionProfile:
    """Fetch tactical profile for a champion, with safe fallback for new/unknown releases."""
    canon = normalize_champion_name(name)
    if canon in CHAMPION_PROFILES:
        return CHAMPION_PROFILES[canon]
    roles = tuple(r for r in (normalize_role(x) for x in (inferred_roles or ())) if r)
    if not roles:
        roles = ("MID",)
    return ChampionProfile(
        name=canon or name,
        code=_make_code(canon or name or "UNK"),
        roles=roles,
        damage="MIXED",
        engage=0.50,
        frontline=0.50,
        early=0.65,
        mid=0.75,
        late=0.70,
        archetype="Specialist",
    )


def all_known_champions() -> list[str]:
    """Return sorted list of all canonical champion names."""
    return sorted(CHAMPION_PROFILES.keys())


@dataclass(frozen=True)
class DraftAction:
    """Single executed ban or pick inside a game."""

    step_index: int
    side: str
    action: str
    champion: str
    phase: int
    slot_code: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_index": self.step_index,
            "step_number": self.step_index + 1,
            "side": self.side,
            "action": self.action,
            "champion": self.champion,
            "phase": self.phase,
            "slot_code": self.slot_code,
        }


@dataclass
class GameDraftState:
    """Mutable draft state for a single game (1..5) in a Hard Fearless BO5."""

    game_number: int
    blue_team_id: str
    red_team_id: str
    actions: list[DraftAction] = field(default_factory=list)
    winner: str | None = None  # "blue" | "red" | None

    @property
    def current_step_index(self) -> int:
        return len(self.actions)

    @property
    def is_complete(self) -> bool:
        return len(self.actions) >= len(DRAFT_SEQUENCE)

    @property
    def next_slot(self) -> DraftSlotSpec | None:
        if self.is_complete:
            return None
        return DRAFT_SEQUENCE[self.current_step_index]

    @property
    def blue_bans(self) -> list[str]:
        return [a.champion for a in self.actions if a.side == "blue" and a.action == "ban"]

    @property
    def red_bans(self) -> list[str]:
        return [a.champion for a in self.actions if a.side == "red" and a.action == "ban"]

    @property
    def blue_picks(self) -> list[str]:
        return [a.champion for a in self.actions if a.side == "blue" and a.action == "pick"]

    @property
    def red_picks(self) -> list[str]:
        return [a.champion for a in self.actions if a.side == "red" and a.action == "pick"]

    @property
    def all_picks(self) -> list[str]:
        return [a.champion for a in self.actions if a.action == "pick"]

    @property
    def all_bans(self) -> list[str]:
        return [a.champion for a in self.actions if a.action == "ban"]

    def to_dict(self) -> dict[str, Any]:
        return {
            "game_number": self.game_number,
            "blue_team_id": self.blue_team_id,
            "red_team_id": self.red_team_id,
            "winner": self.winner,
            "actions": [a.to_dict() for a in self.actions],
            "blue_bans": self.blue_bans,
            "red_bans": self.red_bans,
            "blue_picks": self.blue_picks,
            "red_picks": self.red_picks,
            "current_step_index": self.current_step_index,
            "is_complete": self.is_complete,
            "next_slot": self.next_slot.to_dict() if self.next_slot else None,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> GameDraftState:
        raw_actions = data.get("actions") or []
        actions: list[DraftAction] = []
        for idx, item in enumerate(raw_actions):
            if idx >= len(DRAFT_SEQUENCE):
                break
            spec = DRAFT_SEQUENCE[idx]
            if isinstance(item, str):
                champ = normalize_champion_name(item)
                side = spec.side
                action = spec.action
                phase = spec.phase
                slot_code = spec.code
            else:
                champ = normalize_champion_name(str(item.get("champion", "")))
                side = str(item.get("side") or spec.side).lower()
                action = str(item.get("action") or spec.action).lower()
                phase = int(item.get("phase") or spec.phase)
                slot_code = str(item.get("slot_code") or spec.code)
            if champ:
                actions.append(
                    DraftAction(
                        step_index=idx,
                        side=side,
                        action=action,
                        champion=champ,
                        phase=phase,
                        slot_code=slot_code,
                    )
                )
        # Also support compact representation via blue_picks/red_picks/blue_bans/red_bans
        # when actions is omitted (e.g., for completed prior Fearless games).
        if not actions and (data.get("blue_picks") or data.get("red_picks")):
            b_bans = [normalize_champion_name(c) for c in (data.get("blue_bans") or []) if c]
            r_bans = [normalize_champion_name(c) for c in (data.get("red_bans") or []) if c]
            b_picks = [normalize_champion_name(c) for c in (data.get("blue_picks") or []) if c]
            r_picks = [normalize_champion_name(c) for c in (data.get("red_picks") or []) if c]
            # Fill available slots in exact sequence order if compact lists were supplied
            bi_b = ri_b = bi_p = ri_p = 0
            for spec in DRAFT_SEQUENCE:
                champ = ""
                if spec.side == "blue" and spec.action == "ban" and bi_b < len(b_bans):
                    champ = b_bans[bi_b]
                    bi_b += 1
                elif spec.side == "red" and spec.action == "ban" and ri_b < len(r_bans):
                    champ = r_bans[ri_b]
                    ri_b += 1
                elif spec.side == "blue" and spec.action == "pick" and bi_p < len(b_picks):
                    champ = b_picks[bi_p]
                    bi_p += 1
                elif spec.side == "red" and spec.action == "pick" and ri_p < len(r_picks):
                    champ = r_picks[ri_p]
                    ri_p += 1
                if champ:
                    actions.append(
                        DraftAction(
                            step_index=spec.step_index,
                            side=spec.side,
                            action=spec.action,
                            champion=champ,
                            phase=spec.phase,
                            slot_code=spec.code,
                        )
                    )
        blue_id = str(data.get("blue_team_id", "team_blue"))
        red_id = str(data.get("red_team_id", "team_red"))
        winner = data.get("winner")
        if winner not in ("blue", "red") and data.get("winner_team_id"):
            wt = str(data["winner_team_id"])
            if wt == blue_id:
                winner = "blue"
            elif wt == red_id:
                winner = "red"
        return cls(
            game_number=int(data.get("game_number", 1)),
            blue_team_id=blue_id,
            red_team_id=red_id,
            actions=actions,
            winner=winner,
        )


class DraftRuleError(ValueError):
    """Raised when an illegal draft action violates BO5 or Hard Fearless rules."""


class FearlessSeriesState:
    """Full BO5 Hard Fearless Draft state machine with transactional Undo/Redo."""

    def __init__(
        self,
        blue_team_id: str,
        red_team_id: str,
        games: list[GameDraftState] | None = None,
        active_game: int = 1,
    ) -> None:
        self.team_a_id = blue_team_id
        self.team_b_id = red_team_id
        if games is not None:
            if len(games) != 5:
                padded = list(games)
                for g_num in range(len(padded) + 1, 6):
                    # Standard pro BO5 alternating default side assignment
                    b_id = blue_team_id if g_num % 2 == 1 else red_team_id
                    r_id = red_team_id if g_num % 2 == 1 else blue_team_id
                    padded.append(GameDraftState(game_number=g_num, blue_team_id=b_id, red_team_id=r_id))
                self.games = padded[:5]
            else:
                self.games = games
        else:
            self.games = [
                GameDraftState(
                    game_number=g_num,
                    blue_team_id=blue_team_id if g_num % 2 == 1 else red_team_id,
                    red_team_id=red_team_id if g_num % 2 == 1 else blue_team_id,
                )
                for g_num in range(1, 6)
            ]
        self.active_game = max(1, min(5, int(active_game)))
        self._undo_stack: list[dict[str, Any]] = []
        self._redo_stack: list[dict[str, Any]] = []

    def _snapshot(self) -> dict[str, Any]:
        return {
            "active_game": self.active_game,
            "games": [g.to_dict() for g in self.games],
        }

    def _restore(self, snap: Mapping[str, Any]) -> None:
        self.active_game = int(snap["active_game"])
        self.games = [GameDraftState.from_dict(g) for g in snap["games"]]

    def _push_undo(self) -> None:
        self._undo_stack.append(self._snapshot())
        self._redo_stack.clear()

    @property
    def current_game(self) -> GameDraftState:
        return self.games[self.active_game - 1]

    def game(self, game_number: int) -> GameDraftState:
        if not 1 <= game_number <= 5:
            raise ValueError(f"game_number must be 1..5, got {game_number}")
        return self.games[game_number - 1]

    def get_global_lockouts(self, game_number: int | None = None) -> dict[str, int]:
        """Return {champion: locked_in_game_number} for all picks in Games 1..k-1.

        Under Hard Fearless Draft rules, every champion PICKED by EITHER team in
        prior games is globally locked for the remainder of the BO5 (10 in G2,
        20 in G3, 30 in G4, 40 in G5). Prior-game bans do NOT carry over.
        """
        target = self.active_game if game_number is None else game_number
        lockouts: dict[str, int] = {}
        for g in self.games[: target - 1]:
            for champ in g.all_picks:
                canon = normalize_champion_name(champ)
                if canon and canon not in lockouts:
                    lockouts[canon] = g.game_number
        return lockouts

    def get_unavailable_map(self, game_number: int | None = None) -> dict[str, str]:
        """Return mapping of unavailable champions -> reason code for target game."""
        target = self.active_game if game_number is None else game_number
        unavail: dict[str, str] = {}
        for champ, locked_game in self.get_global_lockouts(target).items():
            unavail[champ] = f"LOCKED_G{locked_game}"
        g = self.game(target)
        for act in g.actions:
            unavail[act.champion] = "BANNED" if act.action == "ban" else f"PICKED_{act.side.upper()}"
        return unavail

    def is_legal_action(self, champion: str, game_number: int | None = None) -> tuple[bool, str]:
        """Validate whether `champion` can be placed in the next draft slot."""
        target = self.active_game if game_number is None else game_number
        g = self.game(target)
        if g.is_complete:
            return False, f"Game {target} draft is already complete (20/20 steps)."
        canon = normalize_champion_name(champion)
        if not canon:
            return False, "Champion name cannot be empty."
        lockouts = self.get_global_lockouts(target)
        if canon in lockouts:
            return False, f"{canon} is globally locked under Hard Fearless rules (picked in Game {lockouts[canon]})."
        for act in g.actions:
            if act.champion == canon:
                verb = "banned" if act.action == "ban" else "picked"
                return False, f"{canon} was already {verb} in Game {target} ({act.slot_code})."
        return True, "OK"

    def legal_champions(
        self,
        universe: Iterable[str] | None = None,
        game_number: int | None = None,
    ) -> list[str]:
        """Return all champions legally available for the next step of `game_number`."""
        pool = list(universe) if universe is not None else all_known_champions()
        unavail = self.get_unavailable_map(game_number)
        seen: set[str] = set()
        result: list[str] = []
        for raw in pool:
            canon = normalize_champion_name(raw)
            if canon and canon not in unavail and canon not in seen:
                seen.add(canon)
                result.append(canon)
        return result

    def apply_action(self, champion: str, game_number: int | None = None) -> DraftAction:
        """Execute the next ban or pick step atomically with undo history."""
        target = self.active_game if game_number is None else game_number
        ok, reason = self.is_legal_action(champion, target)
        if not ok:
            raise DraftRuleError(reason)
        self._push_undo()
        g = self.game(target)
        spec = DRAFT_SEQUENCE[g.current_step_index]
        action = DraftAction(
            step_index=spec.step_index,
            side=spec.side,
            action=spec.action,
            champion=normalize_champion_name(champion),
            phase=spec.phase,
            slot_code=spec.code,
        )
        g.actions.append(action)
        return action

    def swap_sides(self, game_number: int | None = None) -> None:
        """Swap Blue/Red team sides for the given game (undoable)."""
        target = self.active_game if game_number is None else game_number
        self._push_undo()
        g = self.game(target)
        g.blue_team_id, g.red_team_id = g.red_team_id, g.blue_team_id

    def set_active_game(self, game_number: int) -> None:
        if not 1 <= game_number <= 5:
            raise ValueError(f"game_number must be 1..5, got {game_number}")
        if game_number != self.active_game:
            self._push_undo()
            self.active_game = game_number

    def set_winner(self, winner_side: str | None, game_number: int | None = None) -> None:
        if winner_side not in (None, "blue", "red"):
            raise ValueError("winner_side must be 'blue', 'red', or None")
        target = self.active_game if game_number is None else game_number
        self._push_undo()
        self.game(target).winner = winner_side

    def reset_game(self, game_number: int | None = None) -> None:
        target = self.active_game if game_number is None else game_number
        self._push_undo()
        g = self.game(target)
        g.actions.clear()
        g.winner = None

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        self._redo_stack.append(self._snapshot())
        self._restore(self._undo_stack.pop())
        return True

    def redo(self) -> bool:
        if not self._redo_stack:
            return False
        self._undo_stack.append(self._snapshot())
        self._restore(self._redo_stack.pop())
        return True

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_stack)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo_stack)

    def series_score(self) -> dict[str, int]:
        scores = {self.team_a_id: 0, self.team_b_id: 0}
        for g in self.games:
            if g.winner == "blue":
                scores[g.blue_team_id] = scores.get(g.blue_team_id, 0) + 1
            elif g.winner == "red":
                scores[g.red_team_id] = scores.get(g.red_team_id, 0) + 1
        return scores

    def to_dict(self) -> dict[str, Any]:
        lockouts = self.get_global_lockouts(self.active_game)
        return {
            "team_a_id": self.team_a_id,
            "team_b_id": self.team_b_id,
            "active_game": self.active_game,
            "series_score": self.series_score(),
            "can_undo": self.can_undo,
            "can_redo": self.can_redo,
            "global_lockouts": lockouts,
            "global_lockout_count": len(lockouts),
            "games": [g.to_dict() for g in self.games],
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> FearlessSeriesState:
        """Hydrate a BO5 series state from JSON payload (used by stateless HTTP API)."""
        active_game = max(1, min(5, int(payload.get("active_game", 1))))
        blue_id = str(payload.get("blue_team_id") or payload.get("team_a_id") or "team_blue")
        red_id = str(payload.get("red_team_id") or payload.get("team_b_id") or "team_red")

        raw_games = payload.get("games")
        if raw_games:
            games_by_num: dict[int, GameDraftState] = {}
            for idx, item in enumerate(raw_games):
                g_copy = dict(item)
                g_num = int(g_copy.get("game_number", idx + 1))
                g_copy["game_number"] = g_num
                if "blue_team_id" not in g_copy:
                    g_copy["blue_team_id"] = blue_id if g_num % 2 == 1 else red_id
                if "red_team_id" not in g_copy:
                    g_copy["red_team_id"] = red_id if g_num % 2 == 1 else blue_id
                games_by_num[g_num] = GameDraftState.from_dict(g_copy)
            games: list[GameDraftState] = []
            for g_num in range(1, 6):
                if g_num in games_by_num:
                    games.append(games_by_num[g_num])
                else:
                    games.append(
                        GameDraftState(
                            game_number=g_num,
                            blue_team_id=blue_id if g_num % 2 == 1 else red_id,
                            red_team_id=red_id if g_num % 2 == 1 else blue_id,
                        )
                    )
            state = cls(blue_team_id=blue_id, red_team_id=red_id, games=games, active_game=active_game)
        else:
            state = cls(blue_team_id=blue_id, red_team_id=red_id, active_game=active_game)
            # Support simplified payload: prior_games + current_actions
            prior_games = payload.get("prior_games") or []
            for idx, pg in enumerate(prior_games[:4]):
                g_num = int(pg.get("game_number", idx + 1))
                if 1 <= g_num <= 5:
                    pg_copy = dict(pg)
                    pg_copy["game_number"] = g_num
                    pg_copy.setdefault("blue_team_id", state.games[g_num - 1].blue_team_id)
                    pg_copy.setdefault("red_team_id", state.games[g_num - 1].red_team_id)
                    state.games[g_num - 1] = GameDraftState.from_dict(pg_copy)
            curr_actions = payload.get("current_actions") or payload.get("actions") or []
            if curr_actions:
                g_curr = state.games[active_game - 1]
                g_curr.blue_team_id = blue_id
                g_curr.red_team_id = red_id
                g_curr.actions = GameDraftState.from_dict(
                    {
                        "game_number": active_game,
                        "blue_team_id": blue_id,
                        "red_team_id": red_id,
                        "actions": curr_actions,
                    }
                ).actions

        # Ensure explicit active game side override if caller specified blue_team_id / red_team_id
        if payload.get("blue_team_id") and payload.get("red_team_id") and not raw_games:
            state.current_game.blue_team_id = str(payload["blue_team_id"])
            state.current_game.red_team_id = str(payload["red_team_id"])
        return state


# ---------------------------------------------------------------------------
# Tactical Auditors: Role Assignment, Flex Ambiguity, Pool Exhaustion, Comp
# ---------------------------------------------------------------------------


def assign_roles(
    picks: list[str],
    role_champ_weights: Mapping[str, Mapping[str, float]] | None = None,
) -> dict[str, str]:
    """Assign 0..5 picked champions to optimal distinct roles using exact search.

    Returns `{role: champion}` for the assigned slots.
    """
    cleaned = [normalize_champion_name(c) for c in picks if c][:5]
    if not cleaned:
        return {}

    def _pair_score(champ: str, role: str) -> float:
        profile = get_champion_profile(champ)
        base = 0.0
        if role in profile.roles:
            idx = profile.roles.index(role)
            base = 10.0 - idx * 2.5
        else:
            base = -4.0
        if role_champ_weights:
            role_map = role_champ_weights.get(role) or {}
            games = float(role_map.get(champ, 0.0))
            if games > 0:
                base += min(6.0, 2.0 + games * 0.6)
        return base

    best_score = -1e9
    best_assign: dict[str, str] = {}
    for role_perm in itertools.permutations(ROLES, len(cleaned)):
        score = sum(_pair_score(c, r) for c, r in zip(cleaned, role_perm))
        if score > best_score:
            best_score = score
            best_assign = {r: c for c, r in zip(cleaned, role_perm)}
    return best_assign


def analyze_flex_ambiguity(
    picks: list[str],
    role_champ_weights: Mapping[str, Mapping[str, float]] | None = None,
) -> dict[str, Any]:
    """Quantify multi-lane flex ambiguity for a side's current picks.

    A picked champion contributes flex ambiguity when it has >=2 viable roles
    that are NOT yet locked down by single-role picks on the same roster.
    """
    cleaned = [normalize_champion_name(c) for c in picks if c][:5]
    assignment = assign_roles(cleaned, role_champ_weights)
    if not cleaned:
        return {
            "flex_score": 0.0,
            "ambiguous_count": 0,
            "ambiguous_picks": [],
            "assigned_roles": {},
            "summary": "No picks locked yet.",
        }

    # Determine roles firmly claimed by single-role champions
    locked_roles: set[str] = set()
    for champ in cleaned:
        prof = get_champion_profile(champ)
        if len(prof.roles) == 1:
            locked_roles.add(prof.roles[0])

    # If all 5 picks are in, flex ambiguity only matters if >=2 picks can still swap lanes
    ambiguous_picks: list[dict[str, Any]] = []
    for champ in cleaned:
        prof = get_champion_profile(champ)
        viable_roles = list(prof.roles)
        if role_champ_weights:
            for r in ROLES:
                if float((role_champ_weights.get(r) or {}).get(champ, 0.0)) >= 2.0 and r not in viable_roles:
                    viable_roles.append(r)
        if len(cleaned) < 5:
            open_viable = [r for r in viable_roles if r not in locked_roles]
        else:
            # In a full 5-champ draft, check if champion can swap with another picked flex
            open_viable = viable_roles
            if len(viable_roles) >= 2:
                can_swap = False
                for other in cleaned:
                    if other == champ:
                        continue
                    other_prof = get_champion_profile(other)
                    if set(viable_roles) & set(other_prof.roles):
                        can_swap = True
                        break
                if not can_swap:
                    open_viable = [viable_roles[0]]
        if len(open_viable) >= 2:
            ambiguous_picks.append(
                {
                    "champion": champ,
                    "viable_roles": open_viable[:3],
                    "likely_role": next((r for r, c in assignment.items() if c == champ), open_viable[0]),
                }
            )

    flex_score = min(100.0, round(len(ambiguous_picks) * 28.0 + sum(max(0, len(p["viable_roles"]) - 2) * 10.0 for p in ambiguous_picks), 1))
    if not ambiguous_picks:
        summary = "Low flex ambiguity — lane assignments are largely telegraphed."
    else:
        names = ", ".join(f"{p['champion']} ({'/'.join(p['viable_roles'])})" for p in ambiguous_picks[:3])
        summary = f"Active flex ambiguity via {names} hides final lane counter-matchups."

    return {
        "flex_score": flex_score,
        "ambiguous_count": len(ambiguous_picks),
        "ambiguous_picks": ambiguous_picks,
        "assigned_roles": assignment,
        "summary": summary,
    }


def audit_comp_profile(picks: list[str]) -> dict[str, Any]:
    """Audit damage split (AP/AD), Engage, Frontline, and Early/Mid/Late scaling."""
    cleaned = [normalize_champion_name(c) for c in picks if c][:5]
    if not cleaned:
        return {
            "pick_count": 0,
            "ad_count": 0,
            "ap_count": 0,
            "mixed_count": 0,
            "tank_utility_count": 0,
            "ad_pct": 50.0,
            "ap_pct": 50.0,
            "engage_score": 0.0,
            "frontline_score": 0.0,
            "early_power": 0.0,
            "mid_power": 0.0,
            "late_scaling": 0.0,
            "archetype": "Open Draft",
            "warnings": [],
        }

    profiles = [get_champion_profile(c) for c in cleaned]
    ad_weight = 0.0
    ap_weight = 0.0
    ad_count = ap_count = mixed_count = tank_util_count = 0
    for p in profiles:
        if p.damage == "AD":
            ad_count += 1
            ad_weight += 1.0
        elif p.damage == "AP":
            ap_count += 1
            ap_weight += 1.0
        elif p.damage == "MIXED":
            mixed_count += 1
            ad_weight += 0.55
            ap_weight += 0.45
        else:
            tank_util_count += 1
            # Tanks/utility still lean slightly magic damage on abilities
            ap_weight += 0.25
            ad_weight += 0.10

    total_dmg = max(0.01, ad_weight + ap_weight)
    ad_pct = round(100.0 * ad_weight / total_dmg, 1)
    ap_pct = round(100.0 - ad_pct, 1)

    n = len(profiles)
    # Engage and frontline care about both average and top-2 anchors
    engage_vals = sorted((p.engage for p in profiles), reverse=True)
    front_vals = sorted((p.frontline for p in profiles), reverse=True)
    engage_raw = 0.60 * (sum(engage_vals[:2]) / min(2, n)) + 0.40 * (sum(engage_vals) / n)
    front_raw = 0.65 * (sum(front_vals[:2]) / min(2, n)) + 0.35 * (sum(front_vals) / n)

    engage_score = round(min(100.0, engage_raw * 100.0), 1)
    frontline_score = round(min(100.0, front_raw * 100.0), 1)
    early_power = round(sum(p.early for p in profiles) / n * 100.0, 1)
    mid_power = round(sum(p.mid for p in profiles) / n * 100.0, 1)
    late_scaling = round(sum(p.late for p in profiles) / n * 100.0, 1)

    # Identify comp identity
    if engage_score >= 76.0 and frontline_score >= 68.0:
        archetype = "Hard Engage / Teamfight"
    elif early_power >= 75.0 and early_power >= late_scaling + 6.0:
        archetype = "Early Tempo / Skirmish"
    elif late_scaling >= 79.0 and late_scaling >= early_power + 6.0:
        archetype = "Late-Game Scaling"
    elif engage_score >= 72.0:
        archetype = "Pick / Dive Comp"
    else:
        archetype = "Balanced Front-to-Back"

    warnings: list[str] = []
    if n >= 3:
        if ad_pct >= 80.0:
            warnings.append(f"Heavy AD skew ({ad_pct:.0f}% AD) — opponent Steelcaps/armor stacking gets high value.")
        elif ap_pct >= 80.0:
            warnings.append(f"Heavy AP skew ({ap_pct:.0f}% AP) — vulnerable to Force of Nature / Kaenic Rookern.")
    if n >= 4:
        if frontline_score < 48.0:
            warnings.append("Thin frontline — lacks durable tank/bruiser soak for neutral objective setups.")
        if engage_score < 52.0:
            warnings.append("Low hard-engage reliability — must rely on poke, vision traps, or counter-engage.")
    if n == 5 and late_scaling < 64.0 and early_power < 70.0:
        warnings.append("Flat power curve — neither early-dominant nor strong late scaling.")

    return {
        "pick_count": n,
        "ad_count": ad_count,
        "ap_count": ap_count,
        "mixed_count": mixed_count,
        "tank_utility_count": tank_util_count,
        "ad_pct": ad_pct,
        "ap_pct": ap_pct,
        "engage_score": engage_score,
        "frontline_score": frontline_score,
        "early_power": early_power,
        "mid_power": mid_power,
        "late_scaling": late_scaling,
        "archetype": archetype,
        "warnings": warnings,
    }


def _default_meta_pool_for_role(role: str) -> list[dict[str, Any]]:
    """Fallback pro meta pool when a team has sparse data in a specific role."""
    fallback_by_role: dict[str, list[str]] = {
        "TOP": ["K'Sante", "Rumble", "Renekton", "Gnar", "Ambessa", "Jax", "Jayce", "Ornn"],
        "JGL": ["Sejuani", "Vi", "Maokai", "Skarner", "Xin Zhao", "Viego", "Jarvan IV", "Wukong"],
        "MID": ["Azir", "Orianna", "Aurora", "Taliyah", "Ahri", "Corki", "Sylas", "Yone"],
        "BOT": ["Varus", "Kai'Sa", "Ezreal", "Ashe", "Kalista", "Jhin", "Xayah", "Corki"],
        "SUP": ["Rell", "Nautilus", "Rakan", "Alistar", "Leona", "Poppy", "Braum", "Renata Glasc"],
    }
    return [
        {"champion": c, "games": 2, "wins": 1, "win_rate": 0.50, "source": "meta_fallback"}
        for c in fallback_by_role.get(role, [])
    ]


def analyze_pool_exhaustion(
    team_role_pools: Mapping[str, list[Mapping[str, Any]]],
    unavailable_map: Mapping[str, str],
    team_picks_this_game: list[str],
    team_name: str = "Team",
    player_names: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Compute per-lane Fearless pool exhaustion % and pinch-trap alerts.

    `team_role_pools` maps role (`TOP/JGL/MID/BOT/SUP`) -> list of dicts containing
    at least `champion` and `games` (plus optional `wins`, `win_rate`).
    """
    assigned_now = assign_roles(
        team_picks_this_game,
        role_champ_weights={
            r: {normalize_champion_name(str(item.get("champion", ""))): float(item.get("games", 1)) for item in entries}
            for r, entries in team_role_pools.items()
        },
    )

    roles_report: list[dict[str, Any]] = []
    pinch_alerts: list[dict[str, Any]] = []
    total_proven = 0
    total_locked = 0

    for role in ROLES:
        raw_entries = list(team_role_pools.get(role) or [])
        if not raw_entries:
            raw_entries = _default_meta_pool_for_role(role)

        # Deduplicate & normalize
        dedup: dict[str, dict[str, Any]] = {}
        for item in raw_entries:
            champ = normalize_champion_name(str(item.get("champion", "")))
            if not champ:
                continue
            games = int(item.get("games", 1))
            wins = int(item.get("wins", round(games * float(item.get("win_rate", 0.5)))))
            if champ not in dedup or games > dedup[champ]["games"]:
                dedup[champ] = {
                    "champion": champ,
                    "games": games,
                    "wins": wins,
                    "win_rate": round(wins / max(1, games), 3),
                }

        sorted_pool = sorted(dedup.values(), key=lambda x: (-x["games"], -x["win_rate"], x["champion"]))
        # Consider top 10 proven picks as the active competitive comfort pool
        comfort_pool = sorted_pool[:10]
        proven_count = len(comfort_pool)

        picked_champ = assigned_now.get(role)
        role_filled = picked_champ is not None

        locked_entries: list[dict[str, Any]] = []
        remaining_entries: list[dict[str, Any]] = []
        for entry in comfort_pool:
            c = entry["champion"]
            if c == picked_champ:
                continue
            if c in unavailable_map:
                locked_entries.append({**entry, "reason": unavailable_map[c]})
            else:
                remaining_entries.append(entry)

        locked_count = len(locked_entries)
        remaining_count = len(remaining_entries)
        exhaustion_pct = round(100.0 * locked_count / max(1, proven_count), 1)

        total_proven += proven_count
        total_locked += locked_count

        if role_filled:
            pinch_risk = False
            pinch_severity = "FILLED"
        elif remaining_count <= 1:
            pinch_risk = True
            pinch_severity = "CRITICAL"
        elif remaining_count == 2:
            pinch_risk = True
            pinch_severity = "HIGH"
        elif remaining_count == 3 and exhaustion_pct >= 40.0:
            pinch_risk = False
            pinch_severity = "MODERATE"
        else:
            pinch_risk = False
            pinch_severity = "LOW"

        player_label = (player_names or {}).get(role) or f"{team_name} {role}"
        role_row = {
            "role": role,
            "player": player_label,
            "role_filled": role_filled,
            "picked_champion": picked_champ,
            "proven_pool_size": proven_count,
            "locked_count": locked_count,
            "remaining_count": remaining_count,
            "exhaustion_pct": exhaustion_pct,
            "pinch_risk": pinch_risk,
            "pinch_severity": pinch_severity,
            "remaining_top": remaining_entries[:5],
            "locked_champions": [e["champion"] for e in locked_entries],
        }
        roles_report.append(role_row)

        if pinch_risk:
            rem_names = ", ".join(e["champion"] for e in remaining_entries) or "NONE"
            pinch_alerts.append(
                {
                    "team": team_name,
                    "role": role,
                    "player": player_label,
                    "severity": pinch_severity,
                    "remaining_count": remaining_count,
                    "exhaustion_pct": exhaustion_pct,
                    "remaining_champions": [e["champion"] for e in remaining_entries],
                    "message": (
                        f"{player_label} ({role}) squeezed to {remaining_count} proven pick(s) "
                        f"({rem_names}) — {exhaustion_pct:.0f}% pool exhausted."
                    ),
                }
            )

    overall_exhaustion = round(100.0 * total_locked / max(1, total_proven), 1)
    return {
        "team": team_name,
        "overall_exhaustion_pct": overall_exhaustion,
        "pinch_count": len(pinch_alerts),
        "roles": roles_report,
        "pinch_alerts": pinch_alerts,
    }
