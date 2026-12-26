# Improvement of "AI exposure predicts unemployment risk: A new approach to technology-driven job loss" (Frank, Ahn and Moro)

Preprint arXiv 2308.02624, version 1 (August 2023). The article is PNAS Nexus 4(4), pgaf107 (2025).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper by
the census project, for the regressions of Figure 2B. The main number does not come out: the exposure scores add 25.7 percentage points of explained
variation here, against 18.3 in the paper. Our first scores have one value per occupation group, while the paper points to scores that also differ by state or
year. A second version weights the scores by state employment of each year (BLS state tables, May 2010 to May 2020): 22.5 points, closer, still a miss.
Everything is in `improved/`. It holds none of the authors' materials, no input data and no table of scores.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2308.02624 (preprint) and https://doi.org/10.1093/pnasnexus/pgaf107 (article).
- **The authors' data**: https://github.com/mrfrank8176/unemploymentRisk. It holds the unemployment risk by state, month and occupation group. No code and
  no licence.
- **O*NET releases 15.0 to 25.0** (public): https://www.onetcenter.org/db_releases.html.
- **Exposure scores**: the pages of their authors, listed in section 7 of the report.
- **State employment, May 2010 to May 2020** (OEWS state tables, oesm10st.zip to oesm20st.zip), the BLS SOC 2010 to 2018 crosswalk (https://www.bls.gov/soc/2018/), both by browser, and the
  O*NET-SOC 2009 to 2010 crosswalk (https://www.onetcenter.org/taxonomy/2010/walk.html), for the second version.
- **National employment of May 2016 and the ISCO-08 to SOC crosswalk** (US Bureau of Labor Statistics): https://www.bls.gov/oes/tables.htm and
  https://www.bls.gov/soc/isco_soc_crosswalk.xls, by browser.

The address, date and sha256 of every file are in `improved/inputs/SOURCES.tsv`.

## Running

Python 3.11 with pandas, numpy, scikit-learn, openpyxl and xlrd. From `improved/`, with the files in one folder under the names of `inputs/SOURCES.tsv`:

    python3 -I code/run_all.py <inputs folder>              # about one minute
    python3 -I test/second_version.py <inputs folder>       # the main numbers a second time, by other code
    bash test/run_tests.sh <inputs folder>                  # tests that must fail
    python3 -I code/run_v2.py <inputs folder>               # second version, scores by state and year
    bash test/run_tests_v2.sh <inputs folder>               # its tests that must fail
