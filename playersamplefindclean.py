# %%
%pip install pybaseball pandas

# %%
from pybaseball import cache, pitching_stats_bref
import pandas as pd
from pathlib import Path
import unicodedata

cache.enable()
df = pd.DataFrame(pitching_stats_bref(2026))
df = df.drop(columns=['Age', '#days', 'SV', 'IBB', 'SF', 'SB', 'CS', 'PO'])
print(df.columns)
df['Lg'] = df['Lev'].str[4:]
df = df.drop(columns=['Lev'])
df = df[['Name', 'Tm', 'Lg', 'G', 'GS', 'mlbID']]
df = df[df['GS'] >= 9]
df = df[~df['Tm'].str.contains(',')]
df = df[df['GS'] / df['G'] >= 0.3333]
df = df[['Name', 'Tm', 'Lg', 'mlbID']]

df = df.reset_index(drop=True)

for idx, row in df[df["Tm"] == "New York"].iterrows():
    if row["Lg"] == "AL":
        df.loc[idx, "Tm"] = "NY Yankees"
    elif row["Lg"] == "NL":
        df.loc[idx, "Tm"] = "NY Mets"

for idx, row in df[df["Tm"] == "Los Angeles"].iterrows():
    if row["Lg"] == "AL":
        df.loc[idx, "Tm"] = "LA Angels"
    elif row["Lg"] == "NL":
        df.loc[idx, "Tm"] = "LA Dodgers"

for idx, row in df[df["Tm"] == "Chicago"].iterrows():
    if row["Lg"] == "AL":
        df.loc[idx, "Tm"] = "CHI White Sox"
    elif row["Lg"] == "NL":
        df.loc[idx, "Tm"] = "CHI Cubs"

for idx, row in df[df["Name"].str.contains("\\\\")].iterrows():
    df.loc[idx, "Name"] = row["Name"].encode('latin-1').decode('unicode_escape').encode('latin-1').decode('utf-8')
print(df)

output_dir = Path.cwd()
output_dir.mkdir(exist_ok=True)
df.to_csv(output_dir / "playersamplelist.csv", index=False)


tmlist = df['Tm'].unique().tolist()

for tm in tmlist:
    print(tm, ": ", len(df[df['Tm'] == tm]), " players")




