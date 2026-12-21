"""Shared paths, constants and loaders for the backend pipeline.

Put the input CSVs in DATA_DIR (default: ./data/raw next to this folder) or set the
environment variables DATA_DIR / OUT_DIR to point elsewhere.
"""
import os
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data" / "raw"))
OUT_DIR = Path(os.environ.get("OUT_DIR", ROOT / "build"))

# Input files. Edit these names if yours differ.
GAMELOGS = DATA_DIR / "26gamelogs.csv"                # one row per start
STARTERS = DATA_DIR / "aggregatedstarterstats.csv"    # one row per pitcher (season totals + rotation type)
MOVEMENT = DATA_DIR / "pitch_movement.csv"            # Savant pitch movement leaderboard, ALL pitch types
TEAM_LVS = DATA_DIR / "teamlongvsshort.csv"           # team results for long vs short rotations

# Short stat key -> game-log column. ORD fixes the stat order used by the site.
STATS = {"ip": "ip", "pit": "pitchesThrown", "h": "hits", "er": "earnedRuns",
         "bb": "baseOnBalls", "k": "strikeOuts", "hr": "homeRuns"}
ORD = list(STATS)
SHRINK_K = 10      # pseudo-starts of league average blended into each pitcher's mean
N_COMPS = 7        # comps per group (other rotation type / own rotation type)


def load_gamelogs() -> pd.DataFrame:
    g = pd.read_csv(GAMELOGS)
    g["pitchesThrown"] = pd.to_numeric(g["pitchesThrown"], errors="coerce")  # file has '-.--' placeholders
    g["ip"] = g["outs"] / 3
    return g


def load_starters() -> pd.DataFrame:
    return pd.read_csv(STARTERS)
