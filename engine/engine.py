#!/usr/bin/env python
"""
Urban Company AI Discovery Engine — v0.1
Deterministic scoring layer. Reads records from data/records.json, writes outputs/.

Design notes that matter:
  * A public post is a BIASED sample of the population we care about. Every score is therefore
    a range: a LOWER bound that assumes the silent majority is neutral, and an UPPER bound that
    assumes silence is disagreement (silence-weighted). Never report the point estimate alone.
  * A record that says "I booked again" is worth far more than one that says "nice service".
    Evidence weight therefore depends on the journey stage the words describe.
  * Nothing here invents data. Missing fields are reported as missing.
"""
import json, os, sys, math, csv
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RECORDS = os.path.join(ROOT, "data", "records.json")
OUT = os.path.join(ROOT, "outputs")

# ---------------------------------------------------------------- config
# Evidence weight by the stage the record's words describe.
# Rationale: a statement about the NEXT booking is direct evidence of return; a statement about
# the service itself is only indirect.
STAGE_WEIGHT = {
    "return_decision": 1.00,   # "I book this every 3 months", "planning to book again"
    "churn_decision": 1.00,    # "never again", "switched to local guy"
    "resolution": 0.70,        # what happened after a complaint
    "in_service": 0.50,        # what happened during the job
    "post_service": 0.45,      # outcome observed days later
    "pre_booking": 0.30,       # how the decision to book was made
}
# Where the words came from. Public complaint venues over-represent anger; we shrink them.
SOURCE_RELIABILITY = {
    "shareholder_letter": 1.00,  # not a customer voice: used as ground truth only
    "reddit": 0.85,
    "trustpilot": 0.70,          # structurally a complaint venue
    "app_store": 0.80,
    "youtube": 0.65,
}
# Perceived risk of the category: how much one bad job poisons the relationship.
# Derived from the corpus, not from intuition: damage/diagnosis records cluster in these.
CATEGORY_RISK = {
    "appliance_repair": 1.00, "painting": 0.95, "water_purifier": 0.90,
    "deep_cleaning": 0.80, "pest": 0.80, "plumbing_electrical": 0.75,
    "salon_at_home": 0.70, "spa_massage": 0.55, "home_help": 0.60,
    "general": 0.70,
}

def load():
    with open(RECORDS, encoding="utf-8") as f:
        return json.load(f)

# ---------------------------------------------------------------- scoring
def rec_weight(r):
    # credit 1: what the words claim; credit 2: whether the record shows a booking decision at all
    return STAGE_WEIGHT.get(r["stage"], 0.3) * SOURCE_RELIABILITY.get(r["source"], 0.7) * r.get("decisive", 0.6)

def score_drivers(records):
    """Driver = a named reason customers give. Score = weighted evidence, split R vs C."""
    d = defaultdict(lambda: {"R": 0.0, "C": 0.0, "nR": 0, "nC": 0, "quotes": [], "cities": set(), "cats": set()})
    for r in records:
        if r.get("role") != "customer":
            continue
        w = rec_weight(r)
        for drv in r.get("drivers", []):
            e = d[drv]
            e[r["polarity"]] += w
            e["nR" if r["polarity"] == "R" else "nC"] += 1
            if r.get("city"):
                e["cities"].add(r["city"])
            e["cats"].add(r["category"])
            if len(e["quotes"]) < 3:
                e["quotes"].append({"id": r["id"], "city": r.get("city"), "text": r["quote"]})
    out = []
    for drv, e in d.items():
        total = e["R"] + e["C"]
        if total == 0:
            continue
        out.append({
            "driver": drv,
            "evidence_weight": round(total, 2),
            "n_return": e["nR"], "n_churn": e["nC"],
            "n_cities": len(e["cities"]), "n_categories": len(e["cats"]),
            "return_share": round(e["R"] / total, 3),
            "quotes": e["quotes"],
        })
    return sorted(out, key=lambda x: -x["evidence_weight"])

def score_categories(records):
    """Per category: is the evidence about RETURN or about CHURN, and how much of each."""
    d = defaultdict(lambda: {"R": 0.0, "C": 0.0, "n": 0})
    for r in records:
        if r.get("role") != "customer":
            continue
        e = d[r["category"]]
        e[r["polarity"]] += rec_weight(r)
        e["n"] += 1
    rows = []
    for cat, e in d.items():
        tot = e["R"] + e["C"]
        rows.append({
            "category": cat, "records": e["n"],
            "return_weight": round(e["R"], 2), "churn_weight": round(e["C"], 2),
            "return_share": round(e["R"] / tot, 3) if tot else None,
            "risk": CATEGORY_RISK.get(cat, 0.7),
        })
    return sorted(rows, key=lambda x: -x["records"])

def score_opportunities(drivers, categories, records):
    """
    Opportunity = (how much the lever moves a stated business metric)
                x (how well-evidenced the customer need is)
                x (how much silence is plausibly hiding agreement)
    Each is a stated formula, so a reader can disagree with one number and see the effect.
    """
    # Which drivers plausibly move which stated metric. Metric list is the company's own:
    # repeat/frequency (cohort NTV retention), NTV per user, cancellation, contribution margin.
    METRIC_LINK = {
        "provider_continuity":   ("repeat & frequency", 0.95),
        "trust_in_professional": ("repeat & frequency", 0.90),
        "outcome_vs_promise":    ("repeat & frequency", 0.85),
        "price_vs_local":        ("NTV per user", 0.80),
        "extra_charge_fear":     ("repeat & frequency", 0.80),
        "recovery_after_failure":("repeat & frequency", 0.85),
        "scheduling_reliability":("cancellations", 0.80),
        "who_comes_to_my_home":  ("repeat & frequency", 0.70),
        "what_do_i_do_next":     ("repeat & frequency", 0.75),
        "habit_trigger":         ("frequency", 0.70),
        "assortment_depth":      ("NTV per user", 0.65),
        "evidence_of_quality":   ("NTV per user", 0.60),
    }
    out = []
    for drv in drivers:
        name = drv["driver"]
        metric, link = METRIC_LINK.get(name, ("repeat & frequency", 0.5))
        n_total = drv["n_return"] + drv["n_churn"]
        need = min(1.0, 1 - math.exp(-n_total))  # saturating: 4+ records approach full credit
        # generalisation credit, capped so it can never push a score past 1.0
        spread = 1 + 0.06 * (min(drv["n_cities"], 3) - 1) + 0.06 * (min(drv["n_categories"], 3) - 1)
        base = link * need * spread
        observed_r = drv["return_share"]
        # BIAS CORRECTION, two readings of the silent majority:
        #   lower bound  = silence is neutral (observed share stands)
        #   upper bound  = silence leans against (subtract a 15-pt complaint-venue skew)
        # The gap is the honest uncertainty. A driver whose gap is large is one to go and
        # validate with the instrumented data (rebooking, provider re-request, refund timing).
        out.append({
            "opportunity": name,
            "metric": metric,
            "metric_link": link,
            "evidence": round(need, 3),
            "evidence_weight": drv["evidence_weight"],
            "records": n_total,
            "cities": drv["n_cities"],
            "categories": drv["n_categories"],
            "score_lower": round(min(1.0, base * (1 - observed_r * 0.5)), 3),
            "score_upper": round(min(1.0, base * (1 - max(0.0, observed_r - 0.15) * 0.5)), 3),
            "quotes": drv["quotes"],
        })
    return sorted(out, key=lambda x: -x["score_lower"])

def quantify(records):
    """Only where the corpus allows a number. Everything else stays qualitative."""
    cust = [r for r in records if r.get("role") == "customer"]
    churn = [r for r in cust if r["polarity"] == "C"]
    ret = [r for r in cust if r["polarity"] == "R"]
    out = {
        "records_total": len(records),
        "customer_records": len(cust),
        "churn_records": len(churn),
        "return_records": len(ret),
        "share_of_customer_records_that_are_churn": round(len(churn) / len(cust), 3) if cust else None,
        "note": ("This share is an artefact of the venues, not a churn rate. Reddit and "
                 "Trustpilot are complaint venues. Use it only to size the bias, never as a KPI."),
    }
    # the one external number we can state with a source
    out["ground_truth"] = [
        {"metric": "Consolidated cohort NTV retention, Sep'25 cohort, Y1 (% of Y0)",
         "value": 88.7, "source": "UC shareholder letter Q2 FY27, p.5"},
        {"metric": "Consolidated cohort NTV retention, Sep'23 cohort, Y1 (% of Y0)",
         "value": 75.2, "source": "UC shareholder letter Q2 FY27, p.5"},
        {"metric": "India Core NTV per annual transacting user, YoY", "value": "+3.2%",
         "source": "UC shareholder letter Q2 FY27, p.7 (Q4 answer)"},
        {"metric": "InstaHelp net order value, Q1→Q2 FY27", "value": "₹138 → ₹114",
         "source": "UC shareholder letter Q2 FY27, p.10"},
    ]
    return out

def outside_app(records):
    """Q3/Q5: what do people do outside the app. Channels are grouped into families so a
    single mention does not read as a distinct trend."""
    FAMILY = {
        "local serviceman": "Local provider (neighbourhood technician/barber/helper)",
        "local barber": "Local provider (neighbourhood technician/barber/helper)",
        "local helper": "Local provider (neighbourhood technician/barber/helper)",
        "local service provider (commission gap)": "Local provider (neighbourhood technician/barber/helper)",
        "building caretaker": "Building/housing-society ecosystem",
        "office technician": "Employer-provided technician",
        "Pronto": "Other platform (house help)",
        "Snabbit": "Other platform (house help)",
        "walk-in salon abandoned": "Offline salon/parlour replaced by at-home",
        "bought new product instead of repairing": "Bought a new product instead of repairing",
        "referral to relatives and friends": "Word of mouth (recommend/ask family & friends)",
    }
    d = defaultdict(lambda: {"n": 0, "quotes": [], "raw": set()})
    for r in records:
        for ch in r.get("channels_outside_app", []):
            fam = FAMILY.get(ch, ch)
            d[fam]["n"] += 1
            d[fam]["raw"].add(ch)
            if len(d[fam]["quotes"]) < 2:
                d[fam]["quotes"].append({"id": r["id"], "text": r["quote"]})
    out = []
    for k, v in d.items():
        out.append({"channel": k, "n": v["n"], "named_as": sorted(v["raw"]), "quotes": v["quotes"]})
    return sorted(out, key=lambda x: -x["n"])

# ---------------------------------------------------------------- main
def main():
    os.makedirs(OUT, exist_ok=True)
    recs = load()["records"]
    drivers = score_drivers(recs)
    cats = score_categories(recs)
    opps = score_opportunities(drivers, cats, recs)
    q = quantify(recs)
    oa = outside_app(recs)

    with open(os.path.join(OUT, "drivers.json"), "w", encoding="utf-8") as f:
        json.dump(drivers, f, indent=2, ensure_ascii=False)
    with open(os.path.join(OUT, "categories.json"), "w", encoding="utf-8") as f:
        json.dump(cats, f, indent=2, ensure_ascii=False)
    with open(os.path.join(OUT, "opportunities.json"), "w", encoding="utf-8") as f:
        json.dump(opps, f, indent=2, ensure_ascii=False)
    with open(os.path.join(OUT, "quantification.json"), "w", encoding="utf-8") as f:
        json.dump({"quantification": q, "outside_app_channels": oa}, f, indent=2, ensure_ascii=False)

    print("=== Quantification ===")
    for k, v in q.items():
        print(f"  {k}: {v if not isinstance(v, list) else len(v)}")
    print("\n=== Drivers (weighted evidence, R vs C) ===")
    for d in drivers:
        print(f"  {d['driver']:<26} w={d['evidence_weight']:>5}  R={d['n_return']} C={d['n_churn']}  return_share={d['return_share']}")
    print("\n=== Categories ===")
    for c in cats:
        print(f"  {c['category']:<20} n={c['records']:<2} return_share={c['return_share']}  risk={c['risk']}")
    print("\n=== Opportunities (lower..upper) ===")
    for o in opps:
        print(f"  {o['opportunity']:<26} {o['score_lower']}..{o['score_upper']}  metric={o['metric']}  n={o['records']}")
    print("\n=== Outside the app ===")
    for c in oa:
        print(f"  {c['channel']:<24} n={c['n']}")

if __name__ == "__main__":
    main()
