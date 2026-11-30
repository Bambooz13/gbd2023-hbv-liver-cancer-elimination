# date/ — raw input data (download yourself; not redistributed)

This folder is deliberately named `date` (not `data`): every script
hard-codes the path, so keep the name.

GBD 2023 estimates are available free of charge for non-commercial use from
IHME but may not be redistributed, so this repository ships no raw CSVs.
Download the slices below and place them here.

## 1. GBD 2023 Results Tool (https://vizhub.healthdata.org/gbd-results/)

Common settings for all queries — GBD estimate: Cause of death or injury;
Cause: **Liver cancer due to hepatitis B** (B.1.12.1); Years: 1990–2023
(all); Metrics: Number and Rate.

| Slice | Locations | Ages | Sexes | Measures | Used by |
|---|---|---|---|---|---|
| A | 204 countries and territories | All ages + Age-standardized | Male, Female, Both | Deaths, Incidence, DALYs | 05 |
| B | 204 countries and territories | 18 five-year groups (10–14 … 95+) | Both | Deaths | 05, 24 |
| C | Global + 21 GBD regions | All ages + Age-standardized | Male, Female, Both | Deaths, Incidence, DALYs | 01, 08 |
| SDI | 5 SDI quintiles | All ages + Age-standardized | Male, Female, Both | Deaths, Incidence, DALYs | 08 |
| Aggregate age-specific | Global + 21 regions + 5 SDI quintiles | 18 five-year groups | Both | Deaths | 15, 24 |

Large queries arrive split into several files; keep all parts. Cleaning
scripts match inputs by filename patterns — see the docstrings at the top
of `scripts/01_clean.py`, `05_clean_national.py`, `08_clean_regional_v2.py`,
and `24_bapc_prepare.py` for the expected patterns, and adjust the glob at
the top of those scripts if your download names differ.

Caveats that bit us (checks are built into the cleaning scripts):
- Verify `cause_name` on every file before use — it is easy to download
  *All causes* by mistake.
- The GBD location tree contains super-regions and regions with identical
  names (e.g., *South Asia* appears as both); match on `location_id`.
- SDI quintiles are built from subnational units; a large country can span
  several quintiles, so national estimates do not nest within quintiles.

## 2. SDI covariate files (GHDx)

From the GBD 2023 covariates record on https://ghdx.healthdata.org/:
`IHME_GBD_2023_SDI_1950_2023_*.csv` — the SDI values file (authoritative
`location_id` → English name mapping used by `01_clean.py`), the quintile
assignment file, and the codebook.

## 3. Natural Earth boundaries (`date/naturalearth/`)

1:50m Admin 0 – Countries shapefile, public domain, from
https://www.naturalearthdata.com/ (used by Figures 2 and 6). Tokelau has
no polygon at this resolution; the scripts report it as the only
non-displayable territory.
