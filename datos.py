"""
FONDES - INDECI | Gestión de datos
Carga de archivos Excel, gestión de usuarios, bitácora de atenciones, notas.
"""

import json
from datetime import datetime
import pandas as pd
import streamlit as st
from config import (
    BASE_DIR, ARCHIVO_BITACORA, ARCHIVO_TIPOS, ARCHIVO_NOTAS,
    ARCHIVO_USUARIOS, TIPOS_DEFAULT, TABS_DISPONIBLES,
    USUARIOS_DEFAULT, PERFILES_DISPONIBLES, SUPER_ADMIN,
    OPERADORES, PROCESOS_FONDES, PROCESOS_REHAB,
)
from utils import _norm_ubigeo, buscar_col


def cargar_tipos():
    if ARCHIVO_TIPOS.exists():
        try:
            with open(ARCHIVO_TIPOS, "r", encoding="utf-8") as f:
                datos = json.load(f)
            if isinstance(datos, list) and datos:
                return datos
        except Exception:
            pass
    with open(ARCHIVO_TIPOS, "w", encoding="utf-8") as f:
        json.dump(TIPOS_DEFAULT, f, ensure_ascii=False, indent=2)
    return TIPOS_DEFAULT.copy()


def cargar_datos():
    def leer(hoja, *nombres):
        """Prueba cada nombre en orden hasta encontrar el archivo.
        Soporta tanto T_xxxx.xlsx (nuevo) como xxxx.xlsx (legado).
        """
        import openpyxl as _opx

        ruta = None
        nombre_usado = None
        for nombre in nombres:
            _p = BASE_DIR / nombre
            if _p.exists():
                ruta = _p
                nombre_usado = nombre
                break

        if ruta is None:
            intentados = " | ".join(nombres)
            raise FileNotFoundError(
                f"No encontré ninguno de estos archivos en {BASE_DIR}:\n"
                f"  Intenté: {intentados}\n"
                f"  Asegúrate de que al menos uno exista en esa carpeta."
            )

        try:
            _wb = _opx.load_workbook(ruta, read_only=True, data_only=True)
            _hojas = _wb.sheetnames
            _wb.close()
        except PermissionError:
            raise PermissionError(
                f"El archivo '{nombre_usado}' está abierto en Excel. "
                f"Ciérralo y vuelve a pulsar 'Recargar datos'."
            )

        # Resolver hoja: nombre exacto → candidatos conocidos → primera hoja
        _hoja_real = None
        if hoja in _hojas:
            _hoja_real = hoja
        else:
            _candidatos_hoja = [
                "VIEW_CONSULTA_SOLICITUD2", "Exportar Hoja de Trabajo",
                "Hoja1", "Sheet1", "Data", "SOLICITUDES", "DATOS", "ALCALDES",
            ]
            for _c in _candidatos_hoja:
                if _c in _hojas:
                    _hoja_real = _c
                    break
            if _hoja_real is None:
                _hoja_real = _hojas[0]

        try:
            df = pd.read_excel(ruta, sheet_name=_hoja_real)
        except PermissionError:
            raise PermissionError(
                f"El archivo '{nombre_usado}' está abierto en Excel. "
                f"Ciérralo y vuelve a pulsar 'Recargar datos'."
            )

        # Limpiar nombres de columnas
        df.columns = [str(c).strip() if pd.notna(c) else f"_col_{i}"
                      for i, c in enumerate(df.columns)]
        df = df[[c for c in df.columns
                 if not c.startswith("Unnamed") and not c.startswith("_col_")]]
        return df

    # Carga principal — busca primero T_xxxx.xlsx, luego el nombre original
    sol = leer("Exportar Hoja de Trabajo", "T_SOLICITUDES.xlsx",  "SOLICITUDES.xlsx")
    usr = leer("Exportar Hoja de Trabajo", "T_ALCALDES.xlsx",     "ALCALDES.xlsx")
    dee = leer("DEE",                      "T_DEE.xlsx",          "DEE.xlsx")
    ubi = leer("Hoja1",                    "T_UBIGEO.xlsx",       "UBIGEO.xlsx")

    # Asistencias (presenciales + virtuales) — opcional, no rompe si falta
    asi_pres = pd.DataFrame()
    asi_virt = pd.DataFrame()
    _candidatos_asi = [
        BASE_DIR / "T_ASISTENCIAS GENERAL AF 2026.xlsx",
        BASE_DIR / "ASISTENCIAS GENERAL AF 2026.xlsx",
        BASE_DIR / "T_ASISTENCIAS GENERAL AF 2025.xlsx",
        BASE_DIR / "ASISTENCIAS GENERAL AF 2025.xlsx",
        BASE_DIR / "T_ASISTENCIAS PRESENCIAL Y VIRTUAL.xlsx",
        BASE_DIR / "ASISTENCIAS PRESENCIAL Y VIRTUAL.xlsx",
        BASE_DIR / "ASISTENCIAS_PRESENCIAL_Y_VIRTUAL.xlsx",
        BASE_DIR.parent / "ASISTENCIAS GENERAL AF 2026.xlsx",
        BASE_DIR.parent / "ASISTENCIAS PRESENCIAL Y VIRTUAL.xlsx",
    ]
    _ruta_asi = next((r for r in _candidatos_asi if r.exists()), None)
    if _ruta_asi is not None:
        # Presenciales: probar "PRESENCIALES 1" y luego "PRESENCIALES"
        for _hoja_pres in ("PRESENCIALES 1", "PRESENCIALES", "Presenciales"):
            try:
                asi_pres = pd.read_excel(_ruta_asi, sheet_name=_hoja_pres)
                asi_pres.columns = [str(c).strip() for c in asi_pres.columns]
                asi_pres["_TIPO_ASI"] = "Presencial"
                break
            except Exception:
                asi_pres = pd.DataFrame()
        # Virtuales: probar variantes de nombre de hoja
        for _hoja_virt in ("VIRTUALES", "Virtuales", "VIRTUAL"):
            try:
                asi_virt = pd.read_excel(_ruta_asi, sheet_name=_hoja_virt)
                asi_virt.columns = [str(c).strip() for c in asi_virt.columns]
                asi_virt["_TIPO_ASI"] = "Virtual"
                break
            except Exception:
                asi_virt = pd.DataFrame()

    def agregar_key(df, candidatos):
        col = buscar_col(df, candidatos)
        if col:
            df = df.copy()
            df["UBIGEO_KEY"] = df[col].apply(_norm_ubigeo)
        else:
            df = df.copy()
            df["UBIGEO_KEY"] = ""
        return df

    sol = agregar_key(sol, ["Código de pliego(UBIGEO)", "UBIGEO"])
    usr = agregar_key(usr, ["UBIGEO"])
    dee = agregar_key(dee, ["UBIGEO"])
    ubi = agregar_key(ubi, ["UBIGEO"])

    # Normalizar UBIGEO_KEY también en asistencias para poder cruzar
    if not asi_pres.empty:
        asi_pres = asi_pres.copy()
        if "UBIGEO" in asi_pres.columns:
            asi_pres["UBIGEO_KEY"] = asi_pres["UBIGEO"].apply(_norm_ubigeo)
        else:
            asi_pres["UBIGEO_KEY"] = ""
    if not asi_virt.empty:
        asi_virt = asi_virt.copy()
        if "UBIGEO" in asi_virt.columns:
            asi_virt["UBIGEO_KEY"] = asi_virt["UBIGEO"].apply(_norm_ubigeo)
        else:
            asi_virt["UBIGEO_KEY"] = ""

    return sol, usr, dee, ubi, asi_pres, asi_virt, _ruta_asi


def guardar_bitacora(registro):
    columnas = ["Timestamp", "Nro Solicitud", "Al otro lado del Teléfono",
                "Municipalidad", "Distrito", "Teléfono", "Tipo de Consulta",
                "¿Se dio respuesta?", "Notas"]
    try:
        if ARCHIVO_BITACORA.exists():
            wb = load_workbook(ARCHIVO_BITACORA)
            ws = wb.active
            # Agregar columna Municipalidad si no existe en el archivo
            if ws.max_row >= 1:
                headers = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
                if "Municipalidad" not in headers:
                    ws.insert_cols(4)
                    ws.cell(1, 4, "Municipalidad")
        else:
            wb = Workbook()
            ws = wb.active
            ws.append(columnas)
        ws.append([registro.get(c, "") for c in columnas])
        wb.save(ARCHIVO_BITACORA)
        return True
    except Exception as e:
        st.error(f"Error al guardar: {e}")
        return False


def generar_ficha_html_standalone(datos, alcalde_nombre, cargo, geo_dict, etapa, fecha_est, eval_final):
    """Genera una página HTML COMPLETA e INDEPENDIENTE con vista previa + botones de impresión/PDF.
    Esta página se abre en una nueva pestaña del navegador."""
    now = datetime.now().strftime("%d/%m/%Y %H:%M")

    def r(k):
        v = datos.get(k)
        if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() in ("", "nan", "None"):
            return "—"
        return str(v).strip()

    def g(k):
        v = geo_dict.get(k)
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return "—"
        return str(v).strip()

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ficha Técnica — Sol. {r('Nro Solicitud')}</title>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:Arial,sans-serif;font-size:11px;color:#222;background:#f5f5f5}}
  .container{{max-width:900px;margin:0 auto;padding:20px}}
  .toolbar{{background:#003366;color:#fff;padding:15px;border-radius:4px 4px 0 0;
            display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between}}
  .toolbar h1{{font-size:16px;margin:0;flex:1}}
  .btn{{padding:8px 16px;background:#fff;color:#003366;border:none;border-radius:4px;
        cursor:pointer;font-weight:bold;font-size:12px;transition:all 0.3s}}
  .btn:hover{{background:#ecf0f1;transform:scale(1.02)}}
  .btn.close{{background:#d32f2f;color:#fff}}
  .btn.close:hover{{background:#c62828}}
  .content{{background:#fff;padding:20px;border-radius:0 0 4px 4px;box-shadow:0 2px 8px rgba(0,0,0,0.1)}}
  .header{{display:flex;justify-content:space-between;align-items:center;
           border-bottom:3px solid #003366;padding-bottom:10px;margin-bottom:14px}}
  .header h2{{color:#003366;font-size:14px}}
  .meta{{text-align:right;font-size:10px;color:#555}}
  .section{{border:1px solid #ccd;border-radius:6px;padding:10px 14px;margin-bottom:12px}}
  .section h3{{font-size:12px;color:#003366;border-bottom:1px solid #dde;
               padding-bottom:4px;margin-bottom:8px}}
  .grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}}
  .grid2{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}
  .f label{{font-size:9px;color:#666;text-transform:uppercase;display:block}}
  .f span{{font-weight:bold;font-size:11px}}
  .badge{{display:inline-block;padding:2px 8px;border-radius:10px;
          font-size:10px;font-weight:bold;background:#d1ecf1;color:#0c5460}}
  .footer{{margin-top:16px;font-size:9px;color:#999;text-align:center;
           border-top:1px solid #ddd;padding-top:8px}}
  @media print{{
    .toolbar{{display:none}}
    .content{{box-shadow:none;padding:0;margin:0}}
    body{{background:#fff;padding:0;margin:0}}
    .container{{max-width:100%;padding:0;margin:0}}
  }}
</style>
</head>
<body>
<div class="container">
  <div class="toolbar">
    <h1>📋 Ficha Técnica — FONDES · INDECI</h1>
    <button class="btn" onclick="window.print()">🖨️ Imprimir / PDF</button>
    <button class="btn close" onclick="window.close()">✕ Cerrar</button>
  </div>
  
  <div class="content">
    <div class="header">
      <div>
        <h2>📋 Ficha Técnica — FONDES · INDECI</h2>
        <div style="font-size:10px;color:#555">Panel de Atención a Alcaldes</div>
      </div>
      <div class="meta">
        <div><strong>N° Solicitud:</strong> {r('Nro Solicitud')}</div>
        <div><strong>Impreso:</strong> {now}</div>
      </div>
    </div>

    <div class="section">
      <h3>🗂️ Datos de la Solicitud</h3>
      <div class="grid">
        <div class="f"><label>N° Solicitud</label><span>{r('Nro Solicitud')}</span></div>
        <div class="f"><label>Tipo de Solicitud</label><span>{r('Tipo Solicitud')}</span></div>
        <div class="f"><label>Etapa Actual</label><span class="badge">{etapa}</span></div>
        <div class="f"><label>Fecha del Estado</label><span>{fecha_est}</span></div>
        <div class="f"><label>Último Evaluador</label><span>{eval_final}</span></div>
        <div class="f"><label>Monto Solicitado</label><span>{r('Monto Financiamiento(Solicitado)')}</span></div>
      </div>
      <div style="margin-top:8px">
        <div class="f"><label>Entidad</label><span>{r('Entidad')}</span></div>
        <div class="f" style="margin-top:6px"><label>Denominación</label>
          <span>{r('Denominación de la intervención')}</span></div>
      </div>
      <div class="grid" style="margin-top:8px">
        <div class="f"><label>Proceso GRD</label><span>{r('Proceso GRD')}</span></div>
        <div class="f"><label>Tipo de Intervención</label><span>{r('Tipo de Intervención')}</span></div>
        <div class="f"><label>Función / Sector</label><span>{r('Funcion')}</span></div>
      </div>
    </div>

    <div class="grid2">
      <div class="section">
        <h3>👤 Alcalde y Distrito</h3>
        <div class="f"><label>Nombres y Apellidos</label><span>{alcalde_nombre}</span></div>
        <div class="f" style="margin-top:5px"><label>Cargo</label><span>{cargo}</span></div>
        <div class="f" style="margin-top:5px"><label>Departamento</label><span>{g('DEPARTAMENETO')}</span></div>
        <div class="f" style="margin-top:5px"><label>Provincia</label><span>{g('PROVINCIA')}</span></div>
        <div class="f" style="margin-top:5px"><label>Distrito</label><span>{g('DISTRITO')}</span></div>
      </div>
      <div class="section">
        <h3>📍 DEE del Expediente</h3>
        <div class="f"><label>Declaratoria</label>
          <span>{datos.get('Declaratoria Estado de Emergencia','—')}</span></div>
        <div class="f" style="margin-top:5px"><label>Tipo de Evento</label>
          <span>{r('Tipo Evento DEE')}</span></div>
        <div class="f" style="margin-top:5px"><label>Tipo de Peligro</label>
          <span>{r('Tipo de Peligro DEE')}</span></div>
        <div class="f" style="margin-top:5px"><label>Fecha Inicio / Fin</label>
          <span>{r('Fecha Inicio DEE')} → {r('Fecha Fin DEE')} ({r('Plazo DEE')} días)</span></div>
      </div>
    </div>

    <div class="footer">
      Generado por el Panel de Atención a Alcaldes · Colaboración de Hector JHON T. · {now}
    </div>
  </div>
</div>

<script>
  document.addEventListener('keydown', function(e) {{
    if (e.key === 'Escape') window.close();
  }});
</script>
</body></html>"""
    return html


def generar_ficha_html(datos, alcalde_nombre, cargo, geo_dict, etapa, fecha_est, eval_final):
    """Genera HTML listo para imprimir/guardar como PDF con la ficha técnica."""
    now = datetime.now().strftime("%d/%m/%Y %H:%M")

    def r(k):
        v = datos.get(k)
        if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() in ("", "nan", "None"):
            return "—"
        return str(v).strip()

    def g(k):
        v = geo_dict.get(k)
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return "—"
        return str(v).strip()

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Ficha Técnica — Sol. {r('Nro Solicitud')}</title>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:Arial,sans-serif;font-size:11px;color:#222;padding:20px;background:#fff}}
  .header{{display:flex;justify-content:space-between;align-items:center;
           border-bottom:3px solid #003366;padding-bottom:10px;margin-bottom:14px}}
  .header h1{{color:#003366;font-size:15px}}
  .meta{{text-align:right;font-size:10px;color:#555}}
  .section{{border:1px solid #ccd;border-radius:6px;padding:10px 14px;margin-bottom:12px}}
  .section h2{{font-size:12px;color:#003366;border-bottom:1px solid #dde;
               padding-bottom:4px;margin-bottom:8px}}
  .grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}}
  .grid2{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}
  .f label{{font-size:9px;color:#666;text-transform:uppercase;display:block}}
  .f span{{font-weight:bold;font-size:11px}}
  .badge{{display:inline-block;padding:2px 8px;border-radius:10px;
          font-size:10px;font-weight:bold;background:#d1ecf1;color:#0c5460}}
  .footer{{margin-top:16px;font-size:9px;color:#999;text-align:center;
           border-top:1px solid #ddd;padding-top:8px}}
  .btn{{padding:6px 18px;background:#003366;color:#fff;border:none;
        border-radius:4px;cursor:pointer;font-size:12px;margin-bottom:12px}}
  @media print{{.btn{{display:none}}}}
</style>
</head>
<body>
<div class="header">
  <div>
    <h1>📋 Ficha Técnica — FONDES · INDECI</h1>
    <div style="font-size:10px;color:#555">Panel de Atención a Alcaldes</div>
  </div>
  <div class="meta">
    <div><strong>N° Solicitud:</strong> {r('Nro Solicitud')}</div>
    <div><strong>Impreso:</strong> {now}</div>
  </div>
</div>
<button class="btn" onclick="window.print()">🖨️ Imprimir / Guardar como PDF</button>

<div class="section">
  <h2>🗂️ Datos de la Solicitud</h2>
  <div class="grid">
    <div class="f"><label>N° Solicitud</label><span>{r('Nro Solicitud')}</span></div>
    <div class="f"><label>Tipo de Solicitud</label><span>{r('Tipo Solicitud')}</span></div>
    <div class="f"><label>Etapa Actual</label><span class="badge">{etapa}</span></div>
    <div class="f"><label>Fecha del Estado</label><span>{fecha_est}</span></div>
    <div class="f"><label>Último Evaluador</label><span>{eval_final}</span></div>
    <div class="f"><label>Monto Solicitado</label><span>{r('Monto Financiamiento(Solicitado)')}</span></div>
  </div>
  <div style="margin-top:8px">
    <div class="f"><label>Entidad</label><span>{r('Entidad')}</span></div>
    <div class="f" style="margin-top:6px"><label>Denominación</label>
      <span>{r('Denominación de la intervención')}</span></div>
  </div>
  <div class="grid" style="margin-top:8px">
    <div class="f"><label>Proceso GRD</label><span>{r('Proceso GRD')}</span></div>
    <div class="f"><label>Tipo de Intervención</label><span>{r('Tipo de Intervención')}</span></div>
    <div class="f"><label>Función / Sector</label><span>{r('Funcion')}</span></div>
  </div>
</div>

<div class="grid2">
  <div class="section">
    <h2>👤 Alcalde y Distrito</h2>
    <div class="f"><label>Nombres y Apellidos</label><span>{alcalde_nombre}</span></div>
    <div class="f" style="margin-top:5px"><label>Cargo</label><span>{cargo}</span></div>
    <div class="f" style="margin-top:5px"><label>Departamento</label><span>{g('DEPARTAMENETO')}</span></div>
    <div class="f" style="margin-top:5px"><label>Provincia</label><span>{g('PROVINCIA')}</span></div>
    <div class="f" style="margin-top:5px"><label>Distrito</label><span>{g('DISTRITO')}</span></div>
  </div>
  <div class="section">
    <h2>📍 DEE del Expediente</h2>
    <div class="f"><label>Declaratoria</label>
      <span>{datos.get('Declaratoria Estado de Emergencia','—')}</span></div>
    <div class="f" style="margin-top:5px"><label>Tipo de Evento</label>
      <span>{r('Tipo Evento DEE')}</span></div>
    <div class="f" style="margin-top:5px"><label>Tipo de Peligro</label>
      <span>{r('Tipo de Peligro DEE')}</span></div>
    <div class="f" style="margin-top:5px"><label>Fecha Inicio / Fin</label>
      <span>{r('Fecha Inicio DEE')} → {r('Fecha Fin DEE')} ({r('Plazo DEE')} días)</span></div>
  </div>
</div>

<div class="footer">
  Generado por el Panel de Atención a Alcaldes · Colaboración de Hector JHON T. · {now}
</div>
</body></html>"""
    return html


def excel_bytes_tabla(df_tabla):
    """Convierte un DataFrame a bytes Excel listos para descargar."""
    import io
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_tabla.to_excel(writer, sheet_name="Solicitudes", index=False)
        ws = writer.sheets["Solicitudes"]
        for col in ws.columns:
            ancho = max((len(str(c.value or "")) for c in col), default=10)
            ws.column_dimensions[col[0].column_letter].width = min(ancho + 3, 60)
    buf.seek(0)
    return buf.read()


def verificar_atencion_duplicada(nro_solicitud, bit_df):
    """Verifica si ya hay atenciones registradas para este N° de solicitud."""
    if bit_df is None or bit_df.empty:
        return 0
    if "Nro Solicitud" not in bit_df.columns:
        return 0
    try:
        anteriores = (
            pd.to_numeric(bit_df["Nro Solicitud"], errors="coerce") == int(nro_solicitud)
        ).sum()
        return int(anteriores)
    except Exception:
        return 0


# ── Notas ─────────────────────────────────────────────────────────────────

def _cargar_notas_raw() -> dict:
    """Lee el archivo JSON de notas. Devuelve dict vacío si no existe."""
    if not ARCHIVO_NOTAS.exists():
        return {}
    try:
        with open(ARCHIVO_NOTAS, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _guardar_notas_raw(data: dict):
    """Escribe el dict completo de notas en el archivo JSON."""
    with open(ARCHIVO_NOTAS, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def cargar_notas(nro_solicitud: int) -> list:
    """Devuelve la lista de notas para una solicitud (más recientes primero)."""
    data = _cargar_notas_raw()
    return list(reversed(data.get(str(nro_solicitud), [])))


def guardar_nota(nro_solicitud: int, autor: str, texto: str, menciones: list):
    """Agrega una nota nueva a la solicitud."""
    data = _cargar_notas_raw()
    clave = str(nro_solicitud)
    if clave not in data:
        data[clave] = []
    data[clave].append({
        "id": len(data[clave]) + 1,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "autor": autor,
        "texto": texto,
        "menciones": menciones,
    })
    _guardar_notas_raw(data)


def eliminar_nota(nro_solicitud: int, nota_id: int):
    """Elimina una nota por su ID."""
    data = _cargar_notas_raw()
    clave = str(nro_solicitud)
    if clave in data:
        data[clave] = [n for n in data[clave] if n.get("id") != nota_id]
        _guardar_notas_raw(data)


def extraer_menciones(texto: str) -> list:
    """Extrae @menciones del texto de la nota."""
    import re
    return re.findall(r"@(\w+)", texto)


def render_notas(nro_solicitud: int, key_prefix: str = ""):
    """Renderiza el panel de notas internas para una solicitud."""
    notas = cargar_notas(nro_solicitud)

    st.markdown("#### 📝 Notas Internas del Equipo")

    # Formulario para nueva nota
    with st.form(f"form_nota_{key_prefix}_{nro_solicitud}", clear_on_submit=True):
        col_a, col_b = st.columns([3, 1])
        with col_a:
            texto_nota = st.text_area(
                "Nueva nota",
                placeholder="Escribe tu nota... Usa @Nombre para mencionar a un colega.",
                height=90,
                label_visibility="collapsed",
            )
        with col_b:
            autor_nota = st.selectbox(
                "Tu nombre",
                OPERADORES,
                key=f"autor_{key_prefix}_{nro_solicitud}",
            )
            submitted = st.form_submit_button(
                "💬 Agregar nota",
                use_container_width=True,
                type="primary",
            )

        if submitted:
            if not texto_nota.strip():
                st.error("⚠️ Escribe algo antes de guardar.")
            else:
                menciones = extraer_menciones(texto_nota)
                guardar_nota(nro_solicitud, autor_nota, texto_nota.strip(), menciones)
                st.success("✅ Nota guardada.")
                st.rerun()

    # Mostrar notas existentes
    if not notas:
        st.caption("Sin notas aún. Sé el primero en agregar una.")
    else:
        st.caption(f"{len(notas)} nota(s) registrada(s)")
        for nota in notas:
            _ts = nota.get("timestamp", "")
            _autor = nota.get("autor", "?")
            _texto = nota.get("texto", "")
            _menciones = nota.get("menciones", [])
            _id = nota.get("id", 0)

            # Resaltar @menciones en el texto
            _texto_html = _texto
            for m in _menciones:
                _texto_html = _texto_html.replace(
                    f"@{m}",
                    f"<span style='background:#dbeafe;color:#1e40af;"
                    f"padding:1px 5px;border-radius:4px;font-weight:600'>@{m}</span>"
                )

            with st.container(border=True):
                h1, h2 = st.columns([5, 1])
                with h1:
                    st.markdown(
                        f"**{_autor}** &nbsp;·&nbsp; "
                        f"<span style='color:#888;font-size:11px'>{_ts}</span>",
                        unsafe_allow_html=True,
                    )
                with h2:
                    if st.button(
                        "🗑️", key=f"del_nota_{key_prefix}_{nro_solicitud}_{_id}",
                        help="Eliminar esta nota"
                    ):
                        eliminar_nota(nro_solicitud, _id)
                        st.rerun()

                st.markdown(
                    f"<div style='margin-top:4px;font-size:13px'>{_texto_html}</div>",
                    unsafe_allow_html=True,
                )
                if _menciones:
                    st.caption(f"Menciona a: {', '.join(['@' + m for m in _menciones])}")


# ── Usuarios ──────────────────────────────────────────────────────────────

def _cargar_usuarios():
    """Carga usuarios desde Excel. Si no existe, crea con defaults."""
    if ARCHIVO_USUARIOS.exists():
        try:
            df = pd.read_excel(ARCHIVO_USUARIOS)
            df.columns = [str(c).strip() for c in df.columns]
            usuarios = {}
            for _, row in df.iterrows():
                uname = str(row.get("usuario","")).strip().lower()
                if not uname:
                    continue
                tabs_raw = str(row.get("tabs",""))
                tabs_list = [t.strip() for t in tabs_raw.split("|") if t.strip()] if tabs_raw != "nan" else TABS_DISPONIBLES.copy()
                usuarios[uname] = {
                    "password": str(row.get("password","")),
                    "perfil":   str(row.get("perfil","FONDES")),
                    "nombre":   str(row.get("nombre", uname)),
                    "activo":   bool(row.get("activo", True)),
                    "tabs":     tabs_list,
                }
            return usuarios
        except Exception:
            pass
    _guardar_usuarios(USUARIOS_DEFAULT)
    return {k: {**v, "tabs": v["tabs"].split("|")} for k,v in USUARIOS_DEFAULT.items()}

def _guardar_usuarios(data):
    """Guarda usuarios en Excel."""
    try:
        rows = []
        for uname, udata in data.items():
            tabs_val = udata.get("tabs", TABS_DISPONIBLES)
            if isinstance(tabs_val, list):
                tabs_val = "|".join(tabs_val)
            rows.append({
                "usuario":  uname,
                "password": udata.get("password",""),
                "perfil":   udata.get("perfil","FONDES"),
                "nombre":   udata.get("nombre", uname),
                "activo":   udata.get("activo", True),
                "tabs":     tabs_val,
            })
        df = pd.DataFrame(rows)
        df.to_excel(ARCHIVO_USUARIOS, index=False)
        return True
    except Exception:
        return False

# Procesos que ve cada perfil
PROCESOS_FONDES = ["RESPUESTA", "REDUCCIÓN DEL RIESGO", "RECONSTRUCCIÓN"]
PROCESOS_REHAB  = ["REHABILITACIÓN"]

def filtrar_por_perfil(df, perfil, col_proceso="Proceso GRD"):
    """Filtra el DataFrame según el perfil del usuario."""
    if perfil == "ADMIN" or col_proceso not in df.columns:
        return df
    if perfil == "FONDES":
        return df[df[col_proceso].isin(PROCESOS_FONDES)].copy()
    if perfil == "REHABILITACIÓN":
        return df[df[col_proceso].isin(PROCESOS_REHAB)].copy()
    return df


def pantalla_login():
    """Muestra la pantalla de inicio de sesión."""
    st.markdown("""
    <style>
    .login-box{max-width:420px;margin:60px auto;padding:40px;
        border-radius:16px;border:1px solid var(--color-border-secondary);
        background:var(--color-background-secondary);text-align:center}
    .login-title{font-size:1.6rem;font-weight:700;color:#003366;margin-bottom:4px}
    .login-sub{font-size:0.9rem;color:var(--color-text-secondary);margin-bottom:24px}
    </style>
    """, unsafe_allow_html=True)

    col_c, col_mid, col_d = st.columns([1, 2, 1])
    with col_mid:
        st.markdown('<div class="login-box">', unsafe_allow_html=True)
        st.markdown('<div class="login-title">📞 FONDES — Demo</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-sub">Panel de Atención a Alcaldes (Portafolio)<br>Datos 100% ficticios — Ingrese sus credenciales</div>', unsafe_allow_html=True)
        st.info("🧪 **Demo pública** — usuario: `demo` / contraseña: `demo2026` (perfil Admin)\n\nTambién puedes usar `fondes` / `demo2026` o `rehab` / `demo2026`.")

        with st.form("form_login", clear_on_submit=False):
            usuario = st.text_input("👤 Usuario", placeholder="usuario", key="login_user").strip().lower()
            password = st.text_input("🔒 Contraseña", type="password", placeholder="••••••••", key="login_pass")
            submitted = st.form_submit_button("Ingresar →", type="primary", use_container_width=True)

        if submitted:
            # Verificar super-admin primero
            if usuario == SUPER_ADMIN["usuario"] and password == SUPER_ADMIN["password"]:
                st.session_state["login_ok"]       = True
                st.session_state["perfil_usuario"] = "ADMIN"
                st.session_state["nombre_usuario"] = "Administrador"
                st.session_state["icon_usuario"]   = "🔑"
                st.session_state["tabs_usuario"]   = TABS_DISPONIBLES.copy()
                st.rerun()
            else:
                # Verificar usuarios del JSON
                _usuarios = _cargar_usuarios()
                if usuario in _usuarios:
                    _u = _usuarios[usuario]
                    if _u.get("activo", True) and _u["password"] == password:
                        _perfil = _u["perfil"]
                        st.session_state["login_ok"]       = True
                        st.session_state["perfil_usuario"] = _perfil
                        st.session_state["nombre_usuario"] = _u.get("nombre", usuario)
                        st.session_state["icon_usuario"]   = "📞" if _perfil=="FONDES" else "🏗️" if _perfil=="REHABILITACIÓN" else "🔑"
                        st.session_state["tabs_usuario"]   = _u.get("tabs", TABS_DISPONIBLES.copy())
                        st.rerun()
                    elif not _u.get("activo", True):
                        st.error("❌ Usuario desactivado. Contacte al administrador.")
                    else:
                        st.error("❌ Usuario o contraseña incorrectos")
                else:
                    st.error("❌ Usuario o contraseña incorrectos")

        st.markdown('</div>', unsafe_allow_html=True)
