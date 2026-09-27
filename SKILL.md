---
name: wikipedia-market-research
description: Evaluates B2C market demand, language localization opportunities, and curriculum topics using Wikimedia Pageviews analytics, generating comparative charts and one-page executive PDF reports.
---

# Wikipedia Market Research Skill

Use this skill when B2C product founders or teams need to:
1. Compare organic interest between two or more language locales (e.g. Polish vs Czech).
2. Validate whether interest in a new topic/course is sustainably growing (e.g. Astronomy in Ukrainian).
3. Evaluate which language markets to prioritize for app localization.

## Architecture & Responsibilities

- Deterministic Python Engine (scripts/analyze.py): Handles data fetching (agent=user), outlier/spike filtering via median and standard deviation, calculation of stability (CV), and rendering of multi-locale charts and PDF briefs.
- AI Agent Interface: Resolves user topics into localized Wikipedia article titles, runs the tool, and interprets the generated JSON payload to advise the founder.

## Workflow

1. Resolve Localized Article Titles:
   Map the user topic to localized titles in target languages:
   - Example 1 (Fasting in PL vs CS):
     {"pl": "Głodówka przerywana", "cs": "Přerušovaný půst"}
   - Example 2 (Astronomy in UK):
     {"uk": "Астрономія"}
   - Example 3 (English Learning in UK, PL, DE):
     {"uk": "Англійська мова", "pl": "Język angielski", "de": "Englische Sprache"}

2. Execute Analysis Script:
   Команда для виклику інструменту:
       python scripts/analyze.py --topic "<topic_name>" --items '{"<lang1>": "<title1>", "<lang2>": "<title2>"}' --months 24

3. Interpret Output Payload:
   The tool outputs:
   - pdf_path: Structured PDF (output/market_demand_<topic>_<langs>_24m.pdf).
   - median_monthly: Robust baseline organic interest.
   - growth_pct: Trend direction over the period.
   - badge: STRONG_GROWTH, UNSTABLE_SPIKE, DECLINING, or LOW_VOLUME.
   - verdict: Strategic recommendation for next steps.

4. Strategic Synthesis & Guardrails:
   - Always emphasize: Wikipedia pageviews indicate top-of-funnel awareness, never guaranteed willingness to pay.
   - Spike Warning: If has_spikes = true, warn that traffic was driven by external news/events, not organic baseline demand.
   - Actionable Advice: Recommend low-cost validation (landing page pre-orders or ad smoke tests) before allocating product engineering resources.