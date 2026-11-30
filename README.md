# HBV-attributable liver cancer, 1990–2023, and the WHO 2030 elimination benchmark

Analysis code for:

> Zhu G, Huang Y, Huang Y, Yao X, Yang W. Global, regional, and national
> burden of liver cancer attributable to hepatitis B, 1990–2023, and
> projections to 2030 against the WHO elimination benchmark: a systematic
> analysis based on the Global Burden of Disease Study 2023.
> *(submitted; citation to be updated upon publication)*

This repository contains the full analysis pipeline: data cleaning, EAPC
estimation, Das Gupta decomposition, age-period-cohort modelling,
cross-country inequality analysis, Bayesian age-period-cohort (BAPC)
projections to 2030, benchmarking against the WHO elimination target, and
all manuscript figures.

## Requirements

**Python 3.14** (any ≥3.10 should work) with:

```
pip install -r requirements.txt
```

**R 4.6.2** with **R-INLA 26.8.7** (scripts 26 and 34 only):

```r
install.packages("INLA",
  repos = c(getOption("repos"),
            INLA = "https://inla.r-inla-download.org/R/stable"))
```

The two R scripts prepend a user library path (`.libPaths`) that will not
exist on your machine; R silently ignores non-existent paths, so they run
unmodified wherever INLA is installed.

**Map boundaries** (Figures 2 and 6): Natural Earth 1:50m Admin 0 –
Countries (public domain), from https://www.naturalearthdata.com/ —
place the unpacked shapefile under `date/naturalearth/`.

## Input data (not redistributed)

GBD 2023 estimates are redistributed by IHME under the free-of-charge
non-commercial user agreement, so raw downloads are **not** included here.
All inputs are publicly available:

- **GBD 2023 Results Tool**: https://vizhub.healthdata.org/gbd-results/
  — cause *Liver cancer due to hepatitis B*; measures Deaths, Incidence,
  DALYs; metrics Number and Rate; years 1990–2023. Required slices:
  1. 204 countries and territories — all-age + age-standardized, all three
     sex groups, all three measures;
  2. 204 countries — Deaths by 18 five-year age groups (10–14 … 95+),
     both sexes combined;
  3. Global + 21 GBD regions — all three sex groups, all three measures;
  4. 5 SDI quintiles — all three sex groups;
  5. Aggregate entities (Global, regions, SDI quintiles) — Deaths by the
     18 five-year age groups (for decomposition and BAPC; use the official
     aggregate-level download, not sums over member countries).
- **SDI covariate files** (GHDx, GBD 2023): SDI 1950–2023 values plus the
  quintile assignment and codebook files.

Place the downloaded CSVs in `date/` (the folder is deliberately named
`date`, not `data` — scripts hard-code this path). Each cleaning script's
docstring (`01`, `05`, `08`, `24`) states which files it expects; downloads
are matched by filename patterns, so either keep IHME's original filenames
listed in those docstrings or adjust the glob patterns at the top of the
cleaning scripts. `date/README.md` has details.

## Pipeline

Scripts run in numeric order; each stage writes to `output/` and later
stages read only from there. Python entry point: `python scripts/<name>.py`
from the repository root (on Windows consoles, `python -X utf8 …`).

| Stage | Scripts | What it does |
|---|---|---|
| Cleaning | 00–01, 05, 08, 13 | Validate and tidy regional / national / SDI downloads; country-name audit for mapping |
| Burden & trends | 02, 04, 06–07, 09–12 | EAPC (log-linear regression) and the numbers files behind every manuscript statement; Table 1 (11) |
| Maps | 14 | Figure 2 (ASMR 2023 and EAPC choropleths) |
| Decomposition | 15–17 | Das Gupta three-factor decomposition; Figure 3 |
| Age-period-cohort | 18–20 | Poisson APC with drift parameterization; Figure 4 |
| Inequality | 21–23 | Slope index of inequality, concentration index; Figure 5 |
| Projections | 24–30 | BAPC input preparation; NNLS recovery of GBD standard-population weights (25); INLA RW2 BAPC under two scenarios (26, R); small-country log-linear fallback and WHO-target classification (27); Figure 6; Supplementary Table S1 |
| Validation & sensitivity | 34 (R), 35–36 | Hold-out back-cast of the BAPC projections (Supplementary Table S2); pre-pandemic 1990–2019 sensitivity analysis (Supplementary Table S3) |
| Trends figure | 37 | Figure 1 (Global + 5 SDI quintiles, by sex) |
| Shared helper | panel_export.py | Exports each panel of a multi-panel figure as a separate submission file |

Every number quoted in the manuscript traces to a
`output/tables/results_numbers_*.md` file produced by the
`*_results_numbers_*` scripts.

## Notes

- Inline comments and docstrings are partly in Chinese (working language
  of the team); all outputs, labels, and logs are in English.
- Figures are written in SVG/PDF/TIFF/PNG; minus signs use U+2212.
- GBD point estimates enter the models as observed counts, so projection
  credible intervals are lower bounds on the true uncertainty (see the
  manuscript's Methods and Supplementary Methods).

## License

Code: MIT (see `LICENSE`). GBD data remain subject to the
[IHME free-of-charge non-commercial user agreement](https://www.healthdata.org/Data-tools-practices/data-practices/ihme-free-charge-non-commercial-user-agreement);
this repository does not redistribute them.
