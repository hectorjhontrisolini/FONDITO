"""
FONDES - INDECI | Generación de reportes
Reportes exportables (General, DIREH, y futuros).
Cada reporte define su DataFrame y sus generadores PDF/Excel/HTML.
"""

import io
from datetime import datetime
import pandas as pd
import streamlit as st
from config import _IMP_COL_H, _IMP_COL_I, _IMP_MAPA_ESTADO
from config import _COL_DERIV, _COL_EVALU, _COL_OBSER, _DIREH_ETIQUETA
from utils import (
    buscar_col, _calcular_etapa_fila, _calcular_ultima_fecha_fila,
    _imp_fmt_fecha, _imp_fmt_monto, _imp_fmt_txt,
)


# ══════════════════════════════════════════════════════════════════════════════
#  REPORTE 1 — General de Intervenciones
# ══════════════════════════════════════════════════════════════════════════════

def construir_reporte_impresion(sol_df: pd.DataFrame) -> pd.DataFrame:
    """Construye el DataFrame del reporte de impresión con las 10 columnas solicitadas.

    A: N° correlativo
    B: Entidad Solicitante                    <- Entidad
    C: Nombre de la Intervención              <- Denominación de la intervención
    D: Tipo de Procedimiento                  <- Tipo Solicitud
    E: Tipo de Intervención                   <- Tipo de Intervención
    F: Monto Solicitado                       <- Monto Financiamiento(Solicitado)
    G: Fecha de Presentación                  <- Fecha ST-PENDIENTE ASIGNAR VERIFICADOR
    H: Fecha de respuesta o ultima actualiz.  <- valor (fecha) de la última col. de fecha con dato
    I: Estado situacional actual              <- derivado de la última columna de fecha con dato
    J: Motivo de desestimación/obs.           <- etapa (encabezado) de esa última columna, si aplica
    """
    c_ent  = buscar_col(sol_df, ["Entidad"])
    c_den  = buscar_col(sol_df, ["Denominación de la intervención"])
    c_tsol = buscar_col(sol_df, ["Tipo Solicitud", "Tipo de Solicitud"])
    c_tint = buscar_col(sol_df, ["Tipo de Intervención"])
    c_mon  = buscar_col(sol_df, ["Monto Financiamiento(Solicitado)"])
    c_fpre = buscar_col(sol_df, ["Fecha ST-PENDIENTE ASIGNAR VERIFICADOR"])

    filas = []
    for i, (_, row) in enumerate(sol_df.iterrows(), start=1):
        rd = row.to_dict()
        etapa = _calcular_etapa_fila(rd)
        ultima_fecha = _calcular_ultima_fecha_fila(rd)
        estado, es_motivo = _IMP_MAPA_ESTADO.get(etapa, (etapa, False))
        filas.append({
            "N°":                                          i,
            "Entidad Solicitante":                         _imp_fmt_txt(rd.get(c_ent)),
            "Nombre de la Intervención":                   _imp_fmt_txt(rd.get(c_den)),
            "Tipo de Procedimiento":                       _imp_fmt_txt(rd.get(c_tsol)),
            "Tipo de Intervención":                        _imp_fmt_txt(rd.get(c_tint)),
            "Monto Solicitado":                            _imp_fmt_monto(rd.get(c_mon)),
            "Fecha de Presentación":                       _imp_fmt_fecha(rd.get(c_fpre)),
            "Fecha de respuesta o ultima actualización":   ultima_fecha,
            _IMP_COL_H:                                    estado,
            _IMP_COL_I:                                    (etapa if es_motivo else "—"),
        })
    return pd.DataFrame(filas, columns=[
        "N°", "Entidad Solicitante", "Nombre de la Intervención", "Tipo de Procedimiento",
        "Tipo de Intervención", "Monto Solicitado", "Fecha de Presentación",
        "Fecha de respuesta o ultima actualización", _IMP_COL_H, _IMP_COL_I,
    ])


@st.cache_data(show_spinner="Generando Excel...")
def _impresion_a_excel(rep: pd.DataFrame, titulo: str, subtitulo: str) -> bytes:
    from openpyxl.utils import get_column_letter
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        rep.to_excel(writer, index=False, sheet_name="Impresiones", startrow=3)
        ws = writer.sheets["Impresiones"]
        n_cols = len(rep.columns)
        ult_col = get_column_letter(n_cols)

        # Título y subtítulo
        ws.merge_cells(f"A1:{ult_col}1")
        ws["A1"] = titulo
        ws["A1"].font = Font(bold=True, size=14, color="FFFFFF")
        ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
        ws["A1"].fill = PatternFill("solid", fgColor="003366")
        ws.row_dimensions[1].height = 24

        ws.merge_cells(f"A2:{ult_col}2")
        ws["A2"] = subtitulo
        ws["A2"].font = Font(size=9, italic=True, color="555555")
        ws["A2"].alignment = Alignment(horizontal="center")

        # Estilo de encabezados (fila 4)
        thin = Side(style="thin", color="B0B0B0")
        borde = Border(left=thin, right=thin, top=thin, bottom=thin)
        for col_idx in range(1, n_cols + 1):
            celda = ws.cell(row=4, column=col_idx)
            celda.font = Font(bold=True, size=9, color="FFFFFF")
            celda.fill = PatternFill("solid", fgColor="1A6B3C")
            celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            celda.border = borde
        ws.row_dimensions[4].height = 42

        # Bordes y alineación de datos
        for r in range(5, 5 + len(rep)):
            for col_idx in range(1, n_cols + 1):
                celda = ws.cell(row=r, column=col_idx)
                celda.border = borde
                celda.alignment = Alignment(vertical="top", wrap_text=True,
                                            horizontal="center" if col_idx in (1, 6, 7, 8) else "left")

        anchos = [6, 32, 46, 18, 28, 16, 15, 15, 24, 28]
        for idx, a in enumerate(anchos[:n_cols], start=1):
            ws.column_dimensions[get_column_letter(idx)].width = a
        ws.freeze_panes = "A5"
    return buf.getvalue()


@st.cache_data(show_spinner="Generando PDF...")
def _impresion_a_pdf(rep: pd.DataFrame, titulo: str, subtitulo: str) -> bytes:
    """Genera el PDF (A4 horizontal) del reporte. Requiere reportlab."""
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER

    def esc(x):
        return (str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

    est_cell  = ParagraphStyle("c",  fontName="Helvetica",      fontSize=6,   leading=7)
    est_head  = ParagraphStyle("h",  fontName="Helvetica-Bold", fontSize=6.5, leading=7.5,
                               textColor=colors.white, alignment=TA_CENTER)
    est_ttl   = ParagraphStyle("t",  fontName="Helvetica-Bold", fontSize=13,  alignment=TA_CENTER,
                               textColor=colors.HexColor("#003366"))
    est_sub   = ParagraphStyle("s",  fontName="Helvetica",      fontSize=8,   alignment=TA_CENTER,
                               textColor=colors.HexColor("#555555"))

    heads = list(rep.columns)
    data = [[Paragraph(esc(h), est_head) for h in heads]]
    for _, r in rep.iterrows():
        data.append([Paragraph(esc(r[h]), est_cell) for h in heads])

    colw = [8*mm, 36*mm, 60*mm, 20*mm, 32*mm, 20*mm, 16*mm, 16*mm, 37*mm, 36*mm]
    tabla = Table(data, colWidths=colw, repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, 0), colors.HexColor("#003366")),
        ("GRID",         (0, 0), (-1, -1), 0.3, colors.HexColor("#999999")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef3f8")]),
        ("VALIGN",       (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING",  (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING",   (0, 0), (-1, -1), 1.5),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 1.5),
    ]))

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4),
                            leftMargin=8*mm, rightMargin=8*mm, topMargin=10*mm, bottomMargin=9*mm,
                            title=titulo)
    elems = [Paragraph(esc(titulo), est_ttl), Spacer(1, 2*mm),
             Paragraph(esc(subtitulo), est_sub), Spacer(1, 4*mm), tabla]
    doc.build(elems)
    return buf.getvalue()


def _impresion_html(rep: pd.DataFrame, titulo: str, subtitulo: str) -> str:
    """Genera un documento HTML imprimible (usado por 'Impresión directa')."""
    def esc(x):
        return (str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

    ths = "".join(f"<th>{esc(c)}</th>" for c in rep.columns)
    filas_html = []
    for _, r in rep.iterrows():
        tds = "".join(f"<td>{esc(r[c])}</td>" for c in rep.columns)
        filas_html.append(f"<tr>{tds}</tr>")
    cuerpo = "".join(filas_html)

    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<title>{esc(titulo)}</title>
<style>
  @page {{ size: A4 landscape; margin: 10mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: Arial, Helvetica, sans-serif; color:#111; margin:0; padding:6px 10px; }}
  h1 {{ color:#003366; text-align:center; font-size:16px; margin:4px 0; }}
  .sub {{ text-align:center; color:#555; font-size:10px; margin-bottom:10px; }}
  table {{ width:100%; border-collapse:collapse; font-size:8px; table-layout:fixed; }}
  th {{ background:#003366; color:#fff; padding:4px 3px; border:0.5px solid #888;
        text-align:center; vertical-align:middle; }}
  td {{ padding:3px; border:0.5px solid #999; vertical-align:top; word-wrap:break-word; }}
  tr:nth-child(even) td {{ background:#eef3f8; }}
  thead {{ display: table-header-group; }}
  td:nth-child(1), td:nth-child(6), td:nth-child(7), td:nth-child(8) {{ text-align:center; }}
  col:nth-child(1){{width:3%}} col:nth-child(2){{width:12%}} col:nth-child(3){{width:19%}}
  col:nth-child(4){{width:7%}} col:nth-child(5){{width:11%}} col:nth-child(6){{width:7%}}
  col:nth-child(7){{width:6%}} col:nth-child(8){{width:6%}} col:nth-child(9){{width:15%}}
  col:nth-child(10){{width:14%}}
</style></head><body>
<h1>{esc(titulo)}</h1><div class="sub">{esc(subtitulo)}</div>
<table><colgroup>{"".join("<col>" for _ in rep.columns)}</colgroup>
<thead><tr>{ths}</tr></thead><tbody>{cuerpo}</tbody></table>
</body></html>"""


# ══════════════════════════════════════════════════════════════════════════════
#  REPORTE 2 — DIREH (Solicitudes en evaluación INDECI)
# ══════════════════════════════════════════════════════════════════════════════

def construir_reporte_direh(sol_df: pd.DataFrame) -> pd.DataFrame:
    """Reporte DIREH: solicitudes derivadas a INDECI para evaluación.

    Columnas:
      A: N°
      B: Entidad
      C: Nombre de la Intervención     (Denominación de la intervención)
      D: Tipo de Procedimiento         (Tipo Solicitud)
      E: Tipo de Intervención
      F: Monto Solicitado
      G: Fecha de Derivación a DIREH   (Fecha INDECI-PENDIENTE DE EVALUACIÓN)
      H: Fecha de atención por DIREH   (última entre INDECI-EVALUADO e INDECI-OBSERVADO)
      I: Estado situacional actual     (encabezado de la columna con la última fecha)
    """
    c_ent   = buscar_col(sol_df, ["Entidad"])
    c_den   = buscar_col(sol_df, ["Denominación de la intervención"])
    c_tsol  = buscar_col(sol_df, ["Tipo Solicitud", "Tipo de Solicitud"])
    c_tint  = buscar_col(sol_df, ["Tipo de Intervención"])
    c_mon   = buscar_col(sol_df, ["Monto Financiamiento(Solicitado)"])
    c_deriv = buscar_col(sol_df, [_COL_DERIV, "Fecha INDECI_Pendiente de Evaluación",
                                  "Fecha INDECI-PENDIENTE DE EVALUACION"])
    c_eval  = buscar_col(sol_df, [_COL_EVALU, "Fecha INDECI-EVALUADO"])
    c_obs   = buscar_col(sol_df, [_COL_OBSER, "Fecha INDECI-OBSERVADO"])

    # Solo filas con fecha de derivación a DIREH
    if c_deriv:
        _mask = pd.to_datetime(sol_df[c_deriv], dayfirst=True, errors="coerce").notna()
        df_dir = sol_df[_mask].copy()
    else:
        df_dir = sol_df.copy()

    filas = []
    for i, (_, row) in enumerate(df_dir.iterrows(), start=1):
        rd = row.to_dict()

        # Última fecha de atención DIREH (la más reciente entre EVALUADO y OBSERVADO)
        # y Estado = INDECI-OBSERVADO cuando existe (es el estado de alerta), si no INDECI-EVALUADO
        d_eval = pd.to_datetime(rd.get(c_eval), dayfirst=True, errors="coerce") if c_eval else pd.NaT
        d_obs  = pd.to_datetime(rd.get(c_obs),  dayfirst=True, errors="coerce") if c_obs  else pd.NaT

        # Fecha de atención = la cronológicamente más reciente de las dos
        fechas_disp = [(d, col) for d, col in [(d_eval, c_eval), (d_obs, c_obs)] if pd.notna(d)]
        if fechas_disp:
            ult_fecha, _ = max(fechas_disp, key=lambda x: x[0])
        else:
            ult_fecha = pd.NaT

        # Estado: OBSERVADO tiene prioridad cuando está presente (independiente de la fecha)
        # porque representa el estado crítico actual de la solicitud
        if pd.notna(d_obs):
            estado_col = c_obs
        elif pd.notna(d_eval):
            estado_col = c_eval
        else:
            estado_col = None

        ult_fecha_str = ult_fecha.strftime("%d/%m/%Y") if pd.notna(ult_fecha) else "—"
        estado_str = _DIREH_ETIQUETA.get(estado_col, "—") if estado_col else "Pendiente de evaluación"

        filas.append({
            "N°":                               i,
            "Entidad Solicitante":              _imp_fmt_txt(rd.get(c_ent)),
            "Nombre de la Intervención":        _imp_fmt_txt(rd.get(c_den)),
            "Tipo de Procedimiento":            _imp_fmt_txt(rd.get(c_tsol)),
            "Tipo de Intervención":             _imp_fmt_txt(rd.get(c_tint)),
            "Monto Solicitado":                 _imp_fmt_monto(rd.get(c_mon)),
            "Fecha de Derivación a DIREH":      _imp_fmt_fecha(rd.get(c_deriv)) if c_deriv else "—",
            "Fecha de atención por DIREH":      ult_fecha_str,
            "Estado situacional actual":        estado_str,
        })

    return pd.DataFrame(filas, columns=[
        "N°", "Entidad Solicitante", "Nombre de la Intervención", "Tipo de Procedimiento",
        "Tipo de Intervención", "Monto Solicitado", "Fecha de Derivación a DIREH",
        "Fecha de atención por DIREH", "Estado situacional actual",
    ])


@st.cache_data(show_spinner="Generando Excel DIREH...")
def _direh_a_excel(rep: pd.DataFrame, titulo: str, subtitulo: str) -> bytes:
    from openpyxl.utils import get_column_letter
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    buf = io.BytesIO()
    n_cols = len(rep.columns)
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        rep.to_excel(writer, index=False, sheet_name="DIREH", startrow=3)
        ws = writer.sheets["DIREH"]
        ult_col = get_column_letter(n_cols)
        ws.merge_cells(f"A1:{ult_col}1")
        ws["A1"] = titulo
        ws["A1"].font = Font(bold=True, size=14, color="FFFFFF")
        ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
        ws["A1"].fill = PatternFill("solid", fgColor="1A3A6B")
        ws.row_dimensions[1].height = 24
        ws.merge_cells(f"A2:{ult_col}2")
        ws["A2"] = subtitulo
        ws["A2"].font = Font(size=9, italic=True, color="555555")
        ws["A2"].alignment = Alignment(horizontal="center")
        thin = Side(style="thin", color="B0B0B0")
        borde = Border(left=thin, right=thin, top=thin, bottom=thin)
        for col_idx in range(1, n_cols + 1):
            celda = ws.cell(row=4, column=col_idx)
            celda.font = Font(bold=True, size=9, color="FFFFFF")
            celda.fill = PatternFill("solid", fgColor="1A4F8A")
            celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            celda.border = borde
        ws.row_dimensions[4].height = 42
        for r in range(5, 5 + len(rep)):
            for col_idx in range(1, n_cols + 1):
                celda = ws.cell(row=r, column=col_idx)
                celda.border = borde
                celda.alignment = Alignment(vertical="top", wrap_text=True,
                                            horizontal="center" if col_idx in (1, 6, 7, 8) else "left")
        anchos = [6, 34, 48, 18, 28, 16, 17, 17, 28]
        for idx, a in enumerate(anchos[:n_cols], 1):
            ws.column_dimensions[get_column_letter(idx)].width = a
        ws.freeze_panes = "A5"
    return buf.getvalue()


@st.cache_data(show_spinner="Generando PDF DIREH...")
def _direh_a_pdf(rep: pd.DataFrame, titulo: str, subtitulo: str) -> bytes:
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER

    def esc(x): return str(x).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

    cell  = ParagraphStyle("c", fontName="Helvetica",      fontSize=6,   leading=7)
    headst= ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=6.5, leading=7.5,
                           textColor=colors.white, alignment=TA_CENTER)
    ttl   = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=13,  alignment=TA_CENTER,
                           textColor=colors.HexColor("#1A3A6B"))
    sub   = ParagraphStyle("s", fontName="Helvetica",      fontSize=8,   alignment=TA_CENTER,
                           textColor=colors.HexColor("#555555"))

    heads = list(rep.columns)
    data  = [[Paragraph(esc(h), headst) for h in heads]]
    for _, r in rep.iterrows():
        data.append([Paragraph(esc(r[h]), cell) for h in heads])

    # 9 columnas — total 281 mm (A4 landscape sin márgenes)
    colw = [9*mm, 42*mm, 68*mm, 22*mm, 34*mm, 22*mm, 19*mm, 19*mm, 34*mm]  # = 269 → ajustado a 281
    # Ajuste fino para que sumen exactamente el ancho útil
    colw = [9*mm, 42*mm, 66*mm, 23*mm, 35*mm, 22*mm, 20*mm, 20*mm, 44*mm]  # = 281 mm

    tabla = Table(data, colWidths=colw, repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND",   (0,0),(-1,0), colors.HexColor("#1A3A6B")),
        ("GRID",         (0,0),(-1,-1), 0.3, colors.HexColor("#999999")),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white, colors.HexColor("#eef4fb")]),
        ("VALIGN",       (0,0),(-1,-1),"TOP"),
        ("LEFTPADDING",  (0,0),(-1,-1),2),
        ("RIGHTPADDING", (0,0),(-1,-1),2),
        ("TOPPADDING",   (0,0),(-1,-1),1.5),
        ("BOTTOMPADDING",(0,0),(-1,-1),1.5),
    ]))

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4),
                            leftMargin=8*mm, rightMargin=8*mm, topMargin=10*mm, bottomMargin=9*mm,
                            title=titulo)
    doc.build([Paragraph(esc(titulo), ttl), Spacer(1,2*mm),
               Paragraph(esc(subtitulo), sub), Spacer(1,4*mm), tabla])
    return buf.getvalue()


def _direh_html(rep: pd.DataFrame, titulo: str, subtitulo: str) -> str:
    def esc(x): return str(x).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
    ths   = "".join(f"<th>{esc(c)}</th>" for c in rep.columns)
    filas = "".join(
        "<tr>" + "".join(f"<td>{esc(r[c])}</td>" for c in rep.columns) + "</tr>"
        for _, r in rep.iterrows()
    )
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<title>{esc(titulo)}</title>
<style>
  @page {{ size: A4 landscape; margin: 10mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: Arial,Helvetica,sans-serif; color:#111; margin:0; padding:6px 10px; }}
  h1 {{ color:#1A3A6B; text-align:center; font-size:16px; margin:4px 0; }}
  .sub {{ text-align:center; color:#555; font-size:10px; margin-bottom:10px; }}
  table {{ width:100%; border-collapse:collapse; font-size:8px; table-layout:fixed; }}
  th {{ background:#1A3A6B; color:#fff; padding:4px 3px; border:.5px solid #888;
        text-align:center; vertical-align:middle; }}
  td {{ padding:3px; border:.5px solid #999; vertical-align:top; word-wrap:break-word; }}
  tr:nth-child(even) td {{ background:#eef4fb; }}
  thead {{ display: table-header-group; }}
  td:nth-child(1),td:nth-child(6),td:nth-child(7),td:nth-child(8) {{ text-align:center; }}
  col:nth-child(1){{width:3%}} col:nth-child(2){{width:14%}} col:nth-child(3){{width:22%}}
  col:nth-child(4){{width:8%}} col:nth-child(5){{width:12%}} col:nth-child(6){{width:8%}}
  col:nth-child(7){{width:8%}} col:nth-child(8){{width:8%}} col:nth-child(9){{width:17%}}
</style></head><body>
<h1>{esc(titulo)}</h1><div class="sub">{esc(subtitulo)}</div>
<table><colgroup>{"".join("<col>" for _ in rep.columns)}</colgroup>
<thead><tr>{ths}</tr></thead><tbody>{filas}</tbody></table>
</body></html>"""
