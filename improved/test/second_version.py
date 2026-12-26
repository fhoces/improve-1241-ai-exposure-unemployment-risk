"""Second version of the main numbers, written from log/frozen.txt by a second helper who had not seen the first program.
After the two were compared, one slip in the crosswalk step was corrected here (spaces in codes) and one in both (three-digit ISCO codes).
Usage: python3 -I test/second_version.py <inputs folder> [<results.tsv to compare with>]
It shares no code with code/. It stops with an error when a number differs by more than 0.0005."""
import io
import os
import sys
import zipfile
import numpy as np
import pandas as pd

D = sys.argv[1] + "/"
ours = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "results.tsv")
r = pd.read_csv(D + "risk/demoData_unemploymentRisk.csv")
r = r[r["Unemployment Risk"] > 0]
y = np.log10(r["Unemployment Risk"].values)
y = y - y.mean()
g = r["2SOC"].astype(int).values
G = sorted(set(g))
b = pd.read_excel(D + "bls/national_M2016_dl.xlsx")
b = b[b.OCC_GROUP == "detailed"]
emp = pd.Series(pd.to_numeric(b.TOT_EMP, errors="coerce").values, index=b.OCC_CODE.str.strip())


def group(s):
    d = pd.DataFrame({"v": s, "w": emp.reindex(s.index)}).dropna()
    d["vw"] = d.v * d.w
    q = d.groupby(d.index.str[:2].astype(int))[["vw", "w"]].sum()
    return (q.vw / q.w).reindex(G)


def read(year, table):
    z = zipfile.ZipFile(f"{D}onet/db_{year - 1995}_0.zip")
    n = [k for k in z.namelist() if k.split("/")[-1] == table + ".txt"][0]
    t = pd.read_csv(io.BytesIO(z.read(n)), sep="\t", encoding="latin-1", low_memory=False)
    return t.assign(s=t["O*NET-SOC Code"].str[:7])


S = {}
a = pd.read_csv(D + "aa/autoScores.csv", low_memory=False).drop_duplicates("simpleOcc").set_index("simpleOcc")
for c in ("normComputer", "normalized_r_cog", "normalized_r_man", "freyOsborne"):
    S[c] = a[c].dropna()
t = pd.read_excel(D + "arntz/Results_EL_occupations.xlsx", header=None, dtype=str).iloc[5:, :2].dropna()
t = pd.Series(t[1].astype(float).values, index=t[0].str.strip())
c = pd.read_excel(D + "crosswalk/isco_soc_crosswalk.xlsx", dtype=str)
c = pd.DataFrame({"i": c.iloc[:, 0].str.strip().str[:2], "s": c.occ_code.str.strip()}).drop_duplicates()
S["arntz"] = c.assign(v=c.i.map(t)).dropna().groupby("s").v.mean()
w = read(2016, "Work Context")
S["automation"] = w[(w["Element ID"] == "4.C.3.b.2") & (w["Scale ID"] == "CX")].groupby("s")["Data Value"].mean()
m = pd.read_csv(D + "sml/SML_score.csv")
S["sml"] = m.sdmSML.groupby(m.occ_code.str[:7]).mean()
f = pd.read_excel(D + "felten/Simulation_Data_Results_Occupations.xls")
S["felten"] = f.avg_wtd_impact.groupby(f.occ_code.str.strip()).mean()
e = pd.read_csv(D + "webb/exposure_by_occ1990dd_lswt2010.csv").set_index("occ1990dd")
o = pd.read_stata(D + "webb/onet_to_occ1990dd.dta")
for k in ("ai", "robot", "software"):
    S[k] = o.occ1990dd.map(e["pct_" + k]).groupby(o.onetsoccode.str[:7]).mean().dropna()
S = pd.DataFrame({k: group(v) for k, v in S.items()})

prof, edu = [], []
for Y in range(2010, 2021):
    q = pd.concat([read(Y, x) for x in ("Knowledge", "Skills", "Abilities", "Work Activities")])
    p = (q[q["Scale ID"] == "IM"].pivot_table(index="s", columns="Element ID", values="Data Value") - 1) / 4
    x = p.groupby(p.index.str[:2].astype(int)).mean().reindex(G)
    q = read(Y, "Education, Training, and Experience")
    u = group(q[(q["Scale ID"] == "RL") & (q.Category == 6)].groupby("s")["Data Value"].mean())
    x.index = u.index = pd.MultiIndex.from_product([[Y], G])
    prof.append(x)
    edu.append(u)
X = pd.concat(prof)
U, s, _ = np.linalg.svd((X - X.mean()).values, full_matrices=False)
key = pd.MultiIndex.from_arrays([r.year, g])
C = np.column_stack([pd.DataFrame(U[:, :10] * s[:10], index=X.index).reindex(key).values, pd.concat(edu).reindex(key).values])
FE = pd.get_dummies(pd.DataFrame({"y": r.year.astype(str), "m": r.month.astype(str), "s": r.st}), dtype=float).values
S = S.loc[g].values


def r2(*parts):
    """From the cross-products, with dependent columns allowed."""
    M = np.hstack(parts)
    M = M - M.mean(0)
    M = M / M.std(0)
    e_ = y - M @ np.linalg.lstsq(M.T @ M, M.T @ y, rcond=1e-11)[0]
    return 1 - e_ @ e_ / (y @ y)


new = {"rows": len(r), "pca_ten_share": (s[:10] ** 2).sum() / (s ** 2).sum(), "r2_scores_alone": r2(S), "r2_baseline": r2(C, FE), "r2_full": r2(S, C, FE),
       "occupation_effects": r2(pd.get_dummies(g, dtype=float).values, FE)}
old = pd.read_csv(ours, sep="\t").set_index("name").value
bad = 0
for k, v in new.items():
    ok = abs(v - old[k]) <= 0.0005
    bad += not ok
    print(f"{k}: second version {v:.5f}, first version {old[k]:.5f}: {'PASSED' if ok else 'FAILED'}")
sys.exit(1 if bad else 0)
