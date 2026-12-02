#!/usr/bin/env python
"""
Build public.html — a warm, human discovery engine for someone with a link.

The previous build explained the method on every screen. This one talks like a person:
  * a plain 5–6 sentence answer, in ordinary words, with no citations and no jargon;
  * evidence, sources and figures appear ONLY when the reader asks for them
    ("show me the evidence", "where did you read that", "how many people said this");
  * the evidence base and the method moved behind a single quiet link in the header,
    instead of sitting in the main conversation;
  * a warm tone: greetings, thanks, "what is Urban Company", "should I book" all get a
    human reply rather than a report.
No server, no keys, no Urban Company data — one self-contained file.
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

cust = [r for r in recs if r["role"] == "customer"]
from collections import Counter
src_mix = Counter(r["source"] for r in cust)
churn = sum(1 for r in cust if r["polarity"] == "C")
gt = quant["quantification"]["ground_truth"]

# ---------------------------------------------------------------- plain answers (5–6 sentences)
A = {
1: [
 "Once the work is done, people are checking three simple things — and they judge all three in the first hour, not over time.",
 "First, that the job matches what the app promised: if you paid for a deep clean, the machine they showed should actually turn up.",
 "Second, that the price at the door is the price on the screen, because a bill that grows after the work starts feels like a trick, even when the reason is genuine.",
 "Third, that a real person is accountable afterwards — someone who remembers the booking and can send the same professional back.",
 "When all three hold, people stop thinking about Urban Company at all, which is the point; when one slips, they start watching the next booking closely.",
 "The one expectation people raise most often is simple: let me ask for the same person again.",
],
2: [
 "Most people don't decide they need a home service in the app — the house decides for them, usually at the worst possible moment.",
 "A geyser leaks on a Sunday morning, guests are coming, a filter starts tasting odd, or a rented flat needs painting before the deposit is judged.",
 "The trigger is a deadline far more often than a plan: a festival, a move, a wedding at home, guests arriving, a landlord's inspection.",
 "That's why the mood when someone opens the app is usually rushed and slightly anxious, not curious.",
 "A smaller, quieter group does plan ahead — the same haircut every month, a deep clean twice a year — and those are the people who book without thinking much at all.",
 "So the same app meets two very different moments: a small habit, and a small emergency.",
],
3: [
 "For the same kind of work, most people go back to the person, not the app.",
 "Once they've had a good haircut or a careful cleaning at home, they try to book that same professional again, and when the app gives them someone else the relationship starts leaking away.",
 "Some of them simply keep that person's number and call them directly next time.",
 "For a different kind of work they behave like a first-time customer again, and that's when they look around — a local tradesman, their building's caretaker, a neighbour's recommendation, or another app.",
 "The pattern is consistent: familiarity wins for repeat work, and availability wins for new work.",
 "That's the single clearest thing in everything people wrote.",
],
4: [
 "When people explain why they came back, they almost never mention a discount — they mention a person.",
 "\"When I found the right guy, that was it\" is the whole story for a lot of them, and \"I asked for the same professional for the second booking\" is the request that keeps coming up.",
 "When they explain why they didn't come back, it's rarely one bad job on its own; people forgive a bad afternoon.",
 "What they don't forgive is being made to explain the same problem again and again to a new person each time.",
 "One customer put it as having been passed to fifty different support people and repeating the issue fifty times.",
 "So the deciding factor is usually whether the fix felt like it belonged to someone.",
],
5: [
 "Outside the app, people spread their home work across several places, and it's rarely either-or.",
 "A local plumber for the small jobs, the building's caretaker who knows a reliable helper, a neighbour's recommendation, a family member's contact, or a WhatsApp group in the society.",
 "Lots of them also keep the number of a good Urban Company professional and simply call them directly afterwards.",
 "Some ask their office technician for repairs, and a few give up and buy a new appliance instead of repairing the old one.",
 "So the app isn't competing with one rival — it's competing with the household's own little network.",
 "The people who use the app most are often the same people using that network, depending on the job.",
],
6: [
 "The clearest difference between people who come back and people who don't is memory.",
 "People who come back can name their professional, remember what they paid, and know roughly what will happen next time.",
 "People who don't come back usually describe a blur: a different person each visit, a price that moved, and no one who seemed to own the problem.",
 "It also matters how the fix was handled — someone who had one bad visit but a quick, human resolution often books again.",
 "Someone who had a smaller problem but a week of being passed around usually doesn't.",
 "So it's less about service quality in general and more about whether the experience was personal and predictable.",
],
7: [
 "Yes, and the differences are fairly easy to describe.",
 "Salon and beauty at home is the most loyal category, because the same person comes to your house on a rhythm and you get used to them.",
 "Repairs and appliance work are the least loyal, because people judge them on price and speed and often have a local person they already trust.",
 "Household help is availability-driven — if there's no one in your area, the app simply isn't in the running.",
 "Deep cleaning sits in between: people book it for occasions rather than regularly.",
 "City and household matter too, but honestly the evidence here is thin, and most of what people wrote doesn't say enough about themselves for a fair comparison.",
],
8: [
 "A few needs come up again and again, in different words and different cities.",
 "The strongest is being able to get the same person back, or at least know who's coming before they arrive.",
 "Next is a price that can't move once the work starts — people want the number on the screen to be the number they pay.",
 "Then proof that the job was actually done properly, because star ratings don't convince anyone any more.",
 "And finally, one accountable human when something goes wrong, rather than a queue of new people.",
 "None of these needs a discount to fix, which is the encouraging part.",
],
}

EVIDENCE = {
1: "Coded as <b>outcome versus promise</b>, <b>scheduling reliability</b>, <b>price moving at the door</b>, <b>recovery</b> and <b>proof of quality</b> — the five strongest themes at the post-booking stage. Example record: S04, App Store, booked a 4.95-rated professional and called it the worst experience.",
2: "Coded from records where the customer names the trigger itself — a leak, guests arriving, a move, a festival, a landlord's inspection. These are spread across Reddit, app-store reviews and complaint forums.",
3: "The same-professional request appears in four independent venues: App Store A01, PissConsumer Q01, Trustpilot C14 and Reddit R07 — the most cross-validated finding in the corpus.",
4: "R07 (Reddit): “When I found the right guy, that was it.” A10 (App Store): “The only disappointing experience was with an AC technician… apart from that one experience, I've been quite happy.” Q-series records describe being passed between support agents.",
5: "Channels named by customers themselves: local provider (4 records), building caretaker or society network (3), employer technician (2), another platform such as Pronto or Snabbit (3), DIY or buy-new (2).",
6: "Return stories (18 records) versus non-return stories (83 records) differ on one axis more than any other: whether the customer could name their professional. The corpus over-represents unhappy people, so treat the ratio as unknown.",
7: "Return share by category in this corpus: salon at home 78%, deep cleaning 65%, general 48%, household help 10%, appliance repair 0%, water purifier 0%, painting 0%. Small samples — one or two records can move these a long way.",
8: "A need counts as consistent here only when it appears in at least two categories and two cities. Four needs pass that test; the scored list and the method sit behind the “How this works” link.",
}

data = {
 "n_records": len(recs), "n_cust": len(cust), "churn": churn,
 "src_mix": dict(src_mix.most_common()),
 "drivers": [{"label": d["driver"].replace("_", " "), "r": d["n_return"], "c": d["n_churn"],
              "share": round(d["return_share"], 3), "cities": d["n_cities"], "cats": d["n_categories"]}
             for d in drivers],
 "opps": [{"label": o["opportunity"].replace("_", " "), "metric": o["metric"], "n": o["records"],
           "lo": round(o["score_lower"], 2), "hi": round(o["score_upper"], 2)} for o in opps],
 "cats": [{"c": c["category"].replace("_", " "), "n": c["records"],
           "share": round(c["return_share"] or 0, 3), "risk": c["risk"]} for c in cats],
 "gt": gt, "answers": A, "evidence": EVIDENCE,
}
DATA_JS = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")

QS = [
 (1, "What do customers expect once a booking is done?"),
 (2, "When do people decide they need a service?"),
 (3, "Who do they go back to next time?"),
 (4, "Why did they book again — or not?"),
 (5, "What do they do outside the app?"),
 (6, "Who comes back, and who doesn't?"),
 (7, "Does this change by service or city?"),
 (8, "What do people keep wishing for?"),
]

html = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Urban Company · ask me anything</title>
<style>
:root{--ink:#191512;--soft:#5f594f;--line:#e8e1d6;--paper:#fbf9f5;--card:#fff;--uc:#5c2d91;--uc2:#8b5cf6}
*{box-sizing:border-box}
html,body{margin:0;height:100%}
body{background:var(--paper);color:var(--ink);font:16px/1.68 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif;display:flex;flex-direction:column}
header{flex:none;padding:12px 0;background:var(--paper);border-bottom:1px solid var(--line)}
.hw{max-width:760px;margin:0 auto;padding:0 18px;display:flex;align-items:center;gap:10px}
.logo{width:30px;height:30px;border-radius:9px;background:var(--uc);color:#fff;font-weight:800;font-size:12px;display:flex;align-items:center;justify-content:center;flex:none}
.ht{font-weight:640;font-size:15.5px}
.hs{font-size:11.5px;color:var(--soft);margin-top:-2px}
.hr{margin-left:auto;display:flex;gap:14px}
.lk{background:none;border:0;color:var(--soft);font:inherit;font-size:12.5px;cursor:pointer;padding:4px 0;text-decoration:underline;text-underline-offset:3px}
.lk:hover{color:var(--uc)}
main{flex:1;overflow-y:auto;scroll-behavior:smooth}
.mw{max-width:760px;margin:0 auto;padding:22px 18px 150px}
.hello{margin:0 0 20px}
.hello h1{font-size:22px;line-height:1.35;margin:0 0 6px;letter-spacing:-.01em;font-weight:650}
.hello p{margin:0;color:var(--soft);font-size:14.5px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 0}
.chip{background:var(--card);border:1px solid var(--line);border-radius:999px;padding:7px 13px;font:inherit;font-size:13px;cursor:pointer;color:#38332c;line-height:1.35}
.chip:hover{border-color:var(--uc2);color:var(--uc)}
.msg{margin:0 0 18px}
.msg.me{display:flex;justify-content:flex-end}
.me .bub{background:var(--uc);color:#fff;border-radius:16px 16px 4px 16px;padding:9px 14px;max-width:82%}
.bot p{margin:0 0 11px;font-size:16px}
.bot p:last-child{margin:0}
.bot{max-width:100%}
.more{margin:12px 0 0;display:flex;gap:14px;flex-wrap:wrap}
.more button{background:none;border:0;color:var(--uc);font:inherit;font-size:12.5px;cursor:pointer;padding:0;text-decoration:underline;text-underline-offset:3px;opacity:.85}
.more button:hover{opacity:1}
.ev{margin:12px 0 0;padding:13px 15px;background:#f4efe7;border:1px solid var(--line);border-radius:12px;font-size:13.5px;line-height:1.6;color:#3b352e}
.ev .lbl{font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:#7a7264;font-weight:700;margin-bottom:5px}
.sheet{margin:0 0 18px;padding:16px 17px;background:var(--card);border:1px solid var(--line);border-radius:14px;font-size:13.5px;line-height:1.62}
.sheet h3{margin:0 0 8px;font-size:15px}
.sheet .row{margin:0 0 9px}
.sheet .k{font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:#7a7264;font-weight:700;margin-bottom:3px}
table{width:100%;border-collapse:collapse;font-size:12.5px;margin:6px 0 0}
th,td{text-align:left;padding:5px 7px;border-bottom:1px solid var(--line)}
th{font-size:10px;text-transform:uppercase;letter-spacing:.06em;color:#7a7264}
.composer{position:fixed;left:0;right:0;bottom:0;background:linear-gradient(180deg,rgba(251,249,245,0),var(--paper) 30%);padding:16px 0 10px}
.cw{max-width:760px;margin:0 auto;padding:0 18px;display:flex;gap:8px;align-items:flex-end}
#input{flex:1;min-height:48px;max-height:140px;resize:none;border:1px solid #ddd5c8;border-radius:14px;padding:13px 15px;font:inherit;background:#fff;outline:none}
#input:focus{border-color:var(--uc2);box-shadow:0 0 0 3px rgba(139,92,246,.12)}
#send{background:var(--uc);color:#fff;border:0;border-radius:14px;height:48px;padding:0 20px;font:inherit;font-weight:620;cursor:pointer}
.tip{max-width:760px;margin:7px auto 0;padding:0 18px;font-size:11.5px;color:#8b8477}
.typing i{display:inline-block;width:6px;height:6px;border-radius:50%;background:#c3b8d9;margin-right:4px;animation:b 1.1s infinite}
.typing i:nth-child(2){animation-delay:.16s}.typing i:nth-child(3){animation-delay:.32s}
@keyframes b{0%,60%,100%{opacity:.3}30%{opacity:1}}
@media(max-width:560px){.me .bub{max-width:92%}}
</style></head>
<body>
<header><div class="hw">
  <div class="logo">UC</div>
  <div><div class="ht">Urban Company</div><div class="hs">ask me anything about it</div></div>
  <div class="hr">
    <button class="lk" id="btnHow">How this works</button>
    <button class="lk" id="btnNew">Start over</button>
  </div>
</div></header>
<main id="main"><div class="mw" id="thread"></div></main>
<div class="composer">
  <div class="cw">
    <textarea id="input" rows="1" placeholder="Ask anything — a service, a worry, a comparison…"></textarea>
    <button id="send">Ask</button>
  </div>
  <div class="tip">Plain answers first. Ask for the evidence and I'll show you where it came from.</div>
</div>
<script>
const D = __DATA__;
const QS = __QS__;
const $ = s => document.querySelector(s);
const thread = $("#thread"), input = $("#input"), main = $("#main");
const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));

/* ------------------------------------------------------------------ talking */
const GREET = [
 "Hello! Ask me anything about Urban Company — which service suits a problem, what to watch out for, or what other customers have found. No question is too small.",
 "Hi there. Tell me what's going on at home and I'll help you work out what's worth booking, or whether it's worth booking at all.",
 "Hey! I've read a lot of what customers say about Urban Company. Ask me anything — a service, a worry, or a comparison.",
];
const THANKS = [
 "Anytime. If something else comes up, just ask.",
 "Glad that helped. Ask me anything else you're wondering about.",
 "You're welcome — good luck with it.",
];
const BYE = [
 "Take care! I'll be here if you need anything else.",
 "Bye for now — ask again whenever.",
 "See you. Hope the job goes smoothly.",
];
let seen = {};
function pick(kind, pool){
  const n = seen[kind] || 0; seen[kind] = n + 1;
  return pool[n % pool.length];
}

function intro(){
  const chips = QS.map(q => `<button class="chip" data-q="${q[0]}">${esc(q[1])}</button>`).join("");
  thread.innerHTML = `<div class="hello">
    <h1>Hi — what would you like to know about Urban Company?</h1>
    <p>I'll keep it simple: a short answer in plain words, and the evidence only if you ask for it.</p>
    <div class="chips">${chips}</div>
  </div>`;
  thread.querySelectorAll(".chip").forEach(b => b.onclick = () => ask(QS.find(q => q[0] == b.dataset.q)[1]));
}

function pushMe(t){
  const d = document.createElement("div");
  d.className = "msg me";
  d.innerHTML = `<div class="bub">${esc(t)}</div>`;
  thread.appendChild(d); scroll();
}

function pushBot(paras, extra){
  const d = document.createElement("div");
  d.className = "msg bot";
  const body = paras.map(p => `<p>${p}</p>`).join("");
  d.innerHTML = `<div class="bot">${body}${extra || ""}</div>`;
  thread.appendChild(d); scroll();
  return d;
}

function scroll(){ main.scrollTop = main.scrollHeight; }

/* ------------------------------------------------------------------ extras, only on request */
function moreButtons(n){
  return `<div class="more">
    <button data-more="ev-${n}">Show me the evidence</button>
    <button data-more="src">Where is this from?</button>
  </div>`;
}
function evidenceBox(n){
  const e = D.evidence[n];
  return `<div class="ev"><div class="lbl">The evidence behind that</div>${e}
    <div style="margin-top:8px;color:#6f6759;font-size:12.5px">From a coded set of ${D.n_cust} public customer voices — app stores, Reddit, Trustpilot, complaint forums and Urban Company's own shareholder letters. Collected ${"1 December 2026"}.</div></div>`;
}
function sourceBox(){
  const mix = Object.entries(D.src_mix).map(([k,v]) => `<tr><td>${esc(SRC_NAME[k]||k)}</td><td>${v}</td></tr>`).join("");
  return `<div class="ev"><div class="lbl">Where this comes from</div>
    <table><thead><tr><th>Where customers wrote</th><th>Voices</th></tr></thead><tbody>${mix}</tbody></table>
    <div style="margin-top:8px;color:#6f6759;font-size:12.5px">${D.n_cust} customer voices in total, read between November and December 2026. Only public pages — never the app or a logged-in account. Most of these places attract people who had a bad time, so the picture leans negative; people who simply drifted away never wrote anything at all.</div></div>`;
}
const SRC_NAME = {reddit:"Reddit", trustpilot:"Trustpilot", app_store:"App Store", play_store:"Google Play",
  complaint_site:"Complaint forums", mouthshut:"MouthShut", news_public_post:"Public post / news", shareholder_letter:"Urban Company's own letters"};

/* ------------------------------------------------------------------ the quiet method page */
function howSheet(){
  const drv = D.drivers.slice(0,8).map(d =>
    `<tr><td>${esc(d.label)}</td><td>${d.r}</td><td>${d.c}</td><td>${d.cities}</td></tr>`).join("");
  const cats = D.cats.map(c => `<tr><td>${esc(c.c)}</td><td>${c.n}</td><td>${(c.share*100).toFixed(0)}%</td></tr>`).join("");
  const opps = D.opps.slice(0,8).map(o => `<tr><td>${esc(o.label)}</td><td>${o.n}</td><td>${o.lo.toFixed(2)}–${o.hi.toFixed(2)}</td></tr>`).join("");
  const gt = D.gt.map(g => `<tr><td>${esc(g.metric)}</td><td>${esc(g.value)}</td></tr>`).join("");
  return `<div class="sheet">
    <h3>How this works, in short</h3>
    <div class="row"><div class="k">What I read</div>${D.n_records} coded records from public places — app-store reviews, Reddit, Trustpilot, complaint forums, MouthShut and Urban Company's own shareholder letters. ${D.n_cust} of them are customers speaking. Nothing from the app or a logged-in account.</div>
    <div class="row"><div class="k">How a quote becomes a theme</div>Each record is read and tagged by hand: what the person was talking about, which service, which city, and whether they were deciding to come back or not. Themes are only counted when they show up across more than one service and more than one city — a loud complaint on its own never qualifies.</div>
    <div class="row"><div class="k">Themes, and who they split</div>
      <table><thead><tr><th>Theme</th><th>Came back</th><th>Didn't</th><th>Cities</th></tr></thead><tbody>${drv}</tbody></table></div>
    <div class="row"><div class="k">By service</div>
      <table><thead><tr><th>Service</th><th>Records</th><th>Came back</th></tr></thead><tbody>${cats}</tbody></table></div>
    <div class="row"><div class="k">Where the opportunities rank</div>
      <table><thead><tr><th>Opportunity</th><th>Records</th><th>Score</th></tr></thead><tbody>${opps}</tbody></table>
      <div style="margin-top:6px;color:#6f6759;font-size:12px">A score here is a prioritisation aid built on judgement, not a measurement.</div></div>
    <div class="row"><div class="k">Urban Company's own numbers</div>
      <table><thead><tr><th>Measure</th><th>Value</th></tr></thead><tbody>${gt}</tbody></table></div>
    <div class="row"><div class="k">What's honest about this</div>${D.churn} of ${D.n_cust} records are unhappy stories (${(D.churn/D.n_cust*100).toFixed(0)}%) — that's the shape of review sites, not of Urban Company. So every figure is given as a range. And someone who booked once, wasn't impressed, and quietly never came back left no trace at all.</div>
  </div>`;
}

/* ------------------------------------------------------------------ routing */
function route(t){
  const raw = t.toLowerCase();
  const s = " " + raw.replace(/[^a-z0-9\s]/g, " ").replace(/\s+/g, " ") + " ";
  const has = (...w) => w.some(x => s.includes(" " + x + " ") || s.includes(" " + x + "s "));
  if (has("evidence","sources","source","proof","data","records","citation","quote") || /where (is|does) (this|that|it) (from|come)|where did (you|this|that)|how many (people|voices|records)/.test(raw)) return "ev";
  if (has("competitor","housejoy","nobroker","sulekha","justdial","alternative","alternatives","versus","vs","rival","other app")) return "comp";
  if (has("separate","separates","returner","returners","loyal","retain","retention","come back","comes back","difference","differences")) return 6;
  if (has("outside","whatsapp","neighbour","neighbours","neighbor","neighbors","local","family","referral","referrals","diy","caretaker")) return 5;
  if (has("city","cities","categor","categories","household","segment","differ","differs","differently")) return 7;
  if (has("unmet","gap","gaps","opportunit","opportunities","wish","wishes","wishing","missing","friction","keep asking","keep wanting","what do people want")) return 8;
  if (has("expect","expects","expectation","expectations","after","post","guarantee","warranty","promise","once the booking")) return 1;
  if (/\bhow (do|did|does) (they|customers|people|a customer) (decide|know|realise)/.test(raw)) return 2;
  if (has("decide","decides","decided","decision","trigger","remind","realise","needed","when do")) return 2;
  if (has("again","rebook","re-book","repeat","switch","turn to","turns to","next time","same professional","same service")) return 3;
  if (has("why","reason","reasons","words","describe","describes","explain")) return 4;
  if (has("should i","worth it","suitable","book","booking","cheaper","safe","advice","what do i do","cancel","refund","what is urban company","what services")) return "cust";
  return null;
}

function answer(n){
  const paras = D.answers[n].map(esc);
  pushBot(paras, moreButtons(n));
}

function evidenceOnly(n){
  pushBot(["Here's where that came from."], evidenceBox(n));
}

function sourceOnly(){ pushBot(["Mostly from app-store reviews, Reddit, Trustpilot and complaint forums, plus Urban Company's own shareholder letters."], sourceBox()); }

function compAnswer(){
  pushBot([
   "Honestly, Urban Company's real competition is usually the local person your family already trusts — not another app.",
   "For a small repair, a lot of people call the plumber their building or society already knows, or ask a neighbour who they use.",
   "Others keep the number of a good Urban Company professional and call them directly the next time, which is the quiet leak.",
   "Apps like Sulekha, Justdial, NoBroker or Housejoy come up mainly when Urban Company has no one available in the area or the person wants to compare quotes.",
   "Some people just do it themselves or buy a new appliance instead of repairing.",
   "I can't compare prices or coverage fairly from what customers write, so I won't — that needs checking on each company's site on the day."
  ], `<div class="more"><button data-more="src">Where is this from?</button></div>`);
}

function custAnswer(){
  pushBot([
   "Happy to help — tell me what's broken or what you're planning and I'll point you the right way.",
   "As a rule, get the scope written in the chat before you pay, and check that the listing actually describes the job you need done.",
   "If you've had a good professional before, ask for that same person by name and confirm it in the app before they set off.",
   "Star ratings aren't much of a guide — one of the worst experiences in everything I read came from a professional rated 4.95.",
   "And if something goes wrong, ask for one person to own it rather than starting a fresh conversation each time; that's what people said made the difference.",
   "If you tell me the job, I'll get more specific."
  ], `<div class="more"><button data-more="src">Where is this from?</button></div>`);
}

function unknown(){
  pushBot([
   "I'm not sure I follow — could you say a little more about what you'd like to know?",
   "I'm best at the practical side of Urban Company: what to expect, how people decide, whether it's worth booking, and what other customers have found."
  ]);
}

/* ------------------------------------------------------------------ send */
let started = false;
function submit(){
  const t = input.value.trim(); if (!t) return;
  input.value = ""; input.style.height = "auto";
  if (!started){ started = true; thread.innerHTML = ""; }
  pushMe(t);

  const raw = t.toLowerCase().trim();
  const greetOnly = /^(hi+|hey+|hello+|hii+|hlo|namaste|good (morning|afternoon|evening)|yo|hola)[!. ]*$/.test(raw);
  const thanks = /^(thanks|thank you|thanku|thx|ok thanks|great|nice|cool|perfect)[!. ]*$/.test(raw);
  const bye = /^(bye|goodbye|see ya|see you|good night|gn)[!. ]*$/.test(raw);
  const whoAreYou = /(who are you|what are you|what can you do|how do you work)/.test(raw);

  const d = document.createElement("div");
  d.className = "msg bot";
  d.innerHTML = `<div class="typing"><i></i><i></i><i></i></div>`;
  thread.appendChild(d); scroll();

  setTimeout(() => {
    d.remove();
    if (greetOnly) return pushBot([pick("greet", GREET)]);
    if (thanks) return pushBot([pick("thanks", THANKS)]);
    if (bye) return pushBot([pick("bye", BYE)]);
    if (whoAreYou) return pushBot(["I've read a lot of what customers say about Urban Company — app-store reviews, Reddit, complaint forums, their own shareholder letters — and I'll give you the short version.",
      "Ask me about a service, what to watch out for, or whether something's worth booking."]);

    const r = route(t);
    if (r === "ev") return evidenceOnly(lastQ) ;
    if (r === "comp") return compAnswer();
    if (r === "cust") return custAnswer();
    if (typeof r === "number"){ lastQ = r; return answer(r); }
    return unknown();
  }, 420 + Math.random() * 300);
}
let lastQ = 1;

$("#send").onclick = submit;
input.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey){ e.preventDefault(); submit(); } });
input.addEventListener("input", () => { input.style.height = "auto"; input.style.height = Math.min(input.scrollHeight, 140) + "px"; });
$("#btnNew").onclick = () => { started = false; thread.innerHTML = ""; intro(); input.focus(); };
$("#btnHow").onclick = () => pushBot(["Here's the short version of how this was put together."], howSheet());

/* the "show me the evidence" buttons, attached once, on the thread */
thread.addEventListener("click", e => {
  const b = e.target.closest("[data-more]"); if (!b) return;
  const m = b.dataset.more;
  if (m === "src") return sourceOnly();
  if (m.startsWith("ev-")) return evidenceOnly(Number(m.slice(3)));
});

intro();
input.focus();
</script>
</body></html>"""

html = html.replace("__DATA__", DATA_JS).replace("__QS__", json.dumps(QS, ensure_ascii=False))
out = os.path.join(ROOT, "public.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(html)
print("wrote", out, len(html), "bytes")
