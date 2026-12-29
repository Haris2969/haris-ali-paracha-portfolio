# Cleaning log — Hotel Booking Demand

Raw file as downloaded from Kaggle on 2026-12-29 (public download endpoint, no credentials): **119,390 rows × 32 columns**. Final analysis-ready file: **118,565 rows**. Excluded impossible stays: **825 rows** (kept in `excluded_rows.csv` for audit). Reproducible script: `clean_data.py`.

| # | Step (Excel equivalent) | Rows/cells affected | What was done and why |
|---|---|---|---|
| 1 | 0. Raw file loaded | 119,390 | 119,390 rows x 32 columns as downloaded from Kaggle |
| 2 | 1. Trim whitespace (Excel: TRIM / Find & Replace) | 0 | cells changed by trimming leading/trailing spaces |
| 3 | 2. Duplicate check (Excel: Remove Duplicates on a copy + COUNTIF) | 31,994 | exact duplicate extra copies found; KEPT and flagged because there is no booking ID and duplicates concentrate in group bookings |
| 4 | 2b. Rows belonging to a duplicate group | 40,165 | largest identical group = 180 rows |
| 5 | 3. Standardise missing labels in country (Excel: filters + Find & Replace) | 488 | ''/blank values relabelled to 'Unknown' so they are visible in filters and pivots |
| 6 | 3. Standardise missing labels in meal (Excel: filters + Find & Replace) | 1,169 | 'Undefined'/blank values relabelled to 'Unknown' so they are visible in filters and pivots |
| 7 | 3. Standardise missing labels in market_segment (Excel: filters + Find & Replace) | 2 | 'Undefined'/blank values relabelled to 'Unknown' so they are visible in filters and pivots |
| 8 | 3. Standardise missing labels in distribution_channel (Excel: filters + Find & Replace) | 5 | 'Undefined'/blank values relabelled to 'Unknown' so they are visible in filters and pivots |
| 9 | 3. Standardise missing labels in agent (Excel: filters + Find & Replace) | 16,340 | 'NULL'/blank values relabelled to 'Unknown' so they are visible in filters and pivots |
| 10 | 3. Standardise missing labels in company (Excel: filters + Find & Replace) | 112,593 | 'NULL'/blank values relabelled to 'Not recorded' so they are visible in filters and pivots |
| 11 | 4. Fix children missing values (Excel: filter blanks, fill 0 with a flag) | 4 | rows where children was 'NA'; set to 0 and flagged in children_was_missing |
| 12 | 5. Convert number columns stored as text (Excel: number formats / VALUE) | 18 | 18 columns converted to numeric; agent/company kept as ID labels |
| 13 | 6. Build arrival_date (Excel: DATE(year, MONTH(1&month), day) helper column) | 0 | rows where year/month/day did not form a valid date |
| 14 | 6b. Parse reservation_status_date as a date | 0 | rows that failed to parse |
| 15 | 7. Helper columns (Excel: formulas in new columns) | 4 | total_nights, total_guests, booking_status, lead_time_band added |
| 16 | 8a. Zero-guest bookings found (Excel: filter total_guests = 0) | 180 | impossible stays, excluded from KPIs |
| 17 | 8b. Zero-night bookings found (Excel: filter total_nights = 0) | 715 | no stay length, excluded from KPIs |
| 18 | 8c. Rows excluded in total (either problem; overlap counted once) | 825 | moved to excluded_rows.csv for audit, not deleted silently |
| 19 | 9a. Negative ADR rows (Excel: filter adr < 0) | 1 | flagged adr_valid=0 |
| 20 | 9b. ADR above 1000 (next-highest value in file is 510) | 1 | flagged adr_valid=0 as a likely entry error; row kept |
| 21 | 9c. Zero ADR rows kept (complimentary/staff stays are real) | 1,959 | of which market_segment=Complementary: 680 |
| 22 | 10. Revenue helper columns (Excel: =IF(status="Completed", adr*nights, 0)) | 2 | estimated_room_revenue counts completed stays only |
| 23 | 11. Final analysis-ready rows | 118,565 | from 119,390 raw rows |

## The duplicate decision (read this before deleting anything)

The raw file contains **31,994 exact-duplicate extra copies** (largest identical group: 180 rows). A beginner's first instinct is Remove Duplicates. We did **not** delete them, because the file has no booking ID and the duplicates concentrate in Groups and Non Refund bookings — exactly what separate rooms inside one group booking look like. Deleting them would shrink the data to 86,639 rows, cut Non Refund bookings from 14,587 to 1,038, and move the cancellation rate from 37.26% to 27.68% — a different business story built on an unproven assumption. Instead every row carries `duplicate_group_size` and `is_exact_duplicate_copy`, so anyone can reproduce the sensitivity check.

## Outlier decisions

- ADR = −6.38 (1 row) and ADR = 5,400 (1 row; next-highest value is 510): kept in file, flagged `adr_valid=0`, excluded from ADR and revenue averages.
- ADR = 0 (1,959 rows, 680 of them Complementary segment): kept — complimentary/staff stays are real.
- Zero guests (180 rows) and zero nights (715 rows): impossible stays, excluded from KPIs and saved in `excluded_rows.csv` (825 rows total, overlap counted once).

## KPI population

All dashboard KPIs use the 118,565 analysis-ready rows. Cancellation rate uses the source `is_canceled` flag, which counts no-shows (1,193) as canceled. Average ADR and estimated room revenue use completed stays with valid ADR only. Currency is not stated in the source; € assumed (Portugal).

## Teaching extract and numbered steps (Episode 2 format)

The full file has 32 columns. For a beginner Excel lesson we teach from a clearly labelled
**20-column teaching extract** (`hotel_bookings_teaching_extract_raw.csv` →
`hotel_bookings_teaching_extract_cleaned.csv`); every kept column is explained in the video and in the
workbook Column Guide. Dropped columns, with reasons: `arrival_date_week_number` (redundant once
`arrival_date` is built), `meal`, `customer_type`, `distribution_channel` (extra category columns beyond
lesson scope; `market_segment` already teaches channels), `previous_bookings_not_canceled`,
`reserved_room_type`, `assigned_room_type`, `agent` and `company` (ID columns, 16,340 and 112,593 NULLs),
`days_in_waiting_list`, `required_car_parking_spaces`, `reservation_status_date` (not needed for the KPIs).
The full 32-column raw and cleaned files remain in this pack; KPIs are identical either way.

The same numbered steps are used in the video chapters, workbook, this log and the case study:

| Step | What | Excel feature / formula | Before → after |
|---|---|---|---|
| 1 | Check duplicates | Data → Remove Duplicates on a copy | 31,994 exact-duplicate copies found; flagged and kept (no booking ID, group bookings) |
| 2 | Fix missing labels | Filters + Find & Replace | country 488 → Unknown; market_segment 2 → Unknown |
| 3 | Fix children NA + number types | Filter blanks; number formats | children NA 4 rows → 0 with flag; 18 numeric columns typed |
| 4 | Build arrival_date | `=DATE(year, MONTH(1&month), day)` | 0 invalid dates; arrivals 2015-07-01 → 2017-08-31 |
| 5 | Helper columns | `total_nights =SUM(weekend, week)`, `total_guests =SUM(adults, children, babies)` | 2 helpers added |
| 6 | Exclude impossible stays | Filters total_guests=0, total_nights=0 | 180 + 715 = 825 rows excluded → 118,565 remain |
| 7 | Flag ADR outliers | Filters adr<0, adr>1000; `adr_valid =IF(AND(adr>=0,adr<=1000),1,0)` | 1 negative (−6.38), 1 at 5,400 flagged; 1,959 zero-ADR kept |
| 8 | Revenue helper | `=IF(booking_status="Completed", adr*total_nights, 0)` | Estimated room revenue column added |
| 9 | KPI formulas | `=canceled/bookings`, `AVERAGEIFS`, `=SUM(revenue)`, `=AVERAGE(lead_time)` | 37.26% cancellation; €101.01 ADR; €25,986,976 revenue; 104.5 days |
| 10 | Charts | Summary tables + Insert → Chart | Dashboard charts built from summary tables |

Homework: download the same Kaggle dataset, keep the 20 teaching columns, repeat Steps 1–10, and
comment your cancellation rate.

## Glossary (plain English, as taught in Episode 2)

- **Dataset**: a table of information, like one big Excel sheet.
- **Row**: one horizontal line in the table; here, one row = one hotel booking.
- **Column**: one vertical line; here, one fact about every booking, like `adr`.
- **Cell**: one single box where a row and column meet.
- **Duplicate**: a row that is an exact copy of another row.
- **Missing value**: an empty or unknown answer, shown here as blank, `NULL`, `NA` or `Undefined`.
- **Filter**: temporarily showing only rows that match a condition, e.g. only City Hotel.
- **Sort**: putting rows in order, e.g. smallest to largest lead time.
- **Formula**: an instruction starting with `=` that Excel calculates, e.g. `=SUM(A2:B2)`.
- **Function**: a ready-made formula word like `SUM`, `IF`, `DATE`, `AVERAGE`.
- **Helper column**: a new column you add to calculate something step by step.
- **KPI**: key performance indicator — one important number that shows how the business is doing.
- **Dashboard**: one screen that shows the important numbers and charts together.
- **Bar chart**: rectangles whose heights compare amounts between groups.
- **Line chart**: points joined by a line, best for change over time.
- **Cancellation**: a booking the guest called off before arrival.
- **No-show**: a booking where the guest simply never arrived.
- **ADR**: average daily rate — the average price of one night.
- **Lead time**: how many days before arrival the booking was made.
- **Market segment**: where the booking came from, e.g. online travel agent, direct, groups.
- **Deposit**: money paid in advance to secure the booking.
- **Outlier**: a value so far from the rest that it is probably a mistake, e.g. ADR 5,400.

## Excel project Part 1 / Part 2 (Episodes 2-3, same dataset)

Episode 2 is **Part 1 (basic to intermediate)**: Excel interface, opening the dataset, freeze panes,
filters, sort, Find & Replace, Remove Duplicates, blanks, number/date/text formats, TRIM/PROPER checks
(0 whitespace fixes were needed in this file — the check is taught, the count is honest),
SUM/AVERAGE/COUNT/COUNTA, a first IF helper column, converting to an Excel Table, Steps 1-10, and the
first basic dashboard. Episode 3 is **Part 2 (intermediate to advanced)** on this same cleaned project:
structured Table references/named ranges, SUMIFS/COUNTIFS/AVERAGEIFS, IF/IFS, XLOOKUP with
`country_lookup.csv` (country code -> country name; note the source mixes CN and CHN for China),
INDEX+MATCH as the older alternative, MONTH/YEAR/EOMONTH, PivotTables/PivotCharts, slicers/timeline,
conditional formatting, a data-validation dropdown driving a dynamic KPI, and the final advanced
interactive dashboard with print setup. No VBA/macros. This dataset carries both parts because it has
real mess for Part 1 (duplicates, NULL/Undefined/NA labels, split date parts, ADR outliers) and rich
segmentable fields plus numeric measures and a lookup dimension for Part 2.
