"""Sanity checks on the projections. Run after steps 1-3:  python audit_projections.py

1. Size/coherence of the per-pitcher rest adjustments.
2. Split-half reliability: does a pitcher's rest slope from odd starts match his slope from even starts?
3. Out-of-sample accuracy: do rest slopes (league or per-pitcher) improve predictions of held-out starts?
4. Do the closest pitch-mix comps predict a pitcher's own line, and are the rotation shifts bigger than noise?
"""
import json
import numpy as np
import pandas as pd
from config import *

AUDIT = ["ip", "pit", "er", "k"]


def slope(x, y):
    xd = x - x.mean()
    s = (xd ** 2).sum()
    return (xd * (y - y.mean())).sum() / s if s >= 2 else np.nan


def rest_adjustment_size(P):
    print("=== 1. SIZE OF REST ADJUSTMENTS (days mode, vs his usual rest) ===")
    for x in (4, 10):
        ch = {k: np.array([p["sd_"][k] * (x - p["dD"]) for p in P]) for k in ORD}
        print(f"rest={x}d median|chg| / max|chg|:",
              {k: (round(float(np.median(abs(ch[k]))), 2), round(float(abs(ch[k]).max()), 2)) for k in ("ip", "pit", "er", "k")})
    sl = {k: np.array([p["sd_"][k] for p in P]) for k in ORD}
    print("per-pitcher slope range per day:", {k: (round(float(v.min()), 2), round(float(v.max()), 2)) for k, v in sl.items()})
    x = 10
    dpit = np.array([p["sd_"]["pit"] * (x - p["dD"]) for p in P])
    dip = np.array([p["sd_"]["ip"] * (x - p["dD"]) for p in P])
    dk = np.array([p["sd_"]["k"] * (x - p["dD"]) for p in P])
    print("pitches and IP move opposite ways at 10d:",
          int((((dpit > 1) & (dip < -.05)) | ((dpit < -1) & (dip > .05))).sum()), "of", len(P))
    print("IP down but K up >0.1 at 10d:", int(((dip < -.1) & (dk > .1)).sum()))


def split_half(d):
    print("\n=== 2. SPLIT-HALF: do a pitcher's rest slopes repeat? (odd vs even starts) ===")
    rows = {k: [] for k in AUDIT}
    for pid, y in d.groupby("player_id"):
        if len(y) < 14:
            continue
        a, b = y.iloc[::2], y.iloc[1::2]
        for k in AUDIT:
            rows[k].append((slope(a.x, a[STATS[k]]), slope(b.x, b[STATS[k]])))
    for k in AUDIT:
        r = np.array(rows[k]); r = r[~np.isnan(r).any(1)]
        print(f"{k}: {len(r)} pitchers, corr(slope odd, slope even) = {np.corrcoef(r[:, 0], r[:, 1])[0, 1]:.2f}")


def out_of_sample(d):
    print("\n=== 3. OUT-OF-SAMPLE: fit on odd starts, test on even (and reverse); RMSE ===")
    tau = {"ip": .15, "pit": 1.5, "er": .15, "k": .13}          # between-pitcher slope SDs from step 1
    for k in AUDIT:
        c = STATS[k]
        yd = d[c] - d.groupby("player_id")[c].transform("mean")
        xd = d.x - d.groupby("player_id").x.transform("mean")
        bl = (xd * yd).sum() / (xd ** 2).sum()                  # league slope (fit on all data: mild leakage)
        s2 = ((yd - bl * xd) ** 2).mean()
        errs = {"mean only": [], "league slope": [], "pitcher slope": []}
        for pid, y in d.groupby("player_id"):
            if len(y) < 14:
                continue
            for tr, te in ((y.iloc[::2], y.iloc[1::2]), (y.iloc[1::2], y.iloc[::2])):
                mu, xm = tr[c].mean(), tr.x.mean()
                bp = slope(tr.x, tr[c])
                bp = bl if np.isnan(bp) else bp
                v = s2 / max(((tr.x - xm) ** 2).sum(), 1e-9)
                wt = tau[k] ** 2 / (tau[k] ** 2 + v)
                for lab, b in (("mean only", 0), ("league slope", bl), ("pitcher slope", wt * bp + (1 - wt) * bl)):
                    errs[lab].append(((te[c] - (mu + b * (te.x - xm))) ** 2).values)
        print(k, {lab: round(float(np.sqrt(np.concatenate(v).mean())), 3) for lab, v in errs.items()})


def comps_check(g, R):
    print("\n=== 4. COMPS: do the 7 closest pitch-mix comps predict a pitcher's own line? ===")
    pairs = pd.read_csv(OUT_DIR / "similarity_pairs.csv")
    st = g.groupby("player_id")[[STATS[k] for k in ORD]].mean()
    st.columns = ORD
    top = pairs.sort_values(["target", "sim"], ascending=[True, False]).groupby("target").head(N_COMPS)
    pred = top.groupby("target").apply(lambda x: st.loc[x.comp].mul((x.sim / x.sim.sum()).values, axis=0).sum())
    print("corr(actual, comps' average) by stat:",
          {k: round(float(np.corrcoef(pred[k], st.loc[pred.index, k])[0, 1]), 2) for k in ORD})
    z = np.array([[(p["pr"][i] - p["now"][i]) / p["se"][i] for i in range(len(ORD))] for p in R])
    print("rotation-shift z-scores. Share |z|>1.96 (5% expected if pure noise):",
          {k: round(float((abs(z[:, i]) > 1.96).mean() * 100), 1) for i, k in enumerate(ORD)})
    print("SD of z (1.0 if the SEs are right):", {k: round(float(z[:, i].std()), 2) for i, k in enumerate(ORD)})


def main():
    P = json.load(open(OUT_DIR / "pitcher_data.json"))["p"]
    R = json.load(open(OUT_DIR / "rotation_data.json"))
    g = load_gamelogs()
    d = g.dropna(subset=["days_rest", "pitchesThrown"]).copy()
    d = d.sort_values(["player_id", "game_num" if "game_num" in d.columns else "days_rest"])
    d["x"] = d.days_rest.clip(4, 10)
    rest_adjustment_size(P)
    split_half(d)
    out_of_sample(d)
    comps_check(g, R)


if __name__ == "__main__":
    main()
