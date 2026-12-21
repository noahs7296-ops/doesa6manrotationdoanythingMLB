"""Step 1: per-pitcher baselines and rest slopes -> pitcher_data.json  (site constant: D)

* Baseline per start for each stat, shrunk toward the league mean (SHRINK_K pseudo-starts).
* League-wide within-pitcher rest slope per stat (each pitcher compared with himself), for
  days of rest (capped 4-10) and games of rest (capped 3-9).
* Per-pitcher slopes, shrunk toward the league slope using a DerSimonian-Laird heterogeneity estimate.
  NOTE: audit_projections.py shows these per-pitcher slopes do not repeat across halves of a season,
  so treat them as mostly noise.
"""
import json
import numpy as np
import pandas as pd
from config import *


def league_slopes(d, col):
    out = {}
    for k, c in STATS.items():
        yd = d[c] - d.groupby("player_id")[c].transform("mean")
        xd = d[col] - d.groupby("player_id")[col].transform("mean")
        m = xd.notna() & yd.notna()
        sxx = (xd[m] ** 2).sum()
        b = (xd[m] * yd[m]).sum() / sxx
        resid = yd[m] - b * xd[m]
        se = np.sqrt((resid ** 2).sum() / (m.sum() - d.player_id.nunique() - 1) / sxx)
        out[k] = [round(b, 4), round(se, 4)]
    return out


def pitcher_slopes(d, col, league):
    """Shrunk per-pitcher slope for every stat -> {stat: {player_id: slope}}."""
    res = {}
    for k, c in STATS.items():
        rows = []
        for pid, x in d.groupby("player_id"):
            xx = x[col] - x[col].mean()
            sxx = (xx ** 2).sum()
            if len(x) < 6 or sxx < 4:                       # too little rest variation: use league slope
                rows.append((pid, np.nan, np.nan, len(x)))
                continue
            rows.append((pid, (xx * (x[c] - x[c].mean())).sum() / sxx, sxx, len(x)))
        t = pd.DataFrame(rows, columns=["pid", "b", "sxx", "n"]).set_index("pid")
        ok = t.b.notna()
        yd = d[c] - d.groupby("player_id")[c].transform("mean")
        xd = d[col] - d.groupby("player_id")[col].transform("mean")
        bg = league[k][0]
        s2 = ((yd - bg * xd) ** 2).sum() / (len(d) - d.player_id.nunique() - 1)   # pooled residual variance
        v = s2 / t.sxx[ok]
        w = 1 / v
        bw = (w * t.b[ok]).sum() / w.sum()
        Q = (w * (t.b[ok] - bw) ** 2).sum()
        df = ok.sum() - 1
        tau2 = max(0, (Q - df) / (w.sum() - (w ** 2).sum() / w.sum()))
        print(f"  {col}/{k}: Q/df={Q / df:.2f}, between-pitcher SD={np.sqrt(tau2):.3f}")
        sh = {}
        for pid in t.index:
            if not ok[pid]:
                sh[pid] = round(bg, 4)
                continue
            wt = tau2 / (tau2 + s2 / t.sxx[pid])
            sh[pid] = round(wt * t.b[pid] + (1 - wt) * bg, 4)
        res[k] = sh
    return res


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    g = load_gamelogs()
    d = g.dropna(subset=["days_rest", "games_rest"]).copy()
    d["dr"] = d.days_rest.clip(4, 10)
    d["gr"] = d.games_rest.clip(3, 9)
    slopes = {"d": league_slopes(d, "dr"), "g": league_slopes(d, "gr")}
    print("per-pitcher slope heterogeneity:")
    sd_, sg_ = pitcher_slopes(d, "dr", slopes["d"]), pitcher_slopes(d, "gr", slopes["g"])

    lg = {k: g[c].mean() for k, c in STATS.items()}
    lsd = {k: g[c].std() for k, c in STATS.items()}
    P = []
    for pid, x in g.groupby("player_id"):
        n, xd = len(x), d[d.player_id == pid]
        o = {"n": n, "name": x.player_name.iloc[0], "team": x.team.iloc[-1],
             "dD": round(xd.dr.mean(), 2), "dG": round(xd.gr.mean(), 2), "s": {}}
        for k, c in STATS.items():
            mu = (n * x[c].mean() + SHRINK_K * lg[k]) / (n + SHRINK_K)
            sd = (n * x[c].std() + SHRINK_K * lsd[k]) / (n + SHRINK_K)
            o["s"][k] = [round(mu, 3), round(sd, 3)]
        o["sd_"] = {k: sd_[k][pid] for k in STATS}
        o["sg_"] = {k: sg_[k][pid] for k in STATS}
        P.append(o)
    P.sort(key=lambda o: o["name"])
    cnt = lambda s: {str(int(k)): int(v) for k, v in s.value_counts().sort_index().items()}
    data = {"p": P, "sl": slopes, "cd": cnt(d.days_rest.clip(4, 10)), "cg": cnt(d.games_rest.clip(3, 9)), "N": len(d)}
    json.dump(data, open(OUT_DIR / "pitcher_data.json", "w"), separators=(",", ":"))
    print(f"wrote pitcher_data.json ({len(P)} pitchers, {len(d)} starts with rest data)")


if __name__ == "__main__":
    main()
