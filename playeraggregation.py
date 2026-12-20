# %%
import pandas as pd

gamelogs = pd.read_csv('26gamelogs.csv')

playergroup = gamelogs.groupby(['player_id', 'player_name'], as_index=False).agg(
    totalOuts = ('outs', 'sum'),
    totalWins = ('wins', 'sum'),
    totalLosses = ('losses', 'sum'),
    totalStrikeouts = ('strikeOuts', 'sum'),
    totalWalks = ('baseOnBalls', 'sum'),
    totalHits = ('hits', 'sum'),
    totalHRS = ('homeRuns', 'sum'),
    totalER = ('earnedRuns', 'sum'),
    totalPitches = ('numberOfPitches', 'sum'),
    totalStrikes = ('strikes', 'sum'),
    totalABS = ('atBats', 'sum'),
    totalHBP = ('hitByPitch', 'sum'),
    totalBF = ('battersFaced', 'sum'),
    totalDoubles = ('doubles', 'sum'),
    totalTriples = ('triples', 'sum'),
    avg_days_rest = ('days_rest', 'mean'),
    avg_games_rest = ('games_rest', 'mean')
)
playergroup = playergroup.sort_values('player_name', ascending=True).reset_index(drop=True)

# %%
playergroup['inningsUnformatted'] = playergroup['totalOuts'] / 3
playergroup['totalInnings'] = playergroup['totalOuts'] // 3 + (playergroup['totalOuts'] % 3) / 10

playergroup['k/bb'] = playergroup['totalStrikeouts'] / playergroup['totalWalks']

playergroup["ERA"] = (playergroup['totalER'] / playergroup['inningsUnformatted']) * 9
playergroup['WHIP'] = (playergroup['totalHits'] + playergroup['totalWalks']) / playergroup['inningsUnformatted']

playergroup['pitchesPerInning'] = playergroup['totalPitches'] / playergroup['inningsUnformatted']
playergroup['strike_pct'] = playergroup['totalStrikes'] / playergroup['totalPitches']

playergroup['strikeouts/9'] = (playergroup['totalStrikeouts'] / playergroup['inningsUnformatted']) * 9
playergroup['walks/9'] = (playergroup['totalWalks'] / playergroup['inningsUnformatted']) * 9
playergroup['hits/9'] = (playergroup['totalHits'] / playergroup['inningsUnformatted']) * 9
playergroup['HRs/9'] = (playergroup['totalHRS'] / playergroup['inningsUnformatted']) * 9

playergroup['BA_against'] = playergroup['totalHits'] / playergroup['totalABS']
playergroup['OBP_against'] = (playergroup['totalHits'] + playergroup['totalWalks'] + playergroup['totalHBP']) / playergroup['totalBF']
playergroup['SLG_against'] = ((playergroup['totalHits'] - playergroup['totalDoubles'] - playergroup['totalTriples'] - playergroup['totalHRS']) + 2*playergroup['totalDoubles'] + 3*playergroup['totalTriples'] + 4*playergroup['totalHRS']) / playergroup['totalABS']

# %%
playergroup = playergroup[['player_id', 'player_name', 'inningsUnformatted', 'totalInnings', 'totalWins', 'totalLosses', 'totalStrikeouts', 'totalWalks', 'k/bb', 'ERA', 'WHIP', 'totalHits', 'totalHRS', 'totalPitches', 'pitchesPerInning', 'strike_pct', 'strikeouts/9', 'walks/9', 'hits/9', 'HRs/9', 'BA_against', 'OBP_against', 'SLG_against', 'avg_days_rest', 'avg_games_rest']]


playergroup = playergroup.merge(gamelogs[['player_id', 'player_name', 'team']], on=['player_name', 'player_id'], how='inner').drop_duplicates()
playergroup = playergroup[['player_id', 'player_name', 'team', 'inningsUnformatted', 'totalInnings', 'totalWins', 'totalLosses', 'totalStrikeouts', 'totalWalks', 'k/bb', 'ERA', 'WHIP', 'totalHits', 'totalHRS', 'totalPitches', 'pitchesPerInning', 'strike_pct', 'strikeouts/9', 'walks/9', 'hits/9', 'HRs/9', 'BA_against', 'OBP_against', 'SLG_against', 'avg_days_rest', 'avg_games_rest']]
output_dir = Path.cwd()
output_dir.mkdir(exist_ok=True)
playergroup.to_csv(output_dir / "aggregatedstarterstats.csv", index=False)


