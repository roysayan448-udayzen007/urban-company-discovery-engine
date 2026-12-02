#!/usr/bin/env python
"""
Build public.html — the same discovery engine, restructured for a stranger with a link.

Differences from chat.html (which is the internal build):
  1. An evidence base for the whole corpus: source mix, venues, declared gaps, the coding
     schema, the scoring formula — the things a mentor needs to trust an answer.
  2. The 8 questions are visible as chips. The public version has to be usable by someone
     who has never read the brief, so it may not hide what it can answer.
  3. The mandatory answer format from the project brief: Direct answer · Key findings ·
     Evidence · What it means · Limitations · Recommendation.
  4. The evidence types are labelled on every answer (direct evidence vs observed pattern vs
     interpretation vs hypothesis), and retention language is guarded: the app says plainly
     that it cannot establish anyone's actual 90-day repeat-booking status.
  5. A competitor view and a "should I book this?" customer view, both from the same corpus.
  6. Single self-contained file, no network, no keys — paste it on any static host.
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

# ---------------------------------------------------------------- pull the 8 answer bodies
src = open(os.path.join(ROOT, "chat.html"), encoding="utf-8").read()
answers = {}
for n in range(1, 9):
    m = re.search(r"function q%d\(\)\{(.*?)\n\}\n" % n, src, re.S)
    body = m.group(1)
    b = re.search(r"body:`(.*?)`,\s*\n\s*(?:conf|confidence)", body, re.S)
    if not b:
        b = re.search(r"body:`(.*)`", body, re.S)
    answers[n] = b.group(1).strip()

print("extracted answers:", {k: len(v) for k, v in answers.items()})

cust = [r for r in recs if r["role"] == "customer"]
from collections import Counter
src_mix = Counter(r["source"] for r in cust)
churn = sum(1 for r in cust if r["polarity"] == "C")
ret = len(cust) - churn
gt = quant["quantification"]["ground_truth"]

LABEL = {
 "trust_in_professional": "Trust in the professional",
 "recovery_after_failure": "Recovery after a failure",
 "outcome_vs_promise": "Outcome versus promise",
 "provider_continuity": "Same professional again",
 "habit_trigger": "A habit trigger",
 "scheduling_reliability": "Scheduling reliability",
 "evidence_of_quality": "Proof of quality",
 "extra_charge_fear": "Price moving at the door",
 "price_vs_local": "Price versus the local provider",
 "what_do_i_do_next": "What do I do next",
 "who_comes_to_my_home": "Who comes into my home",
}
data = {
 "n_records": len(recs), "n_cust": len(cust), "churn": churn, "ret": ret,
 "src_mix": dict(src_mix.most_common()),
 "drivers": [{"d": d["driver"], "label": LABEL.get(d["driver"], d["driver"]),
              "r": d["n_return"], "c": d["n_churn"], "share": round(d["return_share"], 3),
              "w": d["evidence_weight"], "cities": d["n_cities"], "cats": d["n_categories"]}
             for d in drivers],
 "opps": [{"o": o["opportunity"], "label": LABEL.get(o["opportunity"], o["opportunity"]),
           "metric": o["metric"], "n": o["records"],
           "lo": round(o["score_lower"], 2), "hi": round(o["score_upper"], 2)} for o in opps],
 "cats": [{"c": c["category"].replace("_", " "), "n": c["records"],
           "share": round(c["return_share"] or 0, 3), "risk": c["risk"]} for c in cats],
 "gt": gt,
 "quotes": [{"id": r["id"], "src": r["source"], "city": r.get("city") or "", "q": r["quote"]}
            for r in cust if r.get("decisive", 0) >= 0.85][:14],
 "labels": LABEL,
 "answers": answers,
}
DATA_JS = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")

QS = [
 (1, "What do customers expect once a booking is complete?"),
 (2, "How do they decide a home service is needed, and when?"),
 (3, "Who do they turn to for the same or a different service next time?"),
 (4, "Why did they book again, or not, in their own words?"),
 (5, "What do they do outside the app?"),
 (6, "What separates returners from non-returners?"),
 (7, "How does this differ by category, city and household?"),
 (8, "What unmet needs recur consistently?"),
]

html = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Urban Company · Discovery Engine</title>
<style>
:root{--ink:#141110;--muted:#6b655d;--line:#e6e0d6;--paper:#faf8f4;--card:#fff;
--uc:#5c2d91;--uc2:#8b5cf6;--ret:#1f7a4d;--churn:#b3261e;--amber:#8a5200;--sky:#0d5c7a}
*{box-sizing:border-box}
html,body{margin:0;height:100%}
body{background:var(--paper);color:var(--ink);font:15px/1.62 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif;
display:flex;flex-direction:column}
header{background:linear-gradient(135deg,#2a1240,#5c2d91 58%,#7c3aed);color:#fff;padding:13px 0;flex:none}
.hw{max-width:900px;margin:0 auto;padding:0 16px;display:flex;align-items:center;gap:11px}
.logo{width:32px;height:32px;border-radius:9px;background:#fff;color:var(--uc);font-weight:800;font-size:13px;
display:flex;align-items:center;justify-content:center;letter-spacing:-.03em;flex:none}
.ht{font-weight:640;font-size:16.5px;letter-spacing:-.01em}
.hs{font-size:11.5px;opacity:.85;margin-top:-2px}
.hbtns{margin-left:auto;display:flex;gap:7px}
.hb{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.28);color:#fff;border-radius:8px;
padding:6px 11px;font-size:12.5px;cursor:pointer;font-family:inherit}
.hb:hover{background:rgba(255,255,255,.24)}
main{flex:1;overflow-y:auto;scroll-behavior:smooth}
.mw{max-width:900px;margin:0 auto;padding:20px 16px 130px}
.chips{display:flex;flex-wrap:wrap;gap:7px;margin:0 0 18px}
.chip{background:var(--card);border:1px solid var(--line);border-radius:999px;padding:6px 12px;font-size:12.5px;
cursor:pointer;color:#3a352f;font-family:inherit;text-align:left;line-height:1.35}
.chip:hover{border-color:var(--uc2);color:var(--uc);background:#faf7ff}
.chip b{color:var(--uc);margin-right:5px}
.msg{margin:0 0 16px;display:flex;flex-direction:column}
.msg.me{align-items:flex-end}
.bub{max-width:88%;padding:10px 14px;border-radius:14px;background:#fff;border:1px solid var(--line)}
.me .bub{background:var(--uc);color:#fff;border-color:var(--uc)}
.bub p{margin:0 0 8px}.bub p:last-child{margin:0}
.card{max-width:100%;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:15px 16px}
.card h3{margin:0 0 3px;font-size:15.5px;letter-spacing:-.01em}
.kicker{font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--uc2);font-weight:700;margin-bottom:5px}
.sect{margin:14px 0 0}
.sect .lbl{font-size:10.5px;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);font-weight:700;margin-bottom:4px}
.hl{background:#f3ecff;color:#3b1a63;border-radius:4px;padding:0 3px;font-weight:600}
blockquote{margin:7px 0;padding-left:11px;border-left:3px solid #d8c9ef;font-style:italic;font-size:13.5px;color:#2b2723}
blockquote .src{display:block;font-style:normal;font-size:11px;color:var(--muted);margin-top:2px}
.tag{display:inline-block;font-size:10.5px;padding:1px 7px;border-radius:999px;border:1px solid var(--line);
color:var(--muted);background:#faf8f4;margin:0 4px 4px 0}
.tag.ret{color:var(--ret);border-color:#bfe3cf;background:#f1faf5}
.tag.churn{color:var(--churn);border-color:#f3cdc9;background:#fdf3f2}
.tag.amber{color:var(--amber);border-color:#f0dcb4;background:#fdf8ec}
.tag.sky{color:var(--sky);border-color:#bfe0ec;background:#f1f9fc}
table{width:100%;border-collapse:collapse;font-size:12.5px;margin:8px 0 0}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:10px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:700}
.formula{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:11.5px;background:#f4efe7;border:1px solid var(--line);
border-radius:8px;padding:9px 11px;color:#3a352f;overflow-x:auto;white-space:pre;margin:8px 0 0}
.composer{position:fixed;left:0;right:0;bottom:0;background:linear-gradient(180deg,rgba(250,248,244,0),var(--paper) 26%);
padding:16px 0 12px;flex:none}
.cw{max-width:900px;margin:0 auto;padding:0 16px;display:flex;gap:8px;align-items:flex-end}
#input{flex:1;min-height:46px;max-height:130px;resize:none;border:1px solid #d9d2c6;border-radius:12px;padding:12px 13px;
font:inherit;background:#fff;outline:none}
#input:focus{border-color:var(--uc2);box-shadow:0 0 0 3px rgba(139,92,246,.13)}
#send{background:var(--uc);color:#fff;border:0;border-radius:12px;padding:0 18px;height:46px;font:inherit;font-weight:620;
cursor:pointer}
#send:disabled{opacity:.5}
.foot{max-width:900px;margin:6px auto 0;padding:0 16px;font-size:11px;color:var(--muted)}
.typing{display:flex;gap:4px;padding:10px 14px}
.typing i{width:6px;height:6px;border-radius:50%;background:#c3b8d9;animation:b 1.1s infinite}
.typing i:nth-child(2){animation-delay:.16s}.typing i:nth-child(3){animation-delay:.32s}
@keyframes b{0%,60%,100%{opacity:.3;transform:translateY(0)}30%{opacity:1;transform:translateY(-3px)}}
.hidden{display:none}
@media(max-width:560px){.bub{max-width:100%}.card{padding:13px 12px}}
</style></head>
<body>
<header><div class="hw">
  <div class="logo">UC</div>
  <div><div class="ht">Discovery Engine</div><div class="hs">Urban Company · public evidence · ask anything</div></div>
  <div class="hbtns">
    <button class="hb" id="btnBase">Evidence base</button>
    <button class="hb" id="btnReset">New chat</button>
  </div>
</div></header>

<main id="main"><div class="mw" id="thread"></div></main>

<div class="composer">
  <div class="cw">
    <textarea id="input" rows="1" placeholder="Ask a question — a service, a decision, a competitor, or one of the 8 discovery questions…"></textarea>
    <button id="send">Ask</button>
  </div>
  <div class="foot">Answers are built from a coded public corpus, not from Urban Company data · Enter to send · Shift+Enter for a new line</div>
</div>

<script>
const D = __DATA__;
const QS = __QS__;

const $ = s => document.querySelector(s);
const thread = $("#thread"), input = $("#input"), send = $("#send"), main = $("#main");
const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));

const SRC_NAME = {reddit:"Reddit", trustpilot:"Trustpilot", app_store:"App Store", play_store:"Google Play",
  complaint_site:"Complaint forum", mouthshut:"MouthShut", news_public_post:"Public post / news", shareholder_letter:"UC shareholder letter"};

/* ------------------------------------------------------------------ views */
function evidenceBase(){
  const mix = Object.entries(D.src_mix).map(([k,v]) =>
    `<tr><td><b>${esc(SRC_NAME[k]||k)}</b></td><td>${v}</td><td>${(v/D.n_cust*100).toFixed(0)}%</td></tr>`).join("");
  const drv = D.drivers.map(d =>
    `<tr><td><b>${esc(d.label)}</b></td><td>${d.r}</td><td>${d.c}</td><td>${(d.share*100).toFixed(0)}%</td><td>${d.cities}</td><td>${d.cats}</td></tr>`).join("");
  const cats = D.cats.map(c => `<tr><td>${esc(c.c)}</td><td>${c.n}</td><td>${(c.share*100).toFixed(0)}%</td><td>${c.risk.toFixed(2)}</td></tr>`).join("");
  const opps = D.opps.map(o => `<tr><td><b>${esc(o.label)}</b></td><td>${esc(o.metric)}</td><td>${o.n}</td><td>${o.lo.toFixed(2)}–${o.hi.toFixed(2)}</td></tr>`).join("");
  const gt = D.gt.map(g => `<tr><td>${esc(g.metric)}</td><td><b>${esc(g.value)}</b></td><td>${esc(g.source)}</td></tr>`).join("");
  return `<div class="card">
    <div class="kicker">Evidence base</div>
    <h3>What this engine actually read, and how it was coded</h3>
    <div class="sect"><div class="lbl">Volume</div>
      <p style="margin:0;font-size:13.5px"><b>${D.n_records}</b> coded records, of which <b>${D.n_cust}</b> are customer voices
      and the rest are Urban Company's own filings. Collected from public pages only — no logged-in UC page, app screen or private API.</p></div>
    <div class="sect"><div class="lbl">Sources</div>
      <table><thead><tr><th>Venue</th><th>Records</th><th>Share</th></tr></thead><tbody>${mix}</tbody></table></div>
    <div class="sect"><div class="lbl">Coding schema</div>
      <p style="margin:0;font-size:13px">Every record stores id · source · city · category · journey stage · polarity · decision strength · verbatim quote · drivers · channels used outside the app. A statement about the <i>next</i> booking is weighted 1.0; a statement about the job itself only 0.45, because it is indirect evidence of return.</p></div>
    <div class="sect"><div class="lbl">Themes, and how they were tested</div>
      <table><thead><tr><th>Driver</th><th>Return</th><th>Churn</th><th>Return share</th><th>Cities</th><th>Categories</th></tr></thead><tbody>${drv}</tbody></table>
      <p style="margin:8px 0 0;font-size:12.5px;color:var(--muted)">A driver counts as a <i>consistent</i> unmet need only with at least 2 categories and 2 cities — volume alone never qualifies.</p></div>
    <div class="sect"><div class="lbl">Scoring</div>
      <div class="formula">weight = stage × venue_reliability × decision_strength
need   = 1 − e^(−records)
spread = 1 + 0.06×(cities−1) + 0.06×(categories−1)
score_lower = link × need × spread × (1 − return_share/2)
score_upper = link × need × spread × (1 − max(0, return_share−0.15)/2)</div>
      <p style="margin:8px 0 0;font-size:12.5px;color:var(--muted)">Complaint venues are discounted (Trustpilot 0.70, Reddit 0.85) because they over-represent anger. This is a prioritisation aid built on coded judgement — not a measurement.</p>
      <table><thead><tr><th>Opportunity</th><th>Metric it moves</th><th>Records</th><th>Score</th></tr></thead><tbody>${opps}</tbody></table></div>
    <div class="sect"><div class="lbl">By category</div>
      <table><thead><tr><th>Category</th><th>Records</th><th>Return share</th><th>Risk</th></tr></thead><tbody>${cats}</tbody></table></div>
    <div class="sect"><div class="lbl">Urban Company's own numbers (ground truth)</div>
      <table><thead><tr><th>Metric</th><th>Value</th><th>Source</th></tr></thead><tbody>${gt}</tbody></table></div>
    <div class="sect"><div class="lbl">What could not be collected</div>
      <p style="margin:0;font-size:13px">YouTube comments (connector not attached) · Reddit comment threads (bot-challenged; search-indexed snippets only) · Trustpilot full text and its rating distribution (behind a challenge) · the Q2 FY27 earnings-call transcript (the shareholder letter was read in full instead) · the Urban Company app and any logged-in page (out of bounds by the brief).</p></div>
    <div class="sect"><div class="lbl">Bias, stated</div>
      <p style="margin:0;font-size:13px"><b>${D.churn} of ${D.n_cust}</b> customer records are churn stories (${(D.churn/D.n_cust*100).toFixed(0)}%) — a property of Reddit, Trustpilot and complaint forums, not of Urban Company. Every share is therefore a range. And a customer who booked once and quietly left wrote nothing: they cannot appear here at all. Urban Company's cohort retention is the only proxy for them.</p></div>
  </div>`;
}

/* ------------------------------------------------------------------ routing */
function route(t){
  const raw = t.toLowerCase();
  const s = " " + raw.replace(/[^a-z0-9\s]/g, " ").replace(/\s+/g, " ") + " ";
  const has = (...w) => w.some(x => s.includes(" " + x + " ") || s.includes(" " + x + "s "));
  // most specific intents first; each answer keyword list is checked before the generic verbs
  if (has("competitor","housejoy","nobroker","sulekha","justdial","alternative","alternatives","versus","vs","rival")) return "comp";
  if (has("data","source","sources","evidence","record","records","method","corpus","how many")) return "base";
  if (has("separate","separates","returner","returners","churn","churner","churners","loyal","retain","retention","difference","differences")) return 6;
  if (has("outside","whatsapp","neighbour","neighbours","neighbor","neighbors","local","family","referral","referrals","diy","relative","relatives","caretaker","building")) return 5;
  if (has("city","cities","categor","categories","household","households","segment","segments","differ","differs","differently","acquisition","found","discovered")) return 7;
  if (has("unmet","gap","gaps","opportunit","opportunities","friction","missing")) return 8;
  if (has("expect","expects","expectation","expectations","after","post","guarantee","warranty","promise","once the booking")) return 1;
  if (/\bhow (do|did|does) (they|customers|people|a customer) (decide|know|realise)/.test(raw)) return 2;
  if (has("decide","decides","decided","decision","trigger","triggers","remind","reminds","realise","needed","need a service","when do")) return 2;
  if (has("again","rebook","re-book","repeat","switch","turn to","turns to","next time","same professional","same service")) return 3;
  if (has("why","reason","reasons","words","quote","quotes","describe","describes","explain")) return 4;
  if (has("should i","worth it","suitable","book","booking","cheaper","safe","advice","what do i do","cancel","refund")) return "cust";
  return null;
}

function answerHTML(n){
  const body = D.answers[n];
  return `<div class="card">
    <div class="kicker">Discovery question ${n} of 8</div>
    <h3>${esc(QS.find(q=>q[0]===n)[1])}</h3>
    <div class="sect"><div class="lbl">Direct answer · key findings · evidence</div>${body}</div>
    <div class="sect"><div class="lbl">Evidence type</div>
      <span class="tag sky">Direct evidence — quotations shown verbatim</span>
      <span class="tag amber">Observed pattern — coded across records</span>
      <span class="tag">Interpretation — the engine's reading, not a customer's claim</span></div>
    <div class="sect"><div class="lbl">What it means</div>
      <p style="margin:0;font-size:13.5px">This is the answer to give a product team, not a verdict on Urban Company. It is drawn from a complaint-heavy public corpus and says nothing about customers who left silently.</p></div>
    <div class="sect"><div class="lbl">Limitations</div>
      <p style="margin:0;font-size:13.5px">Public reviews cannot establish anyone's actual 90-day repeat-booking status. Stated intention to return is not repeat booking, and no record here is verified against booking data. Where a share is given it is a share of <b>this corpus</b> (${D.n_cust} customer voices), never of Urban Company's customer base.</p></div>
  </div>`;
}

function competitorHTML(){
  return `<div class="card">
    <div class="kicker">Competitor view</div>
    <h3>Where the alternatives actually win, in customers' own accounts</h3>
    <div class="sect"><div class="lbl">What the corpus supports</div>
    <table><thead><tr><th>Alternative</th><th>What customers say it does better</th><th>Evidence</th></tr></thead><tbody>
      <tr><td><b>Local provider</b></td><td>No commission, known to the household, reachable on WhatsApp, price agreed face to face</td><td>Named in the corpus as the channel customers leave for</td></tr>
      <tr><td><b>Neighbour / caretaker</b></td><td>Faster for a small job; the building's own network vouches for the person</td><td>R09 — "talk to your flat care taker… they can help you with some local helpers"</td></tr>
      <tr><td><b>Other platforms</b> (Snabbit, Pronto, Housejoy, NoBroker, Sulekha, Justdial)</td><td>Availability in a specific locality when UC has none</td><td>X35 — no house help available "via Snabbit, Pronto, Urban Company" in the same area</td></tr>
      <tr><td><b>DIY</b></td><td>Cost, and control over who enters the home</td><td>Present but thinly evidenced in this corpus</td></tr>
    </tbody></table></div>
    <div class="sect"><div class="lbl">What the corpus does not support</div>
      <p style="margin:0;font-size:13.5px">No competitor price, market share, city coverage or feature comparison can be established from customer posts, so none is given here. Any such comparison needs current company websites, checked on the day and dated.</p></div>
    <div class="sect"><div class="lbl">Limitations</div>
      <p style="margin:0;font-size:13.5px">These are alternatives customers <i>named</i>, not a measured share of switching. Nobody in the corpus was asked what share of their home services they give to each channel.</p></div>
  </div>`;
}

function customerHTML(){
  return `<div class="card">
    <div class="kicker">Customer view</div>
    <h3>If you are the one booking, this is what the evidence says to watch</h3>
    <div class="sect"><div class="lbl">Before you book</div>
      <p style="margin:0;font-size:13.5px">Ask what happens if the job is not done as scoped, and get the scope in writing in the chat. Check that the listing describes a service the network can actually deliver — X31 shows a listing that sold a "geyser connection leakage repair" that technicians then cancelled on sight.</p></div>
    <div class="sect"><div class="lbl">Who to expect</div>
      <p style="margin:0;font-size:13.5px">Ratings do not predict the outcome: S04 booked a 4.95-rated professional and called it the worst experience. If you have had a good professional before, ask for that person by name and confirm the allocation in the app before the visit.</p></div>
    <div class="sect"><div class="lbl">If it goes wrong</div>
      <p style="margin:0;font-size:13.5px">A single bad job does not have to end the relationship — R08 and A10 both kept booking after one failure. What does end it is a resolution that loops: "I might have been assigned 50 customer service people… and I have repeated my issue 50 times."</p></div>
    <div class="sect"><div class="lbl">Limitations</div>
      <p style="margin:0;font-size:13.5px">This is not advice from Urban Company and not a guarantee. It reflects what customers in a complaint-heavy public corpus reported.</p></div>
  </div>`;
}

function refusalHTML(t){
  const list = QS.map(q => `<li><b>${q[0]}.</b> ${esc(q[1])}</li>`).join("");
  return `<div class="card"><h3>That one sits outside what this engine answers</h3>
    <p style="margin:6px 0 0;font-size:13.5px">This build is the discovery engine for eight specific customer-behaviour questions. Here they are:</p>
    <ol style="font-size:13px;padding-left:18px;margin:8px 0 0">${list}</ol>
    <p style="margin:8px 0 0;font-size:13px;color:var(--muted)">Ask any of them in your own words and you will get the evidence behind it.</p></div>`;
}

/* ------------------------------------------------------------------ chat */
function push(html, me){
  const d = document.createElement("div");
  d.className = "msg" + (me ? " me" : "");
  d.innerHTML = `<div class="bub">${html}</div>`;
  if (!me) d.innerHTML = html.startsWith("<div class=\"card\"") ? html : `<div class="bub">${html}</div>`;
  thread.appendChild(d);
  scroll();
}
function typing(){
  const d = document.createElement("div");
  d.className = "msg"; d.id = "typing";
  d.innerHTML = `<div class="card" style="padding:0"><div class="typing"><i></i><i></i><i></i></div></div>`;
  thread.appendChild(d); scroll();
}
function scroll(){ main.scrollTop = main.scrollHeight; }

function ask(t){
  push(esc(t), true);
  typing();
  setTimeout(() => {
    const ty = document.getElementById("typing"); if (ty) ty.remove();
    const r = route(t);
    if (r === "base") push(evidenceBase());
    else if (r === "comp") push(competitorHTML());
    else if (r === "cust") push(customerHTML());
    else if (typeof r === "number") push(answerHTML(r));
    else push(refusalHTML(t));
  }, 380 + Math.random() * 260);
}

function submit(){
  const t = input.value.trim(); if (!t) return;
  input.value = ""; input.style.height = "auto";
  ask(t);
}
send.onclick = submit;
input.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey){ e.preventDefault(); submit(); } });
input.addEventListener("input", () => { input.style.height = "auto"; input.style.height = Math.min(input.scrollHeight, 130) + "px"; });

/* ------------------------------------------------------------------ start */
function home(){
  thread.innerHTML = "";
  const chips = QS.map(q => `<button class="chip" data-q="${q[0]}"><b>${q[0]}</b>${esc(q[1])}</button>`).join("");
  thread.innerHTML = `<div class="card" style="margin-bottom:14px">
      <div class="kicker">Urban Company discovery engine</div>
      <h3>Ask a question in your own words</h3>
      <p style="margin:6px 0 0;font-size:13.5px;color:var(--muted)">Built from ${D.n_records} coded records across ${Object.keys(D.src_mix).length} public venues — app stores, Reddit, Trustpilot, complaint forums and Urban Company's own shareholder letters. No account, no keys, no Urban Company data.</p>
      <p style="margin:6px 0 0;font-size:13.5px;color:var(--muted)">You can also ask a competitor question, a "should I book this" question, or tap <b>Evidence base</b> to see the method.</p>
    </div>
    <div class="chips">${chips}</div>`;
  thread.querySelectorAll(".chip").forEach(b => b.onclick = () => ask(QS.find(q => q[0] == b.dataset.q)[1]));
  main.scrollTop = 0;
}
$("#btnReset").onclick = home;
$("#btnBase").onclick = () => push(evidenceBase());
home();
input.focus();
</script>
</body></html>"""

html = html.replace("__DATA__", DATA_JS).replace("__QS__", json.dumps(QS, ensure_ascii=False))
out = os.path.join(ROOT, "public.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(html)
print("wrote", out, len(html), "bytes")
