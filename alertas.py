"""
FONDES - INDECI | Sistema de alertas
Cálculo de alertas de vencimiento, banners informativos.
"""

import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from utils import buscar_col


def calcular_alertas(sol_df_hash):
    """Calcula todas las alertas del sistema. Se refresca cada 5 minutos."""
    # Recibimos el DataFrame directamente desde caché padre
    # El hash fuerza recalcular cuando cambian los datos
    return None  # señal para que el caller use sol_df directamente


def obtener_alertas(sol_df):
    """Genera el dict de alertas a partir del DataFrame de solicitudes."""
    hoy = pd.Timestamp.now()
    alertas = {}

    col_aprob = buscar_col(sol_df, ["Aprobado/Rechazado"])
    col_fin_dee = buscar_col(sol_df, ["Fecha Fin DEE"])
    col_plazo_sub = buscar_col(sol_df, ["Plazo Límite de PLIEGO para SUBSANACION"])
    col_ingreso = buscar_col(sol_df, ["Fecha Ingreso Modulo FONDES(Creación)"])
    col_nro = buscar_col(sol_df, ["Nro Solicitud"])

    # 1. Solicitudes nuevas (últimos 30 días)
    col_tipo_sol = buscar_col(sol_df, ["Tipo Solicitud", "Tipo de Solicitud", "Tipo"])
    if col_ingreso:
        _ing = pd.to_datetime(sol_df[col_ingreso], dayfirst=True, errors="coerce")
        nuevas      = sol_df[_ing >= hoy - pd.Timedelta(days=30)]
        nuevas_7d_df= sol_df[_ing >= hoy - pd.Timedelta(days=7)]
        alertas["nuevas_30d"]    = len(nuevas)
        alertas["nuevas_7d"]     = len(nuevas_7d_df)
        alertas["nuevas_7d_df"]  = nuevas_7d_df.reset_index(drop=True)
        alertas["col_tipo_sol"]  = col_tipo_sol

    # 2. DEE vencen en ≤ 30 días SIN haber ingresado al módulo FONDES (en riesgo real)
    col_ingreso_fondes = buscar_col(sol_df, ["Fecha ST-PENDIENTE ASIGNAR VERIFICADOR"])
    if col_fin_dee:
        _fin    = pd.to_datetime(sol_df[col_fin_dee], dayfirst=True, errors="coerce")
        _ingres = pd.to_datetime(sol_df[col_ingreso_fondes], dayfirst=True, errors="coerce") if col_ingreso_fondes else pd.Series([pd.NaT]*len(sol_df), index=sol_df.index)
        _ya_dentro = _ingres.notna()

        # En riesgo: DEE vence en ≤30 días y aún NO ingresó al módulo
        _mask_riesgo = (_fin >= hoy) & (_fin <= hoy + pd.Timedelta(days=30)) & ~_ya_dentro
        urgentes = sol_df[_mask_riesgo]
        alertas["dee_urgentes"]      = len(urgentes)
        alertas["dee_urgentes_df"]   = urgentes.reset_index(drop=True)
        alertas["dee_urgentes_nros"] = (
            urgentes[col_nro].dropna().astype(int).tolist()[:5] if col_nro else []
        )
        # Fuera de plazo: DEE ya venció y nunca ingresaron
        _mask_perdidas = (_fin < hoy) & ~_ya_dentro
        alertas["dee_fuera_plazo"] = int(_mask_perdidas.sum())

    # 3. Solicitudes observadas y LISTAS para ser notificadas
    #    Regular:     tiene fecha en "Fecha ST-SOLICITUD OBS PARA NOTIFICAR"
    #                 y NO tiene fecha en etapas más avanzadas
    #    Simplificada: tiene fecha en "Fecha ST - SOLICITUD DESAPROBADO PARA NOTIFICAR (SIMPLIFICADA)"
    #                 y NO tiene fecha en etapas más avanzadas
    col_obs_fecha  = buscar_col(sol_df, ["Fecha ST-SOLICITUD OBS PARA NOTIFICAR"])
    col_obs_simp   = buscar_col(sol_df, [
        "Fecha ST - SOLICITUD DESAPROBADO PARA NOTIFICAR (SIMPLIFICADA)",
        "ST - SOLICITUD DESAPROBADO PARA NOTIFICAR (SIMPLIFICADA)",
        "Fecha ST-SOLICITUD DESAPROBADO PARA NOTIFICAR (SIMPLIFICADA)",
    ])

    cols_etapas_posteriores = [
        "Fecha DS Transferencia Presupuestales",
        "Fecha EN PRIORIZACIÓN DE ACTA",
        "Fecha ST-EXPEDIENTE CALIFICADO",
        "Fecha ST-SOLICITUD PARA EVALUAR SUBSANACIÓN",
        "Fecha PLIEGO-SOLICITUD EN SUBSANACIÓN",
        "Fecha PLIEGO-SOLICITUD DESAPROBADO",
    ]
    cols_post_existentes = [c for c in cols_etapas_posteriores if c in sol_df.columns]

    # Máscara de "ya avanzó a etapa posterior"
    mask_avanzo = pd.Series(False, index=sol_df.index)
    for c in cols_post_existentes:
        mask_avanzo = mask_avanzo | pd.to_datetime(sol_df[c], dayfirst=True, errors="coerce").notna()

    # Regular
    obs_regular = pd.DataFrame()
    if col_obs_fecha:
        _obs_r = pd.to_datetime(sol_df[col_obs_fecha], dayfirst=True, errors="coerce")
        obs_regular = sol_df[_obs_r.notna() & ~mask_avanzo]

    # Simplificada
    obs_simplif = pd.DataFrame()
    if col_obs_simp:
        _obs_s = pd.to_datetime(sol_df[col_obs_simp], dayfirst=True, errors="coerce")
        obs_simplif = sol_df[_obs_s.notna() & ~mask_avanzo]

    # Combinar ambas (sin duplicados)
    if not obs_regular.empty or not obs_simplif.empty:
        obs_notif = pd.concat([obs_regular, obs_simplif], ignore_index=True).drop_duplicates()
        alertas["obs_notificar"]      = len(obs_notif)
        alertas["obs_notificar_nros"] = (
            obs_notif[col_nro].dropna().astype(int).tolist()[:5] if col_nro else []
        )
        alertas["obs_notificar_df"]   = obs_notif.reset_index(drop=True)
        # Guardar columna de fecha simplificada para la tabla
        alertas["col_obs_simp"]       = col_obs_simp
    else:
        alertas["obs_notificar"]      = 0
        alertas["obs_notificar_nros"] = []
        alertas["col_obs_simp"]       = col_obs_simp

    # 4. Subsanaciones urgentes (vencen en ≤ 7 días)
    if col_plazo_sub:
        _sub = pd.to_datetime(sol_df[col_plazo_sub], dayfirst=True, errors="coerce")
        sub_urg = sol_df[(_sub >= hoy) & (_sub <= hoy + pd.Timedelta(days=7)) & _sub.notna()]
        alertas["sub_urgentes"] = len(sub_urg)

    return alertas


def mostrar_banner_alertas(alertas):
    """Muestra banners de alerta en la pantalla principal."""
    if not alertas:
        return

    nuevas_7d      = alertas.get("nuevas_7d", 0)
    nuevas_30d     = alertas.get("nuevas_30d", 0)
    dee_urgentes   = alertas.get("dee_urgentes", 0)
    obs_notificar  = alertas.get("obs_notificar", 0)
    sub_urgentes   = alertas.get("sub_urgentes", 0)

    # Alerta roja: solicitudes observadas para notificar → botón expandible
    if obs_notificar > 0:
        obs_df: pd.DataFrame = alertas.get("obs_notificar_df", pd.DataFrame())

        # Botón rojo como alerta clickeable
        col_btn, _ = st.columns([3, 1])
        with col_btn:
            if st.button(
                f"🚨  {obs_notificar} solicitudes observadas para ser notificadas   ▼  (clic para ver detalle)",
                key="btn_obs_notificar",
                type="primary",
                use_container_width=True,
            ):
                st.session_state["mostrar_obs_notif"] = not st.session_state.get("mostrar_obs_notif", False)

        if st.session_state.get("mostrar_obs_notif", False) and not obs_df.empty:
            with st.container(border=True):
                st.markdown("#### 📋 Solicitudes Observadas para Notificar")

                # Detectar columnas disponibles
                _c_nro   = buscar_col(obs_df, ["Nro Solicitud", "Nro"])
                _c_tipo  = buscar_col(obs_df, ["Tipo de Solicitud", "Tipo"])
                _c_denom = buscar_col(obs_df, ["Denominación de la intervención", "Denominación"])
                _c_ent   = buscar_col(obs_df, ["Entidad"])
                _c_fecha_reg  = buscar_col(obs_df, ["Fecha ST-SOLICITUD OBS PARA NOTIFICAR"])
                _c_fecha_simp = alertas.get("col_obs_simp") or buscar_col(obs_df, [
                    "Fecha ST - SOLICITUD DESAPROBADO PARA NOTIFICAR (SIMPLIFICADA)",
                    "ST - SOLICITUD DESAPROBADO PARA NOTIFICAR (SIMPLIFICADA)",
                    "Fecha ST-SOLICITUD DESAPROBADO PARA NOTIFICAR (SIMPLIFICADA)",
                ])

                # Separar por tipo
                _col_tipo_filtro = _c_tipo
                if _col_tipo_filtro:
                    _mask_reg  = obs_df[_col_tipo_filtro].astype(str).str.contains("Regular",   na=False, case=False)
                    _mask_simp = obs_df[_col_tipo_filtro].astype(str).str.contains("Simplific", na=False, case=False)
                    _regular   = obs_df[_mask_reg]
                    _simplif   = obs_df[_mask_simp]
                    _otros     = obs_df[~(_mask_reg | _mask_simp)]
                else:
                    _regular = _simplif = pd.DataFrame()
                    _otros = obs_df

                def _tabla_obs(df_sub, col_fecha):
                    cols = {}
                    if _c_nro:    cols["N° Sol."]      = df_sub[_c_nro]
                    if _c_ent:    cols["Municipalidad"] = (
                        df_sub[_c_ent].astype(str)
                        .str.replace(r"(?i)^municipalidad\s*", "", regex=True).str.strip()
                    )
                    if col_fecha and col_fecha in df_sub.columns:
                        cols["Fecha Obs."] = pd.to_datetime(
                            df_sub[col_fecha], dayfirst=True, errors="coerce"
                        ).dt.strftime("%d/%m/%Y")
                    if _c_denom: cols["Denominación"] = df_sub[_c_denom]
                    t = pd.DataFrame(cols).reset_index(drop=True)
                    st.dataframe(t, width='stretch', hide_index=True)

                ta, tb = st.columns(2)
                with ta:
                    st.markdown(f"**📘 Procedimiento Regular — {len(_regular)} solicitud(es)**")
                    if not _regular.empty:
                        _tabla_obs(_regular, _c_fecha_reg)
                    else:
                        st.caption("Ninguna.")
                with tb:
                    st.markdown(f"**📗 Procedimiento Simplificado — {len(_simplif)} solicitud(es)**")
                    if not _simplif.empty:
                        _tabla_obs(_simplif, _c_fecha_simp)
                    else:
                        st.caption("Ninguna.")
                if not _otros.empty:
                    st.markdown(f"**📙 Otros tipos — {len(_otros)} solicitud(es)**")
                    _tabla_obs(_otros, _c_fecha_reg)

    # Alerta naranja: subsanaciones urgentes
    if sub_urgentes > 0:
        st.warning(
            f"🟠 **{sub_urgentes} solicitud(es) con plazo de subsanación vence en ≤ 7 días** — "
            f"Revisar Tab 📊 Estadísticas para detalle.",
            icon="⚠️",
        )

    # Alerta amarilla: DEE próximas a vencer SIN ingresar al módulo FONDES
    dee_fuera_plazo = alertas.get("dee_fuera_plazo", 0)
    if dee_urgentes > 0 or dee_fuera_plazo > 0:
        dee_df: pd.DataFrame = alertas.get("dee_urgentes_df", pd.DataFrame())

        col_dee_btn, _ = st.columns([3, 1])
        with col_dee_btn:
            _label_dee = (
                f"⚠️  {dee_urgentes} solicitud(es) con DEE por vencer sin ingresar al módulo FONDES"
                if dee_urgentes > 0
                else f"ℹ️  Sin solicitudes en riesgo inmediato de DEE"
            )
            if st.button(
                _label_dee + "   ▼  (clic para ver detalle)",
                key="btn_dee_urgentes",
                use_container_width=True,
            ):
                st.session_state["mostrar_dee_urgentes"] = not st.session_state.get("mostrar_dee_urgentes", False)

        if st.session_state.get("mostrar_dee_urgentes", False):
            with st.container(border=True):
                st.markdown("#### ⚠️ Solicitudes con DEE por vencer — Sin ingresar al módulo FONDES")
                st.caption(
                    "Estas alcaldías tienen una solicitud de interés pero aún NO han ingresado "
                    "al módulo FONDES. Una vez que ingresen quedan protegidas aunque venza la DEE."
                )

                if dee_fuera_plazo > 0:
                    st.error(f"❌ Adicionalmente hay **{dee_fuera_plazo}** solicitud(es) cuya DEE ya venció y nunca ingresaron al módulo.")

                if not dee_df.empty:
                    # Columnas a mostrar
                    _c_nro   = buscar_col(dee_df, ["Nro Solicitud"])
                    _c_ent   = buscar_col(dee_df, ["Entidad"])
                    _c_dist  = buscar_col(dee_df, ["Distrito"])
                    _c_prov  = buscar_col(dee_df, ["Provincia"])
                    _c_tipo  = buscar_col(dee_df, ["Tipo de Solicitud", "Tipo"])
                    _c_fin   = buscar_col(dee_df, ["Fecha Fin DEE"])
                    _c_dee   = buscar_col(dee_df, ["Declaratoria Estado de Emergencia", "DEE"])

                    cols_tbl = {}
                    if _c_nro:  cols_tbl["N° Sol."]       = dee_df[_c_nro]
                    if _c_ent:  cols_tbl["Municipalidad"]  = (
                        dee_df[_c_ent].astype(str)
                        .str.replace(r"(?i)^municipalidad\s*", "", regex=True).str.strip()
                    )
                    if _c_dist: cols_tbl["Distrito"]       = dee_df[_c_dist]
                    if _c_prov: cols_tbl["Provincia"]      = dee_df[_c_prov]
                    if _c_tipo: cols_tbl["Tipo"]           = dee_df[_c_tipo]
                    if _c_dee:  cols_tbl["DEE"]            = dee_df[_c_dee]
                    if _c_fin:
                        _fechas_fin = pd.to_datetime(dee_df[_c_fin], dayfirst=True, errors="coerce")
                        cols_tbl["Vence"]      = _fechas_fin.dt.strftime("%d/%m/%Y")
                        cols_tbl["Días rest."] = (_fechas_fin - pd.Timestamp.now()).dt.days

                    tbl_dee = pd.DataFrame(cols_tbl).reset_index(drop=True)

                    # Colorear según días restantes
                    def _color_dee_riesgo(row):
                        dias = row.get("Días rest.", 99)
                        try:
                            dias = int(dias)
                        except Exception:
                            return [""] * len(row)
                        if dias <= 7:
                            return ["background-color:#ff4d4d;color:#fff;font-weight:700"] * len(row)
                        elif dias <= 15:
                            return ["background-color:#ff9800;color:#fff;font-weight:600"] * len(row)
                        else:
                            return ["background-color:#fff3cd;color:#856404"] * len(row)

                    try:
                        st.dataframe(
                            tbl_dee.style.apply(_color_dee_riesgo, axis=1),
                            width='stretch',
                            hide_index=True,
                        )
                    except Exception:
                        st.dataframe(tbl_dee, width='stretch', hide_index=True)

                    st.caption(
                        "🔴 ≤ 7 días · 🟠 ≤ 15 días · 🟡 ≤ 30 días"
                    )

    # Alerta azul: solicitudes nuevas → botón con tabla de doble entrada
    if nuevas_7d > 0:
        nuevas_7d_df: pd.DataFrame = alertas.get("nuevas_7d_df", pd.DataFrame())
        col_tipo_sol = alertas.get("col_tipo_sol")

        col_nva_btn, _ = st.columns([3, 1])
        with col_nva_btn:
            if st.button(
                f"🆕  {nuevas_7d} solicitud(es) nueva(s) esta semana  ·  {nuevas_30d} en los últimos 30 días   ▼",
                key="btn_nuevas_semana",
                use_container_width=True,
            ):
                st.session_state["mostrar_nuevas"] = not st.session_state.get("mostrar_nuevas", False)

        if st.session_state.get("mostrar_nuevas", False) and not nuevas_7d_df.empty:
            with st.container(border=True):
                st.markdown("#### 🆕 Solicitudes ingresadas esta semana")

                col_ing_d  = buscar_col(nuevas_7d_df, ["Fecha Ingreso Modulo FONDES(Creación)"])
                col_dist_d = buscar_col(nuevas_7d_df, ["Distrito"])
                col_dep_d  = buscar_col(nuevas_7d_df, ["Departamento"])

                # ── Tabla de doble entrada: Tipo × Día de la semana ─────────
                if col_tipo_sol and col_ing_d:
                    _df_piv = nuevas_7d_df.copy()
                    _df_piv["_fecha"] = pd.to_datetime(_df_piv[col_ing_d], dayfirst=True, errors="coerce")
                    _df_piv["_dia"]   = _df_piv["_fecha"].dt.strftime("%a %d/%m")
                    _df_piv["_tipo"]  = (
                        _df_piv[col_tipo_sol].astype(str).str.strip()
                        .str.replace(r"(?i)procedimiento\s*", "", regex=True).str.strip()
                    )

                    # Pivote: filas = Tipo, columnas = Día, valores = conteo
                    pivot = (
                        _df_piv.groupby(["_tipo", "_dia"])
                        .size().reset_index(name="N")
                        .pivot(index="_tipo", columns="_dia", values="N")
                        .fillna(0).astype(int)
                    )
                    # Ordenar columnas por fecha
                    _dias_ord = (
                        _df_piv.dropna(subset=["_fecha"])
                        .drop_duplicates("_dia")
                        .sort_values("_fecha")["_dia"].tolist()
                    )
                    pivot = pivot.reindex(columns=[d for d in _dias_ord if d in pivot.columns])
                    pivot["Total"] = pivot.sum(axis=1)
                    pivot.loc["Total"] = pivot.sum()
                    pivot.index.name = "Tipo de solicitud"

                    st.markdown("**Ingresos por tipo y día:**")

                    # Renderizar tabla con colores manualmente en HTML
                    dias_cols = [c for c in pivot.columns if c != "Total"]
                    html_rows = []
                    # Encabezado
                    ths = "".join(f"<th style='padding:6px 10px;background:var(--color-background-secondary);font-size:12px'>{c}</th>" for c in pivot.columns)
                    html_rows.append(f"<tr><th style='padding:6px 10px;background:var(--color-background-secondary);font-size:12px;text-align:left'>Tipo</th>{ths}</tr>")

                    for i, idx in enumerate(pivot.index):
                        es_total_fila = idx == "Total"
                        fila_vals = pivot.loc[idx, dias_cols]
                        max_dia = fila_vals.idxmax() if not es_total_fila and fila_vals.max() > 0 else None
                        celdas = []
                        for col in pivot.columns:
                            val = pivot.loc[idx, col]
                            es_total_col = col == "Total"
                            if es_total_fila or es_total_col:
                                bg = "background:#f0f0f0;font-weight:500"
                            elif col == max_dia:
                                bg = "background:#d4edda;font-weight:500"
                            else:
                                bg = ""
                            celdas.append(f"<td style='padding:6px 10px;text-align:center;{bg}'>{int(val)}</td>")
                        peso = "font-weight:500" if es_total_fila else ""
                        html_rows.append(f"<tr><td style='padding:6px 10px;{peso}'>{idx}</td>{''.join(celdas)}</tr>")

                    html_tabla = f"""<div style='overflow-x:auto'>
                    <table style='border-collapse:collapse;width:100%;font-size:13px'>
                    {''.join(html_rows)}
                    </table></div>"""
                    st.markdown(html_tabla, unsafe_allow_html=True)
                    st.caption("🟢 Día con más ingresos por cada tipo de solicitud")

                # Lista detallada
                _c_nro_n  = buscar_col(nuevas_7d_df, ["Nro Solicitud"])
                _c_ent_n  = buscar_col(nuevas_7d_df, ["Entidad"])
                _c_tipo_n = col_tipo_sol

                cols_det = {}
                if _c_nro_n:  cols_det["N° Sol."]      = nuevas_7d_df[_c_nro_n]
                if _c_ent_n:  cols_det["Municipalidad"] = (
                    nuevas_7d_df[_c_ent_n].astype(str)
                    .str.replace(r"(?i)^municipalidad\s*", "", regex=True).str.strip()
                )
                if _c_tipo_n: cols_det["Tipo"]          = nuevas_7d_df[_c_tipo_n]
                if col_dep_d: cols_det["Departamento"]  = nuevas_7d_df[col_dep_d]
                if col_ing_d: cols_det["Fecha ingreso"] = pd.to_datetime(
                    nuevas_7d_df[col_ing_d], errors="coerce"
                ).dt.strftime("%d/%m/%Y")

                if cols_det:
                    st.markdown("**Detalle de solicitudes:**")
                    st.dataframe(
                        pd.DataFrame(cols_det).reset_index(drop=True),
                        width='stretch',
                        hide_index=True,
                        height=280,
                    )
