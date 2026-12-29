#!/usr/bin/env python3
"""
Episode 2 / portfolio: Hotel Booking Demand cleaning pipeline.
Source: Kaggle "Hotel booking demand" by Jesse Mostipak (CC BY 4.0),
originally Antonio, Almeida & Nunes, Data in Brief 22 (2019) 41-49.
Downloaded directly from Kaggle's public API endpoint on 2026-12-29
(no credentials): https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand

Design decisions (taught in the video):
- Exact duplicate rows are FLAGGED, not deleted. There is no booking ID,
  and duplicates concentrate in Groups / Non Refund bookings, so many are
  plausibly separate rooms in one group booking. Deleting them would
  understate bookings and distort cancellation KPIs.
- Rows with zero guests and/or zero nights are impossible stays; they are
  moved to an excluded-rows audit file, not silently dropped.
- ADR outliers (negative, or >1000 when the next-highest value is 510)
  stay in the file but are flagged adr_valid=0 and excluded from ADR /
  revenue averages. Zero ADR is kept (complimentary / staff stays exist).
"""
import json, shutil
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path.home() / "workspace/goals/h-consultation-daily-youtube-and-facebook-content"
HID = ROOT / "hidden_files/episode-02"
FILES = ROOT / "files/episode-02"
RAW = HID / "raw/hotel_bookings.csv"

MONTHS = {m: i + 1 for i, m in enumerate(
    ["January","February","March","April","May","June","July","August",
     "September","October","November","December"])}
MONTH_NAMES = list(MONTHS.keys())

log = []
def step(name, detail, count):
    log.append({"step": name, "detail": detail, "count": int(count)})
    print(f"{name}: {count} — {detail}")

# Read as text first so NULL / Undefined / NA are visible, not auto-hidden.
raw_text = pd.read_csv(RAW, dtype=str, keep_default_na=False)
raw_rows, raw_cols = raw_text.shape
step("0. Raw file loaded", f"{raw_rows:,} rows x {raw_cols} columns as downloaded from Kaggle", raw_rows)

df = raw_text.copy()
# 1. Trim whitespace in text cells
trimmed = 0
for c in df.columns:
    before = df[c].copy()
    df[c] = df[c].str.strip()
    trimmed += int((before != df[c]).sum())
step("1. Trim whitespace (Excel: TRIM / Find & Replace)", "cells changed by trimming leading/trailing spaces", trimmed)

# 2. Duplicate audit (flag, do not delete)
dup_extra = df.duplicated(keep="first")
group_sizes = df.groupby(list(df.columns), dropna=False).transform("size") if False else None
# group size via hashing for speed
hashes = pd.util.hash_pandas_object(df, index=False)
sizes = hashes.map(hashes.value_counts())
df["duplicate_group_size"] = sizes.values
df["is_exact_duplicate_copy"] = dup_extra.astype(int).values
step("2. Duplicate check (Excel: Remove Duplicates on a copy + COUNTIF)",
     "exact duplicate extra copies found; KEPT and flagged because there is no booking ID "
     "and duplicates concentrate in group bookings", dup_extra.sum())
step("2b. Rows belonging to a duplicate group",
     f"largest identical group = {int(sizes.max())} rows", (sizes > 1).sum())

# 3. Standardise missing-value labels
replacements = {
    "country": (["", "NULL", "NA"], "Unknown"),
    "meal": (["Undefined", "", "NULL"], "Unknown"),
    "market_segment": (["Undefined", "", "NULL"], "Unknown"),
    "distribution_channel": (["Undefined", "", "NULL"], "Unknown"),
    "agent": (["NULL", "", "NA"], "Unknown"),
    "company": (["NULL", "", "NA"], "Not recorded"),
}
for col, (bad, good) in replacements.items():
    n = int(df[col].isin(bad).sum())
    df[col] = df[col].replace({b: good for b in bad})
    step(f"3. Standardise missing labels in {col} (Excel: filters + Find & Replace)",
         f"'{bad[0]}'/blank values relabelled to '{good}' so they are visible in filters and pivots", n)

# 4. Numeric types; children has literal NA
children_na = int(df["children"].isin(["NA", "", "NULL"]).sum())
df["children_was_missing"] = df["children"].isin(["NA", "", "NULL"]).astype(int)
step("4. Fix children missing values (Excel: filter blanks, fill 0 with a flag)",
     "rows where children was 'NA'; set to 0 and flagged in children_was_missing", children_na)

numeric = ["is_canceled","lead_time","arrival_date_year","arrival_date_week_number",
           "arrival_date_day_of_month","stays_in_weekend_nights","stays_in_week_nights",
           "adults","children","babies","is_repeated_guest","previous_cancellations",
           "previous_bookings_not_canceled","booking_changes","days_in_waiting_list",
           "adr","required_car_parking_spaces","total_of_special_requests"]
for c in numeric:
    df[c] = pd.to_numeric(df[c].replace({"NA": np.nan, "NULL": np.nan, "": np.nan}), errors="coerce")
df["children"] = df["children"].fillna(0)
step("5. Convert number columns stored as text (Excel: number formats / VALUE)",
     f"{len(numeric)} columns converted to numeric; agent/company kept as ID labels", len(numeric))

# 6. Build a real arrival date from year + month name + day
df["arrival_month_num"] = df["arrival_date_month"].map(MONTHS)
df["arrival_date"] = pd.to_datetime(
    dict(year=df["arrival_date_year"], month=df["arrival_month_num"],
         day=df["arrival_date_day_of_month"]), errors="coerce")
invalid_dates = int(df["arrival_date"].isna().sum())
step("6. Build arrival_date (Excel: DATE(year, MONTH(1&month), day) helper column)",
     "rows where year/month/day did not form a valid date", invalid_dates)
df["reservation_status_date"] = pd.to_datetime(df["reservation_status_date"], errors="coerce")
step("6b. Parse reservation_status_date as a date",
     "rows that failed to parse", int(df["reservation_status_date"].isna().sum()))

# 7. Helper columns
df["total_nights"] = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
df["total_guests"] = df["adults"] + df["children"] + df["babies"]
df["booking_status"] = np.select(
    [df["reservation_status"] == "Check-Out", df["reservation_status"] == "No-Show"],
    ["Completed", "No-show"], default="Canceled")
df["lead_time_band"] = pd.cut(df["lead_time"], [-1, 7, 30, 90, 180, 365, 100000],
                              labels=["0-7 days","8-30 days","31-90 days","91-180 days",
                                      "181-365 days","365+ days"]).astype(str)
step("7. Helper columns (Excel: formulas in new columns)",
     "total_nights, total_guests, booking_status, lead_time_band added", 4)

# 8. Impossible stays -> excluded audit file
zero_guests = df["total_guests"] == 0
zero_nights = df["total_nights"] == 0
invalid_stay = zero_guests | zero_nights
step("8a. Zero-guest bookings found (Excel: filter total_guests = 0)",
     "impossible stays, excluded from KPIs", zero_guests.sum())
step("8b. Zero-night bookings found (Excel: filter total_nights = 0)",
     "no stay length, excluded from KPIs", zero_nights.sum())
step("8c. Rows excluded in total (either problem; overlap counted once)",
     "moved to excluded_rows.csv for audit, not deleted silently", invalid_stay.sum())

# 9. ADR validity
adr_negative = df["adr"] < 0
adr_huge = df["adr"] > 1000
adr_zero = df["adr"] == 0
df["adr_valid"] = (~(adr_negative | adr_huge)).astype(int)
step("9a. Negative ADR rows (Excel: filter adr < 0)", "flagged adr_valid=0", adr_negative.sum())
step("9b. ADR above 1000 (next-highest value in file is 510)",
     "flagged adr_valid=0 as a likely entry error; row kept", adr_huge.sum())
step("9c. Zero ADR rows kept (complimentary/staff stays are real)",
     f"of which market_segment=Complementary: {int(((df['adr']==0)&(df['market_segment']=='Complementary')).sum())}",
     adr_zero.sum())

# 10. Revenue helpers (completed stays only count as earned)
df["estimated_room_revenue"] = np.where(
    (df["booking_status"] == "Completed") & (df["adr_valid"] == 1),
    df["adr"] * df["total_nights"], 0.0)
df["potential_room_revenue"] = np.where(df["adr_valid"] == 1,
                                        df["adr"] * df["total_nights"], 0.0)
step("10. Revenue helper columns (Excel: =IF(status=\"Completed\", adr*nights, 0))",
     "estimated_room_revenue counts completed stays only", 2)

clean = df[~invalid_stay].copy()
excluded = df[invalid_stay].copy()
clean["analysis_ready"] = 1
excluded["analysis_ready"] = 0
step("11. Final analysis-ready rows", f"from {raw_rows:,} raw rows", len(clean))

# ---- KPI definitions (single source of truth for Excel / HTML / case study / video)
comp = clean[clean["booking_status"] == "Completed"]
comp_adr = comp[comp["adr_valid"] == 1]
kpi = {
    "raw_rows": int(raw_rows), "raw_cols": int(raw_cols),
    "clean_rows": int(len(clean)), "excluded_rows": int(len(excluded)),
    "duplicate_extra_copies_flagged_kept": int(dup_extra.sum()),
    "total_bookings": int(len(clean)),
    "canceled_bookings": int((clean["is_canceled"] == 1).sum()),
    "cancellation_rate_pct": round(float(clean["is_canceled"].mean() * 100), 2),
    "completed_stays": int(len(comp)),
    "no_shows": int((clean["booking_status"] == "No-show").sum()),
    "avg_adr_completed": round(float(comp_adr["adr"].mean()), 2),
    "median_adr_completed": round(float(comp_adr["adr"].median()), 2),
    "estimated_room_revenue_completed": round(float(clean["estimated_room_revenue"].sum()), 2),
    "avg_lead_time_days": round(float(clean["lead_time"].mean()), 1),
    "median_lead_time_days": float(clean["lead_time"].median()),
    "avg_nights_completed": round(float(comp["total_nights"].mean()), 2),
    "avg_guests_completed": round(float(comp["total_guests"].mean()), 2),
    "repeat_guest_share_pct": round(float(clean["is_repeated_guest"].mean() * 100), 2),
    "arrival_from": str(clean["arrival_date"].min().date()),
    "arrival_to": str(clean["arrival_date"].max().date()),
}

def agg(frame, by, order=None):
    g = frame.groupby(by, dropna=False)
    out = pd.DataFrame({
        "bookings": g.size(),
        "canceled": g["is_canceled"].sum(),
        "cancellation_rate_pct": (g["is_canceled"].mean() * 100).round(2),
        "completed": g.apply(lambda x: (x["booking_status"] == "Completed").sum()),
        "avg_adr_completed": g.apply(
            lambda x: x[(x["booking_status"] == "Completed") & (x["adr_valid"] == 1)]["adr"].mean() ).round(2),
        "estimated_room_revenue": g["estimated_room_revenue"].sum().round(2),
        "avg_lead_time": g["lead_time"].mean().round(1),
        "avg_nights_completed": g.apply(
            lambda x: x[x["booking_status"] == "Completed"]["total_nights"].mean() ).round(2),
    }).reset_index()
    if order:
        out[by] = pd.Categorical(out[by], categories=order, ordered=True)
        out = out.sort_values(by)
        out[by] = out[by].astype(str)
    return out

tables = {
    "by_hotel": agg(clean, "hotel"),
    "by_month": agg(clean, "arrival_date_month", MONTH_NAMES),
    "by_market_segment": agg(clean, "market_segment").sort_values("bookings", ascending=False),
    "by_deposit_type": agg(clean, "deposit_type"),
    "by_lead_time_band": agg(clean, "lead_time_band",
                             ["0-7 days","8-30 days","31-90 days","91-180 days","181-365 days","365+ days"]),
    "by_customer_type": agg(clean, "customer_type").sort_values("bookings", ascending=False),
    "by_channel": agg(clean, "distribution_channel").sort_values("bookings", ascending=False),
    "by_country_top12": agg(clean, "country").sort_values("bookings", ascending=False).head(12),
    "by_special_requests": agg(clean, "total_of_special_requests"),
    "by_year_month": agg(clean.assign(year_month=clean["arrival_date"].dt.strftime("%Y-%m")), "year_month"),
}
# extra insight cuts
clean["has_previous_cancellation"] = np.where(clean["previous_cancellations"] > 0, "Yes", "No")
clean["made_booking_changes"] = np.where(clean["booking_changes"] > 0, "Yes", "No")
clean["repeat_guest_label"] = np.where(clean["is_repeated_guest"] == 1, "Repeat guest", "New guest")
tables["by_previous_cancellation"] = agg(clean, "has_previous_cancellation")
tables["by_booking_changes"] = agg(clean, "made_booking_changes")
tables["by_repeat_guest"] = agg(clean, "repeat_guest_label")
# sensitivity: what blind deduplication would do
dedup = clean[clean["is_exact_duplicate_copy"] == 0]
kpi["sensitivity_if_duplicates_deleted"] = {
    "rows": int(len(dedup)),
    "cancellation_rate_pct": round(float(dedup["is_canceled"].mean() * 100), 2),
    "non_refund_bookings_before": int((clean["deposit_type"] == "Non Refund").sum()),
    "non_refund_bookings_after": int((dedup["deposit_type"] == "Non Refund").sum()),
}

stats = {"kpi": kpi, "cleaning_log": log,
         "tables": {k: v.to_dict("records") for k, v in tables.items()}}
(HID / "stats.json").write_text(json.dumps(stats, indent=1, default=str))
for name, t in tables.items():
    t.to_csv(HID / f"summary_tables/{name}.csv", index=False)

# ---- write dataset pack
ds = FILES / "dataset"
shutil.copy(RAW, ds / "hotel_bookings_raw.csv")
out_cols = [c for c in clean.columns if c not in
            ("has_previous_cancellation", "made_booking_changes", "repeat_guest_label")]
clean[out_cols].to_csv(ds / "hotel_bookings_cleaned.csv", index=False)
excluded[out_cols].to_csv(ds / "excluded_rows.csv", index=False)
shutil.copy(Path(__file__), ds / "clean_data.py")
print(json.dumps(kpi, indent=1))
for name, t in tables.items():
    print("\n==", name); print(t.to_string(index=False))
