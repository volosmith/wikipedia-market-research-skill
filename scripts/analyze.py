#!/usr/bin/env python3
"""
Wikipedia B2C Market Demand & Trend Analyzer for Agent Skills.
Features:
- Multi-language comparison in a single executive 1-page PDF report.
- Robust EDA metrics (Median baseline, 2.5-sigma spikes, CV stability).
- Visual status badges and conditional alert banners.
- Agent-oriented strategic verdicts and mandatory purchase-intent disclaimer.
"""

import argparse
import json
import os
import platform
import sys
import urllib.parse
from datetime import datetime, timedelta

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ---------------------------------------------------------
# Шрифти (UTF-8 підтримка для кирилиці, польської, чеської)
# ---------------------------------------------------------
FONT_NAME = "Helvetica"
FONT_BOLD = "Helvetica-Bold"

if platform.system() == "Windows":
    arial_path = "C:\\Windows\\Fonts\\arial.ttf"
    arial_bd_path = "C:\\Windows\\Fonts\\arialbd.ttf"
    if os.path.exists(arial_path) and os.path.exists(arial_bd_path):
        try:
            pdfmetrics.registerFont(TTFont("CustomArial", arial_path))
            pdfmetrics.registerFont(TTFont("CustomArial-Bold", arial_bd_path))
            FONT_NAME = "CustomArial"
            FONT_BOLD = "CustomArial-Bold"
            plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans"]
        except Exception:
            pass

WIKIMEDIA_BASE_URL = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"
USER_AGENT = "B2CProductMarketSkill/2.0 (academic_case_study; anonymous)"


def fetch_pageviews(project: str, article: str, start: str, end: str) -> pd.DataFrame:
    """Витягує щомісячні перегляди статті (лише реальні користувачі, без ботів)."""
    encoded_article = urllib.parse.quote(article.replace(" ", "_"), safe="")
    url = f"{WIKIMEDIA_BASE_URL}/{project}/all-access/user/{encoded_article}/monthly/{start}/{end}"
    headers = {"User-Agent": USER_AGENT}

    try:
        resp = requests.get(url, headers=headers, timeout=15)
        if resp.status_code != 200:
            return pd.DataFrame()
        items = resp.json().get("items", [])
        if not items:
            return pd.DataFrame()
        records = [
            {
                "date": datetime.strptime(it["timestamp"][:6], "%Y%m"),
                "views": it["views"],
            }
            for it in items
        ]
        df = pd.DataFrame(records).sort_values('date').reset_index(drop=True)
        current_month = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return df[df['date'] < current_month].reset_index(drop=True)
    except Exception:
        return pd.DataFrame()


def analyze_series(df: pd.DataFrame) -> dict:
    """Розраховує розширені EDA-метрики, виявляє аномалії та визначає продуктовий статус."""
    if df.empty or len(df) < 3:
        return {
            "total_views": 0,
            "avg_monthly": 0,
            "median_monthly": 0,
            "growth_pct": 0.0,
            "volatility_cv": 0.0,
            "has_spikes": False,
            "spike_ratio": 1.0,
            "confidence_score": 0,
            "badge": "NO_DATA",
            "verdict": "INSUFFICIENT DATA",
            "alert": "Недостатньо історичних даних для аналізу.",
        }

    views = df["views"].astype(float)
    median_val = float(views.median())
    mean_val = float(views.mean())
    std_val = float(views.std()) if len(views) > 1 else 0.0
    cv = (std_val / mean_val) if mean_val > 0 else 0.0

    # Розрахунок росту на основі перших та останніх 3 місяців
    n = min(3, len(df) // 2)
    start_baseline = views.iloc[:n].median()
    end_baseline = views.iloc[-n:].median()
    growth_pct = (
        ((end_baseline - start_baseline) / start_baseline * 100)
        if start_baseline > 0
        else 0.0
    )

    # Детекція спайків: медіана + 2.5 * std або пік > 2.5x медіани
    threshold = (median_val + 2.5 * std_val) if std_val > 0 else (median_val * 2.5)
    max_val = float(views.max())
    spike_ratio = round(max_val / median_val, 1) if median_val > 0 else 1.0
    spikes = df[df["views"] > threshold]
    has_spikes = len(spikes) > 0 or spike_ratio > 3.0

    # Розрахунок Confidence Score (0-100)
    confidence = 85
    alerts = []

    if has_spikes:
        confidence -= 25
        alerts.append(f"Виявлено новинний спайк (пік перевищує медіану в {spike_ratio}x).")
    if cv > 0.8:
        confidence -= 15
        alerts.append("Висока волатильність попиту (інтерес нестабільний).")
    if median_val < 500:
        confidence -= 20
        alerts.append("Низький абсолютний обсяг (<500 переглядів/міс).")
    elif median_val > 5000:
        confidence += 10

    confidence = max(10, min(95, confidence))

    # Визначення статусу та вердикту
    if median_val < 300:
        badge = "LOW_VOLUME"
        verdict = "PAUSE / LOW REACH"
    elif growth_pct > 15 and confidence >= 65:
        badge = "STRONG_GROWTH"
        verdict = "VALIDATE VIA SMOKE TEST"
    elif has_spikes or cv > 0.8:
        badge = "UNSTABLE_SPIKE"
        verdict = "INVESTIGATE DRIVERS"
    elif growth_pct < -15:
        badge = "DECLINING"
        verdict = "DO NOT PRIORITIZE"
    else:
        badge = "STABLE_PLATEAU"
        verdict = "MONITOR NICHES"

    return {
        "total_views": int(views.sum()),
        "avg_monthly": int(round(mean_val)),
        "median_monthly": int(round(median_val)),
        "growth_pct": round(growth_pct, 1),
        "volatility_cv": round(cv, 2),
        "has_spikes": has_spikes,
        "spike_ratio": spike_ratio,
        "confidence_score": confidence,
        "badge": badge,
        "verdict": verdict,
        "alerts": alerts,
    }


def generate_plot(datasets: dict, output_path: str):
    """Будує чистий порівняльний графік за стандартами Tufte / Seaborn."""
    plt.figure(figsize=(9.2, 3.8))
    colors_palette = ["#2B6CB0", "#DD6B20", "#319795", "#805AD5", "#E53E3E"]

    for i, (label, df) in enumerate(datasets.items()):
        if not df.empty:
            color = colors_palette[i % len(colors_palette)]
            plt.plot(
                df["date"],
                df["views"],
                marker="o",
                markersize=3.5,
                label=label,
                linewidth=2,
                color=color,
            )

    plt.title("Динаміка щомісячних органічних переглядів Вікіпедії", fontsize=11, pad=10)
    plt.xlabel("Дата", fontsize=9)
    plt.ylabel("Перегляди (User)", fontsize=9)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend(frameon=True, fontsize=8, loc="upper right")
    plt.tight_layout()
    plt.savefig(output_path, dpi=220)
    plt.close()


def generate_pdf_report(topic: str, results: dict, chart_path: str, pdf_path: str):
    """Генерує 1-сторінковий executive PDF звіт із кольоровими плашками та бейджами."""
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        rightMargin=32,
        leftMargin=32,
        topMargin=32,
        bottomMargin=32,
    )
    styles = getSampleStyleSheet()
    story = []

    # Стилі
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontName=FONT_BOLD,
        fontSize=15,
        textColor=colors.HexColor("#1A365D"),
        spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontName=FONT_NAME,
        fontSize=8.5,
        textColor=colors.HexColor("#718096"),
        spaceAfter=10,
    )
    section_head = ParagraphStyle(
        "SectionHead",
        parent=styles["Normal"],
        fontName=FONT_BOLD,
        fontSize=9.5,
        textColor=colors.HexColor("#2B6CB0"),
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["Normal"],
        fontName=FONT_NAME,
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#2D3748"),
    )
    footer_notice = ParagraphStyle(
        "FooterNotice",
        parent=styles["Normal"],
        fontName=FONT_BOLD,
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor("#742A2A"),
        alignment=1,
    )

    # 1. Заголовок
    langs_str = ", ".join([k.upper() for k in results.keys()])
    story.append(Paragraph(f"B2C Market Demand & Trend Brief: {topic.title()}", title_style))
    story.append(
        Paragraph(
            f"Сегменти: <b>{langs_str}</b> | Джерело: Wikimedia Analytics (agent=user) | Згенеровано: {datetime.now().strftime('%Y-%m-%d')}",
            subtitle_style,
        )
    )

    # 2. Таблиця порівняння сегментів
    table_data = [
        [
            "Сегмент",
            "Стаття",
            "Всього (24m)",
            "Медіана/міс",
            "Динаміка",
            "Надійність",
            "Статус сигналу",
        ]
    ]

    for lang, m in results.items():
        badge_text = m["badge"].replace("_", " ")
        table_data.append(
            [
                lang.upper(),
                m.get("article", "")[:24],
                f"{m['total_views']:,}",
                f"{m['median_monthly']:,}",
                f"{m['growth_pct']:+.1f}%",
                f"{m['confidence_score']}/100",
                badge_text,
            ]
        )

    table = Table(table_data, colWidths=[48, 140, 72, 72, 60, 68, 88])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B6CB0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("ALIGN", (1, 1), (1, -1), "LEFT"),
                ("FONTNAME", (0, 0), (-1, -1), FONT_NAME),
                ("FONTNAME", (0, 0), (-1, 0), FONT_BOLD),
                ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.white, colors.HexColor("#F7FAFC")],
                ),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 8))

    # 3. Умовний блок сповіщень (Alert Banner)
    all_alerts = []
    for lang, m in results.items():
        for a in m.get("alerts", []):
            all_alerts.append(f"<b>[{lang.upper()}]</b> {a}")

    if all_alerts:
        alert_content = " • ".join(all_alerts)
        alert_p = Paragraph(f"<b>Увага до даних:</b> {alert_content}", body_style)
        alert_box = Table([[alert_p]], colWidths=[548])
        alert_box.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FEFCBF")),
                    ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#D69E2E")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(alert_box)
        story.append(Spacer(1, 8))

    # 4. Графік тренду
    if os.path.exists(chart_path):
        story.append(RLImage(chart_path, width=548, height=190))
        story.append(Spacer(1, 8))

    # 5. Висновки для фаундера та AI-агента
    story.append(Paragraph("Стратегічний висновок для продуктової команди:", section_head))

    if not results:
        return

    best_lang = max(
        results,
        key=lambda k: (results[k]["growth_pct"], results[k]["median_monthly"]),
    )
    best_data = results[best_lang]
    best_lang = best_lang.upper()
    best_verdict = best_data["verdict"]

    story.append(
        Paragraph(
            f"• <b>Пріоритетний напрям:</b> Сегмент <b>{best_lang}</b> демонструє найвищий відносний потенціал. Вердикт: <b>{best_verdict}</b>.",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "• <b>Медіанний інтерес vs Хайп:</b> При прийнятті рішень про інвестиції орієнтуйтеся на щомісячну медіану, а не разові спайки новин.",
            body_style,
        )
    )
    story.append(Spacer(1, 8))

    # 6. Обов'язкова нотифікація щодо платоспроможності
    disclaimer_text = (
        "<b>ОБМЕЖЕННЯ ДАНИХ:</b> Перегляди Вікіпедії є виключно проксі-метрикою органічного інтересу "
        "та обізнаності (awareness), але <u>не підтверджують готовність платити</u>. "
        "Перед виділенням бюджету на розробку обов'язково проведіть smoke-тест (Pre-order / Waitlist Landing Page)."
    )
    disclaimer_p = Paragraph(disclaimer_text, footer_notice)
    disclaimer_box = Table([[disclaimer_p]], colWidths=[548])
    disclaimer_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF5F5")),
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#FEB2B2")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(disclaimer_box)

    doc.build(story)

def main():
    parser = argparse.ArgumentParser(
        description="Аналіз органічного попиту у Вікіпедії для B2C-продуктів."
    )
    parser.add_argument("--topic", required=True, help="Назва теми дослідження")
    parser.add_argument(
        "--items",
        required=True,
        help="JSON маппінг: мова -> назва статті (наприклад: '{\"pl\": \"Głodówka przerywana\", \"cs\": \"Přerušovaný půst\"}')",
    )
    parser.add_argument(
        "--months", type=int, default=24, help="Глибина аналізу в місяцях"
    )
    parser.add_argument(
        "--outdir", default="output", help="Директорія для збереження звітів"
    )

    args = parser.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    try:
        items = json.loads(args.items)
    except Exception as e:
        print(json.dumps({"error": f"Invalid JSON in --items: {e}"}))
        sys.exit(1)

    end_dt = datetime.now()
    start_dt = end_dt - timedelta(days=args.months * 31)
    start_str = start_dt.strftime("%Y%m0100")
    end_str = end_dt.strftime("%Y%m0100")

    datasets = {}
    analysis_results = {}

    for lang, title in items.items():
        project = f"{lang}.wikipedia.org"
        df = fetch_pageviews(project, title, start_str, end_str)
        datasets[f"{lang.upper()}: {title}"] = df
        res = analyze_series(df)
        res["article"] = title
        analysis_results[lang] = res

    # Формування покращеної назви файлу
    safe_topic = "".join(c if c.isalnum() else "_" for c in args.topic).lower()
    langs_code = "_".join(sorted(items.keys()))
    chart_filename = os.path.join(
        args.outdir, f"chart_{safe_topic}_{langs_code}_{args.months}m.png"
    )
    pdf_filename = os.path.join(
        args.outdir, f"market_demand_{safe_topic}_{langs_code}_{args.months}m.pdf"
    )

    generate_plot(datasets, chart_filename)
    generate_pdf_report(args.topic, analysis_results, chart_filename, pdf_filename)

    output_summary = {
        "topic": args.topic,
        "months_evaluated": args.months,
        "chart_path": chart_filename,
        "pdf_path": pdf_filename,
        "segments": analysis_results,
    }
    # Компактний JSON для агента
    print(json.dumps(output_summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
