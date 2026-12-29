# Data dictionary — Hotel Booking Demand (cleaned)

Source: Kaggle “Hotel booking demand” by Jesse Mostipak, CC BY 4.0 — https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand — originally Antonio, Almeida & Nunes, *Data in Brief* 22 (2019) 41–49. Two Portuguese hotels (City Hotel, Lisbon; Resort Hotel, Algarve), arrivals 1 Jul 2015 – 31 Aug 2017. Portfolio/sample project by Haris Ali Paracha, H. Consultation — not client work.

| Column | Definition | Origin |
|---|---|---|
| `hotel` | City Hotel or Resort Hotel (two Portuguese properties) | Raw |
| `is_canceled` | 1 if booking canceled or no-show, else 0 (source flag) | Raw |
| `lead_time` | Days between booking entry and arrival date | Raw |
| `arrival_date_year / month / week_number / day_of_month` | Arrival date split into parts; month is a name (e.g. July) | Raw |
| `stays_in_weekend_nights / stays_in_week_nights` | Weekend and week nights booked | Raw |
| `adults / children / babies` | Guest composition | Raw |
| `meal` | Meal package: BB, HB, FB, SC; 'Undefined' standardised to Unknown | Cleaned label |
| `country` | Guest country of origin (ISO code); missing standardised to Unknown | Cleaned label |
| `market_segment` | Online TA, Offline TA/TO, Groups, Direct, Corporate, Complementary, Aviation; Undefined→Unknown | Cleaned label |
| `distribution_channel` | TA/TO, Direct, Corporate, GDS; Undefined→Unknown | Cleaned label |
| `is_repeated_guest` | 1 if guest stayed before | Raw |
| `previous_cancellations / previous_bookings_not_canceled` | Guest booking history counts | Raw |
| `reserved_room_type / assigned_room_type` | Room type codes reserved vs assigned | Raw |
| `booking_changes` | Number of amendments to the booking | Raw |
| `deposit_type` | No Deposit, Non Refund, or Refundable | Raw |
| `agent` | Travel agent ID; NULL standardised to Unknown (kept as label, not a number) | Cleaned label |
| `company` | Company ID; NULL standardised to Not recorded | Cleaned label |
| `days_in_waiting_list` | Days booking spent on waiting list | Raw |
| `customer_type` | Transient, Transient-Party, Contract, Group | Raw |
| `adr` | Average daily rate = lodging revenue / nights. Currency not stated in source; € assumed (Portugal) | Raw |
| `required_car_parking_spaces / total_of_special_requests` | Counts requested by guest | Raw |
| `reservation_status` | Check-Out, Canceled, or No-Show | Raw |
| `reservation_status_date` | Date status was set (parsed as date) | Cleaned type |
| `duplicate_group_size` | How many identical copies of this exact row exist in raw file | Derived |
| `is_exact_duplicate_copy` | 1 if this row is an extra exact copy of an earlier row (flagged, kept) | Derived |
| `children_was_missing` | 1 if children was 'NA' and was set to 0 (4 rows) | Derived |
| `arrival_month_num` | Month number 1-12 derived from month name | Derived |
| `arrival_date` | Real date built from year + month + day (Excel DATE helper) | Derived |
| `total_nights` | stays_in_weekend_nights + stays_in_week_nights | Derived |
| `total_guests` | adults + children + babies | Derived |
| `booking_status` | Completed / Canceled / No-show, from reservation_status | Derived |
| `lead_time_band` | 0-7, 8-30, 31-90, 91-180, 181-365, 365+ days | Derived |
| `adr_valid` | 0 for the 2 ADR outliers (negative; 5,400), else 1. ADR/revenue KPIs use adr_valid=1 only | Derived |
| `estimated_room_revenue` | adr × total_nights for Completed stays with valid ADR, else 0 | Derived |
| `potential_room_revenue` | adr × total_nights for all bookings with valid ADR (what was at stake) | Derived |
| `analysis_ready` | 1 in cleaned file; excluded impossible stays are in excluded_rows.csv with 0 | Derived |

Notes: no booking ID exists in the source, which is why exact duplicates are flagged rather than deleted. ADR currency is not stated in the source file; € is assumed because both hotels are in Portugal, and every revenue figure is an estimate (ADR × nights).

## Teaching extract (Episode 2)

Kept 20 columns, each explained in the video and workbook Column Guide: hotel, is_canceled, lead_time,
arrival_date_year, arrival_date_month, arrival_date_day_of_month, stays_in_weekend_nights,
stays_in_week_nights, adults, children, babies, country, market_segment, deposit_type,
is_repeated_guest, previous_cancellations, booking_changes, adr, total_of_special_requests,
reservation_status. One row = one booking at one of the two hotels.
Dropped 12 columns with reasons are listed in cleaning_log.md (teaching extract section).
