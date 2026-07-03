"""
FONDES - INDECI | Pestaña de Impresiones
Reportes exportables: General + DIREH (+ futuros).
"""

import json
from datetime import datetime
import pandas as pd
import streamlit as st
import streamlit.components.v1 as _components
from config import _IMP_COL_H
from reportes import (
    construir_reporte_impresion, _impresion_a_excel, _impresion_a_pdf, _impresion_html,
    construir_reporte_direh, _direh_a_excel, _direh_a_pdf, _direh_html,
)


def render_tab_impresiones(ctx):
    """Pestaña de Impresiones — Reportes exportables."""
    sol_df = ctx["sol_df"]
    _perfil = ctx["perfil"]

    import streamlit.components.v1 as _components
    st.markdown("## 🖨️ Impresiones")
    st.caption(f"Perfil: {_perfil} · Selecciona la impresión que deseas generar.")

    _sub_imp1, _sub_imp2 = st.tabs([
        "📋 Reporte General de Intervenciones",
        "🔵 Reporte DIREH — Solicitudes en evaluación INDECI",
    ])

    # ── SUB-TAB 1: Reporte General ───────────────────────────────────────
    with _sub_imp1:
     try:
        _rep_full = construir_reporte_impresion(sol_df)

        with st.expander("🔎 Filtros del reporte (opcional)", expanded=False):
            _fd1, _fd2, _fd3, _fd4 = st.columns([1, 1, 1, 1])
            _fechas_pres = pd.to_datetime(
                _rep_full["Fecha de Presentación"], format="%d/%m/%Y", errors="coerce")
            _fecha_min = _fechas_pres.min(); _fecha_max = _fechas_pres.max()
            _fecha_min_dt = _fecha_min.date() if pd.notna(_fecha_min) else None
            _fecha_max_dt = _fecha_max.date() if pd.notna(_fecha_max) else None
            with _fd1:
                _fi = st.date_input("📅 Fecha inicio (presentación)", value=_fecha_min_dt,
                    min_value=_fecha_min_dt, max_value=_fecha_max_dt,
                    format="DD/MM/YYYY", key="imp_filtro_fecha_ini")
            with _fd2:
                _ff = st.date_input("📅 Fecha fin (presentación)", value=_fecha_max_dt,
                    min_value=_fecha_min_dt, max_value=_fecha_max_dt,
                    format="DD/MM/YYYY", key="imp_filtro_fecha_fin")
            with _fd3:
                _estados_disp = sorted(_rep_full[_IMP_COL_H].unique().tolist())
                _estados_sel = st.multiselect("Estado situacional", options=_estados_disp,
                    default=_estados_disp, key="imp_filtro_estado")
            with _fd4:
                _texto_q = st.text_input("Buscar (entidad o intervención)",
                    placeholder="Ej: PAUCARA, defensa ribereña...",
                    key="imp_filtro_texto").strip().upper()

        _rep = _rep_full.copy()
        _fechas_pres_rep = pd.to_datetime(
            _rep["Fecha de Presentación"], format="%d/%m/%Y", errors="coerce")
        if _fi:
            _rep = _rep[_fechas_pres_rep >= pd.Timestamp(_fi)]
            _fechas_pres_rep = _fechas_pres_rep[_rep.index]
        if _ff:
            _rep = _rep[_fechas_pres_rep <= pd.Timestamp(_ff)]
        if _estados_sel:
            _rep = _rep[_rep[_IMP_COL_H].isin(_estados_sel)]
        if _texto_q:
            _mask_txt = (
                _rep["Entidad Solicitante"].astype(str).str.upper().str.contains(_texto_q, na=False, regex=False)
                | _rep["Nombre de la Intervención"].astype(str).str.upper().str.contains(_texto_q, na=False, regex=False)
            )
            _rep = _rep[_mask_txt]
        _rep = _rep.reset_index(drop=True)
        _rep["N°"] = range(1, len(_rep) + 1)

        _total_full = len(_rep_full); _total_rep = len(_rep)
        if _total_rep == _total_full:
            st.success(f"📋 **{_total_rep}** intervenciones (todas las solicitudes del perfil).")
        else:
            st.info(f"📋 Mostrando **{_total_rep}** de {_total_full} intervenciones (filtro aplicado).")

        st.dataframe(_rep, width="stretch", hide_index=True, height=460)

        _titulo_doc = "REPORTE DE INTERVENCIONES — FONDES / INDECI"
        _subtitulo_doc = (f"Perfil: {_perfil}   ·   Total: {_total_rep}   ·   "
                          f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        st.divider()

        if _total_rep == 0:
            st.warning("No hay intervenciones que coincidan con el filtro.")
        else:
            _b1, _b2, _b3 = st.columns(3)
            with _b1:
                _html_doc = _impresion_html(_rep, _titulo_doc, _subtitulo_doc)
                _payload = json.dumps(_html_doc)
                _components.html(f"""
                <div style="font-family:'Source Sans Pro',Arial,sans-serif;">
                  <button id="btnP1" style="width:100%;padding:0.55rem 0.5rem;border:none;
                      border-radius:8px;background:#003366;color:#fff;font-size:0.95rem;
                      font-weight:600;cursor:pointer;">🖨️ Impresión directa</button>
                  <script id="pl1" type="application/json">{_payload}</script>
                  <script>
                    const _b1=document.getElementById('btnP1');
                    _b1.onmouseenter=()=>_b1.style.background='#00264d';
                    _b1.onmouseleave=()=>_b1.style.background='#003366';
                    _b1.onclick=()=>{{const h=JSON.parse(document.getElementById('pl1').textContent);
                      const w=window.open('','_blank');if(!w){{alert('Permite ventanas emergentes');return;}}
                      w.document.open();w.document.write(h);w.document.close();w.focus();
                      setTimeout(()=>{{try{{w.print();}}catch(e){{}}}},600);}};
                  </script></div>""", height=58)
            with _b2:
                try:
                    _pdf_bytes = _impresion_a_pdf(_rep, _titulo_doc, _subtitulo_doc)
                    st.download_button("📄 Convertir la Información en PDF",
                        data=_pdf_bytes,
                        file_name=f"Reporte_General_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                        mime="application/pdf", use_container_width=True, key="imp_btn_pdf")
                except ModuleNotFoundError:
                    st.button("📄 Convertir la Información en PDF", use_container_width=True,
                              disabled=True, key="imp_btn_pdf_off")
                    st.caption("⚠️ `pip install reportlab`")
                except Exception as _e_p:
                    st.button("📄 PDF no disponible", use_container_width=True,
                              disabled=True, key="imp_btn_pdf_err")
                    st.caption(f"⚠️ {_e_p}")
            with _b3:
                _xlsx_bytes = _impresion_a_excel(_rep, _titulo_doc, _subtitulo_doc)
                st.download_button("📊 Convertir la Información en Excel",
                    data=_xlsx_bytes,
                    file_name=f"Reporte_General_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True, key="imp_btn_xlsx")

     except Exception as _e_imp:
        st.error(f"❌ Error en Reporte General: {_e_imp}")
        import traceback; st.code(traceback.format_exc())

    # ── SUB-TAB 2: Reporte DIREH ─────────────────────────────────────────
    with _sub_imp2:
     try:
        _rep2_full = construir_reporte_direh(sol_df)

        st.caption(
            f"Solicitudes derivadas a INDECI/DIREH para evaluación · "
            f"**{len(_rep2_full)}** registros encontrados."
        )

        with st.expander("🔎 Filtros del reporte DIREH (opcional)", expanded=False):
            _g1, _g2, _g3 = st.columns([1, 1, 1])
            _f2_fechas = pd.to_datetime(
                _rep2_full["Fecha de Derivación a DIREH"], format="%d/%m/%Y", errors="coerce")
            _f2_min = _f2_fechas.min(); _f2_max = _f2_fechas.max()
            _f2_min_dt = _f2_min.date() if pd.notna(_f2_min) else None
            _f2_max_dt = _f2_max.date() if pd.notna(_f2_max) else None
            with _g1:
                _fi2 = st.date_input("📅 Fecha inicio (derivación)", value=_f2_min_dt,
                    min_value=_f2_min_dt, max_value=_f2_max_dt,
                    format="DD/MM/YYYY", key="dir_filtro_fecha_ini")
            with _g2:
                _ff2 = st.date_input("📅 Fecha fin (derivación)", value=_f2_max_dt,
                    min_value=_f2_min_dt, max_value=_f2_max_dt,
                    format="DD/MM/YYYY", key="dir_filtro_fecha_fin")
            with _g3:
                _texto_q2 = st.text_input("Buscar (entidad o intervención)",
                    placeholder="Ej: PAUCARA, defensa ribereña...",
                    key="dir_filtro_texto").strip().upper()

        _rep2 = _rep2_full.copy()
        _f2_rep = pd.to_datetime(
            _rep2["Fecha de Derivación a DIREH"], format="%d/%m/%Y", errors="coerce")
        if _fi2:
            _rep2 = _rep2[_f2_rep >= pd.Timestamp(_fi2)]
            _f2_rep = _f2_rep[_rep2.index]
        if _ff2:
            _rep2 = _rep2[_f2_rep <= pd.Timestamp(_ff2)]
        if _texto_q2:
            _mask2 = (
                _rep2["Entidad Solicitante"].astype(str).str.upper().str.contains(_texto_q2, na=False, regex=False)
                | _rep2["Nombre de la Intervención"].astype(str).str.upper().str.contains(_texto_q2, na=False, regex=False)
            )
            _rep2 = _rep2[_mask2]
        _rep2 = _rep2.reset_index(drop=True)
        _rep2["N°"] = range(1, len(_rep2) + 1)

        _tot2_full = len(_rep2_full); _tot2 = len(_rep2)
        if _tot2 == _tot2_full:
            st.success(f"🔵 **{_tot2}** solicitudes derivadas a DIREH.")
        else:
            st.info(f"🔵 Mostrando **{_tot2}** de {_tot2_full} solicitudes (filtro aplicado).")

        st.dataframe(_rep2, width="stretch", hide_index=True, height=460)

        _titulo2 = "REPORTE DIREH — SOLICITUDES EN EVALUACIÓN INDECI"
        _sub2 = (f"Perfil: {_perfil}   ·   Total: {_tot2}   ·   "
                 f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        st.divider()

        if _tot2 == 0:
            st.warning("No hay solicitudes que coincidan con el filtro.")
        else:
            _c1, _c2, _c3 = st.columns(3)
            with _c1:
                _html2 = _direh_html(_rep2, _titulo2, _sub2)
                _pay2  = json.dumps(_html2)
                _components.html(f"""
                <div style="font-family:'Source Sans Pro',Arial,sans-serif;">
                  <button id="btnP2" style="width:100%;padding:0.55rem 0.5rem;border:none;
                      border-radius:8px;background:#1A3A6B;color:#fff;font-size:0.95rem;
                      font-weight:600;cursor:pointer;">🖨️ Impresión directa</button>
                  <script id="pl2" type="application/json">{_pay2}</script>
                  <script>
                    const _b2e=document.getElementById('btnP2');
                    _b2e.onmouseenter=()=>_b2e.style.background='#0d2040';
                    _b2e.onmouseleave=()=>_b2e.style.background='#1A3A6B';
                    _b2e.onclick=()=>{{const h=JSON.parse(document.getElementById('pl2').textContent);
                      const w=window.open('','_blank');if(!w){{alert('Permite ventanas emergentes');return;}}
                      w.document.open();w.document.write(h);w.document.close();w.focus();
                      setTimeout(()=>{{try{{w.print();}}catch(e){{}}}},600);}};
                  </script></div>""", height=58)
            with _c2:
                try:
                    _pdf2 = _direh_a_pdf(_rep2, _titulo2, _sub2)
                    st.download_button("📄 Convertir la Información en PDF",
                        data=_pdf2,
                        file_name=f"Reporte_DIREH_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                        mime="application/pdf", use_container_width=True, key="dir_btn_pdf")
                except ModuleNotFoundError:
                    st.button("📄 PDF no disponible", use_container_width=True,
                              disabled=True, key="dir_btn_pdf_off")
                    st.caption("⚠️ `pip install reportlab`")
                except Exception as _e_p2:
                    st.button("📄 PDF no disponible", use_container_width=True,
                              disabled=True, key="dir_btn_pdf_err")
                    st.caption(f"⚠️ {_e_p2}")
            with _c3:
                _xlsx2 = _direh_a_excel(_rep2, _titulo2, _sub2)
                st.download_button("📊 Convertir la Información en Excel",
                    data=_xlsx2,
                    file_name=f"Reporte_DIREH_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True, key="dir_btn_xlsx")

     except Exception as _e_dir:
        st.error(f"❌ Error en Reporte DIREH: {_e_dir}")
        import traceback; st.code(traceback.format_exc())


