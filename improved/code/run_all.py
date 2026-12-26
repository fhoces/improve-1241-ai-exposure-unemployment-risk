"""One command: python3 -I code/run_all.py <inputs folder> [<output folder>]"""
import hashlib
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as b


def check_inputs(inp):
    s = pd.read_csv(os.path.join(HERE, "input_hashes.tsv"), sep="\t")
    for f, h in zip(s.file, s.sha256):
        p = os.path.join(inp, f)
        if not os.path.exists(p):
            raise SystemExit(f"STOP: input missing: {f}")
        if hashlib.sha256(open(p, "rb").read()).hexdigest() != h:
            raise SystemExit(f"STOP: input is not the file used here (sha256): {f}")


def z(X):
    X = np.asarray(X, float)
    s = X.std(axis=0)
    return (X - X.mean(axis=0)) / np.where(s > 0, s, 1)


def ols(X, y):
    """R2 and coefficients of least squares with a constant."""
    X = np.column_stack([np.ones(len(y)), X])
    c, _, rank, _ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ c
    return 1 - (r @ r) / ((y - y.mean()) @ (y - y.mean())), c, int(rank)


def main(inp, out, hashes=True):
    if hashes:
        check_inputs(inp)
    os.makedirs(out, exist_ok=True)
    P = pd.read_csv(os.path.join(HERE, "printed_values.tsv"), sep="\t").set_index("name").value
    raw = pd.read_csv(os.path.join(inp, "risk", "demoData_unemploymentRisk.csv"), index_col=0)
    d = raw[raw["Unemployment Risk"] > 0].copy()
    d["group"] = d["2SOC"].astype(str)
    y = z(np.log10(d["Unemployment Risk"].values))
    key = pd.MultiIndex.from_arrays([d.year, d.group], names=["year", "group"])
    dum = np.column_stack([pd.get_dummies(d[c], drop_first=True, dtype=float).values for c in ("year", "month", "state")])
    emp = b.employment(inp)
    prof = b.skill_profiles(inp)
    S = b.group_scores(inp, emp)
    pc, share = b.group_components(prof, emp)
    col = b.bachelor_share(inp, emp)
    assert S.shape == (22, 11) and S.notna().all().all()

    rows_of = lambda F: z(F.reindex(d.group).values)
    ctrl = lambda PC, C: np.column_stack([z(PC.reindex(key).values), z(C.reindex(key).values[:, None])])
    scores, controls = rows_of(S), ctrl(pc, col)
    assert np.isfinite(scores).all() and np.isfinite(controls).all()

    res = {"rows": len(d), "rows_dropped": len(raw) - len(d), "pca_ten_share": share}
    res["r2_scores_alone"], c1, _ = ols(scores, y)
    res["r2_baseline"], c2, _ = ols(np.column_stack([controls, dum]), y)
    res["r2_full"], c3, rank = ols(np.column_stack([scores, controls, dum]), y)
    res["added_points"] = 100 * (res["r2_full"] - res["r2_baseline"])
    res["rank_full"], res["columns_full"] = rank, 1 + scores.shape[1] + controls.shape[1] + dum.shape[1]
    ix = {c: i for i, c in enumerate(b.SCORES)}
    fam = {"r2_acemoglu_autor": ["comp_use", "r_cog", "r_man"], "r2_frey_osborne": ["frey_osborne"], "r2_arntz": ["arntz"],
           "r2_degree_automation": ["degree_automation"], "r2_sml": ["sml"], "r2_felten": ["felten"], "r2_webb": ["webb_ai", "webb_robot", "webb_software"]}
    for k, cs in fam.items():
        res[k] = ols(scores[:, [ix[c] for c in cs]], y)[0]
    res["r2_college"] = ols(controls[:, [10]], y)[0]

    # coefficients on the standardised variables
    names = b.SCORES + ["college"]
    pd.DataFrame({"variable": names, "model1": list(c1[1:12]) + [np.nan], "model2": [np.nan] * 11 + [c2[11]],
                  "model3": list(c3[1:12]) + [c3[22]]}).round(4).to_csv(os.path.join(out, "coefficients.tsv"), sep="\t", index=False)
    S.round(6).to_csv(os.path.join(out, "group_scores.tsv"), sep="\t", index_label="group")

    # variants, named in the frozen note
    V = []
    def variant(name, s, c, yy=y):
        base = ols(np.column_stack([c, dum]), yy)[0]
        full = ols(np.column_stack([s, c, dum]), yy)[0]
        V.append((name, ols(s, yy)[0], base, full, 100 * (full - base)))
    variant("frozen", scores, controls)
    variant("scores: simple mean", rows_of(b.group_scores(inp, emp, weighted=False)), controls)
    variant("SML: mean score instead of its spread", rows_of(b.group_scores(inp, emp, sml_column="mSML")), controls)
    variant("without Arntz et al.", scores[:, [i for i in range(11) if i != ix["arntz"]]], controls)
    variant("skills: employment-weighted profiles", scores, ctrl(b.group_components(prof, emp, "weighted")[0], col))
    variant("skills: components of single occupations", scores, ctrl(b.group_components(prof, emp, "occupation")[0], col))
    variant("education: bachelor's degree or higher", scores, ctrl(pc, b.bachelor_share(inp, emp, and_above=True)))
    variant("education: simple mean", scores, ctrl(pc, b.bachelor_share(inp, emp, weighted=False)))
    variant("TEST outcome in levels, not logs", scores, controls, z(d["Unemployment Risk"].values))
    from sklearn.linear_model import Lasso
    zd = z(dum)
    for a in (0.0001, 0.001, 0.01):
        f = lambda X: Lasso(alpha=a, max_iter=20000, tol=1e-6, precompute=True).fit(X, y).score(X, y)
        r1, r2, r3 = f(scores), f(np.column_stack([controls, zd])), f(np.column_stack([scores, controls, zd]))
        V.append((f"lasso, penalty {a}", r1, r2, r3, 100 * (r3 - r2)))
    V = pd.DataFrame(V, columns=["variant", "r2_scores_alone", "r2_baseline", "r2_full", "added_points"])
    V.round(4).to_csv(os.path.join(out, "variants.tsv"), sep="\t", index=False)

    # diagnostics: occupation effects, and scores handed to the wrong groups
    g = pd.get_dummies(d.group, drop_first=True, dtype=float).values
    occ = ols(np.column_stack([g, dum]), y)[0]
    occ_c = ols(np.column_stack([g, controls, dum]), y)[0]
    rng = np.random.default_rng(1241)
    C = np.column_stack([np.ones(len(y)), controls, dum])
    Q, _ = np.linalg.qr(C)
    ry = y - Q @ (Q.T @ y)
    G = np.column_stack([1 - g.sum(axis=1), g])            # 22 group columns
    RG = G - Q @ (Q.T @ G)                                  # net of the baseline
    A, bvec, tss = RG.T @ RG, RG.T @ ry, float(((y - y.mean()) ** 2).sum())
    order = sorted(d.group.unique())
    Sg = z(S.reindex(order).values)
    def added(M):
        c = np.linalg.lstsq(M.T @ A @ M, M.T @ bvec, rcond=None)[0]
        return 100 * float(c @ (M.T @ bvec)) / tss
    assert abs(added(Sg) - res["added_points"]) < 1e-3, "short formula and full regression differ"
    pl = np.array([added(Sg[rng.permutation(22)]) for _ in range(200)])
    lo, hi = P.added_points * 0.96, P.added_points * 1.04
    res.update(occupation_effects=occ, occupation_effects_and_controls=occ_c, placebo_mean=pl.mean(), placebo_min=pl.min(),
               placebo_max=pl.max(), placebo_share_in_band=((pl >= lo) & (pl <= hi)).mean(), placebo_share_above_ours=(pl >= res["added_points"]).mean())
    pd.DataFrame({"added_points": pl}).round(4).to_csv(os.path.join(out, "placebo.tsv"), sep="\t", index=False)
    pd.Series(res).to_csv(os.path.join(out, "results.tsv"), sep="\t", header=["value"], index_label="name", float_format="%.6g")

    # checks
    L, strict = [], res["placebo_share_in_band"] > 0.05
    ok = lambda t: "PASSED" if t else "FAILED"
    m, p = res["added_points"], P.added_points
    band = lo <= m <= hi
    match = round(m, 1) == p if strict else band
    L.append(f"MAIN added points: ours {m:.2f}, printed {p}; band {lo:.2f} to {hi:.2f}: {ok(band)}; rounds to the printed digits: {ok(round(m, 1) == p)}; "
             f"rule in force: {'rounding (the placebo passes the band too often)' if strict else 'band'}: {ok(match)}")
    L.append(f"rows: ours {res['rows']}, printed {int(P.rows)}: {ok(res['rows'] == P.rows)}")
    for k in P.index:
        if k in ("added_points", "rows"):
            continue
        L.append(f"{k}: ours {res[k]:.4f}, printed {P[k]:.3f}, within 4 percent: {ok(abs(res[k] / P[k] - 1) <= 0.04)}")
    L.append(f"DIAGNOSTIC 22 occupation effects with year, month and state: {occ:.4f}; with the controls too: {occ_c:.4f}")
    L.append(f"DIAGNOSTIC most that any set of group scores can add to the baseline: {100 * (occ_c - res['r2_baseline']):.2f} points")
    L.append(f"DIAGNOSTIC placebo, 200 draws: mean {pl.mean():.2f}, from {pl.min():.2f} to {pl.max():.2f} points; share in the band {res['placebo_share_in_band']:.3f}; share at or above ours {res['placebo_share_above_ours']:.3f}")
    lev = V.set_index("variant").added_points["TEST outcome in levels, not logs"]
    L.append(f"TEST outcome in levels moves the main number by more than 0.5: {lev:.2f}: {ok(abs(lev - m) > 0.5)}")
    open(os.path.join(out, "checks.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    print(V.round(4).to_string(index=False))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python3 -I code/run_all.py <inputs folder> [<output folder>]")
    args = [a for a in sys.argv[1:] if a != "--no-hash-check"]      # the flag is for the tests only
    main(args[0], args[1] if len(args) > 1 else os.path.join(os.path.dirname(HERE), "out"), "--no-hash-check" not in sys.argv)
