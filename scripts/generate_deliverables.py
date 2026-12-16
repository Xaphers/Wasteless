"""
Generate the complete academic & operational deliverables for WasteLess v2:
1. deliverables/01_Instruction_Manual_WasteLess.docx
2. deliverables/02_Form_of_Contributorship_WasteLess.docx
3. deliverables/03_Laporan_Proyek_PKM-KC_WasteLess.docx
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_DIR / "deliverables"

HEX_FOREST = "14532D"
HEX_EMERALD = "059669"
HEX_SOFT_GREEN = "ECFDF5"
HEX_SOFT_ROW = "FAF9F6"
HEX_BORDER = "D4CFC3"
HEX_CODE_BG = "F4F3EE"

RGB_FOREST = RGBColor(0x14, 0x53, 0x2D)
RGB_INK = RGBColor(0x1C, 0x19, 0x17)
RGB_MUTED = RGBColor(0x57, 0x53, 0x4E)
RGB_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RGB_BLACK = RGBColor(0x00, 0x00, 0x00)


# ---------------------------------------------------------------------------
# OOXML & Styling Helpers
# ---------------------------------------------------------------------------

def set_margins(
    doc: Document,
    top_cm: float = 2.5,
    bottom_cm: float = 2.5,
    left_cm: float = 2.5,
    right_cm: float = 2.5,
) -> None:
    """Configure page margins (A4) for all sections in the document."""
    for sec in doc.sections:
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(top_cm)
        sec.bottom_margin = Cm(bottom_cm)
        sec.left_margin = Cm(left_cm)
        sec.right_margin = Cm(right_cm)


def set_cell_shading(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=90, bottom=90, left=130, right=130) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def set_table_borders(table, border_hex: str = HEX_BORDER) -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{border_hex}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def mark_row_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))
    tr_pr.append(OxmlElement("w:cantSplit"))


def mark_row_cant_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))


def add_page_number_footer(
    doc: Document,
    left_label: str,
    font_name: str = "Calibri",
    font_size: int = 9,
) -> None:
    """Add footer with left label and automatic OOXML PAGE / NUMPAGES fields."""
    for sec in doc.sections:
        footer = sec.footer
        p = footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r0 = p.add_run(f"{left_label}   |   Halaman ")
        r0.font.name = font_name
        r0.font.size = Pt(font_size)
        r0.font.color.rgb = RGB_MUTED

        for field_name, suffix in (("PAGE", " dari "), ("NUMPAGES", "")):
            fld_begin = OxmlElement("w:fldChar")
            fld_begin.set(qn("w:fldCharType"), "begin")
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = f" {field_name} "
            fld_sep = OxmlElement("w:fldChar")
            fld_sep.set(qn("w:fldCharType"), "separate")
            fld_end = OxmlElement("w:fldChar")
            fld_end.set(qn("w:fldCharType"), "end")

            run = p.add_run()
            run.font.name = font_name
            run.font.size = Pt(font_size)
            run.font.color.rgb = RGB_MUTED
            run._r.append(fld_begin)
            run._r.append(instr)
            run._r.append(fld_sep)
            run._r.append(fld_end)

            if suffix:
                rs = p.add_run(suffix)
                rs.font.name = font_name
                rs.font.size = Pt(font_size)
                rs.font.color.rgb = RGB_MUTED


def add_p(
    doc: Document,
    text: str = "",
    *,
    font_name: str = "Calibri",
    size: float = 11.0,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = RGB_INK,
    align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.LEFT,
    space_before: float = 0,
    space_after: float = 6,
    line_spacing: float = 1.15,
    first_line_cm: float = 0.0,
):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    if first_line_cm:
        pf.first_line_indent = Cm(first_line_cm)
    if text:
        r = p.add_run(text)
        r.font.name = font_name
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.color.rgb = color
    return p


def add_rich_p(
    doc: Document,
    segments: Iterable[tuple[str, bool, bool]],
    *,
    font_name: str = "Calibri",
    size: float = 11.0,
    color: RGBColor = RGB_INK,
    align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.LEFT,
    space_before: float = 0,
    space_after: float = 6,
    line_spacing: float = 1.15,
    first_line_cm: float = 0.0,
):
    """Add a paragraph built from (text, bold, italic) tuples."""
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    if first_line_cm:
        pf.first_line_indent = Cm(first_line_cm)
    for txt, is_bold, is_italic in segments:
        r = p.add_run(txt)
        r.font.name = font_name
        r.font.size = Pt(size)
        r.font.bold = is_bold
        r.font.italic = is_italic
        r.font.color.rgb = color
    return p


def add_bullet(
    doc: Document,
    lead: str,
    body: str,
    *,
    font_name: str = "Calibri",
    size: float = 10.5,
    color: RGBColor = RGB_INK,
    line_spacing: float = 1.15,
    space_after: float = 4,
):
    p = doc.add_paragraph(style="List Bullet")
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    if lead:
        r1 = p.add_run(lead)
        r1.font.name = font_name
        r1.font.size = Pt(size)
        r1.font.bold = True
        r1.font.color.rgb = color
    if body:
        r2 = p.add_run(body)
        r2.font.name = font_name
        r2.font.size = Pt(size)
        r2.font.color.rgb = color
    return p


def add_heading_bar(
    doc: Document,
    text: str,
    *,
    level: int = 1,
    academic: bool = False,
    font_name: str = "Calibri",
):
    """Add a styled section heading. academic=True uses black formal PKM styling."""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.keep_with_next = True
    if academic:
        if level == 1:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf.space_before = Pt(12)
            pf.space_after = Pt(8)
            r = p.add_run(text)
            r.font.name = "Times New Roman"
            r.font.size = Pt(13)
            r.font.bold = True
            r.font.color.rgb = RGB_BLACK
        else:
            pf.space_before = Pt(10)
            pf.space_after = Pt(4)
            r = p.add_run(text)
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)
            r.font.bold = True
            r.font.color.rgb = RGB_BLACK
    else:
        if level == 1:
            pf.space_before = Pt(14)
            pf.space_after = Pt(6)
            r = p.add_run(text)
            r.font.name = font_name
            r.font.size = Pt(13.5)
            r.font.bold = True
            r.font.color.rgb = RGB_FOREST
        else:
            pf.space_before = Pt(10)
            pf.space_after = Pt(4)
            r = p.add_run(text)
            r.font.name = font_name
            r.font.size = Pt(11.5)
            r.font.bold = True
            r.font.color.rgb = RGB_FOREST
    return p


def add_callout(
    doc: Document,
    title: str,
    body: str,
    *,
    font_name: str = "Calibri",
    size: float = 10.0,
) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, HEX_SOFT_GREEN)
    set_cell_margins(cell, top=110, bottom=110, left=180, right=150)

    tc_pr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="BBF7D0"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="BBF7D0"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="BBF7D0"/>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{HEX_EMERALD}"/>'
        f"</w:tcBorders>"
    )
    tc_pr.append(borders)
    mark_row_cant_split(tbl.rows[0])

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    rt = p.add_run(title + "\n")
    rt.font.name = font_name
    rt.font.size = Pt(size)
    rt.font.bold = True
    rt.font.color.rgb = RGB_FOREST
    rb = p.add_run(body)
    rb.font.name = font_name
    rb.font.size = Pt(size)
    rb.font.color.rgb = RGB_INK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_code_block(doc: Document, code_lines: list[str]) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, HEX_CODE_BG)
    set_cell_margins(cell, top=90, bottom=90, left=140, right=140)
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>'
        f'<w:left w:val="single" w:sz="12" w:space="0" w:color="{HEX_FOREST}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>'
        f"</w:tcBorders>"
    )
    tc_pr.append(borders)
    mark_row_cant_split(tbl.rows[0])

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.12
    r = p.add_run("\n".join(code_lines))
    r.font.name = "Consolas"
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGB_INK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    *,
    col_widths_cm: list[float] | None = None,
    font_name: str = "Calibri",
    font_size: float = 9.5,
    header_bg: str = HEX_FOREST,
    right_align_cols: set[int] | None = None,
    center_align_cols: set[int] | None = None,
) -> None:
    right_align_cols = right_align_cols or set()
    center_align_cols = center_align_cols or set()

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, HEX_BORDER)

    # Header row
    hdr_row = tbl.rows[0]
    mark_row_header(hdr_row)
    for j, title in enumerate(headers):
        cell = hdr_row.cells[j]
        if col_widths_cm:
            cell.width = Cm(col_widths_cm[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, header_bg)
        set_cell_margins(cell, top=95, bottom=95, left=110, right=110)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.alignment = (
            WD_ALIGN_PARAGRAPH.CENTER
            if j in center_align_cols
            else WD_ALIGN_PARAGRAPH.RIGHT
            if j in right_align_cols
            else WD_ALIGN_PARAGRAPH.LEFT
        )
        r = p.add_run(title)
        r.font.name = font_name
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = RGB_WHITE

    # Data rows
    for i, row_vals in enumerate(rows):
        row = tbl.rows[i + 1]
        mark_row_cant_split(row)
        bg = HEX_SOFT_ROW if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row_vals):
            cell = row.cells[j]
            if col_widths_cm:
                cell.width = Cm(col_widths_cm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=80, bottom=80, left=110, right=110)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            p.alignment = (
                WD_ALIGN_PARAGRAPH.CENTER
                if j in center_align_cols
                else WD_ALIGN_PARAGRAPH.RIGHT
                if j in right_align_cols
                else WD_ALIGN_PARAGRAPH.LEFT
            )
            r = p.add_run(str(val))
            r.font.name = font_name
            r.font.size = Pt(font_size)
            r.font.color.rgb = RGB_INK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(5)


# ---------------------------------------------------------------------------
# Document 1: Instruction Manual
# ---------------------------------------------------------------------------

def build_instruction_manual(out_path: Path) -> None:
    doc = Document()
    set_margins(doc, top_cm=2.2, bottom_cm=2.2, left_cm=2.2, right_cm=2.2)
    add_page_number_footer(doc, "WasteLess v2 — Instruction Manual")

    # Header Banner
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bcell = banner.cell(0, 0)
    set_cell_shading(bcell, HEX_FOREST)
    set_cell_margins(bcell, top=220, bottom=220, left=240, right=240)
    bp = bcell.paragraphs[0]
    bp.paragraph_format.space_after = Pt(4)
    r_tag = bp.add_run("PANDUAN INSTALASI & PENGGUNAAN APLIKASI (INSTRUCTION MANUAL)\n")
    r_tag.font.name = "Calibri"
    r_tag.font.size = Pt(9.5)
    r_tag.font.bold = True
    r_tag.font.color.rgb = RGBColor(0xA7, 0xF3, 0xD0)
    r_title = bp.add_run("WasteLess v2 — Asisten Dapur & Prediksi Food Waste Berbasis AI\n")
    r_title.font.name = "Calibri"
    r_title.font.size = Pt(18)
    r_title.font.bold = True
    r_title.font.color.rgb = RGB_WHITE
    r_sub = bp.add_run(
        "Versi 2.0  ·  FastAPI + SQLite + Ensemble Machine Learning (Random Forest & Gradient Boosting)  ·  SDG #12 & #13"
    )
    r_sub.font.name = "Calibri"
    r_sub.font.size = Pt(10)
    r_sub.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    add_p(doc, "", space_after=4)
    add_callout(
        doc,
        "Catatan Transparansi Data Simulasi",
        "Dataset awal pada MVP WasteLess (180 hari, 1.800 baris catatan penjualan untuk 2 cabang restoran: "
        "Warung Nusantara Menteng [REST001] dan Bistro Hijau Kemang [REST002]) adalah data simulasi berlabel "
        "(is_simulated = 1) di SQLite (data/wasteless.db) dan CSV (data/simulated_restaurant_data.csv). "
        "Pengguna dapat langsung mencatat penjualan maupun limbah baru di aplikasi sebagai feedback loop nyata.",
    )

    add_heading_bar(doc, "1. Ringkasan Arsitektur & Struktur Proyek")
    add_p(
        doc,
        "WasteLess v2 dirancang dengan arsitektur dual-UI agar mudah dijalankan baik untuk demo cepat 1-terminal "
        "maupun pengembangan frontend modern:",
    )
    add_styled_table(
        doc,
        ["Lokasi File / Folder", "Fungsi Utama"],
        [
            ["backend/app/main.py", "Server REST API FastAPI, penyaji Zero-Build Web UI (/), dan endpoint produksi/evaluasi."],
            ["backend/app/ml_engine.py", "Mesin ML dual-backend (scikit-learn atau Pure-Python CART RF + GB), Auto-Tune, dan optimasi FEFO."],
            ["backend/app/database.py & seed_data.py", "Skema 7 tabel SQLite serta generator dataset simulasi 180 hari berlabel."],
            ["backend/static/", "Zero-Build Static Web Dashboard (index.html, styles.css, app.js) — langsung aktif di port 8000."],
            ["frontend/src/", "Aplikasi React + Vite + Tailwind + Recharts (opsional dev mode pada port 5173)."],
            ["data/", "Penyimpanan SQLite (wasteless.db) dan ekspor dataset (simulated_restaurant_data.csv)."],
            ["start-wasteless.bat / .sh", "Skrip peluncuran otomatis 1-klik untuk Windows maupun macOS/Linux."],
        ],
        col_widths_cm=[5.8, 10.8],
    )

    add_heading_bar(doc, "2. Prasyarat Sistem")
    add_bullet(doc, "Sistem Operasi: ", "Windows 10/11, macOS, atau Linux.")
    add_bullet(doc, "Python: ", "Versi 3.10 atau lebih baru (disarankan Python 3.12).")
    add_bullet(doc, "Browser Modern: ", "Google Chrome, Microsoft Edge, Firefox, atau Safari.")
    add_bullet(doc, "Opsional (hanya untuk mode dev React): ", "Node.js 18+ dan npm.")

    add_heading_bar(doc, "3. Cara Instalasi & Menjalankan Aplikasi")
    add_heading_bar(doc, "Opsi A — Peluncuran 1-Klik (Paling Cepat)", level=2)
    add_bullet(doc, "Windows: ", "Klik dua kali file start-wasteless.bat di folder utama WasteLess.")
    add_bullet(doc, "macOS / Linux: ", "Jalankan perintah chmod +x start-wasteless.sh && ./start-wasteless.sh.")
    add_p(
        doc,
        "Skrip ini otomatis membuat virtual environment (.venv), menginstal dependensi backend, menginisialisasi "
        "database, melatih model awal, lalu membuka http://127.0.0.1:8000.",
    )

    add_heading_bar(doc, "Opsi B — Menjalankan Backend + Web Dashboard via Terminal", level=2)
    add_code_block(
        doc,
        [
            "# Windows (PowerShell / CMD)",
            "cd backend",
            "python -m venv .venv",
            ".venv\\Scripts\\activate",
            "pip install -r requirements.txt",
            "python -m uvicorn app.main:app --host 127.0.0.1 --port 8000",
        ],
    )
    add_code_block(
        doc,
        [
            "# macOS / Linux",
            "cd backend",
            "python3 -m venv .venv",
            "source .venv/bin/activate",
            "pip install -r requirements.txt",
            "python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000",
        ],
    )
    add_p(
        doc,
        "Setelah server menyala, buka http://127.0.0.1:8000 di browser untuk mengakses dashboard, atau "
        "http://127.0.0.1:8000/docs untuk dokumentasi interaktif Swagger API.",
    )

    add_heading_bar(doc, "Opsi C — Mode Pengembangan React + Vite (Opsional, Terminal ke-2)", level=2)
    add_code_block(
        doc,
        [
            "cd frontend",
            "npm install",
            "npm run dev",
        ],
    )
    add_p(doc, "Akses antarmuka React pada http://localhost:5173 selama backend port 8000 tetap berjalan.")

    add_heading_bar(doc, "4. Panduan Penggunaan 5 Tab Dashboard")
    add_p(
        doc,
        "Di panel kiri (Sidebar), pilih Cabang Restoran (REST001 atau REST002) dan Tanggal Rencana Masak, "
        "lalu ikuti alur operasional harian melalui 5 tab berikut:",
    )

    add_heading_bar(doc, "Tab 1 — Ringkasan (Overview)", level=2)
    add_bullet(doc, "Alur Kerja Harian 4 Langkah: ", "Kartu pintas yang dapat diklik untuk langsung berpindah antar tahap kerja harian.")
    add_bullet(doc, "Quick-Switch Kebijakan Safety Stock: ", "Pilih mode Hemat Limbah (6%), Seimbang (10%), atau Anti Habis (15%) di pojok kanan atas sesuai prioritas restoran.")
    add_bullet(doc, "KPI & Grafik 30 Hari: ", "Menampilkan total penjualan, prediksi besok, total food waste (kg & Rp), potensi penghematan AI (SDG #12 & #13), daftar Menu Berisiko Sisa Tinggi, dan Prioritas Bahan Baku (FEFO).")

    add_heading_bar(doc, "Tab 2 — Prediksi Permintaan (Forecast & Simulator What-If)", level=2)
    add_bullet(doc, "Simulator Skenario Cepat: ", "Klik preset Hari Kerja Normal, Hari Hujan Deras, Diskon/Promo Aktif, atau Libur & Acara Lokal, atau ubah parameter cuaca/promo/libur secara manual.")
    add_bullet(doc, "Proyeksi 7 Hari ke Depan: ", "Klik salah satu kartu tanggal pada strip 7 hari untuk melihat rencana produksi hari tersebut.")
    add_bullet(doc, "Transparansi Faktor & Cold-Start: ", "Setiap menu menampilkan rentang prediksi, tingkat keyakinan, dan alasan prediksi. Gunakan '+ Tambah Menu Baru' untuk menguji menu baru (<21 hari data) yang otomatis ditandai 'Estimasi Awal (Data Terbatas)'.")

    add_heading_bar(doc, "Tab 3 — Rencana Masak (Human-in-the-Loop & FEFO)", level=2)
    add_bullet(
        doc,
        "Rumus Transparan Tanpa Selisih Pembulatan: ",
        "Setiap kartu menu menampilkan strip grid 4 kotak: Prediksi AI + Safety (X%) − Stok Awal = Saran Masak. "
        "Jika produksi dibatasi kapasitas harian dapur atau stok bahan baku, keterangan batas muncul otomatis di bawah strip rumus.",
    )
    add_bullet(doc, "Kontrol Manajer/Chef: ", "Gunakan tombol stepper − / + untuk menyesuaikan jumlah porsi, tambahkan catatan dapur opsional, lalu klik Setujui / Simpan Penyesuaian, atau klik 'Setujui Semua Saran AI' untuk persetujuan massal.")
    add_bullet(doc, "Checklist WhatsApp & Tabel FEFO: ", "Klik 'Salin Checklist Dapur' atau 'Cetak' untuk dibagikan ke tim dapur, serta periksa tabel Kebutuhan Total Bahan Baku untuk memprioritaskan bahan yang hampir kadaluwarsa (sisa umur <= 2 hari).")

    add_heading_bar(doc, "Tab 4 — Pantau Limbah & Input Penjualan Harian", level=2)
    add_bullet(doc, "Catat Limbah (Quick-Tap): ", "Pilih menu, tahap limbah (Tidak Terjual, Bahan Rusak/Expired, Sisa Persiapan), dan tombol cepat (1 porsi, 2 porsi, 5 porsi, 0.5 kg, 1 kg) dengan preview langsung estimasi berat, biaya Rp, dan emisi CO2e.")
    add_bullet(doc, "Input Penjualan Aktual: ", "Catat total diproduksi vs aktual terjual di akhir hari; centang opsi 'Latih ulang model AI otomatis' agar feedback loop langsung memperbarui model.")
    add_bullet(doc, "Ekspor CSV: ", "Unduh laporan penjualan dan limbah kapan saja melalui tombol Unduh CSV di kanan atas.")

    add_heading_bar(doc, "Tab 5 — Studio Model AI", level=2)
    add_bullet(doc, "Auto-Tune Hyperparameter (Bebas Data Leakage): ", "Klik 'Jalankan Auto-Tune' untuk mengevaluasi 4 profil konfigurasi × 3 kandidat ML pada validasi internal kronologis sebelum pengujian holdout 28 hari.")
    add_bullet(doc, "Pelatihan Kustom & Evaluasi: ", "Atur jumlah pohon Random Forest, kedalaman pohon, dan learning rate Gradient Boosting, lalu bandingkan MAE, RMSE, WAPE, Overproduction Rate, Stockout Rate, Feature Importance, dan grafik Backtest 28 Hari.")

    add_heading_bar(doc, "5. Referensi Singkat Endpoint REST API")
    add_styled_table(
        doc,
        ["Method & Endpoint", "Kegunaan"],
        [
            ["GET /api/health", "Memeriksa status layanan backend dan engine ML aktif (pure-python-ml / scikit-learn)."],
            ["GET /api/recommendations/daily", "Mengambil prediksi permintaan harian, safety stock, dan saran masak seluruh menu cabang."],
            ["POST /api/recommendations/production", "Menghitung rekomendasi produksi satu menu secara preskriptif."],
            ["POST /api/recommendations/approve(-all)", "Menyimpan persetujuan/penyesuaian porsi oleh manajer atau persetujuan massal."],
            ["GET /api/recommendations/ingredients", "Menghitung kebutuhan total bahan baku harian beserta peringatan FEFO."],
            ["POST /api/sales  &  POST /api/waste", "Mencatat realisasi penjualan harian dan insiden food waste berdasarkan tahap."],
            ["POST /api/models/tune  &  /train", "Menjalankan Auto-Tune hyperparameter bebas kebocoran atau pelatihan model kustom."],
        ],
        col_widths_cm=[6.5, 10.1],
    )

    add_heading_bar(doc, "6. Reset Data & Pemecahan Masalah (Troubleshooting)")
    add_styled_table(
        doc,
        ["Masalah", "Penyebab & Solusi"],
        [
            [
                "Error [Errno 10048] saat menjalankan uvicorn",
                "Port 8000 sudah dipakai proses lain. Tutup terminal uvicorn sebelumnya atau jalankan di PowerShell: Get-NetTCPConnection -LocalPort 8000 | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }.",
            ],
            [
                "Tampilan UI tidak berubah setelah update file",
                "Cache browser masih menyimpan CSS/JS lama. Tekan Ctrl + Shift + R (hard refresh) pada halaman http://127.0.0.1:8000.",
            ],
            [
                "Ingin mereset data simulasi ke kondisi awal",
                "Jalankan di folder backend: python -m app.seed_data (atau hapus data/wasteless.db lalu restart server).",
            ],
            [
                "Gagal terhubung dari React dev server (port 5173)",
                "Pastikan backend FastAPI di port 8000 sudah berjalan dan mengembalikan status 'ok' di /api/health.",
            ],
        ],
        col_widths_cm=[5.6, 11.0],
    )

    doc.save(out_path)


# ---------------------------------------------------------------------------
# Document 2: Form of Contributorship
# ---------------------------------------------------------------------------

def build_contributorship_form(out_path: Path) -> None:
    doc = Document()
    set_margins(doc, top_cm=2.2, bottom_cm=2.2, left_cm=2.2, right_cm=2.2)
    add_page_number_footer(doc, "WasteLess v2 — Form of Contributorship")

    add_p(
        doc,
        "FORM OF CONTRIBUTORSHIP (FORMULIR KONTRIBUSI ANGGOTA KELOMPOK)",
        size=14,
        bold=True,
        color=RGB_FOREST,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=2,
    )
    add_p(
        doc,
        "Proyek Mata Kuliah Artificial Intelligence — Pengembangan MVP Aplikasi Berbasis SDG",
        size=10.5,
        italic=True,
        color=RGB_MUTED,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=10,
    )

    add_styled_table(
        doc,
        ["Identitas Proyek", "Keterangan"],
        [
            ["Judul Aplikasi / Proyek", "WasteLess: Asisten Prediksi Permintaan & Optimasi Produksi Dapur Restoran Berbasis Ensemble Machine Learning"],
            ["Topik SDG", "SDG #12 (Responsible Consumption and Production) & SDG #13 (Climate Action)"],
            ["Permasalahan yang Dipilih", "Pengelolaan limbah pangan (food waste) dan inefisiensi perencanaan produksi / inventaris pada industri layanan pangan lokal"],
            ["Mata Kuliah / Kelas", "Artificial Intelligence — [Isi Kode/Nama Kelas]"],
            ["Dosen Pengampu", "[Isi Nama & Gelar Dosen Pengampu]"],
            ["Perguruan Tinggi / Prodi", "[Isi Nama Perguruan Tinggi & Program Studi]"],
            ["Tanggal Pengisian", "16 Desember 2026"],
        ],
        col_widths_cm=[5.4, 11.2],
    )

    add_callout(
        doc,
        "Catatan Pengisian Nama Anggota (3–5 Orang)",
        "Formulir ini disiapkan untuk kelompok beranggotakan 4 orang (sesuai ketentuan 3–5 mahasiswa). "
        "Silakan isi placeholder [Nama / NIM Anggota] sesuai daftar anggota kelompok Anda. Jika kelompok terdiri "
        "dari 3 orang, gabungkan baris Anggota 4 ke anggota terkait; jika 5 orang, tambahkan 1 baris anggota baru "
        "dengan memastikan total persentase tetap 100%.",
    )

    add_heading_bar(doc, "1. Daftar Anggota Kelompok & Ringkasan Persentase Kontribusi")
    add_styled_table(
        doc,
        ["No", "Nama Lengkap", "NIM", "Peran Utama dalam Proyek", "Kontribusi"],
        [
            ["1", "[Nama Anggota 1 — Ketua]", "[NIM 1]", "Project Lead & AI/ML Engineer (Forecasting & Tuning)", "25%"],
            ["2", "[Nama Anggota 2]", "[NIM 2]", "Backend & Data Engineer (FastAPI, SQLite, Simulasi)", "25%"],
            ["3", "[Nama Anggota 3]", "[NIM 3]", "Frontend & UI/UX Engineer (Static UI & React)", "25%"],
            ["4", "[Nama Anggota 4]", "[NIM 4]", "QA Tester, Literature Research & Technical Writer", "25%"],
            ["", "TOTAL KONTRIBUSI KELOMPOK", "", "Seluruh komponen pengembangan MVP & dokumen luaran", "100%"],
        ],
        col_widths_cm=[1.0, 4.3, 2.7, 6.4, 2.2],
        center_align_cols={0, 4},
    )

    add_heading_bar(doc, "2. Rincian Detail Kontribusi Setiap Anggota")
    add_styled_table(
        doc,
        ["Anggota & Peran", "Rincian Tugas Teknis & Kontribusi Spesifik", "Bukti / Modul Output"],
        [
            [
                "Anggota 1\n[Nama Anggota 1]\n(Project Lead & AI/ML Engineer)",
                "• Merumuskan desain komputasional prediksi permintaan menu harian.\n"
                "• Mengimplementasikan pipeline feature engineering kausal 16 fitur (lag_1, lag_7, lag_14, rolling_mean_7, same_dow_mean_28, fitur kalender & konteks) bebas data leakage.\n"
                "• Mengembangkan dual-backend ML engine (scikit-learn + Pure-Python CART Random Forest, Gradient Boosting, dan Hybrid Ensemble).\n"
                "• Merancang algoritma nested chronological Auto-Tune serta formula pembulatan konsisten Prediksi + Safety Stock − Stok Awal.\n"
                "• Mengoordinasikan timeline kelompok dan menyusun skrip generate_ppt.py.",
                "backend/app/ml_engine.py\nscripts/generate_ppt.py",
            ],
            [
                "Anggota 2\n[Nama Anggota 2]\n(Backend & Data Engineer)",
                "• Merancang skema 7 tabel SQLite (restaurants, menus, ingredients, recipes, sales_records, food_waste_records, production_recommendations, model_evaluations, training_runs).\n"
                "• Membangun generator dataset simulasi berlabel 180 hari (1.800 baris penjualan) untuk 2 cabang restoran beserta resep bahan baku.\n"
                "• Mengimplementasikan seluruh endpoint REST API FastAPI, validasi Pydantic, ekspor CSV, dan middleware no-cache aset statis.\n"
                "• Mengimplementasikan agregasi kebutuhan bahan baku FEFO dan alur approval human-in-the-loop di backend.",
                "backend/app/database.py\nbackend/app/seed_data.py\nbackend/app/schemas.py\nbackend/app/main.py\ndata/wasteless.db",
            ],
            [
                "Anggota 3\n[Nama Anggota 3]\n(Frontend & UI/UX Engineer)",
                "• Merancang dan membangun Zero-Build Web Dashboard 5 tab (Ringkasan, Prediksi Permintaan, Rencana Masak, Pantau Limbah, Studio Model AI) beserta grafik SVG interaktif.\n"
                "• Membangun versi React + Vite + Tailwind + Recharts untuk arsitektur SPA modern.\n"
                "• Merapikan tata letak tab Rencana Masak: strip rumus CSS Grid 7 kolom (2×2 di mobile), operator lingkaran, kotak hasil hijau, stepper porsi sejajar, dan dropdown cabang ringkas.\n"
                "• Mengimplementasikan simulator skenario What-If, checklist WhatsApp, dan pencatatan limbah Quick-Tap.",
                "backend/static/index.html\nbackend/static/styles.css\nbackend/static/app.js\nfrontend/src/*",
            ],
            [
                "Anggota 4\n[Nama Anggota 4]\n(QA, Riset Literatur & Technical Writer)",
                "• Melakukan kajian literatur dari sumber tepercaya tahun 2021–2024 (Bappenas 2021, Crippa et al. 2021, Zhu et al. 2023, Panda & Mohanty 2023, Chae et al. 2024, Rodrigues et al. 2024, UNEP & WRAP 2024).\n"
                "• Melakukan pengujian verifikasi API (/api/recommendations/daily, /production), syntax check JS/Python, dan uji sensitivitas safety stock.\n"
                "• Menyusun Laporan Proyek format PKM-KC, Instruction Manual, Form of Contributorship, dan materi presentasi.",
                "deliverables/01_Instruction_Manual_WasteLess.docx\ndeliverables/02_Form_of_Contributorship_WasteLess.docx\ndeliverables/03_Laporan_Proyek_PKM-KC_WasteLess.docx\nPPT Wasteless.pptx",
            ],
        ],
        col_widths_cm=[3.8, 8.6, 4.2],
    )

    add_heading_bar(doc, "3. Matriks Kontribusi per Tahap Pengembangan")
    add_styled_table(
        doc,
        ["Tahap Pengembangan", "Anggota 1", "Anggota 2", "Anggota 3", "Anggota 4"],
        [
            ["Identifikasi Masalah & Desain Komputasional", "Utama", "Pendukung", "Pendukung", "Utama"],
            ["Basis Data, Simulasi Data & REST API", "Pendukung", "Utama", "—", "Pendukung"],
            ["Pemodelan AI, Tuning & Evaluasi Holdout", "Utama", "Pendukung", "—", "Pendukung"],
            ["Antarmuka Web Dashboard (Static UI & React)", "—", "Pendukung", "Utama", "Pendukung"],
            ["Pengujian Fungsional, Rumus & Verifikasi API", "Pendukung", "Pendukung", "Pendukung", "Utama"],
            ["Laporan PKM-KC, Manual & Slide Presentasi", "Pendukung", "Pendukung", "Pendukung", "Utama"],
        ],
        col_widths_cm=[6.6, 2.5, 2.5, 2.5, 2.5],
        center_align_cols={1, 2, 3, 4},
    )

    add_heading_bar(doc, "4. Pernyataan Kesepakatan dan Tanda Tangan Seluruh Anggota")
    add_p(
        doc,
        "Dengan menandatangani formulir ini, seluruh anggota kelompok menyatakan telah membaca, memeriksa, "
        "dan menyetujui pembagian peran, rincian tugas, serta persentase kontribusi yang tercantum di atas "
        "secara adil dan jujur sesuai kontribusi nyata selama pengembangan proyek WasteLess.",
        space_after=8,
    )

    add_styled_table(
        doc,
        ["No", "Nama Lengkap & NIM", "Peran", "Tanggal", "Tanda Tangan"],
        [
            ["1", "[Nama Anggota 1]\nNIM: [NIM 1]", "Project Lead & AI/ML", "16/12/2026", "\n\n( __________________ )"],
            ["2", "[Nama Anggota 2]\nNIM: [NIM 2]", "Backend & Data", "16/12/2026", "\n\n( __________________ )"],
            ["3", "[Nama Anggota 3]\nNIM: [NIM 3]", "Frontend & UI/UX", "16/12/2026", "\n\n( __________________ )"],
            ["4", "[Nama Anggota 4]\nNIM: [NIM 4]", "QA & Technical Writer", "16/12/2026", "\n\n( __________________ )"],
        ],
        col_widths_cm=[1.0, 4.6, 3.2, 2.6, 5.2],
        center_align_cols={0, 3, 4},
    )

    doc.save(out_path)


# ---------------------------------------------------------------------------
# Document 3: PKM-KC Project Report
# ---------------------------------------------------------------------------

def build_pkm_report(out_path: Path) -> None:
    doc = Document()
    # PKM-KC standard margins: Left 4 cm, Top/Right/Bottom 3 cm
    set_margins(doc, top_cm=3.0, bottom_cm=3.0, left_cm=4.0, right_cm=3.0)
    add_page_number_footer(doc, "Laporan Proyek PKM-KC — WasteLess AI", font_name="Times New Roman", font_size=10)

    # Set default Normal style to Times New Roman 12pt
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)

    # ---------------- COVER PAGE ----------------
    add_p(
        doc,
        "LAPORAN PROYEK KARYA CIPTA (FORMAT PROPOSAL PKM-KC)",
        font_name="Times New Roman",
        size=13,
        bold=True,
        color=RGB_BLACK,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=12,
        space_after=4,
    )
    add_p(
        doc,
        "PROYEK AKHIR MATA KULIAH ARTIFICIAL INTELLIGENCE",
        font_name="Times New Roman",
        size=11.5,
        bold=True,
        color=RGB_MUTED,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=24,
    )
    add_p(
        doc,
        "WASTELESS: SISTEM PREDIKSI PERMINTAAN DAN OPTIMASI PRODUKSI DAPUR RESTORAN "
        "BERBASIS ENSEMBLE MACHINE LEARNING UNTUK PENGURANGAN FOOD WASTE (SDG #12 & #13)",
        font_name="Times New Roman",
        size=14,
        bold=True,
        color=RGB_BLACK,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=24,
        line_spacing=1.35,
    )
    add_p(
        doc,
        "Bidang Fokus: SDG #12 (Responsible Consumption and Production) & SDG #13 (Climate Action)",
        font_name="Times New Roman",
        size=11.5,
        italic=True,
        color=RGB_FOREST,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=28,
    )

    add_p(
        doc,
        "Disusun Oleh:",
        font_name="Times New Roman",
        size=12,
        bold=True,
        color=RGB_BLACK,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=6,
    )
    for idx, role in enumerate(
        (
            "[Nama Anggota 1]  —  NIM [NIM 1]  (Ketua / AI & ML Engineer)",
            "[Nama Anggota 2]  —  NIM [NIM 2]  (Backend & Data Engineer)",
            "[Nama Anggota 3]  —  NIM [NIM 3]  (Frontend & UI/UX Engineer)",
            "[Nama Anggota 4]  —  NIM [NIM 4]  (QA, Riset Literatur & Penulis Laporan)",
        ),
        start=1,
    ):
        add_p(
            doc,
            f"{idx}. {role}",
            font_name="Times New Roman",
            size=11.5,
            color=RGB_BLACK,
            align=WD_ALIGN_PARAGRAPH.CENTER,
            space_after=3,
        )

    add_p(
        doc,
        "\nDosen Pendamping / Pengampu:\n[Nama & Gelar Dosen Pengampu]",
        font_name="Times New Roman",
        size=12,
        bold=True,
        color=RGB_BLACK,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=24,
        space_after=32,
    )

    add_p(
        doc,
        "PROGRAM STUDI [NAMA PROGRAM STUDI]\n"
        "[NAMA FAKULTAS]\n"
        "[NAMA PERGURUAN TINGGI]\n"
        "2026",
        font_name="Times New Roman",
        size=12,
        bold=True,
        color=RGB_BLACK,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=0,
        line_spacing=1.25,
    )

    doc.add_page_break()

    # ---------------- DAFTAR ISI & RINGKASAN ----------------
    add_heading_bar(doc, "DAFTAR ISI", level=1, academic=True)
    toc_rows = [
        ["RINGKASAN EKSEKUTIF", "ii"],
        ["BAB 1. PENDAHULUAN (Latar Belakang, Rumusan Masalah, Tujuan, Manfaat, Luaran)", "1"],
        ["BAB 2. TINJAUAN PUSTAKA", "3"],
        ["BAB 3. TAHAP PELAKSANAAN DAN SOLUSI KOMPUTASIONAL (Proposed Solution)", "5"],
        ["BAB 4. HASIL DAN PEMBAHASAN (Results and Discussion)", "8"],
        ["BAB 5. BIAYA, JADWAL KEGIATAN, KESIMPULAN, DAN SARAN", "12"],
        ["DAFTAR PUSTAKA", "14"],
        ["LAMPIRAN — BIODATA SINGKAT TIM PENGUSUL", "15"],
    ]
    add_styled_table(
        doc,
        ["Bagian Laporan", "Halaman (Estimasi)"],
        toc_rows,
        col_widths_cm=[11.2, 2.8],
        font_name="Times New Roman",
        font_size=10.5,
        center_align_cols={1},
    )

    add_heading_bar(doc, "RINGKASAN EKSEKUTIF", level=1, academic=True)
    add_p(
        doc,
        "Limbah pangan (food waste) merupakan tantangan multidimensional yang berdampak pada ketahanan ekonomi, "
        "efisiensi rantai pasok layanan makanan, dan emisi gas rumah kaca. Di Indonesia, kajian Kementerian PPN/Bappenas "
        "(2021) mencatat timbulan food loss and waste sebesar 23–48 juta ton per tahun dengan kerugian ekonomi mencapai "
        "Rp213–551 triliun per tahun. Pada tingkat operasional restoran, pemborosan paling sering dipicu oleh perencanaan "
        "volume produksi harian yang masih mengandalkan perkiraan manual tanpa memperhitungkan variasi hari, cuaca, promo, "
        "maupun stok bahan baku yang mendekati kedaluwarsa.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )
    add_p(
        doc,
        "Proyek WasteLess merancang dan membangun Minimum Viable Product (MVP) aplikasi web berbasis kecerdasan buatan "
        "untuk mendukung Sustainable Development Goals (SDG) #12 (Responsible Consumption and Production) dan SDG #13 "
        "(Climate Action). Sistem menggabungkan rekayasa 16 fitur kausal bebas kebocoran data (data leakage) dengan "
        "perbandingan 4 model prediksi (Baseline Same-Day-of-Week, Random Forest Regressor, Gradient Boosting Regressor, "
        "dan Hybrid Ensemble), optimasi hyperparameter kronologis otomatis (Auto-Tune), serta modul optimasi preskriptif "
        "produksi dapur yang transparan (Prediksi AI + Safety Stock − Stok Awal) dan prioritas bahan baku FEFO (First-Expired First-Out).",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )
    add_p(
        doc,
        "Evaluasi kronologis pada dataset simulasi berlabel 180 hari (1.800 baris penjualan untuk dua cabang restoran) "
        "menunjukkan bahwa model aktif menghasilkan Weighted Absolute Percentage Error (WAPE) sebesar 8,30% pada cabang "
        "Warung Nusantara Menteng (Hybrid Ensemble) dan 7,92% pada cabang Bistro Hijau Kemang (Random Forest), melampaui "
        "baseline moving average. Pada simulasi dampak 28 hari, kebijakan safety stock adaptif 8% pada REST002 menurunkan "
        "food waste sebesar 21,4% (33,55 kg, penghematan Rp2.892.000, dan reduksi 83,88 kg CO2e), sementara skenario "
        "Hemat Limbah 6% pada REST001 mampu menekan limbah hingga 43,1% (146,40 kg, Rp6.149.000, dan 366,00 kg CO2e).",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    doc.add_page_break()

    # ---------------- BAB 1 ----------------
    add_heading_bar(doc, "BAB 1. PENDAHULUAN", level=1, academic=True)

    add_heading_bar(doc, "1.1 Latar Belakang Masalah (Background of Problem)", level=2, academic=True)
    add_p(
        doc,
        "Pemborosan pangan di sektor layanan makanan dan industri kuliner menjadi salah satu sumber tekanan terbesar "
        "terhadap keberlanjutan lingkungan serta efisiensi rantai pasok. Menurut UNEP dan WRAP dalam Food Waste Index "
        "Report 2024, dunia menghasilkan 1,05 miliar ton food waste pada tahun 2022—setara 19% pangan yang tersedia bagi "
        "konsumen—dengan sektor food service (restoran, hotel, dan katering) menyumbang 290 juta ton atau sekitar 28% "
        "dari total limbah pangan global (UNEP & WRAP, 2024). Secara ekologis, sistem pangan global menyumbang sekitar "
        "sepertiga (34%, ~18 miliar ton CO2e/tahun) total emisi gas rumah kaca antropogenik (Crippa et al., 2021), dan "
        "studi siklus hidup cradle-to-grave menunjukkan bahwa emisi dari food loss and waste merepresentasikan sekitar "
        "separuh dari total emisi gas rumah kaca sistem pangan (Zhu et al., 2023).",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )
    add_p(
        doc,
        "Di tingkat nasional, kajian Kementerian Perencanaan Pembangunan Nasional/Bappenas (2021) mengungkapkan bahwa "
        "timbulan Food Loss and Waste (FLW) di Indonesia pada periode 2000–2019 mencapai 23 hingga 48 juta ton per tahun "
        "atau sekitar 115–184 kg per kapita per tahun. Limbah pangan tersebut menimbulkan kerugian ekonomi sebesar "
        "Rp213 triliun hingga Rp551 triliun per tahun (setara 4%–5% Produk Domestik Bruto Indonesia), sementara kandungan "
        "energinya semestinya cukup untuk memenuhi kebutuhan pangan 61–125 juta jiwa per tahun (Bappenas, 2021). Kondisi ini "
        "berkaitan langsung dengan pencapaian Sustainable Development Goal (SDG) #12 target 12.3—mengurangi separuh limbah "
        "pangan per kapita global pada tahun 2030—dan SDG #13 (Climate Action) dalam menekan emisi metana serta jejak karbon.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )
    add_p(
        doc,
        "Pada operasional restoran dan industri kuliner lokal di Indonesia, akar persoalan terletak pada ketidaksinkronan "
        "antara volume produksi dapur, stok bahan baku segar berumur simpan pendek, dan fluktuasi permintaan harian. "
        "Sebagian besar manajer dapur masih menetapkan jumlah porsi masak menggunakan intuisi manual atau rata-rata statis "
        "mingguan tanpa mempertimbangkan faktor kontekstual seperti akhir pekan, periode gajian, hari libur, cuaca hujan, "
        "maupun promosi aktif. Akibatnya, restoran terjebak dalam dilema antara kelebihan produksi (overproduction) yang "
        "berakhir sebagai makanan tak terjual dan kerugian bahan baku, atau kekurangan stok (stockout) yang menurunkan kepuasan "
        "pelanggan. Oleh karena itu, dibutuhkan karsa cipta perangkat lunak berbasis komputasi cerdas yang mampu memprediksi "
        "permintaan per menu secara presisi sekaligus menyusun rencana produksi dapur yang transparan dan mudah dijalankan.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    add_heading_bar(doc, "1.2 Rumusan Masalah Spesifik (Specific Problem Definition)", level=2, academic=True)
    add_p(
        doc,
        "Berdasarkan latar belakang tersebut, rumusan masalah spesifik yang diselesaikan dalam proyek ini adalah:",
        font_name="Times New Roman",
        size=12,
        space_after=4,
    )
    for lead, body in (
        (
            "1. Ketidakakuratan Perencanaan Produksi Manual: ",
            "Bagaimana membangun model machine learning berbasis fitur historis kausal dan variabel kontekstual (hari, cuaca, "
            "promo, hari libur, periode gajian, dan acara lokal) yang mampu memprediksi permintaan harian per menu dengan "
            "kesalahan lebih rendah dibanding metode rata-rata manual?",
        ),
        (
            "2. Risiko Data Leakage dan Pemilihan Parameter: ",
            "Bagaimana memastikan evaluasi dan optimasi hyperparameter model deret waktu dilakukan secara kronologis bebas "
            "kebocoran data (leak-free) sehingga kinerja pada data uji mencerminkan kondisi operasional nyata?",
        ),
        (
            "3. Kesenjangan antara Prediksi AI dan Eksekusi Dapur: ",
            "Bagaimana menerjemahkan keluaran angka prediksi menjadi saran produksi yang konsisten secara matematis "
            "(Prediksi + Safety Stock − Stok Awal), mempertimbangkan kapasitas dapur, ketersediaan bahan baku prioritas FEFO, "
            "serta mempertahankan kontrol keputusan oleh manajer (human-in-the-loop)?",
        ),
        (
            "4. Ketiadaan Sistem Pelacakan Umpan Balik Terpadu: ",
            "Bagaimana menyajikan MVP aplikasi web yang mudah digunakan staf restoran untuk mencatat limbah per tahap dan "
            "penjualan aktual harian guna membentuk siklus pembelajaran berkelanjutan?",
        ),
    ):
        add_bullet(doc, lead, body, font_name="Times New Roman", size=12, line_spacing=1.3)

    add_heading_bar(doc, "1.3 Tujuan Program", level=2, academic=True)
    for item in (
        "Merancang dan mengimplementasikan MVP aplikasi web full-stack WasteLess v2 untuk memprediksi permintaan harian tiap menu restoran.",
        "Mengembangkan mesin prediksi dual-backend (scikit-learn dan Pure-Python CART Random Forest + Gradient Boosting + Hybrid Ensemble) beserta Auto-Tune kronologis.",
        "Menyediakan modul optimasi produksi dapur preskriptif yang mengintegrasikan kebijakan safety stock adaptif, batas kapasitas, prioritas bahan FEFO, dan persetujuan manajer.",
        "Mengevaluasi akurasi model (MAE, RMSE, WAPE) dan mensimulasikan potensi pengurangan food waste (kg), penghematan biaya (Rp), dan penurunan emisi (kg CO2e) sesuai SDG #12 dan #13.",
    ):
        add_bullet(doc, "• ", item, font_name="Times New Roman", size=12, line_spacing=1.3)

    add_heading_bar(doc, "1.4 Manfaat Program", level=2, academic=True)
    add_bullet(
        doc,
        "Bagi Pengelola & Staf Restoran: ",
        "Memangkas waktu perencanaan prep harian, mengurangi risiko makanan sisa tidak terjual tanpa mengorbankan ketersediaan menu, serta membantu menghabiskan bahan baku mendekati kedaluwarsa (FEFO).",
        font_name="Times New Roman",
        size=12,
        line_spacing=1.3,
    )
    add_bullet(
        doc,
        "Bagi Lingkungan & Pencapaian SDGs: ",
        "Berkontribusi pada target pengurangan food waste (SDG #12.3) serta mitigasi emisi gas metana dan karbon dioksida dari sampah organik (SDG #13).",
        font_name="Times New Roman",
        size=12,
        line_spacing=1.3,
    )
    add_bullet(
        doc,
        "Bagi Pengembangan Akademik: ",
        "Menjadi referensi implementasi sistem AI preskriptif end-to-end dengan mekanisme human-in-the-loop dan evaluasi kronologis bebas kebocoran data.",
        font_name="Times New Roman",
        size=12,
        line_spacing=1.3,
    )

    add_heading_bar(doc, "1.5 Luaran Program", level=2, academic=True)
    for lead, body in (
        ("1. Aplikasi MVP Fungsional & Source Code: ", "Backend FastAPI + SQLite + Mesin ML Dual-Backend serta antarmuka Zero-Build Web UI dan React SPA."),
        ("2. Instruction Manual: ", "Panduan instalasi, peluncuran 1-klik, pengoperasian 5 tab dashboard, dan referensi API."),
        ("3. Laporan Proyek Format PKM-KC & Form of Contributorship: ", "Dokumentasi ilmiah lengkap disertai sitasi tepercaya dan pernyataan kontribusi tim."),
        ("4. Media Presentasi: ", "Dek presentasi eksekutif berbasis grafik evaluasi riil (PPT Wasteless.pptx)."),
    ):
        add_bullet(doc, lead, body, font_name="Times New Roman", size=12, line_spacing=1.3)

    # ---------------- BAB 2 ----------------
    add_heading_bar(doc, "BAB 2. TINJAUAN PUSTAKA", level=1, academic=True)

    add_heading_bar(doc, "2.1 Food Loss and Waste (FLW), Dampak Iklim, dan SDG #12 & #13", level=2, academic=True)
    add_p(
        doc,
        "Food loss merujuk pada penurunan massa pangan pada rantai pasok hulu (produksi hingga distribusi), sedangkan "
        "food waste merujuk pada pangan layak konsumsi yang terbuang di tingkat ritel, layanan makanan, dan rumah tangga "
        "(Bappenas, 2021). Laporan UNEP & WRAP (2024) menegaskan bahwa di sektor food service, kurangnya pemantauan "
        "permintaan dan pencatatan limbah menyebabkan tingginya porsi makanan matang yang tersisa di akhir hari. Dari sisi "
        "dampak iklim, Crippa et al. (2021) dalam Nature Food mencatat sistem pangan bertanggung jawab atas 34% emisi GRK "
        "antropogenik global (~18 miliar ton CO2e/tahun), sementara Zhu et al. (2023) menunjukkan bahwa emisi sepanjang "
        "siklus hidup (cradle-to-grave) food loss and waste menyumbang sekitar separuh total emisi sistem pangan, terutama "
        "akibat dekomposisi limbah organik di TPA yang melepaskan gas metana. Oleh sebab itu, intervensi pencegahan pada "
        "tahap perencanaan produksi sebelum makanan dimasak dinilai jauh lebih efektif dibandingkan penanganan limbah di hilir.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    add_heading_bar(doc, "2.2 Peramalan Permintaan Layanan Pangan Berbasis Machine Learning", level=2, academic=True)
    add_p(
        doc,
        "Penelitian mutakhir menunjukkan bahwa penerapan model machine learning untuk peramalan permintaan jangka pendek "
        "di sektor jasa boga mampu menekan pemborosan pangan secara signifikan. Rodrigues et al. (2024) dalam Journal of "
        "Cleaner Production membuktikan bahwa model peramalan jangka pendek berbasis machine learning pada layanan katering "
        "menghasilkan estimasi produksi yang jauh lebih andal dibanding perkiraan manual, sehingga memangkas sisa pangan "
        "dan biaya operasional. Sejalan dengan itu, Panda dan Mohanty (2023) dalam IEEE Access membandingkan tujuh regressor "
        "berbasis pohon keputusan (Random Forest, Gradient Boosting, LightGBM, XGBoost, CatBoost) dan jaringan saraf "
        "pada data rantai pasok permintaan makanan, serta menegaskan pentingnya fitur deret waktu dan variabel operasional "
        "untuk menghindari kelebihan stok pada produk berumur simpan pendek.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    add_heading_bar(doc, "2.3 Metode Ensemble Tree: Random Forest dan Gradient Boosting", level=2, academic=True)
    add_p(
        doc,
        "Data operasional restoran bersifat tabular, non-linear, dan dipengaruhi interaksi antar fitur (misalnya kombinasi "
        "akhir pekan dengan cuaca hujan atau promo menu tertentu). Dalam literatur peramalan permintaan restoran modern, "
        "Chae et al. (2024) pada Decision Support Systems mengevaluasi kerangka machine learning termasuk model berbasis "
        "pohon keputusan pada data operasional jaringan restoran berskala besar dan membuktikan efektivitasnya dalam "
        "mengoptimalkan inventaris serta menekan food waste. Random Forest bekerja melalui bootstrap aggregating (bagging) "
        "banyak pohon regresi secara paralel dengan pemilihan fitur acak untuk menekan varians prediksi dan mengukur "
        "ketidakpastian antar-pohon, sedangkan Gradient Boosting Regressor membangun pohon secara bertahap untuk meminimalkan "
        "residu kesalahan model sebelumnya (Panda & Mohanty, 2023; Chae et al., 2024). Kombinasi keduanya dalam Hybrid "
        "Ensemble (50% RF + 50% GB) menyeimbangkan stabilitas bagging dan akurasi penurunan bias boosting.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    add_heading_bar(doc, "2.4 Pengendalian Inventaris FEFO dan Perbandingan Kebaruan WasteLess", level=2, academic=True)
    add_p(
        doc,
        "Prinsip First-Expired First-Out (FEFO) memastikan bahan baku dengan sisa umur simpan terpendek diprioritaskan untuk "
        "digunakan terlebih dahulu agar tidak rusak sebelum terolah. Selain itu, desain human-in-the-loop menempatkan AI "
        "sebagai pemberi rekomendasi transparan, sementara chef atau manajer tetap memegang kendali persetujuan akhir. "
        "Tabel 2.1 merangkum posisi kebaruan WasteLess dibandingkan pendekatan konvensional.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )
    add_styled_table(
        doc,
        ["Aspek Pembanding", "Perkiraan Manual Dapur", "Spreadsheet / POS Statis", "WasteLess v2 (Karya Cipta)"],
        [
            ["Dasar Prediksi", "Intuisi chef / tebakan harian", "Rata-rata penjualan masa lalu", "Ensemble ML (RF + GB) dengan 16 fitur kausal & konteks"],
            ["Simulasi Kondisi Eksternal", "Tidak terukur", "Tidak otomatis", "Simulator What-If (cuaca, promo, libur, event) + proyeksi 7 hari"],
            ["Transparansi Rumus Prep", "Tidak terdokumentasi", "Hanya angka total", "Strip rumus eksplisit: Prediksi + Safety − Stok Awal = Saran Masak"],
            ["Kontrol Inventaris FEFO", "Pengecekan manual gudang", "Terpisah dari rencana masak", "Terintegrasi otomatis dari resep porsi rencana + peringatan kadaluwarsa"],
            ["Keamanan Validasi AI", "Tidak ada evaluasi", "Sering bias / tanpa holdout", "Holdout kronologis 28 hari + Nested Auto-Tune bebas data leakage"],
        ],
        col_widths_cm=[3.2, 3.2, 3.4, 4.2],
        font_name="Times New Roman",
        font_size=9.5,
    )

    # ---------------- BAB 3 ----------------
    add_heading_bar(doc, "BAB 3. TAHAP PELAKSANAAN DAN SOLUSI KOMPUTASIONAL", level=1, academic=True)

    add_heading_bar(doc, "3.1 Tahapan Pelaksanaan Pengembangan MVP", level=2, academic=True)
    add_p(
        doc,
        "Pengembangan WasteLess dilaksanakan dalam lima tahapan iteratif: (1) perumusan masalah dan desain skema basis data "
        "relasional; (2) pembangunan dataset simulasi realistis 180 hari untuk dua profil restoran berbeda; (3) perancangan "
        "pipeline feature engineering kausal dan mesin ML dual-backend; (4) pengembangan antarmuka web Zero-Build dan React "
        "dengan alur human-in-the-loop; serta (5) verifikasi konsistensi matematis, uji sensitivitas safety stock, dan "
        "pengujian endpoint REST API.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    add_heading_bar(doc, "3.2 Arsitektur Sistem Full-Stack dan Basis Data", level=2, academic=True)
    add_p(
        doc,
        "Sistem dibangun di atas kerangka kerja FastAPI (Python) dengan penyimpanan SQLite (data/wasteless.db) yang memuat "
        "tabel restaurants, menus, ingredients, recipes, sales_records, food_waste_records, production_recommendations, "
        "model_evaluations, dan training_runs. Untuk menjamin kemudahan instalasi lintas perangkat tanpa ketergantungan "
        "paket berat, modul ml_engine.py mengimplementasikan arsitektur Dual-Backend: menggunakan scikit-learn + pandas + "
        "numpy apabila tersedia, dan otomatis beralih ke mesin Pure-Python CART Decision Tree, Random Forest, serta Gradient "
        "Boosting pada lingkungan standar Python 3.12.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    add_heading_bar(doc, "3.3 Pendekatan Komputasional: Feature Engineering Kausal (16 Fitur)", level=2, academic=True)
    add_p(
        doc,
        "Seluruh fitur dibentuk secara strictly causal: untuk setiap tanggal t, variabel lag dan rata-rata bergerak hanya "
        "dihitung dari catatan penjualan sebelum tanggal t (t − 1, t − 7, t − 14, jendela 7 hari dan 28 hari sebelumnya) "
        "dengan warmup minimal 14 hari historis. Menu baru yang memiliki riwayat kurang dari 21 hari otomatis ditangani oleh "
        "jalur cold-start dengan label 'Preliminary (Data Terbatas)'. Tabel 3.1 merinci 16 fitur masukan model.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )
    add_styled_table(
        doc,
        ["Kelompok Fitur", "Nama Fitur (FEATURE_COLS)", "Deskripsi Komputasional"],
        [
            ["Identitas & Kalender (6)", "menu_code, day_of_week, is_weekend, day_of_month, month, is_payday", "Kode numerik menu, hari (0–6), penanda akhir pekan, tanggal, bulan, dan periode gajian (tanggal 25–29)."],
            ["Konteks Eksternal (4)", "is_holiday, weather_code, has_promo, local_event", "Hari libur nasional (0/1), kode cuaca (Sunny=0, Cloudy=1, Rain=2, Storm=3), status promo, dan acara lokal."],
            ["Historis Kausal (6)", "lag_1, lag_7, lag_14, rolling_mean_7, rolling_std_7, same_dow_mean_28", "Penjualan 1, 7, 14 hari lalu; rata-rata dan standar deviasi 7 hari; serta rata-rata 4 hari yang sama sebelumnya."],
        ],
        col_widths_cm=[3.5, 4.7, 5.8],
        font_name="Times New Roman",
        font_size=9.5,
    )

    add_heading_bar(doc, "3.4 Pemilihan Model dan Nested Chronological Auto-Tuning", level=2, academic=True)
    add_p(
        doc,
        "Data fitur diurutkan secara kronologis dan dibagi menjadi data latih serta holdout test 28 hari terakhir. "
        "Empat model dievaluasi: Baseline Same-DOW Moving Average (baseline-dow-v1), Random Forest Regressor (rf-context-v1), "
        "Gradient Boosting Regressor (gb-context-v1), dan Hybrid Ensemble 0,5·RF + 0,5·GB (ensemble-context-v1). Model aktif "
        "dipilih otomatis berdasarkan nilai WAPE terendah (tie-breaker MAE), lalu dilatih ulang pada seluruh data fitur untuk "
        "prediksi masa depan. Pada fitur Auto-Tune (tune_hyperparameters), empat profil hyperparameter × tiga model ML "
        "(12 kandidat) diuji pada jendela validasi internal di dalam data latih pra-holdout (21 hari sebelum split holdout) "
        "sehingga set uji 28 hari tetap murni tidak tersentuh hingga evaluasi akhir.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    add_heading_bar(doc, "3.5 Solusi Optimasi Preskriptif Produksi Dapur & FEFO", level=2, academic=True)
    add_p(
        doc,
        "Agar angka yang ditampilkan pada antarmuka manajer dapur konsisten secara aritmetika tanpa selisih pembulatan, "
        "keluaran prediksi kontinu pred_val dibulatkan terlebih dahulu menjadi bilangan bulat porsi sebelum menghitung "
        "cadangan pengaman (safety stock) dan saran masak tambahan:",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )
    add_code_block(
        doc,
        [
            "predicted_portions = max(0, int(round(pred_val)))",
            "safety_stock       = max(1, ceil(predicted_portions * safety_pct))  [jika safety_pct > 0 & predicted > 0]",
            "raw_recommended    = max(0, predicted_portions + safety_stock - available_portions)",
            "recommended        = min(raw_recommended, max_daily_capacity, max_by_ingredients)",
        ],
    )
    add_p(
        doc,
        "Selanjutnya, modul get_ingredient_requirements mengalikan porsi rencana (approved_production jika sudah disetujui, "
        "atau recommended_production) dengan resep tiap menu (qty_per_portion) untuk mendeteksi kekurangan stok (shortage) "
        "serta bahan baku dengan sisa umur simpan <= 2 hari sebagai prioritas FEFO.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    add_heading_bar(doc, "3.6 Metrik Evaluasi dan Simulasi Dampak Lingkungan", level=2, academic=True)
    add_p(
        doc,
        "Kinerja prediksi diukur menggunakan Mean Absolute Error (MAE), Root Mean Squared Error (RMSE), dan Weighted "
        "Absolute Percentage Error (WAPE = Sum(|y_true − y_pred|) / Sum(|y_true|) × 100%). Kinerja operasional diukur "
        "melalui Overproduction Rate dan Stockout Rate, sedangkan dampak lingkungan pada jendela uji 28 hari membandingkan "
        "limbah produksi manual historis terhadap simulasi rekomendasi AI (kg, Rp, dan estimasi emisi 2,5 kg CO2e/kg limbah).",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    # ---------------- BAB 4 ----------------
    add_heading_bar(doc, "BAB 4. HASIL DAN PEMBAHASAN", level=1, academic=True)

    add_heading_bar(doc, "4.1 Hasil Implementasi MVP Aplikasi WasteLess v2", level=2, academic=True)
    add_p(
        doc,
        "Aplikasi MVP WasteLess v2 telah berhasil dibangun dan dijalankan pada server FastAPI dengan engine pure-python-ml. "
        "Dataset simulasi berlabel mencakup 180 hari operasional (17 Juni 2026 s.d. 13 Desember 2026) dengan total 1.800 "
        "baris penjualan untuk dua cabang restoran: Warung Nusantara Menteng (REST001, 6 menu, kapasitas 360 porsi/hari, "
        "preferensi default anti-stockout 15%) dan Bistro Hijau Kemang (REST002, 4 menu, kapasitas 280 porsi/hari, preferensi "
        "low-waste 8%). Antarmuka pengguna menyediakan 5 modul terpadu: Ringkasan Operasional, Prediksi Permintaan & Simulator "
        "What-If, Rencana Masak Dapur (dengan strip rumus grid responsif, stepper −/+, catatan dapur, checklist WhatsApp, "
        "dan tabel bahan FEFO), Pantau Limbah & Input Penjualan, serta Studio Model AI.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    add_heading_bar(doc, "4.2 Hasil Evaluasi Perbandingan 4 Model (Holdout Kronologis 28 Hari)", level=2, academic=True)
    add_p(
        doc,
        "Tabel 4.1 menyajikan hasil pengujian holdout kronologis 28 hari pada kedua cabang restoran (828 baris latih / 168 "
        "baris uji pada REST001; 552 baris latih / 112 baris uji pada REST002).",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )
    add_styled_table(
        doc,
        ["Cabang & Kebijakan", "Model (Versi)", "MAE", "RMSE", "WAPE (%)", "Overprod (%)", "Stockout (%)"],
        [
            ["REST001 (Safety 15%)", "Baseline Same-DOW (baseline-dow-v1)", "2,67", "3,50", "8,62", "15,33", "3,57"],
            ["REST001 (Safety 15%)", "Random Forest (rf-context-v1)", "2,62", "3,37", "8,46", "14,57", "3,57"],
            ["REST001 (Safety 15%)", "Gradient Boosting (gb-context-v1)", "2,61", "3,38", "8,41", "14,91", "2,38"],
            ["REST001 (Safety 15%)", "Hybrid Ensemble (ensemble-context-v1) [AKTIF]", "2,57", "3,34", "8,30", "14,75", "2,38"],
            ["REST002 (Safety 8%)", "Baseline Same-DOW (baseline-dow-v1)", "2,36", "3,09", "8,46", "10,85", "8,93"],
            ["REST002 (Safety 8%)", "Random Forest (rf-context-v1) [AKTIF]", "2,21", "2,90", "7,92", "10,24", "8,04"],
            ["REST002 (Safety 8%)", "Gradient Boosting (gb-context-v1)", "2,39", "3,05", "8,55", "8,96", "12,50"],
            ["REST002 (Safety 8%)", "Hybrid Ensemble (ensemble-context-v1)", "2,27", "2,94", "8,14", "9,67", "12,50"],
        ],
        col_widths_cm=[3.2, 4.7, 1.1, 1.2, 1.3, 1.3, 1.2],
        font_name="Times New Roman",
        font_size=9.0,
        right_align_cols={2, 3, 4, 5, 6},
    )
    add_p(
        doc,
        "Hasil menunjukkan bahwa pendekatan Machine Learning kontekstual secara konsisten mengungguli baseline rata-rata "
        "hari yang sama: pada REST001, Hybrid Ensemble menurunkan WAPE dari 8,62% menjadi 8,30% (MAE 2,57, stockout turun "
        "dari 3,57% ke 2,38%), sedangkan pada REST002, Random Forest menurunkan WAPE dari 8,46% menjadi 7,92% (MAE 2,21, "
        "RMSE 2,90) sekaligus menurunkan tingkat kelebihan produksi maupun kekosongan stok.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    add_heading_bar(doc, "4.3 Analisis Feature Importance", level=2, academic=True)
    add_p(
        doc,
        "Berdasarkan kontribusi pengurangan varians pada pohon Random Forest (Tabel 4.2), pola mingguan historis "
        "(same_dow_mean_28, lag_14, dan lag_7) mendominasi pembentukan prediksi (88,9% pada REST001 dan 71,4% pada REST002), "
        "diikuti identitas menu, tren jangka pendek (rolling_mean_7, lag_1), hari dalam minggu, dan faktor cuaca.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )
    add_styled_table(
        doc,
        ["Peringkat", "Fitur (REST001)", "Bobot (%)", "Fitur (REST002)", "Bobot (%)"],
        [
            ["1", "same_dow_mean_28 (Rata-rata Hari Sama 4 Mgg)", "61,4%", "same_dow_mean_28 (Rata-rata Hari Sama 4 Mgg)", "48,7%"],
            ["2", "lag_14 (Penjualan 14 Hari Lalu)", "15,4%", "lag_7 (Penjualan 7 Hari Lalu)", "15,7%"],
            ["3", "lag_7 (Penjualan 7 Hari Lalu)", "12,1%", "menu_code (Karakteristik Menu)", "13,5%"],
            ["4", "menu_code (Karakteristik Menu)", "3,0%", "lag_14 (Penjualan 14 Hari Lalu)", "7,0%"],
            ["5", "lag_1 (Penjualan Kemarin)", "1,3%", "rolling_mean_7 (Rata-rata 7 Hari)", "4,1%"],
            ["6", "day_of_week & rolling_mean_7", "masing-masing 1,2%", "lag_1 (2,8%) & day_of_week (1,9%)", "4,7%"],
        ],
        col_widths_cm=[1.5, 4.8, 1.6, 4.5, 1.6],
        font_name="Times New Roman",
        font_size=9.2,
        center_align_cols={0, 2, 4},
    )

    add_heading_bar(doc, "4.4 Analisis Sensitivitas Safety Stock dan Simulasi Dampak SDG #12 & #13", level=2, academic=True)
    add_p(
        doc,
        "Simulasi 28 hari holdout menguji empat level safety stock (6%, 8%, 10%, 15%) untuk memetakan trade-off antara "
        "pengurangan food waste dan risiko stockout terhadap produksi manual historis (339,63 kg atau Rp14.250.000 pada "
        "REST001; 156,68 kg atau Rp12.808.000 pada REST002).",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )
    add_styled_table(
        doc,
        ["Cabang", "Mode Safety Stock", "Overprod / Stockout", "Waste AI (kg)", "Penghematan Waste", "Hemat Biaya (Rp)", "Reduksi CO2e"],
        [
            ["REST001", "Hemat Limbah (6%)", "8,66% / 16,07%", "193,23 kg", "146,40 kg (-43,1%)", "Rp6.149.000", "366,00 kg"],
            ["REST001", "Ketat (8%)", "9,64% / 12,50%", "218,33 kg", "121,30 kg (-35,7%)", "Rp5.043.000", "303,25 kg"],
            ["REST001", "Seimbang (10%)", "11,27% / 6,55%", "261,11 kg", "78,52 kg (-23,1%)", "Rp3.283.000", "196,30 kg"],
            ["REST001", "Anti Habis (15%, Default)", "14,75% / 2,38%", "357,74 kg", "0,00 kg (0,0%)", "Rp0", "0,00 kg"],
            ["REST002", "Hemat Limbah (6%)", "8,96% / 13,39%", "105,79 kg", "50,89 kg (-32,5%)", "Rp4.264.000", "127,23 kg"],
            ["REST002", "Low-Waste (8%, Default)", "10,24% / 8,04%", "123,13 kg", "33,55 kg (-21,4%)", "Rp2.892.000", "83,88 kg"],
            ["REST002", "Seimbang (10%)", "11,77% / 5,36%", "144,25 kg", "12,43 kg (-7,9%)", "Rp1.186.000", "31,08 kg"],
            ["REST002", "Anti Habis (15%)", "15,32% / 1,79%", "196,21 kg", "0,00 kg (0,0%)", "Rp0", "0,00 kg"],
        ],
        col_widths_cm=[1.5, 2.7, 2.2, 1.8, 2.3, 1.9, 1.6],
        font_name="Times New Roman",
        font_size=8.8,
        right_align_cols={3, 5, 6},
    )

    add_heading_bar(doc, "4.5 Verifikasi Konsistensi Rumus Produksi", level=2, academic=True)
    add_p(
        doc,
        "Pengujian langsung terhadap endpoint GET /api/recommendations/daily pada seluruh menu REST001 (6 menu) dan REST002 "
        "(4 menu) membuktikan bahwa penyelarasan pembulatan round(pred_val) di backend menghilangkan selisih +1 porsi. "
        "Seluruh 10 menu memenuhi persamaan Prediksi AI + Safety Stock − Stok Awal = Saran Masak secara tepat (100% cocok), "
        "antara lain: Chicken Rice Hainan (40 + 6 − 5 = 41), Nasi Goreng Spesial (35 + 6 − 4 = 37), Grilled Salmon Bowl "
        "(26 + 3 − 3 = 26), dan Roasted Pumpkin Soup (19 + 2 − 4 = 17).",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    add_heading_bar(doc, "4.6 Pembahasan, Keterbatasan, dan Arah Pengembangan", level=2, academic=True)
    add_p(
        doc,
        "Temuan penting dari Tabel 4.4 menunjukkan bahwa keakuratan model AI harus dipasangkan dengan kebijakan safety stock "
        "yang tepat. Ketika manajer memilih mode Anti Habis (15%) pada REST001, tingkat kekosongan stok memang berhasil ditekan "
        "hingga 2,38%, namun cadangan pengaman 15% melebihi kelebihan produksi historis manual sehingga tidak menghasilkan "
        "pengurangan massa limbah. Sebaliknya, dengan menggeser kebijakan ke mode Seimbang (10%) atau Hemat Limbah (6%), "
        "restoran memperoleh pengurangan food waste signifikan (23,1% hingga 43,1% pada REST001 dan 21,4% hingga 32,5% pada "
        "REST002). Oleh karena itu, fitur Quick-Switch Safety Stock di dashboard menjadi instrumen keputusan bisnis yang krusial.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )
    add_p(
        doc,
        "Keterbatasan MVP saat ini meliputi: (1) dataset awal merupakan data simulasi 180 hari berlabel sehingga perlu "
        "diuji coba pada data POS restoran mitra nyata untuk memvalidasi pola musiman lokal; (2) variabel cuaca masih "
        "diinput sebagai skenario simulator (belum terhubung otomatis ke API prakiraan cuaca); dan (3) faktor konversi emisi "
        "masih menggunakan konstanta agregat 2,5 kg CO2e/kg limbah pangan dan belum membedakan intensitas karbon per jenis "
        "komoditas (misalnya daging sapi vs sayuran).",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    # ---------------- BAB 5 ----------------
    add_heading_bar(doc, "BAB 5. BIAYA, JADWAL KEGIATAN, KESIMPULAN, DAN SARAN", level=1, academic=True)

    add_heading_bar(doc, "5.1 Rencana Anggaran Biaya (Format PKM-KC)", level=2, academic=True)
    add_styled_table(
        doc,
        ["No", "Jenis Pengeluaran (Komponen PKM-KC)", "Sumber Dana", "Besaran Dana (Rp)"],
        [
            ["1", "Bahan habis pakai (kertas cetak checklist, alat tulis uji mitra, paket data uji)", "Belmawa / Internal", "Rp1.250.000"],
            ["2", "Sewa dan jasa (cloud VPS demo & API hosting 4 bulan, domain prototipe)", "Belmawa / Internal", "Rp2.400.000"],
            ["3", "Transportasi lokal (survei & uji coba lapangan pada 2 mitra UMKM kuliner)", "Belmawa / Internal", "Rp1.150.000"],
            ["4", "Lain-lain (dokumentasi video demo, publikasi poster/artikel, laporan akhir)", "Belmawa / Internal", "Rp1.200.000"],
            ["", "JUMLAH TOTAL ANGGARAN ESTIMASI", "", "Rp6.000.000"],
        ],
        col_widths_cm=[1.0, 7.6, 2.7, 2.7],
        font_name="Times New Roman",
        font_size=9.5,
        center_align_cols={0},
        right_align_cols={3},
    )

    add_heading_bar(doc, "5.2 Jadwal Kegiatan (16 Minggu / 4 Bulan)", level=2, academic=True)
    add_styled_table(
        doc,
        ["No", "Jenis Kegiatan", "Bulan 1", "Bulan 2", "Bulan 3", "Bulan 4", "Penanggung Jawab"],
        [
            ["1", "Studi literatur, perumusan masalah & desain arsitektur", "████", "", "", "", "Anggota 1 & 4"],
            ["2", "Pembangunan DB SQLite, simulator data & REST API", "██", "████", "", "", "Anggota 2"],
            ["3", "Pengembangan ML Engine (16 fitur) & Auto-Tune", "", "████", "██", "", "Anggota 1"],
            ["4", "Pengembangan Web UI (Zero-Build & React SPA)", "", "██", "████", "", "Anggota 3"],
            ["5", "Verifikasi rumus, uji sensitivitas & pilot testing", "", "", "██", "███", "Seluruh Tim"],
            ["6", "Finalisasi laporan PKM-KC, manual & presentasi", "", "", "", "████", "Anggota 4 & Tim"],
        ],
        col_widths_cm=[0.8, 5.4, 1.3, 1.3, 1.3, 1.3, 2.6],
        font_name="Times New Roman",
        font_size=9.0,
        center_align_cols={0, 2, 3, 4, 5},
    )

    add_heading_bar(doc, "5.3 Kesimpulan (Conclusion)", level=2, academic=True)
    for item in (
        "1. WasteLess v2 berhasil diwujudkan sebagai MVP aplikasi web full-stack yang menghubungkan peramalan permintaan berbasis ensemble machine learning dengan perencanaan produksi dapur harian untuk mendukung SDG #12 dan SDG #13.",
        "2. Evaluasi holdout kronologis 28 hari bebas data leakage membuktikan bahwa model ML kontekstual mengungguli baseline rata-rata hari sama, dengan WAPE terbaik 8,30% pada REST001 (Hybrid Ensemble) dan 7,92% pada REST002 (Random Forest).",
        "3. Penyelarasan pembulatan rumus dan pembaruan antarmuka strip rumus grid pada tab Rencana Masak menjamin kesesuaian matematis 100% antara Prediksi AI + Safety Stock − Stok Awal dan Saran Masak pada seluruh menu uji.",
        "4. Analisis sensitivitas menunjukkan bahwa kombinasi prediksi ML dengan mode Hemat Limbah (6%) hingga Low-Waste (8%) atau Seimbang (10%) berpotensi menekan food waste sebesar 21,4%–43,1% sekaligus menghemat biaya bahan dan emisi CO2e.",
    ):
        add_p(
            doc,
            item,
            font_name="Times New Roman",
            size=12,
            align=WD_ALIGN_PARAGRAPH.JUSTIFY,
            line_spacing=1.35,
            space_after=4,
        )

    add_heading_bar(doc, "5.4 Saran", level=2, academic=True)
    add_p(
        doc,
        "Pengembangan selanjutnya disarankan untuk mengintegrasikan data transaksi POS secara real-time dari restoran mitra, "
        "menghubungkan prakiraan cuaca otomatis melalui API BMKG/OpenWeather, serta menerapkan faktor emisi spesifik per kategori "
        "bahan pangan guna meningkatkan akurasi pelaporan dampak karbon.",
        font_name="Times New Roman",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.35,
        first_line_cm=1.0,
    )

    # ---------------- DAFTAR PUSTAKA ----------------
    doc.add_page_break()
    add_heading_bar(doc, "DAFTAR PUSTAKA", level=1, academic=True)
    refs = [
        "Bappenas [Kementerian Perencanaan Pembangunan Nasional]. (2021). Laporan Kajian Food Loss and Waste di Indonesia: Dalam Rangka Mendukung Penerapan Ekonomi Sirkular dan Pembangunan Rendah Karbon. Jakarta: Kementerian PPN/Bappenas.",
        "Chae, B., Sheu, C., & Park, E. O. (2024). The value of data, machine learning, and deep learning in restaurant demand forecasting: Insights and lessons learned from a large restaurant chain. Decision Support Systems, 184, 114291. https://doi.org/10.1016/j.dss.2024.114291",
        "Crippa, M., Solazzo, E., Guizzardi, D., Monforti-Ferrario, F., Tubiello, F. N., & Leip, A. (2021). Food systems are responsible for a third of global anthropogenic GHG emissions. Nature Food, 2, 198–209. https://doi.org/10.1038/s43016-021-00225-9",
        "Kemendikbudristek. (2024). Buku Pedoman Program Kreativitas Mahasiswa (PKM) — Skema PKM Karsa Cipta (PKM-KC). Jakarta: Direktorat Pembelajaran dan Kemahasiswaan (Belmawa).",
        "Panda, S. K., & Mohanty, S. N. (2023). Time Series Forecasting and Modeling of Food Demand Supply Chain Based on Regressors Analysis. IEEE Access, 11, 42679–42700. https://doi.org/10.1109/ACCESS.2023.3266275",
        "Rodrigues, M., Miguéis, V., Freitas, S., & Machado, T. (2024). Machine learning models for short-term demand forecasting in food catering services: A solution to reduce food waste. Journal of Cleaner Production, 435, 140265. https://doi.org/10.1016/j.jclepro.2023.140265",
        "UNEP & WRAP [United Nations Environment Programme]. (2024). Food Waste Index Report 2024: Think Eat Save — Tracking Progress to Halve Global Food Waste. Nairobi: United Nations Environment Programme.",
        "Zhu, J., Luo, Z., Sun, T., Li, W., Zhou, W., Wang, X., Fei, X., Tong, H., & Yin, K. (2023). Cradle-to-grave emissions from food loss and waste represent half of total greenhouse gas emissions from food systems. Nature Food, 4, 247–256. https://doi.org/10.1038/s43016-023-00710-3",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.left_indent = Cm(1.0)
        pf.first_line_indent = Cm(-1.0)
        pf.space_after = Pt(6)
        pf.line_spacing = 1.25
        r = p.add_run(ref)
        r.font.name = "Times New Roman"
        r.font.size = Pt(11.5)
        r.font.color.rgb = RGB_BLACK

    # ---------------- LAMPIRAN ----------------
    add_heading_bar(doc, "LAMPIRAN — BIODATA SINGKAT TIM PENGUSUL & DOSEN PENDAMPING", level=2, academic=True)
    add_styled_table(
        doc,
        ["Jabatan dalam Tim", "Nama Lengkap", "NIM / NIDN", "Program Studi", "Uraian Tugas Singkat"],
        [
            ["Ketua Pelaksana", "[Nama Anggota 1]", "[NIM 1]", "[Prodi]", "Arsitektur AI/ML, Auto-Tune & koordinasi proyek"],
            ["Anggota 1", "[Nama Anggota 2]", "[NIM 2]", "[Prodi]", "Database SQLite, data simulasi & FastAPI REST API"],
            ["Anggota 2", "[Nama Anggota 3]", "[NIM 3]", "[Prodi]", "Antarmuka dashboard Static UI & React SPA"],
            ["Anggota 3", "[Nama Anggota 4]", "[NIM 4]", "[Prodi]", "QA verifikasi, kajian literatur & laporan PKM-KC"],
            ["Dosen Pendamping", "[Nama Dosen]", "[NIDN/NIP]", "[Prodi]", "Pembimbing akademik & evaluator proyek"],
        ],
        col_widths_cm=[2.6, 3.0, 2.2, 2.2, 4.0],
        font_name="Times New Roman",
        font_size=9.2,
    )

    doc.save(out_path)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p1 = OUT_DIR / "01_Instruction_Manual_WasteLess.docx"
    p2 = OUT_DIR / "02_Form_of_Contributorship_WasteLess.docx"
    p3 = OUT_DIR / "03_Laporan_Proyek_PKM-KC_WasteLess.docx"

    build_instruction_manual(p1)
    build_contributorship_form(p2)
    build_pkm_report(p3)

    print("Generated:")
    for p in (p1, p2, p3):
        print(f" - {p} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
