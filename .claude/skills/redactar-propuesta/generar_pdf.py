#!/usr/bin/env python3
"""Genera un PDF de propuesta comercial desde un JSON estructurado.

Uso:
    python3 generar_pdf.py --input propuesta.json --output propuesta.pdf
"""

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

# --------------------------------------------------------------------------- #
# Identidad del autor (editar si Lucas cambia datos de contacto o branding)
# --------------------------------------------------------------------------- #
AUTOR = {
    "nombre": "Lucas Díaz Ruarte",
    "rol": "Data Engineer — Consultor independiente",
    "email": "lucasdiazruarte@gmail.com",
    "web": "",
    "linkedin": "",
}

# Paleta de marca (sobria, tech, apta para propuestas de ingeniería de datos)
PRIMARY = colors.HexColor("#0B2A4A")      # navy
ACCENT = colors.HexColor("#2A9D8F")       # teal
TEXT = colors.HexColor("#1F2937")
MUTED = colors.HexColor("#6B7280")
BG_SOFT = colors.HexColor("#F3F4F6")
BORDER = colors.HexColor("#E5E7EB")

MODALIDAD_LABELS = {
    "fixed_price": "Precio fijo (fixed-price)",
    "tym": "Tiempo y materiales (T&M)",
    "retainer": "Retainer mensual",
}

# --------------------------------------------------------------------------- #
# Estilos
# --------------------------------------------------------------------------- #

def build_styles():
    base = getSampleStyleSheet()
    styles = {
        "cover_title": ParagraphStyle(
            "cover_title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=32,
            leading=38,
            textColor=PRIMARY,
            alignment=TA_LEFT,
            spaceAfter=6,
        ),
        "cover_subtitle": ParagraphStyle(
            "cover_subtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=14,
            leading=20,
            textColor=MUTED,
            alignment=TA_LEFT,
            spaceAfter=24,
        ),
        "cover_client": ParagraphStyle(
            "cover_client",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=22,
            textColor=TEXT,
        ),
        "cover_meta": ParagraphStyle(
            "cover_meta",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=11,
            leading=16,
            textColor=MUTED,
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=24,
            textColor=PRIMARY,
            spaceBefore=16,
            spaceAfter=10,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=18,
            textColor=PRIMARY,
            spaceBefore=10,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=16,
            textColor=TEXT,
            alignment=TA_JUSTIFY,
            spaceAfter=8,
        ),
        "bullet": ParagraphStyle(
            "bullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=15,
            textColor=TEXT,
            leftIndent=14,
            bulletIndent=2,
            spaceAfter=3,
        ),
        "small": ParagraphStyle(
            "small",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=MUTED,
        ),
        "th": ParagraphStyle(
            "th",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=14,
            textColor=colors.white,
        ),
        "td": ParagraphStyle(
            "td",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=TEXT,
        ),
    }
    return styles


# --------------------------------------------------------------------------- #
# Decoradores de página (cover + contenido)
# --------------------------------------------------------------------------- #

def draw_cover_background(canvas, doc):
    canvas.saveState()
    width, height = A4
    # barra superior
    canvas.setFillColor(PRIMARY)
    canvas.rect(0, height - 1.2 * cm, width, 1.2 * cm, fill=1, stroke=0)
    # barra de acento
    canvas.setFillColor(ACCENT)
    canvas.rect(0, height - 1.35 * cm, width, 0.15 * cm, fill=1, stroke=0)
    # footer mínimo
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 9)
    canvas.drawString(2 * cm, 1.5 * cm, AUTOR["nombre"])
    canvas.drawRightString(width - 2 * cm, 1.5 * cm, AUTOR["email"])
    canvas.restoreState()


def draw_content_background(canvas, doc):
    canvas.saveState()
    width, height = A4
    # franja fina superior
    canvas.setFillColor(PRIMARY)
    canvas.rect(0, height - 0.5 * cm, width, 0.5 * cm, fill=1, stroke=0)
    canvas.setFillColor(ACCENT)
    canvas.rect(0, height - 0.6 * cm, width, 0.1 * cm, fill=1, stroke=0)

    # header con nombre del proyecto
    titulo = getattr(doc, "_proyecto_titulo", "Propuesta")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8.5)
    canvas.drawString(2 * cm, height - 1.1 * cm, titulo)
    canvas.drawRightString(width - 2 * cm, height - 1.1 * cm, AUTOR["nombre"])

    # footer con página y email
    canvas.setFillColor(BORDER)
    canvas.setLineWidth(0.4)
    canvas.line(2 * cm, 1.8 * cm, width - 2 * cm, 1.8 * cm)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8.5)
    canvas.drawString(2 * cm, 1.2 * cm, AUTOR["email"])
    canvas.drawRightString(width - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


# --------------------------------------------------------------------------- #
# Helpers para secciones
# --------------------------------------------------------------------------- #

def para(text, style):
    if text is None:
        return Paragraph("", style)
    return Paragraph(str(text).replace("\n", "<br/>"), style)


def bullets(items, style):
    return [
        Paragraph(f"• {item}", style) for item in items
    ]


def section(title, styles, content_blocks):
    flow = [Paragraph(title, styles["h1"])]
    flow.extend(content_blocks)
    flow.append(Spacer(1, 0.2 * cm))
    return flow


def build_timeline_table(timeline, styles):
    data = [
        [
            para("Fase", styles["th"]),
            para("Duración", styles["th"]),
            para("Entregable", styles["th"]),
        ]
    ]
    for row in timeline:
        data.append(
            [
                para(row.get("fase", ""), styles["td"]),
                para(row.get("duracion", ""), styles["td"]),
                para(row.get("entregable", ""), styles["td"]),
            ]
        )
    table = Table(data, colWidths=[5 * cm, 3 * cm, 8.5 * cm], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG_SOFT]),
            ]
        )
    )
    return table


def build_inversion_box(inversion, styles):
    modalidad = MODALIDAD_LABELS.get(
        inversion.get("modalidad", ""), inversion.get("modalidad", "—")
    )
    monto = inversion.get("monto", "—")
    condiciones = inversion.get("condiciones", "")

    data = [
        [para("Modalidad", styles["th"]), para(modalidad, styles["td"])],
        [para("Inversión", styles["th"]), para(f"<b>{monto}</b>", styles["td"])],
        [para("Condiciones", styles["th"]), para(condiciones, styles["td"])],
    ]
    table = Table(data, colWidths=[4 * cm, 12.5 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), PRIMARY),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.white),
                ("BACKGROUND", (1, 0), (1, -1), BG_SOFT),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


def build_fases_tecnicas(fases, styles):
    blocks = []
    for i, fase in enumerate(fases, start=1):
        titulo = fase.get("titulo", f"Fase {i}")
        desc = fase.get("descripcion", "")
        blocks.append(Paragraph(f"{i}. {titulo}", styles["h2"]))
        blocks.append(Paragraph(desc, styles["body"]))
    return blocks


# --------------------------------------------------------------------------- #
# Build PDF
# --------------------------------------------------------------------------- #

def format_fecha(iso):
    try:
        d = datetime.strptime(iso, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return iso or ""
    meses = [
        "enero", "febrero", "marzo", "abril", "mayo", "junio",
        "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
    ]
    return f"{d.day} de {meses[d.month - 1]} de {d.year}"


def build_pdf(data: dict, output_path: Path) -> None:
    styles = build_styles()

    cliente = data.get("cliente", {})
    proyecto = data.get("proyecto", {})
    titulo = proyecto.get("titulo", "Propuesta de servicios")
    fecha_iso = proyecto.get("fecha") or date.today().isoformat()

    doc = BaseDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2.2 * cm,
        title=titulo,
        author=AUTOR["nombre"],
    )
    doc._proyecto_titulo = titulo

    cover_frame = Frame(
        2 * cm, 2 * cm, A4[0] - 4 * cm, A4[1] - 4 * cm, id="cover"
    )
    content_frame = Frame(
        2 * cm, 2.2 * cm, A4[0] - 4 * cm, A4[1] - 4.5 * cm, id="content"
    )

    doc.addPageTemplates(
        [
            PageTemplate(id="cover", frames=[cover_frame], onPage=draw_cover_background),
            PageTemplate(id="content", frames=[content_frame], onPage=draw_content_background),
        ]
    )

    story = []

    # ---------- PORTADA ----------
    story.append(Spacer(1, 4 * cm))
    story.append(para("PROPUESTA DE SERVICIOS", styles["cover_meta"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(para(titulo, styles["cover_title"]))
    story.append(Spacer(1, 0.6 * cm))

    cliente_empresa = cliente.get("empresa", "—")
    cliente_contacto = cliente.get("contacto", "")
    cliente_line = cliente_empresa
    if cliente_contacto:
        cliente_line += f"<br/><font size='12' color='#6B7280'>Contacto: {cliente_contacto}</font>"
    story.append(para("Preparada para:", styles["cover_meta"]))
    story.append(para(cliente_line, styles["cover_client"]))
    story.append(Spacer(1, 2 * cm))

    story.append(para("Preparada por:", styles["cover_meta"]))
    story.append(para(f"<b>{AUTOR['nombre']}</b>", styles["cover_client"]))
    story.append(para(AUTOR["rol"], styles["cover_meta"]))
    story.append(para(AUTOR["email"], styles["cover_meta"]))
    story.append(Spacer(1, 1 * cm))
    story.append(para(f"Fecha: {format_fecha(fecha_iso)}", styles["cover_meta"]))
    if proyecto.get("ref"):
        story.append(para(f"Ref: {proyecto['ref']}", styles["cover_meta"]))

    story.append(NextPageTemplate("content"))
    story.append(PageBreak())

    # ---------- RESUMEN EJECUTIVO ----------
    if data.get("resumen_ejecutivo"):
        story += section(
            "Resumen ejecutivo",
            styles,
            [para(data["resumen_ejecutivo"], styles["body"])],
        )

    # ---------- CONTEXTO ----------
    if data.get("contexto"):
        story += section(
            "Contexto y problema",
            styles,
            [para(data["contexto"], styles["body"])],
        )

    # ---------- OBJETIVOS ----------
    if data.get("objetivos"):
        story += section(
            "Objetivos",
            styles,
            bullets(data["objetivos"], styles["bullet"]),
        )

    # ---------- ALCANCE ----------
    alcance = data.get("alcance", {})
    if alcance:
        blocks = []
        if alcance.get("incluye"):
            blocks.append(Paragraph("Incluye", styles["h2"]))
            blocks.extend(bullets(alcance["incluye"], styles["bullet"]))
        if alcance.get("no_incluye"):
            blocks.append(Spacer(1, 0.15 * cm))
            blocks.append(Paragraph("No incluye", styles["h2"]))
            blocks.extend(bullets(alcance["no_incluye"], styles["bullet"]))
        if blocks:
            story += section("Alcance y entregables", styles, blocks)

    # ---------- ENFOQUE ----------
    if data.get("enfoque"):
        story += section(
            "Enfoque técnico",
            styles,
            build_fases_tecnicas(data["enfoque"], styles),
        )

    # ---------- TIMELINE ----------
    if data.get("timeline"):
        story += section(
            "Plan y timeline",
            styles,
            [build_timeline_table(data["timeline"], styles)],
        )

    # ---------- INVERSIÓN ----------
    if data.get("inversion"):
        story += section(
            "Inversión",
            styles,
            [build_inversion_box(data["inversion"], styles)],
        )

    # ---------- SUPUESTOS ----------
    if data.get("supuestos"):
        story += section(
            "Supuestos y condiciones",
            styles,
            bullets(data["supuestos"], styles["bullet"]),
        )

    # ---------- PRÓXIMOS PASOS ----------
    if data.get("proximos_pasos"):
        story += section(
            "Próximos pasos",
            styles,
            bullets(data["proximos_pasos"], styles["bullet"]),
        )

    # ---------- NOTAS ----------
    if data.get("notas"):
        story += section(
            "Notas adicionales",
            styles,
            [para(data["notas"], styles["body"])],
        )

    # ---------- FIRMA FINAL ----------
    story.append(Spacer(1, 0.8 * cm))
    story.append(para("— · —", styles["small"]))
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        para(
            f"Cualquier duda, escribime: <b>{AUTOR['email']}</b>",
            styles["body"],
        )
    )

    doc.build(story)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(
        description="Genera un PDF de propuesta desde un JSON estructurado."
    )
    parser.add_argument("--input", "-i", required=True, help="Ruta al JSON de entrada")
    parser.add_argument(
        "--output",
        "-o",
        required=False,
        help="Ruta del PDF de salida (por defecto: mismo nombre que el input con .pdf)",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: no existe {input_path}", file=sys.stderr)
        sys.exit(1)

    try:
        with input_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error parseando JSON: {e}", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.output) if args.output else input_path.with_suffix(".pdf")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    build_pdf(data, output_path)
    print(f"✓ PDF generado: {output_path}")


if __name__ == "__main__":
    main()
