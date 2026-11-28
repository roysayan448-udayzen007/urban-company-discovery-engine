#!/usr/bin/env python
"""
Build a single self-contained chat app (chat.html) from the engine's outputs and records.
Everything is inlined: no network calls, no build step, works offline and opens with a double click.

The app is a CHAT, not an FAQ:
  * an empty chat with nothing but an input box — the questions are never listed on screen,
    the user has to ask, and routing happens silently behind the send button;
  * free-text routing (same keyword logic as engine/ask.py);
  * a real answer composed from the evidence pack, with quotes, source badges, a confidence
    line and a plain-language bias caveat;
  * a "show the evidence" drawer with the record table and the scoring formula;
  * an honest refusal for anything that is not one of the 8.
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "outputs")
DATA = os.path.join(ROOT, "data")

def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

recs = load(os.path.join(DATA, "records.json"))["records"]
drivers = load(os.path.join(OUT, "drivers.json"))
cats = load(os.path.join(OUT, "categories.json"))
opps = load(os.path.join(OUT, "opportunities.json"))
quant = load(os.path.join(OUT, "quantification.json"))

payload = {
    "records": recs,
    "drivers": drivers,
    "categories": cats,
    "opportunities": opps,
    "outside_app": quant["outside_app_channels"],
    "quantification": quant["quantification"],
}

html = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Urban Company · Discovery Engine</title>
<style>
  :root{
    --ink:#141110; --muted:#6b655d; --line:#e6e0d6; --paper:#f7f4ee; --card:#fff;
    --uc:#5c2d91; --uc2:#8b5cf6; --ret:#1f7a4d; --churn:#b3261e; --amber:#9a5b00;
    --bubble:#f1ecf7;
  }
  *{box-sizing:border-box}
  html,body{height:100%}
  body{margin:0;background:var(--paper);color:var(--ink);font-size:15px;line-height:1.55;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif;
    display:flex;flex-direction:column;-webkit-font-smoothing:antialiased}
  header{background:linear-gradient(135deg,#2a1240,#5c2d91 60%,#7c3aed);color:#fff;padding:14px 18px;
    display:flex;align-items:center;gap:12px;flex:0 0 auto}
  header .logo{width:34px;height:34px;border-radius:10px;background:rgba(255,255,255,.16);
    display:grid;place-items:center;font-weight:700;font-size:13px;letter-spacing:.5px}
  header h1{font-size:15px;margin:0;font-weight:600;letter-spacing:-.01em}
  header .sub{font-size:11.5px;opacity:.82}
  header .spacer{flex:1}
  header button{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.25);color:#fff;
    border-radius:9px;padding:6px 11px;font-size:12px;cursor:pointer}
  header button:hover{background:rgba(255,255,255,.24)}
  main{flex:1 1 auto;overflow-y:auto;padding:18px 14px 8px}
  .thread{max-width:820px;margin:0 auto;display:flex;flex-direction:column;gap:14px}
  .msg{display:flex;gap:9px;align-items:flex-start}
  .msg.me{flex-direction:row-reverse}
  .av{width:26px;height:26px;border-radius:8px;flex:0 0 auto;display:grid;place-items:center;font-size:11px;font-weight:700}
  .av.bot{background:var(--uc);color:#fff}
  .av.me{background:#e3ddd1;color:#5b544a}
  .bubble{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:13px 15px;
    max-width:100%;box-shadow:0 1px 2px rgba(20,17,16,.04)}
  .msg.me .bubble{background:var(--bubble);border-color:#e0d5f0}
  .qtag{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--uc2);font-weight:700;margin-bottom:4px}
  .ans p{margin:0 0 9px}
  .ans p:last-of-type{margin-bottom:0}
  .hl{background:#fdf3d8;border-radius:3px;padding:0 2px}
  .quotes{margin:11px 0 0;padding:0;list-style:none;border-top:1px solid var(--line);padding-top:9px}
  .quotes li{font-size:13px;margin:0 0 7px;padding-left:10px;border-left:2px solid #d8c9ef;color:#2b2723;font-style:italic}
  .quotes .src{display:block;font-style:normal;font-size:11px;color:var(--muted);margin-top:1px}
  .chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:11px}
  .chip{font-size:11px;border:1px solid var(--line);border-radius:999px;padding:2px 8px;color:var(--muted);background:#faf8f4}
  .chip.ret{color:var(--ret);border-color:#bfe3cf;background:#f1faf5}
  .chip.churn{color:var(--churn);border-color:#f3cdc9;background:#fdf3f2}
  .chip.amber{color:var(--amber);border-color:#f0dcb4;background:#fdf8ec}
  .meta{margin-top:11px;padding-top:9px;border-top:1px dashed var(--line);font-size:11.5px;color:var(--muted)}
  .meta b{color:#3a352f}
  .meta .bias{margin-top:5px}
  .toggle{margin-top:8px;font-size:12px;color:var(--uc);cursor:pointer;user-select:none;display:inline-block}
  .drawer{display:none;margin-top:9px}
  .drawer.open{display:block}
  table{width:100%;border-collapse:collapse;font-size:12px}
  th,td{text-align:left;padding:5px 6px;border-bottom:1px solid var(--line);vertical-align:top}
  th{font-size:10px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
  .formula{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:11px;background:#f4efe7;
    border:1px solid var(--line);border-radius:7px;padding:7px 9px;margin:7px 0 0;color:#3a352f;overflow-x:auto}
  .start{max-width:820px;margin:0 auto}
  .blank{padding:26px 0 0;text-align:center;opacity:.75}
  .blank h2{font-size:15px;font-weight:600;margin:0 0 3px;color:#3a352f}
  .blank p{margin:0;font-size:13px;color:var(--muted)}
  .start h2{font-size:17px;margin:0 0 3px;letter-spacing:-.01em}
  .start p{margin:0 0 14px;color:var(--muted);font-size:13.5px}
    padding:10px 12px;font-size:13px;cursor:pointer;color:var(--ink);line-height:1.4;display:flex;gap:8px}
  .suggest button:hover{border-color:var(--uc2);background:#fbf9fd}
  .suggest .n{color:var(--uc2);font-weight:700;font-size:11px;padding-top:2px}
  footer{flex:0 0 auto;border-top:1px solid var(--line);background:rgba(247,244,238,.96);padding:10px 14px 14px}
  .composer{max-width:820px;margin:0 auto;display:flex;gap:8px;align-items:flex-end}
  textarea{flex:1;resize:none;border:1px solid var(--line);border-radius:12px;padding:10px 12px;font:inherit;
    font-size:14px;max-height:120px;background:#fff;outline:none}
  textarea:focus{border-color:var(--uc2);box-shadow:0 0 0 3px rgba(139,92,246,.13)}
  .send{background:var(--uc);color:#fff;border:0;border-radius:12px;padding:10px 16px;font-size:14px;
    cursor:pointer;font-weight:600}
  .send:disabled{opacity:.45;cursor:default}
  .hint{max-width:820px;margin:6px auto 0;font-size:11px;color:var(--muted);text-align:center}
  .typing{display:inline-flex;gap:3px;align-items:center;color:var(--muted);font-size:13px}
  .typing i{width:5px;height:5px;border-radius:50%;background:var(--uc2);display:block;animation:b 1s infinite}
  .typing i:nth-child(2){animation-delay:.15s}.typing i:nth-child(3){animation-delay:.3s}
  @keyframes b{0%,80%,100%{opacity:.25;transform:translateY(0)}40%{opacity:1;transform:translateY(-2px)}}
</style>
</head>
<body>
<header>
  <div class="logo">UC</div>
  <h1>Discovery Engine</h1>
  <div class="spacer"></div>
  <button id="reset" title="Start a new conversation">New chat</button>
</header>

<main id="main">
  <div class="start" id="start">
    <div class="blank">
      <h2>Ask a question</h2>
      <p>Type it in your own words below.</p>
    </div>
  </div>
  <div class="thread" id="thread"></div>
</main>

<footer>
  <div class="composer">
    <textarea id="input" rows="1" placeholder="Ask a question…"></textarea>
    <button class="send" id="send">Ask</button>
  </div>
  <div class="hint">Enter to send · Shift+Enter for a new line · answers are directional, not base rates</div>
</footer>

<script>
const D = __DATA__;

/* ---------- vocabulary ---------- */
const QUESTIONS = [
 ["q1","What do customers expect once a booking is complete?"],
 ["q2","How do they decide that a home service is needed, and when?"],
 ["q3","Who or what do they turn to when they need the same kind of service again, or a different one?"],
 ["q4","How do customers describe why they did or did not book again, in their own words?"],
 ["q5","What do they do outside the app: local providers, neighbours, family, WhatsApp groups?"],
 ["q6","What separates customers who return from customers who do not, in their own accounts?"],
 ["q7","How do these patterns differ by service category, city, household type and how the customer first found Urban Company?"],
 ["q8","What unmet needs emerge consistently across conversations?"]
];
const KEYWORDS = {
 q1:["expect","expectation","after booking","once booking","post booking","promise","what happens after","quality bar","what do they want","satisfied","delivery"],
 q2:["decide","decision","trigger","when do","why do they book","how do they know","need a service","moment","occasion","timing","urgency"],
 q3:["turn to","who do they","alternative","competitor","next time","same service again","different service","substitute","switch","another provider","who else"],
 q4:["in their own words","why did they","why they","reason","describe","verbatim","quotes","book again","not book again","motivation","driver"],
 q5:["outside the app","offline","local provider","local guy","neighbour","neighbor","family","whatsapp","caretaker","maid","referral","word of mouth","without the app"],
 q6:["return","returning","loyal","retain","retention","churn","not come back","come back","repeat","loyalty","separates","difference between"],
 q7:["differ","difference","by category","by city","household","segment","tier","first found","acquisition","channel","cohort","compare cities","which city"],
 q8:["unmet","gap","opportunity","missing","wish","consistently","across conversations","not offered","should offer"]
};
const LABEL = {
 trust_in_professional:"Trust in the professional",
 provider_continuity:"Getting the same professional again",
 outcome_vs_promise:"Outcome matches the app's promise",
 recovery_after_failure:"How a failure is recovered",
 habit_trigger:"A rhythm or trigger to re-book",
 price_vs_local:"Price vs the local alternative",
 evidence_of_quality:"Proof the quality is real",
 scheduling_reliability:"The slot actually holds",
 extra_charge_fear:"No surprise charge at the door",
 who_comes_to_my_home:"Who is coming into my home",
 what_do_i_do_next:"What to do when the job is stuck"
};
const SRC = {reddit:"Reddit", trustpilot:"Trustpilot", app_store:"App Store", play_store:"Play Store",
             complaint_site:"Complaint site", shareholder_letter:"UC filing"};

/* ---------- helpers ---------- */
const $ = s => document.querySelector(s);
const esc = s => String(s==null?"":s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const norm = s => (s||"").toLowerCase().replace(/[^a-z0-9\s']/g," ").replace(/\s+/g," ").trim();
const drv = name => D.drivers.find(d=>d.driver===name);
const opp = name => D.opportunities.find(o=>o.opportunity===name);
const rec = id => D.records.find(r=>r.id===id);
const cust = D.records.filter(r=>r.role==="customer");

function route(text){
  const n = norm(text); const sc = {}; QUESTIONS.forEach(([q])=>sc[q]=0);
  for (const q in KEYWORDS) for (const k of KEYWORDS[q]) if (n.includes(k)) sc[q] += 1 + 0.25*k.split(" ").length;
  QUESTIONS.forEach(([q,phrase])=>{
    const p = new Set(norm(phrase).split(" ")); const w = n.split(" ").filter(x=>p.has(x));
    if (w.length / p.size > 0.6) sc[q] += 3;
  });
  const best = Object.keys(sc).sort((a,b)=>sc[b]-sc[a])[0];
  return sc[best] > 0 ? best : null;
}

/* ---------- answer composition ---------- */
function q1(){
  const q = ["outcome_vs_promise","scheduling_reliability","extra_charge_fear","recovery_after_failure","evidence_of_quality"].map(drv).filter(Boolean);
  return {
    body:`Once a booking is complete, customers hold Urban Company to three expectations, and the corpus is unusually consistent about them. <span class="hl">The job must match the picture the app sold</span> — a deep clean where the advertised machinery never appears, or a scheduled visit that simply does not happen twice running. <span class="hl">The price at the door must equal the price on the screen</span>: a gas reading that "dropped from 89% to 10%" in ten days and became a ₹5,728 second booking, or "repair charges" appearing for a job with "no repair as such", read as a trap rather than a diagnosis. <span class="hl">A named human, and a way back if it goes wrong</span> — "I asked for the same professional for the second service, which was confirmed by the company. However, at the last minute, a new professional was allocated", and "no service person came still now after complaint raised". The same proof-of-quality instinct works in reverse when it is delivered: "they conducted a thorough quality inspection via video, which demonstrated their attention to detail". Honest limit: ${pctChurn()} of these ${cust.length} customer records come from complaint venues, so trust the shape of these three expectations, not their frequency.`,
    quotes:["C05","C11","A07","Q01","C10","A11"],
    drivers:q
  };
}
function q2(){
  return {
    body:`They decide on two clocks, not one, and this is the most actionable pattern in the corpus. <span class="hl">Event triggers</span> are lumpy and high-value: moving house ("both times I've moved houses in the past few years, I booked this service"), something breaking ("booked this AC repair 4 days in advance"), or a household change ("Has anyone hired the househelp from UrbanCompany/Pronto/Snabbit?"). <span class="hl">Calendar triggers</span> are rhythmic and repeatable: "I even get my hair cut from urban clap every 3 months along with a hair spa", "I also use it bi-annually for a general deep clean", "planning to book again next week". Because the trigger is urgency in repair jobs, a missed slot there is close to unrecoverable, while a missed rhythm simply moves the household to the neighbourhood technician. The company's own data points the same way — InstaHelp households "open the app far more often than a core services customer", and roughly 45% of new users in those micro-markets arrive through it. What follows is a two-calendar CRM: one keyed to life events, one keyed to each household's own observed rhythm.`,
    quotes:["R03","C01","C18","R06","R04"],
    drivers:["habit_trigger","scheduling_reliability"].map(drv).filter(Boolean)
  };
}
function q3(){
  const ch = D.outside_app.slice(0,5).map(c=>`<b>${esc(c.channel)}</b> (${c.n})`).join(", ");
  return {
    body:`They turn to four substitution sets, and only one of them is a rival app. <span class="hl">The same professional, off-platform</span> is the biggest one — "when I found the right guy, that was it" — because the relationship is portable and leaves with the partner when the platform overrides it. <span class="hl">The building ecosystem</span> is next: "talk to your flat care taker… they can help you with some local helpers… I do that sometimes", said by a heavy app user. <span class="hl">Local servicemen and the employer's technician</span> take repair work on price and predictability: "now only depend on our office technician even if its delayed a bit". <span class="hl">Other platforms</span> — Pronto and Snabbit — appear only for household help, where availability decides. Across the whole sample the channels named are ${ch}. The practical consequence is that the real competitive risk is not a platform but the portability of one good professional, so any matching logic that overrides a confirmed same-professional request is a churn feature.`,
    quotes:["R07","R09","S01","C18","Q01"],
    drivers:["provider_continuity","who_comes_to_my_home"].map(drv).filter(Boolean)
  };
}
function q4(){
  const top = D.opportunities.slice(0,5).map(o=>`<b>${esc(LABEL[o.opportunity]||o.opportunity)}</b> (${o.records} records)`).join(" · ");
  return {
    body:`They describe it as a story about <i>consistency</i>, not about price or features, and the split between return and churn language is stark. Returners talk about a person and a rhythm: "I am a regular user of UC hair cut and massage", "I have NEVER been disappointed by UC over all these years", and crucially they forgive: "except for one bathroom cleaning guy… everyone else was great". Non-returners talk about a broken promise and a silence: "Never again", "no one came and no phone for cancellation", "polite apologies but no real solutions", "they keep promising to 'escalate the issue'". The five drivers carrying the most weighted evidence are ${top}. One asymmetry matters most: recovery records are overwhelmingly churn stories (${drv("recovery_after_failure").n_churn} against ${drv("recovery_after_failure").n_return}), so what customers describe is less the original failure than what the company did next. Caveat: these are words chosen by people who bothered to write, so the ranking is directional.`,
    quotes:["R02","A09","R08","C08","T02","C15"],
    drivers:D.drivers.slice(0,5)
  };
}
function q5(){
  const rows = D.outside_app.map(c=>`<b>${esc(c.channel)}</b> — ${c.n}`).join(" · ");
  return {
    body:`Outside the app they use a local provider, their building or society ecosystem, the technician their employer provides, a rival platform, or they simply buy a new product instead of repairing — and the striking finding is <span class="hl">coexistence rather than substitution</span>. The same person who says "I have booked endless services via UC" also says "talk to your flat care taker… I do that sometimes", and the person who churned from AC repair moved to "our office technician even if its delayed a bit" rather than to another app. Named channels across the sample: ${rows}. Two things they explicitly do <i>not</i> do are trust the review system ("It's mostly fake ratings") and pay a visible platform commission ("urban clap takes like 66% cut from the amount you pay"), which is used as a reason to prefer the local provider. So channel choice should be modelled per job, not per customer: a loyal household can be a loyal app user and a loyal local-helper user in the same month.`,
    quotes:["R09","R08","S01","C07","S05","C17"],
    drivers:["price_vs_local","who_comes_to_my_home"].map(drv).filter(Boolean)
  };
}
function q6(){
  const gt = D.quantification.ground_truth;
  return {
    body:`In their own accounts, returners have <span class="hl">one professional and one rhythm</span>; non-returners have <span class="hl">a broken promise and a silence</span>. Returners: "when I found the right guy, that was it", "I even get my hair cut from urban clap every 3 months", and they forgive a single bad job — "Apart from that one experience, I've been quite happy". Non-returners: they lose a professional the platform had already given them ("I asked for the same professional… at the last minute, a new professional was allocated", "I booked one lady that was ok previously so they changed it again without letting me know"), their complaint goes quiet ("no service person came still now after complaint raised", "For 5 days, no senior has called"), or they stop believing the ratings ("I booked a professional (with 4.95 rating)" — and it was the worst outcome). The company's own cohort data agrees with the return side: the Sep'25 cohort reached ${gt[0].value}% of its first-year value in year two, against ${gt[1].value}% for the Sep'23 cohort. The honest gap is the silent non-returner, who wrote nothing at all.`,
    quotes:["R07","R06","A10","Q01","C14","Q02","S04"],
    drivers:["provider_continuity","recovery_after_failure","habit_trigger"].map(drv).filter(Boolean)
  };
}
function q7(){
  const rows = D.categories.filter(c=>c.records>=3)
    .map(c=>`<b>${esc(c.category.replace(/_/g," "))}</b> ${Math.round((c.return_share||0)*100)}% return-weighted (${c.records})`).join(" · ");
  return {
    body:`Category is the only cut this sample can honestly support, and it splits cleanly. ${rows}. Salon and deep cleaning are return-heavy because they are rhythmic and low-risk; appliance repair, water purifier and painting are churn-only in this corpus because a diagnosis is distrusted and a failed revisit ends the relationship. City shows only a weak signal — return stories concentrate in Bangalore's salon and cleaning habit, churn in repair and in Tier-2 where the app's promise and the delivered job diverge most, and one reviewer contrasts two cities in a single post ("In Gurgaon sector 91… in Bangalore for 4 years not even once"). Household type and acquisition channel cannot be answered from public posts: only two weak signals exist (premium-fixture households punish quality failures hardest, and InstaHelp-acquired households are expected to behave differently at ~45% of new users). The company's Tier-2 note points the same way as the repair churn — "expanding assortment beyond base service SKUs… will be an area of focus".`,
    quotes:["R03","C01","A06","C09","C05"],
    drivers:[]
  };
}
function q8(){
  const needs = D.drivers.filter(d=>d.n_categories>=2 && d.n_cities>=2).slice(0,6);
  const list = needs.map(d=>`<b>${esc(LABEL[d.driver]||d.driver)}</b> — ${d.n_categories} categories, ${d.n_cities} cities`).join(" · ");
  const top = D.opportunities.slice(0,3).map(o=>`<b>${esc(LABEL[o.opportunity]||o.opportunity)}</b> (${o.score_lower.toFixed(2)}–${o.score_upper.toFixed(2)} against ${esc(o.metric)})`).join(" · ");
  return {
    body:`Four needs recur across both categories and cities, which is the filter used here rather than volume. <span class="hl">A reliable way to get the same person again</span> — stated outright as a product request: "it would be great if customers could book their preferred professional for an entire month at a fixed rate… a monthly booking option". <span class="hl">Recovery with one accountable owner</span> — "I might have been assigned 50 customer service people… and I have repeated my issue 50 times", plus an AI-only support layer that blocks the fix at the moment of failure. <span class="hl">A price that cannot move at the door</span> — the most repeated anger in the corpus and the one with no counter-measure in the company's filings. <span class="hl">Proof, not ratings</span> — video inspection builds trust while a 4.95-rated professional delivers the worst outcome. The consistently recurring drivers are ${list}. Scored against the stated metrics, the three strongest are ${top}.`,
    quotes:["A02","Q02","A04","C11","A11","S04"],
    drivers:needs
  };
}
const COMPOSE = {q1,q2,q3,q4,q5,q6,q7,q8};
function pctChurn(){ return Math.round(D.quantification.share_of_customer_records_that_are_churn*100)+"%"; }

/* ---------- rendering ---------- */
function quoteHTML(id){
  const r = rec(id); if(!r) return "";
  const bits = [r.city, r.category.replace(/_/g," "), SRC[r.source]||r.source].filter(Boolean).join(" · ");
  return `<li>“${esc(r.quote)}”<span class="src">${esc(bits)} · ${r.id}</span></li>`;
}
function driverChips(list){
  if(!list || !list.length) return "";
  return `<div class="chips">` + list.map(d=>{
    const o = opp(d.driver);
    const cls = d.return_share>0.6?"ret":(d.return_share<0.25?"churn":"amber");
    return `<span class="chip ${cls}">${esc(LABEL[d.driver]||d.driver)} · ${d.n_return}R/${d.n_churn}C${o?" · "+o.score_lower.toFixed(2)+"–"+o.score_upper.toFixed(2):""}</span>`;
  }).join("") + `</div>`;
}
function evidenceTable(ids){
  const rows = ids.map(id=>rec(id)).filter(Boolean).map(r=>`<tr><td><b>${r.id}</b></td><td>${esc(SRC[r.source]||r.source)}</td>
     <td>${esc(r.city||"—")}</td><td>${esc(r.category.replace(/_/g," "))}</td>
     <td>${r.polarity==="R"?'<span class="chip ret">return</span>':'<span class="chip churn">churn</span>'}</td>
     <td>${esc(r.stage.replace(/_/g," "))}</td></tr>`).join("");
  return `<table><thead><tr><th>Id</th><th>Source</th><th>City</th><th>Category</th><th>Polarity</th><th>Stage</th></tr></thead><tbody>${rows}</tbody></table>`;
}

function answerHTML(qid){
  const a = COMPOSE[qid]();
  const [, phrase] = QUESTIONS.find(x=>x[0]===qid);
  const ids = a.quotes.filter(id=>rec(id));
  const srcs = [...new Set(ids.map(id=>SRC[rec(id).source]||rec(id).source))].join(", ");
  return `<div class="qtag">Question ${qid.slice(1)} of 8</div>
    <div class="ans">
      <p>${a.body}</p>
      <ul class="quotes">${ids.map(quoteHTML).join("")}</ul>
      ${driverChips(a.drivers)}
      <div class="meta">
        <b>Evidence:</b> ${ids.length} quoted records from ${esc(srcs)}. <b>Confidence:</b> ${ids.length>=6?"directional, multi-source":(ids.length>=4?"directional, thin":"indicative only")}.
        <div class="bias">${pctChurn()} of the ${cust.length} customer records in this corpus come from complaint venues, and the silent non-returner leaves no trace — so read every share here as a shape, not a rate.</div>
        <span class="toggle" data-t="ev-${qid}">Show the evidence</span>
        <div class="drawer" id="ev-${qid}">
          ${evidenceTable(ids)}
          <div class="formula">weight = stage × venue × decisive · need = 1 − e^(−records) · score = link × need × spread × (1 − share/2)<br>upper bound uses share − 0.15, i.e. it assumes the silent majority leans negative</div>
        </div>
      </div>
    </div>`;
}

/* ---------- conversation, not a form ----------
   Greetings, thanks, small talk and off-topic asks each get a varied, human reply.
   pick() rotates through the variants so the same input never answers identically twice. */
const seen = {};
function pick(list, key){
  const i = seen[key] = ((seen[key] ?? -1) + 1);
  if(i === 0 && list.length > 1 && Math.random() < 0.5){ seen[key] = 1; return list[1]; }
  return list[i % list.length];
}
function mood(){
  const h = new Date().getHours();
  if(h < 5) return "night"; if(h < 12) return "morning"; if(h < 17) return "afternoon";
  if(h < 21) return "evening"; return "night";
}
const GREET = {
  morning: ["Good morning. What would you like to know about Urban Company customers today?",
            "Morning. Ask me anything about how customers behave around a booking.",
            "Good morning — I'm listening. What's the question?"],
  afternoon: ["Good afternoon. What are you trying to understand about customers today?",
              "Afternoon. Put a question to me and I'll go through the evidence.",
              "Hello. What would you like to dig into?"],
  evening: ["Good evening. What can I look into for you?",
            "Evening. What's the question on your mind?",
            "Good evening — ask away."],
  night: ["Still up? Ask me anything about customer behaviour.",
          "Hello. What are you curious about at this hour?",
          "Hi there. What's the question?"]
};
const GREET_SIMPLE = ["Hi! What would you like to ask?",
  "Hello — what's on your mind?", "Hey. Ask me a question whenever you're ready.",
  "Hi there. What would you like to know?"];
const THANKS = ["Any time. Anything else you'd like to ask?",
  "Happy to help. What else would you like to look at?",
  "Glad that was useful. Ask another whenever you like."];
const BYE = ["Goodbye. I'll be here when you have another question.",
  "Bye for now. Come back whenever you want to dig into something.",
  "See you. Ask away any time."];
const WHO = ["I'm a customer discovery engine for Urban Company. You ask a question about how customers behave around home services and I answer it from public evidence — reviews, app store voices, complaint forums and the company's own filings.",
  "I'm the discovery engine: ask me what customers expect, why they come back or don't, and I'll go through the evidence and answer."];
const HOW = ["Just type a question in your own words — for example about what happens after a booking, why someone stopped using the service, or who they turn to instead. I'll route it, gather the evidence and answer with the quotes.",
  "Ask in plain language. I'll work out what you're after, check the evidence and reply with the reasoning and the customer quotes behind it."];
const DATA = ["Everything I say is built from public conversations — Reddit, App Store and Play Store reviews, Trustpilot, complaint forums — plus Urban Company's own shareholder letters. No logged-in pages or app data, and every answer carries the quotes and a caveat about who tends to write reviews.",
  "Public sources only: reviews, forums, city subreddits and the company's filings. That means complaints are over-represented, so I show every share as a range rather than a rate."];
const THANKS_SIMPLE = ["You're welcome.", "Anytime.", "No problem at all."];
const UNKNOWN = ["I'm not sure I follow — could you put it another way?",
  "I didn't quite catch that. Try asking it as a question about customers.",
  "Hmm, I'm not with you on that one. Rephrase it and I'll take another look.",
  "That's a little outside what I can work with. Ask it as a question about customer behaviour and I'll answer."];
const OFF_TOPIC = ["That's not something I can help with — my work is customer discovery for Urban Company, so I'm only useful on questions about how customers behave around home services.",
  "I'll have to pass on that one. Ask me something about customers — expectations, repeat bookings, who they turn to instead — and I'll go through the evidence.",
  "Not my area, I'm afraid. Customer behaviour around home services is what I know; anything else I'd only be guessing at."];

function classify(text){
  const n = norm(text);
  if(!n) return "empty";
  if(/^(hi+|hey+|hello+|hii+|hlo|yo|namaste|namaskar|good\s?(morning|afternoon|evening|night|day)|gm|gud\s?morning|morning|evening)\b/.test(n) && n.split(" ").length <= 4) return "greet";
  if(/^(thanks|thank you|thx|ty|ok|okay|cool|great|nice|perfect|awesome|got it|understood|makes sense)\b/.test(n) && n.split(" ").length <= 4) return "thanks";
  if(/^(bye|goodbye|see you|that'?s all)\b/.test(n)) return "bye";
  if(/who are you|what are you|your name|what do you do|what is this/.test(n)) return "who";
  if(/how (do|should|can) i (ask|use|search)|how does this work|how to ask|help me ask/.test(n)) return "how";
  if(/where.*(data|source|evidence)|what.*(data|source)|is this real|how do you know|reliable/.test(n)) return "data";
  return null;
}

function conversational(kind){
  if(kind === "greet") return Math.random() < 0.6 ? pick(GREET[mood()], "g-"+mood()) : pick(GREET_SIMPLE, "g-simple");
  if(kind === "thanks") return pick(Math.random() < 0.5 ? THANKS : THANKS_SIMPLE, "thanks");
  if(kind === "bye") return pick(BYE, "bye");
  if(kind === "who") return pick(WHO, "who");
  if(kind === "how") return pick(HOW, "how");
  if(kind === "data") return pick(DATA, "data");
  if(kind === "empty") return "Go ahead — type your question.";
  return null;
}

function refusalHTML(kind){
  const said = kind && kind !== "offtopic" ? conversational(kind) : null;
  if(said) return `<div class="ans"><p>${esc(said)}</p></div>`;
  const lead = pick(OFF_TOPIC, "off");
  const tail = Math.random() < 0.5 ? " If it's about how customers behave around a booking, I'll do my best." : "";
  return `<div class="ans"><p>${esc(lead + tail)}</p></div>`;
}

function unknownHTML(){
  return `<div class="ans"><p>${esc(pick(UNKNOWN, "unk"))}</p></div>`;
}

/* ---------- chat plumbing ---------- */
const thread = $("#thread"), start = $("#start"), input = $("#input"), send = $("#send");
let started = false;

function pushMe(text){
  const d = document.createElement("div");
  d.className = "msg me";
  d.innerHTML = `<div class="av me">You</div><div class="bubble">${esc(text)}</div>`;
  thread.appendChild(d);
}
function pushBot(html){
  const d = document.createElement("div");
  d.className = "msg";
  d.innerHTML = `<div class="av bot">UC</div><div class="bubble">${html}</div>`;
  thread.appendChild(d);
  d.querySelectorAll(".toggle").forEach(t=>t.onclick=()=>{
    const dr = document.getElementById(t.dataset.t);
    dr.classList.toggle("open");
    t.textContent = dr.classList.contains("open") ? "Hide the evidence" : "Show the evidence";
  });
}
function typing(){
  const d = document.createElement("div");
  d.className = "msg"; d.id = "typing";
  d.innerHTML = `<div class="av bot">UC</div><div class="bubble"><span class="typing">searching the evidence<i></i><i></i><i></i></span></div>`;
  thread.appendChild(d);
}
function scroll(){ const m = $("#main"); m.scrollTop = m.scrollHeight; }

function ask(qid, typed){
  if(!started){ started = true; start.style.display = "none"; }
  if(typed) pushMe(typed); else pushMe(QUESTIONS.find(x=>x[0]===qid)[1]);
  typing(); scroll();
  const wait = 420 + Math.random()*520;
  setTimeout(()=>{
    const t = document.getElementById("typing"); if(t) t.remove();
    pushBot(answerHTML(qid)); scroll();
  }, wait);
}

function submit(){
  const text = input.value.trim(); if(!text) return;
  input.value = ""; input.style.height = "auto";
  const kind = classify(text);
  const qid = kind ? null : route(text);
  if(!started){ started = true; start.style.display = "none"; }
  pushMe(text); typing(); scroll();
  const greet = kind === "greet" || kind === "thanks" || kind === "bye";
  setTimeout(()=>{
    const t = document.getElementById("typing"); if(t) t.remove();
    if(qid) pushBot(answerHTML(qid));
    else if(greet) pushBot(conversational(kind));
    else if(kind) pushBot(refusalHTML(kind));
    else pushBot(unknownHTML());
    scroll();
  }, greet ? 260 + Math.random()*320 : 520);
}

send.onclick = submit;
input.addEventListener("keydown", e=>{
  if(e.key === "Enter" && !e.shiftKey){ e.preventDefault(); submit(); }
});
input.addEventListener("input", ()=>{ input.style.height="auto"; input.style.height = Math.min(input.scrollHeight,120)+"px"; });
$("#reset").onclick = ()=>{ thread.innerHTML=""; start.style.display="block"; started=false; input.focus(); };
input.focus();
</script>
</body>
</html>
"""

html = html.replace("__DATA__", json.dumps(payload, ensure_ascii=False))
out_path = os.path.join(ROOT, "chat.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)
print("wrote", out_path, len(html), "bytes")
