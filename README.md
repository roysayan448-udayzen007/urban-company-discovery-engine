# Urban Company · Customer Discovery Engine

A chat-style discovery engine that answers eight customer-behaviour questions about Urban
Company from public evidence — Reddit, App Store and Play Store reviews, Trustpilot,
complaint forums, and the company's own shareholder letters.

Ask a question in your own words; it routes to one of the eight, answers in 5–6 sentences,
and shows the quotes, source badges, a confidence line and a bias caveat underneath.

## What's here

| Path | What it is |
|---|---|
| `chat.html` | the whole app in one self-contained file (no build, no network) |
| `apps-script/Code.gs` | `doGet()` for the Google Apps Script deployment |
| `apps-script/index.html` | the page Apps Script serves |
| `apps-script/README.md` | step-by-step Apps Script deploy guide |
| `data/records.json` | 65 coded records (60 customer voices) with verbatim quotes |
| `data/corpus_slice.md` | collection log: method, sources and declared gaps |
| `engine/engine.py` | deterministic scoring → `outputs/*.json` |
| `engine/ask.py` | routes a free-text question to one of the 8 and prints the evidence pack |
| `engine/build_chat.py` | rebuilds `chat.html` from the records and scores |
| `report.html` | the longer 8-question evidence report |

## Run it locally

Open `chat.html` in any browser — nothing to install.

## Rebuild after adding evidence

```bash
python engine/engine.py      # rescore drivers, categories, opportunities
python engine/build_chat.py  # regenerate chat.html
```

## The eight questions

1. What do customers expect once a booking is complete?
2. How do they decide that a home service is needed, and when?
3. Who or what do they turn to for the same — or a different — service next time?
4. How do customers describe why they did or did not book again, in their own words?
5. What do they do outside the app: local providers, neighbours, family, WhatsApp groups?
6. What separates customers who return from those who do not, in their own accounts?
7. How do these patterns differ by category, city, household type and acquisition channel?
8. What unmet needs emerge consistently across conversations?

## Bias accounting

Public complaint venues over-represent anger, and customers who simply never came back leave
no trace. Every share in the app is therefore a range, the complaint skew is stated on each
answer, and the scoring shrinks observed shares by a 15-point skew in its upper bound.

## Sources and limits

Public pages only — no logged-in Urban Company page, app screen or private API. Reddit is
reachable only through search-indexed snippets (its JSON endpoints are bot-challenged), and
Trustpilot full text sits behind a challenge, so its quotes are search-indexed snippets.
YouTube comments need the YouTube connector and are not yet included.
