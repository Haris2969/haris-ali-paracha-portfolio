# Hotel Booking Cancellations: Cleaning 119,390 Messy Bookings into a Decision Dashboard

**Portfolio project by Haris Ali Paracha — Business Analyst | Data Analyst, Founder, H. Consultation.**
Sample/portfolio work on public data, not a paid client engagement. Built as the practical example for
Episode 2 of *From Zero to Data Analyst* — Part 1 (basic to intermediate) of a two-part Excel project;
Episode 3 continues on this same cleaned dataset with SUMIFS/COUNTIFS/AVERAGEIFS, XLOOKUP,
PivotTables/PivotCharts, slicers, conditional formatting and a final advanced interactive dashboard.

![Hotel booking dashboard](../dashboard/dashboard-screenshot.png)

## Business questions

1. How big is the cancellation problem, and where is it concentrated — property, channel, segment?
2. Which booking characteristics are associated with cancellation (lead time, deposit type, guest history)?
3. What is a completed stay worth (ADR, nights, estimated room revenue), and how does it vary by season?
4. What should hotel management investigate or change first?

## Dataset and licence

- Kaggle: **Hotel booking demand** by Jesse Mostipak — https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand
- Licence: **CC BY 4.0** (Attribution 4.0 International). Downloaded directly from Kaggle on 2026-12-29.
- Original source: Antonio, Almeida & Nunes, "Hotel booking demand datasets", *Data in Brief* 22 (2019) 41–49.
- Two Portuguese hotels (City Hotel, Lisbon; Resort Hotel, Algarve), arrivals 1 Jul 2015 – 31 Aug 2017,
  119,390 bookings × 32 columns. Personally identifying information was removed by the source.
- ADR currency is not stated in the file; € is assumed because both hotels are in Portugal.
  Revenue figures are estimates: ADR × nights.

## Cleaning (full log with counts in `../dataset/cleaning_log.md`)

The full file has 32 columns; the Episode 2 lesson teaches from a clearly labelled **20-column teaching
extract** (every kept column explained in the video and workbook Column Guide; 12 dropped columns —
week number, meal, customer type, distribution channel, previous non-canceled bookings, room types,
agent/company IDs, waiting-list days, parking, status date — are listed with reasons in the cleaning log).
Steps below use the same numbering as the video chapters and workbook.

| Step | Affected | Decision |
|---|---:|---|
| Step 1 — Exact duplicate rows | 31,994 extra copies | **Flagged, not deleted** — no booking ID exists and duplicates concentrate in Groups/Non Refund bookings, consistent with separate rooms in group bookings. Deleting them would cut Non Refund bookings 14,587 → 1,038 and move cancellation rate 37.26% → 27.68%. |
| Step 2 — Missing labels | country 488, meal 1,169, market segment 2, channel 5 | `NULL`/`Undefined`/blank standardised to `Unknown` so gaps stay visible in filters |
| (Full file only) Agent / company NULLs | 16,340 / 112,593 | Relabelled `Unknown` / `Not recorded`; kept as ID labels, not numbers |
| Step 3 — Children = NA | 4 rows | Set to 0 with a `children_was_missing` flag |
| Step 4 — Arrival date | all rows | Real `arrival_date` built from year + month name + day (Excel `DATE` helper); 0 invalid |
| Step 5 — Helper columns | 4 added | `total_nights`, `total_guests`, `booking_status`, `lead_time_band` |
| Step 6 — Impossible stays | 825 rows | 180 zero-guest + 715 zero-night (overlap once) excluded from KPIs, saved to `excluded_rows.csv` |
| Steps 7–8 — ADR outliers + revenue helper | 2 rows | −6.38 and 5,400 (next-highest 510) flagged `adr_valid=0`; 1,959 zero-ADR rows kept (complimentary stays are real) |

**Result: 118,565 analysis-ready bookings.** Reproducible script: `../dataset/clean_data.py`.

## KPI definitions

| KPI | Definition | Value |
|---|---|---:|
| Total bookings | Analysis-ready rows | 118,565 |
| Cancellation rate | `is_canceled` = 1 ÷ total bookings (includes 1,193 no-shows, per source flag) | 37.26% (44,176) |
| Completed stays | `booking_status` = Completed | 74,389 |
| Average ADR (completed) | Mean ADR, completed stays, valid ADR only | €101.01 (median €93.39) |
| Estimated room revenue | Σ ADR × nights, completed stays, valid ADR | €25,986,976 |
| Average lead time | Mean days between booking and arrival | 104.5 days (median 70) |
| Average stay | Mean total nights, completed stays | 3.42 nights |

## Verified insights

1. **Cancellation is the headline problem, and it is a City Hotel problem first.** 37.26% of all bookings
   cancel. The City Hotel cancels at 41.91% (33,066 of 78,899) versus 28.01% at the Resort Hotel
   (11,110 of 39,666) — even though the City Hotel earns more per completed stay (ADR €106.62 vs €92.01)
   on shorter stays (2.93 vs 4.20 nights).

2. **The earlier a booking is made, the more likely it cancels — monotonically.** Cancellation rises from
   9.73% for bookings made 0–7 days ahead, through 28.00% (8–30 days) and 44.79% (91–180 days), to
   67.72% for bookings made over a year ahead. Long-lead inventory is largely phantom demand and should
   not be forecast at face value.

3. **Channel economics favour direct bookings.** Groups cancel at 61.20% and Online TA at 36.92%, while
   Direct bookings cancel at only 15.50% — at essentially the same completed ADR as Online TA
   (€115.49 vs €114.90) and without agency commission. Corporate is similarly reliable (18.91%) but
   lower-rated (€68.07 ADR).

4. **The deposit data contains a red flag, not a conclusion.** 99.36% of "Non Refund" bookings
   (14,494 of 14,587) are recorded as canceled — the opposite of what a non-refundable deposit should
   produce. Combined with the duplicate concentration in this segment, this looks like a recording or
   group-block process issue. The correct analyst action is to audit how deposit type is captured in the
   PMS before using it for policy — not to claim non-refundable deposits cause cancellations.

5. **Guest history and engagement signals are strong.** Guests with a previous cancellation cancel again
   91.74% of the time (5,940 of 6,475) versus 34.11% for others. Bookings with zero special requests
   cancel at 48.02%, versus about 22% with one or two requests. Bookings that were amended at least once
   cancel at 15.83% versus 41.06% unamended. Repeat guests cancel at 15.69% versus 37.91% for new guests.
   These are associations, not proven causes — but they are excellent triage signals for confirmation
   outreach.

6. **Seasonality is priced in, but cancellation is not.** Completed ADR peaks in August (€143.10) and
   troughs in January (€67.88); August estimated room revenue (€4,915,488 across the period) is over six
   times January's (€776,289). Yet cancellation stays high in the expensive months (June 41.61%,
   April 40.88%), so peak-season revenue leakage is where recovery effort pays most.

7. **Domestic demand behaves differently.** Portuguese guests are the largest group (47,943 bookings)
   and cancel at 57.35%, versus 20.26% (GBR), 18.60% (FRA) and 16.72% (DEU). Segment/channel mix likely
   explains part of this; it warrants a drill-down before any market-level conclusion.

## Recommendations

- **Forecast with cancellation-adjusted demand**, weighted by lead-time band and segment, instead of raw bookings.
- **Audit the deposit-type recording process** and group-block handling in the PMS; the Non Refund pattern
  is not credible as guest behaviour.
- **Grow direct bookings** (loyalty rate, direct-only perks): same ADR as Online TA, far lower cancellation,
  no commission.
- **Triage long-lead and previous-cancellation bookings** with confirmation touchpoints and flexible
  rebooking offers before they silently cancel.
- **Protect peak-season inventory**: stricter confirmation/deposit rules in April–August, where ADR and
  cancellation are both high.
- **Encourage engagement** (special requests, booking amendments) in pre-arrival communication; engaged
  bookings cancel far less often.

## Limitations

- Two hotels, one country, 2015–2017: patterns may not transfer to other properties or post-2020 travel.
- No booking ID, so exact duplicates cannot be proven to be data errors; they are flagged and a sensitivity
  check is provided (cancellation rate 27.68% if deleted) rather than hidden.
- ADR currency unstated (€ assumed); revenue is ADR × nights, excluding extras, taxes and refunds.
- All relationships are observational associations. Deposit type, special requests and amendments in
  particular must not be read as causal without further investigation.
- Zero-night rows (715) could include legitimate day-use rooms; they are excluded from stay KPIs and
  preserved in the audit file.

## Rebuild it in Power BI (DAX)

```dax
Total Bookings = COUNTROWS ( Bookings )
Canceled Bookings = CALCULATE ( [Total Bookings], Bookings[is_canceled] = 1 )
Cancellation Rate = DIVIDE ( [Canceled Bookings], [Total Bookings] )
Completed Stays = CALCULATE ( [Total Bookings], Bookings[booking_status] = "Completed" )
Avg ADR (Completed) =
CALCULATE ( AVERAGE ( Bookings[adr] ),
    Bookings[booking_status] = "Completed", Bookings[adr_valid] = 1 )
Estimated Room Revenue =
CALCULATE ( SUMX ( Bookings, Bookings[adr] * Bookings[total_nights] ),
    Bookings[booking_status] = "Completed", Bookings[adr_valid] = 1 )
Avg Lead Time (days) = AVERAGE ( Bookings[lead_time] )
Avg Nights (Completed) =
CALCULATE ( AVERAGE ( Bookings[total_nights] ), Bookings[booking_status] = "Completed" )
Revenue per Completed Stay = DIVIDE ( [Estimated Room Revenue], [Completed Stays] )
```

## Deliverables in this pack

- `../dataset/` — raw CSV, cleaned CSV (118,565 rows), 20-column teaching extracts (raw + cleaned),
  excluded-rows audit file, data dictionary, cleaning log, reproducible `clean_data.py`
- `../dashboard/hotel-booking-dashboard.xlsx` — Excel dashboard with formula-driven summary tables
- `../dashboard/hotel-booking-dashboard.html` — standalone interactive dashboard (working filters)
- `../video/episode-02-final.mp4` — Episode 2 lesson recording this process step by step

*Haris Ali Paracha · Business Analyst | Data Analyst · Founder, H. Consultation ·
https://haris2969.github.io/haris-ali-paracha-portfolio/ · Portfolio/sample project on CC BY 4.0 public data.*
