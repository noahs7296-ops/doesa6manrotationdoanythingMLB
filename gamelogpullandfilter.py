# %%
%pip install pybaseball pandas

# %%
import time
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

SEASON = 2026  # Change to any target MLB season

# Assembled from parts so the subdomain ("statsapi") and "/api/v1" path aren't stripped
SUBDOMAIN = "statsapi"
DOMAIN = "mlb.com"
API_PATH = "api/v1"
BASE_URL = f"https://{SUBDOMAIN}.{DOMAIN}/{API_PATH}"

session = requests.Session()
retries = Retry(total=5, backoff_factor=0.5, status_forcelist=[429, 500, 502, 503, 504])
session.mount("https://", HTTPAdapter(max_retries=retries))
session.headers.update({"User-Agent": "Mozilla/5.0"})

# 1. Fetch all MLB teams (sportId=1)
teams_res = session.get(
    f"{BASE_URL}/teams",
    params={"sportId": 1, "season": SEASON},
    timeout=30,
)
teams_res.raise_for_status()
teams_resp = teams_res.json()

mlb_teams = {
    t["id"]: t["abbreviation"]
    for t in teams_resp.get("teams", [])
    if t.get("active", True)
}

# 2. Fetch the entire MLB regular season schedule once
sched_res = session.get(
    f"{BASE_URL}/schedule",
    params={
        "sportId": 1,
        "season": SEASON,
        "gameType": "R",
    },
    timeout=30,
)
sched_res.raise_for_status()
sched_resp = sched_res.json()

unique_games = {}
for date_block in sched_resp.get("dates", []):
    for game in date_block.get("games", []):
        if game["status"]["abstractGameState"] == "Final":
            unique_games[game["gamePk"]] = game["officialDate"]

print(f"Found {len(mlb_teams)} teams and {len(unique_games)} completed regular season games.")

# 3. Iterate over every unique game once and extract both teams' pitchers
rows = []
for i, (game_pk, game_date) in enumerate(unique_games.items(), start=1):
    box_res = session.get(f"{BASE_URL}/game/{game_pk}/boxscore", timeout=30)
    box_res.raise_for_status()
    box = box_res.json()

    for side in ("home", "away"):
        team_block = box["teams"][side]
        team_id = team_block["team"]["id"]

        if team_id not in mlb_teams:
            continue

        opp_side = "away" if side == "home" else "home"
        opp_team_id = box["teams"][opp_side]["team"]["id"]
        players = team_block.get("players", {})

        for appearance_order, pitcher_id in enumerate(team_block.get("pitchers", []), start=1):
            p_data = players.get(f"ID{pitcher_id}", {})
            stats = p_data.get("stats", {}).get("pitching", {})

            rows.append({
                "season": SEASON,
                "game_pk": game_pk,
                "game_date": game_date,
                "team_id": team_id,
                "team": mlb_teams[team_id],
                "opponent_id": opp_team_id,
                "opponent": mlb_teams.get(opp_team_id, box["teams"][opp_side]["team"]["name"]),
                "home_away": side,
                "appearance_order": appearance_order,
                "is_starter": appearance_order == 1,
                "player_id": pitcher_id,
                "player_name": p_data.get("person", {}).get("fullName"),
                **stats,
            })

    if i % 100 == 0:
        print(f"Processed {i}/{len(unique_games)} games...")
    time.sleep(0.05)

all_pitching_df = pd.DataFrame(rows)
print(f"Total pitching appearances: {len(all_pitching_df)}")


# %%
all_pitching_df = all_pitching_df.drop_duplicates(subset=["game_pk", "team_id", "player_id"], keep="first").reset_index(drop=True)

sample = pd.read_csv("playersamplelist.csv")
all_pitching_df = all_pitching_df[all_pitching_df["player_id"].isin(sample["mlbID"])].reset_index(drop=True).sort_values(by=["player_name", "game_date"]).reset_index(drop=True)
all_pitching_df = all_pitching_df[all_pitching_df["is_starter"] == True]
all_pitching_df = all_pitching_df.drop(columns=["team_id", "opponent_id", "appearance_order", "is_starter", "note", "summary", 'gamesPlayed', 'gamesStarted',
       'flyOuts', 'groundOuts', 'airOuts', 'intentionalWalks', 'caughtStealing', 'stolenBases', 'stolenBasePercentage', 'saves', 'saveOpportunities', 'holds', 'blownSaves', 'gamesPitched', 'completeGames','hitBatsmen', 'balks', 'wildPitches', 'pickoffs', 'rbi',
       'gamesFinished', 'shutouts', 'inheritedRunners', 'inheritedRunnersScored', 'catchersInterference', 'sacBunts', 'sacFlies', 'passedBall', 'popOuts', 'lineOuts'])
print(all_pitching_df.head())



# %%
from pathlib import Path
output_dir = Path.cwd()
output_dir.mkdir(exist_ok=True)
all_pitching_df.to_csv(output_dir / "26gamelogs.csv", index=False)


