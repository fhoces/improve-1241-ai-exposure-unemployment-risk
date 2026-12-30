# Improvement report: AI exposure and unemployment risk

| | |
|---|---|
| Study | AI exposure predicts unemployment risk: A new approach to technology-driven job loss |
| Authors | Morgan R. Frank, Yong-Yeol Ahn and Esteban Moro, 2025 |
| Version used | Preprint, arXiv 2308.02624, version 1 (August 2023), https://arxiv.org/abs/2308.02624. The article is PNAS Nexus 4(4), pgaf107, https://doi.org/10.1093/pnasnexus/pgaf107 |
| Census score before | 3 of 6: the authors posted the unemployment risk data, but no code |
| Census score after | 4 of 6: code written by the census project runs from the authors' data and public scores, and the main number does not come out; mark "our code" |
| Date | 25 December 2026; second version 26 December 2026 |
| Done by | Claude Opus 5.6 (code, checks, report), under the census project's improvement protocol; second version by Claude Opus 5.5, checked by a separate agent |
| Cost | 11.75 dollars at API list prices: 5.76 for the first version (1.91 for the searches, the code and its checks, 3.85 for the second check and this repository) and 5.99 for the second version (3.27 for the code and its checks, 2.72 for its second check) |

## 1. Summary
The authors posted their data on unemployment risk, but not the exposure scores by occupation group, the skill components or any code. We collected the scores and the O*NET releases from public files and wrote the regressions.
The exposure scores add 25.7 percentage points to the explained variation here, against 18.3 in the paper, so the main number is a miss.
The baseline is close (56.2 percent here, 57.9 in the paper). The full model explains more here (81.9 against 76.2 percent).
One input is not the one the paper points to. We weight by national employment, so each occupation group has one score. The paper's Figure 5 implies scores that also differ by state or year. The gap may come from this.
A second version (26 December 2026, section 10) gives each group scores by state and year, weighted by the BLS state employment tables of May 2010 to May 2020. The scores then add 22.5 points: closer to 18.3, but still a miss, so the level stays 4.

## 2. What the authors published
- Repository https://github.com/mrfrank8176/unemploymentRisk, last changed in December 2022: a readme and two data files. One holds unemployment risk by state, month and major occupation group
  (140,274 rows, the number in the paper). The other holds exposure scores by state. There is no code and no licence.
- A second repository holds the web page of an interactive map.
- The article says that data and code will be posted in the repository upon publication. On 25 December 2026 it held no code.
- Searched on 25 December 2026: the repositories of the first author, GitHub by title and by name, and DataCite. Nothing further was found.

## 3. What was improved
- `code/build.py` makes the regressors for the 22 major occupation groups: 11 exposure scores of six groups of authors and O*NET, ten principal components of 161 O*NET skill ratings for 2010 to 2020,
  and the share of workers with a bachelor's degree.
- `code/run_all.py` fits the three models of Figure 2B and the eight single-study models of the supplement on the authors' own outcome. It then runs the variants and the diagnostics.
- Two columns were identified from the authors' state file before any regression. Its averages are close to national averages over management occupations. On that basis the education share counts bachelor's
  degrees alone, and the machine learning score is its spread within an occupation.

## 4. How it was checked
All choices and the match rule were written down before any regression was run. The rule was 4 percent around 18.3 points.

| Number | Here | Paper | Within 4 percent |
|---|---|---|---|
| Points added by the scores (main number) | 25.7 | 18.3 | no |
| Rows | 140,274 | 140,274 | yes |
| R2, baseline | 0.562 | 0.579 | yes |
| R2, baseline and scores | 0.819 | 0.762 | no |
| R2, scores alone | 0.344 | 0.291 | no |
| Skill variation in ten components | 0.951 | 0.96 | yes |
| R2, Acemoglu and Autor | 0.080 | 0.028 | no |
| R2, share with a bachelor's degree | 0.022 | 0.018 | no |
| R2, Frey and Osborne | 0.013 | 0.001 | no |
| R2, Arntz et al. | 0.041 | 0.107 | no |
| R2, degree of automation | 0.029 | 0.023 | no |
| R2, suitability for machine learning | 0.001 | 0.007 | no |
| R2, Felten et al. | 0.043 | 0.012 | no |
| R2, Webb | 0.102 | 0.089 | no |

- The direction agrees: the scores together explain far more than any single one, and they add to the baseline.
- None of the ten variants gives 18.3 points. They run from 19.6 to 27.4 (`out/variants.tsv`). The nearest, 19.6, takes the education share as a simple mean over occupations.
- Diagnostic 1. In this rebuild the scores differ only between the 22 occupation groups. A model with one effect for each group explains 84.1 percent, so scores of this kind cannot add more than 28.0 points to our baseline.
- Diagnostic 2. We gave each group the scores of another group at random, 200 times. The shuffled scores add 25.9 points on average (14.8 to 27.8), and 70 percent of the draws add at least as much as the
  true ones. In this rebuild the points added are therefore no evidence for or against the scores: 11 numbers for each of 22 groups fit well whatever they measure. The result is about our version only. It was not tested on the authors' scores, which seem to differ by state or year as well.
- Tests that must fail do fail: a missing file, a changed byte, a tenth of the rows removed, and an outcome in levels instead of logs.
- Second check, 25 December 2026. A second helper wrote the main numbers again from the frozen choices, without seeing the first program, and got 25.7 points, 0.562, 0.819 and 0.344
  (`test/second_version.py`). The comparison found one slip: two three-digit codes of the crosswalk lost their group. It is corrected, and the main number moved from 25.718 to 25.716.
- Two errors planted on purpose (scores moved to the next group, month effects left out) did not change any line of the comparison with the paper from passed to failed. The second version showed both.
- In the authors' state file, nine of the 11 scores have in 2016 almost the size of our score for management occupations. The sources and scales of those nine therefore agree.
- In the paper's six models with a single variable, the R2 equals the square of the coefficient, as in least squares, and the caption calls them linear regressions. The joint models are
  called lasso, and some of their coefficients are printed as zero. The penalty is not stated.
- A run from a clean copy gives the same files.

## 5. What it does not do
- It does not build the unemployment risk again from the reports of the state unemployment offices. It uses the authors' file. Level 6 is therefore out of reach.
- It does not cover the cross-validation, the state results on job separations or the results on skill change.
- It does not use employment by state. Figure 5A of the paper reports coefficients of single scores within one occupation group. That needs scores that differ by state or year inside a group. The likely source is
  employment by state, year and detailed occupation from the BLS, which must be downloaded by hand. The frozen choices had taken these tables as not needed. With them the result could be nearer or farther.
- It does not show which step causes the gap to the paper.
- It rests on the preprint. Of the article only the data statement was read, on 18 December 2026.

## 6. Choices the paper does not state
The full list with places in the paper is in `out/choices.tsv`. The ones that matter most:
- How scores of detailed occupations become one score for a major group. We weight by national employment of May 2016. A simple mean gives 25.4 points. Weights by state and year were not tried.
- The penalty of the lasso. We use least squares. Penalties of 0.0001, 0.001 and 0.01 give 25.7, 25.5 and 22.6 points.
- How the skill components are made. Employment-weighted profiles give 22.4 points, components of single occupations 27.4.
- The education share. Bachelor's degree or higher gives 21.6 points, a simple mean 19.6.
- The machine learning score. The mean of the score, in place of its spread within an occupation, gives 25.8 points.
- The source for Arntz et al. The cited 2016 paper has no table by occupation that we could use, so a 2017 file of its authors stands in. Without this score the number is 25.1.
- Two scores, degree of automation and Arntz et al., could not be matched to the size they have in the authors' state file.

## 7. How to get the data
The addresses, dates and sha256 of all files are in `inputs/SOURCES.tsv`. This repository holds no data.
- Unemployment risk: the authors' repository. No licence is stated.
- O*NET releases 15.0 to 25.0: https://www.onetcenter.org/db_releases.html
- Acemoglu and Autor, and Frey and Osborne scores: the file `data/autoScores.csv` in https://github.com/openai/GPTs-are-GPTs
- Arntz, Gregory and Zierahn: http://ftp.zew.de/pub/zew-docs/div/Results_EL_occupations.xlsx
- Webb: the author's data page. Suitability for machine learning and Felten et al.: the data appendices of the two articles of 2018.
- National employment of May 2016 (`national_M2016_dl.xlsx`): https://www.bls.gov/oes/tables.htm, by browser.
- Crosswalk from ISCO-08 to SOC 2010: https://www.bls.gov/soc/isco_soc_crosswalk.xls, by browser. The run used the copy in the published package of another study. Only the
  Arntz et al. score needs it. Without that score the number is 25.1.

## 8. How to run it
Python 3.11 with pandas 2.2, numpy 1.26, scikit-learn 1.6, openpyxl and xlrd 2.0. Put the files in one folder with the names of `inputs/SOURCES.tsv`. From the folder `improved/`:

    python3 -I code/run_all.py <inputs folder>
    python3 -I test/second_version.py <inputs folder>
    bash test/run_tests.sh <inputs folder>

The first command takes about one minute.

## 9. Files
- `code/`: the two programs, the printed values with their places, and the sha256 of the inputs.
- `out/`: checks, results, coefficients, variants, placebo draws, tests, choices. The program also writes the scores by group. That table is not in the repository, because several of its sources state no licence.
- `test/`: the tests that must fail, and the second version of the main numbers.
- `log/frozen.txt`: the choices written before any regression, with one dated correction at the end.
- `inputs/SOURCES.tsv`: the list of inputs. The inputs themselves are not included.

## 10. Second version with state employment (26 December 2026)
The project lead asked for a second version in which the exposure scores differ by state and year inside a major occupation group, as Figure 5A of the paper implies.
It uses the BLS state employment tables of May 2010 to May 2020 (OEWS), downloaded by the project lead in a browser. Everything else is as in the first version.

**Calibration, before any regression.** The authors' state file holds 11 scores for each state and year (549 rows). We compared 24 ways of building scores, written down in advance,
against all 549 rows and 11 columns, and chose by that fit alone. The best one: management occupations (group 11) of the state and year, each occupation's score times its share of the
group's employment, with occupations that have no score counted in the employment and adding nothing to the score, and codes taken as the table lists them. This is equation 1 of the
supplement applied inside a group. 58 percent of all cells agree within 1 percent, and the median gap is 0.6 percent. The scores of Webb and of Frey and Osborne agree almost exactly.
Two scores (Arntz et al., degree of automation) do not agree under any of the 24 ways, as in the first version. Averages over all occupations of a state fit far worse (median gap about 100 percent).
So the state file is the management group by state and year, and the regression uses the same rule for each of the 22 groups.

| Number | Version 2 | Version 1 | Paper | V2 within 4 percent |
|---|---|---|---|---|
| Points added by the scores (main number) | 22.5 | 25.7 | 18.3 | no |
| Rows | 140,274 | 140,274 | 140,274 | yes |
| R2, scores alone (Model 1) | 0.286 | 0.344 | 0.291 | yes |
| R2, baseline (Model 2, unchanged) | 0.562 | 0.562 | 0.579 | yes |
| R2, baseline and scores (Model 3) | 0.786 | 0.819 | 0.762 | yes |
| R2, Acemoglu and Autor | 0.087 | 0.080 | 0.028 | no |
| R2, share with a bachelor's degree (control, unchanged) | 0.022 | 0.022 | 0.018 | no |
| R2, Frey and Osborne | 0.0007 | 0.013 | 0.001 | no (rounds to 0.001) |
| R2, Arntz et al. | 0.043 | 0.041 | 0.107 | no |
| R2, degree of automation | 0.021 | 0.029 | 0.023 | no |
| R2, suitability for machine learning | 0.006 | 0.001 | 0.007 | no |
| R2, Felten et al. | 0.007 | 0.043 | 0.012 | no |
| R2, Webb | 0.085 | 0.102 | 0.089 | no (5 percent off) |

- The main number is still a miss: 22.5 points against 18.3. The level stays 4. Model 1 and Model 3 now fall within 4 percent of the paper, and six of the seven single-score values move closer (Acemoglu and Autor moves away; the education control is unchanged). (Corrected at the second check: this line first said five closer and two away.)
- Before the run we said that the bound of the first version (84.1 percent with one effect for each group) no longer caps the result. In fact Model 3 stays below it (78.6 percent). Adding 22 group effects
  to Model 3 gives 84.5 percent: most of what the scores add is still the difference between groups. About a fifth of the variation of the scores is inside groups.
- Placebo: each group was given the state and year scores of another group at random, 200 times. The shuffled scores add 18.7 points on average (7.1 to 25.4), and 17 percent of the draws add at
  least as much as the true scores. 13.5 percent of the draws fall within 4 percent of 18.3, so by the rule frozen in advance the number had to round to 18.3. It does not either way.
- Other ways of building the state scores, named in advance: codes mapped to SOC 2010 22.3 points; a mean over occupations with a score 22.7; fixed weights of May 2016 21.7.
- Figure 5C, read from a figure (about plus or minus 0.02): yearly coefficients of the three Acemoglu and Autor scores. With version 2, 29 of 33 have the sign of the figure and the correlation
  is 0.98 (version 1: 28 of 33, 0.96). In version 2 the routine manual coefficient falls in 2019, in the figure in 2018. Figure 5A is a colour map and cannot be read as numbers.
- Code lists: the tables of 2010 and 2011 use some SOC 2000 codes, those of 2019 and 2020 SOC 2018 codes. Our mapping (O*NET 2009 to 2010 crosswalk, BLS 2010 to 2018 crosswalk, and a rule for
  the tables' combined codes) loses at most 2.0 percent of employment in a year (2010 and 2011), 0.5 percent in 2012 and 2013, and 0.2 percent in 2019 and 2020. The calibration preferred codes as listed,
  without the mapping; the mapped version is a named variant.
- Counts that the tables suppress are left out of every sum (about 4 percent of the rows of a year).
- Tests that must fail do fail: a missing state table, a changed byte in a state table, a tenth of the rows removed, the outcome in levels. The scores of version 1 run through the new program give 25.72, the
  number of version 1. A run from a clean copy gives the same files.
- Still not rebuilt: the unemployment risk itself; the step that turns 18.3 into a match; the two scores that do not match the authors' state file; the lasso penalty; the cross-validation and the state results.
- Files: `code/build_v2.py`, `code/run_v2.py` (one command: `python3 -I code/run_v2.py <inputs folder>`), `test/run_tests_v2.sh`, `log/frozen-v2.txt`, `log/calibration-plan-v2.txt`, outputs in `out/v2/`.
  The scores by state, year and group are written only to `out/v2/private/` and are not in the repository.
- New inputs (addresses and sha256 in `inputs/SOURCES.tsv`): the OEWS state tables of May 2010 to May 2020, https://www.bls.gov/oes/tables.htm, by browser; the O*NET-SOC 2009 to 2010
  crosswalk, https://www.onetcenter.org/taxonomy/2010/walk.html; the BLS 2010 to 2018 SOC crosswalk, https://www.bls.gov/soc/2018/, of which the run used the copy in the published package of another study.

**Second check of the second version (26 December 2026).** A second helper, who did not build this version, first wrote its own program from the frozen notes, the paper and the inputs only, before opening ours.
It finds the same calibration (median gap 0.63 percent, 58.2 percent of cells within 1 percent, the same rule chosen) and the same main number: 22.46 points (Models 1, 2 and 3: 0.286, 0.562, 0.786).
Version 1 through that program gives 25.73. Our program, run again from a clean copy, gives the same files, and version 1 still gives 25.716. The calibration is computed before the risk file is read.
A planted error (each year given the employment table of the year before) moved the main number to 22.19, worsened the calibration fit (median gap 1.6 percent) and tripped the row check and the version 1 test.
One error in the text was corrected: the count of single-score values that move closer (six, not five). The main number did not move.
Two points for readers. First, with codes taken as the tables list them, occupations without a score carry about 4 percent of employment in 2012 to 2018, 10 percent in 2010 and 2011, and 21 percent
in 2019 and 2020 (Frey and Osborne: 13 and 26 percent). The scores of 2019 and 2020 are therefore lower, as in the authors' state file; mapping the codes gives 22.29 points instead.
Second, Figure 2B shows a coefficient for the share with a bachelor's degree in Model 1, so the paper's Model 1 includes it. Ours leaves it out; with it, Model 1 is 0.298 (paper 0.291). The main number does not use Model 1.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 4 of 6, does not change.
