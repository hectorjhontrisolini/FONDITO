"""
FONDES - INDECI | Funciones utilitarias
Helpers de normalización, búsqueda de columnas, formateo de campos.
"""

import re
from datetime import datetime
import pandas as pd
import streamlit as st
from config import _COLS_FLUJO


def _norm_ubigeo(valor):
    try:
        if pd.isna(valor):
            return ""
    except Exception:
        pass
    try:
        return str(int(float(valor))).zfill(6)
    except Exception:
        return str(valor).strip().zfill(6)


def buscar_col(df, candidatos):
    """Devuelve el nombre real de la primera columna que coincida con algún candidato."""
    cols = {str(c).lower().strip(): c for c in df.columns if pd.notna(c)}
    for nombre in candidatos:
        clave = str(nombre).lower().strip()
        if clave in cols:
            return cols[clave]
        for k, v in cols.items():
            if clave in k:
                return v
    return None


def fmt(valor, default="—"):
    try:
        if pd.isna(valor):
            return default
    except Exception:
        pass
    texto = str(valor).strip()
    if not texto or texto in ("nan", "None"):
        return default
    if isinstance(valor, (pd.Timestamp, datetime)):
        return valor.strftime("%d/%m/%Y")
    return texto


def campo(label, valor):
    color_value = "#e00000" if label == "Tipo de Solicitud" else "#111"
    st.markdown(
        f'<p class="ficha-label">{label}</p>'
        f'<p class="ficha-value" style="color:{color_value}">{fmt(valor)}</p>',
        unsafe_allow_html=True,
    )


def _calcular_etapa_fila(row_dict):
    """Calcula la etapa actual de una solicitud recorriendo _COLS_FLUJO."""
    for ne, cf in _COLS_FLUJO:
        v = row_dict.get(cf)
        if v is not None and str(v).strip() not in ("", " ", "nan", "None", "NaT"):
            return ne
    return "—"


def _calcular_ultima_fecha_fila(row_dict):
    """Devuelve como string (dd/mm/aaaa) el valor de la última columna de fecha con dato."""
    for _ne, cf in _COLS_FLUJO:
        v = row_dict.get(cf)
        if v is not None and str(v).strip() not in ("", " ", "nan", "None", "NaT"):
            d = pd.to_datetime(v, dayfirst=True, errors="coerce")
            return d.strftime("%d/%m/%Y") if pd.notna(d) else str(v).strip()
    return "—"


def _imp_fmt_fecha(v):
    d = pd.to_datetime(v, dayfirst=True, errors="coerce")
    return d.strftime("%d/%m/%Y") if pd.notna(d) else "—"


def _imp_fmt_monto(v):
    """Normaliza el monto (puede venir como número o como texto 'S/.   890,784.88')."""
    import re as _re
    if v is None:
        return "—"
    s = str(v).strip()
    if not s or s.lower() in ("nan", "none", "nat"):
        return "—"
    s2 = _re.sub(r"(?i)s/\.?", "", s).strip()
    num = s2.replace(" ", "").replace(",", "")
    try:
        return f"S/ {float(num):,.2f}"
    except Exception:
        return _re.sub(r"\s+", " ", s)


def _imp_fmt_txt(v):
    if v is None:
        return "—"
    t = str(v).strip()
    return t if t and t.lower() not in ("nan", "none", "nat") else "—"
