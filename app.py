"""
FONDES - INDECI | Panel de Atención Telefónica a Alcaldes
Versión 5.0 — Arquitectura modular
"""

import json
from datetime import datetime
from pathlib import Path
import pandas as pd
import streamlit as st
from openpyxl import Workbook, load_workbook
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ── Módulos propios ──────────────────────────────────────────────────────────
from config import (
    BASE_DIR, ARCHIVO_BITACORA, ARCHIVO_TIPOS, ARCHIVO_NOTAS,
    OPERADORES, INFOGRAFIAS, TIPOS_DEFAULT, CSS_GLOBAL,
    TABS_DISPONIBLES, PERFILES_DISPONIBLES, SUPER_ADMIN,
    PROCESOS_FONDES, PROCESOS_REHAB,
)
from utils import buscar_col, fmt, campo, _norm_ubigeo
from datos import (
    cargar_datos, cargar_tipos, guardar_bitacora,
    pantalla_login, filtrar_por_perfil, _cargar_notas_raw,
)
from alertas import obtener_alertas
from pestanas.fichas import _renderizar_ficha_360, _renderizar_reporte_departamento
from pestanas.tabs_main import render_tab1, render_tab2, render_tab3
from pestanas.tabs_consultas import render_tab4, render_tab5
from pestanas.tabs_asistencias import render_tab6
from pestanas.tabs_impresiones import render_tab_impresiones
from pestanas.tabs_admin import render_tab_admin, render_tab9


# ── Configuración de página (DEBE ser la primera llamada a st) ───────────────
st.set_page_config(
    page_title="FONDES - Atención a Alcaldes",
    page_icon="📞",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(CSS_GLOBAL, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#  FUNCIÓN PRINCIPAL
# ══════════════════════════════════════════════════════════════════════════════

def main():
    # ── Login ────────────────────────────────────────────────────────────────
    if not st.session_state.get("login_ok", False):
        pantalla_login()
        return

    _perfil = st.session_state.get("perfil_usuario", "FONDES")
    _nombre = st.session_state.get("nombre_usuario", "")
    _icon   = st.session_state.get("icon_usuario", "📞")

    # ── Carga de datos ───────────────────────────────────────────────────────
    try:
        sol_df_raw, usr_df, dee_df, ubi_df, asi_pres_df, asi_virt_df, _ruta_asi = cargar_datos()
    except Exception as e:
        st.error(f"❌ Error cargando datos: {e}")
        st.stop()

    _col_proc = buscar_col(sol_df_raw, ["Proceso GRD"])
    sol_df = filtrar_por_perfil(sol_df_raw, _perfil, _col_proc or "Proceso GRD")

    # Fecha de última actualización
    _fecha_act_str = ""
    try:
        _cols_f = [c for c in sol_df.columns if str(c).startswith("Fecha") and "DEE" not in str(c)]
        _fechas = pd.concat([pd.to_datetime(sol_df[c], dayfirst=True, errors="coerce") for c in _cols_f], ignore_index=True)
        _max_f = _fechas.max()
        if pd.notna(_max_f):
            _fecha_act_str = f"🕒 Actualizado: {_max_f.strftime('%d/%m/%Y %H:%M')}"
    except Exception:
        pass

    # ── Encabezado ───────────────────────────────────────────────────────────
    _titulo = ("FONDES — Atención a Alcaldes" if _perfil == "FONDES" else
               "REHABILITACIÓN — Atención a Alcaldes" if _perfil == "REHABILITACIÓN" else
               "FONDES + REHABILITACIÓN — Vista Admin")
    _color = "#003366" if _perfil == "FONDES" else "#1A6B3C" if _perfil == "REHABILITACIÓN" else "#5D0000"

    st.markdown(
        f"""<div style="display:flex;align-items:center;gap:10px;padding:4px 0 2px 0;margin-bottom:0">
        <span style="font-size:1.6rem;line-height:1">{_icon}</span>
        <span class="main-title" style="font-size:1.45rem;font-weight:700;color:{_color};line-height:1">{_titulo}</span>
        <span style="margin-left:auto;font-size:0.78rem;color:#555;white-space:nowrap">{_fecha_act_str}</span>
        </div>""",
        unsafe_allow_html=True,
    )
    st.divider()

    # ── Sidebar ─────────────────────────────────────────────────────────────
    # Sidebar
    with st.sidebar:
        # ── Info de usuario y logout ────────────────────────────────────────
        _badge_color = "#003366" if _perfil == "FONDES" else "#1A6B3C" if _perfil == "REHABILITACIÓN" else "#5D0000"
        st.markdown(
            f"""<div style="display:flex;align-items:center;justify-content:space-between;
            padding:8px 10px;border-radius:8px;background:{_badge_color}20;
            border:1px solid {_badge_color}40;margin-bottom:10px">
            <div>
              <div style="font-size:11px;color:{_badge_color};font-weight:600">{_icon} {_nombre}</div>
              <div style="font-size:10px;color:#666">Perfil: {_perfil}</div>
            </div>
            </div>""",
            unsafe_allow_html=True,
        )
        if st.button("🚪 Cerrar sesión", use_container_width=True, key="btn_logout"):
            for k in ["login_ok","perfil_usuario","nombre_usuario","icon_usuario",
                      "solicitud","ficha360_muni","ficha360_tab_activa","vista_rapida",
                      "alertas_sistema","desglose_activo"]:
                st.session_state.pop(k, None)
            st.rerun()
        st.divider()

        st.markdown("### 🔎 Búsqueda")
        with st.form("form_busqueda", clear_on_submit=False):
            nro_input = st.text_input("N° Solicitud", placeholder="Ej: 263")
            buscar = st.form_submit_button("🔍 Buscar", type="primary", use_container_width=True)

        # ── Buscador por municipalidad ──────────────────────────────────────
        st.markdown("##### 🏛️ Buscar por Municipalidad")
        _col_ent_sb  = buscar_col(sol_df, ["Entidad"])
        _col_dist_sb = buscar_col(sol_df, ["DISTRITO", "Distrito"])
        _col_prov_sb = buscar_col(sol_df, ["PROVINCIA", "Provincia"])
        _col_dep_sb  = buscar_col(sol_df, ["DEPARTAMENTO", "Departamento"])

        # Construir tabla única de municipalidades con contexto geográfico
        # Deduplicar por Entidad+Distrito+Provincia para conservar homónimos en distintos lugares
        if _col_ent_sb:
            _cols_geo = [c for c in [_col_ent_sb, _col_dist_sb, _col_prov_sb, _col_dep_sb] if c]
            _subset_dup = [c for c in [_col_ent_sb, _col_dist_sb, _col_prov_sb] if c]
            _geo_df = sol_df[_cols_geo].drop_duplicates(subset=_subset_dup).dropna(subset=[_col_ent_sb]).copy()
            _geo_df[_col_ent_sb] = _geo_df[_col_ent_sb].astype(str).str.strip()
        else:
            _geo_df = pd.DataFrame()

        _muni_query = st.text_input(
            "Nombre, distrito, provincia o departamento",
            placeholder="Ej: SAN MIGUEL, ANDINA NORTE, VALLE HERMOSO...",
            key="sb_muni_query",
            label_visibility="collapsed",
        ).strip().upper()

        _muni_opciones = []  # lista de (clave_compuesta, entidad_real, etiqueta_display, score)
        if _muni_query and len(_muni_query) >= 3 and not _geo_df.empty:
            for _, _row in _geo_df.iterrows():
                _ent  = str(_row[_col_ent_sb]).upper()
                _dist = str(_row.get(_col_dist_sb, "")).upper() if _col_dist_sb else ""
                _prov = str(_row.get(_col_prov_sb, "")).upper() if _col_prov_sb else ""
                _dep  = str(_row.get(_col_dep_sb,  "")).upper() if _col_dep_sb  else ""

                _score = 0
                if _muni_query == _dist:   _score = 40
                elif _muni_query == _prov: _score = 30
                elif _muni_query == _dep:  _score = 20
                elif _muni_query in _dist: _score = 16
                elif _muni_query in _prov: _score = 12
                elif _muni_query in _dep:  _score = 8
                elif _muni_query in _ent:  _score = 4

                if _score == 0:
                    continue

                _nombre_corto = _ent.replace("MUNICIPALIDAD DISTRITAL DE ","").replace("MUNICIPALIDAD PROVINCIAL DE ","P. ").replace("MUNICIPALIDAD ","")
                _geo_tag = " · ".join(filter(lambda x: x and x.upper() not in ("NAN",""),
                    [str(_row.get(_col_dist_sb,"")).strip() if _col_dist_sb else "",
                     str(_row.get(_col_prov_sb,"")).strip() if _col_prov_sb else "",
                     str(_row.get(_col_dep_sb, "")).strip() if _col_dep_sb  else ""]))
                _label = f"{_nombre_corto}  —  {_geo_tag}" if _geo_tag else _nombre_corto
                # Clave compuesta para distinguir homónimos
                _clave = f"{_row[_col_ent_sb]}|||{str(_row.get(_col_dist_sb,'')).strip()}|||{str(_row.get(_col_prov_sb,'')).strip()}"
                _muni_opciones.append((_clave, _row[_col_ent_sb], _label, _score))

            _muni_opciones.sort(key=lambda x: -x[3])
            _muni_opciones = _muni_opciones[:30]

        _muni_sel_sb = None
        if _muni_opciones:
            _keys   = ["— Seleccione —"] + [o[0] for o in _muni_opciones]
            _labels = {"— Seleccione —": "— Seleccione —"}
            for o in _muni_opciones:
                _labels[o[0]] = o[2]
            _clave_sel = st.selectbox(
                "Selecciona",
                _keys,
                key="sb_muni_sel",
                label_visibility="collapsed",
                format_func=lambda x: _labels.get(x, x),
            )
            if _clave_sel and _clave_sel != "— Seleccione —":
                # Extraer entidad, distrito y provincia de la clave compuesta
                _partes = _clave_sel.split("|||")
                _ent_real  = _partes[0]
                _dist_real = _partes[1] if len(_partes) > 1 else ""
                _prov_real = _partes[2] if len(_partes) > 2 else ""
                if st.button("🔭 Ver Ficha 360°", type="primary", use_container_width=True, key="sb_muni_btn"):
                    st.session_state["ficha360_muni"]  = _ent_real
                    st.session_state["ficha360_dist"]  = _dist_real
                    st.session_state["ficha360_prov"]  = _prov_real
                    st.session_state["ficha360_tab_activa"] = True
                    st.session_state["solicitud"] = None
                    st.rerun()
        elif _muni_query and len(_muni_query) >= 3:
            st.caption("Sin coincidencias. Intenta con el distrito, provincia o departamento.")

        st.divider()

        # ── Accesos rápidos ─────────────────────────────────────────────────
        st.markdown("##### ⚡ Acciones rápidas")
        if st.button("📝 Registrar Atención", use_container_width=True, key="sb_btn_atencion",
                     help="Registrar una atención telefónica"):
            st.session_state["vista_rapida"] = "registro_atencion"
            st.session_state["solicitud"] = None
            st.session_state["ficha360_tab_activa"] = False
            st.rerun()
        if st.button("🆕 Nueva Consulta sin Solicitud", use_container_width=True, key="sb_btn_nueva",
                     help="Municipalidad que llama por primera vez o sin número de solicitud"):
            st.session_state["vista_rapida"] = "nueva_consulta"
            st.session_state["solicitud"] = None
            st.session_state["ficha360_tab_activa"] = False
            st.rerun()
        if st.button("🗺️ Reporte por Departamento", use_container_width=True, key="sb_btn_reporte_dep",
                     help="Análisis integral por departamento y provincia"):
            st.session_state["vista_rapida"] = "reporte_departamento"
            st.session_state["solicitud"] = None
            st.session_state["ficha360_tab_activa"] = False
            st.rerun()

        st.divider()

        _col_aprob = buscar_col(sol_df, ["Aprobado/Rechazado"])
        _sol_total   = len(sol_df)
        _sol_aprob   = int(sol_df[_col_aprob].astype(str).str.strip().str.contains("^Aprobado$",  na=False, regex=True).sum()) if _col_aprob else 0
        _sol_rech    = int(sol_df[_col_aprob].astype(str).str.strip().str.contains("^Rechazado$", na=False, regex=True).sum()) if _col_aprob else 0
        _sol_proceso = _sol_total - _sol_aprob - _sol_rech

        # DEE vigentes = distritos únicos con Fecha Termino >= hoy
        # Se deduplica por UBIGEO para evitar contar filas duplicadas del mismo DS
        _dee_vigentes = 0
        _col_fin_dee_sb = buscar_col(dee_df, ["Fecha Termino", "Fecha Fin"])
        _col_ubi_dee    = buscar_col(dee_df, ["UBIGEO"])
        if _col_fin_dee_sb:
            _dee_tmp = dee_df.copy()
            _dee_tmp["_fin"] = pd.to_datetime(_dee_tmp[_col_fin_dee_sb], dayfirst=True, errors="coerce")
            _dee_vig = _dee_tmp[_dee_tmp["_fin"] >= pd.Timestamp.now()]
            if _col_ubi_dee:
                _dee_vigentes = _dee_vig[_col_ubi_dee].nunique()
            else:
                _dee_vigentes = len(_dee_vig)

        # Municipalidades con solicitudes en proceso
        _sol_en_proc = sol_df[~sol_df[_col_aprob].astype(str).str.contains("Aprobado|Rechazado", na=False, regex=True)] if _col_aprob else pd.DataFrame()
        _col_ubi_sol = buscar_col(sol_df, ["Código de pliego(UBIGEO)"])
        _muni_proc = _sol_en_proc[_col_ubi_sol].nunique() if (_col_ubi_sol and not _sol_en_proc.empty) else 0

        _col_func_s = buscar_col(usr_df, ["FUNCIONARIO"])
        _col_ubi_u  = buscar_col(usr_df, ["UBIGEO"])
        _muni_usr = usr_df[usr_df[_col_func_s] == "ALCALDE"][_col_ubi_u].nunique() if (_col_func_s and _col_ubi_u) else 0

        mc1, mc2 = st.columns(2)
        with mc1:
            st.markdown("**📊 Total**")
            st.metric("Solicitudes",  f"{_sol_total:,}")
            st.metric("DEE vigentes", f"{_dee_vigentes:,}")
            st.metric("Distritos",    f"{len(ubi_df):,}")
        with mc2:
            st.markdown("**🔄 En proceso**")
            st.metric("Sol. en proceso",  f"{_sol_proceso:,}")
            st.metric("Mun. en proceso",  f"{_muni_proc:,}")
            st.metric("Mun. con usuario", f"{_muni_usr:,}")

        # Notas totales del sistema
        try:
            _notas_raw = _cargar_notas_raw()
            _total_notas = sum(len(v) for v in _notas_raw.values())
            _sols_con_notas = len(_notas_raw)
            if _total_notas > 0:
                st.metric("💬 Notas internas", f"{_total_notas:,}",
                          help=f"En {_sols_con_notas} solicitud(es)")
        except Exception:
            pass

        st.divider()
        if st.button("🔄 Recargar datos", use_container_width=True):
            st.cache_data.clear()
            if "alertas_sistema" in st.session_state:
                del st.session_state["alertas_sistema"]
            st.rerun()

        # ── Directorio telefónico ─────────────────────────────────────────────
        st.divider()
        st.markdown("### 📱 Buscar Teléfono")
        tel_input = st.text_input(
            "Número de teléfono",
            placeholder="Ej: 987654321",
            key="sidebar_tel",
        )
        if tel_input.strip() and ARCHIVO_BITACORA.exists():
            try:
                _bit_tel = pd.read_excel(ARCHIVO_BITACORA)
                if "Teléfono" in _bit_tel.columns:
                    _mask_tel = _bit_tel["Teléfono"].astype(str).str.contains(
                        tel_input.strip(), na=False, regex=False
                    )
                    _res_tel = _bit_tel[_mask_tel]
                    if not _res_tel.empty:
                        st.success(f"\u2705 {len(_res_tel)} registro(s)")
                        for _, _r in _res_tel.iterrows():
                            _nom = fmt(_r.get("Al otro lado del Tel\u00e9fono"))
                            _dis = fmt(_r.get("Distrito"))
                            _nro = fmt(_r.get("Nro Solicitud"))
                            _tst = fmt(_r.get("Timestamp"))
                            st.markdown(f"**{_nom}** | {_dis} | Sol.#{_nro} | {_tst}")
                            st.markdown("---")
                    else:
                        st.caption("Sin resultados.")
            except Exception:
                st.caption("Error leyendo bitácora.")

        # ── Infografías ───────────────────────────────────────────────────────
        st.divider()
        st.markdown("### 📊 Infografías de Ayuda")
        for titulo, ruta in INFOGRAFIAS.items():
            if ruta.exists():
                if st.button(titulo, key=f"inf_{titulo}", use_container_width=True):
                    st.session_state["infografia_activa"] = titulo
            else:
                st.caption(f"⚠️ {titulo}")

    # Diálogo de infografía (fuera del sidebar, cubre la pantalla sin borrar contenido)
    if "infografia_activa" in st.session_state:
        titulo_activo = st.session_state["infografia_activa"]
        ruta_activa = INFOGRAFIAS[titulo_activo]

        @st.dialog(titulo_activo, width="large")
        def mostrar_infografia():
            st.image(str(ruta_activa), use_container_width=True)

        mostrar_infografia()
        del st.session_state["infografia_activa"]

    # Estado sesión
    if "solicitud" not in st.session_state:
        st.session_state.solicitud = None

    # Búsqueda
    if buscar and nro_input.strip():
        try:
            nro = int(nro_input.strip())
            col_nro = buscar_col(sol_df, ["Nro Solicitud", "Nro"])
            if col_nro is None:
                st.error(f"❌ No encontré columna de N° Solicitud. Columnas: {list(sol_df.columns[:10])}")
                st.stop()

            # Convertir la columna a numérico para comparar correctamente
            mascara = pd.to_numeric(sol_df[col_nro], errors="coerce") == nro
            match = sol_df[mascara]

            if match.empty:
                st.warning(f"⚠️ No se encontró N° {nro}")
                st.session_state.solicitud = None
            else:
                st.session_state.solicitud = match.iloc[0].to_dict()
        except Exception as e:
            st.error(f"❌ Error en búsqueda: {e}")
            st.session_state.solicitud = None

    # Calcular alertas globales (se calcula una vez por sesión)
    if "alertas_sistema" not in st.session_state:
        st.session_state.alertas_sistema = obtener_alertas(sol_df)
    alertas = st.session_state.alertas_sistema

    # ── Vista rápida: Registro de Atención desde pantalla inicial ────────────
    _vista_rapida = st.session_state.get("vista_rapida", "")

    if _vista_rapida == "registro_atencion":
        col_back, col_title = st.columns([1, 6])
        with col_back:
            if st.button("← Volver", key="back_registro"):
                st.session_state["vista_rapida"] = ""
                st.rerun()
        with col_title:
            st.markdown("## 📝 Registro de Atención Telefónica")

        tipos = cargar_tipos()
        _col_ent_ra = buscar_col(sol_df, ["Entidad"])
        _lista_ent_ra = sorted(sol_df[_col_ent_ra].dropna().astype(str).str.strip().unique().tolist()) if _col_ent_ra else []

        with st.form("form_atencion_rapida", clear_on_submit=True):
            ra1, ra2, ra3 = st.columns(3)
            with ra1:
                nro_ra = st.text_input("N° Solicitud (si tiene)", placeholder="Dejar vacío si no tiene")
            with ra2:
                persona_ra = st.text_input("👤 Quien llama *", placeholder="Nombre completo")
            with ra3:
                telefono_ra = st.text_input("📱 Teléfono *")

            ra4, ra5 = st.columns(2)
            with ra4:
                muni_ra = st.selectbox("🏛️ Municipalidad", ["— Seleccione —"] + _lista_ent_ra,
                                       format_func=lambda x: x.replace("MUNICIPALIDAD ","") if x != "— Seleccione —" else x)
            with ra5:
                tipo_ra = st.selectbox("Tipo de Consulta", tipos)

            respuesta_ra = st.toggle("✅ ¿Se dio respuesta?", value=True)
            notas_ra = st.text_area("🗒️ Notas *", height=120, placeholder="Detalle de la consulta...")

            if st.form_submit_button("💾 Guardar atención", type="primary", use_container_width=True):
                if not persona_ra.strip():
                    st.error("⚠️ Indica quién llama")
                elif not telefono_ra.strip():
                    st.error("⚠️ Teléfono obligatorio")
                elif not notas_ra.strip():
                    st.error("⚠️ Notas obligatorias")
                else:
                    _muni_guardar = muni_ra if muni_ra != "— Seleccione —" else ""
                    registro = {
                        "Timestamp":                  datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "Nro Solicitud":              nro_ra.strip() if nro_ra.strip() else "S/N",
                        "Al otro lado del Teléfono":  persona_ra.strip(),
                        "Municipalidad":              _muni_guardar,
                        "Teléfono":                   telefono_ra.strip(),
                        "Tipo de Consulta":           tipo_ra,
                        "¿Se dio respuesta?":         "Sí" if respuesta_ra else "No",
                        "Notas":                      notas_ra.strip(),
                    }
                    if guardar_bitacora(registro):
                        st.success("✅ Atención guardada correctamente")
                        st.balloons()
        return

    # ── Vista rápida: Nueva Consulta sin número de solicitud ─────────────────
    if _vista_rapida == "nueva_consulta":
        col_back, col_title = st.columns([1, 6])
        with col_back:
            if st.button("← Volver", key="back_nueva"):
                st.session_state["vista_rapida"] = ""
                st.rerun()
        with col_title:
            st.markdown("## 🆕 Nueva Consulta — Sin Número de Solicitud")
        st.info("💡 Usa este formulario cuando una municipalidad llama por primera vez o para una consulta general sin solicitud registrada en FONDES.")

        tipos = cargar_tipos()
        _col_ent_nc  = buscar_col(sol_df, ["Entidad"])
        _col_dist_nc = buscar_col(sol_df, ["DISTRITO"])
        _col_prov_nc = buscar_col(sol_df, ["PROVINCIA"])
        _col_dep_nc  = buscar_col(sol_df, ["DEPARTAMENTO"])

        # Buscador de municipalidad con contexto geográfico
        _q_nc = st.text_input("🔍 Buscar municipalidad", placeholder="Escribe nombre, distrito, provincia...",
                              key="nc_query").strip().upper()
        _opciones_nc = []
        if _q_nc and len(_q_nc) >= 3 and _col_ent_nc:
            _subset_nc = [c for c in [_col_ent_nc, _col_dist_nc, _col_prov_nc] if c]
            _geo_nc = sol_df[[c for c in [_col_ent_nc, _col_dist_nc, _col_prov_nc, _col_dep_nc] if c]]\
                .drop_duplicates(subset=_subset_nc).dropna(subset=[_col_ent_nc]).copy()
            for _, _r in _geo_nc.iterrows():
                _e = str(_r[_col_ent_nc]).upper()
                _d = str(_r.get(_col_dist_nc,"")).upper() if _col_dist_nc else ""
                _p = str(_r.get(_col_prov_nc,"")).upper() if _col_prov_nc else ""
                _dp= str(_r.get(_col_dep_nc, "")).upper() if _col_dep_nc  else ""
                _sc= 40 if _q_nc==_d else 30 if _q_nc==_p else 20 if _q_nc==_dp \
                    else 16 if _q_nc in _d else 12 if _q_nc in _p else 8 if _q_nc in _dp \
                    else 4 if _q_nc in _e else 0
                if _sc == 0: continue
                _nc = _e.replace("MUNICIPALIDAD DISTRITAL DE ","").replace("MUNICIPALIDAD PROVINCIAL DE ","P. ").replace("MUNICIPALIDAD ","")
                _gt = " · ".join(filter(lambda x: x and x.upper() not in ("NAN",""),
                    [str(_r.get(_col_dist_nc,"")).strip() if _col_dist_nc else "",
                     str(_r.get(_col_prov_nc,"")).strip() if _col_prov_nc else "",
                     str(_r.get(_col_dep_nc, "")).strip() if _col_dep_nc  else ""]))
                _opciones_nc.append((_r[_col_ent_nc], f"{_nc}  —  {_gt}", _sc))
            _opciones_nc.sort(key=lambda x: -x[2])
            _opciones_nc = _opciones_nc[:20]

        _muni_nc = ""
        if _opciones_nc:
            _keys_nc   = ["— Seleccione —"] + [o[0] for o in _opciones_nc]
            _labels_nc = {"— Seleccione —": "— Seleccione —", **{o[0]: o[1] for o in _opciones_nc}}
            _sel_nc = st.selectbox("Municipalidad", _keys_nc, key="nc_sel",
                                   format_func=lambda x: _labels_nc.get(x, x))
            if _sel_nc != "— Seleccione —":
                _muni_nc = _sel_nc
        elif _q_nc and len(_q_nc) >= 3:
            st.caption("Sin coincidencias.")
            _muni_nc = st.text_input("Ingresa el nombre manualmente", key="nc_manual").strip()

        with st.form("form_nueva_consulta", clear_on_submit=True):
            nc1, nc2 = st.columns(2)
            with nc1:
                persona_nc  = st.text_input("👤 Quien llama *", placeholder="Nombre completo")
                cargo_nc    = st.text_input("🏷️ Cargo", placeholder="Ej: Alcalde, Gerente, Asesor...")
            with nc2:
                telefono_nc = st.text_input("📱 Teléfono *")
                tipo_nc     = st.selectbox("Tipo de Consulta", tipos)

            motivo_nc   = st.text_area("📋 Motivo de la llamada *", height=80,
                                       placeholder="¿Qué información solicita la municipalidad?")
            respuesta_nc= st.toggle("✅ ¿Se dio respuesta?", value=True)
            notas_nc    = st.text_area("🗒️ Notas adicionales", height=80)
            derivar_nc  = st.selectbox("➡️ Derivar a", ["— No derivar —","Área técnica FONDES",
                                        "Área de evaluación","Jefatura","Otro"])

            if st.form_submit_button("💾 Guardar consulta", type="primary", use_container_width=True):
                if not persona_nc.strip():
                    st.error("⚠️ Indica quién llama")
                elif not telefono_nc.strip():
                    st.error("⚠️ Teléfono obligatorio")
                elif not motivo_nc.strip():
                    st.error("⚠️ El motivo es obligatorio")
                else:
                    _notas_full = f"MOTIVO: {motivo_nc.strip()}"
                    if notas_nc.strip():
                        _notas_full += f"\nNOTAS: {notas_nc.strip()}"
                    if derivar_nc != "— No derivar —":
                        _notas_full += f"\nDERIVADO A: {derivar_nc}"
                    registro = {
                        "Timestamp":                 datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "Nro Solicitud":             "S/N",
                        "Al otro lado del Teléfono": f"{persona_nc.strip()} ({cargo_nc.strip()})" if cargo_nc.strip() else persona_nc.strip(),
                        "Municipalidad":             _muni_nc,
                        "Teléfono":                  telefono_nc.strip(),
                        "Tipo de Consulta":          tipo_nc,
                        "¿Se dio respuesta?":        "Sí" if respuesta_nc else "No",
                        "Notas":                     _notas_full,
                    }
                    if guardar_bitacora(registro):
                        st.success(f"✅ Consulta registrada para **{_muni_nc or 'municipalidad sin identificar'}**")
                        st.balloons()
        return

    # ── Vista rápida: Reporte por Departamento desde pantalla inicial ────────
    if _vista_rapida == "reporte_departamento":
        col_back, col_title = st.columns([1, 6])
        with col_back:
            if st.button("← Volver", key="back_reporte_dep"):
                st.session_state["vista_rapida"] = ""
                st.rerun()
        with col_title:
            st.markdown("## 🗺️ Reporte por Departamento")
        _renderizar_reporte_departamento(sol_df, dee_df, asi_pres_df, asi_virt_df)
        return

    # Pantalla inicial o Ficha 360°
    # La ficha 360° tiene prioridad sobre todo cuando está activa
    _ficha360_activa = st.session_state.get("ficha360_muni") and st.session_state.get("ficha360_tab_activa")
    if _ficha360_activa:
        _muni_360_main = st.session_state["ficha360_muni"]
        _dist_360_main = st.session_state.get("ficha360_dist", "")
        _prov_360_main = st.session_state.get("ficha360_prov", "")
        col_back, col_title = st.columns([1, 6])
        with col_back:
            if st.button("← Volver", key="ficha360_back"):
                st.session_state["ficha360_tab_activa"] = False
                st.rerun()
        with col_title:
            st.markdown(f"## 🔭 Ficha 360° — {_muni_360_main.replace('MUNICIPALIDAD ','')}")

        _renderizar_ficha_360(_muni_360_main, sol_df, dee_df, asi_pres_df, asi_virt_df, ubi_df,
                              filtro_dist=_dist_360_main, filtro_prov=_prov_360_main)
        return  # No renderizar el resto de la pantalla

    # ── Variables de solicitud (defaults cuando nada está seleccionado) ─────────
    sol           = st.session_state.get("solicitud")
    sol_entidad   = pd.DataFrame()
    geo           = {}
    alcalde       = {}
    dee_dist      = pd.DataFrame()
    nombre_alcalde= "—"
    ubigeo_key    = ""
    col_nombres   = None
    col_apellidos = None
    col_func      = None    # ← inicializar aquí para evitar UnboundLocalError

    if sol is not None:
        try:
            col_ubigeo_sol = buscar_col(sol_df, ["Código de pliego(UBIGEO)", "UBIGEO"])
            ubigeo_key = _norm_ubigeo(sol.get(col_ubigeo_sol, "")) if col_ubigeo_sol else ""

            geo_match = ubi_df[ubi_df["UBIGEO_KEY"] == ubigeo_key]
            geo = geo_match.iloc[0].to_dict() if not geo_match.empty else {}

            col_func = buscar_col(usr_df, ["FUNCIONARIO"])

            usr_ubi = usr_df[usr_df["UBIGEO_KEY"] == ubigeo_key]
            if col_func and not usr_ubi.empty:
                alcalde_match = usr_ubi[
                    usr_ubi[col_func].astype(str).str.upper() == "ALCALDE"
                ]
            else:
                alcalde_match = pd.DataFrame()

            if alcalde_match.empty and not usr_ubi.empty:
                alcalde_match = usr_ubi

            if alcalde_match.empty:
                col_geo_usr  = buscar_col(usr_df, ["DPTO/PROV/DISTRITO"])
                col_dist_ubi = buscar_col(ubi_df, ["DISTRITO"])
                nombre_dist  = fmt(geo.get(col_dist_ubi) if col_dist_ubi else "", "")
                if col_geo_usr and nombre_dist and nombre_dist != "—":
                    mask = usr_df[col_geo_usr].astype(str).str.upper().str.contains(
                        nombre_dist.upper(), na=False, regex=False
                    )
                    candidatos = usr_df[mask]
                    if col_func and not candidatos.empty:
                        alcalde_match = candidatos[
                            candidatos[col_func].astype(str).str.upper() == "ALCALDE"
                        ]
                    if alcalde_match.empty:
                        alcalde_match = candidatos

            alcalde = alcalde_match.iloc[0].to_dict() if not alcalde_match.empty else {}

            col_nombres   = buscar_col(usr_df, ["NOMBRES"])
            col_apellidos = buscar_col(usr_df, ["APELLIDOS"])
            nombre_alcalde = " ".join(filter(None, [
                fmt(alcalde.get(col_nombres, ""), ""),
                fmt(alcalde.get(col_apellidos, ""), ""),
            ])).strip() or "No registrado"

            dee_dist = dee_df[dee_df["UBIGEO_KEY"] == ubigeo_key]

            col_ue = buscar_col(sol_df, ["Codigo Unidad Ejecutora"])
            entidad_cod = str(sol.get(col_ue, "")).strip() if col_ue else ""
            if entidad_cod and entidad_cod not in ("nan", "—", ""):
                sol_entidad = sol_df[
                    sol_df[col_ue].astype(str).str.strip() == entidad_cod
                ] if col_ue else pd.DataFrame()
            else:
                sol_entidad = pd.DataFrame()

        except Exception as e:
            st.error(f"❌ Error procesando solicitud: {e}")
            st.session_state.solicitud = None
            sol = None


    # ── Contexto compartido para las pestañas ─────────────────────────────────
    ctx = {
        "sol_df": sol_df, "dee_df": dee_df,
        "asi_pres_df": asi_pres_df, "asi_virt_df": asi_virt_df,
        "ubi_df": ubi_df, "usr_df": usr_df,
        "sol": sol, "sol_entidad": sol_entidad,
        "geo": geo, "alcalde": alcalde,
        "dee_dist": dee_dist, "ubigeo_key": ubigeo_key,
        "nombre_alcalde": nombre_alcalde,
        "col_nombres": col_nombres, "col_apellidos": col_apellidos,
        "col_func": col_func,
        "perfil": _perfil, "nombre": _nombre,
        "alertas": alertas, "_ruta_asi": _ruta_asi,
    }

    # ── Tabs ──────────────────────────────────────────────────────────────────
    _tabs_usuario = st.session_state.get("tabs_usuario", TABS_DISPONIBLES.copy())

    # Construir lista de pestañas según permisos del usuario
    _tabs_names = []
    _tabs_keys  = []
    _tab_map    = {
        "📋 Ficha Técnica":            "tab1",
        "🏛️ Solicitudes de la Entidad":"tab2",
        "📚 Historial":                "tab3",
        "🔍 Consulta DEE":             "tab4",
        "📊 Estadísticas":             "tab5",
        "🤝 Asistencias":              "tab6",
        "🔭 Ficha 360°":               "tab7",
        "🗺️ Reporte por Departamento": "tab8",
        "👤 Evaluadores":              "tab9",
    }
    for tab_name in TABS_DISPONIBLES:
        if tab_name in _tabs_usuario:
            _tabs_names.append(
                f"🏛️ Solicitudes de la Entidad ({len(sol_entidad)})"
                if tab_name == "🏛️ Solicitudes de la Entidad"
                else tab_name
            )
            _tabs_keys.append(_tab_map[tab_name])

    # Pestaña de Impresiones (siempre disponible para todos los perfiles)
    _tabs_names.append("🖨️ Impresiones")
    _tabs_keys.append("tab_print")

    # Pestaña de admin siempre al final si es ADMIN
    if _perfil == "ADMIN":
        _tabs_names.append("⚙️ Usuarios")
        _tabs_keys.append("tab_admin")

    _tabs_objs = st.tabs(_tabs_names)
    _tabs_dict = dict(zip(_tabs_keys, _tabs_objs))


    # ── Renderizar cada pestaña ──────────────────────────────────────────────
    if "tab1" in _tabs_dict:
        with _tabs_dict["tab1"]:
            render_tab1(ctx)

    if "tab2" in _tabs_dict:
        with _tabs_dict["tab2"]:
            render_tab2(ctx)

    if "tab3" in _tabs_dict:
        with _tabs_dict["tab3"]:
            render_tab3(ctx)

    if "tab4" in _tabs_dict:
        with _tabs_dict["tab4"]:
            render_tab4(ctx)

    if "tab5" in _tabs_dict:
        with _tabs_dict["tab5"]:
            render_tab5(ctx)

    if "tab6" in _tabs_dict:
        with _tabs_dict["tab6"]:
            render_tab6(ctx)

    if "tab7" in _tabs_dict:
        with _tabs_dict["tab7"]:
            st.markdown("## 🔭 Ficha Municipal 360°")
            _renderizar_ficha_360("", sol_df, dee_df, asi_pres_df, asi_virt_df, ubi_df)

    if "tab8" in _tabs_dict:
        with _tabs_dict["tab8"]:
            st.markdown("## 🗺️ Reporte por Departamento")
            _renderizar_reporte_departamento(sol_df, dee_df, asi_pres_df, asi_virt_df)

    if "tab_print" in _tabs_dict:
        with _tabs_dict["tab_print"]:
            render_tab_impresiones(ctx)

    if "tab9" in _tabs_dict:
        with _tabs_dict["tab9"]:
            render_tab9(ctx)

    if "tab_admin" in _tabs_dict:
        with _tabs_dict["tab_admin"]:
            render_tab_admin(ctx)


if __name__ == "__main__":
    main()
