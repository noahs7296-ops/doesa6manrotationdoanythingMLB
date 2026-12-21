"""Step 2: pitch-arsenal similarity, opposite-rotation comps and other-rotation projections.

Outputs (in OUT_DIR):
  rotation_data.json              site constant R (per-pitcher now/projected line, SEs, comps)
  opposite_rotation_comps.csv     the N_COMPS closest same-hand pitchers in the opposite rotation type
  other_rotation_projections.csv  each pitcher's per-start line now vs projected in the other rotation type
  similarity_pairs.csv            every same-hand pitcher pair with its similarity (used by the audit)

Similarity: for each of 8 pitch families, compare usage, speed, horizontal break and induced vertical
break (only same throwing hand). distance = sum over families of 0.5*|usage diff| plus a usage-weighted
standardized shape distance for pitches both pitchers throw; similarity = 1 / (1 + distance).

Projection: his own per-start line + (weighted average of his closest comps in the OTHER rotation type
- weighted average of his closest comps in his OWN rotation type), weights = similarity.
SE = sqrt(var_other/N + var_own/N) from how much the comps differ among themselves.
"""
import json
import warnings
import numpy as np
import pandas as pd
from config import *

warnings.filterwarnings("ignore")
FAMILY = {"FF": "FF", "SI": "SI", "FC": "FC", "SL": "SL", "ST": "ST", "SV": "CU", "CU": "CU", "KC": "CU",
          "CS": "CU", "CH": "CH", "FS": "FS", "FO": "FS"}
FAMS = ["FF", "SI", "FC", "SL", "ST", "CU", "CH", "FS"]
LONG = {"ip": "ip", "pit": "pit", "h": "hits", "er": "earnedRuns", "bb": "baseOnBalls", "k": "strikeOuts", "hr": "homeRuns"}


def build_profiles(m):
    m = m.copy()
    m["fam"] = m.pitch_type.map(FAMILY)

    def agg(x):
        w = x.pitches_thrown
        return pd.Series({"u": x.pitch_per.sum() * 100,
                          "v": np.average(x.avg_speed, weights=w),
                          "bx": np.average(x.pitcher_break_x, weights=w),
                          "bz": np.average(x.pitcher_break_z_induced, weights=w)})

    f = m.groupby(["pitcher_id", "fam"]).apply(agg).reset_index()
    sd = f[f.u >= 5].groupby("fam")[["v", "bx", "bz"]].std()      # league spread per family, for standardizing
    usage, shape = {}, {}
    for pid, x in f.groupby("pitcher_id"):
        usage[pid] = {r.fam: r.u for r in x.itertuples()}
        shape[pid] = {r.fam: np.array([r.v, r.bx, r.bz]) for r in x.itertuples()}
    return usage, shape, sd


def distance(p, q, usage, shape, sd):
    d = 0.0
    for fm in FAMS:
        u1, u2 = usage[p].get(fm, 0), usage[q].get(fm, 0)
        d += 0.5 * abs(u1 - u2) / 100                                 # difference in how often each is thrown
        if u1 >= 3 and u2 >= 3:                                       # both throw it: compare its shape
            z = (shape[p][fm] - shape[q][fm]) / sd.loc[fm].values
            d += min(u1, u2) / 100 * np.sqrt((z ** 2).mean())
    return d


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    g, a = load_gamelogs(), load_starters()
    m = pd.read_csv(MOVEMENT)
    m = m[m.pitch_type.isin(FAMILY) & m.pitcher_id.isin(a.player_id)].copy()
    hand = m.groupby("pitcher_id").pitch_hand.first()
    usage, shape, sd = build_profiles(m)
    rot = a.set_index("player_id").rotationlength
    team = a.set_index("player_id").team
    nm = g.drop_duplicates("player_id").set_index("player_id").player_name

    ids = list(usage)
    rows = []
    for p in ids:
        for q in ids:
            if p == q or hand[p] != hand[q]:
                continue
            dd = distance(p, q, usage, shape, sd)
            rows.append((p, q, dd, 1 / (1 + dd)))
    D = pd.DataFrame(rows, columns=["target", "comp", "dist", "sim"])
    D["t_rot"], D["c_rot"] = D.target.map(rot), D.comp.map(rot)
    D["target_name"], D["comp_name"] = D.target.map(nm), D.comp.map(nm)
    D = D.sort_values(["target", "sim"], ascending=[True, False])
    D.to_csv(OUT_DIR / "similarity_pairs.csv", index=False)

    K = N_COMPS
    st = g.groupby("player_id")[[STATS[k] for k in ORD]].mean()
    st.columns = ORD                                                  # per-start means by stat key
    opp = D[D.t_rot != D.c_rot].groupby("target").head(K)
    same = D[D.t_rot == D.c_rot].groupby("target").head(K)
    opp.to_csv(OUT_DIR / "opposite_rotation_comps.csv", index=False)

    R, proj_rows = [], []
    for t, x in D.groupby("target"):
        o, s = x[x.t_rot != x.c_rot].head(K), x[x.t_rot == x.c_rot].head(K)
        wo, ws = (o.sim / o.sim.sum()).values, (s.sim / s.sim.sum()).values
        O = st.loc[o.comp].mul(wo, axis=0).sum()
        S = st.loc[s.comp].mul(ws, axis=0).sum()
        se = np.sqrt(st.loc[o.comp].std() ** 2 / K + st.loc[s.comp].std() ** 2 / K)
        now = st.loc[t]
        proj = now + (O - S)
        R.append({"n": nm[t], "t": team[t], "r": rot[t], "h": hand[t],
                  "now": [round(now[k], 2) for k in ORD], "pr": [round(proj[k], 2) for k in ORD],
                  "se": [round(se[k], 2) for k in ORD],
                  "c": [[nm[r.comp], round(r.sim, 2)] + [round(st.loc[r.comp, k], 1) for k in ("ip", "pit", "k", "er")]
                        for r in o.itertuples()]})
        row = {"player": nm[t], "own_rotation": rot[t]}
        for k in ORD:
            row[LONG[k] + "_now"] = round(now[k], 2)
            row[LONG[k] + "_other_rot"] = round(proj[k], 2)
        proj_rows.append(row)
    R.sort(key=lambda p: p["n"])
    json.dump(R, open(OUT_DIR / "rotation_data.json", "w"), separators=(",", ":"))
    pd.DataFrame(proj_rows).to_csv(OUT_DIR / "other_rotation_projections.csv", index=False)
    print(f"wrote rotation_data.json and CSVs for {len(R)} pitchers; 7th-comp similarity (opposite type): "
          f"mean {opp.groupby('target').sim.min().mean():.2f}")


if __name__ == "__main__":
    main()
