"""
FONDES - INDECI | Pestañas de consulta y análisis
Tab 4: Consulta DEE por Municipalidad
Tab 5: Estadísticas e Indicadores
"""

from datetime import datetime
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from config import _COLS_FLUJO
from utils import buscar_col, fmt, _norm_ubigeo, _calcular_etapa_fila, _imp_fmt_monto


def render_tab4(ctx):
    """Tab 4: Consulta DEE por Municipalidad."""
    sol_df      = ctx["sol_df"]
    dee_df      = ctx["dee_df"]
    ubi_df      = ctx["ubi_df"]
    asi_pres_df = ctx["asi_pres_df"]
    asi_virt_df = ctx["asi_virt_df"]

    # Limpiar diálogo de Tab 2 si quedó abierto al cambiar de pestaña
    if "dialogo_ficha" in st.session_state:
        del st.session_state["dialogo_ficha"]

    st.markdown("## 🔍 Consulta DEE por Municipalidad")
    st.caption("Busque una municipalidad para ver todas sus Declaratorias de Estado de Emergencia.")

    # Construir catálogo de municipalidades desde SOLICITUDES
    _col_ent = buscar_col(sol_df, ["Entidad"])
    _col_dep = buscar_col(sol_df, ["DEPARTAMENTO"])
    _col_pro = buscar_col(sol_df, ["PROVINCIA"])
    _col_dis = buscar_col(sol_df, ["DISTRITO"])
    _col_ubi = buscar_col(sol_df, ["Código de pliego(UBIGEO)"])

    if _col_ent:
        # Crear catálogo único usando UBIGEO como clave — evita colapsar
        # municipios distintos que comparten nombre de distrito/provincia
        _subset_dedup = [c for c in [_col_ubi, _col_ent] if c]
        _catalogo = sol_df[[_col_ent, _col_dep, _col_pro, _col_dis, _col_ubi]]\
            .drop_duplicates(subset=_subset_dedup).copy()
        _catalogo = _catalogo[_catalogo[_col_ent].notna()].sort_values(_col_ent)
        _catalogo["_label"] = (
            _catalogo[_col_ent].astype(str) + "  ·  " +
            _catalogo[_col_dis].astype(str) + ", " +
            _catalogo[_col_pro].astype(str) + ", " +
            _catalogo[_col_dep].astype(str)
        )

        # Campo de búsqueda
        texto_buscar = st.text_input(
            "🏛️ Nombre de Municipalidad",
            placeholder="Ej: PAUCARA, CELENDÍN, CHONTALI...",
            key="buscar_muni_dee",
        )

        if texto_buscar.strip():
            _filtro = _catalogo[
                _catalogo["_label"].astype(str).str.upper().str.contains(
                    texto_buscar.strip().upper(), na=False, regex=False
                )
            ]

            if _filtro.empty:
                st.warning(f"No se encontró municipalidad con '{texto_buscar}'")
            else:
                st.caption(f"{len(_filtro)} resultado(s)")

                # Mostrar opciones con radio buttons
                opciones = _filtro["_label"].tolist()
                seleccion = st.radio(
                    "Seleccione la municipalidad:",
                    opciones,
                    key="radio_muni_dee",
                )

                if seleccion:
                    # Obtener datos de la municipalidad seleccionada
                    fila_muni = _filtro[_filtro["_label"] == seleccion].iloc[0]
                    entidad_sel = fila_muni[_col_ent]
                    ubigeo_sel = fila_muni[_col_ubi]

                    st.divider()
                    st.markdown(f"### 🏛️ {entidad_sel}")
                    st.markdown(
                        f"**{fmt(fila_muni[_col_dis])}**, "
                        f"{fmt(fila_muni[_col_pro])}, "
                        f"{fmt(fila_muni[_col_dep])}"
                    )

                    # Buscar TODAS las DEE de esta municipalidad
                    _col_dee_decl = buscar_col(sol_df, ["Declaratoria Estado de Emergencia"])
                    _col_dee_ini  = buscar_col(sol_df, ["Fecha Inicio DEE"])
                    _col_dee_fin  = buscar_col(sol_df, ["Fecha Fin DEE"])
                    _col_dee_tipo = buscar_col(sol_df, ["Tipo Evento DEE"])
                    _col_dee_pel  = buscar_col(sol_df, ["Tipo de Peligro DEE"])
                    _col_dee_plazo = buscar_col(sol_df, ["Plazo DEE"])

                    # Filtrar por entidad
                    dee_muni = sol_df[sol_df[_col_ent] == entidad_sel].copy()

                    # Filtrar solo filas con DEE
                    if _col_dee_decl:
                        dee_muni = dee_muni[
                            dee_muni[_col_dee_decl].astype(str).str.strip().ne("") &
                            dee_muni[_col_dee_decl].notna() &
                            dee_muni[_col_dee_decl].astype(str).str.strip().ne(" ")
                        ]

                    if dee_muni.empty:
                        st.info("Esta municipalidad no tiene Declaratorias de Estado de Emergencia registradas.")
                    else:
                        # Construir tabla de DEE
                        cols_mostrar_dee = {}
                        if _col_dee_decl: cols_mostrar_dee["DEE"] = dee_muni[_col_dee_decl]
                        if _col_dee_tipo: cols_mostrar_dee["Tipo Evento"] = dee_muni[_col_dee_tipo]
                        if _col_dee_pel:  cols_mostrar_dee["Peligro"] = dee_muni[_col_dee_pel]
                        if _col_dee_ini:  cols_mostrar_dee["Fecha Inicio"] = dee_muni[_col_dee_ini]
                        if _col_dee_fin:  cols_mostrar_dee["Fecha Fin"] = dee_muni[_col_dee_fin]
                        if _col_dee_plazo: cols_mostrar_dee["Plazo (días)"] = dee_muni[_col_dee_plazo]

                        # Agregar estado: Vigente / Vencida
                        if _col_dee_fin:
                            _fin_parsed = pd.to_datetime(dee_muni[_col_dee_fin], dayfirst=True, errors="coerce")
                            cols_mostrar_dee["Estado"] = _fin_parsed.apply(
                                lambda x: "🟢 Vigente" if pd.notna(x) and x >= pd.Timestamp.now() else "🔴 Vencida"
                            )

                        tabla_dee_muni = pd.DataFrame(cols_mostrar_dee).drop_duplicates().reset_index(drop=True)

                        # Formatear fechas
                        for fc in ["Fecha Inicio", "Fecha Fin"]:
                            if fc in tabla_dee_muni.columns:
                                tabla_dee_muni[fc] = pd.to_datetime(
                                    tabla_dee_muni[fc], dayfirst=True, errors="coerce"
                                ).dt.strftime("%d/%m/%Y")

                        # Métricas
                        vigentes = tabla_dee_muni["Estado"].str.contains("Vigente", na=False).sum() if "Estado" in tabla_dee_muni.columns else 0
                        vencidas = len(tabla_dee_muni) - vigentes

                        m1, m2, m3 = st.columns(3)
                        m1.metric("Total DEE", len(tabla_dee_muni))
                        m2.metric("🟢 Vigentes", vigentes)
                        m3.metric("🔴 Vencidas", vencidas)

                        # Colorear filas: amarillo=vinculada a solicitud, rojo=vencida, verde=vigente
                        def _color_dee_tab4(row):
                            estado = str(row.get("Estado", ""))
                            if "Vigente" in estado:
                                return ["background-color:#28a745;color:#fff;font-weight:600"] * len(row)
                            elif "Vencida" in estado:
                                return ["background-color:#ff4d4d;color:#fff;font-weight:600"] * len(row)
                            else:
                                return ["background-color:#ffc107;color:#222;font-weight:600"] * len(row)

                        try:
                            st.dataframe(
                                tabla_dee_muni.style.apply(_color_dee_tab4, axis=1),
                                width='stretch',
                                hide_index=True,
                                height=350,
                            )
                        except Exception:
                            st.dataframe(
                                tabla_dee_muni,
                                width='stretch',
                                hide_index=True,
                                height=350,
                            )

                        # También mostrar las solicitudes vinculadas
                        st.divider()
                        st.markdown("#### 📋 Solicitudes vinculadas a esta municipalidad")
                        _col_nro_s = buscar_col(sol_df, ["Nro Solicitud"])
                        _col_tipo_s = buscar_col(sol_df, ["Tipo Solicitud"])
                        _col_denom_s = buscar_col(sol_df, ["Denominación de la intervención"])
                        _col_aprob_s = buscar_col(sol_df, ["Aprobado/Rechazado"])

                        sol_muni = sol_df[sol_df[_col_ent] == entidad_sel]
                        cols_sol_m = {}
                        if _col_nro_s: cols_sol_m["N° Sol."] = sol_muni[_col_nro_s]
                        if _col_tipo_s: cols_sol_m["Tipo"] = sol_muni[_col_tipo_s]
                        if _col_denom_s: cols_sol_m["Denominación"] = sol_muni[_col_denom_s]
                        if _col_dee_decl: cols_sol_m["DEE"] = sol_muni[_col_dee_decl]
                        if _col_aprob_s: cols_sol_m["Estado"] = sol_muni[_col_aprob_s]

                        tabla_sol_m = pd.DataFrame(cols_sol_m).reset_index(drop=True)
                        st.caption(f"{len(tabla_sol_m)} solicitud(es)")
                        st.dataframe(tabla_sol_m, width='stretch', hide_index=True, height=300)

                        # ── Asistencias técnicas de esta municipalidad ────────
                        _ent_norm = str(entidad_sel).strip().upper()
                        _pres_m4 = pd.DataFrame()
                        _virt_m4 = pd.DataFrame()
                        if not asi_pres_df.empty:
                            # presenciales no tienen "entidad", se cruza por distrito
                            _col_dist_p = "DISTRITO" if "DISTRITO" in asi_pres_df.columns else None
                            # extraer distrito desde la entidad seleccionada (después de "DISTRITAL DE " o "PROVINCIAL DE ")
                            import re as _re
                            _m = _re.search(r"(?:DISTRITAL DE|PROVINCIAL DE)\s+(.+)", _ent_norm)
                            _dist_busc = _m.group(1).strip() if _m else _ent_norm
                            if _col_dist_p:
                                _pres_m4 = asi_pres_df[
                                    asi_pres_df[_col_dist_p].astype(str).str.upper().str.strip() == _dist_busc
                                ]
                        if not asi_virt_df.empty:
                            _col_ent_v = "ENTIDAD O PLIEGO AL QUE PERTENECE" if "ENTIDAD O PLIEGO AL QUE PERTENECE" in asi_virt_df.columns else None
                            if _col_ent_v:
                                _virt_m4 = asi_virt_df[
                                    asi_virt_df[_col_ent_v].astype(str).str.upper().str.strip() == _ent_norm
                                ]

                        _total_asi_m4 = len(_pres_m4) + len(_virt_m4)
                        if _total_asi_m4 > 0:
                            st.divider()
                            st.markdown(f"#### 🤝 Asistencias técnicas — {_total_asi_m4} registro(s)")
                            ca4, cb4 = st.columns(2)
                            ca4.metric("👥 Presenciales", f"{len(_pres_m4):,}")
                            cb4.metric("💻 Virtuales", f"{len(_virt_m4):,}")

                            regs_m4 = []
                            for _, r in _pres_m4.iterrows():
                                regs_m4.append({
                                    "Fecha":   pd.to_datetime(r.get("FECHA"), errors="coerce"),
                                    "Tipo":    "👥 Pres.",
                                    "Persona": r.get("NOMBRE Y APELLIDOS", "—"),
                                    "Cargo":   r.get("CARGO", "—"),
                                    "Motivo":  r.get("MOTIVO DE LA VISITA", "—"),
                                    "Atendió": r.get("ING. ACARGO", "—"),
                                })
                            for _, r in _virt_m4.iterrows():
                                regs_m4.append({
                                    "Fecha":   pd.to_datetime(r.get("FECHA"), errors="coerce"),
                                    "Tipo":    "💻 Virt.",
                                    "Persona": r.get("NOMBRE2", "—"),
                                    "Cargo":   r.get("CARGO QUE OCUPA", "—"),
                                    "Motivo":  r.get("COMENTARIOS", "—"),
                                    "Atendió": "—",
                                })
                            if regs_m4:
                                df_m4 = pd.DataFrame(regs_m4).sort_values(
                                    "Fecha", ascending=False, na_position="last"
                                ).reset_index(drop=True)
                                df_m4["Fecha"] = df_m4["Fecha"].dt.strftime("%d/%m/%Y")
                                st.dataframe(df_m4, width='stretch', hide_index=True, height=300)
        else:
            st.info("Escriba el nombre de una municipalidad para buscar sus DEE.")
    else:
        st.error("No se encontró la columna de Entidad en los datos.")





def render_tab5(ctx):
    """Tab 5: Estadísticas e Indicadores."""
    sol_df = ctx["sol_df"]
    _perfil = ctx["perfil"]

    if "dialogo_ficha" in st.session_state:
        del st.session_state["dialogo_ficha"]

    st.markdown("## 📊 Estadísticas e Indicadores")

    # ── Preparar datos base ───────────────────────────────────────────────
    df = sol_df.copy()

    # Monto numérico
    df["monto_num"] = (
        df["Monto Financiamiento(Solicitado)"]
        .astype(str)
        .str.replace("S/.", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.strip()
    )
    df["monto_num"] = pd.to_numeric(df["monto_num"], errors="coerce")

    # Fecha de ingreso
    df["fecha_ingreso"] = pd.to_datetime(
        df["Fecha Ingreso Modulo FONDES(Creación)"], dayfirst=True, errors="coerce"
    )
    df["mes_ingreso"] = df["fecha_ingreso"].dt.to_period("M").astype(str)

    # Estado simplificado
    def estado_simple(v):
        v = str(v).strip()
        if "Aprobado" in v: return "Aprobado"
        if "Rechazado" in v: return "Rechazado"
        return "En proceso"
    df["estado_simple"] = df["Aprobado/Rechazado"].apply(estado_simple)

    # ── Selector de vista ─────────────────────────────────────────────────
    vista = st.radio(
        "Vista",
        ["🗺️ Territoriales", "📈 Flujo y Tiempo", "💰 Montos", "🏗️ Tipología", "👥 Evaluadores"],
        horizontal=True,
        key="est_vista",
    )

    PALETA = px.colors.qualitative.Safe

    # ═══════════════════════════════════════════════════════════════════════
    # VISTA 1 — TERRITORIALES
    # ═══════════════════════════════════════════════════════════════════════
    if vista == "🗺️ Territoriales":
        st.markdown("### Distribución Territorial de Solicitudes")

        # Solicitudes por Departamento
        dep_cnt = df["DEPARTAMENTO"].value_counts().reset_index()
        dep_cnt.columns = ["Departamento", "Solicitudes"]
        fig1 = px.bar(
            dep_cnt,
            x="Solicitudes", y="Departamento",
            orientation="h",
            title="Solicitudes por Departamento",
            color="Solicitudes",
            color_continuous_scale="Blues",
            text="Solicitudes",
        )
        fig1.update_traces(textposition="outside")
        fig1.update_layout(yaxis={"categoryorder": "total ascending"}, height=600, showlegend=False)
        st.plotly_chart(fig1)

        # Mapa de calor: Departamento × Estado
        st.markdown("#### Estado de Solicitudes por Departamento (top 15)")
        top_deps = dep_cnt.head(15)["Departamento"].tolist()
        heat_data = df[df["DEPARTAMENTO"].isin(top_deps)].groupby(
            ["DEPARTAMENTO", "estado_simple"]
        ).size().reset_index(name="n")
        fig2 = px.bar(
            heat_data,
            x="DEPARTAMENTO", y="n", color="estado_simple",
            barmode="stack",
            title="Composición por Estado — Top 15 Departamentos",
            color_discrete_map={
                "Aprobado": "#2ecc71",
                "Rechazado": "#e74c3c",
                "En proceso": "#3498db",
            },
            labels={"n": "N° Solicitudes", "DEPARTAMENTO": "Departamento", "estado_simple": "Estado"},
        )
        fig2.update_layout(xaxis_tickangle=-35, height=420)
        st.plotly_chart(fig2)

        # Treemap: Departamento > Provincia
        st.markdown("#### Mapa jerárquico: Departamento → Provincia")
        tree_data = df.groupby(["DEPARTAMENTO", "PROVINCIA"]).size().reset_index(name="n")
        fig3 = px.treemap(
            tree_data,
            path=["DEPARTAMENTO", "PROVINCIA"],
            values="n",
            title="Distribución Departamento → Provincia",
            color="n",
            color_continuous_scale="Blues",
        )
        fig3.update_layout(height=500)
        st.plotly_chart(fig3)

    # ═══════════════════════════════════════════════════════════════════════
    # VISTA 2 — FLUJO Y TIEMPO
    # ═══════════════════════════════════════════════════════════════════════
    elif vista == "📈 Flujo y Tiempo":
        st.markdown("### Evolución Temporal de Solicitudes")

        # Línea: ingresos por mes
        mes_cnt = df.groupby("mes_ingreso").size().reset_index(name="Solicitudes")
        mes_cnt = mes_cnt[mes_cnt["mes_ingreso"].str.len() == 7].sort_values("mes_ingreso")
        fig4 = px.line(
            mes_cnt,
            x="mes_ingreso", y="Solicitudes",
            title="Solicitudes Ingresadas por Mes",
            markers=True,
            text="Solicitudes",
            color_discrete_sequence=["#2980b9"],
        )
        fig4.update_traces(textposition="top center")
        fig4.update_layout(xaxis_title="Mes", yaxis_title="N° Solicitudes", height=400)
        st.plotly_chart(fig4)

        # Funnel del flujo
        st.markdown("#### Embudo del Flujo de Solicitudes")
        flujo_cols = [
            ("Ingresadas",                       "Fecha Ingreso Modulo FONDES(Creación)"),
            ("Enviadas a ST",                    "Fecha PLIEGO-PENDIENTE ENVIAR A ST"),
            ("En Verificación",                  "Fecha ST-EN VERIFICACIÓN"),
            ("Verificadas",                      "Fecha ST-VERIFICADO"),
            ("En Evaluación INDECI",             "Fecha INDECI-EN EVALUACIÓN"),
            ("Evaluadas INDECI",                 "Fecha INDECI-EVALUADO"),
            ("En Evaluación CENEPRED",           "Fecha CENEPRED-EN EVALUACIÓN"),
            ("Evaluadas CENEPRED",               "Fecha CENEPRED-EVALUADO"),
            ("En Priorización",                  "Fecha EN PRIORIZACIÓN DE ACTA"),
            ("Con DS Transferencia",             "Fecha DS Transferencia Presupuestales"),
        ]
        funnel_data = []
        for nombre, col in flujo_cols:
            if col in df.columns:
                n = df[col].notna().sum()
                validos = pd.to_datetime(df[col], dayfirst=True, errors="coerce").notna().sum()
                funnel_data.append({"Etapa": nombre, "N": validos})

        fig5 = go.Figure(go.Funnel(
            y=[d["Etapa"] for d in funnel_data],
            x=[d["N"] for d in funnel_data],
            textinfo="value+percent initial",
            marker={"color": ["#2980b9"] * len(funnel_data)},
        ))
        fig5.update_layout(title="Embudo del Proceso FONDES", height=500)
        st.plotly_chart(fig5)

        # Línea por mes coloreada por estado
        st.markdown("#### Ingresos por Mes y Estado")
        mes_est = df.groupby(["mes_ingreso", "estado_simple"]).size().reset_index(name="n")
        mes_est = mes_est[mes_est["mes_ingreso"].str.len() == 7].sort_values("mes_ingreso")
        fig6 = px.line(
            mes_est, x="mes_ingreso", y="n", color="estado_simple",
            title="Evolución mensual por Estado",
            markers=True,
            color_discrete_map={
                "Aprobado": "#2ecc71",
                "Rechazado": "#e74c3c",
                "En proceso": "#3498db",
            },
            labels={"mes_ingreso": "Mes", "n": "Solicitudes", "estado_simple": "Estado"},
        )
        fig6.update_layout(height=400)
        st.plotly_chart(fig6)

    # ═══════════════════════════════════════════════════════════════════════
    # VISTA 3 — MONTOS
    # ═══════════════════════════════════════════════════════════════════════
    elif vista == "💰 Montos":
        st.markdown("### Análisis de Montos Solicitados")

        df_m = df[df["monto_num"].notna() & (df["monto_num"] > 0)]

        # KPIs
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total solicitado", f"S/. {df_m['monto_num'].sum()/1e9:.2f} MM millones")
        k2.metric("Promedio por solicitud", f"S/. {df_m['monto_num'].mean():,.0f}")
        k3.metric("Monto máximo", f"S/. {df_m['monto_num'].max():,.0f}")
        k4.metric("Monto mínimo (>0)", f"S/. {df_m[df_m['monto_num']>0]['monto_num'].min():,.0f}")

        # Monto por Departamento
        dep_monto = df_m.groupby("DEPARTAMENTO")["monto_num"].sum().sort_values(ascending=False).head(15).reset_index()
        dep_monto.columns = ["Departamento", "Monto Total"]
        dep_monto["Monto (M)"] = dep_monto["Monto Total"] / 1e6
        fig7 = px.bar(
            dep_monto, x="Departamento", y="Monto (M)",
            title="Monto Total Solicitado por Departamento — Top 15 (millones S/.)",
            color="Monto (M)", color_continuous_scale="Greens",
            text=dep_monto["Monto (M)"].apply(lambda x: f"S/. {x:.1f}M"),
        )
        fig7.update_traces(textposition="outside")
        fig7.update_layout(xaxis_tickangle=-35, height=420, showlegend=False)
        st.plotly_chart(fig7)

        # Monto por Proceso GRD
        col_grd = "Proceso GRD"
        if col_grd in df_m.columns:
            grd_monto = df_m.groupby(col_grd)["monto_num"].sum().reset_index()
            grd_monto.columns = ["Proceso GRD", "Monto"]
            fig8 = px.pie(
                grd_monto, names="Proceso GRD", values="Monto",
                title="Distribución de Montos por Proceso GRD",
                color_discrete_sequence=PALETA,
                hole=0.4,
            )
            fig8.update_traces(textinfo="percent+label")
            st.plotly_chart(fig8)

        # Histograma de montos
        fig9 = px.histogram(
            df_m[df_m["monto_num"] < 5e6],
            x="monto_num",
            nbins=40,
            title="Distribución de Montos (solicitudes < S/. 5M)",
            labels={"monto_num": "Monto (S/.)"},
            color_discrete_sequence=["#2980b9"],
        )
        fig9.update_layout(height=350)
        st.plotly_chart(fig9)

    # ═══════════════════════════════════════════════════════════════════════
    # VISTA 4 — TIPOLOGÍA
    # ═══════════════════════════════════════════════════════════════════════
    elif vista == "🏗️ Tipología":
        st.markdown("### Análisis por Tipología e Intervención")

        c_left, c_right = st.columns(2)

        # Proceso GRD
        grd_cnt = df["Proceso GRD"].value_counts().reset_index()
        grd_cnt.columns = ["Proceso", "N"]
        fig10 = px.pie(
            grd_cnt, names="Proceso", values="N",
            title="Por Proceso GRD",
            color_discrete_sequence=PALETA, hole=0.35,
        )
        fig10.update_traces(textinfo="percent+label")
        c_left.plotly_chart(fig10)

        # Tipo Intervención
        interv_cnt = df["Tipo de Intervención"].value_counts().reset_index()
        interv_cnt.columns = ["Intervención", "N"]
        # Acortar etiquetas
        interv_cnt["Intervención_corta"] = interv_cnt["Intervención"].str[:30] + "..."
        fig11 = px.bar(
            interv_cnt, x="N", y="Intervención_corta",
            orientation="h",
            title="Tipo de Intervención",
            color="N", color_continuous_scale="Oranges",
            text="N",
        )
        fig11.update_traces(textposition="outside")
        fig11.update_layout(yaxis={"categoryorder": "total ascending"}, showlegend=False)
        c_right.plotly_chart(fig11)

        # Función/Sector
        func_cnt = df["Funcion"].value_counts().reset_index()
        func_cnt.columns = ["Función", "N"]
        fig12 = px.bar(
            func_cnt, x="Función", y="N",
            title="Solicitudes por Sector (Función)",
            color="N", color_continuous_scale="Purples",
            text="N",
        )
        fig12.update_traces(textposition="outside")
        fig12.update_layout(xaxis_tickangle=-25, height=380, showlegend=False)
        st.plotly_chart(fig12)

        # Tipología (top 10)
        if "Tipologia" in df.columns:
            tip_cnt = df["Tipologia"].dropna().value_counts().head(10).reset_index()
            tip_cnt.columns = ["Tipología", "N"]
            tip_cnt["Tipología_corta"] = tip_cnt["Tipología"].str.strip().str[:35]
            fig13 = px.bar(
                tip_cnt, x="N", y="Tipología_corta",
                orientation="h",
                title="Top 10 Tipologías de Intervención",
                color="N", color_continuous_scale="Teal",
                text="N",
            )
            fig13.update_traces(textposition="outside")
            fig13.update_layout(yaxis={"categoryorder": "total ascending"}, showlegend=False, height=420)
            st.plotly_chart(fig13)

        # Tipo de Peligro DEE
        peligros = df[df["Tipo de Peligro DEE"].astype(str).str.strip().ne("")
                      & df["Tipo de Peligro DEE"].astype(str).str.strip().ne(" ")]
        if not peligros.empty:
            pel_cnt = peligros["Tipo de Peligro DEE"].value_counts().reset_index()
            pel_cnt.columns = ["Peligro", "N"]
            fig14 = px.pie(
                pel_cnt, names="Peligro", values="N",
                title="Tipo de Peligro DEE",
                color_discrete_sequence=PALETA, hole=0.35,
            )
            fig14.update_traces(textinfo="percent+label")
            st.plotly_chart(fig14)

    # ═══════════════════════════════════════════════════════════════════════
    # VISTA 5 — EVALUADORES
    # ═══════════════════════════════════════════════════════════════════════
    elif vista == "👥 Evaluadores":
        st.markdown("### Carga de Trabajo por Evaluador")

        # Evaluador ST
        col_ev = buscar_col(df, ["Evaluador ST-EN VERIFICACIÓN"])
        if col_ev:
            ev_cnt = df[df[col_ev].astype(str).str.strip().ne("")][col_ev].value_counts().reset_index()
            ev_cnt.columns = ["Evaluador", "N"]
            ev_cnt = ev_cnt[ev_cnt["Evaluador"].astype(str).str.strip().ne("")]
            fig15 = px.bar(
                ev_cnt, x="N", y="Evaluador",
                orientation="h",
                title="Solicitudes asignadas por Evaluador ST",
                color="N", color_continuous_scale="Reds",
                text="N",
            )
            fig15.update_traces(textposition="outside")
            fig15.update_layout(yaxis={"categoryorder": "total ascending"}, showlegend=False, height=300)
            st.plotly_chart(fig15)

        # Evaluador calificador
        col_ev2 = buscar_col(df, ["Evaluador"])
        if col_ev2:
            ev2_cnt = (
                df[df[col_ev2].astype(str).str.strip().ne("") &
                   df[col_ev2].astype(str).str.strip().ne(" ")]
                [col_ev2].value_counts().head(15).reset_index()
            )
            ev2_cnt.columns = ["Evaluador", "N"]
            fig16 = px.bar(
                ev2_cnt, x="N", y="Evaluador",
                orientation="h",
                title="Top 15 Evaluadores Calificadores",
                color="N", color_continuous_scale="Blues",
                text="N",
            )
            fig16.update_traces(textposition="outside")
            fig16.update_layout(yaxis={"categoryorder": "total ascending"}, showlegend=False, height=500)
            st.plotly_chart(fig16)

        # Calificación (Puntaje)
        if "Calificacion" in df.columns and "Puntaje de Calificacion" in df.columns:
            st.markdown("#### Distribución de Puntajes de Calificación")
            cal_data = df[df["Calificacion"].notna() & df["Puntaje de Calificacion"].notna()]
            cal_cnt = df["Calificacion"].value_counts().reset_index()
            cal_cnt.columns = ["Calificación", "N"]
            ca, cb = st.columns(2)
            fig17 = px.pie(
                cal_cnt, names="Calificación", values="N",
                title="Distribución de Calificaciones",
                color_discrete_map={"Alto": "#2ecc71", "Medio": "#f39c12", "Bajo": "#e74c3c"},
                hole=0.35,
            )
            fig17.update_traces(textinfo="percent+label")
            ca.plotly_chart(fig17)

            fig18 = px.histogram(
                cal_data, x="Puntaje de Calificacion", color="Calificacion",
                title="Distribución de Puntajes",
                nbins=20,
                color_discrete_map={"Alto": "#2ecc71", "Medio": "#f39c12", "Bajo": "#e74c3c"},
                labels={"Puntaje de Calificacion": "Puntaje"},
            )
            fig18.update_layout(height=380)
            cb.plotly_chart(fig18)


