"""Step 3: team dashboard and league comparison data.

Outputs (in OUT_DIR):
  team_data.json    site constant T  (league line, long/short team results, per-team line + starters)
  league_data.json  site constant LD (long vs short comparison table with gaps in standard errors)

Only starters present in the game logs are covered, so each team covers part of its schedule.
"""
import json
from math import sqrt
import numpy as np
import pandas as pd
from config import *

BUCKETS = lambda d: [int((d <= 4).sum()), int((d == 5).sum()), int((d == 6).sum()), int((d == 7).sum()), int((d >= 8).sum())]
TEAM_WIN_SD = 11   # ASSUMPTION: spread of team wins across 30 teams (not computable from the provided files)


def profile(x):
    dr = x.days_rest.dropna()
    n, ip = len(x), x.ip.sum()
    return {"st": n, "ip": round(ip / n, 2), "pit": round(x.pitchesThrown.mean(), 1),
            "era": round(x.earnedRuns.sum() / ip * 9, 2), "k9": round(x.strikeOuts.sum() / ip * 9, 2),
            "bb9": round(x.baseOnBalls.sum() / ip * 9, 2), "rest": round(dr.mean(), 2),
            "b": [round(v / len(dr), 3) for v in BUCKETS(dr)]}


def team_data(g, a, tl):
    rt = a.groupby("team").tmrotationlength.agg(lambda x: x.mode()[0])
    T = {"lg": profile(g),
         "ty": {r["long/short"]: {"w": round(r.wins, 1), "wp": round(r.win_pct, 3), "rest": round(r.days_rest, 2)}
                for _, r in tl.iterrows()},
         "teams": {}}
    for t, x in g.groupby("team"):
        o = profile(x)
        o["rot"] = rt.get(t, "?")
        ps = []
        for pid, y in x.groupby("player_id"):
            ip = y.ip.sum()
            ps.append([y.player_name.iloc[0], len(y), round(ip / len(y), 2), round(y.earnedRuns.sum() / ip * 9, 2),
                       round(y.strikeOuts.sum() / ip * 9, 2),
                       round(y.days_rest.dropna().mean(), 2) if y.days_rest.notna().any() else None])
        ps.sort(key=lambda r: -r[1])
        o["p"] = ps
        T["teams"][t] = o
    return T, rt


def league_data(a, tl, rt):
    metrics = [("ERA", "ERA", 2), ("WHIP", "WHIP", 2), ("K/9", "strikeouts/9", 2), ("BB/9", "walks/9", 2),
               ("H/9", "hits/9", 2), ("HR/9", "HRs/9", 2), ("BA against", "BA_against", 3),
               ("OBP against", "OBP_against", 3), ("SLG against", "SLG_against", 3),
               ("Pitches per inning", "pitchesPerInning", 1), ("Strike %", "strike_pct", 3),
               ("Innings per starter", "totalInnings", 1), ("Days of rest", "avg_days_rest", 2)]
    m = []
    for lab, c, d in metrics:                      # pitcher-level gaps; t = gap in standard errors (Welch)
        L, S = a[a.rotationlength == "Long"][c], a[a.rotationlength == "Short"][c]
        t = (L.mean() - S.mean()) / sqrt(L.var() / len(L) + S.var() / len(S))
        m.append([lab, round(L.mean(), 4), round(S.mean(), 4), round(t, 2), d])
    L, S = tl[tl["long/short"] == "Long"].iloc[0], tl[tl["long/short"] == "Short"].iloc[0]
    nL, nS = int((rt == "Long").sum()), int((rt == "Short").sum())
    tt = f"{(L.wins - S.wins) / (TEAM_WIN_SD * sqrt(1 / nL + 1 / nS)):.1f}*"   # asterisk = assumed SD, see TEAM_WIN_SD
    tm = [["Win %", round(L.win_pct, 3), round(S.win_pct, 3), tt, 3],
          ["Wins", round(L.wins, 1), round(S.wins, 1), tt, 1],
          ["Days of rest (team)", round(L.days_rest, 2), round(S.days_rest, 2), "", 2]]
    return {"m": m, "tm": tm, "n": [int((a.rotationlength == "Long").sum()), int((a.rotationlength == "Short").sum())]}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    g, a, tl = load_gamelogs(), load_starters(), pd.read_csv(TEAM_LVS)
    T, rt = team_data(g, a, tl)
    json.dump(T, open(OUT_DIR / "team_data.json", "w"), separators=(",", ":"))
    json.dump(league_data(a, tl, rt), open(OUT_DIR / "league_data.json", "w"), separators=(",", ":"))
    print(f"wrote team_data.json ({len(T['teams'])} teams) and league_data.json")


if __name__ == "__main__":
    main()
