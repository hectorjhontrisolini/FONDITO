"""
FONDES - INDECI | Dashboard de inicio
Panel de resumen mostrado en Tab 1 cuando no hay solicitud seleccionada.
"""

from datetime import datetime
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from config import ARCHIVO_BITACORA
from utils import buscar_col, _norm_ubigeo, _calcular_etapa_fila
from alertas import mostrar_banner_alertas
from pestanas.evaluadores import _panel_evaluadores


def _renderizar_dashboard_inicio(sol_df, asi_pres_df, asi_virt_df, alertas, _perfil):
    """Dashboard de inicio: resumen general, alertas y métricas."""

    st.info("👈 Usa el buscador de la barra lateral para ver la **Ficha Técnica** de una solicitud.")

    # Banners de alerta del sistema
    mostrar_banner_alertas(alertas)

    # Resumen general
    st.markdown("### 📊 Resumen General")
    col_aprob_r = buscar_col(sol_df, ["Aprobado/Rechazado"])
    if col_aprob_r:
        total   = len(sol_df)
        _col_ds_r = buscar_col(sol_df, ["Fecha DS Transferencia Presupuestales"])
        aprob   = int(pd.to_datetime(sol_df[_col_ds_r], dayfirst=True, errors="coerce").notna().sum()) if _col_ds_r else 0
        rechaz  = int(sol_df[col_aprob_r].astype(str).str.contains("Rechazado", na=False).sum())

        # "En PLIEGO" = sin injerencia de FONDES aún
        # Criterio simple: Fecha ST-PENDIENTE ASIGNAR VERIFICADOR está vacía
        _col_st_pend = buscar_col(sol_df, ["Fecha ST-PENDIENTE ASIGNAR VERIFICADOR"])
        if _col_st_pend:
            en_pliego = int(pd.to_datetime(sol_df[_col_st_pend], dayfirst=True, errors="coerce").isna().sum())
        else:
            en_pliego = 0

        # Desestimadas = Rechazado en col + PLIEGO-SOLICITUD DESAPROBADO + PLIEGO-SOLICITUD RECHAZADO
        _col_pliego_des = buscar_col(sol_df, ["Fecha PLIEGO-SOLICITUD DESAPROBADO"])
        _col_pliego_rec = buscar_col(sol_df, ["Fecha PLIEGO-SOLICITUD RECHAZADO"])
        _mask_rech_col  = sol_df[col_aprob_r].astype(str).str.contains("Rechazado", na=False)
        _mask_pliego_d  = pd.to_datetime(sol_df[_col_pliego_des], dayfirst=True, errors="coerce").notna() if _col_pliego_des else pd.Series(False, index=sol_df.index)
        _mask_pliego_r  = pd.to_datetime(sol_df[_col_pliego_rec], dayfirst=True, errors="coerce").notna() if _col_pliego_rec else pd.Series(False, index=sol_df.index)
        rechaz = int((_mask_rech_col | _mask_pliego_d | _mask_pliego_r).sum())

        tramite = total - aprob - rechaz - en_pliego
        pct_a  = aprob    / total * 100
        pct_r  = rechaz   / total * 100
        pct_t  = tramite  / total * 100
        pct_p  = en_pliego/ total * 100

        # ── Barra apilada horizontal ───────────────────────────────────
        fig_res = go.Figure()
        for val, pct, label, color in [
            (en_pliego, pct_p, "Sin llegar a ST", "#9B59B6"),
            (tramite,   pct_t, "En trámite",      "#378ADD"),
            (rechaz,    pct_r, "Desestimadas",    "#E24B4A"),
            (aprob,     pct_a, "DS-Aprobado",     "#1D9E75"),
        ]:
            if val > 0:
                fig_res.add_trace(go.Bar(
                    x=[val], y=["Solicitudes"],
                    orientation="h",
                    name=label,
                    marker_color=color,
                    text=f"<b>{val:,}</b><br>{pct:.1f}%",
                    textposition="inside",
                    insidetextanchor="middle",
                    textfont=dict(size=14, color="white", family="Arial"),
                    hovertemplate=f"<b>{label}</b><br>{val:,} solicitudes<br>{pct:.1f}% del total<extra></extra>",
                    width=0.55,
                ))
        fig_res.update_layout(
            barmode="stack",
            height=110,
            margin=dict(l=0, r=0, t=8, b=0),
            showlegend=True,
            legend=dict(orientation="h", y=-0.35, x=0.5, xanchor="center", font=dict(size=12)),
            xaxis=dict(visible=False, range=[0, total * 1.02]),
            yaxis=dict(visible=False),
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_res, config={"displayModeBar": False})

        # Métricas como botones interactivos
        mc1, mc2, mc3, mc4, mc5 = st.columns(5)
        with mc1:
            st.metric("📋 Total", f"{total:,}")
            if st.button("🔍 Desglose", key="btn_desg_total", use_container_width=True):
                st.session_state["desglose_activo"] = "total" if st.session_state.get("desglose_activo") != "total" else ""
        with mc2:
            st.metric("🟣 Sin llegar a ST", f"{en_pliego:,}", delta=f"{pct_p:.1f}%", delta_color="off")
            if st.button("🔍 Desglose", key="btn_desg_pliego", use_container_width=True):
                st.session_state["desglose_activo"] = "pliego" if st.session_state.get("desglose_activo") != "pliego" else ""
        with mc3:
            st.metric("🔄 En trámite", f"{tramite:,}", delta=f"{pct_t:.1f}%", delta_color="off")
            if st.button("🔍 Desglose", key="btn_desg_tramite", use_container_width=True):
                st.session_state["desglose_activo"] = "tramite" if st.session_state.get("desglose_activo") != "tramite" else ""
        with mc4:
            st.metric("❌ Desestimadas", f"{rechaz:,}", delta=f"{pct_r:.1f}%", delta_color="inverse")
            if st.button("🔍 Desglose", key="btn_desg_desest", use_container_width=True):
                st.session_state["desglose_activo"] = "desestimadas" if st.session_state.get("desglose_activo") != "desestimadas" else ""
        with mc5:
            st.metric("✅ DS-Aprobado", f"{aprob:,}", delta=f"{pct_a:.1f}%", delta_color="normal")
            if st.button("🔍 Desglose", key="btn_desg_ds", use_container_width=True):
                st.session_state["desglose_activo"] = "ds" if st.session_state.get("desglose_activo") != "ds" else ""

        # ── Paneles de desglose ─────────────────────────────────────────
        _desg = st.session_state.get("desglose_activo", "")

        if _desg == "total":
            with st.container(border=True):
                st.markdown("#### 📋 Desglose del Total — Por tipo de solicitud")
                _col_tipo_d = buscar_col(sol_df, ["Tipo Solicitud", "Tipo de Solicitud"])
                if _col_tipo_d:
                    _tipo_cnt = sol_df[_col_tipo_d].value_counts().reset_index()
                    _tipo_cnt.columns = ["Tipo de Solicitud", "Cantidad"]
                    _tipo_cnt["% del total"] = (_tipo_cnt["Cantidad"] / total * 100).round(1)
                    _fig_dt = px.bar(_tipo_cnt, x="Cantidad", y="Tipo de Solicitud", orientation="h",
                                     text="Cantidad", color="Tipo de Solicitud",
                                     color_discrete_sequence=["#378ADD", "#1D9E75", "#9B59B6"])
                    _fig_dt.update_traces(textposition="inside", textfont=dict(size=14, color="white"))
                    _fig_dt.update_layout(height=200, margin=dict(l=0,r=0,t=10,b=10),
                                          showlegend=False, xaxis=dict(visible=False),
                                          yaxis=dict(tickfont=dict(size=12)))
                    st.plotly_chart(_fig_dt, config={"displayModeBar": False})
                    st.dataframe(_tipo_cnt, width='stretch', hide_index=True)

        elif _desg == "pliego":
            with st.container(border=True):
                st.markdown("#### 🟣 Sin llegar a ST — ¿Dónde están?")
                st.caption("Solicitudes que aún no tienen `Fecha ST-PENDIENTE ASIGNAR VERIFICADOR`")
                _col_st_p   = buscar_col(sol_df, ["Fecha ST-PENDIENTE ASIGNAR VERIFICADOR"])
                _col_pend_p = buscar_col(sol_df, ["Fecha PLIEGO-PENDIENTE ENVIAR A ST"])
                _col_elab_p = buscar_col(sol_df, ["Fecha PLIEGO-EN ELABORACION"])
                _sin_st = sol_df[pd.to_datetime(sol_df[_col_st_p], dayfirst=True, errors="coerce").isna()] if _col_st_p else pd.DataFrame()
                if not _sin_st.empty:
                    _tiene_pend = pd.to_datetime(_sin_st[_col_pend_p], dayfirst=True, errors="coerce").notna() if _col_pend_p else pd.Series(False, index=_sin_st.index)
                    n_alcalde = int(_tiene_pend.sum())
                    n_registrador = len(_sin_st) - n_alcalde
                    _dp1, _dp2 = st.columns(2)
                    with _dp1:
                        st.metric("📝 En bandeja del Registrador", f"{n_registrador:,}",
                                  help="PLIEGO-EN ELABORACIÓN: El registrador está armando el expediente")
                    with _dp2:
                        st.metric("👔 En bandeja del Alcalde", f"{n_alcalde:,}",
                                  help="PLIEGO-PENDIENTE ENVIAR A ST: Listo para enviar, esperando firma del Alcalde")
                    _fig_pl = go.Figure()
                    _fig_pl.add_trace(go.Bar(x=[n_registrador], y=[""], orientation="h", name="Registrador",
                        marker_color="#9B59B6", text=f"<b>{n_registrador}</b><br>Registrador",
                        textposition="inside", textfont=dict(size=13, color="white"), width=0.4))
                    _fig_pl.add_trace(go.Bar(x=[n_alcalde], y=[""], orientation="h", name="Alcalde",
                        marker_color="#E67E22", text=f"<b>{n_alcalde}</b><br>Alcalde",
                        textposition="inside", textfont=dict(size=13, color="white"), width=0.4))
                    _fig_pl.update_layout(barmode="stack", height=80, margin=dict(l=0,r=0,t=0,b=0),
                        showlegend=False, xaxis=dict(visible=False), yaxis=dict(visible=False),
                        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
                    st.plotly_chart(_fig_pl, config={"displayModeBar": False})

                    # ── Tabla: Municipios con solicitud en bandeja del Alcalde ──────
                    if n_alcalde > 0:
                        _df_alcalde = _sin_st[_tiene_pend].copy()

                        st.markdown(
                            f"##### 👔 Municipios con solicitud en bandeja del Alcalde "
                            f"({n_alcalde} solicitudes de financiamiento)"
                        )
                        st.caption("Estado: **PLIEGO-PENDIENTE ENVIAR A ST** — Listos para enviar, aguardando firma del Alcalde.")

                        _col_nro_p  = buscar_col(sol_df, ["Nro Solicitud"])
                        _col_tipo_a = buscar_col(sol_df, ["Tipo Solicitud", "Tipo de Solicitud"])
                        _col_dep_p  = buscar_col(sol_df, ["DEPARTAMENTO"])
                        _col_pro_p  = buscar_col(sol_df, ["PROVINCIA"])
                        _col_dis_p  = buscar_col(sol_df, ["DISTRITO"])
                        _col_fec_p  = buscar_col(sol_df, ["Fecha PLIEGO-PENDIENTE ENVIAR A ST"])
                        _col_ubi_s  = buscar_col(sol_df, ["Código de pliego(UBIGEO)", "UBIGEO"])

                        # ── Construir lookup UBIGEO_KEY → teléfono desde asistencias ──
                        # Columnas de teléfono candidatas (presencial y virtual)
                        _c_tel_p = buscar_col(asi_pres_df, ["N° CELULAR", "CELULAR", "TELEFONO",
                                                             "NUMERO DE TELEFONO", "CELULAR/TELEFONO"])
                        _c_tel_v = buscar_col(asi_virt_df, ["NUMERO DE TELEFONO", "TELEFONO",
                                                             "N° CELULAR", "CELULAR", "CELULAR/TELEFONO"])
                        # Columnas de fecha (para priorizar registros más recientes)
                        _c_fec_p = buscar_col(asi_pres_df, ["FECHA", "Fecha", "FECHA ASISTENCIA"])
                        _c_fec_v = buscar_col(asi_virt_df, ["FECHA", "Fecha", "FECHA ASISTENCIA"])

                        _tel_lookup: dict = {}  # UBIGEO_KEY → (fecha, telefono)

                        def _actualizar_lookup(df, col_tel, col_fec):
                            if df.empty or col_tel is None:
                                return
                            if "UBIGEO_KEY" not in df.columns:
                                return
                            for _, _r in df.iterrows():
                                _ubk = str(_r.get("UBIGEO_KEY", "")).strip()
                                _tel = str(_r.get(col_tel, "")).strip()
                                if not _ubk or not _tel or _tel.lower() in ("nan","none","","—"):
                                    continue
                                _fec = pd.to_datetime(_r.get(col_fec), errors="coerce") if col_fec else pd.NaT
                                _prev = _tel_lookup.get(_ubk)
                                if _prev is None:
                                    _tel_lookup[_ubk] = (_fec, _tel)
                                else:
                                    # Preferir el registro más reciente
                                    if pd.notna(_fec) and (pd.isna(_prev[0]) or _fec > _prev[0]):
                                        _tel_lookup[_ubk] = (_fec, _tel)

                        _actualizar_lookup(asi_pres_df, _c_tel_p, _c_fec_p)
                        _actualizar_lookup(asi_virt_df, _c_tel_v, _c_fec_v)

                        # Mapear teléfono a cada fila del Alcalde
                        def _get_tel(row):
                            if _col_ubi_s:
                                _ubk = _norm_ubigeo(row.get(_col_ubi_s, ""))
                                _entry = _tel_lookup.get(_ubk)
                                if _entry:
                                    return _entry[1]
                            return "—"

                        _tbl_alc = {}
                        if _col_nro_p:  _tbl_alc["N° Solicitud"]  = _df_alcalde[_col_nro_p].astype(str)
                        if _col_tipo_a: _tbl_alc["Tipo"]           = _df_alcalde[_col_tipo_a].astype(str)
                        if _col_dep_p:  _tbl_alc["Departamento"]  = _df_alcalde[_col_dep_p].astype(str).str.title()
                        if _col_pro_p:  _tbl_alc["Provincia"]     = _df_alcalde[_col_pro_p].astype(str).str.title()
                        if _col_dis_p:  _tbl_alc["Distrito"]      = _df_alcalde[_col_dis_p].astype(str).str.title()
                        # Teléfono desde asistencias
                        _tbl_alc["Teléfono"] = _df_alcalde.apply(_get_tel, axis=1)
                        if _col_fec_p:
                            _fechas_pend = pd.to_datetime(_df_alcalde[_col_fec_p], dayfirst=True, errors="coerce")
                            _tbl_alc["Fecha en bandeja"] = _fechas_pend.dt.strftime("%d/%m/%Y").fillna("—")
                            _dias_alc = (pd.Timestamp.now() - _fechas_pend).dt.days
                            _tbl_alc["Días en espera"] = _dias_alc.where(
                                _fechas_pend.notna(), other=pd.NA
                            ).astype("Int64")

                        if _tbl_alc:
                            _df_tbl_alc = pd.DataFrame(_tbl_alc).reset_index(drop=True)
                            if "Días en espera" in _df_tbl_alc.columns:
                                _df_tbl_alc = _df_tbl_alc.sort_values(
                                    "Días en espera", ascending=False, na_position="last"
                                ).reset_index(drop=True)
                            _df_tbl_alc.insert(0, "N°", range(1, len(_df_tbl_alc) + 1))
                            st.dataframe(
                                _df_tbl_alc,
                                width="stretch",
                                hide_index=True,
                                height=min(460, 42 + len(_df_tbl_alc) * 35),
                            )


        elif _desg == "tramite":
            with st.container(border=True):
                st.markdown("#### 🔄 En trámite — Estado actual por organismo")
                _col_st_t  = buscar_col(sol_df, ["Fecha ST-PENDIENTE ASIGNAR VERIFICADOR"])
                _col_ds_t  = buscar_col(sol_df, ["Fecha DS Transferencia Presupuestales"])
                _col_apr_t = buscar_col(sol_df, ["Aprobado/Rechazado"])
                _col_pd_t  = buscar_col(sol_df, ["Fecha PLIEGO-SOLICITUD DESAPROBADO"])
                _col_pr_t  = buscar_col(sol_df, ["Fecha PLIEGO-SOLICITUD RECHAZADO"])
                if _col_st_t:
                    _con_st_t = sol_df[pd.to_datetime(sol_df[_col_st_t], dayfirst=True, errors="coerce").notna()]
                    _no_ds_t  = pd.to_datetime(_con_st_t[_col_ds_t], dayfirst=True, errors="coerce").isna() if _col_ds_t else pd.Series(True, index=_con_st_t.index)
                    _no_rec_t = ~_con_st_t[_col_apr_t].astype(str).str.strip().str.fullmatch("Rechazado", na=False) if _col_apr_t else pd.Series(True, index=_con_st_t.index)
                    # Excluir PLIEGO-DESAPROBADO y PLIEGO-RECHAZADO (van a Desestimadas)
                    _no_pd_t  = pd.to_datetime(_con_st_t[_col_pd_t], dayfirst=True, errors="coerce").isna() if _col_pd_t else pd.Series(True, index=_con_st_t.index)
                    _no_pr_t  = pd.to_datetime(_con_st_t[_col_pr_t], dayfirst=True, errors="coerce").isna() if _col_pr_t else pd.Series(True, index=_con_st_t.index)
                    _en_tr = _con_st_t[_no_ds_t & _no_rec_t & _no_pd_t & _no_pr_t].copy()
                    _en_tr["_etapa"] = _en_tr.apply(lambda r: _calcular_etapa_fila(r.to_dict()), axis=1)

                    # Grupos corregidos
                    _et_st       = {e for e in _en_tr["_etapa"].unique() if e.startswith("ST-")}
                    _et_pliego   = {"PLIEGO-SOLICITUD EN SUBSANACIÓN","PLIEGO-SOLICITUD EN SUBSANAC."}
                    _et_cenepred = {e for e in _en_tr["_etapa"].unique() if "CENEPRED" in e}
                    _et_indeci   = {e for e in _en_tr["_etapa"].unique() if "INDECI" in e}
                    _et_calif    = {"ST-EXPEDIENTE CALIFICADO","EN PRIORIZACIÓN DE ACTA"}

                    n_st       = int(_en_tr["_etapa"].isin(_et_st).sum())
                    n_pliego   = int(_en_tr["_etapa"].isin(_et_pliego).sum())
                    n_cenepred = int(_en_tr["_etapa"].isin(_et_cenepred).sum())
                    n_indeci   = int(_en_tr["_etapa"].isin(_et_indeci).sum())
                    n_calif    = int(_en_tr["_etapa"].isin(_et_calif).sum())

                    # 5 métricas
                    _dt1, _dt2, _dt3, _dt4, _dt5 = st.columns(5)
                    _dt1.metric("🏢 ST-FONDES",       f"{n_st:,}",       help="Solo etapas ST-*: verificación y observaciones")
                    _dt2.metric("👔 PLIEGO-Alcalde",  f"{n_pliego:,}",   help="PLIEGO-SOLICITUD EN SUBSANACIÓN: responsabilidad del Alcalde")
                    _dt3.metric("🔬 CENEPRED",        f"{n_cenepred:,}", help="En evaluación CENEPRED")
                    _dt4.metric("🛡️ INDECI",          f"{n_indeci:,}",  help="En evaluación INDECI")
                    _dt5.metric("✔️ Calificado",      f"{n_calif:,}",   help="ST-EXPEDIENTE CALIFICADO + EN PRIORIZACIÓN DE ACTA")

                    # Barra con 5 segmentos
                    _fig_tr = go.Figure()
                    for v, l, c in [
                        (n_st,       "ST-FONDES",      "#378ADD"),
                        (n_pliego,   "PLIEGO-Alcalde", "#E67E22"),
                        (n_cenepred, "CENEPRED",       "#8E44AD"),
                        (n_indeci,   "INDECI",         "#16A085"),
                        (n_calif,    "Calificado",     "#1D9E75"),
                    ]:
                        if v > 0:
                            _fig_tr.add_trace(go.Bar(
                                x=[v], y=[""], orientation="h", name=l,
                                marker_color=c,
                                text=f"<b>{v}</b>",
                                textposition="inside",
                                textfont=dict(size=12, color="white"),
                                width=0.4,
                            ))
                    _fig_tr.update_layout(
                        barmode="stack", height=80,
                        margin=dict(l=0,r=0,t=0,b=0),
                        showlegend=True,
                        legend=dict(orientation="h", y=-0.7, x=0.5, xanchor="center", font=dict(size=10)),
                        xaxis=dict(visible=False), yaxis=dict(visible=False),
                        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                    )
                    st.plotly_chart(_fig_tr, config={"displayModeBar": False})

                    # Detalle por etapa
                    st.markdown("**Detalle por etapa:**")
                    _etapa_det = _en_tr["_etapa"].value_counts().reset_index()
                    _etapa_det.columns = ["Etapa", "Cantidad"]
                    st.dataframe(_etapa_det, width='stretch', hide_index=True)

        elif _desg == "desestimadas":
            with st.container(border=True):
                st.markdown("#### ❌ Desestimadas — Rechazadas + Desaprobadas")
                _col_apr_d  = buscar_col(sol_df, ["Aprobado/Rechazado"])
                _col_pd_d   = buscar_col(sol_df, ["Fecha PLIEGO-SOLICITUD DESAPROBADO"])
                _col_pr_d   = buscar_col(sol_df, ["Fecha PLIEGO-SOLICITUD RECHAZADO"])

                # Construir DataFrame combinado
                _mask_rech  = sol_df[_col_apr_d].astype(str).str.strip().str.fullmatch("Rechazado", na=False) if _col_apr_d else pd.Series(False, index=sol_df.index)
                _mask_pd    = pd.to_datetime(sol_df[_col_pd_d], dayfirst=True, errors="coerce").notna() if _col_pd_d else pd.Series(False, index=sol_df.index)
                _mask_pr    = pd.to_datetime(sol_df[_col_pr_d], dayfirst=True, errors="coerce").notna() if _col_pr_d else pd.Series(False, index=sol_df.index)
                _desest = sol_df[_mask_rech | _mask_pd | _mask_pr].copy()

                if not _desest.empty:
                    _desest["_etapa"] = _desest.apply(lambda r: _calcular_etapa_fila(r.to_dict()), axis=1)

                    # Rechazadas en ST-FONDES (col Rechazado + etapa ST-*)
                    _mask_st_rech   = _desest["_etapa"].str.startswith("ST-") | _desest["_etapa"].isin({"PLIEGO-SOLICITUD RECHAZADO","PLIEGO-SOLICITUD DESAPROBADO"}) & ~(_mask_pd[_desest.index] | _mask_pr[_desest.index])
                    _et_rech_st     = _desest[_desest["_etapa"].str.startswith("ST-", na=False)]
                    # Desaprobadas PLIEGO (nueva columna)
                    _et_pliego_des  = sol_df[_mask_pd & ~_mask_rech]
                    _et_pliego_rec  = sol_df[_mask_pr & ~_mask_rech]
                    # Desaprobadas en evaluación (etapa CENEPRED/INDECI)
                    _et_eval_des    = _desest[_desest["_etapa"].str.contains("CENEPRED|INDECI|PRIORIZACIÓN|CALIFICADO", na=False)]

                    n_rech_st   = len(_et_rech_st)
                    n_pliego_d  = len(_et_pliego_des)
                    n_pliego_r  = len(_et_pliego_rec)
                    n_desap_ev  = len(_et_eval_des)

                    _dd1, _dd2, _dd3, _dd4 = st.columns(4)
                    _dd1.metric("🔴 Rechazadas ST-FONDES",       f"{n_rech_st:,}",  help="Rechazadas en etapas ST por Secretaría Técnica")
                    _dd2.metric("🔴 PLIEGO-Desaprobado",         f"{n_pliego_d:,}", help="PLIEGO-SOLICITUD DESAPROBADO por el organismo evaluador")
                    _dd3.metric("🔴 PLIEGO-Rechazado",           f"{n_pliego_r:,}", help="PLIEGO-SOLICITUD RECHAZADO por Secretaría Técnica")
                    _dd4.metric("🔴 Desaprobadas (Evaluación)",  f"{n_desap_ev:,}", help="Desaprobadas en evaluación CENEPRED o INDECI")

                    _fig_ds = go.Figure()
                    for v, l, c in [
                        (n_rech_st,  "Rechazadas ST",      "#C0392B"),
                        (n_pliego_d, "PLIEGO-Desaprobado", "#E74C3C"),
                        (n_pliego_r, "PLIEGO-Rechazado",   "#E57373"),
                        (n_desap_ev, "Desap. Evaluación",  "#FF8A80"),
                    ]:
                        if v > 0:
                            _fig_ds.add_trace(go.Bar(
                                x=[v], y=[""], orientation="h", name=l,
                                marker_color=c,
                                text=f"<b>{v}</b>",
                                textposition="inside",
                                textfont=dict(size=12, color="white"),
                                width=0.4,
                            ))
                    _fig_ds.update_layout(
                        barmode="stack", height=80,
                        margin=dict(l=0,r=0,t=0,b=0),
                        showlegend=True,
                        legend=dict(orientation="h", y=-0.7, x=0.5, xanchor="center", font=dict(size=10)),
                        xaxis=dict(visible=False), yaxis=dict(visible=False),
                        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                    )
                    st.plotly_chart(_fig_ds, config={"displayModeBar": False})

        elif _desg == "ds":
            with st.container(border=True):
                st.markdown("#### ✅ DS-Aprobado — Decretos y Municipalidades favorecidas")
                _col_ds_d  = buscar_col(sol_df, ["Fecha DS Transferencia Presupuestales"])
                _col_ds_n  = buscar_col(sol_df, ["DS Transferencia Presupuestales"])
                _col_ent_d = buscar_col(sol_df, ["Entidad"])
                _col_nro_d = buscar_col(sol_df, ["Nro Solicitud"])
                _col_mon_d = buscar_col(sol_df, ["Monto Financiamiento(Solicitado)"])
                if _col_ds_d:
                    _con_ds = sol_df[pd.to_datetime(sol_df[_col_ds_d], dayfirst=True, errors="coerce").notna()].copy()
                    # Resumen por DS
                    if _col_ds_n:
                        _ds_resumen = _con_ds.groupby(_col_ds_n).agg(
                            N_Solicitudes=(_col_nro_d, "count"),
                            Fecha=(_col_ds_d, "first"),
                        ).reset_index().sort_values("Fecha", ascending=False)
                        _ds_resumen.columns = ["Decreto Supremo", "N° Solicitudes", "Fecha"]
                        _ds_resumen["Fecha"] = pd.to_datetime(_ds_resumen["Fecha"], dayfirst=True, errors="coerce").dt.strftime("%d/%m/%Y")
                        st.markdown("**Decretos emitidos:**")
                        st.dataframe(_ds_resumen, width='stretch', hide_index=True)
                    # Lista de municipalidades
                    st.markdown("**Municipalidades favorecidas:**")
                    _cols_ds_t = {}
                    if _col_nro_d: _cols_ds_t["N° Sol."] = _con_ds[_col_nro_d]
                    if _col_ent_d: _cols_ds_t["Municipalidad"] = _con_ds[_col_ent_d].astype(str).str.replace(r"(?i)^MUNICIPALIDAD\s*","",regex=True).str.strip()
                    if _col_ds_n:  _cols_ds_t["Decreto"] = _con_ds[_col_ds_n]
                    if _col_ds_d:  _cols_ds_t["Fecha DS"] = pd.to_datetime(_con_ds[_col_ds_d], dayfirst=True, errors="coerce").dt.strftime("%d/%m/%Y")
                    if _col_mon_d: _cols_ds_t["Monto"] = _con_ds[_col_mon_d]
                    _tbl_ds = pd.DataFrame(_cols_ds_t).reset_index(drop=True)
                    st.dataframe(_tbl_ds, width='stretch', hide_index=True, height=350)

    # Métricas de asistencias del mes en curso
    _hoy_a = pd.Timestamp.now()
    _ini_mes = pd.Timestamp(_hoy_a.year, _hoy_a.month, 1)

    def _conteo_mes(df, col_fecha):
        if df.empty or col_fecha not in df.columns:
            return 0
        f = pd.to_datetime(df[col_fecha], errors="coerce")
        return int(((f >= _ini_mes) & (f <= _hoy_a)).sum())

    n_pres_mes = _conteo_mes(asi_pres_df, "FECHA")
    n_virt_mes = _conteo_mes(asi_virt_df, "FECHA")
    n_total_mes = n_pres_mes + n_virt_mes
    if n_total_mes > 0:
        st.markdown("#### 🤝 Asistencias técnicas — mes en curso")
        a1, a2, a3 = st.columns(3)
        a1.metric("Total del mes", f"{n_total_mes:,}")
        a2.metric("👥 Presenciales", f"{n_pres_mes:,}")
        a3.metric("💻 Virtuales", f"{n_virt_mes:,}")

    # Widget compacto de evaluadores
    st.divider()
    with st.expander("👤 Carga de evaluadores — Vista rápida", expanded=False):
        try:
            _panel_evaluadores(sol_df, _perfil, compact=True)
        except Exception as _e_eval:
            st.error(f"❌ Error en panel evaluadores: {_e_eval}")

    # Distribución por tipo de solicitud
    col_tipo_r = buscar_col(sol_df, ["Tipo Solicitud"])
    if col_tipo_r:
        st.markdown("#### Por Tipo de Solicitud")
        dist_tipo = sol_df[col_tipo_r].value_counts().reset_index()
        dist_tipo.columns = ["Tipo", "Cantidad"]
        fig_tipo = px.bar(
            dist_tipo,
            x="Cantidad",
            y="Tipo",
            orientation="h",
            text="Cantidad",
            color="Tipo",
        )
        fig_tipo.update_traces(
            textposition="inside",
            textfont=dict(size=18, color="white", family="Arial Black"),
            insidetextanchor="middle",
        )
        fig_tipo.update_layout(
            height=max(280, 60 * len(dist_tipo)),
            showlegend=False,
            yaxis={"categoryorder": "total ascending"},
            margin=dict(l=0, r=20, t=10, b=10),
            xaxis_title="",
            yaxis_title="",
        )
        st.plotly_chart(fig_tipo)

    # Atenciones recientes
    if ARCHIVO_BITACORA.exists():
        try:
            bit_resumen = pd.read_excel(ARCHIVO_BITACORA)
            st.markdown(f"#### 📞 Últimas atenciones ({len(bit_resumen)} total)")
            st.dataframe(
                bit_resumen.iloc[::-1].head(5).reset_index(drop=True),
                width='stretch',
                hide_index=True,
            )
        except Exception:
            pass
