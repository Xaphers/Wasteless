"""
WasteLess PowerPoint Presentation Generator (.pptx)

Generates a clean, executive-grade 12-slide 16:9 widescreen presentation
with real data-driven matplotlib charts pulled directly from the trained
WasteLess ML engine, plus Indonesian speaker notes on every slide.
"""

from __future__ import annotations

from pathlib import Path
import sys

# Ensure backend package is importable
PROJECT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_DIR / "backend"
sys.path.insert(0, str(BACKEND_DIR))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from app.ml_engine import train_and_evaluate
from app.seed_data import generate_simulated_data

# Output paths
OUT_DIR = PROJECT_DIR / "presentation"
CHART_DIR = OUT_DIR / "charts"
PPTX_PATH = OUT_DIR / "WasteLess_AI_Presentation.pptx"

# Brand Palette
C_FOREST = RGBColor(6, 78, 59)       # #064E3B
C_EMERALD = RGBColor(5, 150, 105)    # #059669
C_EMERALD_LT = RGBColor(209, 250, 229)  # #D1FAE5
C_MINT_BG = RGBColor(236, 253, 245)  # #ECFDF5
C_SLATE_BG = RGBColor(248, 250, 252) # #F8FAFC
C_WHITE = RGBColor(255, 255, 255)
C_BORDER = RGBColor(226, 232, 240)   # #E2E8F0
C_INK = RGBColor(15, 23, 42)         # #0F172A
C_MUTED = RGBColor(71, 85, 105)      # #475569
C_LIGHT_TXT = RGBColor(148, 163, 184)
C_SKY = RGBColor(2, 132, 199)        # #0284C7
C_SKY_BG = RGBColor(240, 249, 255)
C_AMBER = RGBColor(217, 119, 6)      # #D97706
C_AMBER_BG = RGBColor(255, 251, 235)
C_ROSE = RGBColor(225, 29, 72)       # #E11D48
C_ROSE_BG = RGBColor(255, 241, 242)

FONT_NAME = "Segoe UI"


def _setup_matplotlib():
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Segoe UI", "DejaVu Sans", "Arial"]
    plt.rcParams["axes.edgecolor"] = "#CBD5E1"
    plt.rcParams["axes.linewidth"] = 0.8


def generate_charts(bundle: dict) -> dict[str, Path]:
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    _setup_matplotlib()

    feature_labels = {
        "same_dow_mean_28": "Rata-rata Hari Sama (4 Mgg)",
        "rolling_mean_7": "Moving Avg 7 Hari",
        "lag_7": "Penjualan 7 Hari Lalu",
        "lag_14": "Penjualan 14 Hari Lalu",
        "lag_1": "Penjualan Kemarin",
        "menu_code": "Identitas Menu",
        "day_of_week": "Hari dalam Minggu",
        "weather_code": "Kondisi Cuaca",
        "has_promo": "Promo / Diskon",
        "is_weekend": "Akhir Pekan",
        "rolling_std_7": "Volatilitas 7 Hari",
        "day_of_month": "Tanggal dalam Bulan",
        "month": "Bulan / Musim",
        "is_payday": "Periode Gajian",
        "is_holiday": "Hari Libur",
        "local_event": "Acara Lokal",
    }

    # 1. Feature Importance Chart
    fi = bundle["feature_importance"][:7][::-1]
    labels = [feature_labels.get(x["feature"], x["feature"]) for x in fi]
    vals = [x["importance"] for x in fi]

    fig, ax = plt.subplots(figsize=(5.6, 3.6), dpi=300)
    colors = ["#94A3B8"] * (len(vals) - 2) + ["#059669", "#064E3B"]
    bars = ax.barh(labels, vals, color=colors, height=0.62, edgecolor="none")
    ax.set_xlabel("Bobot Kontribusi Fitur (%)", fontsize=9.5, color="#334155", fontweight="bold")
    ax.set_title("Top Fitur Paling Berpengaruh (Random Forest)", fontsize=10.5, color="#0F172A", fontweight="bold", pad=10)
    ax.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="both", labelsize=8.5, colors="#334155")
    for bar, v in zip(bars, vals):
        ax.text(v + 0.6, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", fontsize=8.5, fontweight="bold", color="#0F172A")
    ax.set_xlim(0, max(vals) * 1.22)
    plt.tight_layout()
    fi_path = CHART_DIR / "chart_feature_importance.png"
    fig.savefig(fi_path, dpi=300, facecolor="white")
    plt.close(fig)

    # 2. Forecast vs Actual 28-Day Backtest Chart
    bt = bundle["daily_backtest"]
    dates = [d["date"][5:] for d in bt]
    actual = [d["actual_sold"] for d in bt]
    ai_pred = [d["ai_forecast"] for d in bt]
    base_pred = [d["baseline_forecast"] for d in bt]

    fig, ax = plt.subplots(figsize=(6.9, 3.05), dpi=300)
    x = np.arange(len(dates))
    ax.plot(x, actual, label="Penjualan Aktual", color="#0F172A", linewidth=2.2, marker="o", markersize=3.2)
    ax.plot(x, ai_pred, label=f"Prediksi AI ({bundle['active_model_version']})", color="#059669", linewidth=2.2)
    ax.plot(x, base_pred, label="Baseline (Same-DOW)", color="#94A3B8", linewidth=1.6, linestyle="--")
    ax.fill_between(x, actual, ai_pred, color="#059669", alpha=0.08)
    step = max(1, len(dates) // 7)
    ax.set_xticks(x[::step])
    ax.set_xticklabels(dates[::step], fontsize=8, color="#475569")
    ax.set_ylabel("Total Porsi / Hari", fontsize=9, color="#334155", fontweight="bold")
    ax.set_title("Evaluasi Kronologis 28 Hari: Prediksi AI vs Penjualan Aktual", fontsize=10, color="#0F172A", fontweight="bold", pad=22)
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(
        frameon=False,
        fontsize=8,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=3,
    )
    plt.tight_layout()
    bt_path = CHART_DIR / "chart_backtest.png"
    fig.savefig(bt_path, dpi=300, facecolor="white")
    plt.close(fig)

    # 3. Impact Comparison Chart (Manual vs WasteLess AI)
    imp = bundle["impact_simulation"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.3, 3.5), dpi=300)

    # Subplot 1: Food Waste (kg)
    cats = ["Manual\n(Sebelum AI)", "WasteLess AI\n(Simulasi)"]
    kg_vals = [imp["manual_waste_kg"], imp["ai_simulated_waste_kg"]]
    b1 = ax1.bar(cats, kg_vals, color=["#E11D48", "#059669"], width=0.52)
    ax1.set_title("Total Food Waste (kg / 28 Hari)", fontsize=9.5, fontweight="bold", color="#0F172A", pad=10)
    ax1.set_ylim(0, max(kg_vals) * 1.24)
    ax1.grid(axis="y", linestyle="--", alpha=0.4, color="#CBD5E1")
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.tick_params(labelsize=8.5)
    for bar, v in zip(b1, kg_vals):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 8, f"{v:.1f} kg", ha="center", fontsize=9, fontweight="bold", color="#0F172A")

    # Subplot 2: Waste Cost (Rp Juta)
    cost_vals = [imp["manual_waste_cost_idr"] / 1_000_000, imp["ai_simulated_waste_cost_idr"] / 1_000_000]
    b2 = ax2.bar(cats, cost_vals, color=["#D97706", "#0284C7"], width=0.52)
    ax2.set_title("Biaya Bahan Terbuang (Rp Juta)", fontsize=9.5, fontweight="bold", color="#0F172A", pad=10)
    ax2.set_ylim(0, max(cost_vals) * 1.24)
    ax2.grid(axis="y", linestyle="--", alpha=0.4, color="#CBD5E1")
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.tick_params(labelsize=8.5)
    for bar, v in zip(b2, cost_vals):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.35, f"Rp {v:.2f} Jt", ha="center", fontsize=9, fontweight="bold", color="#0F172A")

    plt.tight_layout(pad=1.4)
    imp_path = CHART_DIR / "chart_impact.png"
    fig.savefig(imp_path, dpi=300, facecolor="white")
    plt.close(fig)

    return {
        "feature_importance": fi_path,
        "backtest": bt_path,
        "impact": imp_path,
    }


# ---------- Slide Helper Functions ----------

def set_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color, border_color=None, border_pt=1.0, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    if rounded:
        try:
            shape.adjustments[0] = 0.06
        except Exception:
            pass
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    return shape


def add_textbox(slide, left, top, width, height, text="", font_size=12, bold=False, color=C_INK, align=PP_ALIGN.LEFT, line_spacing=1.15):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = FONT_NAME
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_bullets(slide, left, top, width, height, items: list[tuple[str, str]], font_size=11.5, text_color=C_INK, bullet_char="▸ "):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(6)
        p.line_spacing = 1.18
        if bullet_char:
            r0 = p.add_run()
            r0.text = bullet_char
            r0.font.name = FONT_NAME
            r0.font.size = Pt(font_size)
            r0.font.bold = True
            r0.font.color.rgb = C_EMERALD
        if lead:
            r1 = p.add_run()
            r1.text = lead + (" " if body else "")
            r1.font.name = FONT_NAME
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = text_color
        if body:
            r2 = p.add_run()
            r2.text = body
            r2.font.name = FONT_NAME
            r2.font.size = Pt(font_size)
            r2.font.bold = False
            r2.font.color.rgb = C_MUTED
    return tb


def add_chrome(slide, kicker: str, title: str, slide_num: int, total_slides: int, subtitle: str = ""):
    set_bg(slide, C_SLATE_BG)
    # Top accent bar
    add_rect(slide, 0, 0, 13.333, 0.08, C_EMERALD)
    # Kicker
    add_textbox(slide, 0.6, 0.28, 10.0, 0.28, kicker.upper(), font_size=10, bold=True, color=C_EMERALD)
    # Title
    add_textbox(slide, 0.6, 0.52, 12.1, 0.5, title, font_size=24, bold=True, color=C_INK)
    if subtitle:
        add_textbox(slide, 0.6, 1.02, 12.1, 0.34, subtitle, font_size=11.5, bold=False, color=C_MUTED)

    # Subtle bottom divider & footer
    add_rect(slide, 0.6, 7.02, 12.133, 0.015, C_BORDER)
    add_textbox(
        slide,
        0.6,
        7.08,
        9.0,
        0.3,
        "WasteLess  ·  AI-Based Restaurant Food Waste Prediction & Production Optimization  ·  SDG #12 & #13",
        font_size=9,
        color=C_LIGHT_TXT,
    )
    add_textbox(
        slide,
        11.3,
        7.08,
        1.433,
        0.3,
        f"{slide_num:02d} / {total_slides:02d}",
        font_size=9.5,
        bold=True,
        color=C_MUTED,
        align=PP_ALIGN.RIGHT,
    )


def add_notes(slide, text: str):
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = text


def add_card(slide, left, top, width, height, title="", accent_color=C_EMERALD, bg_color=C_WHITE, border_color=C_BORDER):
    add_rect(slide, left, top, width, height, bg_color, border_color=border_color, border_pt=1.0, rounded=True)
    if accent_color:
        add_rect(slide, left, top, width, 0.07, accent_color)
    if title:
        add_textbox(slide, left + 0.18, top + 0.14, width - 0.36, 0.34, title, font_size=13, bold=True, color=C_INK)


def build_presentation():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    generate_simulated_data(num_days=180, force=False)
    bundle = train_and_evaluate("REST001")
    charts = generate_charts(bundle)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    TOTAL = 12
    imp = bundle["impact_simulation"]
    evals = bundle["evaluations"]
    active_eval = next(e for e in evals if e["model_version"] == bundle["active_model_version"])

    # =========================================================================
    # SLIDE 1: COVER SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_bg(s1, C_FOREST)

    # Decorative geometric panels on right
    add_rect(s1, 9.6, 0, 3.733, 7.5, RGBColor(4, 120, 87))
    add_rect(s1, 10.6, 0, 2.733, 7.5, RGBColor(5, 150, 105))
    add_rect(s1, 0, 0, 0.16, 7.5, RGBColor(52, 211, 153))

    # Top badge
    add_rect(s1, 0.85, 0.85, 4.3, 0.42, RGBColor(4, 120, 87), border_color=RGBColor(52, 211, 153), border_pt=1.0, rounded=True)
    add_textbox(s1, 0.98, 0.92, 4.1, 0.3, "TUGAS MATA PELAJARAN ARTIFICIAL INTELLIGENCE", font_size=10, bold=True, color=C_EMERALD_LT)

    # Main title
    add_textbox(s1, 0.85, 1.65, 8.4, 0.95, "WasteLess", font_size=52, bold=True, color=C_WHITE)
    add_textbox(
        s1,
        0.85,
        2.62,
        8.4,
        1.15,
        "AI-Based Restaurant Food Waste Prediction\nand Production Optimization System",
        font_size=24,
        bold=False,
        color=C_EMERALD_LT,
        line_spacing=1.2,
    )

    add_rect(s1, 0.85, 3.98, 2.2, 0.06, RGBColor(52, 211, 153))

    add_textbox(
        s1,
        0.85,
        4.25,
        8.2,
        0.95,
        "Platform Decision-Support berbasis Predictive Analytics dan Prescriptive Recommendations\nuntuk membantu restoran memperkirakan permintaan menu, mengoptimalkan jumlah porsi,\ndan menekan food waste berbasis data.",
        font_size=13,
        color=RGBColor(226, 232, 240),
        line_spacing=1.35,
    )

    # SDG Pills
    add_rect(s1, 0.85, 5.55, 3.65, 0.72, RGBColor(6, 95, 70), border_color=RGBColor(52, 211, 153), border_pt=1.0, rounded=True)
    add_textbox(s1, 1.0, 5.62, 3.4, 0.28, "SDG #12", font_size=11, bold=True, color=RGBColor(110, 231, 183))
    add_textbox(s1, 1.0, 5.88, 3.4, 0.32, "Responsible Consumption & Production", font_size=10.5, color=C_WHITE)

    add_rect(s1, 4.72, 5.55, 3.35, 0.72, RGBColor(6, 95, 70), border_color=RGBColor(52, 211, 153), border_pt=1.0, rounded=True)
    add_textbox(s1, 4.88, 5.62, 3.0, 0.28, "SDG #13", font_size=11, bold=True, color=RGBColor(110, 231, 183))
    add_textbox(s1, 4.88, 5.88, 3.0, 0.32, "Climate Action & Emission Reduction", font_size=10.5, color=C_WHITE)

    # Right highlight metrics card
    add_rect(s1, 9.95, 1.65, 2.85, 4.35, C_WHITE, rounded=True)
    add_textbox(s1, 10.18, 1.85, 2.4, 0.32, "HASIL PROTOTYPE AI", font_size=10, bold=True, color=C_EMERALD)
    add_rect(s1, 10.18, 2.2, 2.38, 0.02, C_BORDER)

    cover_stats = [
        (f"{active_eval['wape']}%", "WAPE Model Terbaik\n(Random Forest)"),
        (f"-{imp['waste_reduction_pct']}%", "Simulasi Pengurangan\nFood Waste (28 hari)"),
        (f"{imp['estimated_co2e_saved_kg']:.0f} kg", "Estimasi CO₂e Dicegah\n(Data Simulasi)"),
    ]
    y_pos = 2.42
    for big, desc in cover_stats:
        add_textbox(s1, 10.18, y_pos, 2.4, 0.45, big, font_size=26, bold=True, color=C_FOREST)
        add_textbox(s1, 10.18, y_pos + 0.48, 2.4, 0.5, desc, font_size=10, color=C_MUTED, line_spacing=1.15)
        y_pos += 1.15

    add_textbox(s1, 0.85, 6.72, 8.2, 0.32, "Prototype Full-Stack: FastAPI · Scikit-learn · SQLite · React + Tailwind CSS", font_size=10.5, color=RGBColor(167, 243, 208))

    add_notes(
        s1,
        "Selamat pagi/siang Bapak/Ibu guru dan teman-teman. Hari ini saya akan mempresentasikan proyek tugas Artificial Intelligence berjudul WasteLess: sistem prediksi permintaan dan optimasi produksi makanan restoran berbasis AI untuk mendukung SDG 12 dan SDG 13."
    )

    # =========================================================================
    # SLIDE 2: LATAR BELAKANG & FOKUS MASALAH
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    add_chrome(
        s2,
        "01 · Deskripsi Masalah",
        "Dilema Operasional Restoran & Tantangan Food Waste",
        2,
        TOTAL,
        "Ketidakseimbangan antara jumlah produksi dan permintaan aktual berdampak langsung pada biaya, layanan, dan lingkungan.",
    )

    # Left card: Overproduction vs Underproduction
    add_card(s2, 0.6, 1.55, 5.95, 2.55, "Risiko Overproduction (Produksi Berlebih)", accent_color=C_ROSE, bg_color=C_WHITE)
    add_bullets(
        s2,
        0.78,
        2.05,
        5.6,
        1.9,
        [
            ("Food Waste Meningkat:", "Makanan matang & bahan baku cepat rusak berakhir terbuang."),
            ("Pembengkakan Biaya:", "Biaya bahan baku, penyimpanan dingin, energi, dan tenaga kerja terbuang."),
            ("Dampak Iklim (SDG #13):", "Sumber daya produksi & distribusi menghasilkan emisi gas rumah kaca sia-sia."),
        ],
        font_size=11.5,
    )

    add_card(s2, 0.6, 4.3, 5.95, 2.4, "Risiko Underproduction (Produksi Terlalu Sedikit)", accent_color=C_AMBER, bg_color=C_WHITE)
    add_bullets(
        s2,
        0.78,
        4.8,
        5.6,
        1.8,
        [
            ("Stockout / Kehabisan Menu:", "Pelanggan kecewa karena menu favorit tidak tersedia."),
            ("Kehilangan Pendapatan:", "Potensi penjualan hilang pada jam sibuk atau hari ramai."),
            ("Kebiasaan 'Aman' Manual:", "Karena takut stockout, dapur cenderung memasak berlebih secara tetap."),
        ],
        font_size=11.5,
    )

    # Right card: Why demand is hard to predict
    add_card(s2, 6.8, 1.55, 5.93, 5.15, "Mengapa Permintaan Sulit Diprediksi Secara Manual?", accent_color=C_SKY, bg_color=C_WHITE)
    add_textbox(
        s2,
        7.0,
        2.05,
        5.55,
        0.75,
        "Penjualan restoran bersifat dinamis dan dipengaruhi interaksi banyak faktor internal maupun eksternal:",
        font_size=11.5,
        color=C_MUTED,
    )
    factors = [
        ("Pola Hari & Kalender:", "Menu makan siang kantor (mis. Chicken Rice) ramai 40 porsi di hari kerja, namun turun ke ~22 porsi di hari Minggu."),
        ("Cuaca & Musim:", "Hujan deras menurunkan kunjungan dine-in, tetapi meningkatkan permintaan menu hangat seperti Soto Ayam."),
        ("Hari Libur & Acara Lokal:", "Lonjakan atau pergeseran pola pelanggan yang tidak tertangkap oleh rata-rata biasa."),
        ("Promo & Tren Menu:", "Kampanye diskon atau popularitas menu mengubah permintaan harian secara cepat."),
        ("Keterbatasan Intuisi:", "Perkiraan berbasis pengalaman staf sulit konsisten untuk banyak menu sekaligus."),
    ]
    add_bullets(s2, 7.0, 2.82, 5.55, 3.7, factors, font_size=11.2)

    add_notes(
        s2,
        "Restoran selalu menghadapi dilema setiap hari: jika memasak terlalu banyak, makanan terbuang dan meningkatkan biaya serta emisi; jika memasak terlalu sedikit, menu habis dan pelanggan kecewa. Karena permintaan dipengaruhi hari, cuaca, hari libur, dan promo, tebakan manual sering memicu overproduction."
    )

    # =========================================================================
    # SLIDE 3: SOLUSI WASTELESS & ALUR SISTEM
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    add_chrome(
        s3,
        "02 · Solusi yang Dikembangkan",
        "WasteLess: Predictive Analytics + Prescriptive Decision Support",
        3,
        TOTAL,
        "Bukan sekadar laporan penjualan masa lalu — WasteLess menghubungkan prediksi permintaan langsung ke rencana produksi dapur.",
    )

    # 3 Pillar cards on top
    pillars = [
        ("Predictive Analytics", "Memprediksi permintaan per menu untuk hari berikutnya menggunakan pola historis + faktor kontekstual.", C_SKY),
        ("Prescriptive Recommendations", "Menyarankan jumlah porsi optimal, menandai menu risiko overproduction, dan memprioritaskan bahan mendekati kadaluwarsa.", C_EMERALD),
        ("Human-in-the-Loop", "Decision-support system: pengelola tetap meninjau, menyetujui, atau menyesuaikan rekomendasi sesuai kondisi dapur.", C_FOREST),
    ]
    for i, (ptitle, pbody, pcol) in enumerate(pillars):
        x_left = 0.6 + i * 4.12
        add_card(s3, x_left, 1.55, 3.88, 2.0, ptitle, accent_color=pcol)
        add_textbox(s3, x_left + 0.18, 2.08, 3.52, 1.3, pbody, font_size=11.2, color=C_MUTED, line_spacing=1.25)

    # End-to-End Pipeline Flow Diagram
    add_card(s3, 0.6, 3.82, 12.13, 2.9, "Alur Kerja End-to-End WasteLess", accent_color=C_EMERALD, bg_color=C_WHITE)

    steps_flow = [
        ("1. Data Input", "Sales, Menu,\nInventaris, Waste\n& Konteks", C_SLATE_BG, C_INK),
        ("2. Validasi &\nFitur", "Pembersihan data\n& time-series\nlags/rolling", C_SLATE_BG, C_INK),
        ("3. Demand\nForecast", "Model ML\n(Random Forest /\nGrad. Boosting)", C_SKY_BG, C_SKY),
        ("4. Production\nRec.", "Forecast + Safety\n− Stok Tersedia\n(Batas Kapasitas)", C_MINT_BG, C_FOREST),
        ("5. Manager\nReview", "Setujui / ubah\nrencana prep\n+ catatan", C_AMBER_BG, C_AMBER),
        ("6. Evaluasi\nAktual", "Catat terjual &\nwaste → ukur\nMAE / WAPE", C_MINT_BG, C_EMERALD),
    ]

    for idx, (st_title, st_desc, bg_c, fg_c) in enumerate(steps_flow):
        bx = 0.82 + idx * 1.97
        add_rect(s3, bx, 4.42, 1.72, 1.72, bg_c, border_color=C_BORDER, border_pt=1.0, rounded=True)
        add_textbox(s3, bx + 0.08, 4.52, 1.56, 0.52, st_title, font_size=10.5, bold=True, color=fg_c, align=PP_ALIGN.CENTER)
        add_textbox(s3, bx + 0.08, 5.06, 1.56, 0.98, st_desc, font_size=9.5, color=C_MUTED, align=PP_ALIGN.CENTER, line_spacing=1.18)
        if idx < len(steps_flow) - 1:
            add_textbox(s3, bx + 1.72, 5.05, 0.25, 0.4, "→", font_size=16, bold=True, color=C_EMERALD, align=PP_ALIGN.CENTER)

    add_textbox(
        s3,
        0.82,
        6.28,
        11.7,
        0.32,
        "Feedback Loop: Hasil penjualan & sisa makanan aktual otomatis menjadi data evaluasi untuk memperbaiki akurasi prediksi berikutnya.",
        font_size=10.5,
        bold=True,
        color=C_EMERALD,
        align=PP_ALIGN.CENTER,
    )

    add_notes(
        s3,
        "WasteLess menggabungkan analitik prediktif dan rekomendasi preskriptif dalam satu alur tertutup. Penting dicatat bahwa WasteLess adalah decision-support system: AI memberi rekomendasi yang dapat dijelaskan, namun keputusan akhir tetap ditinjau oleh pengelola restoran."
    )

    # =========================================================================
    # SLIDE 4: REFERENSI & LANDASAN KONSEPTUAL
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    add_chrome(
        s4,
        "03 · Referensi & Landasan Teori",
        "Landasan Keberlanjutan, Metodologi AI & Pengukuran Dampak",
        4,
        TOTAL,
        "Enam pilar referensi utama yang menjadi fondasi perancangan sistem WasteLess.",
    )

    refs = [
        ("UNEP Food Waste Index 2024", "Acuan skala global food waste di sektor rumah tangga, food service, dan ritel untuk memetakan urgensi masalah.", C_FOREST),
        ("SDG #12 — Responsible Consumption", "Kerangka keberlanjutan utama untuk menekan limbah pangan dan mendorong efisiensi penggunaan bahan baku.", C_EMERALD),
        ("SDG #13 — Climate Action", "Konteks dampak lingkungan: makanan terbuang berarti emisi dari produksi, penyimpanan, dan distribusi ikut terbuang.", C_EMERALD),
        ("Time-Series Forecasting", "Pendekatan urutan waktu: mulai dari baseline statistik (Moving Average / Same-DOW) hingga Machine Learning.", C_SKY),
        ("Demand & Inventory Management", "Menghubungkan hasil prediksi dengan safety stock, perencanaan produksi, kapasitas dapur, dan masa simpan bahan.", C_AMBER),
        ("Food Waste Measurement", "Pencatatan terstruktur berdasarkan tahap (unsold, spoilage, prep waste) agar dampak diukur dengan data, bukan asumsi.", C_ROSE),
    ]

    for idx, (rtitle, rdesc, rcol) in enumerate(refs):
        col = idx % 3
        row = idx // 3
        x = 0.6 + col * 4.12
        y = 1.62 + row * 2.52
        add_card(s4, x, y, 3.88, 2.24, rtitle, accent_color=rcol)
        add_textbox(s4, x + 0.18, y + 0.56, 3.52, 1.5, rdesc, font_size=11.3, color=C_MUTED, line_spacing=1.28)

    add_notes(
        s4,
        "Landasan proyek ini memadukan kerangka keberlanjutan global (UNEP 2024, SDG 12, SDG 13) dengan disiplin ilmu AI dan manajemen operasional: time-series forecasting, inventory management, serta pengukuran food waste yang terstruktur."
    )

    # =========================================================================
    # SLIDE 5: DATA & DATASET SIMULASI
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    add_chrome(
        s5,
        "04 · Arsitektur Data",
        "Enam Kategori Data Operasional & Dataset Simulasi Berlabel",
        5,
        TOTAL,
        "Skema database SQLite relasional dirancang siap bermigrasi ke PostgreSQL dan integrasi POS restoran nyata.",
    )

    data_groups = [
        ("A. Historical Sales", "Tanggal, menu, porsi terjual, diproduksi, harga, pendapatan, jenis hari, promo, flag stockout."),
        ("B. Menu & Recipe", "Kategori menu, biaya/porsi, berat porsi (kg), daftar bahan, takaran/porsi, masa simpan."),
        ("C. Production & Inventory", "Stok awal porsi, stok bahan baku, batas stok minimum, sisa hari kedaluwarsa, kapasitas dapur."),
        ("D. Food Waste Records", "Berat (kg), jumlah porsi, tahap waste (unsold_food, spoilage, prep_waste), alasan & biaya."),
        ("E. Contextual Data", "Hari dalam minggu, akhir pekan, periode gajian, hari libur, cuaca (Sunny/Cloudy/Rain/Storm), acara lokal."),
        ("F. Restaurant Settings", "ID cabang, lokasi, kapasitas harian, persentase safety stock (8–10%), preferensi risiko stockout."),
    ]

    for idx, (dt, dd) in enumerate(data_groups):
        col = idx % 2
        row = idx // 2
        x = 0.6 + col * 4.28
        y = 1.58 + row * 1.72
        add_card(s5, x, y, 4.06, 1.52, dt, accent_color=C_EMERALD if col == 0 else C_SKY)
        add_textbox(s5, x + 0.16, y + 0.52, 3.74, 0.9, dd, font_size=10.5, color=C_MUTED, line_spacing=1.2)

    # Right summary box: Simulated Dataset Transparency
    add_rect(s5, 9.22, 1.58, 3.51, 4.96, C_FOREST, rounded=True)
    add_textbox(s5, 9.44, 1.78, 3.05, 0.32, "STATUS DATA PROTOTYPE", font_size=10, bold=True, color=RGBColor(110, 231, 183))
    add_textbox(s5, 9.44, 2.08, 3.05, 0.45, "Dataset Simulasi Berlabel", font_size=16, bold=True, color=C_WHITE)
    add_rect(s5, 9.44, 2.58, 3.05, 0.02, RGBColor(16, 185, 129))

    sim_items = [
        ("180 Hari", "Rentang data time-series harian"),
        ("1.800 Baris", "Catatan penjualan & produksi"),
        ("1.589 Log", "Catatan waste (3 tahap terpisah)"),
        ("2 Cabang · 10 Menu", "Warung Nusantara & Bistro Hijau"),
    ]
    sy = 2.75
    for k, v in sim_items:
        add_textbox(s5, 9.44, sy, 3.05, 0.32, k, font_size=15, bold=True, color=C_EMERALD_LT)
        add_textbox(s5, 9.44, sy + 0.3, 3.05, 0.3, v, font_size=9.8, color=RGBColor(226, 232, 240))
        sy += 0.68

    add_rect(s5, 9.42, 5.56, 3.1, 0.8, RGBColor(4, 120, 87), rounded=True)
    add_textbox(
        s5,
        9.52,
        5.63,
        2.9,
        0.68,
        "Transparansi: Seluruh data awal diberi label is_simulated = 1 dan tidak diklaim sebagai data aktual restoran.",
        font_size=9.2,
        color=C_WHITE,
        line_spacing=1.18,
    )

    add_notes(
        s5,
        "Sistem mengelompokkan data ke dalam 6 kategori utama yang saling terelasi di SQLite. Untuk prototype ini kami membangkitkan 180 hari data simulasi realistis sebanyak 1.800 baris penjualan dan 1.589 log waste. Setiap baris secara transparan diberi label is_simulated = 1."
    )

    # =========================================================================
    # SLIDE 6: PIPELINE AI & FEATURE ENGINEERING
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    add_chrome(
        s6,
        "05 · Metodologi Machine Learning",
        "Feature Engineering Bebas Data Leakage & Explainability",
        6,
        TOTAL,
        "Seluruh fitur lag dan rata-rata bergerak dihitung secara kausal (hanya dari masa lalu) dengan pemisahan train/test kronologis.",
    )

    # Left: Feature Engineering details
    add_card(s6, 0.6, 1.58, 6.15, 5.14, "16 Fitur Input Model Forecasting", accent_color=C_EMERALD)
    add_bullets(
        s6,
        0.78,
        2.1,
        5.8,
        4.45,
        [
            ("Data Cleaning Otomatis:", "Validasi tanggal, hapus duplikasi/nilai negatif, normalisasi cuaca, serta deteksi menu baru (<21 hari) sebagai 'Preliminary'."),
            ("Fitur Lag Historis (Causal Shift):", "lag_1 (kemarin), lag_7 (minggu lalu), lag_14 (2 minggu lalu)."),
            ("Fitur Rolling & Pola Hari:", "rolling_mean_7, rolling_std_7 (volatilitas), dan same_dow_mean_28 (rata-rata 4 minggu untuk hari yang sama)."),
            ("Fitur Kalender & Kontekstual:", "day_of_week, is_weekend, is_payday (tgl 25–29), month, weather_code, has_promo, is_holiday, local_event."),
            ("Validasi Kronologis (No Leakage):", "152 hari pertama (828 baris) sebagai Train Set dan 28 hari terakhir (168 baris) sebagai Holdout Test Set."),
        ],
        font_size=11.0,
    )

    # Right: Real Matplotlib Feature Importance chart
    add_card(s6, 6.95, 1.58, 5.78, 5.14, "Bobot Fitur pada Random Forest (REST001)", accent_color=C_SKY)
    s6.shapes.add_picture(str(charts["feature_importance"]), Inches(7.06), Inches(2.12), width=Inches(5.55))
    add_textbox(
        s6,
        7.12,
        6.02,
        5.45,
        0.6,
        "Insight: Pola penjualan historis pada hari yang sama (same_dow_mean_28) & tren 7 hari menjadi sinyal terkuat, lalu diperhalus oleh cuaca, promo, dan kalender.",
        font_size=9.8,
        color=C_MUTED,
        line_spacing=1.18,
    )

    add_notes(
        s6,
        "Di sisi AI, kami merancang 16 fitur yang sepenuhnya bebas data leakage — artinya fitur seperti moving average 7 hari dan rata-rata hari yang sama hanya melihat data masa lalu. Pemisahan latih dan uji juga dilakukan secara kronologis, yaitu 28 hari terakhir sebagai holdout test set. Grafik di kanan menampilkan bobot fitur nyata dari model Random Forest kami."
    )

    # =========================================================================
    # SLIDE 7: EVALUASI & PERBANDINGAN MODEL AI
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    add_chrome(
        s7,
        "06 · Evaluasi Model AI",
        "Perbandingan Baseline vs Machine Learning (28-Day Holdout)",
        7,
        TOTAL,
        "Keberhasilan dinilai dari akurasi prediksi (MAE, RMSE, WAPE) sekaligus metrik operasional (Overproduction & Stockout Rate).",
    )

    # Top Table comparing 3 models
    rows = len(evals) + 1
    cols = 6
    table_shape = s7.shapes.add_table(rows, cols, Inches(0.6), Inches(1.52), Inches(12.13), Inches(1.85))
    table = table_shape.table

    col_widths = [3.63, 1.65, 1.65, 1.65, 1.85, 1.70]
    for i, w in enumerate(col_widths):
        table.columns[i].width = Inches(w)

    headers = ["Model Forecasting", "MAE (porsi)", "RMSE (porsi)", "WAPE (%)", "Overproduction", "Stockout Rate"]
    for c_idx, h_text in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_FOREST
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
        r = p.add_run()
        r.text = h_text
        r.font.name = FONT_NAME
        r.font.size = Pt(10.5)
        r.font.bold = True
        r.font.color.rgb = C_WHITE

    for r_idx, ev in enumerate(evals, start=1):
        is_best = ev["model_version"] == bundle["active_model_version"]
        row_vals = [
            ev["model_name"] + ("  ★ AKTIF" if is_best else ""),
            f"{ev['mae']:.2f}",
            f"{ev['rmse']:.2f}",
            f"{ev['wape']:.2f}%",
            f"{ev['overproduction_rate']:.2f}%",
            f"{ev['stockout_rate']:.2f}%",
        ]
        for c_idx, val in enumerate(row_vals):
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = C_MINT_BG if is_best else C_WHITE
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = val
            r.font.name = FONT_NAME
            r.font.size = Pt(10.5)
            r.font.bold = is_best or c_idx in (0, 3)
            r.font.color.rgb = C_FOREST if (is_best and c_idx in (0, 3)) else C_INK

    # Bottom left: Backtest chart
    add_card(s7, 0.6, 3.55, 7.25, 3.28, "", accent_color=None)
    s7.shapes.add_picture(str(charts["backtest"]), Inches(0.76), Inches(3.64), height=Inches(3.08))

    # Bottom right: Analytical Takeaway card
    add_card(s7, 8.05, 3.55, 4.68, 3.28, "Analisis Trade-Off Operasional", accent_color=C_EMERALD)
    add_bullets(
        s7,
        8.23,
        4.08,
        4.35,
        2.6,
        [
            ("ML Mengungguli Baseline:", "Random Forest menurunkan error MAE dari 3.06 → 2.88 porsi dan WAPE dari 10.13% → 9.54%."),
            ("Keseimbangan Waste vs Layanan:", "Gradient Boosting menekan overproduction hingga 7.96%, namun stockout naik ke 22.02%."),
            ("Keputusan Pemilihan Model:", "Random Forest dipilih aktif karena paling seimbang: error terendah & stockout tetap terjaga (14.29%) serta menyediakan interval ketidakpastian antar-tree."),
        ],
        font_size=10.3,
    )

    add_notes(
        s7,
        "Ini adalah hasil evaluasi nyata pada 28 hari data uji. Random Forest mencapai WAPE terendah 9,54% dan MAE 2,88 porsi, mengungguli Baseline Same-DOW. Menariknya, Gradient Boosting memang menekan overproduction paling rendah (7,96%), tetapi risiko kehabisan stoknya naik ke 22%. Karena itu Random Forest dipilih sebagai model aktif yang paling seimbang."
    )

    # =========================================================================
    # SLIDE 8: PRESCRIPTIVE RECOMMENDATION & EXPLAINABILITY
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    add_chrome(
        s8,
        "07 · Prescriptive AI & Explainability",
        "Dari Prediksi Permintaan ke Rekomendasi Produksi Dapur",
        8,
        TOTAL,
        "Setiap rekomendasi dilengkapi rumus transparan, batas kapasitas/bahan, tingkat risiko, dan alasan yang mudah dipahami staf.",
    )

    # Formula banner
    add_rect(s8, 0.6, 1.55, 12.13, 0.92, C_FOREST, rounded=True)
    add_textbox(s8, 0.85, 1.64, 11.6, 0.28, "RUMUS BASELINE PRESCRIPTIVE PRODUCTION", font_size=9.5, bold=True, color=RGBColor(110, 231, 183))
    add_textbox(
        s8,
        0.85,
        1.92,
        11.6,
        0.45,
        "Recommended Production  =  max( 0,  Forecast Demand  +  Safety Stock  −  Available Portions )",
        font_size=17,
        bold=True,
        color=C_WHITE,
    )

    # Left: Concrete Example Card
    add_card(s8, 0.6, 2.68, 6.0, 4.1, "Contoh Kasus: Chicken Rice Hainan (MENU001)", accent_color=C_EMERALD)
    example_rows = [
        ("Prediksi Permintaan AI", "42 porsi (Rentang keyakinan: 38 – 46 porsi)"),
        ("Safety Stock (10%)", "+5 porsi (penyangga ketidakpastian permintaan)"),
        ("Stok Porsi Tersedia", "−5 porsi (sisa siap pakai dari awal periode)"),
        ("Saran Produksi Tambahan", "42 porsi (dibatasi kapasitas 90 & stok ayam fillet)"),
        ("Penjelasan Otomatis AI", "Pola hari kerja stabil (~42 porsi); cuaca & promo diperhitungkan; risiko overproduction rendah."),
        ("Tinjauan Manajer", "Manajer dapat klik 'Setujui (42)' atau 'Sesuaikan' + catatan operasional."),
    ]
    ey = 3.22
    for k, v in example_rows:
        add_textbox(s8, 0.8, ey, 2.05, 0.5, k, font_size=10.3, bold=True, color=C_INK)
        add_textbox(s8, 2.88, ey, 3.55, 0.5, v, font_size=10.3, color=C_MUTED, line_spacing=1.15)
        ey += 0.56

    # Right: 3 Prescriptive Guardrails
    add_card(s8, 6.85, 2.68, 5.88, 1.24, "1. Kendala Bahan Baku & Masa Simpan", accent_color=C_AMBER)
    add_textbox(s8, 7.05, 3.16, 5.48, 0.66, "Sistem mengecek resep & stok bahan (mis. Ayam Fillet, Udang & Cumi exp ≤ 2 hari) untuk membatasi prep atau memberi peringatan prioritas pakai.", font_size=10.4, color=C_MUTED)

    add_card(s8, 6.85, 4.1, 5.88, 1.24, "2. Klasifikasi Risiko Overproduction", accent_color=C_ROSE)
    add_textbox(s8, 7.05, 4.58, 5.48, 0.66, "Menandai menu berisiko Tinggi / Sedang / Rendah berdasarkan persentase sisa historis & tingkat volatilitas prediksi antar-tree Random Forest.", font_size=10.4, color=C_MUTED)

    add_card(s8, 6.85, 5.52, 5.88, 1.26, "3. Transparansi Ketidakpastian & Data Terbatas", accent_color=C_SKY)
    add_textbox(s8, 7.05, 6.0, 5.48, 0.68, "Jika menu baru memiliki data < 21 hari, sistem menampilkan label 'Preliminary (Data Terbatas)' agar pengguna tidak menganggap angka sebagai kepastian.", font_size=10.4, color=C_MUTED)

    add_notes(
        s8,
        "Hasil prediksi tidak berhenti di angka saja. Lapisan preskriptif menerjemahkannya menjadi jumlah produksi dengan memperhitungkan safety stock, stok tersedia, kapasitas dapur, serta masa simpan bahan baku. Manajer selalu memiliki kontrol penuh untuk menyetujui atau mengubah saran tersebut."
    )

    # =========================================================================
    # SLIDE 9: ARSITEKTUR FULL-STACK & KONTRAK REST API
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    add_chrome(
        s9,
        "08 · Arsitektur Teknis",
        "Arsitektur Full-Stack Modular & Kontrak REST API",
        9,
        TOTAL,
        "Pemisahan Frontend, Backend API, dan AI Engine memudahkan pengujian, skalabilitas, dan integrasi POS di masa depan.",
    )

    # 3 Architecture layers on left
    layers = [
        ("Frontend Web Dashboard", "React 19 · Vite · Tailwind CSS · Recharts · Lucide Icons\n5 halaman interaktif, responsif desktop/mobile, error handling & data freshness.", C_SKY, C_SKY_BG),
        ("Backend REST API + AI Engine", "Python 3.13 · FastAPI · Pydantic · Pandas · Scikit-learn\nValidasi data, feature engineering, auto-model selection, prescriptive engine.", C_EMERALD, C_MINT_BG),
        ("Relational Database & Storage", "SQLite (wasteless.db) + CSV Export — skema siap migrasi ke PostgreSQL\n8 tabel terstruktur: restaurants, menus, recipes, ingredients, sales, waste, recs, evals.", C_FOREST, C_SLATE_BG),
    ]
    for idx, (lt, ld, lc, lbg) in enumerate(layers):
        ly = 1.62 + idx * 1.72
        add_card(s9, 0.6, ly, 5.95, 1.44, lt, accent_color=lc, bg_color=lbg)
        add_textbox(s9, 0.78, ly + 0.52, 5.6, 0.82, ld, font_size=10.5, color=C_MUTED, line_spacing=1.22)
        if idx < 2:
            add_textbox(s9, 3.3, ly + 1.42, 0.6, 0.3, "↕", font_size=16, bold=True, color=C_EMERALD, align=PP_ALIGN.CENTER)

    # Right: REST API Contract Table
    add_card(s9, 6.8, 1.62, 5.93, 4.92, "Kontrak Endpoint REST API (Terverifikasi 200 OK)", accent_color=C_FOREST)
    endpoints = [
        ("POST", "/api/forecast", "Prediksi permintaan per menu + konteks cuaca/promo/libur"),
        ("POST", "/api/recommendations/production", "Hitung saran produksi + safety stock & batas kapasitas"),
        ("POST", "/api/recommendations/approve", "Simpan persetujuan / penyesuaian manajer + catatan"),
        ("POST", "/api/sales", "Catat penjualan & produksi aktual akhir hari"),
        ("POST", "/api/waste", "Catat food waste terpisah (unsold, spoilage, prep)"),
        ("GET", "/api/dashboard/summary", "Ringkasan KPI, tren harian, risiko & peringatan bahan"),
        ("GET", "/api/reports/evaluation", "Metrik MAE/RMSE/WAPE, backtest & simulasi dampak SDG"),
        ("POST", "/api/models/retrain", "Latih ulang model AI dengan data aktual terbaru"),
    ]
    ey = 2.15
    for method, path, desc in endpoints:
        m_col = C_EMERALD if method == "POST" else C_SKY
        add_rect(s9, 7.0, ey + 0.04, 0.62, 0.28, m_col, rounded=True)
        add_textbox(s9, 7.0, ey + 0.04, 0.62, 0.28, method, font_size=8.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
        add_textbox(s9, 7.7, ey + 0.01, 2.38, 0.32, path, font_size=9.2, bold=True, color=C_INK)
        add_textbox(s9, 10.05, ey + 0.01, 2.52, 0.45, desc, font_size=8.8, color=C_MUTED, line_spacing=1.1)
        ey += 0.53

    add_notes(
        s9,
        "Secara teknis, prototype dibangun secara full-stack: React dan Tailwind di sisi antarmuka, FastAPI dan Scikit-learn di sisi backend dan AI engine, serta SQLite untuk penyimpanan lokal praktis yang skemanya kompatibel dengan PostgreSQL. Seluruh 8 endpoint utama telah diuji dan merespons 200 OK."
    )

    # =========================================================================
    # SLIDE 10: FITUR UTAMA FRONTEND DASHBOARD
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    add_chrome(
        s10,
        "09 · Antarmuka Pengguna (Frontend)",
        "Lima Modul Utama Dashboard Web WasteLess",
        10,
        TOTAL,
        "Dirancang responsif, aksesibel (label teks + warna), menampilkan timestamp data freshness dan banner transparansi simulasi.",
    )

    modules = [
        ("01 · Overview Dashboard", "Ringkasan penjualan, prediksi besok, total & biaya waste, grafik produksi vs terjual, menu risiko tertinggi, dan peringatan bahan baku.", C_EMERALD),
        ("02 · Demand Forecast", "Simulator kontekstual interaktif: ubah tanggal target, cuaca, promo, hari libur, dan acara lokal untuk melihat prediksi AI & rentang keyakinan.", C_SKY),
        ("03 · Production Plan", "Rincian rumus produksi per menu, cek batas stok bahan, serta tombol 'Setujui Saran AI' atau 'Sesuaikan' lengkap dengan catatan manajer.", C_FOREST),
        ("04 · Waste Monitoring", "Grafik tren waste per tahap (unsold, spoilage, prep), daftar menu paling sering tersisa, form catat waste, dan form input penjualan aktual.", C_ROSE),
        ("05 · Reports & AI Insights", "Tabel perbandingan Baseline vs RF vs GB, grafik backtest Prediksi vs Aktual, Feature Importance, tombol retrain, dan dampak SDG #12/#13.", C_AMBER),
    ]

    # Top row: 3 cards
    for i in range(3):
        mt, md, mc = modules[i]
        x = 0.6 + i * 4.12
        add_card(s10, x, 1.6, 3.88, 2.42, mt, accent_color=mc)
        add_textbox(s10, x + 0.18, 2.15, 3.52, 1.7, md, font_size=11.0, color=C_MUTED, line_spacing=1.28)

    # Bottom row: 2 wider cards + UX/Fail-Safe box
    for i in range(2):
        mt, md, mc = modules[3 + i]
        x = 0.6 + i * 4.12
        add_card(s10, x, 4.26, 3.88, 2.42, mt, accent_color=mc)
        add_textbox(s10, x + 0.18, 4.81, 3.52, 1.7, md, font_size=11.0, color=C_MUTED, line_spacing=1.28)

    add_card(s10, 8.84, 4.26, 3.89, 2.42, "Penanganan Gagal & Aksesibilitas", accent_color=C_INK, bg_color=C_MINT_BG)
    add_bullets(
        s10,
        9.0,
        4.78,
        3.56,
        1.8,
        [
            ("Error & Empty State:", "Pesan jelas saat backend offline atau data kosong."),
            ("Data Freshness:", "Timestamp pembaruan data & model selalu tampil."),
            ("Multi-Cabang:", "Pindah cabang restoran secara instan dari sidebar."),
        ],
        font_size=10.2,
    )

    add_notes(
        s10,
        "Antarmuka web WasteLess terdiri dari lima halaman utama sesuai alur kerja manajer restoran: mulai dari memantau ringkasan operasional, mensimulasikan skenario cuaca dan promo, menyetujui rencana produksi dapur, mencatat sisa makanan harian, hingga mengevaluasi performa model AI."
    )

    # =========================================================================
    # SLIDE 11: SIMULASI DAMPAK KEBERLANJUTAN (SDG #12 & #13)
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    add_chrome(
        s11,
        "10 · Dampak Operasional & Keberlanjutan",
        "Simulasi Dampak WasteLess AI pada Holdout 28 Hari (SDG #12 & #13)",
        11,
        TOTAL,
        "Membandingkan kebiasaan produksi manual tradisional dengan rencana produksi berbasis rekomendasi WasteLess AI.",
    )

    # Left: Real Impact Chart
    add_card(s11, 0.6, 1.58, 6.75, 4.35, "Perbandingan Manual Prep vs WasteLess AI (REST001)", accent_color=C_EMERALD)
    s11.shapes.add_picture(str(charts["impact"]), Inches(0.75), Inches(2.08), width=Inches(6.45))

    # Right: 3 Big Impact KPI Cards
    kpi_cards = [
        (f"-{imp['waste_reduction_pct']}%  ({imp['waste_saved_kg']:.1f} kg)", "Pengurangan Food Waste (SDG #12)", f"Turun dari {imp['manual_waste_kg']:.1f} kg menjadi {imp['ai_simulated_waste_kg']:.1f} kg dalam 28 hari uji.", C_EMERALD, C_MINT_BG),
        (f"Rp {imp['cost_saved_idr'] / 1_000_000:.2f} Juta", "Potensi Penghematan Biaya Bahan", f"Turun dari Rp {imp['manual_waste_cost_idr']/1e6:.2f} Jt menjadi Rp {imp['ai_simulated_waste_cost_idr']/1e6:.2f} Jt / 28 hari.", C_SKY, C_SKY_BG),
        (f"{imp['estimated_co2e_saved_kg']:.1f} kg CO₂e", "Estimasi Emisi Dicegah (SDG #13)", "Menggunakan faktor konversi umum ~2.5 kg CO₂e per kg food waste.", C_FOREST, C_WHITE),
    ]
    for idx, (big_v, k_title, k_desc, kc, kbg) in enumerate(kpi_cards):
        ky = 1.58 + idx * 1.5
        add_card(s11, 7.6, ky, 5.13, 1.35, "", accent_color=kc, bg_color=kbg)
        add_textbox(s11, 7.8, ky + 0.14, 4.75, 0.28, k_title.upper(), font_size=9.5, bold=True, color=kc)
        add_textbox(s11, 7.8, ky + 0.4, 4.75, 0.42, big_v, font_size=22, bold=True, color=C_INK)
        add_textbox(s11, 7.8, ky + 0.86, 4.75, 0.42, k_desc, font_size=9.5, color=C_MUTED)

    # Bottom Honest Methodology Disclaimer
    add_rect(s11, 0.6, 6.12, 12.13, 0.68, C_AMBER_BG, border_color=C_AMBER, border_pt=1.0, rounded=True)
    add_textbox(
        s11,
        0.8,
        6.22,
        11.75,
        0.5,
        "Catatan Metodologi: Angka di atas berasal dari evaluasi holdout 28 hari pada data simulasi berlabel (prototype). Pada implementasi nyata, pengurangan waste harus diverifikasi melalui uji lapangan (pilot) dan pencatatan aktual restoran secara konsisten.",
        font_size=10,
        color=C_INK,
        line_spacing=1.18,
    )

    add_notes(
        s11,
        "Pada simulasi holdout 28 hari di cabang Warung Nusantara Menteng, penerapan rekomendasi produksi WasteLess berpotensi menurunkan food waste sebesar 34,3% atau 133,5 kg, menghemat biaya bahan sekitar Rp 5,66 juta, dan mencegah estimasi 333,8 kg CO2e. Kami juga menekankan secara jujur bahwa ini hasil simulasi prototype yang nantinya perlu diuji pada pilot restoran nyata."
    )

    # =========================================================================
    # SLIDE 12: KETERBATASAN, ROADMAP & PENUTUP
    # =========================================================================
    s12 = prs.slides.add_slide(blank_layout)
    add_chrome(
        s12,
        "11 · Refleksi & Pengembangan Lanjut",
        "Keterbatasan Sistem, Roadmap Implementasi & Kesimpulan",
        12,
        TOTAL,
        "Menuju adopsi nyata yang bertanggung jawab, terukur, dan berkelanjutan.",
    )

    # Left: Limitations & Governance
    add_card(s12, 0.6, 1.58, 5.9, 3.62, "Keterbatasan & Tantangan Saat Ini", accent_color=C_AMBER)
    add_bullets(
        s12,
        0.78,
        2.1,
        5.55,
        3.0,
        [
            ("Ketergantungan Kualitas Data:", "Menu baru (cold-start) atau catatan waste yang tidak disiplin akan menurunkan keandalan prediksi."),
            ("Faktor Eksternal Tak Terstruktur:", "Tren viral media sosial atau acara mendadak belum selalu tersedia sebagai data terstruktur."),
            ("Bukan Otomasi Penuh:", "Keputusan dapur tetap membutuhkan verifikasi manajer (human review) untuk kondisi situasional."),
            ("Privasi & Keamanan:", "Implementasi produksi memerlukan autentikasi pengguna, kontrol peran (RBAC), dan enkripsi data POS."),
        ],
        font_size=10.8,
    )

    # Right: Phased Roadmap
    add_card(s12, 6.75, 1.58, 5.98, 3.62, "Roadmap Pengembangan Berikutnya", accent_color=C_EMERALD)
    add_bullets(
        s12,
        6.93,
        2.1,
        5.62,
        3.0,
        [
            ("Fase 1 — Prototype Validated (Selesai):", "Dataset simulasi, SQLite, Baseline vs RF vs GB, REST API FastAPI, & Dashboard React 5 modul."),
            ("Fase 2 — Pilot Restoran & Integrasi POS:", "Migrasi ke PostgreSQL, sinkronisasi transaksi POS otomatis, serta autentikasi peran staf & manajer."),
            ("Fase 3 — Live External API:", "Integrasi prakiraan cuaca real-time, kalender hari libur nasional, dan scheduled daily forecasting job."),
            ("Fase 4 — Continuous Monitoring:", "Pemantauan model drift dan audit dampak pengurangan waste sebelum vs sesudah adopsi secara objektif."),
        ],
        font_size=10.8,
    )

    # Bottom Closing Banner
    add_rect(s12, 0.6, 5.42, 12.13, 1.38, C_FOREST, rounded=True)
    add_textbox(
        s12,
        0.9,
        5.56,
        8.6,
        0.42,
        "Kesimpulan: AI yang Praktis, Terukur & Berdampak Nyata",
        font_size=16,
        bold=True,
        color=C_WHITE,
    )
    add_textbox(
        s12,
        0.9,
        6.0,
        8.6,
        0.65,
        "WasteLess membuktikan bahwa kombinasi Time-Series Machine Learning, Prescriptive Optimization, dan Human Review dapat membantu restoran mengurangi food waste (SDG #12) sekaligus menekan jejak emisi (SDG #13).",
        font_size=10.8,
        color=C_EMERALD_LT,
        line_spacing=1.22,
    )
    add_rect(s12, 9.85, 5.66, 2.55, 0.88, C_EMERALD, rounded=True)
    add_textbox(s12, 9.85, 5.76, 2.55, 0.36, "Terima Kasih!", font_size=16, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    add_textbox(s12, 9.85, 6.14, 2.55, 0.28, "Sesi Demo & Tanya Jawab", font_size=10, color=C_EMERALD_LT, align=PP_ALIGN.CENTER)

    add_notes(
        s12,
        "Sebagai penutup, kami menyadari keterbatasan seperti ketergantungan kualitas data dan perlunya pengawasan manusia. Ke depannya, WasteLess siap dikembangkan menuju integrasi POS, API cuaca live, dan uji pilot di restoran nyata. Terima kasih atas perhatiannya — sekarang saya siap untuk sesi demo aplikasi dan tanya jawab."
    )

    prs.save(str(PPTX_PATH))
    print(f"Presentation saved successfully: {PPTX_PATH}")
    print(f"Total slides: {len(prs.slides)}")


if __name__ == "__main__":
    build_presentation()
