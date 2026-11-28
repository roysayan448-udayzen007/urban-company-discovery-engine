#!/usr/bin/env python
"""
Urban Company Customer Discovery Engine — router
Maps a free-text question to one of the 8 canonical discovery questions (or refuses politely),
then prints the evidence pack for it. Called by the bot on every user question.

Usage:
    python engine/ask.py "what do customers expect once a booking is complete?"
    python engine/ask.py --list
"""
import json, os, sys, re, unicodedata
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "outputs")

QUESTIONS = [
    ("q1", "What do customers expect once a booking is complete?"),
    ("q2", "How do they decide that a home service is needed, and when?"),
    ("q3", "Who or what do they turn to when they need the same kind of service again, or a different one?"),
    ("q4", "How do customers describe why they did or did not book again, in their own words?"),
    ("q5", "What do they do outside the app: local providers, neighbours, family, WhatsApp groups?"),
    ("q6", "What separates customers who return from customers who do not, in their own accounts?"),
    ("q7", "How do these patterns differ by service category, city, household type and how the customer first found Urban Company?"),
    ("q8", "What unmet needs emerge consistently across conversations?"),
]

# keyword -> question id, weighted. Longest / most specific first is not needed; we sum scores.
KEYWORDS = {
    "q1": ["expect", "expectation", "after booking", "once booking", "post booking", "promise",
           "what happens after", "delivery", "quality bar", "what do they want", "satisfied"],
    "q2": ["decide", "decision", "trigger", "when do", "why do they book", "how do they know",
           "need a service", "moment", "occasion", "timing", "urgency", "search start"],
    "q3": ["turn to", "who do they", "alternative", "competitor", "next time", "same service again",
           "different service", "substitute", "switch", "another provider", "who else"],
    "q4": ["in their own words", "why did they", "why they", "reason", "describe", "verbatim",
           "quotes", "book again", "not book again", "motivation", "driver"],
    "q5": ["outside the app", "offline", "local provider", "local guy", "neighbour", "neighbor",
           "family", "whatsapp", "caretaker", "maid", "referral", "word of mouth", "without the app"],
    "q6": ["return", "returning", "loyal", "retain", "retention", "churn", "not come back",
           "come back", "repeat", "loyalty", "separates", "difference between"],
    "q7": ["differ", "difference", "by category", "by city", "household", "segment", "tier",
           "first found", "acquisition", "channel", "cohort", "compare cities", "which city"],
    "q8": ["unmet", "gap", "opportunity", "missing", "wish", "consistently", "across conversations",
           "need that", "not offered", "should offer"],
}

def norm(s):
    s = unicodedata.normalize("NFKD", s or "").lower()
    s = re.sub(r"[^a-z0-9\s']", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def route(text):
    n = norm(text)
    scores = {q: 0.0 for q, _ in QUESTIONS}
    for q, kws in KEYWORDS.items():
        for k in kws:
            if k in n:
                scores[q] += 1.0 + 0.25 * len(k.split())
    # direct phrase overlap with a canonical question wins outright
    for q, phrase in QUESTIONS:
        p = norm(phrase)
        overlap = len(set(p.split()) & set(n.split())) / max(1, len(set(p.split())))
        if overlap > 0.6:
            scores[q] += 3.0
    best = max(scores, key=lambda k: scores[k])
    if scores[best] == 0:
        return None, scores
    return best, scores

def load(name):
    with open(os.path.join(OUT, name), encoding="utf-8") as f:
        return json.load(f)

def records():
    with open(os.path.join(DATA, "records.json"), encoding="utf-8") as f:
        return json.load(f)["records"]

def evidence_pack(qid):
    """Return the structured pack the bot uses to write its 5-6 sentence answer."""
    drv = {d["driver"]: d for d in load("drivers.json")}
    cats = load("categories.json")
    opps = {o["opportunity"]: o for o in load("opportunities.json")}
    quant = load("quantification.json")
    recs = records()
    cust = [r for r in recs if r["role"] == "customer"]
    pack = {"question": dict(QUESTIONS)[qid], "id": qid}

    if qid == "q1":
        pack["records"] = [r for r in cust if r["stage"] in ("post_service", "in_service", "resolution")]
        pack["drivers"] = [drv[k] for k in ("outcome_vs_promise", "extra_charge_fear", "trust_in_professional") if k in drv]
    elif qid == "q2":
        pack["records"] = [r for r in cust if r["stage"] in ("pre_booking", "return_decision")]
        pack["drivers"] = [drv[k] for k in ("habit_trigger", "scheduling_reliability") if k in drv]
    elif qid == "q3":
        pack["records"] = [r for r in cust if r["channels_outside_app"]]
        pack["channels"] = quant["outside_app_channels"]
    elif qid == "q4":
        pack["records"] = cust
        pack["drivers"] = sorted(drv.values(), key=lambda d: -d["evidence_weight"])
    elif qid == "q5":
        pack["records"] = [r for r in cust if r["channels_outside_app"]]
        pack["channels"] = quant["outside_app_channels"]
    elif qid == "q6":
        pack["return_records"] = [r for r in cust if r["polarity"] == "R"]
        pack["churn_records"] = [r for r in cust if r["polarity"] == "C"]
        pack["ground_truth"] = quant["quantification"]["ground_truth"]
    elif qid == "q7":
        pack["categories"] = cats
        pack["ground_truth"] = quant["quantification"]["ground_truth"]
        pack["gap"] = ("The current sample cannot support a city / household / acquisition-channel cut: "
                       "records are too few and city is missing on most of them.")
    elif qid == "q8":
        pack["drivers"] = [d for d in drv.values() if d["n_categories"] >= 2 and d["n_cities"] >= 2]
        pack["opportunities"] = sorted(opps.values(), key=lambda o: -o["score_lower"])[:5]
    pack["sources_in_sample"] = dict(sorted(Counter(r["source"] for r in cust).items(), key=lambda x: -x[1]))
    pack["caveat"] = ("Public complaint venues over-represent anger (64% of these 28 customer records are churn "
                      "stories) and the silent non-returner leaves no trace. Scores are ranges, never base rates.")
    return pack

def main(argv):
    if "--list" in argv:
        for q, t in QUESTIONS:
            print(q, "·", t)
        return
    text = " ".join(a for a in argv if not a.startswith("--"))
    qid, scores = route(text)
    if qid is None:
        print(json.dumps({"matched": None,
                          "message": "That is not one of the 8 discovery questions.",
                          "questions": QUESTIONS}, indent=2))
        return
    print(json.dumps({"matched": qid, "confidence": scores[qid], "pack": evidence_pack(qid)},
                     indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main(sys.argv[1:])
