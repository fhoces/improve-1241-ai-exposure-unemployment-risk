# Improvement report: AI exposure and unemployment risk

| | |
|---|---|
| Study | AI exposure predicts unemployment risk: A new approach to technology-driven job loss |
| Authors | Morgan R. Frank, Yong-Yeol Ahn and Esteban Moro, 2025 |
| Version used | Preprint, arXiv 2308.02624, version 1 (August 2023), https://arxiv.org/abs/2308.02624. The article is PNAS Nexus 4(4), pgaf107, https://doi.org/10.1093/pnasnexus/pgaf107 |
| Census score before | 4 of 7: the authors posted the unemployment risk data, but no code |
| Census score after | 5 of 7: code written by the census project runs from the authors' data and public scores, and the main number does not come out; mark "our code" |
| Date | 25 December 2026 |
| Done by | Claude Opus 5.6 (code, checks, report), under the census project's improvement protocol |
| Cost | 5.76 dollars at API list prices: 1.91 for the searches, the code and its checks and 3.85 for the second check and this repository |

## 1. Summary
The authors posted their data on unemployment risk, but not the exposure scores by occupation group, the skill components or any code. We collected the scores and the O*NET releases from public files and wrote the regressions.
The exposure scores add 25.7 percentage points to the explained variation here, against 18.3 in the paper, so the main number is a miss.
The baseline is close (56.2 percent here, 57.9 in the paper). The full model explains more here (81.9 against 76.2 percent).
One input is not the one the paper points to. We weight by national employment, so each occupation group has one score. The paper's Figure 5 implies scores that also differ by state or year. The gap may come from this.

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
- It does not build the unemployment risk again from the reports of the state unemployment offices. It uses the authors' file. Level 7 is therefore out of reach.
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
