"""Second version, one command: python3 -I code/run_v2.py <inputs folder> [<output folder>]

Scores by state, year and major group from the BLS OEWS state tables (aggregation chosen by the calibration on the authors' state file,
see log/frozen-v2.txt); everything else as the first version. Outputs in out/v2/; tables that repeat BLS counts or the authors' rows go to
out/v2/private/ only.
"""
import hashlib
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as b
import build_v2 as v
import run_all as r1

CHOSEN = ("A6", "D1")            # frozen in log/frozen-v2.txt, item 1
FIG5C = {  # read from Figure 5C of the paper (page 12), about plus or minus 0.02; not part of the level
    "comp_use": [0.04, 0.02, 0.02, 0.05, 0.08, 0.13, 0.18, 0.16, 0.08, 0.07, -0.16],
    "r_cog": [-0.12, -0.11, -0.13, -0.135, -0.135, -0.165, -0.18, -0.17, -0.18, -0.18, -0.13],
    "r_man": [0.25, 0.21, 0.22, 0.23, 0.235, 0.295, 0.33, 0.28, 0.185, 0.175, 0.015]}


def check_inputs_v2(inp):
    r1.check_inputs(inp)
    s = pd.read_csv(os.path.join(HERE, "input_hashes_v2.tsv"), sep="\t")
    for f, h in zip(s.file, s.sha256):
        p = os.path.join(inp, f)
        if not os.path.exists(p):
            raise SystemExit(f"STOP: input missing: {f}")
        if hashlib.sha256(open(p, "rb").read()).hexdigest() != h:
            raise SystemExit(f"STOP: input is not the file used here (sha256): {f}")


def main(inp, out, hashes=True):
    if hashes:
        check_inputs_v2(inp)
    priv = os.path.join(out, "private")
    os.makedirs(priv, exist_ok=True)
    z, ols = r1.z, r1.ols
    P = pd.read_csv(os.path.join(HERE, "printed_values.tsv"), sep="\t").set_index("name").value

    # step 1: employment by state, year and code; codes and what is lost
    det, major = v.all_tables(inp)
    cmap = v.code_map(inp, det)
    v.lost_by_year(det, cmap).round(5).to_csv(os.path.join(out, "codes_lost_by_year.tsv"), sep="\t")

    # step 2: calibration on the authors' state file (the risk file is not read before this)
    F, C = v.calibration(inp, det, major, cmap)
    F.round(5).to_csv(os.path.join(out, "calibration.tsv"), sep="\t", index=False)
    C.round(4).to_csv(os.path.join(out, "calibration_by_column.tsv"), sep="\t", index_label="candidate")
    best = F.sort_values("median_rel_error").iloc[0].candidate
    if best != f"G11 {CHOSEN[0]} {CHOSEN[1]}":
        raise SystemExit(f"STOP: the calibration no longer picks the frozen candidate ({best})")

    # step 4: the run
    raw = pd.read_csv(os.path.join(inp, "risk", "demoData_unemploymentRisk.csv"), index_col=0)
    d = raw[raw["Unemployment Risk"] > 0].copy()
    d["group"] = d["2SOC"].astype(str)
    y = z(np.log10(d["Unemployment Risk"].values))
    key = pd.MultiIndex.from_arrays([d.year, d.group], names=["year", "group"])
    key3 = pd.MultiIndex.from_arrays([d.st, d.year, d.group], names=["st", "year", "group"])
    dum = np.column_stack([pd.get_dummies(d[c], drop_first=True, dtype=float).values for c in ("year", "month", "state")])
    emp = b.employment(inp)
    pc, share = b.group_components(b.skill_profiles(inp), emp)
    col = b.bachelor_share(inp, emp)
    controls = np.column_stack([z(pc.reindex(key).values), z(col.reindex(key).values[:, None])])
    occ = v.occupation_scores(inp, "mean")

    def state_scores(agg):
        return v.candidate_scores(inp, det, major, cmap, agg, "D1", "G11", occ)

    G = state_scores(CHOSEN[0])
    G.round(6).to_csv(os.path.join(priv, "state_group_scores.tsv"), sep="\t")
    Sraw = G.reindex(key3).values
    miss = ~np.isfinite(Sraw).all(axis=1)
    if miss.any():
        print(f"rows without a score, dropped: {int(miss.sum())}")
    keep = ~miss
    d, y, dum, controls, Sraw = d[keep], z(np.log10(d["Unemployment Risk"].values[keep])), dum[keep], controls[keep], Sraw[keep]
    key3 = key3[keep]
    scores = z(Sraw)

    res = {"rows": len(d), "rows_dropped": len(raw) - len(d), "pca_ten_share": share}
    res["r2_scores_alone"], c1, _ = ols(scores, y)
    res["r2_baseline"], c2, _ = ols(np.column_stack([controls, dum]), y)
    res["r2_full"], c3, rank = ols(np.column_stack([scores, controls, dum]), y)
    res["added_points"] = 100 * (res["r2_full"] - res["r2_baseline"])
    ix = {c: i for i, c in enumerate(b.SCORES)}
    fam = {"r2_acemoglu_autor": ["comp_use", "r_cog", "r_man"], "r2_frey_osborne": ["frey_osborne"], "r2_arntz": ["arntz"],
           "r2_degree_automation": ["degree_automation"], "r2_sml": ["sml"], "r2_felten": ["felten"], "r2_webb": ["webb_ai", "webb_robot", "webb_software"]}
    for k, cs in fam.items():
        res[k] = ols(scores[:, [ix[c] for c in cs]], y)[0]
    res["r2_college"] = ols(controls[:, [10]], y)[0]
    # how much the scores vary inside a group (share of their variance within group)
    grp = d.group.values
    res["score_variance_within_group_mean"] = float(np.mean([1 - pd.Series(scores[:, j]).groupby(grp).transform("mean").var() / scores[:, j].var()
                                                             for j in range(11)]))
    pd.DataFrame({"variable": b.SCORES, "model1": c1[1:12], "model3": c3[1:12]}).round(4).to_csv(os.path.join(out, "coefficients.tsv"), sep="\t", index=False)

    # named variants (log/frozen-v2.txt, item 6)
    V = []
    def variant(name, s, yy=y):
        base = ols(np.column_stack([controls, dum]), yy)[0]
        full = ols(np.column_stack([s, controls, dum]), yy)[0]
        V.append((name, ols(s, yy)[0], base, full, 100 * (full - base)))
    variant("frozen: A6, group 11 rule by state and year", scores)
    for agg, name in (("A3", "A3: codes mapped"), ("A1", "A1: mean over scored occupations, codes mapped"), ("A2", "A2: fixed May 2016 weights")):
        Sv = state_scores(agg).reindex(key3).values
        nmiss = int((~np.isfinite(Sv)).any(axis=1).sum())
        Sv = np.where(np.isfinite(Sv), Sv, np.nanmean(Sv, axis=0))      # a missing cell takes the column mean (variants only)
        variant(f"{name} (rows with a missing score set to the mean: {nmiss})", z(Sv))
    S1 = b.group_scores(inp, emp)
    s1 = z(S1.reindex(d.group).values)
    variant("version 1 national scores through this program", s1)
    variant("TEST outcome in levels, not logs", scores, z(d["Unemployment Risk"].values))
    V = pd.DataFrame(V, columns=["variant", "r2_scores_alone", "r2_baseline", "r2_full", "added_points"])
    V.round(4).to_csv(os.path.join(out, "variants.tsv"), sep="\t", index=False)

    # diagnostics: group effects added; placebo with groups permuted inside each state and year
    g = pd.get_dummies(d.group, drop_first=True, dtype=float).values
    res["r2_full_plus_group_effects"] = ols(np.column_stack([scores, controls, dum, g]), y)[0]
    res["r2_group_effects_and_controls"] = ols(np.column_stack([g, controls, dum]), y)[0]
    Cm = np.column_stack([np.ones(len(y)), controls, dum])
    Q, _ = np.linalg.qr(Cm)
    ry = y - Q @ (Q.T @ y)
    tss = float(((y - y.mean()) ** 2).sum())

    def added(S):
        RS = S - Q @ (Q.T @ S)
        bb = RS.T @ ry
        c = np.linalg.lstsq(RS.T @ RS, bb, rcond=None)[0]
        return 100 * float(c @ bb) / tss
    assert abs(added(scores) - res["added_points"]) < 1e-3, "short formula and full regression differ"
    groups = sorted(d.group.unique())
    rng = np.random.default_rng(1241)
    pl = []
    for _ in range(200):
        pi = dict(zip(groups, rng.permutation(groups)))
        k = pd.MultiIndex.from_arrays([d.st, d.year, d.group.map(pi)])
        Sp = G.reindex(k).values
        ok_rows = np.isfinite(Sp).all(axis=1)
        Sp[~ok_rows] = np.nanmean(Sp, axis=0)            # a (state, year, group) cell missing after the swap: column mean
        pl.append(added(z(Sp)))
    pl = np.array(pl)
    lo, hi = P.added_points * 0.96, P.added_points * 1.04
    res.update(placebo_mean=pl.mean(), placebo_min=pl.min(), placebo_max=pl.max(), placebo_share_in_band=((pl >= lo) & (pl <= hi)).mean(),
               placebo_share_above_ours=(pl >= res["added_points"]).mean())
    pd.DataFrame({"added_points": pl}).round(4).to_csv(os.path.join(out, "placebo.tsv"), sep="\t", index=False)

    # figure check, read from Figure 5C: per year, three Acemoglu and Autor scores, state and month dummies, standardised within the year
    rows = []
    for label, S in (("v1", s1), ("v2", scores)):
        for t, yr in enumerate(range(2010, 2021)):
            m = (d.year == yr).values
            yy = z(np.log10(d["Unemployment Risk"].values[m]))
            dm = np.column_stack([pd.get_dummies(d[c][m], drop_first=True, dtype=float).values for c in ("month", "state")])
            X = z(S[m][:, [ix["comp_use"], ix["r_cog"], ix["r_man"]]])
            cc = ols(np.column_stack([X, dm]), yy)[1]
            for j, nm in enumerate(("comp_use", "r_cog", "r_man")):
                rows.append((label, yr, nm, cc[1 + j], FIG5C[nm][t]))
    f5 = pd.DataFrame(rows, columns=["version", "year", "score", "ours", "read_from_figure"])
    f5.round(4).to_csv(os.path.join(out, "figure5c.tsv"), sep="\t", index=False)
    pd.Series(res).to_csv(os.path.join(out, "results.tsv"), sep="\t", header=["value"], index_label="name", float_format="%.6g")

    # checks
    L, strict = [], res["placebo_share_in_band"] > 0.05
    ok = lambda t: "PASSED" if t else "FAILED"
    mm, p = res["added_points"], P.added_points
    band = lo <= mm <= hi
    match = round(mm, 1) == p if strict else band
    L.append(f"MAIN added points (version 2): ours {mm:.2f}, printed {p}; band {lo:.2f} to {hi:.2f}: {ok(band)}; rounds to the printed digits: "
             f"{ok(round(mm, 1) == p)}; rule in force: {'rounding (the placebo passes the band too often)' if strict else 'band'}: {ok(match)}")
    L.append(f"rows: ours {res['rows']}, printed {int(P.rows)}: {ok(res['rows'] == P.rows)}")
    for k in P.index:
        if k in ("added_points", "rows"):
            continue
        L.append(f"{k}: ours {res[k]:.4f}, printed {P[k]:.3f}, within 4 percent: {ok(abs(res[k] / P[k] - 1) <= 0.04)}")
    Vi = V.set_index("variant").added_points
    v1p = Vi["version 1 national scores through this program"]
    L.append(f"TEST version 1 scores through this program give version 1's 25.72: {v1p:.2f}: {ok(abs(v1p - 25.72) < 0.01)}")
    lev = Vi["TEST outcome in levels, not logs"]
    L.append(f"TEST outcome in levels moves the main number by more than 0.5: {lev:.2f}: {ok(abs(lev - mm) > 0.5)}")
    L.append(f"CALIBRATION chosen G11 {CHOSEN[0]} {CHOSEN[1]}: median relative error {F.median_rel_error.min():.4f}, cells within 1 percent "
             f"{F.sort_values('median_rel_error').share_within_1pct.iloc[0]:.3f} (all 24 candidates in calibration.tsv)")
    L.append(f"DIAGNOSTIC share of score variance inside groups (mean of 11 scores): {res['score_variance_within_group_mean']:.4f}")
    L.append(f"DIAGNOSTIC Model 3 plus 22 group effects: {res['r2_full_plus_group_effects']:.4f}; group effects and controls alone: {res['r2_group_effects_and_controls']:.4f}")
    L.append(f"DIAGNOSTIC placebo (groups permuted inside state and year), 200 draws: mean {pl.mean():.2f}, from {pl.min():.2f} to {pl.max():.2f}; "
             f"share in the band {res['placebo_share_in_band']:.3f}; share at or above ours {res['placebo_share_above_ours']:.3f}")
    for ver in ("v1", "v2"):
        q = f5[f5.version == ver]
        L.append(f"FIGURE 5C (read from a figure) {ver}: same sign {np.mean(np.sign(q.ours) == np.sign(q.read_from_figure)):.2f} of 33; "
                 f"correlation {np.corrcoef(q.ours, q.read_from_figure)[0, 1]:.2f}; within 0.05: {np.mean(abs(q.ours - q.read_from_figure) <= 0.05):.2f}")
    open(os.path.join(out, "checks.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    print(V.round(4).to_string(index=False))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python3 -I code/run_v2.py <inputs folder> [<output folder>]")
    args = [a for a in sys.argv[1:] if a != "--no-hash-check"]      # the flag is for the tests only
    main(args[0], args[1] if len(args) > 1 else os.path.join(os.path.dirname(HERE), "out", "v2"), "--no-hash-check" not in sys.argv)
