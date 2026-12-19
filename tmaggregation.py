# %%
import pandas as pd

gamelogs = pd.read_csv('26gamelogs.csv')

tmrest = gamelogs.groupby('team').agg({'days_rest': 'mean', 'games_rest': 'mean'}).reset_index()

tmrest["long/short"] = tmrest["games_rest"].apply(lambda x: "Long" if x > 5.34 else "Short")


mlb_2026_records = {
    # American League East
    "TB": {"wins": 98, "losses": 64},
    "NYY": {"wins": 93, "losses": 68},
    "BOS": {"wins": 87, "losses": 75},
    "BAL": {"wins": 79, "losses": 82},
    "TOR": {"wins": 79, "losses": 83},
    # American League Central
    "CLE": {"wins": 85, "losses": 77},
    "CWS": {"wins": 84, "losses": 78},
    "MIN": {"wins": 77, "losses": 85},
    "DET": {"wins": 76, "losses": 86},
    "KC": {"wins": 69, "losses": 93},
    # American League West
    "HOU": {"wins": 81, "losses": 81},
    "TEX": {"wins": 80, "losses": 82},
    "SEA": {"wins": 76, "losses": 86},
    "ATH": {"wins": 64, "losses": 98},
    "LAA": {"wins": 62, "losses": 100},
    # National League East
    "ATL": {"wins": 94, "losses": 68},
    "PHI": {"wins": 88, "losses": 74},
    "MIA": {"wins": 80, "losses": 82},
    "WSH": {"wins": 77, "losses": 85},
    "NYM": {"wins": 74, "losses": 88},
    # National League Central
    "MIL": {"wins": 103, "losses": 59},
    "CHC": {"wins": 89, "losses": 73},
    "PIT": {"wins": 82, "losses": 80},
    "STL": {"wins": 77, "losses": 85},
    "CIN": {"wins": 75, "losses": 87},
    # National League West
    "LAD": {"wins": 100, "losses": 62},
    "SD": {"wins": 91, "losses": 71},
    "AZ": {"wins": 86, "losses": 76},
    "SF": {"wins": 65, "losses": 97},
    "COL": {"wins": 58, "losses": 104},
}

mlb_2026_records_df = pd.DataFrame.from_dict(mlb_2026_records, orient='index').reset_index()
mlb_2026_records_df.rename(columns={'index': 'team'}, inplace=True)

tmrest_records = pd.merge(tmrest, mlb_2026_records_df, on='team', how='left')
tmrest_records["win_pct"] = tmrest_records["wins"] / (tmrest_records["wins"] + tmrest_records["losses"])
tmrest_records = tmrest_records[[ 'team', 'wins', 'losses', 'win_pct', 'days_rest', 'games_rest', 'long/short']]
tmrest_records["long?"] = tmrest_records["long/short"].apply(lambda x: True if x == "Long" else False)
print(tmrest_records)

from pathlib import Path
output_dir = Path.cwd()
output_dir.mkdir(exist_ok=True)
tmrest_records.to_csv(output_dir / "26tmrest_and_records.csv", index=False)



