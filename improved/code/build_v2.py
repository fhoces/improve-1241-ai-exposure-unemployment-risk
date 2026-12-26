"""Second version: exposure scores by state, year and major group, from the BLS OEWS state tables of May 2010 to May 2020.

Paths are arguments. The functions of the first version (build.py) are used unchanged for the scores of single occupations.
Rules written down here (and in log/frozen-v2.txt):
- Employment: column TOT_EMP of the detailed rows of each state table (May of each year), the 50 states only (DC, Guam,
  Puerto Rico and the Virgin Islands are not in the outcome file).
- Suppressed counts ("**" or any value that is not a number): the row is left out of the sums. Counted and reported.
- Codes are brought to the SOC 2010 six-digit codes of the scores by four rules, in this order:
    1 the code is a SOC 2010 detailed code: itself;
    2 the code is an O*NET-SOC 2009 code (SOC 2000 based, files of 2010 and 2011): the SOC 2010 codes it maps to (O*NET crosswalk);
    3 the code is a SOC 2018 code (files of 2019 and 2020): the SOC 2010 codes that map to it (BLS crosswalk);
    4 an OEWS aggregate (for example 13-1020, 51-2098): the SOC 2010 or 2018 codes with the same first six characters that are not
      listed on their own in that year's table, each mapped by rules 1 and 3.
  A code that none of the rules maps is lost; its employment is counted and reported by year.
- The score of a table row is the simple mean of the scores of the SOC 2010 codes it maps to (over those that have the score).
"""
import io
import os
import zipfile
import numpy as np
import pandas as pd

import build as b

YEARS = list(range(2010, 2021))
NOT_STATES = {"DC", "GU", "PR", "VI"}
SCORE_COLUMNS = ["Acemoglu & Autor Comp.Use", "Acemoglu & Autor R.Cog.", "Acemoglu & Autor R.Man.", "Frey & Osborne auto",
                 "Arntz et al auto", "ONET Automation Deg.Auto.", "Brynjolfsson et al SML", "Felten et al AI", "Webb AI",
                 "Webb Robot", "Webb Software"]          # same order as build.SCORES


def state_table(inp, year):
    """Detailed rows and major-group rows of one state table: st, code, emp (NaN when suppressed)."""
    p = os.path.join(inp, "oews_state", f"oesm{year % 100:02d}st.zip")
    if not os.path.exists(p):
        raise SystemExit(f"STOP: input missing: oews_state/oesm{year % 100:02d}st.zip")
    z = zipfile.ZipFile(p)
    n = [q for q in z.namelist() if os.path.basename(q).lower().startswith("state_m")]
    if len(n) != 1:
        raise SystemExit(f"STOP: no single state table in {p}")
    d = pd.read_excel(io.BytesIO(z.read(n[0])), dtype=str)
    d.columns = [c.lower().strip() for c in d.columns]
    if "st" not in d:                       # 2019 and 2020: state names only; abbreviations from the authors' outcome file
        r = pd.read_csv(os.path.join(inp, "risk", "demoData_unemploymentRisk.csv"), usecols=["state", "st"]).drop_duplicates()
        d["st"] = d.area_title.map(dict(zip(r.state, r.st))).fillna("not a state")
        d = d[d.st != "not a state"]
    g = [c for c in ("o_group", "occ_group", "group") if c in d][0]
    d = d.rename(columns={"occ_code": "code"})
    d = d[~d.st.isin(NOT_STATES)]
    d["emp"] = pd.to_numeric(d.tot_emp.str.replace(",", "", regex=False), errors="coerce")
    kind = d[g].fillna("detailed").str.lower()
    det = d[(kind == "detailed") & ~d.code.str.endswith("0000")][["st", "code", "emp"]].copy()
    major = d[(kind == "major") & d.code.str.endswith("0000")][["st", "code", "emp"]].copy()
    major["group"] = major.code.str[:2]
    det["year"], major["year"] = year, year
    return det, major


def all_tables(inp, cache=None):
    if cache and os.path.exists(cache):
        z = pd.read_pickle(cache)
        return z["det"], z["major"]
    parts = [state_table(inp, y) for y in YEARS]
    det = pd.concat([p[0] for p in parts], ignore_index=True)
    major = pd.concat([p[1] for p in parts], ignore_index=True)
    if cache:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        pd.to_pickle({"det": det, "major": major}, cache)
    return det, major


def soc_lists(inp):
    x = pd.read_excel(os.path.join(inp, "crosswalk", "soc_2010_to_2018_crosswalk.xlsx"), header=None, dtype=str)
    h = x.index[x[0].astype(str).str.strip() == "2010 SOC Code"][0]
    x = x.iloc[h + 1:, [0, 2]].dropna()
    x.columns = ["s10", "s18"]
    x = x.apply(lambda c: c.str.strip())
    o = pd.read_csv(os.path.join(inp, "crosswalk", "onet_2009_to_2010_crosswalk.csv"), dtype=str)
    o = pd.DataFrame({"s09": o.iloc[:, 0].str[:7], "s10": o.iloc[:, 2].str[:7]}).drop_duplicates()
    return x, o


def code_map(inp, det):
    """Map of (year, code) to a tuple of SOC 2010 codes, and the rule used (0 = lost)."""
    x, o = soc_lists(inp)
    S10, S18 = set(x.s10), set(x.s18)
    from18 = x.groupby("s18").s10.apply(lambda s: tuple(sorted(set(s))))
    from09 = o[o.s10.isin(S10)].groupby("s09").s10.apply(lambda s: tuple(sorted(set(s))))
    out = []
    for y, codes in det.groupby("year").code:
        listed = set(codes)
        for c in sorted(listed):
            if c in S10:
                t, r = (c,), 1
            elif c in from09.index and y <= 2011:
                t, r = from09[c], 2
            elif c in from18.index:
                t, r = from18[c], 3
            else:
                mem = sorted(m for m in (S10 | S18) if m[:6] == c[:6] and m not in listed)
                t = tuple(sorted({s for m in mem for s in ((m,) if m in S10 else from18.get(m, ()))}))
                r = 4 if t else 0
            out.append((y, c, t, r))
    return pd.DataFrame(out, columns=["year", "code", "soc10", "rule"])


def unit_scores(occ, cmap, mapped=True):
    """Score of each (year, code) of the tables: mean of its SOC 2010 codes. mapped=False: the code as listed, nothing mapped."""
    rows = []
    for y, c, t in zip(cmap.year, cmap.code, cmap.soc10):
        t = list(t) if mapped else [c]
        rows.append([y, c] + [occ[k].reindex(t).mean() for k in b.SCORES])
    return pd.DataFrame(rows, columns=["year", "code"] + b.SCORES)


def occupation_scores(inp, digits="mean"):
    """digits='mean': the first version (8-digit values to 6 digits by a simple mean). digits='00': only the .00 code."""
    s = b.occupation_scores(inp)
    if digits == "mean":
        return s
    w = b.onet(inp, 21, "Work Context.txt")
    w = w[(w["Element ID"] == "4.C.3.b.2") & (w["Scale ID"] == "CX") & w.iloc[:, 0].str.endswith(".00")]
    s["degree_automation"] = w.groupby("soc")["Data Value"].mean()
    m = pd.read_csv(os.path.join(inp, "sml", "SML_score.csv"))
    m = m[m.occ_code.str.endswith(".00")]
    s["sml"] = m.groupby(m.occ_code.str[:7])["sdmSML"].mean()
    k = pd.read_stata(os.path.join(inp, "webb", "onet_to_occ1990dd.dta"), convert_categoricals=False)
    k = k[k.onetsoccode.str.endswith(".00")]
    e = pd.read_csv(os.path.join(inp, "webb", "exposure_by_occ1990dd_lswt2010.csv")).set_index("occ1990dd")
    for c in ("ai", "robot", "software"):
        s["webb_" + c] = k.occ1990dd.map(e["pct_" + c]).groupby(k.onetsoccode.str[:7]).mean()
    return s


def group_scores(det, major, us, denom="scored", fixed_year=None, level="group"):
    """Score by (st, year, group) or by (st, year) when level='state'.
    denom: 'scored' = weighted mean over the rows that have the score; 'all' = over all rows with a count (rows without a score add 0);
    'major' = the published major-group (or all-occupation) count of the table."""
    d = det.dropna(subset=["emp"]).merge(us, on=["year", "code"], how="left")
    if fixed_year is not None:
        d = d[d.year == fixed_year]
    d["group"] = d.code.str[:2] if level == "group" else "all"
    keys = ["st", "year", "group"]
    out = {}
    for k in b.SCORES:
        has = d[k].notna()
        num = (d[k].fillna(0) * d.emp).groupby([d[c] for c in keys]).sum()
        if denom == "scored":
            den = d.emp.where(has).groupby([d[c] for c in keys]).sum()
        elif denom == "all":
            den = d.emp.groupby([d[c] for c in keys]).sum()
        else:
            m = major.copy() if level == "group" else major.groupby(["st", "year"], as_index=False).emp.sum().assign(group="all")
            if fixed_year is not None:
                m = m[m.year == fixed_year]
            den = m.set_index(keys).emp.reindex(num.index)
        out[k] = num / den.replace(0, np.nan)
    g = pd.DataFrame(out)
    if fixed_year is not None:
        g = pd.concat({y: g.droplevel("year") for y in YEARS}, names=["year"]).reorder_levels(keys)
    return g


def lost_by_year(det, cmap):
    d = det.merge(cmap, on=["year", "code"], how="left")
    t = d.groupby("year").apply(lambda q: pd.Series({
        "codes": q.code.nunique(),
        "codes_lost": q.code[q.rule == 0].nunique(),
        "emp_share_lost": q.emp[q.rule == 0].sum() / q.emp.sum(),
        "codes_rule2": q.code[q.rule == 2].nunique(), "codes_rule3": q.code[q.rule == 3].nunique(), "codes_rule4": q.code[q.rule == 4].nunique(),
        "rows_suppressed": int(q.emp.isna().sum()), "rows": len(q)}), include_groups=False)
    return t


CANDIDATES = {  # name: (denominator, fixed year, codes mapped)
    "A1": ("scored", None, True), "A2": ("scored", 2016, True), "A3": ("all", None, True),
    "A4": ("major", None, True), "A5": ("scored", None, False), "A6": ("all", None, False)}


def authors_state_file(inp):
    a = pd.read_csv(os.path.join(inp, "risk", "demoData_automationByState.csv"), index_col=0)
    return a.set_index(["state", "year"])


def candidate_scores(inp, det, major, cmap, agg, digits, level, occ=None):
    occ = occ if occ is not None else occupation_scores(inp, "mean" if digits == "D1" else "00")
    denom, fixed, mapped = CANDIDATES[agg]
    return group_scores(det, major, unit_scores(occ, cmap, mapped), denom, fixed, "group" if level == "G11" else "state")


def calibration(inp, det, major, cmap):
    """Fit of each candidate against the authors' state file (all rows, 11 score columns). Returns the fit table and cell errors."""
    a = authors_state_file(inp)
    T = a[SCORE_COLUMNS].values
    fits, cols = [], {}
    occs = {"D1": occupation_scores(inp, "mean"), "D2": occupation_scores(inp, "00")}
    for level in ("G11", "ALL"):
        for agg in CANDIDATES:
            for digits in ("D1", "D2"):
                g = candidate_scores(inp, det, major, cmap, agg, digits, level, occs[digits])
                g = g.xs("11" if level == "G11" else "all", level="group")
                O = g.reindex(pd.MultiIndex.from_arrays([a.index.get_level_values(0), a.index.get_level_values(1)])).values
                e = np.abs(O - T) / np.abs(T)
                name = f"{level} {agg} {digits}"
                fits.append((name, np.nanmedian(e), np.nanmean(e <= 0.01), int(np.isnan(e).sum())))
                cols[name] = np.nanmedian(e, axis=0)
    F = pd.DataFrame(fits, columns=["candidate", "median_rel_error", "share_within_1pct", "cells_missing"])
    C = pd.DataFrame(cols, index=b.SCORES).T
    return F, C
