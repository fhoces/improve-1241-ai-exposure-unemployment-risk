"""Builds the regressors by major occupation group from the public files. Paths are arguments."""
import os
import zipfile
import numpy as np
import pandas as pd

YEARS = list(range(2010, 2021))          # release 15.0 for 2010, one release a year, 25.0 for 2020
IM_TABLES = ["Knowledge.txt", "Skills.txt", "Abilities.txt", "Work Activities.txt"]
SCORES = ["comp_use", "r_cog", "r_man", "frey_osborne", "arntz", "degree_automation", "sml", "felten",
          "webb_ai", "webb_robot", "webb_software"]


def onet(inp, release, table):
    z = zipfile.ZipFile(os.path.join(inp, "onet", f"db_{release}_0.zip"))
    key = lambda s: s.replace(" ", "").lower()
    hit = [n for n in z.namelist() if key(n.split("/")[-1]) == key(table)]
    if len(hit) != 1:
        raise SystemExit(f"STOP: {table} not found once in O*NET {release}.0")
    x = pd.read_csv(z.open(hit[0]), sep="\t", encoding="latin1")
    x["soc"] = x.iloc[:, 0].str[:7]
    return x


def employment(inp):
    n = pd.read_excel(os.path.join(inp, "bls", "national_M2016_dl.xlsx"), dtype=str)
    n.columns = [c.lower() for c in n.columns]
    n = n[n.occ_group == "detailed"].set_index("occ_code")
    return pd.to_numeric(n.tot_emp, errors="coerce").dropna()


def to_group(v, emp, weighted=True):
    """Mean of an occupation score by major group, over the occupations that have the score."""
    v = v.dropna()
    if not weighted:
        return v.groupby(v.index.str[:2]).mean()
    j = pd.concat([v.rename("v"), emp.rename("e")], axis=1, join="inner")
    g = j.index.str[:2]
    return (j.v * j.e).groupby(g).sum() / j.e.groupby(g).sum()


def occupation_scores(inp, sml_column="sdmSML"):
    a = pd.read_csv(os.path.join(inp, "aa", "autoScores.csv"), index_col=0).drop_duplicates("simpleOcc").set_index("simpleOcc")
    s = {"comp_use": a.normComputer, "r_cog": a.normalized_r_cog, "r_man": a.normalized_r_man, "frey_osborne": a.freyOsborne}
    t = pd.read_excel(os.path.join(inp, "arntz", "Results_EL_occupations.xlsx"), header=None)
    code = t[0].astype(str).str.strip()
    t = t[code.str.fullmatch(r"\d\d")]
    pot = pd.Series(pd.to_numeric(t[1], errors="coerce").values, index=t[0].astype(str).str.strip())
    x = pd.read_excel(os.path.join(inp, "crosswalk", "isco_soc_crosswalk.xlsx"), dtype=str)
    x["i2"] = x.iloc[:, 0].str.strip().str[:2]          # two codes have three digits (211, 315)
    x["soc"] = x["occ_code"].str.strip()
    x = x.drop_duplicates(["i2", "soc"])
    s["arntz"] = x.i2.map(pot).groupby(x.soc).mean()
    w = onet(inp, 21, "Work Context.txt")
    w = w[(w["Element ID"] == "4.C.3.b.2") & (w["Scale ID"] == "CX")]
    s["degree_automation"] = w.groupby("soc")["Data Value"].mean()
    m = pd.read_csv(os.path.join(inp, "sml", "SML_score.csv"))
    s["sml"] = m.groupby(m.occ_code.str[:7])[sml_column].mean()
    f = pd.read_excel(os.path.join(inp, "felten", "Simulation_Data_Results_Occupations.xls"))
    s["felten"] = f.set_index("occ_code").avg_wtd_impact
    k = pd.read_stata(os.path.join(inp, "webb", "onet_to_occ1990dd.dta"), convert_categoricals=False)
    e = pd.read_csv(os.path.join(inp, "webb", "exposure_by_occ1990dd_lswt2010.csv")).set_index("occ1990dd")
    for c in ("ai", "robot", "software"):
        s["webb_" + c] = k.occ1990dd.map(e["pct_" + c]).groupby(k.onetsoccode.str[:7]).mean()
    return s


def group_scores(inp, emp, weighted=True, sml_column="sdmSML"):
    s = occupation_scores(inp, sml_column)
    g = pd.DataFrame({c: to_group(s[c], emp, weighted) for c in SCORES})
    return g[~g.index.isin(["55"])]       # military occupations are not in the outcome file


def skill_profiles(inp):
    out = {}
    for y in YEARS:
        parts = []
        for t in IM_TABLES:
            x = onet(inp, y - 1995, t)
            x = x[x["Scale ID"] == "IM"]
            parts.append((x.pivot_table(index="soc", columns="Element ID", values="Data Value") - 1) / 4)
        p = pd.concat(parts, axis=1)
        out[y] = p[p.index.str[:2] != "55"]
    return out


def first_components(X, k=10):
    Z = X - X.mean()
    U, d, _ = np.linalg.svd(Z.values, full_matrices=False)
    return pd.DataFrame(U[:, :k] * d[:k], index=X.index, columns=[f"pc{i+1}" for i in range(k)]), float((d[:k] ** 2).sum() / (d ** 2).sum())


def group_components(prof, emp, how="simple"):
    """how: simple (frozen), weighted, or occupation (components of single occupations, then simple means)."""
    if how == "occupation":
        X = pd.concat(prof, names=["year", "soc"])
        pc, share = first_components(X)
        soc = pc.index.get_level_values("soc")
        return pc.groupby([pc.index.get_level_values("year"), soc.str[:2]]).mean().rename_axis(["year", "group"]), share
    X = pd.concat({y: p.apply(lambda c: to_group(c, emp, how == "weighted")) for y, p in prof.items()}, names=["year", "group"])
    return first_components(X)


def bachelor_share(inp, emp, weighted=True, and_above=False):
    out = {}
    for y in YEARS:
        x = onet(inp, y - 1995, "Education, Training, and Experience.txt")
        x = x[x["Scale ID"] == "RL"]
        p = x.pivot_table(index="soc", columns="Category", values="Data Value") / 100
        v = p.loc[:, 6:].sum(axis=1) if and_above else p[6]
        out[y] = to_group(v, emp, weighted)
    s = pd.concat(out, names=["year", "group"])
    return s[s.index.get_level_values("group") != "55"].rename("college")
