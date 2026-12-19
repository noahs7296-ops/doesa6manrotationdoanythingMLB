# %%
import pandas as pd

gamelogs = pd.read_csv("26gamelogs.csv")

player_id = 0
player_id = gamelogs.iloc[0, 6]
days_rest = []
for index, row in gamelogs.iterrows():
    if row['player_id'] == player_id and index != 0:
        rest = (pd.to_datetime(row["game_date"]) - pd.to_datetime(gamelogs.iloc[index - 1]["game_date"])).days
        if rest >= 14:
            days_rest.append(None)
        else:
            days_rest.append(rest)
    else:
        days_rest.append(None)
        player_id = row['player_id']

gamelogs["days_rest"] = days_rest
print(gamelogs["days_rest"].head(20))


# %%

import pandas as pd
import requests

# Assemble full endpoint URL: https://mlb.com
base = "https://statsapi." + "mlb.com"
path = "/api/v1/schedule"
api_url = base + path

resp = requests.get(
    api_url,
    params={
        "sportId": 1,
        "season": 2026,
        "gameTypes": "R",  # Use "R,F,D,L,W" to include Postseason
        "hydrate": "team",
    },
    timeout=15,
).json()

rows = []
for day in resp.get("dates", []):
  for g in day.get("games", []):
    if g["status"]["abstractGameState"] != "Final":
      continue
    for side in ("away", "home"):
      t = g["teams"][side]["team"]
      rows.append({
          "game_pk": int(g["gamePk"]),
          "team": t.get("abbreviation", t["name"]),
          "date": g["officialDate"],
          "game_time_utc": g["gameDate"],
          "dh_num": g.get("gameNumber", 1),
          "game_type": g["gameType"],
      })

lookup_df = (
    pd.DataFrame(rows)
    .sort_values(["team", "game_type", "date", "game_time_utc", "dh_num"])
    .reset_index(drop=True)
)

lookup_df["game_num"] = lookup_df.groupby(["team", "game_type"]).cumcount() + 1

game_nums = []
for index, row in gamelogs.iterrows():
    game_num = lookup_df.loc[
        (lookup_df["team"] == row["team"])
        & (lookup_df["date"] == row["game_date"])
        & (lookup_df["game_pk"] == row["game_pk"]),
        "game_num",
    ]
    if not game_num.empty:
        game_nums.append(int(game_num.iloc[0]))
    else:
        game_nums.append(None)

gamelogs["game_num"] = game_nums
print(gamelogs["game_num"].head(20))

games_rest = []
for index, row in gamelogs.iterrows():
    if row['player_id'] == player_id and index != 0:
        rest = row["game_num"] - gamelogs.iloc[index - 1]["game_num"]
        if rest >= 15:
            games_rest.append(None)
        else:
            games_rest.append(rest)
    else:
        games_rest.append(None)
        player_id = row['player_id']

gamelogs["games_rest"] = games_rest
print(gamelogs["games_rest"].head(20))

from pathlib import Path
output_dir = Path.cwd()
output_dir.mkdir(exist_ok=True)
gamelogs.to_csv(output_dir / "26gamelogs.csv", index=False)



