"""
FONDES - INDECI | Pestañas principales
Tab 1: Ficha Técnica / Dashboard
Tab 2: Solicitudes de la Entidad
Tab 3: Historial de Atenciones
"""

import json
from datetime import datetime
import pandas as pd
import streamlit as st
from config import (
    BASE_DIR, ARCHIVO_BITACORA, OPERADORES, TIPOS_DEFAULT,
    TABS_DISPONIBLES, _COLS_FLUJO, INFOGRAFIAS,
)
from utils import buscar_col, fmt, campo, _norm_ubigeo, _calcular_etapa_fila
from datos import (
    cargar_tipos, guardar_bitacora, verificar_atencion_duplicada,
    generar_ficha_html, generar_ficha_html_standalone, excel_bytes_tabla, render_notas,
    _cargar_notas_raw,
)
from pestanas.dashboard import _renderizar_dashboard_inicio
from alertas import mostrar_banner_alertas


def render_tab1(ctx):
    """Tab 1: Ficha Técnica (con solicitud) o Dashboard de inicio (sin solicitud)."""
    sol           = ctx["sol"]
    sol_df        = ctx["sol_df"]
    dee_df        = ctx["dee_df"]
    asi_pres_df   = ctx["asi_pres_df"]
    asi_virt_df   = ctx["asi_virt_df"]
    ubi_df        = ctx["ubi_df"]
    usr_df        = ctx["usr_df"]
    sol_entidad   = ctx["sol_entidad"]
    geo           = ctx["geo"]
    alcalde       = ctx["alcalde"]
    dee_dist      = ctx["dee_dist"]
    nombre_alcalde= ctx["nombre_alcalde"]
    col_nombres   = ctx["col_nombres"]
    col_apellidos = ctx["col_apellidos"]
    col_func      = ctx.get("col_func")
    _perfil       = ctx["perfil"]
    alertas       = ctx["alertas"]

    if sol is None:
        _renderizar_dashboard_inicio(
            sol_df, asi_pres_df, asi_virt_df,
            alertas, _perfil,
        )
        return

    else:
     try:
        st.markdown("## 📋 Ficha Técnica")

        # ── Alertas contextuales de esta solicitud ────────────────────────
        _hoy_alerta = pd.Timestamp.now()

        # DEE vence pronto
        _col_fin_a = buscar_col(sol_df, ["Fecha Fin DEE"])
        if _col_fin_a:
            _fin_a = pd.to_datetime(sol.get(_col_fin_a), dayfirst=True, errors="coerce")
            if pd.notna(_fin_a):
                _dias = (_fin_a - _hoy_alerta).days
                if _dias < 0:
                    st.error(f"🔴 La DEE de esta solicitud **venció hace {abs(_dias)} días** ({_fin_a.strftime('%d/%m/%Y')})", icon="🚨")
                elif _dias <= 7:
                    st.error(f"🟠 La DEE de esta solicitud **vence en {_dias} días** ({_fin_a.strftime('%d/%m/%Y')}). ¡Urgente!", icon="⚠️")
                elif _dias <= 30:
                    st.warning(f"🟡 La DEE de esta solicitud vence en **{_dias} días** ({_fin_a.strftime('%d/%m/%Y')}).", icon="📅")

        # Subsanación vencida o urgente
        _col_sub_a = buscar_col(sol_df, ["Plazo Límite de PLIEGO para SUBSANACION"])
        if _col_sub_a:
            _sub_a = pd.to_datetime(sol.get(_col_sub_a), dayfirst=True, errors="coerce")
            if pd.notna(_sub_a):
                _dias_sub = (_sub_a - _hoy_alerta).days
                if _dias_sub < 0:
                    st.error(f"🔴 El plazo de subsanación **venció hace {abs(_dias_sub)} días** ({_sub_a.strftime('%d/%m/%Y')}). Acción requerida.", icon="🚨")
                elif _dias_sub <= 7:
                    st.warning(f"⚠️ El plazo de subsanación **vence en {_dias_sub} días** ({_sub_a.strftime('%d/%m/%Y')}).", icon="⚠️")

        # Verificar atenciones previas
        _bit_actual = None
        if ARCHIVO_BITACORA.exists():
            try:
                _bit_actual = pd.read_excel(ARCHIVO_BITACORA)
            except Exception:
                pass
        _col_nro_check = buscar_col(sol_df, ["Nro Solicitud"])
        _nro_check = sol.get(_col_nro_check) if _col_nro_check else None
        if _nro_check is not None:
            _n_prev = verificar_atencion_duplicada(_nro_check, _bit_actual)
            if _n_prev > 0:
                st.info(f"ℹ️ Esta solicitud ya tiene **{_n_prev} atención(es) registrada(s)** en la bitácora. Revisa el historial antes de registrar.", icon="📋")

        # Determinar el último estado del flujo
        _cols_flujo = _COLS_FLUJO
        etapa_actual = "—"
        fecha_estado = "—"
        for nombre_etapa, col_fecha in _cols_flujo:
            val = sol.get(col_fecha)
            if val is not None and str(val).strip() not in ("", " ", "nan", "None", "NaT"):
                etapa_actual = nombre_etapa
                fecha_estado = fmt(val)
                break

        # Último evaluador
        eval_final = "—"
        for ce in ["Evaluador", "Evaluador ST-EN VERIFICACIÓN"]:
            val = sol.get(ce)
            if val is not None and str(val).strip() not in ("", " ", "nan", "None"):
                eval_final = str(val).strip()
                break

        with st.container(border=True):
            st.markdown("#### 🗂️ Solicitud")

            # Fila 1 — N°, Tipo, Etapa
            c1, c2, c3 = st.columns(3)
            with c1:
                campo("N° Solicitud", sol.get(buscar_col(sol_df, ["Nro Solicitud"])))
            with c2:
                campo("Tipo de Solicitud", sol.get(buscar_col(sol_df, ["Tipo Solicitud"])))
            with c3:
                campo("Etapa Actual", etapa_actual)
                campo("Fecha del Estado", fecha_estado)

            # Fila 2 — Entidad, Proceso GRD, Tipo Intervención
            c1, c2, c3 = st.columns(3)
            with c1:
                campo("Entidad", sol.get(buscar_col(sol_df, ["Entidad"])))
            with c2:
                campo("Proceso GRD", sol.get(buscar_col(sol_df, ["Proceso GRD"])))
            with c3:
                campo("Tipo de Intervención", sol.get(buscar_col(sol_df, ["Tipo de Intervención"])))

            # Fila 3 — Función/Sector, Monto, Población
            c1, c2, c3 = st.columns(3)
            with c1:
                campo("Función / Sector", sol.get(buscar_col(sol_df, ["Funcion", "Función", "FUNCION", "Sector"])))
            with c2:
                campo("Monto Solicitado", sol.get(buscar_col(sol_df, ["Monto Financiamiento(Solicitado)"])))
            with c3:
                campo("Población Beneficiada", sol.get(buscar_col(sol_df, ["Poblacion Beneficiada", "Población Beneficiada", "Poblacion", "Beneficiarios"])))

            # Fila 4 — DEE vinculada, Último Evaluador
            c1, c2, c3 = st.columns(3)
            with c1:
                _col_dee_vinc = buscar_col(sol_df, ["Declaratoria Estado de Emergencia"])
                _dee_vinc_val = sol.get(_col_dee_vinc)
                _dee_vinc_str = f"D.S. N° {_dee_vinc_val}" if _dee_vinc_val and str(_dee_vinc_val).strip() not in ("", "nan") else "—"
                campo("DEE Vinculada", _dee_vinc_str)
            with c2:
                campo("Último Evaluador", eval_final)

            # Denominación — ancho completo al final
            st.markdown(
                f'<p class="ficha-label">Denominación</p>'
                f'<p class="ficha-value" style="font-size:0.95rem">'
                f'{fmt(sol.get(buscar_col(sol_df, ["Denominación de la intervención"])))}</p>',
                unsafe_allow_html=True,
            )

        with st.container(border=True):
            st.markdown("#### 👤 Alcalde y Distrito")
            c1, c2 = st.columns(2)
            with c1:
                campo("Alcalde", nombre_alcalde)
                campo("Cargo", alcalde.get(col_func) if col_func else "—")
                col_ent = buscar_col(usr_df, ["ENTIDAD"])
                campo("Municipalidad", alcalde.get(col_ent) if col_ent else geo.get("PLIEGO"))
            with c2:
                campo("Departamento", geo.get(buscar_col(ubi_df, ["DEPARTAMENTO", "DEPARTAMENETO"])))
                campo("Provincia", geo.get(buscar_col(ubi_df, ["PROVINCIA"])))
                campo("Distrito", geo.get(buscar_col(ubi_df, ["DISTRITO"])))

        if not dee_dist.empty:
            with st.container(border=True):
                st.markdown(f"#### 🚨 DEE — {len(dee_dist)} registro(s)")
                cols_dee = [c for c in ["El Peruano DS_N°", "TIPO DEE", "A CONSECUENCIA DE",
                                        "Fecha Inicial", "Fecha Termino"]
                            if c in dee_dist.columns]
                dee_reset = dee_dist.reset_index(drop=True)  # índices 0,1,2,...
                tabla = dee_reset[cols_dee].copy() if cols_dee else dee_reset.copy()

                # Guardar fechas fin ANTES de formatear (necesitamos los valores datetime)
                _col_fin_raw = buscar_col(dee_reset, ["Fecha Termino", "Fecha Fin"])
                _fechas_fin_serie = pd.to_datetime(
                    dee_reset[_col_fin_raw], errors="coerce"
                ) if _col_fin_raw else pd.Series(dtype="datetime64[ns]", index=dee_reset.index)

                # DEE vinculada a la solicitud actual (por número de declaratoria)
                _col_dee_sol = buscar_col(sol_df, ["Declaratoria Estado de Emergencia"])
                _dee_sol_val = str(sol.get(_col_dee_sol, "")).strip() if _col_dee_sol else ""
                _col_dee_nombre = "DEE" if "DEE" in dee_reset.columns else None

                # Formatear fechas en tabla para mostrar
                for fc in ["Fecha Inicial", "Fecha Termino"]:
                    if fc in tabla.columns:
                        tabla[fc] = pd.to_datetime(tabla[fc], errors="coerce").dt.strftime("%d/%m/%Y")

                def _color_fila_dee(row):
                    idx = row.name  # ahora sí es 0,1,2,... gracias al reset_index
                    fecha_fin = _fechas_fin_serie.iloc[idx] if idx < len(_fechas_fin_serie) else pd.NaT
                    ahora = pd.Timestamp.now()

                    if pd.notna(fecha_fin):
                        if fecha_fin < ahora:
                            # Terminada → rojo
                            return ["background-color:#ff4d4d;color:#fff;font-weight:600"] * len(row)
                        else:
                            # Vigente → verde
                            return ["background-color:#28a745;color:#fff;font-weight:600"] * len(row)
                    else:
                        # Sin fecha fin → puede ser vinculada a la solicitud → amarillo
                        if _col_dee_nombre and _dee_sol_val:
                            fila_dee_val = str(dee_reset.iloc[idx].get(_col_dee_nombre, "")).strip()
                            if _dee_sol_val == fila_dee_val:
                                return ["background-color:#ffc107;color:#222;font-weight:600"] * len(row)
                        return ["background-color:#fff3cd;color:#856404"] * len(row)

                try:
                    st.dataframe(
                        tabla.style.apply(_color_fila_dee, axis=1),
                        width='stretch',
                        hide_index=True,
                    )
                except Exception:
                    st.dataframe(tabla, width='stretch', hide_index=True)

        # ── Asistencias previas de esta municipalidad ─────────────────────
        _ubi_key_sol = sol.get("UBIGEO_KEY", "")
        if _ubi_key_sol and (not asi_pres_df.empty or not asi_virt_df.empty):
            _pres_muni = asi_pres_df[asi_pres_df.get("UBIGEO_KEY", "") == _ubi_key_sol] if not asi_pres_df.empty else pd.DataFrame()
            _virt_muni = asi_virt_df[asi_virt_df.get("UBIGEO_KEY", "") == _ubi_key_sol] if not asi_virt_df.empty else pd.DataFrame()
            _total_asi = len(_pres_muni) + len(_virt_muni)

            if _total_asi > 0:
                with st.container(border=True):
                    st.markdown(f"#### 🤝 Asistencias técnicas previas — {_total_asi} registro(s)")
                    ca, cb = st.columns(2)
                    ca.metric("👥 Presenciales", f"{len(_pres_muni):,}")
                    cb.metric("💻 Virtuales", f"{len(_virt_muni):,}")

                    # Últimas 5 atenciones combinadas
                    registros_ord = []
                    for _, r in _pres_muni.iterrows():
                        registros_ord.append({
                            "Fecha":  pd.to_datetime(r.get("FECHA"), errors="coerce"),
                            "Tipo":   "👥 Pres.",
                            "Persona": r.get("NOMBRE Y APELLIDOS", "—"),
                            "Cargo":   r.get("CARGO", "—"),
                            "Motivo":  r.get("MOTIVO DE LA VISITA", "—"),
                            "Atendió": r.get("ING. ACARGO", "—"),
                        })
                    for _, r in _virt_muni.iterrows():
                        registros_ord.append({
                            "Fecha":  pd.to_datetime(r.get("FECHA"), errors="coerce"),
                            "Tipo":   "💻 Virt.",
                            "Persona": r.get("NOMBRE2", "—"),
                            "Cargo":   r.get("CARGO QUE OCUPA", "—"),
                            "Motivo":  r.get("COMENTARIOS", "—"),
                            "Atendió": "—",
                        })
                    if registros_ord:
                        df_recientes = pd.DataFrame(registros_ord).sort_values(
                            "Fecha", ascending=False, na_position="last"
                        ).head(5).reset_index(drop=True)
                        df_recientes["Fecha"] = df_recientes["Fecha"].dt.strftime("%d/%m/%Y")
                        st.markdown("**Últimas 5 atenciones:**")
                        st.dataframe(df_recientes, width='stretch', hide_index=True)
                        st.caption(f"💡 Para ver el detalle completo, vaya a la pestaña **🤝 Asistencias**.")

     except Exception as e:
        st.error(f"❌ Error en ficha técnica: {e}")

     # ── Botón exportar ficha ──────────────────────────────────────────────
     try:
        _html = generar_ficha_html(
            datos          = sol,
            alcalde_nombre = nombre_alcalde,
            cargo          = alcalde.get(col_func, "—") if col_func else "—",
            geo_dict       = geo,
            etapa          = etapa_actual,
            fecha_est      = fecha_estado,
            eval_final     = eval_final,
        )
        _nro_str = str(sol.get(buscar_col(sol_df, ["Nro Solicitud"]), "sol"))
        st.download_button(
            label         = "🖨️ Descargar Ficha (HTML → PDF)",
            data          = _html.encode("utf-8"),
            file_name     = f"Ficha_Sol_{_nro_str}.html",
            mime          = "text/html",
            help          = "Descarga como HTML. Ábrelo en Chrome → Ctrl+P → Guardar como PDF",
            use_container_width = False,
            key           = "dl_ficha_tab1",
        )
     except Exception as _ex:
        st.caption(f"⚠️ No se pudo preparar la ficha: {_ex}")

     # ── Registro de Atención ──────────────────────────────────────────────
     st.divider()
     st.markdown("## 📝 Registro de Atención")
     tipos = cargar_tipos()

     with st.form("form_bitacora", clear_on_submit=True):
        c1, c2 = st.columns(2)
        col_nro_sol = buscar_col(sol_df, ["Nro Solicitud"])
        with c1:
            st.text_input("N° Solicitud",
                          value=str(sol.get(col_nro_sol, "")) if col_nro_sol else "",
                          disabled=True)
            persona = st.text_input("👤 Al otro lado del Teléfono",
                                    placeholder="Nombre de quien llama")
        with c2:
            telefono = st.text_input("📱 Teléfono")
            tipo_consulta = st.selectbox("Tipo de Consulta", tipos)

        respuesta = st.toggle("✅ ¿Se dio respuesta?", value=True)
        notas = st.text_area("🗒️ Notas", height=120)

        if st.form_submit_button("💾 Guardar atención", type="primary",
                                 use_container_width=True):
            if not persona.strip():
                st.error("⚠️ Indica quién llama")
            elif not telefono.strip():
                st.error("⚠️ Teléfono obligatorio")
            elif not notas.strip():
                st.error("⚠️ Notas obligatorias")
            else:
                # Aviso si ya hay atenciones registradas para este número
                _nro_guardar = sol.get(col_nro_sol, "") if col_nro_sol else ""
                _bit_guard = None
                if ARCHIVO_BITACORA.exists():
                    try:
                        _bit_guard = pd.read_excel(ARCHIVO_BITACORA)
                    except Exception:
                        pass
                _prev = verificar_atencion_duplicada(_nro_guardar, _bit_guard)
                if _prev > 0:
                    st.warning(
                        f"⚠️ Ya hay **{_prev} atención(es) registrada(s)** para la solicitud "
                        f"N° {_nro_guardar}. Se guardará como atención adicional.",
                        icon="📋",
                    )

                col_dist_ubi = buscar_col(ubi_df, ["DISTRITO"])
                registro = {
                    "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "Nro Solicitud": _nro_guardar,
                    "Al otro lado del Teléfono": persona.strip(),
                    "Distrito": fmt(geo.get(col_dist_ubi) if col_dist_ubi else ""),
                    "Teléfono": telefono.strip(),
                    "Tipo de Consulta": tipo_consulta,
                    "¿Se dio respuesta?": "Sí" if respuesta else "No",
                    "Notas": notas.strip(),
                }
                if guardar_bitacora(registro):
                    st.success("✅ Atención guardada correctamente")
                    st.balloons()

     # ── Notas internas ────────────────────────────────────────────────────
     st.divider()
     try:
        _col_nro_notas = buscar_col(sol_df, ["Nro Solicitud"])
        _nro_notas = int(sol.get(_col_nro_notas, 0)) if _col_nro_notas else 0
        if _nro_notas:
            render_notas(_nro_notas, key_prefix="tab1")
     except Exception as _e_notas:
        st.caption(f"⚠️ No se pudieron cargar las notas: {_e_notas}")



def render_tab2(ctx):
    """Tab 2: Solicitudes de la Entidad."""
    sol = ctx["sol"]
    sol_df = ctx["sol_df"]
    sol_entidad = ctx["sol_entidad"]
    ubi_df = ctx["ubi_df"]
    usr_df = ctx["usr_df"]
    _cols_flujo = _COLS_FLUJO  # ← Asignar para usar en el loop de etapas
    if sol is None:
        st.info("👈 Busca un **N° de Solicitud** en la barra lateral para ver las solicitudes de la entidad.", icon="🔍")
        return

    st.markdown("## 🏛️ Solicitudes de la Entidad")
    if sol_entidad.empty:
        st.info("No hay otras solicitudes para esta entidad.")
    else:
        # Preparar tabla resumida
        col_nro_t = buscar_col(sol_df, ["Nro Solicitud"])
        col_tipo_t = buscar_col(sol_df, ["Tipo Solicitud"])
        col_denom_t = buscar_col(sol_df, ["Denominación de la intervención"])
        col_aprob_t = buscar_col(sol_df, ["Aprobado/Rechazado"])
        col_monto_t = buscar_col(sol_df, ["Monto Financiamiento(Solicitado)"])
        col_interv_t = buscar_col(sol_df, ["Tipo de Intervención"])
        col_grd_t = buscar_col(sol_df, ["Proceso GRD"])

        # Calcular Etapa Actual para cada fila de sol_entidad (usa la global)
        _etapas_entidad = sol_entidad.apply(lambda r: _calcular_etapa_fila(r.to_dict()), axis=1)

        cols_tabla = {}
        if col_nro_t:   cols_tabla["N° Sol."]      = sol_entidad[col_nro_t]
        if col_tipo_t:  cols_tabla["Tipo"]          = sol_entidad[col_tipo_t]
        if col_denom_t: cols_tabla["Denominación"]  = sol_entidad[col_denom_t]
        if col_interv_t:cols_tabla["Intervención"]  = sol_entidad[col_interv_t]
        cols_tabla["Etapa Actual"] = _etapas_entidad.values
        if col_monto_t: cols_tabla["Monto"]         = sol_entidad[col_monto_t]

        tabla_ent = pd.DataFrame(cols_tabla).reset_index(drop=True)

        # Botón exportar listado a Excel
        _nombre_ent = fmt(sol.get(buscar_col(sol_df, ["Entidad"]), "Entidad"), "Entidad")
        _nombre_corto = _nombre_ent.replace(" ", "_")[:35]
        st.download_button(
            label         = "⬇️ Exportar listado a Excel",
            data          = excel_bytes_tabla(tabla_ent),
            file_name     = f"Solicitudes_{_nombre_corto}.xlsx",
            mime          = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            help          = "Descarga la tabla como archivo Excel",
            use_container_width = False,
            key           = "dl_excel_tab2",
        )

        st.caption(f"{len(tabla_ent)} solicitud(es) · Haz clic para resaltar · La fila seleccionada abre su ficha")

        evento = st.dataframe(
            tabla_ent,
            width='stretch',
            hide_index=True,
            height=400,
            on_select="rerun",
            selection_mode="single-row",
        )

        if evento and evento.selection and evento.selection.rows:
            idx_sel = evento.selection.rows[0]
            if col_nro_t and idx_sel < len(tabla_ent):
                nro_sel = tabla_ent.iloc[idx_sel]["N° Sol."]
                mask_sel = pd.to_numeric(sol_entidad[col_nro_t], errors="coerce") == int(nro_sel)
                fila_sel = sol_entidad[mask_sel]
                if not fila_sel.empty:
                    ss = fila_sel.iloc[0]
                    ss_dict = ss.to_dict()
                    _e, _f = "—", "—"
                    for ne, cf in _cols_flujo:
                        v = ss_dict.get(cf)
                        if v is not None and str(v).strip() not in ("","nan","None","NaT"," "):
                            _e, _f = ne, fmt(v)
                            break

                    # Calcular datos del alcalde y geográficos para esta solicitud
                    _ubigeo_key = ""
                    _geo_dict = {}
                    _alcalde_nombre = "—"
                    _alcalde_cargo = "—"
                    
                    col_ubigeo_sol = buscar_col(sol_df, ["Código de pliego(UBIGEO)", "UBIGEO"])
                    col_func = buscar_col(usr_df, ["FUNCIONARIO"])
                    col_nombres_usr = buscar_col(usr_df, ["NOMBRES"])
                    col_apellidos_usr = buscar_col(usr_df, ["APELLIDOS"])
                    
                    if col_ubigeo_sol:
                        _ubigeo_raw = ss_dict.get(col_ubigeo_sol, "")
                        _ubigeo_key = _norm_ubigeo(_ubigeo_raw) if _ubigeo_raw else ""
                        if _ubigeo_key and not ubi_df.empty:
                            _geo_match = ubi_df[ubi_df.get("UBIGEO_KEY", "") == _ubigeo_key]
                            if not _geo_match.empty:
                                _geo_dict = _geo_match.iloc[0].to_dict()
                    
                    # Buscar alcalde por UBIGEO
                    if _ubigeo_key and not usr_df.empty:
                        _usr_match = usr_df[usr_df.get("UBIGEO_KEY", "") == _ubigeo_key]
                        if not _usr_match.empty and col_func:
                            _alcalde_row = _usr_match[_usr_match[col_func].astype(str).str.upper() == "ALCALDE"]
                            if not _alcalde_row.empty:
                                _nombres = fmt(_alcalde_row.iloc[0].get(col_nombres_usr, ""), "") if col_nombres_usr else ""
                                _apellidos = fmt(_alcalde_row.iloc[0].get(col_apellidos_usr, ""), "") if col_apellidos_usr else ""
                                _alcalde_nombre = " ".join(filter(None, [_nombres, _apellidos])).strip() or "—"
                                _alcalde_cargo = fmt(_alcalde_row.iloc[0].get(col_func, ""), "—") if col_func else "—"

                    # Guardar en session_state para el diálogo
                    st.session_state["dialogo_ficha"] = {
                        "nro": int(nro_sel),
                        "ss_dict": ss_dict,
                        "col_tipo_t": col_tipo_t,
                        "col_denom_t": col_denom_t,
                        "col_interv_t": col_interv_t,
                        "col_grd_t": col_grd_t,
                        "col_aprob_t": col_aprob_t,
                        "col_monto_t": col_monto_t,
                        "etapa": _e,
                        "fecha": _f,
                        "alcalde_nombre": _alcalde_nombre,
                        "alcalde_cargo": _alcalde_cargo,
                        "geo_dict": _geo_dict,
                    }

        # Abrir diálogo si hay datos
        if "dialogo_ficha" in st.session_state:
            df_data = st.session_state["dialogo_ficha"]

            @st.dialog(f"📋 Ficha — Solicitud N° {df_data['nro']}", width="large")
            def _mostrar_ficha_dialogo():
                ss_d = df_data["ss_dict"]
                ca, cb = st.columns(2)
                with ca:
                    campo("N° Solicitud",         fmt(df_data["nro"]))
                    campo("Tipo de Solicitud",     fmt(ss_d.get(df_data["col_tipo_t"])) if df_data["col_tipo_t"] else "—")
                    campo("Denominación",          fmt(ss_d.get(df_data["col_denom_t"])) if df_data["col_denom_t"] else "—")
                    campo("Tipo de Intervención",  fmt(ss_d.get(df_data["col_interv_t"])) if df_data["col_interv_t"] else "—")
                    campo("Proceso GRD",           fmt(ss_d.get(df_data["col_grd_t"])) if df_data["col_grd_t"] else "—")
                with cb:
                    campo("Estado",                fmt(ss_d.get(df_data["col_aprob_t"])) if df_data["col_aprob_t"] else "—")
                    campo("Monto Solicitado",      fmt(ss_d.get(df_data["col_monto_t"])) if df_data["col_monto_t"] else "—")
                    campo("Etapa Actual",          df_data["etapa"])
                    campo("Fecha del Estado",      df_data["fecha"])

                st.divider()

                # Generar la página HTML completa con vista previa + botones imprimir/cerrar
                _html_page = generar_ficha_html_standalone(
                    datos=ss_d,
                    alcalde_nombre=df_data.get("alcalde_nombre", "—"),
                    cargo=df_data.get("alcalde_cargo", "—"),
                    geo_dict=df_data.get("geo_dict", {}),
                    etapa=df_data["etapa"],
                    fecha_est=df_data["fecha"],
                    eval_final="—",
                )
                _fname = f"Ficha_Sol_{df_data['nro']}.html"

                st.info(
                    "👇 Haz clic en el botón para descargar la ficha. "
                    "Luego **ábrela con doble clic** — se mostrará en el navegador "
                    "con vista previa completa y opciones de imprimir y guardar como PDF.",
                    icon="💡"
                )
                st.download_button(
                    label         = "🖨️ Ver y descargar Ficha (HTML)",
                    data          = _html_page.encode("utf-8"),
                    file_name     = _fname,
                    mime          = "text/html",
                    use_container_width = True,
                    key           = f"dl_ficha_{df_data['nro']}",
                )

            _mostrar_ficha_dialogo()



def render_tab3(ctx):
    """Tab 3: Historial de Atenciones."""
    sol_df = ctx["sol_df"]
    _cols_flujo = _COLS_FLUJO  # ← Asignar para usar en el loop de etapas

    st.markdown("## 📚 Historial de Atenciones")
    if ARCHIVO_BITACORA.exists():
        try:
            bit_df = pd.read_excel(ARCHIVO_BITACORA)
            st.caption(f"{len(bit_df)} atención(es) · Haz clic en una fila para ver su solicitud")

            bit_rev = bit_df.iloc[::-1].reset_index(drop=True)
            evento_h = st.dataframe(
                bit_rev,
                width='stretch',
                hide_index=True,
                height=400,
                on_select="rerun",
                selection_mode="single-row",
            )

            if evento_h and evento_h.selection and evento_h.selection.rows:
                idx_h = evento_h.selection.rows[0]
                if idx_h < len(bit_rev) and "Nro Solicitud" in bit_rev.columns:
                    nro_h = bit_rev.iloc[idx_h]["Nro Solicitud"]
                    try:
                        nro_h_int = int(nro_h)
                        col_nro_h = buscar_col(sol_df, ["Nro Solicitud"])
                        if col_nro_h:
                            mask_h = pd.to_numeric(sol_df[col_nro_h], errors="coerce") == nro_h_int
                            fila_h = sol_df[mask_h]
                            if not fila_h.empty:
                                sh = fila_h.iloc[0]
                                sh_dict = sh.to_dict()
                                _he, _hf = "—", "—"
                                for ne, cf in _cols_flujo:
                                    v = sh_dict.get(cf)
                                    if v is not None and str(v).strip() not in ("","nan","None","NaT"," "):
                                        _he, _hf = ne, fmt(v)
                                        break
                                # Guardar para el diálogo
                                st.session_state["dialogo_ficha_hist"] = {
                                    "nro": nro_h_int,
                                    "sh_dict": sh_dict,
                                    "etapa": _he,
                                    "fecha": _hf,
                                }
                            else:
                                st.warning(f"Solicitud N° {nro_h_int} no encontrada en la base")
                    except (ValueError, TypeError):
                        pass

            # Abrir diálogo del historial
            if "dialogo_ficha_hist" in st.session_state:
                dh = st.session_state["dialogo_ficha_hist"]

                @st.dialog(f"📋 Ficha — Solicitud N° {dh['nro']}", width="large")
                def _mostrar_ficha_hist():
                    sh_d = dh["sh_dict"]
                    ha, hb = st.columns(2)
                    with ha:
                        campo("N° Solicitud", fmt(dh["nro"]))
                        campo("Tipo de Solicitud", fmt(sh_d.get(buscar_col(sol_df, ["Tipo Solicitud"]))))
                        campo("Denominación", fmt(sh_d.get(buscar_col(sol_df, ["Denominación de la intervención"]))))
                        campo("Tipo de Intervención", fmt(sh_d.get(buscar_col(sol_df, ["Tipo de Intervención"]))))
                        campo("Proceso GRD", fmt(sh_d.get(buscar_col(sol_df, ["Proceso GRD"]))))
                    with hb:
                        campo("Estado", fmt(sh_d.get(buscar_col(sol_df, ["Aprobado/Rechazado"]))))
                        campo("Monto", fmt(sh_d.get(buscar_col(sol_df, ["Monto Financiamiento(Solicitado)"]))))
                        campo("Etapa Actual", dh["etapa"])
                        campo("Fecha del Estado", dh["fecha"])
                    st.divider()
                    try:
                        _html_h = generar_ficha_html(
                            datos=sh_d, alcalde_nombre="—", cargo="—",
                            geo_dict={}, etapa=dh["etapa"],
                            fecha_est=dh["fecha"], eval_final="—",
                        )
                        st.download_button(
                            "🖨️ Descargar ficha (HTML → PDF)",
                            data=_html_h.encode("utf-8"),
                            file_name=f"Ficha_Sol_{dh['nro']}.html",
                            mime="text/html",
                            key=f"dl_dialogo_h_{dh['nro']}",
                        )
                    except Exception:
                        pass
                    if st.button("❌ Cerrar", key="cerrar_dialogo_hist"):
                        del st.session_state["dialogo_ficha_hist"]
                        st.rerun()

                _mostrar_ficha_hist()

            with open(ARCHIVO_BITACORA, "rb") as f:
                st.download_button("⬇️ Descargar Bitácora", f,
                                   f"Bitacora_{datetime.now().strftime('%Y%m%d')}.xlsx",
                                   width='stretch')
        except Exception as e:
            st.warning(f"No se pudo leer la bitácora: {e}")
    else:
        st.info("Aún no hay atenciones registradas.")


