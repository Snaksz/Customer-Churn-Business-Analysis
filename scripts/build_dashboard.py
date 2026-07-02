"""
Build a self-contained interactive HTML dashboard from reports/metrics.json.

Output: dashboard/churn_dashboard.html  (open directly in a browser — no server)

Five pages (tabs), matching the Power BI / Tableau brief:
  1. Executive Summary    - KPIs, overall churn split, headline findings
  2. Customer Segmentation - tenure cohorts, demographics, CLV by churn status
  3. Churn Drivers        - contract, payment method, monthly charges, support add-ons
  4. Revenue at Risk      - revenue lost by contract, high-risk segment, target list
  5. Recommendations      - findings -> actions

Rendered as inline SVG with hover tooltips, colorblind-safe palette, light/dark
support. No external chart library required.

Run:  python3 scripts/build_dashboard.py
"""

import os
import json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
METRICS = os.path.join(ROOT, "reports", "metrics.json")
OUT = os.path.join(ROOT, "dashboard", "churn_dashboard.html")

with open(METRICS) as f:
    metrics = json.load(f)

DATA_JSON = json.dumps(metrics)

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Customer Churn Dashboard</title>
<style>
  :root{
    --surface-1:#fcfcfb; --page:#f9f9f7; --text-primary:#0b0b0b;
    --text-secondary:#52514e; --muted:#898781; --grid:#e1e0d9;
    --baseline:#c3c2b7; --border:rgba(11,11,11,.10);
    --blue:#2a78d6; --aqua:#1baf7a; --yellow:#eda100; --green:#008300;
    --violet:#4a3aa7; --red:#e34948; --magenta:#e87ba4; --orange:#eb6834;
    --good:#0ca30c; --critical:#d03b3b;
  }
  @media (prefers-color-scheme: dark){
    :root{
      --surface-1:#1a1a19; --page:#0d0d0d; --text-primary:#fff;
      --text-secondary:#c3c2b7; --muted:#898781; --grid:#2c2c2a;
      --baseline:#383835; --border:rgba(255,255,255,.10);
      --blue:#3987e5; --aqua:#199e70; --yellow:#c98500; --green:#008300;
      --violet:#9085e9; --red:#e66767; --magenta:#d55181; --orange:#d95926;
      --good:#0ca30c; --critical:#d03b3b;
    }
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--page);color:var(--text-primary);
       font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:14px}
  header{padding:22px 28px 0}
  h1{margin:0;font-size:22px;letter-spacing:-.02em}
  .sub{color:var(--text-secondary);margin-top:4px;font-size:13px}
  nav{display:flex;gap:4px;margin:16px 28px 0;border-bottom:1px solid var(--border);
      flex-wrap:wrap}
  nav button{appearance:none;border:none;background:none;color:var(--text-secondary);
      font:inherit;font-weight:600;padding:10px 16px;cursor:pointer;border-radius:8px 8px 0 0;
      border-bottom:2px solid transparent}
  nav button:hover{color:var(--text-primary);background:var(--surface-1)}
  nav button.active{color:var(--blue);border-bottom-color:var(--blue)}
  .wrap{padding:16px 28px 40px;max-width:1240px;margin:0 auto}
  .page{display:none}
  .page.active{display:block}
  .kpis{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin:8px 0 8px}
  .kpi{background:var(--surface-1);border:1px solid var(--border);border-radius:12px;
       padding:14px 16px}
  .kpi .label{color:var(--text-secondary);font-size:12px}
  .kpi .value{font-size:22px;font-weight:700;margin-top:6px;letter-spacing:-.02em;
              font-variant-numeric:tabular-nums}
  .kpi.bad .value{color:var(--critical)}
  .grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}
  .card{background:var(--surface-1);border:1px solid var(--border);border-radius:12px;
        padding:16px 18px}
  .card.full{grid-column:1 / -1}
  .card h2{margin:0 0 2px;font-size:15px}
  .card .note{color:var(--muted);font-size:12px;margin-bottom:8px}
  svg{width:100%;height:auto;display:block;overflow:visible}
  .bar{transition:opacity .12s}
  .bar:hover{opacity:.82;cursor:default}
  .axis{fill:var(--muted);font-size:11px}
  .val{fill:var(--text-secondary);font-size:11px;font-variant-numeric:tabular-nums}
  .lbl{fill:var(--text-primary);font-size:12px}
  .grid-line{stroke:var(--grid);stroke-width:.8}
  .tip{position:fixed;pointer-events:none;background:var(--surface-1);
       border:1px solid var(--border);border-radius:8px;padding:6px 9px;font-size:12px;
       box-shadow:0 4px 14px rgba(0,0,0,.12);opacity:0;transition:opacity .08s;z-index:9}
  .tip b{font-variant-numeric:tabular-nums}
  footer{color:var(--muted);font-size:12px;padding:0 28px 28px;max-width:1240px;margin:0 auto}
  table{width:100%;border-collapse:collapse;font-size:12.5px}
  th,td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--border)}
  th{color:var(--text-secondary);font-weight:600;font-size:11.5px}
  td{font-variant-numeric:tabular-nums}
  .findings{margin:0;padding-left:18px;line-height:1.7}
  .findings li{margin-bottom:4px}
  .recs{list-style:none;margin:0;padding:0}
  .recs li{padding:10px 0;border-bottom:1px solid var(--border);display:flex;gap:10px}
  .recs li:last-child{border-bottom:none}
  .recs b{color:var(--blue);flex-shrink:0}
  .badge{display:inline-block;background:var(--critical);color:#fff;font-size:11px;
         font-weight:700;padding:2px 8px;border-radius:999px;margin-left:8px}
  @media (max-width:900px){.kpis{grid-template-columns:repeat(2,1fr)}.grid{grid-template-columns:1fr}}
</style>
</head>
<body>
<header>
  <h1>Customer Churn Analysis &amp; Retention Strategy</h1>
  <div class="sub">Telco-style dataset (synthetic, 7,043 customers) · generated from <code>reports/metrics.json</code></div>
</header>
<nav id="nav">
  <button data-page="p1" class="active">Executive Summary</button>
  <button data-page="p2">Customer Segmentation</button>
  <button data-page="p3">Churn Drivers</button>
  <button data-page="p4">Revenue at Risk</button>
  <button data-page="p5">Recommendations</button>
</nav>
<div class="wrap">

  <!-- PAGE 1: Executive Summary -->
  <div class="page active" id="p1">
    <div class="kpis" id="kpis"></div>
    <div class="grid">
      <div class="card"><h2>Retained vs Churned</h2><div class="note">share of total customer base</div><div id="c-overall"></div></div>
      <div class="card"><h2>Key Findings</h2><div class="note">the five drivers behind the churn rate</div>
        <ol class="findings" id="findings"></ol>
      </div>
    </div>
  </div>

  <!-- PAGE 2: Customer Segmentation -->
  <div class="page" id="p2">
    <div class="grid">
      <div class="card"><h2>Churn Rate by Tenure Cohort</h2><div class="note">new customers are highest risk</div><div id="c-tenure"></div></div>
      <div class="card"><h2>Churn Rate by Internet Service</h2><div class="note">Fiber optic churns more despite higher ARPU</div><div id="c-internet"></div></div>
      <div class="card full"><h2>Customer Lifetime Value Proxy by Churn Status</h2><div class="note">avg tenure &amp; charges, retained vs churned</div><div id="t-clv"></div></div>
      <div class="card full"><h2>Churn by Demographics</h2><div class="note">senior citizen × partner × dependents combinations, highest risk first</div><div id="t-demo"></div></div>
    </div>
  </div>

  <!-- PAGE 3: Churn Drivers -->
  <div class="page" id="p3">
    <div class="grid">
      <div class="card"><h2>Churn Rate by Contract Type</h2><div class="note">the single strongest driver</div><div id="c-contract"></div></div>
      <div class="card"><h2>Churn Rate by Payment Method</h2><div class="note">electronic check underperforms autopay</div><div id="c-payment"></div></div>
      <div class="card"><h2>Churn Rate by Monthly Charge Band</h2><div class="note">pricier plans churn more</div><div id="c-charges"></div></div>
      <div class="card"><h2>Churn Rate by Support Add-ons</h2><div class="note">no security / no tech support raises risk</div><div id="c-support"></div></div>
    </div>
  </div>

  <!-- PAGE 4: Revenue at Risk -->
  <div class="page" id="p4">
    <div class="kpis" id="kpis-risk"></div>
    <div class="grid">
      <div class="card full"><h2>Annualized Revenue Lost by Contract Type</h2><div class="note">month-to-month customers drive most of the loss</div><div id="c-revrisk"></div></div>
      <div class="card full"><h2>High-Risk Customers Still Active (Retention Target List)</h2>
        <div class="note" id="hr-note"></div>
        <div id="t-highrisk"></div></div>
    </div>
  </div>

  <!-- PAGE 5: Recommendations -->
  <div class="page" id="p5">
    <div class="card full">
      <h2>What Should the Company Do?</h2>
      <div class="note">each action ties directly to a finding on the previous pages</div>
      <ul class="recs" id="recs"></ul>
    </div>
  </div>

</div>
<footer>Built with the validated colorblind-safe data-viz palette · SQL · Python · Excel · Markdown. See <code>reports/business_recommendations.md</code>.</footer>
<div class="tip" id="tip"></div>

<script>
const M = __DATA__;
const tip = document.getElementById('tip');
const money = v => {const a=Math.abs(v);
  return (v<0?'-':'')+'$'+(a>=1e6?(a/1e6).toFixed(2)+'M':a>=1e3?(a/1e3).toFixed(0)+'K':a.toFixed(0));};
const pct = v => v.toFixed(1)+'%';
function showTip(e,html){tip.innerHTML=html;tip.style.opacity=1;
  tip.style.left=(e.clientX+14)+'px';tip.style.top=(e.clientY+14)+'px';}
function hideTip(){tip.style.opacity=0;}
const NS='http://www.w3.org/2000/svg';
function el(tag,attrs={},txt){const n=document.createElementNS(NS,tag);
  for(const k in attrs)n.setAttribute(k,attrs[k]);if(txt!=null)n.textContent=txt;return n;}

/* ---- tab navigation ---- */
document.getElementById('nav').addEventListener('click', e=>{
  const btn = e.target.closest('button'); if(!btn) return;
  document.querySelectorAll('#nav button').forEach(b=>b.classList.remove('active'));
  document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById(btn.dataset.page).classList.add('active');
});

/* ---- KPI tiles ---- */
(function(){
  const k=M.kpi, host=document.getElementById('kpis');
  const tiles=[
    ['Churn Rate', pct(k.churn_rate_pct), true],
    ['Total Customers', k.total_customers.toLocaleString(), false],
    ['Churned Customers', k.churned_customers.toLocaleString(), true],
    ['Monthly Revenue Lost', money(k.monthly_revenue_lost), true],
    ['Annualized Revenue Lost', money(k.annualized_revenue_lost), true],
    ['Avg Tenure (months)', k.avg_tenure_months.toFixed(1), false],
  ];
  tiles.forEach(([l,v,bad])=>{const d=document.createElement('div');d.className='kpi'+(bad?' bad':'');
    d.innerHTML='<div class="label">'+l+'</div><div class="value">'+v+'</div>';host.appendChild(d);});
})();

/* ---- Revenue-at-risk page KPIs ---- */
(function(){
  const k=M.kpi, hr=M.high_risk_segment, host=document.getElementById('kpis-risk');
  const tiles=[
    ['Monthly Revenue Lost', money(k.monthly_revenue_lost), true],
    ['Annualized Revenue Lost', money(k.annualized_revenue_lost), true],
    ['% of Revenue at Risk', pct(k.pct_revenue_at_risk), true],
    ['Highest-Risk Segment Size', hr.at_risk_customers.toLocaleString(), false],
    ['Highest-Risk Segment Churn', pct(hr.churn_rate_pct), true],
    ['Highest-Risk Annual Exposure', money(hr.annualized_revenue_exposed), true],
  ];
  tiles.forEach(([l,v,bad])=>{const d=document.createElement('div');d.className='kpi'+(bad?' bad':'');
    d.innerHTML='<div class="label">'+l+'</div><div class="value">'+v+'</div>';host.appendChild(d);});
  document.getElementById('hr-note').textContent =
    'Definition: '+hr.definition+'. '+hr.at_risk_customers.toLocaleString()+' customers, '+
    pct(hr.churn_rate_pct)+' churn rate, '+money(hr.monthly_revenue_exposed)+'/mo exposed.';
})();

/* ---- horizontal bar (churn-rate %, sorted, worst highlighted red) ---- */
function hbarPct(mount, rows, {value, label, tip:tipfn, highlightWorst=true}){
  rows=[...rows].sort((a,b)=>value(a)-value(b));
  const W=560, rh=32, pad=8, LW=170, RW=60;
  const H=rows.length*rh+pad*2;
  const max=Math.max(...rows.map(r=>value(r)))||1;
  const x0=LW, x1=W-RW, scale=v=>(v/max)*(x1-x0);
  const worstIdx = rows.length-1;
  const svg=el('svg',{viewBox:`0 0 ${W} ${H}`,role:'img'});
  rows.forEach((r,i)=>{
    const y=pad+i*rh, v=value(r), w=Math.max(2,scale(v));
    svg.appendChild(el('text',{x:x0-8,y:y+rh/2+4,'text-anchor':'end',class:'lbl'},label(r)));
    const color = (highlightWorst && i===worstIdx) ? 'var(--critical)' : 'var(--blue)';
    const rect=el('rect',{x:x0,y:y+6,width:w,height:rh-16,rx:4,fill:color,class:'bar'});
    rect.addEventListener('mousemove',e=>showTip(e,tipfn(r)));
    rect.addEventListener('mouseleave',hideTip);
    svg.appendChild(rect);
    svg.appendChild(el('text',{x:x0+w+6,y:y+rh/2+4,class:'val'},v.toFixed(1)+'%'));
  });
  mount.appendChild(svg);
}

/* ---- render helper for a plain data table ---- */
function table(mount, rows, cols){
  const t=document.createElement('table');
  const thead=document.createElement('thead'); const trh=document.createElement('tr');
  cols.forEach(c=>{const th=document.createElement('th');th.textContent=c.label;trh.appendChild(th);});
  thead.appendChild(trh); t.appendChild(thead);
  const tbody=document.createElement('tbody');
  rows.forEach(r=>{const tr=document.createElement('tr');
    cols.forEach(c=>{const td=document.createElement('td');td.textContent=c.fmt?c.fmt(r[c.key]):r[c.key];tr.appendChild(td);});
    tbody.appendChild(tr);});
  t.appendChild(tbody); mount.appendChild(t);
}

/* ---- render: Page 1 ---- */
(function(){
  const total=M.kpi.total_customers;
  const rows=[{label:'Retained',value:M.kpi.active_customers,color:'var(--blue)'},
              {label:'Churned',value:M.kpi.churned_customers,color:'var(--critical)'}];
  const W=560,H=140,pad=10,LW=100;
  const max=Math.max(...rows.map(r=>r.value));
  const svg=el('svg',{viewBox:`0 0 ${W} ${H}`});
  rows.forEach((r,i)=>{const y=pad+i*60,w=(r.value/max)*(W-LW-70);
    svg.appendChild(el('text',{x:LW-8,y:y+22,'text-anchor':'end',class:'lbl'},r.label));
    const rect=el('rect',{x:LW,y:y+6,width:Math.max(2,w),height:32,rx:5,fill:r.color,class:'bar'});
    rect.addEventListener('mousemove',e=>showTip(e,'<b>'+r.label+'</b><br>'+r.value.toLocaleString()+' ('+(100*r.value/total).toFixed(1)+'%)'));
    rect.addEventListener('mouseleave',hideTip);
    svg.appendChild(rect);
    svg.appendChild(el('text',{x:LW+w+8,y:y+27,class:'val'},r.value.toLocaleString()+' ('+(100*r.value/total).toFixed(0)+'%)'));
  });
  document.getElementById('c-overall').appendChild(svg);

  const findings = [
    M.by_contract[0].Contract+' customers churn at '+M.by_contract[0].churn_rate.toFixed(1)+'% — the highest of any contract type.',
    'New customers (tenure &lt; 12 months) are the highest-risk cohort — see Customer Segmentation.',
    M.by_payment_method[0].PaymentMethod+' payers churn at '+M.by_payment_method[0].churn_rate.toFixed(1)+'%, the worst of any payment method.',
    'Higher monthly-charge customers churn more than low-charge customers — price pressure is real.',
    'The highest-risk segment ('+M.high_risk_segment.at_risk_customers.toLocaleString()+' customers: month-to-month + new + electronic check) churns at '+M.high_risk_segment.churn_rate_pct.toFixed(1)+'%.',
  ];
  const fl=document.getElementById('findings');
  findings.forEach(f=>{const li=document.createElement('li');li.innerHTML=f;fl.appendChild(li);});
})();

/* ---- render: Page 2 ---- */
hbarPct(document.getElementById('c-tenure'), M.by_tenure_band, {
  value:r=>r.churn_rate, label:r=>r.tenure_band,
  tip:r=>'<b>'+r.tenure_band+'</b><br>Churn '+r.churn_rate.toFixed(1)+'%<br>'+r.churned_customers+' of '+r.total_customers+' customers'});

hbarPct(document.getElementById('c-internet'), M.by_internet_service, {
  value:r=>r.churn_rate, label:r=>r.InternetService,
  tip:r=>'<b>'+r.InternetService+'</b><br>Churn '+r.churn_rate.toFixed(1)+'%<br>Avg monthly charge '+money(r.avg_monthly_charges)});

table(document.getElementById('t-clv'), M.clv_by_churn, [
  {label:'Churn Status', key:'Churn'},
  {label:'Customers', key:'customers', fmt:v=>v.toLocaleString()},
  {label:'Avg Tenure (mo)', key:'avg_tenure', fmt:v=>v.toFixed(1)},
  {label:'Avg Monthly Charges', key:'avg_monthly_charges', fmt:money},
  {label:'Avg Total Charges', key:'avg_total_charges', fmt:money},
]);

table(document.getElementById('t-demo'), M.by_demographics.slice(0,8), [
  {label:'Age Group', key:'age_group'},
  {label:'Partner', key:'Partner'},
  {label:'Dependents', key:'Dependents'},
  {label:'Customers', key:'total_customers', fmt:v=>v.toLocaleString()},
  {label:'Churned', key:'churned_customers', fmt:v=>v.toLocaleString()},
  {label:'Churn Rate', key:'churn_rate', fmt:v=>v.toFixed(1)+'%'},
]);

/* ---- render: Page 3 ---- */
hbarPct(document.getElementById('c-contract'), M.by_contract, {
  value:r=>r.churn_rate, label:r=>r.Contract,
  tip:r=>'<b>'+r.Contract+'</b><br>Churn '+r.churn_rate.toFixed(1)+'%<br>'+r.churned_customers+' of '+r.total_customers+' customers'});

hbarPct(document.getElementById('c-payment'), M.by_payment_method, {
  value:r=>r.churn_rate, label:r=>r.PaymentMethod,
  tip:r=>'<b>'+r.PaymentMethod+'</b><br>Churn '+r.churn_rate.toFixed(1)+'%<br>'+r.churned_customers+' of '+r.total_customers+' customers'});

hbarPct(document.getElementById('c-charges'), M.by_charge_band, {
  value:r=>r.churn_rate, label:r=>r.charge_band,
  tip:r=>'<b>'+r.charge_band+'</b><br>Churn '+r.churn_rate.toFixed(1)+'%<br>'+r.churned_customers+' of '+r.total_customers+' customers'});

hbarPct(document.getElementById('c-support'), M.by_support, {
  value:r=>r.churn_rate, label:r=>r.support_combo,
  tip:r=>'<b>'+r.support_combo+'</b><br>Churn '+r.churn_rate.toFixed(1)+'%<br>'+r.churned_customers+' of '+r.total_customers+' customers'});

/* ---- render: Page 4 ---- */
(function(){
  const rows=[...M.revenue_at_risk_by_contract].sort((a,b)=>a.annualized_revenue_lost-b.annualized_revenue_lost);
  const W=640, rh=40, pad=10, LW=140, RW=90;
  const H=rows.length*rh+pad*2;
  const max=Math.max(...rows.map(r=>r.annualized_revenue_lost))||1;
  const x0=LW, x1=W-RW, scale=v=>(v/max)*(x1-x0);
  const svg=el('svg',{viewBox:`0 0 ${W} ${H}`});
  rows.forEach((r,i)=>{
    const y=pad+i*rh, w=Math.max(2,scale(r.annualized_revenue_lost));
    svg.appendChild(el('text',{x:x0-8,y:y+rh/2+4,'text-anchor':'end',class:'lbl'},r.Contract));
    const rect=el('rect',{x:x0,y:y+8,width:w,height:rh-20,rx:5,fill:'var(--critical)',class:'bar'});
    rect.addEventListener('mousemove',e=>showTip(e,'<b>'+r.Contract+'</b><br>Annual loss '+money(r.annualized_revenue_lost)+'<br>Monthly loss '+money(r.monthly_revenue_lost)));
    rect.addEventListener('mouseleave',hideTip);
    svg.appendChild(rect);
    svg.appendChild(el('text',{x:x0+w+8,y:y+rh/2+4,class:'val'},money(r.annualized_revenue_lost)));
  });
  document.getElementById('c-revrisk').appendChild(svg);
})();

table(document.getElementById('t-highrisk'), M.top_at_risk_customers, [
  {label:'Customer ID', key:'customerID'},
  {label:'Tenure (mo)', key:'tenure'},
  {label:'Monthly Charges', key:'MonthlyCharges', fmt:money},
  {label:'Total Charges', key:'TotalCharges', fmt:money},
  {label:'Payment Method', key:'PaymentMethod'},
  {label:'Internet', key:'InternetService'},
  {label:'Online Security', key:'OnlineSecurity'},
  {label:'Tech Support', key:'TechSupport'},
]);

/* ---- render: Page 5 ---- */
(function(){
  const recs=[
    ['1','Offer discounts to high-risk month-to-month customers.','Converts the '+M.by_contract[0].churn_rate.toFixed(0)+'%-churn segment toward the annual-contract cohort that churns at '+M.by_contract[M.by_contract.length-1].churn_rate.toFixed(0)+'%.'],
    ['2','Create a 3-month onboarding support program for new customers.','Targets the first-year churn spike identified in Customer Segmentation.'],
    ['3','Encourage customers to switch to annual contracts.','Contract type is the single strongest churn driver in this dataset.'],
    ['4','Introduce loyalty benefits after 6 and 12 months.','Bridges customers past the highest-risk tenure window before they churn.'],
    ['5','Review pricing for high monthly-charge customers, especially Fiber optic.','High charges correlate with churn; bundling security/support add-ons may offset price sensitivity.'],
    ['6','Push autopay adoption (bank transfer / credit card) over electronic check.','Electronic check payers churn at '+M.by_payment_method[0].churn_rate.toFixed(1)+'%, the worst of any payment method.'],
  ];
  const host=document.getElementById('recs');
  recs.forEach(([n,title,why])=>{
    const li=document.createElement('li');
    li.innerHTML='<b>'+n+'.</b><div><div style="font-weight:600">'+title+'</div><div style="color:var(--text-secondary);font-size:12.5px;margin-top:2px">'+why+'</div></div>';
    host.appendChild(li);
  });
})();
</script>
</body>
</html>
"""

html = HTML.replace("__DATA__", DATA_JSON)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    f.write(html)
print(f"Wrote dashboard -> {OUT}  ({len(html):,} bytes)")
