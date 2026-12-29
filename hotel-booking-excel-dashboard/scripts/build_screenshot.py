#!/usr/bin/env python3
"""Render dashboard-screenshot.png (2880x1620) matching the HTML dashboard design.
All numbers from stats.json; asserted against headline KPIs."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import matplotlib.image as mpimg

BASE = Path.home() / "workspace/goals/h-consultation-daily-youtube-and-facebook-content"
HIDDEN, FILES = BASE / "hidden_files/episode-02", BASE / "files/episode-02"
OUT = FILES / "dashboard/dashboard-screenshot.png"
LOGO = Path.home() / "workspace/your_files/h-consultation/logo.png"

NAVY, BLUE, SKY, GOLD, GREY, LIGHT = "#04122B", "#1473E6", "#60C8FF", "#F5B731", "#5A6B82", "#EAF2FC"
stats = json.loads((HIDDEN / "stats.json").read_text()); kpi, T = stats["kpi"], stats["tables"]
assert (kpi["total_bookings"], kpi["cancellation_rate_pct"], kpi["completed_stays"]) == (118565, 37.26, 74389)
assert kpi["avg_adr_completed"] == 101.01 and round(kpi["estimated_room_revenue_completed"]) == 25986976
assert kpi["avg_lead_time_days"] == 104.5

plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": NAVY,
                     "axes.edgecolor": "#C9D6E8", "axes.labelcolor": GREY,
                     "xtick.color": "#33475E", "ytick.color": GREY})
fig = plt.figure(figsize=(19.2, 10.8), dpi=150)
fig.patch.set_facecolor("#F4F8FE")

def panel(x, y, w, h, face="white", edge="#C9D6E8", lw=1.2):
    fig.patches.append(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.008",
                                      transform=fig.transFigure, facecolor=face, edgecolor=edge, linewidth=lw, zorder=1))

# Header
fig.patches.append(plt.Rectangle((0, 0.862), 1, 0.138, transform=fig.transFigure, facecolor=NAVY, zorder=1))
if LOGO.exists():
    ax_logo = fig.add_axes([0.016, 0.876, 0.058, 0.112]); ax_logo.imshow(mpimg.imread(LOGO)); ax_logo.axis("off"); ax_logo.set_zorder(5)
fig.text(0.088, 0.948, "Hotel Booking Demand — Dashboard", fontsize=31, fontweight="bold", color="white", va="center")
fig.text(0.088, 0.912, "Two Portuguese hotels  •  arrivals 1 Jul 2015 – 31 Aug 2017  •  118,565 analysis-ready bookings",
         fontsize=16.5, color=SKY, va="center")
fig.text(0.088, 0.882, "H. Consultation  •  Portfolio / sample project (not client work)  •  Source: Kaggle “Hotel booking demand” "
                       "(Jesse Mostipak, CC BY 4.0); originally Antonio, Almeida & Nunes, Data in Brief 2019",
         fontsize=12.5, color="#C9D6E8", va="center")

# KPI cards
cards = [("TOTAL BOOKINGS", "118,565", "analysis-ready rows"),
         ("CANCELLATION RATE", "37.26%", "44,176 canceled incl. no-shows"),
         ("COMPLETED STAYS", "74,389", "checked out"),
         ("AVG ADR (COMPLETED)", "€101.01", "median €93.39"),
         ("EST. ROOM REVENUE", "€25,986,976", "completed stays only"),
         ("AVG LEAD TIME", "104.5 days", "booking → arrival")]
for i, (label, value, note) in enumerate(cards):
    x = 0.016 + i * 0.1633
    panel(x, 0.742, 0.155, 0.102)
    fig.patches.append(plt.Rectangle((x + 0.004, 0.838), 0.147, 0.004, transform=fig.transFigure, facecolor=GOLD, zorder=2))
    fig.text(x + 0.0775, 0.822, label, fontsize=12, fontweight="bold", color=BLUE, ha="center", va="center")
    fig.text(x + 0.0775, 0.788, value, fontsize=25, fontweight="bold", color=NAVY, ha="center", va="center")
    fig.text(x + 0.0775, 0.758, note, fontsize=11.5, color=GREY, ha="center", va="center")

# Insights strip
panel(0.016, 0.688, 0.968, 0.044, face="#FFF3CD", edge="#F0D48A")
fig.text(0.028, 0.710,
         "KEY INSIGHTS   •   Book early, cancel more: 9.7% within a week vs 67.7% at 365+ days.   •   Groups cancel most (61.2%); Direct least (15.5%).   •   City Hotel 41.9% vs Resort 28.0%.\n"
         "•   Non-refundable bookings show a 99.4% cancellation rate in this dataset — a pattern to investigate, not proof guests happily lose money.",
         fontsize=13, color=NAVY, va="center", linespacing=1.45)

def chart_panel(x, y, w, h, title, subtitle):
    panel(x, y, w, h)
    fig.text(x + 0.014, y + h - 0.026, title, fontsize=17, fontweight="bold", color=NAVY, va="center")
    fig.text(x + 0.014, y + h - 0.052, subtitle, fontsize=11.5, color=GREY, va="center")
    ax = fig.add_axes([x + 0.045, y + 0.062, w - 0.075, h - 0.135])
    ax.set_facecolor("white"); ax.set_zorder(5); ax.grid(axis="y", color="#E3ECF7", linewidth=0.9); ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(labelsize=12)
    return ax

# 1 Lead-time band
ax = chart_panel(0.016, 0.372, 0.478, 0.302, "Cancellation rate by lead-time band",
                 "Bars = share of bookings canceled (incl. no-shows)")
lead = T["by_lead_time_band"]
vals = [r["cancellation_rate_pct"] for r in lead]
ax.bar([r["lead_time_band"] for r in lead], vals, color=BLUE, width=0.62, zorder=3)
for i, v in enumerate(vals):
    ax.text(i, v + 1.6, f"{v:.1f}%", ha="center", fontsize=12.5, fontweight="bold", color=NAVY)
ax.set_ylim(0, 80); ax.set_ylabel("Cancellation rate (%)", fontsize=12)

# 2 Market segment
ax = chart_panel(0.506, 0.372, 0.478, 0.302, "Bookings & cancellation rate by segment",
                 "Sky bars = bookings (left)  •  gold line = cancellation rate (right)  •  Unknown (n=2) excluded")
seg = [r for r in T["by_market_segment"] if r["market_segment"] != "Unknown"]
ax.bar([r["market_segment"] for r in seg], [r["bookings"] for r in seg], color=SKY, width=0.62, zorder=3)
ax.set_ylabel("Bookings", fontsize=12); ax.set_ylim(0, 64000)
ax.yaxis.set_major_formatter(lambda v, p: f"{v:,.0f}")
plt.setp(ax.get_xticklabels(), rotation=24, ha="right")
ax2 = ax.twinx(); ax2.set_zorder(6); ax2.patch.set_visible(False); ax2.set_ylim(0, 80)
ax2.plot(range(len(seg)), [r["cancellation_rate_pct"] for r in seg], color=GOLD, linewidth=3,
         marker="o", markersize=7, markerfacecolor=GOLD, markeredgecolor="#9A6B00", zorder=5)
for i, r in enumerate(seg):
    ax2.text(i, r["cancellation_rate_pct"] + 3.2, f"{r['cancellation_rate_pct']:.1f}%",
             ha="center", fontsize=11.5, fontweight="bold", color="#9A6B00")
ax2.set_ylabel("Cancellation rate (%)", fontsize=12, color="#9A6B00")
ax2.tick_params(labelsize=12, colors="#9A6B00"); ax2.spines["top"].set_visible(False)

# 3 Arrival month
ax = chart_panel(0.016, 0.058, 0.478, 0.302, "Est. room revenue & avg ADR by arrival month",
                 "Blue bars = est. room revenue, completed stays (left)  •  gold line = avg ADR (right)")
mon = T["by_month"]
ax.bar([r["arrival_date_month"][:3] for r in mon], [r["estimated_room_revenue"] / 1e6 for r in mon],
       color=BLUE, width=0.62, zorder=3)
ax.set_ylabel("Est. room revenue (€M)", fontsize=12); ax.set_ylim(0, 5.8)
ax2 = ax.twinx(); ax2.set_zorder(6); ax2.patch.set_visible(False); ax2.set_ylim(0, 180)
ax2.plot(range(12), [r["avg_adr_completed"] for r in mon], color=GOLD, linewidth=3,
         marker="o", markersize=6, markerfacecolor=GOLD, markeredgecolor="#9A6B00", zorder=5)
ax2.set_ylabel("Avg ADR (€)", fontsize=12, color="#9A6B00")
ax2.tick_params(labelsize=12, colors="#9A6B00"); ax2.spines["top"].set_visible(False)

# 4 Deposit type
ax = chart_panel(0.506, 0.058, 0.478, 0.302, "Cancellation rate by deposit type",
                 "The Non Refund paradox: almost every non-refundable booking is recorded as canceled")
dep = T["by_deposit_type"]
vals = [r["cancellation_rate_pct"] for r in dep]
ax.bar([r["deposit_type"] for r in dep], vals, color=[NAVY, GOLD, NAVY], width=0.52, zorder=3)
for i, v in enumerate(vals):
    ax.text(i, v + 2.2, f"{v:.1f}%", ha="center", fontsize=13, fontweight="bold", color=NAVY)
ax.set_ylim(0, 115); ax.set_ylabel("Cancellation rate (%)", fontsize=12)

fig.text(0.016, 0.026,
         "Currency: source does not state a currency; € assumed (Portugal hotels). ADR/revenue: completed stays only, 2 flagged ADR outliers excluded. "
         "Exact duplicates flagged and kept (no booking ID; group bookings).",
         fontsize=11.5, color=GREY, va="center")
fig.text(0.016, 0.008,
         "Built in Excel in Steps 1–10 from a 20-column teaching extract — see the companion workbook. Portfolio/sample work by Haris Ali Paracha, H. Consultation.",
         fontsize=11.5, color=GREY, va="center")

OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, facecolor=fig.get_facecolor())
print("Wrote", OUT)
from PIL import Image
print("Size:", Image.open(OUT).size)
