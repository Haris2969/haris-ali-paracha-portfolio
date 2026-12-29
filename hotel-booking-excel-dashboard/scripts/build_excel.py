#!/usr/bin/env python3
"""Build hotel-booking-dashboard.xlsx for Episode 2 (H. Consultation portfolio).
Single source of truth: stats.json + summary_tables/*.csv; supporting sums
(ADR sum, lead-time sum, nights sum) computed from cleaned CSV and asserted
against stats.json rounded KPIs before writing."""
import csv, json, math
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.marker import DataPoint
from openpyxl.drawing.fill import PatternFillProperties, ColorChoice
from openpyxl.drawing.image import Image as XLImage

BASE = Path.home() / "workspace/goals/h-consultation-daily-youtube-and-facebook-content"
HIDDEN = BASE / "hidden_files/episode-02"
FILES = BASE / "files/episode-02"
OUT = FILES / "dashboard/hotel-booking-dashboard.xlsx"
LOGO = Path.home() / "workspace/your_files/h-consultation/logo.png"

NAVY, BLUE, SKY, GOLD = "04122B", "1473E6", "60C8FF", "F5B731"
LIGHT, MIDGREY, WHITE = "EAF2FC", "5A6B82", "FFFFFF"
thin = Side(style="thin", color="C9D6E8")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)

stats = json.loads((HIDDEN / "stats.json").read_text())
kpi = stats["kpi"]
df = pd.read_csv(FILES / "dataset/hotel_bookings_cleaned.csv", low_memory=False)
comp = df[df.booking_status == "Completed"]
comp_valid = comp[comp.adr_valid == 1]
adr_sum, adr_count = float(comp_valid.adr.sum()), int(len(comp_valid))
lead_sum = int(df.lead_time.sum())
nights_sum = float(comp.total_nights.sum())
# --- QA gates: never invent, stop if mismatch ---
assert len(df) == kpi["total_bookings"] == 118565
assert round(adr_sum / adr_count, 2) == kpi["avg_adr_completed"] == 101.01, adr_sum/adr_count
assert round(lead_sum / len(df), 1) == kpi["avg_lead_time_days"] == 104.5
assert round(nights_sum / len(comp), 2) == kpi["avg_nights_completed"] == 3.42
assert round(float(df.estimated_room_revenue.sum()), 2) == kpi["estimated_room_revenue_completed"]
assert int((df.booking_status != "Completed").sum()) == kpi["canceled_bookings"] == 44176

TABLES = [
    ("by_hotel", "Bookings by hotel"),
    ("by_lead_time_band", "Bookings by lead-time band (days between booking and arrival)"),
    ("by_market_segment", "Bookings by market segment"),
    ("by_month", "Bookings by arrival month (all years combined)"),
    ("by_deposit_type", "Bookings by deposit type"),
    ("by_year_month", "Bookings by arrival year-month"),
    ("by_channel", "Bookings by distribution channel"),
    ("by_customer_type", "Bookings by customer type"),
    ("by_country_top12", "Bookings by guest country — top 12 only (total is NOT the grand total)"),
    ("by_special_requests", "Bookings by number of special requests"),
    ("by_previous_cancellation", "Bookings by previous-cancellation history"),
    ("by_booking_changes", "Bookings by whether booking changes were made"),
    ("by_repeat_guest", "Bookings by repeat-guest status"),
]
table_data = {}
for key, _ in TABLES:
    with open(HIDDEN / "summary_tables" / f"{key}.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    table_data[key] = rows
    if key != "by_country_top12":
        assert sum(int(r["bookings"]) for r in rows) == 118565, key
        assert sum(int(r["canceled"]) for r in rows) == 44176, key

wb = Workbook()

# ================= Summary_Tables (built first so Dashboard can link) =================
ws = wb.active
ws.title = "Summary_Tables"
ws.sheet_properties.tabColor = BLUE
widths = [34, 14, 14, 17, 14, 20, 22, 19, 20]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(i)].width = w

# layout pass: KPI block rows 1-15, tables from row 17
starts, r = {}, 17
for key, _ in TABLES:
    starts[key] = r
    r += len(table_data[key]) + 4  # title, header, data, total, blank -> next title
def total_row(key): return starts[key] + 2 + len(table_data[key])
def data_range(key): return (starts[key] + 2, starts[key] + 1 + len(table_data[key]))

ws.merge_cells("A1:I1")
c = ws["A1"]; c.value = "SUMMARY TABLES  —  every chart and KPI card in this workbook is fed from this sheet"
c.font = Font(name="Calibri", size=13, bold=True, color=WHITE); c.fill = PatternFill("solid", fgColor=NAVY)
c.alignment = Alignment(vertical="center"); ws.row_dimensions[1].height = 26
ws.merge_cells("A2:I2")
c = ws["A2"]; c.value = ("Yellow cells are inputs taken from the cleaned data / stats.json. White cells are live Excel formulas — "
                         "click any of them to inspect how the KPI is calculated. Cancellation rate = canceled ÷ bookings in every table.")
c.font = Font(name="Calibri", size=10, italic=True, color=MIDGREY); c.alignment = Alignment(wrap_text=True, vertical="center")
ws.row_dimensions[2].height = 30

INPUT_FILL = PatternFill("solid", fgColor="FFF3CD")
hdr_font = Font(name="Calibri", size=10, bold=True, color=WHITE)
for col, txt in [(1, "Headline KPI"), (2, "Value (formula)"),
                 (4, "Supporting total (input)"), (5, "Value"), (6, "How it is calculated")]:
    cell = ws.cell(row=3, column=col, value=txt)
    cell.font = hdr_font; cell.fill = PatternFill("solid", fgColor=BLUE)
ws.merge_cells("F3:I3")
# supporting inputs in columns D/E, rows 4-7 (notes live in F:I)
support = [
    ("ADR sum, completed & valid (€)", round(adr_sum, 2), '#,##0.00'),
    ("ADR count, completed & valid", adr_count, '#,##0'),
    ("Lead-time sum, all bookings (days)", lead_sum, '#,##0'),
    ("Nights sum, completed stays", int(nights_sum), '#,##0'),
]
sup_rows = {}
for i, (label, val, fmt) in enumerate(support):
    row = 4 + i
    ws.cell(row=row, column=4, value=label).font = Font(name="Calibri", size=10, color=MIDGREY)
    cell = ws.cell(row=row, column=5, value=val); cell.number_format = fmt; cell.fill = INPUT_FILL; cell.border = BORDER
    sup_rows[label] = row
ws.merge_cells("A14:I14")
ws["A14"] = "Supporting totals (yellow, columns D–E) are computed from hotel_bookings_cleaned.csv (118,565 rows); averages above divide them by the relevant count."
ws["A14"].font = Font(name="Calibri", size=9, italic=True, color=MIDGREY)

hotel_total = total_row("by_hotel")
kpi_rows = [
    ("Total bookings", f"=B{hotel_total}", '#,##0', "SUM of bookings in the by-hotel table below"),
    ("Canceled bookings (incl. 1,193 no-shows)", f"=C{hotel_total}", '#,##0', "SUM of canceled in the by-hotel table; no-shows count as canceled"),
    ("Cancellation rate", "=B5/B4", '0.00%', "Canceled ÷ total bookings"),
    ("Completed stays", "=B4-B5", '#,##0', "Total bookings − canceled bookings"),
    ("Average ADR, completed stays (€)", f"=E{sup_rows['ADR sum, completed & valid (€)']}/E{sup_rows['ADR count, completed & valid']}", '€#,##0.00',
     "ADR sum ÷ ADR count, completed stays only, 2 flagged ADR outliers excluded (adr_valid = 0)"),
    ("Median ADR, completed stays (€)", kpi["median_adr_completed"], '€#,##0.00', "Input from stats.json (a median cannot be rebuilt from summary tables)"),
    ("Estimated room revenue, completed stays (€)", f"=G{hotel_total}", '€#,##0', "SUM of estimated room revenue in the by-hotel table; ADR × nights, completed stays only"),
    ("Average lead time (days)", f"=E{sup_rows['Lead-time sum, all bookings (days)']}/B4", '0.0', "Lead-time sum ÷ total bookings"),
    ("Average nights, completed stays", f"=E{sup_rows['Nights sum, completed stays']}/B7", '0.00', "Nights sum (completed) ÷ completed stays"),
]
KPI_CELL = {}
for i, (label, val, fmt, note) in enumerate(kpi_rows):
    row = 4 + i
    a = ws.cell(row=row, column=1, value=label); a.font = Font(name="Calibri", size=11, bold=True, color=NAVY)
    a.fill = PatternFill("solid", fgColor=LIGHT); a.border = BORDER
    b = ws.cell(row=row, column=2, value=val); b.number_format = fmt
    b.font = Font(name="Calibri", size=12, bold=True, color=NAVY); b.border = BORDER
    b.alignment = Alignment(horizontal="right")
    if not (isinstance(val, str) and val.startswith("=")):
        b.fill = INPUT_FILL
    ws.merge_cells(start_row=row, start_column=6, end_row=row, end_column=9)
    n = ws.cell(row=row, column=6, value=note); n.font = Font(name="Calibri", size=9, color=MIDGREY)
    n.alignment = Alignment(wrap_text=True, vertical="center")
    KPI_CELL[label] = f"Summary_Tables!$B${row}"

HEADERS = ["Group", "Bookings", "Canceled", "Cancellation rate", "Completed",
           "Avg ADR, completed (€)", "Est. room revenue (€)", "Avg lead time (days)", "Avg nights, completed"]
for key, title in TABLES:
    s = starts[key]; rows = table_data[key]; dim = list(rows[0].keys())[0]
    ws.merge_cells(start_row=s, start_column=1, end_row=s, end_column=9)
    t = ws.cell(row=s, column=1, value=title.upper())
    t.font = Font(name="Calibri", size=11, bold=True, color=WHITE); t.fill = PatternFill("solid", fgColor=NAVY)
    t.alignment = Alignment(vertical="center"); ws.row_dimensions[s].height = 22
    for j, h in enumerate(HEADERS, 1):
        cell = ws.cell(row=s + 1, column=j, value=h)
        cell.font = hdr_font; cell.fill = PatternFill("solid", fgColor=BLUE)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); cell.border = BORDER
    ws.row_dimensions[s + 1].height = 32
    for i, rec in enumerate(rows):
        row = s + 2 + i
        label = rec[dim]
        try: label = int(label)
        except (ValueError, TypeError): pass
        ws.cell(row=row, column=1, value=label).font = Font(name="Calibri", size=10)
        for j, field in [(2, "bookings"), (3, "canceled"), (5, "completed")]:
            cell = ws.cell(row=row, column=j, value=int(rec[field])); cell.number_format = '#,##0'
        rate = ws.cell(row=row, column=4, value=f"=IF(B{row}=0,0,C{row}/B{row})"); rate.number_format = '0.00%'
        for j, field, fmt in [(6, "avg_adr_completed", '€#,##0.00'), (7, "estimated_room_revenue", '€#,##0'),
                              (8, "avg_lead_time", '0.0'), (9, "avg_nights_completed", '0.00')]:
            v = rec[field]
            if v in ("", "nan", "NaN", None):
                cell = ws.cell(row=row, column=j, value="n/a (no completed stays)")
                cell.font = Font(name="Calibri", size=9, italic=True, color=MIDGREY)
            else:
                cell = ws.cell(row=row, column=j, value=float(v)); cell.number_format = fmt
        for j in range(1, 10):
            cell = ws.cell(row=row, column=j); cell.border = BORDER
            if i % 2 == 1 and cell.fill == PatternFill():
                cell.fill = PatternFill("solid", fgColor="F4F8FE")
    tr = total_row(key); d0, d1 = data_range(key)
    lbl = "TOTAL (top 12 countries)" if key == "by_country_top12" else "TOTAL"
    a = ws.cell(row=tr, column=1, value=lbl); a.font = Font(name="Calibri", size=10, bold=True, color=WHITE)
    a.fill = PatternFill("solid", fgColor=NAVY)
    for j in (2, 3, 5, 7):
        col = get_column_letter(j)
        cell = ws.cell(row=tr, column=j, value=f"=SUM({col}{d0}:{col}{d1})")
        cell.number_format = '€#,##0' if j == 7 else '#,##0'
        cell.font = Font(name="Calibri", size=10, bold=True); cell.fill = PatternFill("solid", fgColor="DCE9FA"); cell.border = BORDER
    rate = ws.cell(row=tr, column=4, value=f"=IF(B{tr}=0,0,C{tr}/B{tr})"); rate.number_format = '0.00%'
    rate.font = Font(name="Calibri", size=10, bold=True); rate.fill = PatternFill("solid", fgColor="DCE9FA"); rate.border = BORDER
    for j in (6, 8, 9):
        cell = ws.cell(row=tr, column=j, value="— see KPI block above" if key == "by_hotel" else "—")
        cell.font = Font(name="Calibri", size=9, italic=True, color=MIDGREY); cell.border = BORDER
ws.freeze_panes = "A4"
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.page_setup.orientation = "landscape"; ws.page_setup.paperSize = ws.PAPERSIZE_A3
ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
ws.print_title_rows = "1:3"

# ================= Dashboard =================
dash = wb.create_sheet("Dashboard", 0)
dash.sheet_properties.tabColor = GOLD
dash.sheet_properties.pageSetUpPr.fitToPage = True
dash.page_setup.orientation = "landscape"; dash.page_setup.paperSize = dash.PAPERSIZE_A3
dash.page_setup.fitToWidth = 1; dash.page_setup.fitToHeight = 1
dash.page_margins.left = dash.page_margins.right = 0.25
dash.page_margins.top = dash.page_margins.bottom = 0.3
dash.print_area = "A1:L47"
dash.sheet_view.showGridLines = False
for i in range(1, 13):
    dash.column_dimensions[get_column_letter(i)].width = 15.5

for row in (1, 2, 3):
    for col in range(1, 13):
        dash.cell(row=row, column=col).fill = PatternFill("solid", fgColor=NAVY)
dash.merge_cells("C1:L1")
t = dash["C1"]; t.value = "Hotel Booking Demand — Dashboard"
t.font = Font(name="Calibri", size=24, bold=True, color=WHITE); t.alignment = Alignment(vertical="center")
dash.row_dimensions[1].height = 36
dash.merge_cells("C2:L2")
s = dash["C2"]; s.value = "Two Portuguese hotels  •  arrivals 1 Jul 2015 – 31 Aug 2017  •  118,565 analysis-ready bookings"
s.font = Font(name="Calibri", size=13, color=SKY); s.alignment = Alignment(vertical="center")
dash.row_dimensions[2].height = 22
dash.merge_cells("C3:L3")
s = dash["C3"]; s.value = ("H. Consultation  •  Portfolio / sample project (not client work)  •  Source: Kaggle “Hotel booking demand” "
                           "(Jesse Mostipak, CC BY 4.0); originally Antonio, Almeida & Nunes, Data in Brief 2019")
s.font = Font(name="Calibri", size=10, color="C9D6E8"); s.alignment = Alignment(vertical="center", wrap_text=True)
dash.row_dimensions[3].height = 20
if LOGO.exists():
    img = XLImage(str(LOGO)); img.width = img.height = 72; img.anchor = "A1"; dash.add_image(img)

cards = [
    ("TOTAL BOOKINGS", KPI_CELL["Total bookings"], '#,##0', "analysis-ready rows"),
    ("CANCELLATION RATE", KPI_CELL["Cancellation rate"], '0.00%', "44,176 canceled incl. no-shows"),
    ("COMPLETED STAYS", KPI_CELL["Completed stays"], '#,##0', "checked out"),
    ("AVG ADR (COMPLETED)", KPI_CELL["Average ADR, completed stays (€)"], '€#,##0.00', "median €93.39"),
    ("EST. ROOM REVENUE", KPI_CELL["Estimated room revenue, completed stays (€)"], '€#,##0', "completed stays only"),
    ("AVG LEAD TIME", KPI_CELL["Average lead time (days)"], '0.0" days"', "booking → arrival"),
]
for i, (label, ref, fmt, sub) in enumerate(cards):
    c0 = 1 + i * 2; c1 = c0 + 1
    for row, val, font, fill in [
        (5, label, Font(name="Calibri", size=10, bold=True, color=BLUE), PatternFill("solid", fgColor=LIGHT)),
        (6, f"={ref}", Font(name="Calibri", size=19, bold=True, color=NAVY), PatternFill("solid", fgColor=WHITE)),
        (7, sub, Font(name="Calibri", size=9, color=MIDGREY), PatternFill("solid", fgColor=WHITE)),
    ]:
        dash.merge_cells(start_row=row, start_column=c0, end_row=row, end_column=c1)
        cell = dash.cell(row=row, column=c0, value=val); cell.font = font; cell.fill = fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        for col in (c0, c1):
            cc = dash.cell(row=row, column=col); cc.fill = fill
            cc.border = Border(left=thin if col == c0 else Side(style=None),
                               right=thin if col == c1 else Side(style=None),
                               top=Side(style="medium", color=GOLD) if row == 5 else Side(style=None),
                               bottom=thin if row == 7 else Side(style=None))
    dash.cell(row=6, column=c0).number_format = fmt
dash.row_dimensions[5].height = 20; dash.row_dimensions[6].height = 30; dash.row_dimensions[7].height = 16

dash.merge_cells("A9:L10")
ins = dash["A9"]
ins.value = ("KEY INSIGHTS   •   The longer guests book ahead, the more they cancel: 9.7% within a week of arrival vs 67.7% at 365+ days.   "
             "•   Groups cancel most (61.2%); Direct bookings cancel least of the large segments (15.5%).   "
             "•   City Hotel cancels far more than Resort Hotel (41.9% vs 28.0%).   "
             "•   Non-refundable bookings show a 99.4% cancellation rate in this dataset — a data pattern to investigate, not proof guests happily lose money.")
ins.font = Font(name="Calibri", size=11, color=NAVY); ins.fill = PatternFill("solid", fgColor="FFF3CD")
ins.alignment = Alignment(wrap_text=True, vertical="center")
dash.row_dimensions[9].height = 24; dash.row_dimensions[10].height = 24

def style_chart(chart, title, y_title=None):
    chart.title = title; chart.style = 2; chart.legend = None
    chart.width, chart.height = 18.6, 7.9
    chart.y_axis.title = y_title
    chart.x_axis.tickLblPos = "nextTo"
    chart.shape = 4
    return chart

def clean_dlbls(series, fmt):
    series.dLbls = DataLabelList()
    series.dLbls.showVal = True
    series.dLbls.showCatName = False
    series.dLbls.showSerName = False
    series.dLbls.showLegendKey = False
    series.dLbls.showPercent = False
    series.dLbls.showLeaderLines = False
    series.dLbls.number_format = fmt

def fill_series(series, color):
    series.graphicalProperties.solidFill = color
    series.graphicalProperties.line.solidFill = color

# Chart 1: cancellation rate by lead-time band
d0, d1 = data_range("by_lead_time_band")
ch1 = BarChart(); ch1.type = "col"; ch1.gapWidth = 60
ch1.add_data(Reference(ws, min_col=4, min_row=d0 - 1, max_row=d1), titles_from_data=True)
ch1.set_categories(Reference(ws, min_col=1, min_row=d0, max_row=d1))
style_chart(ch1, "Cancellation rate by lead-time band", "Cancellation rate")
ch1.y_axis.number_format = '0%'; ch1.y_axis.scaling.min = 0; ch1.y_axis.scaling.max = 0.8
fill_series(ch1.series[0], BLUE)
clean_dlbls(ch1.series[0], '0.0%')
dash.add_chart(ch1, "A12")

# Chart 2: bookings (bars) + cancellation rate (line, secondary) by market segment, excl. Unknown (n=2)
d0, d1 = data_range("by_market_segment"); d1 -= 1
ch2 = BarChart(); ch2.type = "col"; ch2.gapWidth = 70
ch2.add_data(Reference(ws, min_col=2, min_row=d0 - 1, max_row=d1), titles_from_data=True)
ch2.set_categories(Reference(ws, min_col=1, min_row=d0, max_row=d1))
style_chart(ch2, "Bookings & cancellation rate by segment", "Bookings")
ch2.y_axis.number_format = '#,##0'; fill_series(ch2.series[0], SKY)
line = LineChart()
line.add_data(Reference(ws, min_col=4, min_row=d0 - 1, max_row=d1), titles_from_data=True)
line.y_axis.axId = 200; line.y_axis.crosses = "max"; line.y_axis.number_format = '0%'; line.y_axis.title = "Cancellation rate"
line.y_axis.scaling.min = 0; line.y_axis.scaling.max = 0.8
fill_series(line.series[0], GOLD); line.series[0].smooth = False
line.series[0].marker.symbol = "circle"; line.series[0].marker.graphicalProperties.solidFill = GOLD
clean_dlbls(line.series[0], '0.0%')
ch2 += line
dash.add_chart(ch2, "G12")

# Chart 3: revenue (bars) + avg ADR (line, secondary) by arrival month
d0, d1 = data_range("by_month")
ch3 = BarChart(); ch3.type = "col"; ch3.gapWidth = 60
ch3.add_data(Reference(ws, min_col=7, min_row=d0 - 1, max_row=d1), titles_from_data=True)
ch3.set_categories(Reference(ws, min_col=1, min_row=d0, max_row=d1))
style_chart(ch3, "Estimated room revenue & avg ADR by arrival month", "Est. room revenue (€)")
ch3.y_axis.number_format = '#,##0'; fill_series(ch3.series[0], BLUE)
line3 = LineChart()
line3.add_data(Reference(ws, min_col=6, min_row=d0 - 1, max_row=d1), titles_from_data=True)
line3.y_axis.axId = 200; line3.y_axis.crosses = "max"; line3.y_axis.number_format = '€#,##0'; line3.y_axis.title = "Avg ADR (€)"
line3.y_axis.scaling.min = 0; line3.y_axis.scaling.max = 180
fill_series(line3.series[0], GOLD)
line3.series[0].marker.symbol = "circle"; line3.series[0].marker.graphicalProperties.solidFill = GOLD
ch3 += line3
dash.add_chart(ch3, "A28")

# Chart 4: cancellation rate by deposit type
d0, d1 = data_range("by_deposit_type")
ch4 = BarChart(); ch4.type = "col"; ch4.gapWidth = 90
ch4.add_data(Reference(ws, min_col=4, min_row=d0 - 1, max_row=d1), titles_from_data=True)
ch4.set_categories(Reference(ws, min_col=1, min_row=d0, max_row=d1))
style_chart(ch4, "Cancellation rate by deposit type", "Cancellation rate")
ch4.y_axis.number_format = '0%'; ch4.y_axis.scaling.min = 0; ch4.y_axis.scaling.max = 1.1
fill_series(ch4.series[0], NAVY)
clean_dlbls(ch4.series[0], '0.0%')
# highlight Non Refund bar in gold
pt = DataPoint(idx=1); pt.graphicalProperties.solidFill = GOLD; pt.graphicalProperties.line.solidFill = GOLD
ch4.series[0].data_points = [pt]
dash.add_chart(ch4, "G28")

dash.merge_cells("A44:L46")
foot = dash["A44"]
foot.value = ("How to read this: KPI cards are live formulas linked to Summary_Tables — change a summary value and the dashboard updates. "
              "Currency: the source file does not state a currency; € is assumed because both hotels are in Portugal. "
              "ADR/revenue exclude 2 flagged ADR outliers (adr_valid = 0). Segment chart excludes Unknown (n=2). Exact duplicate rows were flagged and KEPT (no booking ID exists; "
              "duplicates concentrate in group bookings). This workbook teaches from a 20-column extract in Steps 1–10 — see README_How_to_Use and Column_Guide. "
              "Portfolio/sample work by Haris Ali Paracha, H. Consultation — not client work.")
foot.font = Font(name="Calibri", size=10, color=MIDGREY); foot.alignment = Alignment(wrap_text=True, vertical="top")
dash.freeze_panes = "A5"

# ================= Cleaned_Data_Sample =================
sample = wb.create_sheet("Cleaned_Data_Sample")
sample.sheet_properties.tabColor = SKY
sample.sheet_view.showGridLines = False
head = df.head(2000)
sample.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(df.columns))
lab = sample.cell(row=1, column=1, value=("REPRESENTATIVE EXTRACT — first 2,000 of 118,565 cleaned rows (full data would bloat this workbook). "
                                          "Full cleaned file: dataset/hotel_bookings_cleaned.csv  •  Use filters on row 2 to explore."))
lab.font = Font(name="Calibri", size=11, bold=True, color=WHITE); lab.fill = PatternFill("solid", fgColor=NAVY)
lab.alignment = Alignment(vertical="center"); sample.row_dimensions[1].height = 26
for j, col in enumerate(df.columns, 1):
    cell = sample.cell(row=2, column=j, value=col)
    cell.font = hdr_font; cell.fill = PatternFill("solid", fgColor=BLUE); cell.border = BORDER
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    sample.column_dimensions[get_column_letter(j)].width = min(max(len(str(col)) + 2, 11), 24)
sample.row_dimensions[2].height = 36
for i, (_, rec) in enumerate(head.iterrows()):
    for j, col in enumerate(df.columns, 1):
        v = rec[col]
        if pd.isna(v):
            continue
        if isinstance(v, float) and v == int(v) and col not in ("adr", "estimated_room_revenue", "potential_room_revenue"):
            v = int(v)
        cell = sample.cell(row=3 + i, column=j, value=v)
        cell.font = Font(name="Calibri", size=9)
        if i % 2 == 1:
            cell.fill = PatternFill("solid", fgColor="F4F8FE")
sample.auto_filter.ref = f"A2:{get_column_letter(len(df.columns))}2002"
sample.freeze_panes = "A3"
sample.sheet_properties.pageSetUpPr.fitToPage = True
sample.page_setup.orientation = "landscape"; sample.page_setup.paperSize = sample.PAPERSIZE_A3
sample.page_setup.fitToWidth = 1; sample.page_setup.fitToHeight = 0

# ================= README =================
readme = wb.create_sheet("README_How_to_Use")
readme.sheet_properties.tabColor = NAVY
readme.column_dimensions["A"].width = 28; readme.column_dimensions["B"].width = 115
readme.sheet_view.showGridLines = False
readme.merge_cells("A1:B1")
c = readme["A1"]; c.value = "README — How to use this workbook"
c.font = Font(name="Calibri", size=16, bold=True, color=WHITE); c.fill = PatternFill("solid", fgColor=NAVY)
readme.row_dimensions[1].height = 30
cleaning = "; ".join(f"{e['step']} — {e['detail']} (count: {e['count']:,})" for e in stats["cleaning_log"])
readme_rows = [
    ("What this is", "A portfolio / sample dashboard by Haris Ali Paracha (H. Consultation), built for Episode 2 of “From Zero to Data Analyst”. "
                     "It is NOT client work and the hotels are not H. Consultation clients."),
    ("Source & licence", "Kaggle dataset “Hotel booking demand” by Jesse Mostipak, CC BY 4.0 — https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand. "
                         "Originally published by Antonio, Almeida & Nunes, “Hotel booking demand datasets”, Data in Brief (2019). "
                         "Two Portuguese hotels (City Hotel and Resort Hotel), arrivals 2015-07-01 to 2017-08-31."),
    ("Sheets (in order)", "Dashboard — KPI cards + 4 charts (start here, print-ready, landscape A3).  README_How_to_Use — this sheet.  "
               "Column_Guide — every kept column explained, plus dropped columns with reasons.  Raw_Extract — first 2,000 raw rows, 20 kept columns only.  "
               "Cleaned_Extract — the same 2,000 rows cleaned, helper columns as LIVE Excel formulas you can click and inspect.  "
               "Summary_Tables — every summary table feeding the charts, with live formulas for rates and totals (full-data values).  "
               "KPI_Definitions — what each KPI means, with the exact Excel formula text."),
    ("Teaching extract (20 columns)", "This workbook teaches from a clearly labelled 20-column extract of the 32-column source file, so every column can be "
               "explained in the video. Kept: hotel, is_canceled, lead_time, arrival_date_year, arrival_date_month, arrival_date_day_of_month, "
               "stays_in_weekend_nights, stays_in_week_nights, adults, children, babies, country, market_segment, deposit_type, is_repeated_guest, "
               "previous_cancellations, booking_changes, adr, total_of_special_requests, reservation_status. The 12 dropped columns and the reason for each "
               "are listed in Column_Guide. Dropping columns for teaching does not change any KPI — all numbers still come from the full cleaned data (stats.json)."),
    ("How to use", "Follow the video steps below in order. Pause the video at any step and find the same formula in this workbook: helper-column formulas "
                   "live in Cleaned_Extract (columns U–AB, click any cell), KPI formula text is in KPI_Definitions, and chart source tables are in "
                   "Summary_Tables. KPI cards on the Dashboard are live formulas linked to Summary_Tables."),
    ("THE 10 STEPS (mirror the video)", "Step 1 — Check duplicates: copy the data, Data → Remove Duplicates on the copy to count them (31,994 exact-duplicate extra "
               "copies in the full data); flag and KEEP them in the real data because there is no booking ID and duplicates concentrate in group bookings.   "
               "Step 2 — Fix missing labels with filters + Find & Replace: country 'NULL'/blank → 'Unknown' (488 rows in full data), "
               "market_segment 'Undefined' → 'Unknown' (2 rows).   "
               "Step 3 — Fix children 'NA' → 0 (4 rows in full data) and set number formats/types so numbers stored as text become real numbers.   "
               "Step 4 — Build arrival_date with =DATE(arrival_date_year, MONTH(1&arrival_date_month), arrival_date_day_of_month) in Excel; the workbook uses the equivalent MATCH(month_name, {\"January\",…,\"December\"}, 0) form inside DATE(...) so the same cells also calculate in LibreOffice.   "
               "Step 5 — Helper columns: total_nights =SUM(stays_in_weekend_nights:stays_in_week_nights), total_guests =SUM(adults:babies), "
               "booking_status =IF(reservation_status=\"Check-Out\",\"Completed\",IF(reservation_status=\"No-Show\",\"No-show\",\"Canceled\")), "
               "lead_time_band with nested =IF(...) on lead_time.   "
               "Step 6 — Exclude impossible stays with filters: 180 zero-guest + 715 zero-night bookings = 825 rows excluded in total (overlap counted once), "
               "leaving 118,565 analysis-ready rows; in Cleaned_Extract the analysis_ready formula =IF(AND(total_guests>0,total_nights>0),1,0) flags them.   "
               "Step 7 — Flag ADR outliers with filters (adr < 0: 1 row; adr > 1000: 1 row) and adr_valid =IF(AND(adr>=0,adr<=1000),1,0).   "
               "Step 8 — Revenue helper: estimated_room_revenue =IF(AND(booking_status=\"Completed\",adr_valid=1),adr*total_nights,0).   "
               "Step 9 — KPI formulas: cancellation rate =canceled/bookings, avg ADR with =AVERAGEIFS(...), revenue with =SUMIFS(...) — exact formula text in KPI_Definitions.   "
               "Step 10 — Charts from summary tables: build the Summary_Tables first, then Insert → Chart from each table (Dashboard charts are linked to them)."),
    ("GLOSSARY — every word explained (true-beginner friendly)",
               "Dataset: a collection of related data in a table, like one big spreadsheet of hotel bookings.   "
               "Row: one horizontal line in the table — here, one booking.   "
               "Column: one vertical line in the table — here, one fact about every booking, such as lead_time.   "
               "Cell: one single box where a row and column meet, holding one value.   "
               "Duplicate: a row that is an exact copy of another row, value for value.   "
               "Missing value: a cell where information should be but is blank or marked with a placeholder such as NULL, NA or Undefined.   "
               "Filter: a tool that temporarily hides rows so you only see the ones matching a condition (for example, only City Hotel). Nothing is deleted.   "
               "Sort: putting rows in order, smallest to largest or A to Z (for example, bookings ordered by lead_time).   "
               "Formula: an instruction you type into a cell starting with = that calculates an answer from other cells, such as =SUM(G3:H3).   "
               "Function: a ready-made calculation built into Excel that you use inside a formula, such as SUM (add up), IF (choose based on a condition), "
               "DATE (build a date) or AVERAGEIFS (average only rows matching conditions).   "
               "Helper column: a new column you add yourself, filled with formulas, to calculate something the raw data does not directly give you "
               "(for example total_nights).   "
               "KPI: Key Performance Indicator — one headline number that summarises how something is performing, such as the cancellation rate.   "
               "Dashboard: one screen that shows the headline KPIs and charts together so the story can be read at a glance.   "
               "Bar chart: a chart that compares categories using bars; taller bar = bigger value.   "
               "Line chart: a chart that joins points with a line, best for showing how a value changes or compares across ordered groups.   "
               "Cancellation: a booking that was called off before the guest arrived.   "
               "No-show: a booking where the guest simply never arrived and never cancelled. In this workbook no-shows count as canceled.   "
               "ADR (average daily rate): the average price charged per night for a room.   "
               "Lead time: how many days before arrival the booking was made.   "
               "Market segment: the route or type of customer the booking came through, such as Online TA (online travel agent), Direct, or Groups.   "
               "Deposit: money or terms agreed up front to secure the booking; Non Refund means the guest should not get it back if they cancel.   "
               "Outlier: a value so far from all the others that it is probably a typing error, such as a nightly price above 1,000 when the next highest is 510."),
    ("Cleaning summary", f"Raw file: 119,390 rows × 32 columns. Analysis-ready rows: 118,565 (825 excluded: 180 zero-guest and 715 zero-night bookings, "
                         f"overlap counted once; excluded rows kept separately for audit). Full step log: {cleaning}"),
    ("Duplicate decision", "31,994 exact-duplicate extra copies were flagged and KEPT, not deleted. There is no booking ID in the source, and duplicates "
                           "concentrate in group bookings (largest identical group = 180 rows), so deleting them would silently erase real group rooms. "
                           "Sensitivity: deleting duplicates would cut the file to 86,639 rows and the cancellation rate to 27.68% — which is exactly why "
                           "the decision is documented instead of hidden."),
    ("Currency footnote", "The source file does not state a currency. € (euro) is assumed throughout because both hotels are in Portugal. "
                          "Treat all € figures as “currency units as recorded, labelled €”."),
    ("ADR outliers", "2 rows flagged adr_valid = 0 (one negative ADR, one ADR above 1,000 where the next-highest value is 510) are excluded from ADR and "
                     "revenue calculations but kept in booking counts. Segment chart excludes the Unknown segment (n=2). 1,959 zero-ADR rows were kept — complimentary/staff stays are real."),
    ("KPI population", "All KPIs use the 118,565 analysis-ready rows. “Canceled” includes 1,193 no-shows. Revenue = ADR × total nights, completed stays only, "
                       "so it is estimated room revenue, not audited income."),
    ("Full data", "Raw_Extract and Cleaned_Extract hold only the first 2,000 rows (20 kept columns) so the workbook stays light and teachable. "
                  "The full raw file (119,390 rows × 32 columns) is hotel_bookings_raw.csv and the full cleaned dataset (118,565 rows) is "
                  "hotel_bookings_cleaned.csv, both in the dataset folder next to this dashboard. Summary_Tables and the Dashboard always show full-data numbers."),
]
r = 3
for label, text in readme_rows:
    a = readme.cell(row=r, column=1, value=label); a.font = Font(name="Calibri", size=11, bold=True, color=NAVY)
    a.fill = PatternFill("solid", fgColor=LIGHT); a.alignment = Alignment(vertical="top", wrap_text=True); a.border = BORDER
    b = readme.cell(row=r, column=2, value=text); b.font = Font(name="Calibri", size=11)
    b.alignment = Alignment(vertical="top", wrap_text=True); b.border = BORDER
    readme.row_dimensions[r].height = max(30, min(460, 15 * (len(text) // 100 + 2)))
    r += 1
readme.sheet_properties.pageSetUpPr.fitToPage = True
readme.page_setup.orientation = "portrait"; readme.page_setup.paperSize = readme.PAPERSIZE_A4
readme.page_setup.fitToWidth = 1; readme.page_setup.fitToHeight = 0
readme.print_area = f"A1:B{r-1}"

# ================= KPI definitions =================
kd = wb.create_sheet("KPI_Definitions")
kd.sheet_properties.tabColor = GOLD
for col, w in zip("ABCD", [30, 52, 42, 52]):
    kd.column_dimensions[col].width = w
kd.sheet_view.showGridLines = False
kd.merge_cells("A1:D1")
c = kd["A1"]; c.value = "KPI DEFINITIONS — a KPI (Key Performance Indicator) is a headline number; here is what each one means and how Excel calculates it"
c.font = Font(name="Calibri", size=14, bold=True, color=WHITE); c.fill = PatternFill("solid", fgColor=NAVY)
kd.row_dimensions[1].height = 28
for j, h in enumerate(["KPI", "Definition", "Formula in words", "Excel formula example (on cleaned data)"], 1):
    cell = kd.cell(row=2, column=j, value=h); cell.font = hdr_font
    cell.fill = PatternFill("solid", fgColor=BLUE); cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
kd.row_dimensions[2].height = 30
defs = [
    ("Total bookings (118,565)", "Analysis-ready booking rows after cleaning (zero-guest / zero-night rows excluded).",
     "Count of rows in the cleaned dataset", "=COUNTA(hotel_column)  or  =ROWS(data_range)"),
    ("Canceled bookings (44,176)", "Bookings that did not result in a stay: 42,983 cancellations (called off in advance) + 1,193 no-shows (guest never arrived).",
     "Count where booking_status is Canceled or No-show", '=COUNTIF(booking_status_range,"Canceled")+COUNTIF(booking_status_range,"No-show")'),
    ("Cancellation rate (37.26%)", "Share of all bookings that were canceled or no-showed.",
     "Canceled bookings ÷ total bookings", "=canceled_cell/total_bookings_cell  (format as %)"),
    ("Completed stays (74,389)", "Bookings that checked out (reservation_status = Check-Out).",
     "Total bookings − canceled bookings", '=COUNTIF(booking_status_range,"Completed")'),
    ("Average ADR, completed (€101.01)", "ADR means average daily rate — the price per night. This is the average actually realised: mean ADR over completed stays, excluding 2 flagged ADR outliers (adr_valid = 0). Median is €93.39.",
     "Sum of ADR (completed, valid) ÷ count of completed valid stays", '=AVERAGEIFS(adr_range,booking_status_range,"Completed",adr_valid_range,1)'),
    ("Estimated room revenue (€25,986,976)", "Estimated room revenue from completed stays only. An estimate, not audited income; currency assumed € (see README).",
     "SUM over completed stays of (ADR × total nights)", '=SUMIFS(estimated_room_revenue_range,booking_status_range,"Completed")'),
    ("Average lead time (104.5 days)", "Lead time is how far ahead guests book. This is the mean (ordinary average) days between booking creation and arrival, over all bookings (median — the middle value — is 70 days).",
     "Sum of lead_time ÷ total bookings", "=AVERAGE(lead_time_range)"),
    ("Average nights, completed (3.42)", "Mean stay length of completed stays (weekend + week nights).",
     "Sum of total_nights (completed) ÷ completed stays", '=AVERAGEIF(booking_status_range,"Completed",total_nights_range)'),
    ("Lead-time band", "Helper grouping of lead_time: 0-7, 8-30, 31-90, 91-180, 181-365, 365+ days.",
     "Bucket each booking by its lead_time", '=IF(lead_time<=7,"0-7 days",IF(lead_time<=30,"8-30 days",…))'),
]
r = 3
for vals in defs:
    for j, v in enumerate(vals, 1):
        cell = kd.cell(row=r, column=j, value=v)
        cell.font = Font(name="Calibri", size=11, bold=(j == 1), color=NAVY if j == 1 else "000000")
        cell.alignment = Alignment(vertical="top", wrap_text=True); cell.border = BORDER
        if r % 2 == 0:
            cell.fill = PatternFill("solid", fgColor="F4F8FE")
    kd.row_dimensions[r].height = 48
    r += 1
kd.freeze_panes = "A3"
kd.sheet_properties.pageSetUpPr.fitToPage = True
kd.page_setup.orientation = "landscape"; kd.page_setup.paperSize = kd.PAPERSIZE_A4
kd.page_setup.fitToWidth = 1; kd.page_setup.fitToHeight = 1

# ================= Teaching extract: Column_Guide, Raw_Extract, Cleaned_Extract =================
# Standing series format: 20 kept columns taught one by one; workbook mirrors the video Steps 1-10.
if "Cleaned_Data_Sample" in wb.sheetnames:
    del wb["Cleaned_Data_Sample"]

KEPT = ["hotel", "is_canceled", "lead_time", "arrival_date_year", "arrival_date_month",
        "arrival_date_day_of_month", "stays_in_weekend_nights", "stays_in_week_nights",
        "adults", "children", "babies", "country", "market_segment", "deposit_type",
        "is_repeated_guest", "previous_cancellations", "booking_changes", "adr",
        "total_of_special_requests", "reservation_status"]
assert len(KEPT) == 20

guide = wb.create_sheet("Column_Guide")
guide.sheet_properties.tabColor = SKY
guide.sheet_view.showGridLines = False
for col, w in zip("ABCDE", [30, 58, 34, 20, 16]):
    guide.column_dimensions[col].width = w
guide.merge_cells("A1:E1")
c = guide["A1"]; c.value = "COLUMN GUIDE — the 20 kept columns, explained one by one (teaching extract)"
c.font = Font(name="Calibri", size=14, bold=True, color=WHITE); c.fill = PatternFill("solid", fgColor=NAVY)
guide.row_dimensions[1].height = 28
guide.merge_cells("A2:E2")
c = guide["A2"]; c.value = ("Every column used in the lesson is explained below. The 12 dropped source columns, with the reason for each, are in the second table. "
                            "“Video step” shows where the column is cleaned or used in Steps 1–10 (see README_How_to_Use). Two words used below: ADR means average daily rate (the price per night), and a KPI (Key Performance Indicator) is a headline number such as the cancellation rate.")
c.font = Font(name="Calibri", size=10, italic=True, color=MIDGREY); c.alignment = Alignment(wrap_text=True, vertical="center")
guide.row_dimensions[2].height = 30

KEPT_GUIDE = [
    ("hotel", "Which of the two Portuguese hotels the booking is for.", "City Hotel, Resort Hotel", "Text (category)", "Steps 9–10"),
    ("is_canceled", "1 if the booking was canceled or a no-show, 0 if the guest stayed. The quick flag behind the cancellation rate.", "0, 1", "Number (0/1 flag)", "Step 9"),
    ("lead_time", "Days between the booking being made and the arrival date. Longer lead time = booked further ahead.", "0, 7, 342", "Whole number (days)", "Steps 5, 9–10"),
    ("arrival_date_year", "Year of arrival. Combined with month and day in Step 4 to build a real date.", "2015, 2016, 2017", "Whole number (year)", "Step 4"),
    ("arrival_date_month", "Month of arrival, written as a word — which is why Step 4 must turn it into a month number (MONTH(1&month) in Excel; MATCH equivalent in this workbook).", "July, August", "Text (month name)", "Step 4"),
    ("arrival_date_day_of_month", "Day of the month of arrival (1–31).", "1, 15, 31", "Whole number (day)", "Step 4"),
    ("stays_in_weekend_nights", "Weekend nights (Saturday/Sunday) in the stay. Added to week nights in Step 5.", "0, 1, 2", "Whole number", "Steps 5–6"),
    ("stays_in_week_nights", "Weekday nights in the stay. Added to weekend nights in Step 5.", "0, 1, 5", "Whole number", "Steps 5–6"),
    ("adults", "Number of adults on the booking. Part of total_guests in Step 5.", "1, 2, 3", "Whole number", "Steps 5–6"),
    ("children", "Number of children on the booking. Contains 4 'NA' values in the full data, fixed to 0 in Step 3.", "0, 1, 2 (raw: NA)", "Whole number", "Steps 3, 5–6"),
    ("babies", "Number of babies on the booking. Part of total_guests in Step 5.", "0, 1", "Whole number", "Steps 5–6"),
    ("country", "Guest's country code. 488 rows say 'NULL' in the full data — relabelled 'Unknown' in Step 2 so they stay visible in filters.", "PRT, GBR, FRA (raw: NULL)", "Text (country code)", "Step 2"),
    ("market_segment", "How the booking was sold (online travel agent, direct, groups…). 2 rows say 'Undefined' — relabelled 'Unknown' in Step 2.", "Online TA, Direct, Groups", "Text (category)", "Steps 2, 9–10"),
    ("deposit_type", "Deposit terms: no deposit, non-refundable, or refundable. The Non Refund group is the dashboard's big surprise.", "No Deposit, Non Refund, Refundable", "Text (category)", "Steps 9–10"),
    ("is_repeated_guest", "1 if the guest has stayed before, 0 if they are new.", "0, 1", "Number (0/1 flag)", "Step 9"),
    ("previous_cancellations", "How many bookings this guest had canceled before this one.", "0, 1, 2", "Whole number", "Step 9"),
    ("booking_changes", "How many times the booking was changed after it was made.", "0, 1, 3", "Whole number", "Step 9"),
    ("adr", "Average daily rate: the price per night. Currency is not stated in the source; € is assumed (Portugal). 2 outliers flagged in Step 7.", "75.00, 101.01 (avg)", "Number (currency/night)", "Steps 3, 7–9"),
    ("total_of_special_requests", "How many special requests the guest made (extra bed, quiet room…). More requests = far fewer cancellations.", "0, 1, 2", "Whole number", "Step 9"),
    ("reservation_status", "Final outcome of the booking. Turned into booking_status (Completed / Canceled / No-show) in Step 5.", "Check-Out, Canceled, No-Show", "Text (category)", "Steps 5, 8–9"),
]
assert [r[0] for r in KEPT_GUIDE] == KEPT
r = 3
for j, h in enumerate(["Kept column", "Plain-English meaning", "Example values", "Data type", "Video step"], 1):
    cell = guide.cell(row=r, column=j, value=h); cell.font = hdr_font
    cell.fill = PatternFill("solid", fgColor=BLUE); cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
guide.row_dimensions[r].height = 28
for vals in KEPT_GUIDE:
    r += 1
    for j, v in enumerate(vals, 1):
        cell = guide.cell(row=r, column=j, value=v)
        cell.font = Font(name="Calibri", size=11, bold=(j == 1), color=NAVY if j == 1 else "000000")
        cell.alignment = Alignment(vertical="top", wrap_text=True); cell.border = BORDER
        if r % 2 == 0:
            cell.fill = PatternFill("solid", fgColor="F4F8FE")
    guide.row_dimensions[r].height = 42

r += 2
guide.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5)
c = guide.cell(row=r, column=1, value="DROPPED COLUMNS — in the source file, not in the teaching extract (dropping them changes no KPI)")
c.font = Font(name="Calibri", size=12, bold=True, color=WHITE); c.fill = PatternFill("solid", fgColor=NAVY)
guide.row_dimensions[r].height = 26
r += 1
for j, h in enumerate(["Dropped column", "Why it was dropped for this lesson", "", "", "Video step"], 1):
    if not h:
        continue
    cell = guide.cell(row=r, column=j, value=h); cell.font = hdr_font
    cell.fill = PatternFill("solid", fgColor=BLUE); cell.alignment = Alignment(horizontal="center", vertical="center")
guide.merge_cells(start_row=r, start_column=2, end_row=r, end_column=4)
DROPPED = [
    ("arrival_date_week_number", "Redundant once arrival_date is built in Step 4 — the week can be derived from the date.", "Step 4"),
    ("meal", "Extra category column beyond this lesson's scope; market_segment already teaches how to clean and chart categories.", "—"),
    ("customer_type", "Extra category column beyond this lesson's scope; market_segment already teaches how to clean and chart categories.", "—"),
    ("distribution_channel", "Extra category column beyond this lesson's scope; market_segment already teaches channels.", "—"),
    ("previous_bookings_not_canceled", "Not needed for this episode's KPIs; previous_cancellations already teaches guest history.", "—"),
    ("reserved_room_type", "Room-type code not needed for this episode's KPIs.", "—"),
    ("assigned_room_type", "Room-type code not needed for this episode's KPIs.", "—"),
    ("agent", "ID column with 16,340 'NULL' values in the full data — IDs teach nothing in an Excel-basics lesson.", "Step 2 (context)"),
    ("company", "ID column with 112,593 'NULL' values in the full data — almost entirely empty.", "Step 2 (context)"),
    ("days_in_waiting_list", "Not needed for this episode's KPIs.", "—"),
    ("required_car_parking_spaces", "Not needed for this episode's KPIs.", "—"),
    ("reservation_status_date", "Date the status last changed; not needed for KPIs (arrival_date is the date this lesson builds).", "—"),
]
assert len(DROPPED) == 12 and len(KEPT) + len(DROPPED) == 32
for name, reason, step in DROPPED:
    r += 1
    a = guide.cell(row=r, column=1, value=name); a.font = Font(name="Calibri", size=11, bold=True, color=NAVY)
    a.alignment = Alignment(vertical="top", wrap_text=True); a.border = BORDER
    guide.merge_cells(start_row=r, start_column=2, end_row=r, end_column=4)
    b = guide.cell(row=r, column=2, value=reason); b.font = Font(name="Calibri", size=11)
    b.alignment = Alignment(vertical="top", wrap_text=True); b.border = BORDER
    e = guide.cell(row=r, column=5, value=step); e.font = Font(name="Calibri", size=11)
    e.alignment = Alignment(vertical="top", wrap_text=True); e.border = BORDER
    guide.row_dimensions[r].height = 36
guide.freeze_panes = "A4"
guide.sheet_properties.pageSetUpPr.fitToPage = True
guide.page_setup.orientation = "landscape"; guide.page_setup.paperSize = guide.PAPERSIZE_A4
guide.page_setup.fitToWidth = 1; guide.page_setup.fitToHeight = 0

# --- Raw_Extract + Cleaned_Extract: same first 2,000 rows, 20 kept columns ---
raw = pd.read_csv(FILES / "dataset/hotel_bookings_raw.csv", low_memory=False, keep_default_na=False, dtype=str)
assert raw.shape == (119390, 32)
extract = raw.head(2000)[KEPT].copy()
NUMERIC = {"is_canceled", "lead_time", "arrival_date_year", "arrival_date_day_of_month",
           "stays_in_weekend_nights", "stays_in_week_nights", "adults", "babies",
           "is_repeated_guest", "previous_cancellations", "booking_changes",
           "total_of_special_requests"}

def extract_value(col, v, cleaned):
    v = str(v).strip()
    if cleaned:
        if col == "country" and v in ("", "NULL"):
            return "Unknown"                      # Step 2
        if col == "market_segment" and v in ("", "Undefined"):
            return "Unknown"                      # Step 2
        if col == "children" and v in ("", "NA"):
            return 0                              # Step 3
    if col in NUMERIC or col == "children":
        try:
            return int(float(v))
        except ValueError:
            return v                              # e.g. raw children = NA stays visible
    if col == "adr":
        try:
            return float(v)
        except ValueError:
            return v
    return v

def build_extract(title, label, cleaned, tab):
    sh = wb.create_sheet(title)
    sh.sheet_properties.tabColor = tab
    sh.sheet_view.showGridLines = False
    helpers = ["arrival_date", "total_nights", "total_guests", "booking_status",
               "lead_time_band", "adr_valid", "estimated_room_revenue", "analysis_ready"] if cleaned else []
    ncols = len(KEPT) + len(helpers)
    sh.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    lab = sh.cell(row=1, column=1, value=label)
    lab.font = Font(name="Calibri", size=11, bold=True, color=WHITE); lab.fill = PatternFill("solid", fgColor=NAVY)
    lab.alignment = Alignment(vertical="center", wrap_text=True); sh.row_dimensions[1].height = 34
    for j, col in enumerate(KEPT + helpers, 1):
        cell = sh.cell(row=2, column=j, value=col)
        is_helper = j > len(KEPT)
        cell.font = Font(name="Calibri", size=10, bold=True, color=NAVY if is_helper else WHITE)
        cell.fill = PatternFill("solid", fgColor=GOLD if is_helper else BLUE); cell.border = BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        sh.column_dimensions[get_column_letter(j)].width = min(max(len(col) + 2, 12), 24)
    sh.row_dimensions[2].height = 40
    for i, (_, rec) in enumerate(extract.iterrows()):
        row = 3 + i
        for j, col in enumerate(KEPT, 1):
            cell = sh.cell(row=row, column=j, value=extract_value(col, rec[col], cleaned))
            cell.font = Font(name="Calibri", size=9)
            if col == "adr":
                cell.number_format = '€#,##0.00'
            if i % 2 == 1:
                cell.fill = PatternFill("solid", fgColor="F4F8FE")
        if cleaned:
            # LIVE formulas (Steps 4-8) referencing this row's own cells:
            # D=year E=month F=day G/H=nights I-K=guests C=lead_time R=adr T=status
            formulas = [
                f'=DATE(D{row},MATCH(E{row},{{"January","February","March","April","May","June","July","August","September","October","November","December"}},0),F{row})',                                            # Step 4 arrival_date
                f"=SUM(G{row}:H{row})",                                                            # Step 5 total_nights
                f"=SUM(I{row}:K{row})",                                                            # Step 5 total_guests
                f'=IF(T{row}="Check-Out","Completed",IF(T{row}="No-Show","No-show","Canceled"))',  # Step 5 booking_status
                (f'=IF(C{row}<=7,"0-7 days",IF(C{row}<=30,"8-30 days",IF(C{row}<=90,"31-90 days",'
                 f'IF(C{row}<=180,"91-180 days",IF(C{row}<=365,"181-365 days","365+ days")))))'),   # Step 5 lead_time_band
                f"=IF(AND(R{row}>=0,R{row}<=1000),1,0)",                                           # Step 7 adr_valid
                f'=IF(AND(X{row}="Completed",Z{row}=1),R{row}*V{row},0)',                          # Step 8 revenue
                f"=IF(AND(W{row}>0,V{row}>0),1,0)",                                                # Step 6 analysis_ready
            ]
            for k, f in enumerate(formulas):
                cell = sh.cell(row=row, column=len(KEPT) + 1 + k, value=f)
                cell.font = Font(name="Calibri", size=9)
                cell.fill = PatternFill("solid", fgColor="FFF3CD" if i % 2 == 0 else "FFE9B8")
            sh.cell(row=row, column=21).number_format = 'yyyy-mm-dd'   # arrival_date
            sh.cell(row=row, column=27).number_format = '€#,##0.00'   # estimated_room_revenue
    sh.auto_filter.ref = f"A2:{get_column_letter(ncols)}2002"
    sh.freeze_panes = "A3"
    sh.sheet_properties.pageSetUpPr.fitToPage = True
    sh.page_setup.orientation = "landscape"; sh.page_setup.paperSize = sh.PAPERSIZE_A3
    sh.page_setup.fitToWidth = 1; sh.page_setup.fitToHeight = 0
    return sh

build_extract("Raw_Extract",
              "RAW EXTRACT — first 2,000 of 119,390 raw rows, 20 kept columns only (teaching extract; see Column_Guide for the 12 dropped columns). "
              "Values exactly as downloaded, including 'NULL' country labels. Full raw file: dataset/hotel_bookings_raw.csv",
              cleaned=False, tab=MIDGREY)
build_extract("Cleaned_Extract",
              "CLEANED EXTRACT — the same 2,000 rows after Steps 2–3 (missing labels fixed, children NA → 0, numbers as numbers). "
              "Gold columns U–AB are LIVE Excel formulas from Steps 4–8 — click any cell to see its formula. "
              "Full cleaned data (118,565 analysis-ready rows): dataset/hotel_bookings_cleaned.csv",
              cleaned=True, tab="2E9E5B")

# --- KPI_Definitions: exact formula text on Cleaned_Extract ranges + video step ---
kd.column_dimensions["E"].width = 16
kd.merge_cells("A1:E1")
hdr = kd.cell(row=2, column=5, value="Video step"); hdr.font = hdr_font
hdr.fill = PatternFill("solid", fgColor=BLUE); hdr.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
CE = "Cleaned_Extract!"
KPI_FORMULAS = [
    (f"=SUM({CE}AB3:AB2002)", "Steps 6, 9"),
    (f'=COUNTIFS({CE}AB3:AB2002,1,{CE}X3:X2002,"Canceled")+COUNTIFS({CE}AB3:AB2002,1,{CE}X3:X2002,"No-show")', "Step 9"),
    ("=canceled_cell/total_bookings_cell   (in this workbook: Summary_Tables!B6 is =B5/B4; format as %)", "Step 9"),
    (f'=COUNTIFS({CE}AB3:AB2002,1,{CE}X3:X2002,"Completed")', "Step 9"),
    (f'=AVERAGEIFS({CE}R3:R2002,{CE}X3:X2002,"Completed",{CE}Z3:Z2002,1,{CE}AB3:AB2002,1)', "Steps 7, 9"),
    (f'=SUMIFS({CE}AA3:AA2002,{CE}X3:X2002,"Completed",{CE}AB3:AB2002,1)   where AA itself is =IF(AND(X3="Completed",Z3=1),R3*V3,0)', "Steps 8–9"),
    (f"=AVERAGEIF({CE}AB3:AB2002,1,{CE}C3:C2002)", "Step 9"),
    (f'=AVERAGEIFS({CE}V3:V2002,{CE}X3:X2002,"Completed",{CE}AB3:AB2002,1)   where V itself is =SUM(G3:H3)', "Steps 5, 9"),
    (f'=IF({CE}C3<=7,"0-7 days",IF({CE}C3<=30,"8-30 days",IF({CE}C3<=90,"31-90 days",IF({CE}C3<=180,"91-180 days",IF({CE}C3<=365,"181-365 days","365+ days")))))', "Step 5"),
]
for i, (formula, step) in enumerate(KPI_FORMULAS):
    row = 3 + i
    d = kd.cell(row=row, column=4, value=formula)
    d.font = Font(name="Consolas", size=10); d.alignment = Alignment(vertical="top", wrap_text=True); d.border = BORDER
    e = kd.cell(row=row, column=5, value=step)
    e.font = Font(name="Calibri", size=11, bold=True, color=NAVY)
    e.alignment = Alignment(vertical="top", wrap_text=True); e.border = BORDER
kd.merge_cells("A13:E14")
note = kd.cell(row=13, column=1, value=(
    "Try these formulas yourself on Cleaned_Extract — they will give extract-only answers for the 2,000 teaching rows. "
    "The headline KPIs on the Dashboard use the same formula patterns on the full cleaned data (118,565 analysis-ready rows) via Summary_Tables, "
    "so the numbers differ by design. Column letters: C=lead_time, R=adr, V=total_nights, X=booking_status, Z=adr_valid, "
    "AA=estimated_room_revenue, AB=analysis_ready."))
note.font = Font(name="Calibri", size=10, italic=True, color=MIDGREY)
note.alignment = Alignment(wrap_text=True, vertical="top")

# --- Sheet order mirrors the video ---
ORDER = ["Dashboard", "README_How_to_Use", "Column_Guide", "Raw_Extract",
         "Cleaned_Extract", "Summary_Tables", "KPI_Definitions"]
wb._sheets = [wb[name] for name in ORDER]
wb.active = wb["Dashboard"]
OUT.parent.mkdir(parents=True, exist_ok=True)
wb.save(OUT)
print("Wrote", OUT)
print("Sheets:", wb.sheetnames)
print("KPI cells:", KPI_CELL)
print("Table starts:", starts)
