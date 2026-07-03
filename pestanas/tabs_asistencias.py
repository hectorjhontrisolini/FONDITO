"""
FONDES - INDECI | Pestaña de Asistencias Técnicas
Tab 6: Registro y seguimiento de asistencias presenciales y virtuales.
"""

from datetime import datetime
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from config import BASE_DIR
from utils import buscar_col, _norm_ubigeo


def render_tab6(ctx):
    """Tab 6: Asistencias Técnicas."""
    sol_df = ctx["sol_df"]
    asi_pres_df = ctx["asi_pres_df"]
    asi_virt_df = ctx["asi_virt_df"]
    _perfil = ctx["perfil"]
    _ruta_asi = ctx.get("_ruta_asi")

    if "dialogo_ficha" in st.session_state:
        del st.session_state["dialogo_ficha"]

    st.markdown("## 🤝 Asistencias Técnicas — Presenciales y Virtuales")

    if asi_pres_df.empty and asi_virt_df.empty:
        st.warning(
            f"No se encontró el archivo de asistencias. "
            f"Colóquelo en la misma carpeta que `app.py`: `{BASE_DIR}`\n\n"
            f"Nombre esperado: **ASISTENCIAS PRESENCIAL Y VIRTUAL.xlsx**"
        )
    else:
        # ── Métricas globales ─────────────────────────────────────────────
        n_pres_total = len(asi_pres_df)
        n_virt_total = len(asi_virt_df)
        n_total      = n_pres_total + n_virt_total

        mA, mB, mC = st.columns(3)
        mA.metric("📊 Total asistencias", f"{n_total:,}")
        mB.metric("👥 Presenciales", f"{n_pres_total:,}")
        mC.metric("💻 Virtuales", f"{n_virt_total:,}")

        st.divider()

        # ── Sub-pestañas internas ─────────────────────────────────────────
        sub1, sub2, sub3, sub4, sub5, sub6 = st.tabs([
            "🔎 Buscar / Filtrar",
            "📊 Estadísticas",
            "👷 Por Ingeniero INDECI",
            "🔗 Cruces con Solicitudes",
            "📋 Datos completos",
            "➕ Registrar Asistencia",
        ])

        # ═══════════ SUB 1: BUSCAR/FILTRAR ═══════════
        with sub1:
            st.markdown("### Buscador unificado")

            f1, f2, f3 = st.columns([2, 1, 1])
            with f1:
                q_nombre = st.text_input(
                    "Nombre o municipalidad (texto parcial)",
                    placeholder="Ej: FIDEL CLAROS, MUNICIPALIDAD DE LACHAQUI...",
                    key="asi_q_nombre",
                )
            with f2:
                tipo_filtro = st.selectbox(
                    "Tipo",
                    ["Todas", "Presencial", "Virtual"],
                    key="asi_tipo_filtro",
                )
            with f3:
                solo_alcaldes = st.checkbox(
                    "Solo Alcaldes",
                    value=False,
                    help="Filtrar registros donde el cargo contiene 'ALCALDE'",
                    key="asi_solo_alc",
                )

            f4, f5 = st.columns(2)
            with f4:
                fecha_desde = st.date_input(
                    "Desde",
                    value=None,
                    key="asi_fecha_desde",
                    format="DD/MM/YYYY",
                )
            with f5:
                fecha_hasta = st.date_input(
                    "Hasta",
                    value=None,
                    key="asi_fecha_hasta",
                    format="DD/MM/YYYY",
                )

            # Normalizar y consolidar ambas hojas en un dataframe unificado
            def _unificar(asi_pres, asi_virt):
                regs = []
                for _, r in asi_pres.iterrows():
                    regs.append({
                        "Fecha":         pd.to_datetime(r.get("FECHA"), errors="coerce"),
                        "Tipo":          "Presencial",
                        "Persona":       str(r.get("NOMBRE Y APELLIDOS", "—")).strip(),
                        "Cargo":         str(r.get("CARGO", "—")).strip(),
                        "Municipalidad": "",  # presencial no tiene entidad directa
                        "Distrito":      str(r.get("DISTRITO", "—")).strip(),
                        "Provincia":     str(r.get("PROVINCIA", "—")).strip(),
                        "Departamento":  str(r.get("DEPARTAMENTO", "—")).strip(),
                        "Motivo/Comentario": str(r.get("MOTIVO DE LA VISITA", "—")).strip(),
                        "Atendió INDECI": str(r.get("ING. ACARGO", "—")).strip(),
                        "Contacto":      str(r.get("N° CELULAR", "—")).strip(),
                        "Correo":        "",
                        "UBIGEO_KEY":    r.get("UBIGEO_KEY", ""),
                    })
                for _, r in asi_virt.iterrows():
                    regs.append({
                        "Fecha":         pd.to_datetime(r.get("FECHA"), errors="coerce"),
                        "Tipo":          "Virtual",
                        "Persona":       str(r.get("NOMBRE2", "—")).strip(),
                        "Cargo":         str(r.get("CARGO QUE OCUPA", "—")).strip(),
                        "Municipalidad": str(r.get("ENTIDAD O PLIEGO AL QUE PERTENECE", "—")).strip(),
                        "Distrito":      str(r.get("DISTRITO", "—")).strip(),
                        "Provincia":     str(r.get("PROVINCIA", "—")).strip(),
                        "Departamento":  str(r.get("DEPARTAMENTO", "—")).strip(),
                        "Motivo/Comentario": str(r.get("COMENTARIOS", "—")).strip(),
                        "Atendió INDECI": "—",
                        "Contacto":      str(r.get("NUMERO DE TELEFONO", "—")).strip(),
                        "Correo":        str(r.get("CORREO ELECTRONICO", "—")).strip(),
                        "UBIGEO_KEY":    r.get("UBIGEO_KEY", ""),
                    })
                return pd.DataFrame(regs)

            df_unif = _unificar(asi_pres_df, asi_virt_df)

            # Aplicar filtros
            df_f = df_unif.copy()
            if tipo_filtro != "Todas":
                df_f = df_f[df_f["Tipo"] == tipo_filtro]
            if solo_alcaldes:
                df_f = df_f[df_f["Cargo"].str.upper().str.contains("ALCALDE", na=False)]
            if q_nombre:
                q = q_nombre.strip().upper()
                df_f = df_f[
                    df_f["Persona"].str.upper().str.contains(q, na=False) |
                    df_f["Municipalidad"].str.upper().str.contains(q, na=False) |
                    df_f["Distrito"].str.upper().str.contains(q, na=False)
                ]
            if fecha_desde:
                df_f = df_f[df_f["Fecha"] >= pd.Timestamp(fecha_desde)]
            if fecha_hasta:
                df_f = df_f[df_f["Fecha"] <= pd.Timestamp(fecha_hasta) + pd.Timedelta(days=1)]

            df_f = df_f.sort_values("Fecha", ascending=False, na_position="last").reset_index(drop=True)

            st.success(f"📊 {len(df_f):,} registro(s) encontrado(s)")

            # Mostrar tabla con fecha formateada
            df_mostrar = df_f.drop(columns=["UBIGEO_KEY"], errors="ignore").copy()
            df_mostrar["Fecha"] = df_mostrar["Fecha"].dt.strftime("%d/%m/%Y")
            # Limpiar Municipalidad para presenciales (vacío)
            df_mostrar["Municipalidad"] = df_mostrar.apply(
                lambda r: r["Municipalidad"] if r["Municipalidad"] else f"(Distrito: {r['Distrito']})",
                axis=1,
            )
            st.dataframe(df_mostrar, width='stretch', hide_index=True, height=500)

            # Exportar
            if not df_f.empty:
                csv_bytes = df_mostrar.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    "⬇️ Descargar resultados (CSV)",
                    data=csv_bytes,
                    file_name=f"asistencias_filtradas_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                    mime="text/csv",
                )

        # ═══════════ SUB 2: ESTADÍSTICAS ═══════════
        with sub2:
            st.markdown("### Estadísticas generales")

            # Consolidar fechas
            _pres_f = pd.to_datetime(asi_pres_df.get("FECHA", pd.Series(dtype=object)), errors="coerce") if not asi_pres_df.empty else pd.Series(dtype="datetime64[ns]")
            _virt_f = pd.to_datetime(asi_virt_df.get("FECHA", pd.Series(dtype=object)), errors="coerce") if not asi_virt_df.empty else pd.Series(dtype="datetime64[ns]")

            # Por mes
            _df_mes = pd.DataFrame({
                "Fecha": pd.concat([_pres_f, _virt_f], ignore_index=True),
                "Tipo":  ["Presencial"] * len(_pres_f) + ["Virtual"] * len(_virt_f),
            })
            _df_mes = _df_mes.dropna(subset=["Fecha"])
            _df_mes["Mes"] = _df_mes["Fecha"].dt.to_period("M").astype(str)
            if not _df_mes.empty:
                mes_cnt = _df_mes.groupby(["Mes", "Tipo"]).size().reset_index(name="Cantidad")
                try:
                    fig_mes = px.bar(
                        mes_cnt, x="Mes", y="Cantidad", color="Tipo",
                        title="Asistencias por mes",
                        color_discrete_map={"Presencial": "#1f77b4", "Virtual": "#ff7f0e"},
                        barmode="stack",
                    )
                    fig_mes.update_layout(height=380)
                    st.plotly_chart(fig_mes)
                except Exception:
                    st.bar_chart(mes_cnt.pivot(index="Mes", columns="Tipo", values="Cantidad"))

            # Por departamento
            _deps = []
            if not asi_pres_df.empty and "DEPARTAMENTO" in asi_pres_df.columns:
                _deps.extend(asi_pres_df["DEPARTAMENTO"].dropna().astype(str).str.strip().tolist())
            if not asi_virt_df.empty and "DEPARTAMENTO" in asi_virt_df.columns:
                _deps.extend(asi_virt_df["DEPARTAMENTO"].dropna().astype(str).str.strip().tolist())
            if _deps:
                dep_cnt = pd.Series(_deps).value_counts().head(15).reset_index()
                dep_cnt.columns = ["Departamento", "N"]
                try:
                    fig_dep = px.bar(
                        dep_cnt, x="N", y="Departamento", orientation="h",
                        title="Top 15 Departamentos atendidos",
                        color="N", color_continuous_scale="Blues", text="N",
                    )
                    fig_dep.update_traces(textposition="outside")
                    fig_dep.update_layout(yaxis={"categoryorder": "total ascending"}, height=450, showlegend=False)
                    st.plotly_chart(fig_dep)
                except Exception:
                    st.bar_chart(dep_cnt.set_index("Departamento"))

            # Por cargo
            _cargos = []
            if not asi_pres_df.empty and "CARGO" in asi_pres_df.columns:
                _cargos.extend(asi_pres_df["CARGO"].dropna().astype(str).str.strip().str.upper().tolist())
            if not asi_virt_df.empty and "CARGO QUE OCUPA" in asi_virt_df.columns:
                _cargos.extend(asi_virt_df["CARGO QUE OCUPA"].dropna().astype(str).str.strip().str.upper().tolist())
            if _cargos:
                car_cnt = pd.Series(_cargos).value_counts().head(10).reset_index()
                car_cnt.columns = ["Cargo", "N"]
                car_cnt["Cargo_corto"] = car_cnt["Cargo"].str[:40]
                try:
                    fig_car = px.bar(
                        car_cnt, x="N", y="Cargo_corto", orientation="h",
                        title="Top 10 Cargos atendidos",
                        color="N", color_continuous_scale="Greens", text="N",
                    )
                    fig_car.update_traces(textposition="outside")
                    fig_car.update_layout(yaxis={"categoryorder": "total ascending"}, height=400, showlegend=False)
                    st.plotly_chart(fig_car)
                except Exception:
                    st.bar_chart(car_cnt.set_index("Cargo"))

        # ═══════════ SUB 3: POR INGENIERO INDECI ═══════════
        with sub3:
            st.markdown("### Carga de trabajo — Ingenieros INDECI (asistencias presenciales)")

            if asi_pres_df.empty or "ING. ACARGO" not in asi_pres_df.columns:
                st.info("No hay datos de ingenieros a cargo.")
            else:
                ing_cnt = (
                    asi_pres_df["ING. ACARGO"]
                    .dropna().astype(str).str.strip()
                )
                ing_cnt = ing_cnt[ing_cnt.ne("") & ing_cnt.str.upper().ne("NAN")]
                ing_cnt = ing_cnt.value_counts().reset_index()
                ing_cnt.columns = ["Ingeniero", "N° atenciones"]

                try:
                    fig_ing = px.bar(
                        ing_cnt, x="N° atenciones", y="Ingeniero", orientation="h",
                        title=f"Atenciones presenciales por ingeniero ({len(ing_cnt)} ingenieros)",
                        color="N° atenciones", color_continuous_scale="Purples",
                        text="N° atenciones",
                    )
                    fig_ing.update_traces(textposition="outside")
                    fig_ing.update_layout(yaxis={"categoryorder": "total ascending"}, height=max(400, 25 * len(ing_cnt)), showlegend=False)
                    st.plotly_chart(fig_ing)
                except Exception:
                    st.bar_chart(ing_cnt.set_index("Ingeniero"))

                st.dataframe(ing_cnt, width='stretch', hide_index=True)

        # ═══════════ SUB 4: CRUCES CON SOLICITUDES ═══════════
        with sub4:
            st.markdown("### 🔗 Cruces — Asistencias vs Solicitudes")

            # Obtener UBIGEO_KEYs de cada conjunto
            ub_sol  = set(sol_df["UBIGEO_KEY"].dropna().astype(str)) - {""}
            ub_pres = set(asi_pres_df["UBIGEO_KEY"].dropna().astype(str)) if not asi_pres_df.empty else set()
            ub_virt = set(asi_virt_df["UBIGEO_KEY"].dropna().astype(str)) if not asi_virt_df.empty else set()
            ub_asi  = (ub_pres | ub_virt) - {""}

            # 1) Asistencias sin solicitud (oportunidad: ya recibieron capacitación pero aún no postulan)
            ub_solo_asi = ub_asi - ub_sol
            # 2) Solicitudes sin asistencia (oportunidad de capacitación)
            ub_solo_sol = ub_sol - ub_asi
            # 3) Intersección
            ub_ambos    = ub_sol & ub_asi

            cc1, cc2, cc3 = st.columns(3)
            cc1.metric("✅ Con asistencia y solicitud", len(ub_ambos))
            cc2.metric("⚠️ Solicitud sin asistencia previa", len(ub_solo_sol))
            cc3.metric("💡 Asistencia sin solicitud", len(ub_solo_asi))

            st.divider()

            # Mostrar listas
            cruce = st.radio(
                "Ver detalle de:",
                ["⚠️ Municipalidades con solicitud pero SIN asistencia previa",
                 "💡 Municipalidades con asistencia pero SIN solicitud"],
                horizontal=False,
                key="asi_cruce_radio",
            )

            col_ubi_ent = buscar_col(ubi_df, ["PLIEGO"])
            col_ubi_dep = buscar_col(ubi_df, ["DEPARTAMENTO", "DEPARTAMENETO"])
            col_ubi_prov= buscar_col(ubi_df, ["PROVINCIA"])
            col_ubi_dist= buscar_col(ubi_df, ["DISTRITO"])

            def _info_ubigeo(uk):
                """Devuelve dict con datos del ubigeo."""
                fila = ubi_df[ubi_df["UBIGEO_KEY"] == uk]
                if fila.empty:
                    return {"Municipalidad": "(sin datos)", "Departamento": "—", "Provincia": "—", "Distrito": "—"}
                f = fila.iloc[0]
                return {
                    "Municipalidad": f.get(col_ubi_ent, "—") if col_ubi_ent else "—",
                    "Departamento":  f.get(col_ubi_dep, "—") if col_ubi_dep else "—",
                    "Provincia":     f.get(col_ubi_prov, "—") if col_ubi_prov else "—",
                    "Distrito":      f.get(col_ubi_dist, "—") if col_ubi_dist else "—",
                }

            if "SIN asistencia previa" in cruce:
                if not ub_solo_sol:
                    st.success("🎉 Todas las municipalidades con solicitud han recibido asistencia previa.")
                else:
                    st.warning(f"⚠️ {len(ub_solo_sol)} municipalidad(es) postularon pero NO han recibido asistencia técnica. Oportunidad de capacitación.")
                    regs_cruce = [_info_ubigeo(uk) for uk in sorted(ub_solo_sol)]
                    df_cr = pd.DataFrame(regs_cruce)
                    # Filas sin datos al final
                    df_cr = df_cr.sort_values(
                        "Municipalidad",
                        key=lambda s: s.str.strip().replace("", "ZZZZZ").replace("(sin datos)", "ZZZZZ"),
                        na_position="last",
                    ).reset_index(drop=True)
                    st.dataframe(df_cr, width='stretch', hide_index=True, height=400)
                    st.download_button(
                        "⬇️ Descargar lista (CSV)",
                        data=df_cr.to_csv(index=False).encode("utf-8-sig"),
                        file_name=f"sin_asistencia_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv",
                    )
            else:
                if not ub_solo_asi:
                    st.info("Todas las municipalidades atendidas tienen al menos una solicitud registrada.")
                else:
                    st.info(f"💡 {len(ub_solo_asi)} municipalidad(es) han recibido asistencia pero NO han postulado aún. Posible seguimiento.")
                    regs_cruce = [_info_ubigeo(uk) for uk in sorted(ub_solo_asi)]
                    df_cr = pd.DataFrame(regs_cruce)
                    # Filas sin datos al final
                    df_cr = df_cr.sort_values(
                        "Municipalidad",
                        key=lambda s: s.str.strip().replace("", "ZZZZZ").replace("(sin datos)", "ZZZZZ"),
                        na_position="last",
                    ).reset_index(drop=True)
                    st.dataframe(df_cr, width='stretch', hide_index=True, height=400)
                    st.download_button(
                        "⬇️ Descargar lista (CSV)",
                        data=df_cr.to_csv(index=False).encode("utf-8-sig"),
                        file_name=f"asistidas_sin_solicitud_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv",
                    )

        # ═══════════ SUB 5: DATOS COMPLETOS ═══════════
        with sub5:
            st.markdown("### Datos en bruto")
            vista_raw = st.radio("Ver:", ["Presenciales", "Virtuales"], horizontal=True, key="asi_raw")
            if vista_raw == "Presenciales":
                st.dataframe(
                    asi_pres_df.drop(columns=["UBIGEO_KEY"], errors="ignore"),
                    width='stretch', hide_index=True, height=500,
                )
            else:
                st.dataframe(
                    asi_virt_df.drop(columns=["UBIGEO_KEY"], errors="ignore"),
                    width='stretch', hide_index=True, height=500,
                )

        # ═══════════ SUB 6: REGISTRAR ASISTENCIA ═══════════
        with sub6:
            st.markdown("### ➕ Registrar Nueva Asistencia")

            # Listas controladas
            INGENIEROS = ["BRAULIO", "CECILIA", "CRL FLORES", "CRL PUMA",
                          "GIANPIER", "HAROL", "JOANA", "NORVER", "PAMELA"]

            CARGOS_PRES = ["ALCALDE", "ALCALDESA", "TENIENTE ALCALDE",
                           "PRIMER REGIDOR", "REGIDOR", "GERENTE MUNICIPAL",
                           "SUB GERENTE", "GERENTE DE INFRAESTRUCTURA",
                           "SUB GERENTE GRD", "JEFE DE GRD", "DEFENSA CIVIL",
                           "SECRETARIO TECNICO DE DEFENSA CIVIL", "ASESOR",
                           "ASESOR LEGAL", "COORDINADOR", "ESPECIALISTA",
                           "TECNICO", "ASISTENTE TECNICO", "CONSULTOR",
                           "UNIDAD FORMULADORA", "OTROS"]

            CARGOS_VIRT = ["ALCALDE", "ALCALDE PROVINCIAL", "GERENTE MUNICIPAL",
                           "SUBGERENTE DE GRD", "JEFE DE GRD",
                           "JEFE DE LA UNIDAD DE GESTIÓN DE RIESGO DE DESASTRES",
                           "SECRETARIO TECNICO DE DEFENSA CIVIL",
                           "RESPONSABLE DE GRD", "ESPECIALISTA EN GRD",
                           "ASISTENTE DE GRD", "COORDINADOR GRD",
                           "COORDINADOR LOCAL PREVAED", "UNIDAD FORMULADORA",
                           "JEFE DE LA UNIDAD FORMULADORA", "ASESOR",
                           "CONSULTOR", "ESPECIALISTA", "TECNICO", "ESTUDIANTE",
                           "OTROS"]

            MOTIVOS = ["ASISTENCIA TÉCNICA MÓDULO FONDES",
                       "ORIENTACIÓN MÓDULO FONDES Y FORMATOS DE POSTULACIÓN",
                       "VERIFICACIÓN DE OBSERVACIONES",
                       "SEGUIMIENTO PROCEDIMIENTO REGULAR",
                       "SEGUIMIENTO PROCEDIMIENTO SIMPLIFICADO",
                       "SEGUIMIENTO DE PROYECTO PRESENTADO AF 2024",
                       "CONTINUIDAD",
                       "REUNIÓN DE COORDINACIÓN",
                       "APOYO EMERGENCIA",
                       "ASISTENCIA TÉCNICA DS N° 345-2025-EF",
                       "IIOOAA",
                       "OTROS"]

            # Cargar ubigeo para municipalidades (la hoja UBIGEO puede no existir en el archivo actual)
            try:
                _ubi_reg = pd.read_excel(
                    _ruta_asi, sheet_name="UBIGEO"
                ) if _ruta_asi else pd.DataFrame()
            except Exception:
                _ubi_reg = pd.DataFrame()
            if not _ubi_reg.empty:
                _ubi_reg.columns = [str(c).strip() for c in _ubi_reg.columns]
                _col_pliego = "PLIEGO" if "PLIEGO" in _ubi_reg.columns else _ubi_reg.columns[0]
                _col_ubigeo = "UBIGEO" if "UBIGEO" in _ubi_reg.columns else None
                _col_dist_u = "DISTRITO" if "DISTRITO" in _ubi_reg.columns else None
                _col_prov_u = "PROVINCIA" if "PROVINCIA" in _ubi_reg.columns else None
                _col_dep_u  = "DEPARTAMENETO" if "DEPARTAMENETO" in _ubi_reg.columns else (
                              "DEPARTAMENTO" if "DEPARTAMENTO" in _ubi_reg.columns else None)
                _col_tipo_u = "M" if "M" in _ubi_reg.columns else None
                _lista_muni = sorted(_ubi_reg[_col_pliego].dropna().astype(str).str.strip().unique().tolist())
            else:
                _lista_muni = []
                _col_pliego = _col_ubigeo = _col_dist_u = _col_prov_u = _col_dep_u = _col_tipo_u = None

            # Selector de modalidad
            st.markdown("---")
            modalidad = st.radio(
                "**Modalidad de la asistencia:**",
                ["👥 Presencial", "💻 Virtual"],
                horizontal=True,
                key="reg_modalidad",
            )
            st.markdown("---")

            es_presencial = modalidad == "👥 Presencial"

            # ── CAMPOS COMUNES ───────────────────────────────────────────
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                reg_fecha = st.date_input(
                    "📅 Fecha *",
                    value=datetime.now().date(),
                    format="DD/MM/YYYY",
                    key="reg_fecha",
                )
            with col_f2:
                reg_nombre = st.text_input(
                    "👤 Nombre y Apellidos *",
                    placeholder="Ej: CARLOS RAFAEL TORRES PORTILLA",
                    key="reg_nombre",
                ).strip().upper()

            # ── AUTOCOMPLETAR DESDE REGISTROS PREVIOS ───────────────────
            _persona_previa = st.session_state.get("reg_persona_previa", {})

            buscar_persona = st.button(
                "🔍 Buscar registros previos de esta persona",
                key="reg_buscar_persona",
                help="Busca si esta persona ya fue atendida antes y pre-llena sus datos",
            )

            if buscar_persona and reg_nombre and len(reg_nombre) >= 3:
                _busq = reg_nombre.upper()
                _col_nom_p = "NOMBRE Y APELLIDOS"
                _col_cel_p = "CELULAR"
                _col_car_p = "CARGO"
                _matches_p = pd.DataFrame()
                if not asi_pres_df.empty and _col_nom_p in asi_pres_df.columns:
                    _matches_p = asi_pres_df[
                        asi_pres_df[_col_nom_p].astype(str).str.upper().str.contains(_busq, na=False)
                    ].sort_values("FECHA", ascending=False)

                _col_nom_v = "NOMBRE2"
                _col_tel_v = "TELEFONO"
                _col_cor_v = "CORREO ELECTRONICO"
                _col_car_v = "CARGO QUE OCUPA"
                _matches_v = pd.DataFrame()
                if not asi_virt_df.empty and _col_nom_v in asi_virt_df.columns:
                    _matches_v = asi_virt_df[
                        asi_virt_df[_col_nom_v].astype(str).str.upper().str.contains(_busq, na=False)
                    ].sort_values("FECHA", ascending=False)

                _total_matches = len(_matches_p) + len(_matches_v)
                _nueva_previa = {}

                if _total_matches > 0:
                    if not _matches_p.empty:
                        _r = _matches_p.iloc[0]
                        _nueva_previa = {
                            "cargo":    str(_r.get(_col_car_p, "")).strip().upper(),
                            "celular":  str(_r.get(_col_cel_p, "")).strip(),
                            "telefono": "",
                            "correo":   "",
                            "total":    _total_matches,
                            "n_pres":   len(_matches_p),
                            "n_virt":   len(_matches_v),
                            "fecha_p":  pd.to_datetime(_matches_p["FECHA"].iloc[0], errors="coerce").strftime("%d/%m/%Y") if not _matches_p.empty else "—",
                            "fecha_v":  pd.to_datetime(_matches_v["FECHA"].iloc[0], errors="coerce").strftime("%d/%m/%Y") if not _matches_v.empty else "—",
                        }
                    if not _matches_v.empty:
                        _rv = _matches_v.iloc[0]
                        _nueva_previa.setdefault("cargo",   str(_rv.get(_col_car_v, "")).strip().upper())
                        _nueva_previa.setdefault("celular", "")
                        _nueva_previa["telefono"] = str(_rv.get(_col_tel_v, "")).strip()
                        _nueva_previa["correo"]   = str(_rv.get(_col_cor_v, "")).strip()
                        _nueva_previa.setdefault("total",   _total_matches)
                        _nueva_previa.setdefault("n_pres",  len(_matches_p))
                        _nueva_previa.setdefault("n_virt",  len(_matches_v))
                        _nueva_previa.setdefault("fecha_p", "—")
                        _nueva_previa.setdefault("fecha_v", pd.to_datetime(_matches_v["FECHA"].iloc[0], errors="coerce").strftime("%d/%m/%Y"))

                    # Escribir en session_state los valores de contacto
                    st.session_state["reg_persona_previa"] = _nueva_previa
                    st.session_state["reg_celular"]  = _nueva_previa.get("celular", "")
                    st.session_state["reg_telefono"] = _nueva_previa.get("telefono", "") or _nueva_previa.get("celular", "")
                    st.session_state["reg_correo"]   = _nueva_previa.get("correo", "")
                    _persona_previa = _nueva_previa
                    st.rerun()
                else:
                    st.session_state["reg_persona_previa"] = {}
                    _persona_previa = {}
                    st.warning(f"No se encontraron registros previos para «{_busq}».")

            # Banner de persona encontrada
            if _persona_previa.get("total", 0) > 0:
                st.success(
                    f"🔍 **{_persona_previa['total']} registro(s) previo(s)** — "
                    f"{_persona_previa.get('n_pres',0)} presencial(es) (última: {_persona_previa.get('fecha_p','—')}) · "
                    f"{_persona_previa.get('n_virt',0)} virtual(es) (última: {_persona_previa.get('fecha_v','—')}). "
                    f"Datos de contacto pre-llenados ↓"
                )

            col_f3, col_f4 = st.columns(2)
            with col_f3:
                _cargos_lista = CARGOS_PRES if es_presencial else CARGOS_VIRT
                # Pre-seleccionar cargo si existe en la lista
                _cargo_previo = _persona_previa.get("cargo", "")
                _cargo_idx = 0
                if _cargo_previo:
                    _cargo_previo_norm = _cargo_previo.upper().strip()
                    if _cargo_previo_norm in _cargos_lista:
                        _cargo_idx = _cargos_lista.index(_cargo_previo_norm)
                    else:
                        _cargo_idx = _cargos_lista.index("OTROS") if "OTROS" in _cargos_lista else 0
                reg_cargo_sel = st.selectbox(
                    "🏷️ Cargo *",
                    options=_cargos_lista,
                    index=_cargo_idx,
                    key="reg_cargo_sel",
                )
                reg_cargo_otro = ""
                if reg_cargo_sel == "OTROS":
                    reg_cargo_otro = st.text_input(
                        "Especifique cargo",
                        key="reg_cargo_otro",
                    ).strip().upper()
                reg_cargo = reg_cargo_otro if reg_cargo_sel == "OTROS" and reg_cargo_otro else reg_cargo_sel

            with col_f4:
                if _lista_muni:
                    reg_muni_sel = st.selectbox(
                        "🏛️ Municipalidad *",
                        options=["— Seleccione —"] + _lista_muni,
                        key="reg_muni_sel",
                    )
                else:
                    reg_muni_sel = st.text_input(
                        "🏛️ Municipalidad *",
                        key="reg_muni_txt",
                    ).strip().upper()

            # Auto-completar datos geográficos desde UBIGEO
            reg_ubigeo = ""
            reg_distrito = ""
            reg_provincia = ""
            reg_departamento = ""
            reg_tipo_muni = ""

            if _lista_muni and reg_muni_sel != "— Seleccione —" and not _ubi_reg.empty:
                _fila_ubi = _ubi_reg[_ubi_reg[_col_pliego].astype(str).str.strip() == reg_muni_sel]
                if not _fila_ubi.empty:
                    f = _fila_ubi.iloc[0]
                    reg_ubigeo      = str(f.get(_col_ubigeo, "")).strip() if _col_ubigeo else ""
                    reg_distrito    = str(f.get(_col_dist_u, "")).strip() if _col_dist_u else ""
                    reg_provincia   = str(f.get(_col_prov_u, "")).strip() if _col_prov_u else ""
                    reg_departamento= str(f.get(_col_dep_u, "")).strip() if _col_dep_u else ""
                    reg_tipo_muni   = str(f.get(_col_tipo_u, "")).strip() if _col_tipo_u else ""

            # Mostrar datos auto-completados
            if reg_ubigeo:
                st.info(
                    f"📍 **{reg_distrito}** — {reg_provincia}, {reg_departamento} "
                    f"| UBIGEO: `{reg_ubigeo}` | Tipo: `{reg_tipo_muni}`",
                )

            # ── CAMPOS ESPECÍFICOS PRESENCIAL ────────────────────────────
            if es_presencial:
                col_p1, col_p2 = st.columns(2)
                with col_p1:
                    reg_motivo_sel = st.selectbox(
                        "📝 Motivo de la visita *",
                        options=MOTIVOS,
                        key="reg_motivo_sel",
                    )
                    reg_motivo_otro = ""
                    if reg_motivo_sel == "OTROS":
                        reg_motivo_otro = st.text_input(
                            "Especifique motivo",
                            key="reg_motivo_otro",
                        ).strip().upper()
                    reg_motivo = reg_motivo_otro if reg_motivo_sel == "OTROS" and reg_motivo_otro else reg_motivo_sel

                with col_p2:
                    reg_ing = st.selectbox(
                        "👷 Ingeniero a cargo (INDECI) *",
                        options=INGENIEROS,
                        key="reg_ing",
                    )

                reg_celular = st.text_input(
                    "📱 Celular",
                    placeholder="Ej: 987654321",
                    key="reg_celular",
                ).strip()

            # ── CAMPOS ESPECÍFICOS VIRTUAL ───────────────────────────────
            else:
                col_v1, col_v2 = st.columns(2)
                with col_v1:
                    reg_correo = st.text_input(
                        "📧 Correo electrónico",
                        placeholder="Ej: nombre@municipalidad.gob.pe",
                        key="reg_correo",
                    ).strip()
                with col_v2:
                    reg_telefono = st.text_input(
                        "📱 Teléfono",
                        placeholder="Ej: 987654321",
                        key="reg_telefono",
                    ).strip()

                reg_direccion  = st.text_input(
                    "📍 Dirección",
                    placeholder="Ej: JR BOLOGNESI 123",
                    key="reg_direccion",
                ).strip().upper()

                reg_entidad = reg_muni_sel if (_lista_muni and reg_muni_sel != "— Seleccione —") else ""
                if not reg_entidad:
                    reg_entidad = st.text_input(
                        "🏛️ Entidad o pliego",
                        key="reg_entidad_txt",
                    ).strip().upper()

                reg_comentarios = st.text_area(
                    "💬 Comentarios",
                    placeholder="Ej: Requiere asistencia técnica para el módulo FONDES...",
                    key="reg_comentarios",
                    height=100,
                ).strip()

            st.markdown("---")

            # ── BOTÓN GUARDAR ────────────────────────────────────────────
            col_btn1, col_btn2, _ = st.columns([1, 1, 3])
            with col_btn1:
                guardar = st.button(
                    "💾 Guardar registro",
                    type="primary",
                    width='stretch',
                    key="reg_guardar",
                )
            with col_btn2:
                limpiar = st.button(
                    "🔄 Limpiar",
                    width='stretch',
                    key="reg_limpiar",
                )

            if limpiar:
                for k in list(st.session_state.keys()):
                    if k.startswith("reg_"):
                        del st.session_state[k]
                st.rerun()

            if guardar:
                # Validaciones
                errores = []
                if not reg_nombre:
                    errores.append("Nombre y Apellidos es obligatorio.")
                if _lista_muni and reg_muni_sel == "— Seleccione —":
                    errores.append("Debe seleccionar una Municipalidad.")
                if not reg_ubigeo and not (_lista_muni and reg_muni_sel != "— Seleccione —"):
                    errores.append("No se pudo obtener el UBIGEO de la municipalidad.")

                if errores:
                    for e in errores:
                        st.error(f"❌ {e}")
                else:
                    try:
                        from openpyxl import load_workbook
                        wb = load_workbook(_ruta_asi)

                        if es_presencial:
                            ws = wb["PRESENCIALES"]
                            # Calcular siguiente N°
                            ultimo_n = ws.max_row - 1  # -1 por encabezado
                            nueva_fila = [
                                ultimo_n + 1,           # N°
                                reg_fecha.strftime("%d/%m/%Y"),  # FECHA
                                reg_nombre,             # NOMBRE Y APELLIDOS
                                reg_cargo,              # CARGO
                                reg_ubigeo,             # UBIGEO
                                reg_tipo_muni,          # TIPO
                                reg_distrito,           # DISTRITO
                                reg_provincia,          # PROVINCIA
                                reg_departamento,       # DEPARTAMENTO
                                reg_motivo,             # MOTIVO DE LA VISITA
                                reg_celular,            # CELULAR
                                reg_ing,                # ING. ACARGO
                            ]
                        else:
                            ws = wb["VIRTUALES"]
                            ultimo_n = ws.max_row - 1
                            nueva_fila = [
                                ultimo_n + 1,           # N/O
                                reg_fecha.strftime("%d/%m/%Y"),  # FECHA
                                reg_nombre,             # NOMBRE2
                                reg_cargo,              # CARGO QUE OCUPA
                                reg_telefono,           # TELEFONO
                                reg_correo,             # CORREO ELECTRONICO
                                reg_direccion,          # DIRECCION
                                reg_ubigeo,             # UBIGEO
                                reg_tipo_muni,          # TIPO
                                reg_entidad,            # ENTIDAD O PLIEGO AL QUE PERTENECE
                                reg_distrito,           # DISTRITO
                                reg_provincia,          # PROVINCIA
                                reg_departamento,       # DEPARTAMENTO
                                reg_comentarios,        # COMENTARIOS
                            ]

                        ws.append(nueva_fila)
                        wb.save(_ruta_asi)

                        # Limpiar caché para que los datos se recarguen
                        st.cache_data.clear()

                        tipo_txt = "Presencial" if es_presencial else "Virtual"
                        st.success(
                            f"✅ Asistencia **{tipo_txt}** registrada correctamente para "
                            f"**{reg_nombre}** — {reg_muni_sel} ({reg_fecha.strftime('%d/%m/%Y')})"
                        )
                        st.balloons()

                    except PermissionError:
                        st.error(
                            "❌ No se pudo guardar: el archivo Excel está abierto en otro programa. "
                            "Cierra `ASISTENCIAS PRESENCIAL Y VIRTUAL.xlsx` e intenta de nuevo."
                        )
                    except Exception as ex:
                        st.error(f"❌ Error al guardar: {ex}")

