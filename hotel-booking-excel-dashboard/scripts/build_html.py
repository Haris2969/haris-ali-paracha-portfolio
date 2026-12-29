#!/usr/bin/env python3
"""Build standalone hotel-booking-dashboard.html (no CDN).
Embeds a hotel x segment x year x month x lead-band x deposit aggregate cube
computed from the cleaned CSV; asserted against stats.json at 'All' defaults."""
import base64, json
from pathlib import Path
import pandas as pd

BASE = Path.home() / "workspace/goals/h-consultation-daily-youtube-and-facebook-content"
HIDDEN, FILES = BASE / "hidden_files/episode-02", BASE / "files/episode-02"
OUT = FILES / "dashboard/hotel-booking-dashboard.html"
LOGO = Path.home() / "workspace/your_files/h-consultation/logo.png"

stats = json.loads((HIDDEN / "stats.json").read_text()); kpi = stats["kpi"]
df = pd.read_csv(FILES / "dataset/hotel_bookings_cleaned.csv", low_memory=False)

HOTELS = ["City Hotel", "Resort Hotel"]
SEGMENTS = ["Online TA", "Offline TA/TO", "Groups", "Direct", "Corporate", "Complementary", "Aviation", "Unknown"]
YEARS = [2015, 2016, 2017]
LEADS = ["0-7 days", "8-30 days", "31-90 days", "91-180 days", "181-365 days", "365+ days"]
DEPOSITS = ["No Deposit", "Non Refund", "Refundable"]

df["canceled_flag"] = (df.booking_status != "Completed").astype(int)
df["completed_flag"] = (df.booking_status == "Completed").astype(int)
df["adr_completed_valid"] = df.adr.where((df.booking_status == "Completed") & (df.adr_valid == 1), 0.0)
df["adr_count"] = ((df.booking_status == "Completed") & (df.adr_valid == 1)).astype(int)

g = df.groupby(["hotel", "market_segment", "arrival_date_year", "arrival_month_num",
                "lead_time_band", "deposit_type"], observed=True).agg(
    bookings=("hotel", "size"), canceled=("canceled_flag", "sum"),
    completed=("completed_flag", "sum"), lead_sum=("lead_time", "sum"),
    adr_sum=("adr_completed_valid", "sum"), adr_count=("adr_count", "sum"),
    revenue=("estimated_room_revenue", "sum")).reset_index()

records = []
for _, r in g.iterrows():
    records.append([HOTELS.index(r.hotel), SEGMENTS.index(r.market_segment), YEARS.index(int(r.arrival_date_year)),
                    int(r.arrival_month_num), LEADS.index(r.lead_time_band), DEPOSITS.index(r.deposit_type),
                    int(r.bookings), int(r.canceled), int(r.completed), int(r.lead_sum),
                    round(float(r.adr_sum), 2), int(r.adr_count), round(float(r.revenue), 2)])

# QA gate: All-default KPIs must match stats.json exactly (rounded as displayed)
tot = {k: sum(rec[i] for rec in records) for k, i in
       [("bookings", 6), ("canceled", 7), ("completed", 8), ("lead", 9), ("adr_sum", 10), ("adr_count", 11), ("revenue", 12)]}
assert tot["bookings"] == kpi["total_bookings"] == 118565, tot
assert tot["canceled"] == kpi["canceled_bookings"] == 44176
assert tot["completed"] == kpi["completed_stays"] == 74389
assert round(100 * tot["canceled"] / tot["bookings"], 2) == kpi["cancellation_rate_pct"] == 37.26
assert round(tot["adr_sum"] / tot["adr_count"], 2) == kpi["avg_adr_completed"] == 101.01
assert round(tot["revenue"]) == round(kpi["estimated_room_revenue_completed"]) == 25986976
assert round(tot["lead"] / tot["bookings"], 1) == kpi["avg_lead_time_days"] == 104.5
print(f"Cube rows: {len(records)}  All-KPI check vs stats.json: PASS  {tot}")

logo_b64 = base64.b64encode(LOGO.read_bytes()).decode() if LOGO.exists() else ""
data_json = json.dumps({"hotels": HOTELS, "segments": SEGMENTS, "years": YEARS,
                        "leads": LEADS, "deposits": DEPOSITS, "records": records}, separators=(",", ":"))

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hotel Booking Demand — Dashboard | H. Consultation</title>
<style>
  :root{--navy:#04122B;--blue:#1473E6;--sky:#60C8FF;--gold:#F5B731;--light:#EAF2FC;--grey:#5A6B82;--line:#C9D6E8}
  *{box-sizing:border-box} body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;background:#F4F8FE;color:var(--navy)}
  header{background:var(--navy);color:#fff;padding:22px 28px;display:flex;gap:20px;align-items:center;flex-wrap:wrap}
  header img{width:76px;height:76px;border-radius:10px;background:#fff}
  header h1{margin:0;font-size:clamp(24px,4vw,38px);line-height:1.1}
  header .sub{color:var(--sky);font-size:clamp(14px,2vw,18px);margin-top:6px}
  header .src{color:#C9D6E8;font-size:13px;margin-top:6px;max-width:900px}
  main{max-width:1440px;margin:0 auto;padding:20px 22px 30px}
  .filters{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px 18px;display:flex;gap:16px;flex-wrap:wrap;align-items:end}
  .filters label{display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:700;color:var(--blue);text-transform:uppercase;letter-spacing:.04em}
  select{font-size:16px;padding:9px 12px;border:1.5px solid var(--line);border-radius:8px;background:#fff;color:var(--navy);min-width:170px}
  button{font-size:15px;font-weight:700;padding:10px 18px;border:0;border-radius:8px;background:var(--gold);color:var(--navy);cursor:pointer}
  .showing{margin:14px 2px 0;font-size:15px;color:var(--grey)} .showing strong{color:var(--navy)}
  .cards{display:grid;grid-template-columns:repeat(6,1fr);gap:14px;margin:16px 0}
  .card{background:#fff;border:1px solid var(--line);border-top:4px solid var(--gold);border-radius:12px;padding:16px 12px;text-align:center}
  .card .label{font-size:12px;font-weight:800;color:var(--blue);text-transform:uppercase;letter-spacing:.05em}
  .card .value{font-size:clamp(22px,2.6vw,32px);font-weight:800;margin:8px 0 4px;white-space:nowrap}
  .card .note{font-size:12.5px;color:var(--grey)}
  .insights{background:#FFF3CD;border:1px solid #F0D48A;border-radius:12px;padding:14px 18px;font-size:15.5px;line-height:1.55}
  .charts{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}
  .panel{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px 18px 8px}
  .panel h2{margin:0;font-size:19px} .panel p{margin:5px 0 4px;color:var(--grey);font-size:13.5px}
  svg{width:100%;height:auto;display:block}
  footer{margin-top:18px;color:var(--grey);font-size:13.5px;line-height:1.6;background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px 18px}
  @media(max-width:1000px){.cards{grid-template-columns:repeat(3,1fr)}.charts{grid-template-columns:1fr}}
  @media(max-width:560px){.cards{grid-template-columns:repeat(2,1fr)}select{min-width:140px;width:100%}.filters label{flex:1 1 140px}}
</style>
</head>
<body>
<header>
  <img src="data:image/png;base64,__LOGO__" alt="H. Consultation logo">
  <div>
    <h1>Hotel Booking Demand — Dashboard</h1>
    <div class="sub">Two Portuguese hotels &bull; arrivals 1 Jul 2015 – 31 Aug 2017 &bull; 118,565 analysis-ready bookings</div>
    <div class="src">H. Consultation &bull; Portfolio / sample project (not client work) &bull; Source: Kaggle “Hotel booking demand”
      (Jesse Mostipak, CC BY 4.0); originally Antonio, Almeida &amp; Nunes, Data in Brief 2019. Use the filters — every KPI card and chart updates.</div>
  </div>
</header>
<main>
  <section class="filters" aria-label="Dashboard filters">
    <label>Hotel
      <select id="f-hotel"><option value="-1">All hotels</option><option value="0">City Hotel</option><option value="1">Resort Hotel</option></select></label>
    <label>Market segment
      <select id="f-segment"><option value="-1">All segments</option></select></label>
    <label>Arrival year
      <select id="f-year"><option value="-1">All years</option><option value="0">2015 (Jul–Dec)</option><option value="1">2016</option><option value="2">2017 (Jan–Aug)</option></select></label>
    <label>Arrival month
      <select id="f-month"><option value="-1">All months</option></select></label>
    <button id="reset" type="button">Reset filters</button>
  </section>
  <p class="showing" id="showing"></p>

  <section class="cards">
    <div class="card"><div class="label">Total bookings</div><div class="value" id="k-bookings">—</div><div class="note">analysis-ready rows</div></div>
    <div class="card"><div class="label">Cancellation rate</div><div class="value" id="k-cancel">—</div><div class="note" id="k-cancel-note">canceled incl. no-shows</div></div>
    <div class="card"><div class="label">Completed stays</div><div class="value" id="k-completed">—</div><div class="note">checked out</div></div>
    <div class="card"><div class="label">Avg ADR (completed)</div><div class="value" id="k-adr">—</div><div class="note">median €93.39 overall</div></div>
    <div class="card"><div class="label">Est. room revenue</div><div class="value" id="k-revenue">—</div><div class="note">completed stays only</div></div>
    <div class="card"><div class="label">Avg lead time</div><div class="value" id="k-lead">—</div><div class="note">booking → arrival</div></div>
  </section>

  <section class="insights"><strong>Key insights (all data):</strong> the longer guests book ahead, the more they cancel — 9.7% within a week of arrival
    vs 67.7% at 365+ days. Groups cancel most (61.2%); Direct bookings cancel least of the large segments (15.5%). City Hotel cancels far more than
    Resort Hotel (41.9% vs 28.0%). Non-refundable bookings show a 99.4% cancellation rate in this dataset — a data pattern to investigate,
    not proof guests happily lose money. Try filtering to one hotel or segment and watch the story change.</section>

  <section class="charts">
    <div class="panel"><h2>Cancellation rate by lead-time band</h2><p>Book early, cancel more. Bars = share of bookings canceled (incl. no-shows).</p><div id="c-lead"></div></div>
    <div class="panel"><h2>Bookings &amp; cancellation rate by segment</h2><p>Sky bars = bookings (left axis); gold line = cancellation rate (right axis). Unknown segment (n=2) excluded from this chart.</p><div id="c-segment"></div></div>
    <div class="panel"><h2>Est. room revenue &amp; avg ADR by arrival month</h2><p>Blue bars = estimated room revenue, completed stays (left axis); gold line = avg ADR (right axis). Summer is peak season.</p><div id="c-month"></div></div>
    <div class="panel"><h2>Cancellation rate by deposit type</h2><p>The Non Refund paradox: almost every non-refundable booking in the file is recorded as canceled.</p><div id="c-deposit"></div></div>
  </section>

  <section class="panel" style="margin-top:16px">
    <h2>How this was built in Excel (Steps 1–10)</h2>
    <p>The companion workbook teaches from a clearly labelled 20-column extract of this dataset and mirrors these exact steps —
       pause the video at any step and find the same formula in the workbook (Cleaned_Extract helper columns, KPI_Definitions formula text).</p>
    <ol style="line-height:1.65;font-size:15px;margin:10px 0 14px;padding-left:22px">
      <li><strong>Check duplicates</strong> — Remove Duplicates on a copy to count them (31,994 exact-duplicate extra copies); flag and keep them in the real data (no booking ID; group bookings).</li>
      <li><strong>Fix missing labels</strong> — filters + Find &amp; Replace: country “NULL”/blank → “Unknown” (488 rows), market_segment “Undefined” → “Unknown” (2 rows).</li>
      <li><strong>Fix children “NA” → 0</strong> (4 rows) and set number formats/types so numbers stored as text become real numbers.</li>
      <li><strong>Build arrival_date</strong> with <code>=DATE(arrival_date_year, MONTH(1&amp;arrival_date_month), arrival_date_day_of_month)</code> (the workbook uses the equivalent MATCH form so it also calculates in LibreOffice).</li>
      <li><strong>Helper columns</strong> — <code>total_nights =SUM(weekend:week nights)</code>, <code>total_guests =SUM(adults:babies)</code>,
          <code>booking_status =IF(...)</code>, <code>lead_time_band</code> with nested <code>=IF(...)</code>.</li>
      <li><strong>Exclude impossible stays</strong> with filters — 180 zero-guest + 715 zero-night = 825 rows excluded, leaving 118,565 analysis-ready rows.</li>
      <li><strong>Flag ADR outliers</strong> — filters for adr &lt; 0 and adr &gt; 1000 (1 row each); <code>adr_valid =IF(AND(adr&gt;=0,adr&lt;=1000),1,0)</code>.</li>
      <li><strong>Revenue helper</strong> — <code>estimated_room_revenue =IF(AND(booking_status="Completed",adr_valid=1),adr*total_nights,0)</code>.</li>
      <li><strong>KPI formulas</strong> — cancellation rate <code>=canceled/bookings</code>, avg ADR with <code>=AVERAGEIFS(...)</code>, revenue with <code>=SUMIFS(...)</code>.</li>
      <li><strong>Charts from summary tables</strong> — build the summary tables first, then chart each table; every chart above comes from one.</li>
    </ol>
  </section>

  <footer>
    <strong>How to read this:</strong> KPI cards respect all four filters. Each breakdown chart respects the other filters but not its own dimension,
    so you can still compare categories (e.g. the segment chart stays comparable while a segment is selected; the month chart respects the year filter).
    <strong>Currency:</strong> the source file does not state a currency; € is assumed because both hotels are in Portugal.
    <strong>Definitions:</strong> “Canceled” includes 1,193 no-shows overall. ADR/revenue cover completed stays only and exclude 2 flagged ADR outliers
    (adr_valid = 0). Revenue = ADR × total nights, so it is estimated room revenue, not audited income.
    <strong>Duplicates:</strong> 31,994 exact-duplicate rows were flagged and kept (no booking ID exists; duplicates concentrate in group bookings).
    <strong>Credit:</strong> Kaggle “Hotel booking demand” by Jesse Mostipak, CC BY 4.0 (https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand),
    originally Antonio, Almeida &amp; Nunes, Data in Brief 2019. Portfolio/sample work by Haris Ali Paracha, H. Consultation — not client work.
  </footer>
</main>
<script>
const DATA = __DATA__;
const MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"];
const M3 = MONTHS.map(m=>m.slice(0,3));
const $ = id => document.getElementById(id);
DATA.segments.forEach((s,i)=>{const o=document.createElement("option");o.value=i;o.textContent=s;$("f-segment").appendChild(o);});
MONTHS.forEach((m,i)=>{const o=document.createElement("option");o.value=i+1;o.textContent=m;$("f-month").appendChild(o);});

const fmtInt = n => Math.round(n).toLocaleString("en-GB");
const fmtEUR = n => "€" + Math.round(n).toLocaleString("en-GB");
const fmtEUR2 = n => "€" + n.toLocaleString("en-GB",{minimumFractionDigits:2,maximumFractionDigits:2});
const fmtPct = x => (100*x).toFixed(2) + "%";
const fmtPct1 = x => (100*x).toFixed(1) + "%";

function filters(){return {hotel:+$("f-hotel").value, segment:+$("f-segment").value, year:+$("f-year").value, month:+$("f-month").value};}
// record: [hotel,segment,year,month,lead,deposit, bookings,canceled,completed,lead_sum,adr_sum,adr_count,revenue]
function aggregate(f, ignore){
  const t={bookings:0,canceled:0,completed:0,lead:0,adrSum:0,adrCount:0,revenue:0};
  for(const r of DATA.records){
    if(ignore!=="hotel"   && f.hotel  >=0 && r[0]!==f.hotel) continue;
    if(ignore!=="segment" && f.segment>=0 && r[1]!==f.segment) continue;
    if(ignore!=="year"    && f.year   >=0 && r[2]!==f.year) continue;
    if(ignore!=="month"   && f.month  >=0 && r[3]!==f.month) continue;
    t.bookings+=r[6]; t.canceled+=r[7]; t.completed+=r[8]; t.lead+=r[9];
    t.adrSum+=r[10]; t.adrCount+=r[11]; t.revenue+=r[12];
  }
  return t;
}
function aggregateBy(f, dimIdx, ignore, nCats){
  const out=Array.from({length:nCats},()=>({bookings:0,canceled:0,completed:0,lead:0,adrSum:0,adrCount:0,revenue:0}));
  for(const r of DATA.records){
    if(ignore!=="hotel"   && f.hotel  >=0 && r[0]!==f.hotel) continue;
    if(ignore!=="segment" && f.segment>=0 && r[1]!==f.segment) continue;
    if(ignore!=="year"    && f.year   >=0 && r[2]!==f.year) continue;
    if(ignore!=="month"   && f.month  >=0 && r[3]!==f.month) continue;
    const t=out[dimIdx===3 ? r[3]-1 : r[dimIdx]];
    t.bookings+=r[6]; t.canceled+=r[7]; t.completed+=r[8]; t.lead+=r[9];
    t.adrSum+=r[10]; t.adrCount+=r[11]; t.revenue+=r[12];
  }
  return out;
}

// Generic SVG bar chart with optional line on a secondary axis.
function chart(el, cats, bars, barFmt, opts){
  opts=opts||{};
  const W=640,H=340,L=64,R=opts.line?64:18,T=30,B=58,pw=W-L-R,ph=H-T-B;
  const bMax=Math.max(...bars,0)*1.15||1;
  const lMax=opts.line?Math.max(...opts.line.values.filter(v=>v!==null),0)*1.2||1:1;
  const n=cats.length, slot=pw/n, bw=Math.min(56,slot*0.62);
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${opts.title||"chart"}">`;
  for(let i=0;i<=4;i++){
    const y=T+ph-(ph*i/4);
    s+=`<line x1="${L}" y1="${y}" x2="${L+pw}" y2="${y}" stroke="#E3ECF7"/><text x="${L-8}" y="${y+4}" text-anchor="end" font-size="12" fill="#5A6B82">${barFmt(bMax*i/4)}</text>`;
    if(opts.line) s+=`<text x="${L+pw+8}" y="${y+4}" font-size="12" fill="#9A6B00">${opts.line.fmt(lMax*i/4)}</text>`;
  }
  bars.forEach((v,i)=>{
    const x=L+slot*i+(slot-bw)/2, h=ph*v/bMax, y=T+ph-h;
    const fill=(opts.highlight&&opts.highlight(i))?"#F5B731":(opts.color||"#1473E6");
    s+=`<rect x="${x}" y="${y}" width="${bw}" height="${h}" rx="3" fill="${fill}"><title>${cats[i]}: ${opts.barTitle?opts.barTitle(v,i):barFmt(v)}</title></rect>`;
    if(opts.barLabels) s+=`<text x="${x+bw/2}" y="${y-6}" text-anchor="middle" font-size="12.5" font-weight="700" fill="#04122B">${opts.barLabels(v,i)}</text>`;
    const lx=L+slot*i+slot/2;
    s+= opts.rotate
      ? `<text x="${lx}" y="${T+ph+14}" text-anchor="end" font-size="12.5" fill="#33475E" transform="rotate(-32 ${lx} ${T+ph+14})">${cats[i]}</text>`
      : `<text x="${lx}" y="${T+ph+20}" text-anchor="middle" font-size="12.5" fill="#33475E">${cats[i]}</text>`;
  });
  if(opts.line){
    const pts=opts.line.values.map((v,i)=>v===null?null:[L+slot*i+slot/2, T+ph-ph*v/lMax]).filter(Boolean);
    s+=`<polyline points="${pts.map(p=>p.join(",")).join(" ")}" fill="none" stroke="#F5B731" stroke-width="3"/>`;
    opts.line.values.forEach((v,i)=>{
      if(v===null) return;
      const x=L+slot*i+slot/2, y=T+ph-ph*v/lMax;
      s+=`<circle cx="${x}" cy="${y}" r="4.5" fill="#F5B731" stroke="#9A6B00"><title>${cats[i]}: ${opts.line.fmt(v)}</title></circle>`;
      if(opts.line.labels) s+=`<text x="${x}" y="${y-10}" text-anchor="middle" font-size="12" font-weight="700" fill="#9A6B00">${opts.line.fmt(v)}</text>`;
    });
  }
  s+=`<line x1="${L}" y1="${T+ph}" x2="${L+pw}" y2="${T+ph}" stroke="#C9D6E8"/></svg>`;
  el.innerHTML=s;
}

function render(){
  const f=filters(), t=aggregate(f,null);
  $("k-bookings").textContent = t.bookings?fmtInt(t.bookings):"0";
  $("k-cancel").textContent = t.bookings?fmtPct(t.canceled/t.bookings):"—";
  $("k-cancel-note").textContent = fmtInt(t.canceled)+" canceled incl. no-shows";
  $("k-completed").textContent = fmtInt(t.completed);
  $("k-adr").textContent = t.adrCount?fmtEUR2(t.adrSum/t.adrCount):"—";
  $("k-revenue").textContent = fmtEUR(t.revenue);
  $("k-lead").textContent = t.bookings?(t.lead/t.bookings).toFixed(1)+" days":"—";
  const parts=[f.hotel<0?"All hotels":DATA.hotels[f.hotel], f.segment<0?"all segments":DATA.segments[f.segment],
               f.year<0?"all years":String(DATA.years[f.year]), f.month<0?"all months":MONTHS[f.month-1]];
  $("showing").innerHTML = "Showing <strong>"+fmtInt(t.bookings)+" bookings</strong> — "+parts.join(" · ")+
    (t.bookings?"":" — no bookings match this combination; try widening a filter.");

  const lead=aggregateBy(f,4,null,DATA.leads.length);
  chart($("c-lead"), DATA.leads, lead.map(x=>x.bookings?x.canceled/x.bookings:0), fmtPct1,
        {title:"Cancellation rate by lead-time band", barLabels:v=>fmtPct1(v),
         barTitle:(v,i)=>fmtPct(v)+" canceled ("+fmtInt(lead[i].canceled)+" of "+fmtInt(lead[i].bookings)+")"});
  const seg=aggregateBy(f,1,"segment",DATA.segments.length).slice(0,7);
  chart($("c-segment"), DATA.segments.slice(0,7), seg.map(x=>x.bookings), v=>fmtInt(v),
        {title:"Bookings and cancellation rate by segment", color:"#60C8FF", rotate:true,
         barTitle:(v,i)=>fmtInt(v)+" bookings",
         line:{values:seg.map(x=>x.bookings?x.canceled/x.bookings:null), fmt:fmtPct1, labels:true}});
  const mon=aggregateBy(f,3,"month",12);
  chart($("c-month"), M3, mon.map(x=>x.revenue), v=>"€"+(v/1e6).toFixed(1)+"M",
        {title:"Revenue and ADR by arrival month", rotate:true,
         barTitle:(v,i)=>fmtEUR(v)+" estimated room revenue",
         line:{values:mon.map(x=>x.adrCount?x.adrSum/x.adrCount:null), fmt:v=>"€"+Math.round(v), labels:false}});
  const dep=aggregateBy(f,5,null,DATA.deposits.length);
  chart($("c-deposit"), DATA.deposits, dep.map(x=>x.bookings?x.canceled/x.bookings:0), fmtPct1,
        {title:"Cancellation rate by deposit type", color:"#04122B", highlight:i=>i===1,
         barLabels:v=>fmtPct1(v),
         barTitle:(v,i)=>fmtPct(v)+" canceled ("+fmtInt(dep[i].canceled)+" of "+fmtInt(dep[i].bookings)+")"});
}
["f-hotel","f-segment","f-year","f-month"].forEach(id=>$(id).addEventListener("change",render));
$("reset").addEventListener("click",()=>{["f-hotel","f-segment","f-year","f-month"].forEach(id=>$(id).value="-1");render();});
render();
</script>
</body>
</html>
"""

html = HTML.replace("__DATA__", data_json).replace("__LOGO__", logo_b64)
# standalone: no external resources (the Kaggle credit URL is plain text, not a loaded resource)
assert 'src="http' not in html and "src='http" not in html and 'href="http' not in html and "<link" not in html
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html, encoding="utf-8")
print("Wrote", OUT, f"({OUT.stat().st_size/1024:.0f} KB, standalone, no CDN)")
