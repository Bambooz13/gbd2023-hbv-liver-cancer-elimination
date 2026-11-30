"""Profile the supplementary GBD downloads: dimensions per file."""
import sys
import pandas as pd

for path in sys.argv[1:]:
    df = pd.read_csv(path)
    print("=" * 80)
    print("FILE:", path)
    print("rows:", len(df))
    for col in ["cause_name", "measure_name", "metric_name", "sex_name", "age_name"]:
        vals = sorted(df[col].astype(str).unique())
        print(f"{col} ({len(vals)}):", " | ".join(vals[:25]), "..." if len(vals) > 25 else "")
    locs = sorted(df["location_name"].astype(str).unique())
    print(f"locations ({len(locs)}):", " | ".join(locs[:8]), "...")
    yrs = sorted(df["year"].unique())
    print(f"years ({len(yrs)}): {yrs[0]}-{yrs[-1]}")
    # cross-tab: per cause, which measures/ages
    for c in sorted(df["cause_name"].unique()):
        sub = df[df["cause_name"] == c]
        print(f"  cause={c}: rows={len(sub)}, measures={sorted(sub['measure_name'].unique())}, "
          f"ages={len(sub['age_name'].unique())}, locs={len(sub['location_name'].unique())}, "
          f"sexes={sorted(sub['sex_name'].unique())}, metrics={sorted(sub['metric_name'].unique())}")
