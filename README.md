<div align="center">

<img src="./assets/banner.svg" alt="Wikipedia Market Research Agent Skill Banner" width="100%" />

<br/><br/>

<p>
  <a href="#-overview">🇬🇧 English</a> •
  <a href="#-українською">🇺🇦 Українська</a> •
  <a href="#-architecture--data-flow">🏗️ Architecture</a> •
  <a href="#-methodology--confidence-score">📐 Methodology</a> •
  <a href="#-quick-start">🚀 Quick Start</a>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Spec-Agent_Skills-fbbf24?style=for-the-badge" alt="Agent Skills Spec" />
  <img src="https://img.shields.io/badge/Runtime-Deterministic_CLI_(%3C2s)-38bdf8?style=for-the-badge" alt="Deterministic CLI" />
  <img src="https://img.shields.io/badge/Output-JSON_%2B_PNG_%2B_PDF-34d399?style=for-the-badge" alt="Outputs" />
</p>

</div>

---

## 🇬🇧 Overview

A standalone AI Agent Skill conforming to the [Agent Skills Specification](https://agentskills.io/specification) that helps B2C product teams and founders make data-informed prioritization and localization bets using 10+ years of open Wikimedia Analytics pageview data.

### The Product Problem

B2C startups repeatedly face resource-allocation trade-offs:

- _Should we invest engineering and content effort into an Astronomy course for the Ukrainian market?_
- _Which European localization comes first for a niche health app: Poland or Czechia?_

Raw Wikipedia pageviews are useful, but misleading on their own:

1. **Awareness ≠ Willingness to Pay:** Wikipedia measures organic curiosity and mindshare, not direct purchase intent.
2. **News Hype & Spikes:** One-off viral events can inflate a monthly curve and disguise a flat baseline as a growth trend.
3. **Automated Traffic:** Crawlers and scrapers pollute raw counts unless filtered out.

This skill filters bots, detects statistical anomalies, computes an objective **Confidence Score (0–100)**, and renders a **1-page executive PDF report** alongside a compact JSON payload for the calling agent.

---

## 🇺🇦 Українською

Самостійна навичка для AI-агентів за специфікацією [Agent Skills](https://agentskills.io/specification), яка допомагає продуктовим командам B2C-застосунків приймати data-informed рішення щодо нових напрямів і локалізації на базі Wikimedia Analytics API.

Замість того щоб змушувати LLM писати аналітичний код на льоту, агент лише інтерпретує запит і резолвить статті через [`SKILL.md`](./SKILL.md), а вся математика часових рядів (фільтр `agent=user`, 2.5σ детекція сплесків, Confidence Score 0–100, Matplotlib PNG + 1-сторінковий ReportLab PDF) виконується детерміністично у [`scripts/analyze.py`](./scripts/analyze.py) менш ніж за 2 секунди — з нульовим ризиком галюцинацій у цифрах.

---

## 🏗️ Architecture & Data Flow

```mermaid
flowchart TD
  U["User Request<br/><i>'Is interest in Astronomy growing in uk.wikipedia?'</i>"] --> A["AI Agent (Claude / OpenRouter)<br/>Reads SKILL.md · Resolves wiki titles · Builds CLI call"]
  A --> CLI["Deterministic CLI (scripts/analyze.py)<br/>1. Wikimedia API (agent=user)<br/>2. Rolling window & 2.5σ spike detection<br/>3. Confidence Score (0–100)<br/>4. Matplotlib PNG + ReportLab 1-page PDF"]
  CLI --> J["Compact JSON Payload<br/><code>{ growth_pct: +18.4, has_spikes: false, confidence: 85 }</code>"]
  CLI --> F["Saved Artifacts<br/><code>output/*.png</code> &amp; <code>output/*.pdf</code>"]
  J --> R["Actionable Product Recommendation<br/>Synthesized by Agent with link to executive PDF"]
```

### Engineering Trade-off: Deterministic CLI vs On-the-Fly LLM Code

| Approach                                    | Latency     | Token Cost  | Reliability                                                                                 |
| :------------------------------------------ | :---------- | :---------- | :------------------------------------------------------------------------------------------ |
| **LLM writes analysis code on the fly**     | High        | High        | Fast models (e.g. Claude Haiku) frequently slip on rolling-window math and break PDF layout |
| **Deterministic CLI + `SKILL.md` (Chosen)** | **< 2 sec** | **Minimal** | **Zero hallucination risk in numbers; reproducible charts & executive PDF layout**          |

The LLM does only what it excels at — intent parsing, cross-language article resolution, and executive synthesis — while all time-series statistics and artifact rendering live in tested Python.

---

## 📐 Methodology & Confidence Score

1. **Bot Filtering:** Queries strictly the `agent=user` segment of Wikimedia Analytics API (excluding spiders and automated crawlers).
2. **Spike Detection ($2.5\sigma$):** Flags single-month hype anomalies when monthly views exceed:
   $$\text{Threshold} = \text{Median} + 2.5 \times \sigma$$
3. **Confidence Score (`0–100`):**

| Rule                                                | Adjustment | Rationale                                                   |
| :-------------------------------------------------- | :--------: | :---------------------------------------------------------- |
| Baseline score                                      |    `85`    | Default confidence for clean user-filtered Wikimedia series |
| Detected hype spikes (`has_spikes`)                 |   `-25`    | Single-month news spikes distort trend reliability          |
| Low sample size (`median < 1,000` views/mo)         |   `-20`    | High variance in thin niches                                |
| High statistical power (`median > 10,000` views/mo) |   `+10`    | Strong organic signal stability                             |

---

## 🚀 Quick Start

```bash
git clone https://github.com/volosmith/wikipedia-market-research-skill.git
cd wikipedia-market-research-skill

python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### Case 1: Single-Market Validation (Ukraine · Astronomy)

Validates whether organic interest supports launching a localized EdTech course in Ukraine, testing the `2.5σ` detector against recurring academic seasonality.

```bash
python scripts/analyze.py \
  --topic "Astronomy" \
  --items '{"uk": "Астрономія"}' \
  --months 24
```

<div align="center">
  <img src="./assets/chart_astronomy_uk_24m.png" alt="Astronomy Organic Wikipedia Pageviews in Ukraine (24M)" width="92%" />
  <br/>
  <sub>Generated Matplotlib chart (<code>agent=user</code>) · <a href="./assets/market_demand_astronomy_uk_24m.pdf">Download 1-page Executive PDF Report</a></sub>
</div>

| Market | Canonical Article | 24M Total | Median / Mo |  Trend   | Confidence | Signal Status                    |
| :----: | :---------------- | :-------: | :---------: | :------: | :--------: | :------------------------------- |
| **UK** | `Астрономія`      |  18,318   |     557     | `-75.9%` |  `60/100`  | `UNSTABLE SPIKE` (3.1× Sep peak) |

> **Product Takeaway (`INVESTIGATE DRIVERS`):** Beneath sharp **September back-to-school spikes** (2025 and 2026), the evergreen monthly baseline has trended down to ~300–450 views/mo. Instead of a year-round mass-market course, this signal favors seasonal back-to-school campaigns or smoke-testing paid demand first.

---

### Case 2: Cross-Market Localization Comparison (Bulgaria vs Czechia)

Compares two smaller European markets for a niche wellness app (_Intermittent Fasting_) — showcasing how the skill prevents wasted localization spend when organic reach is too thin.

```bash
python scripts/analyze.py \
  --topic "Intermittent Fasting" \
  --items '{"bg": "Периодично гладуване", "cs": "Přerušovaný půst"}' \
  --months 24
```

<div align="center">
  <img src="./assets/chart_intermittent_fasting_bg_cs_24m.png" alt="Intermittent Fasting Organic Wikipedia Pageviews: Bulgaria vs Czechia (24M)" width="92%" />
  <br/>
  <sub>Generated Matplotlib chart (<code>agent=user</code>) · <a href="./assets/market_demand_intermittent_fasting_bg_cs_24m.pdf">Download 1-page Executive PDF Report</a></sub>
</div>

| Market | Canonical Article      | 24M Total | Median / Mo |  Trend   | Confidence | Signal Status             |
| :----: | :--------------------- | :-------: | :---------: | :------: | :--------: | :------------------------ |
| **BG** | `Периодично гладуване` |    737    |     21      | `-40.0%` |  `25/100`  | `LOW VOLUME` (6.0× spike) |
| **CS** | `Přerušovaný půst`     |   6,084   |     196     | `-78.7%` |  `40/100`  | `LOW VOLUME` (4.9× spike) |

> **Product Takeaway (`PAUSE / LOW REACH`):** Despite brief New Year / spring surges in Czechia, both markets fall below the `500 views/mo` reliability threshold and carry low confidence scores (`25–40/100`). Rather than greenlighting localization on noisy spikes, the pipeline recommends pausing and validating demand via a lightweight waitlist test.

### Case 3: Civic Advocacy, Volunteering & Public Speaking (UA · PL · CZ)

Beyond commercial B2C validation, the same pipeline supports **cultural diplomacy, NGO campaigns, and public speakers** measuring historical awareness across neighboring countries — e.g., checking how actively audiences in **Poland** and **Czechia** read about the **Holodomor** compared to **Ukraine**.

```bash
python scripts/analyze.py \
  --topic "Holodomor" \
  --items '{"uk": "Голодомор (1932—1933)", "pl": "Wielki głód na Ukrainie", "cs": "Hladomor na Ukrajině"}' \
  --months 24
```

#### 📈 Live Sample Output (24M Window)

<div align="center">
  <img src="./assets/chart_holodomor_cs_pl_uk_24m.png" alt="Holodomor Organic Wikipedia Pageviews: Ukraine, Poland, Czechia (24M)" width="92%" />
  <br/>
  <sub>Generated Matplotlib chart (<code>agent=user</code>) · <a href="./assets/market_demand_holodomor_cs_pl_uk_24m.pdf">Download full 1-page Executive PDF Report</a></sub>
</div>

| Market | Canonical Article         | 24M Total | Median / Mo |  Trend   | Confidence | Signal Status                    |
| :----: | :------------------------ | :-------: | :---------: | :------: | :--------: | :------------------------------- |
| **UK** | `Голодомор (1932—1933)`   |  105,457  |    3,976    | `-17.9%` |  `60/100`  | `UNSTABLE SPIKE` (5.1× Nov peak) |
| **PL** | `Wielki głód na Ukrainie` |  177,611  |    6,779    | `-46.3%` |  `95/100`  | `DECLINING`                      |
| **CS** | `Hladomor na Ukrajině`    |  43,319   |    1,690    | `-52.3%` |  `85/100`  | `DECLINING`                      |

> **Key Advocacy Takeaway:** While Ukraine exhibits sharp November commemoration spikes (Holodomor Remembrance Day, flagged automatically by the `2.5σ` detector), organic awareness in **Poland** (`-46.3%`) and especially **Czechia** (`-52.3%`, low `1,690/mo` baseline with virtually no November lift) has steadily declined. For volunteer educators and public speakers, this pinpoints **Czechia** (awareness building) and **Poland** (attention retention) as high-leverage audiences for talks, exhibitions, and localized educational materials.

Generated charts (`.png`) and 1-page executive reports (`.pdf`) are written to [`output/`](./output).

---

## 📁 Project Structure

```text
wikipedia-market-research-skill/
├── SKILL.md            # Agent Skills spec instructions & invocation contract
├── scripts/
│   └── analyze.py      # Deterministic Wikimedia fetcher, stats engine & PDF builder
├── output/             # Generated Matplotlib PNG charts & 1-page ReportLab PDFs
├── assets/
│   ├── banner.svg                                       # Animated SVG header
│   ├── chart_astronomy_uk_24m.png                       # Case 1 chart (UA · Astronomy)
│   ├── market_demand_astronomy_uk_24m.pdf               # Case 1 executive PDF
│   ├── chart_intermittent_fasting_bg_cs_24m.png         # Case 2 chart (BG vs CS · Fasting)
│   ├── market_demand_intermittent_fasting_bg_cs_24m.pdf # Case 2 executive PDF
│   ├── chart_holodomor_cs_pl_uk_24m.png                 # Case 3 chart (UA · PL · CZ · Holodomor)
│   └── market_demand_holodomor_cs_pl_uk_24m.pdf         # Case 3 executive PDF
└── requirements.txt    # Python dependencies
```

---

## 🗺️ Scaling Roadmap

1. **Triangulated Demand:** Cross-validate Wikipedia awareness against Google Trends API and App Store / Google Play search autocomplete to bridge _interest_ and _app intent_.
2. **Wiki-Edition Normalization:** Benchmark article growth against aggregate language-edition pageviews to isolate topic momentum from platform-wide traffic shifts.
3. **Batch / Category-Level Analytics:** Move from REST calls to monthly Wikimedia Parquet dumps processed via **DuckDB** or **ClickHouse** for scanning hundreds of verticals at once.

---

<div align="center">
  <sub>Built by <a href="https://github.com/volosmith">Ivan Volos</a> · Designed for deterministic AI agent workflows.</sub>
</div>
