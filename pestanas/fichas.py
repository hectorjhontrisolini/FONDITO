"""
FONDES - INDECI | Fichas y reportes geográficos
Ficha Municipal 360° y Reporte por Departamento.
"""

import io
from datetime import datetime
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from utils import buscar_col, fmt, _norm_ubigeo, _imp_fmt_monto, _calcular_etapa_fila
from config import _COLS_FLUJO


def _renderizar_ficha_360(muni_nombre, sol_df, dee_df, asi_pres_df, asi_virt_df, ubi_df,
                          filtro_dist="", filtro_prov=""):
    """Renderiza el dashboard 360° completo de una municipalidad."""
    _col_ent   = buscar_col(sol_df, ["Entidad"])
    _col_aprob = buscar_col(sol_df, ["Aprobado/Rechazado"])
    _col_nro   = buscar_col(sol_df, ["Nro Solicitud"])
    _col_tipo  = buscar_col(sol_df, ["Tipo de Solicitud", "Tipo Solicitud"])
    _col_monto = buscar_col(sol_df, ["Monto Financiamiento(Solicitado)"])
    _col_dep   = buscar_col(sol_df, ["DEPARTAMENTO"])
    _col_prov  = buscar_col(sol_df, ["PROVINCIA"])
    _col_dist  = buscar_col(sol_df, ["DISTRITO"])
    _col_ubi   = buscar_col(sol_df, ["Código de pliego(UBIGEO)", "UBIGEO"])

    # Filtrar solicitudes: por entidad + distrito + provincia si están disponibles
    if _col_ent:
        _mask = sol_df[_col_ent].astype(str).str.strip() == muni_nombre
        if filtro_dist and _col_dist:
            _mask &= sol_df[_col_dist].astype(str).str.strip().str.upper() == filtro_dist.upper()
        if filtro_prov and _col_prov:
            _mask &= sol_df[_col_prov].astype(str).str.strip().str.upper() == filtro_prov.upper()
        _sols = sol_df[_mask].copy()
    else:
        _sols = pd.DataFrame()
    _n_sol = len(_sols)
    _col_ds_360 = buscar_col(_sols, ["Fecha DS Transferencia Presupuestales"])
    _n_apr = int(pd.to_datetime(_sols[_col_ds_360], dayfirst=True, errors="coerce").notna().sum()) if _col_ds_360 and _n_sol else 0
    _n_rec = int(_sols[_col_aprob].astype(str).str.strip().str.fullmatch("Rechazado", na=False).sum()) if _col_aprob and _n_sol else 0
    _n_tra = _n_sol - _n_apr - _n_rec

    # DEE
    _ubigeo_val = str(_sols[_col_ubi].iloc[0]).strip() if (_col_ubi and _n_sol > 0) else ""
    _dee_muni   = pd.DataFrame()
    _col_ubi_d  = buscar_col(dee_df, ["UBIGEO"])
    _col_fin_d  = buscar_col(dee_df, ["Fecha Termino"])
    if _ubigeo_val and _col_ubi_d:
        try:
            _ubi_n = str(int(float(_ubigeo_val)))
            _dee_muni = dee_df[
                dee_df[_col_ubi_d].astype(str).apply(
                    lambda x: str(int(float(x))) if x.replace('.','').isdigit() else x
                ) == _ubi_n
            ].copy()
        except Exception:
            _dee_muni = pd.DataFrame()
    _n_dee_vig = 0
    if not _dee_muni.empty and _col_fin_d:
        _fin_s = pd.to_datetime(_dee_muni[_col_fin_d], dayfirst=True, errors="coerce")
        _n_dee_vig = int((_fin_s >= pd.Timestamp.now()).sum())

    # Asistencias
    _pres_muni = _virt_muni = pd.DataFrame()
    if not asi_pres_df.empty and _n_sol > 0 and _col_dist:
        _dist_val = str(_sols[_col_dist].iloc[0]).strip().upper()
        _cdp = buscar_col(asi_pres_df, ["DISTRITO"])
        if _cdp:
            _pres_muni = asi_pres_df[asi_pres_df[_cdp].astype(str).str.upper().str.strip() == _dist_val]
    if not asi_virt_df.empty:
        _cev = buscar_col(asi_virt_df, ["ENTIDAD O PLIEGO AL QUE PERTENECE"])
        if _cev:
            _virt_muni = asi_virt_df[asi_virt_df[_cev].astype(str).str.upper().str.strip() == muni_nombre.upper()]
    _n_pres = len(_pres_muni)
    _n_virt = len(_virt_muni)
    _n_asi  = _n_pres + _n_virt

    # Semáforo
    if _n_sol == 0:
        _s_icon, _s_txt, _s_sub = "⬜", "Sin solicitudes registradas", "Esta municipalidad no tiene historial en FONDES"
    elif _n_tra > 0 and _n_dee_vig > 0:
        _s_icon, _s_txt, _s_sub = "🟢", "Activa — solicitud en trámite con DEE vigente", "Situación favorable para financiamiento"
    elif _n_apr > 0 and _n_rec == 0 and _n_tra == 0:
        _s_icon, _s_txt, _s_sub = "🟢", "Historial favorable", f"{_n_apr} solicitud(es) con DS de Transferencia"
    elif _n_tra > 0 and _n_dee_vig == 0:
        _s_icon, _s_txt, _s_sub = "🟡", "Solicitud activa pero sin DEE vigente", "Verificar sustento de la emergencia"
    elif _n_rec > 0 and _n_tra == 0 and _n_apr == 0:
        _s_icon, _s_txt, _s_sub = "🔴", "Solo rechazos registrados", "Requiere acompañamiento técnico"
    else:
        _s_icon, _s_txt, _s_sub = "🟡", "Historial mixto", f"{_n_apr} aprobadas · {_n_rec} rechazadas · {_n_tra} en trámite"

    st.markdown(
        f"""<div style="display:flex;align-items:center;gap:12px;padding:12px 16px;
        border-radius:12px;border:0.5px solid var(--color-border-secondary);
        background:var(--color-background-secondary);margin-bottom:1rem">
        <span style="font-size:1.5rem">{_s_icon}</span>
        <div><div style="font-weight:500;font-size:14px">{_s_txt}</div>
        <div style="font-size:12px;color:var(--color-text-secondary)">{_s_sub}</div></div>
        </div>""", unsafe_allow_html=True,
    )

    mc1, mc2, mc3, mc4 = st.columns(4)
    mc1.metric("📋 Solicitudes",  _n_sol)
    mc2.metric("✅ DS-Aprobado", _n_apr)
    mc3.metric("🚨 DEE vigentes", _n_dee_vig)
    mc4.metric("🤝 Asistencias",  _n_asi)
    st.divider()

    # Identificación
    with st.expander("📍 Identificación", expanded=True):
        if _n_sol > 0:
            _f = _sols.iloc[0]
            ci1, ci2 = st.columns(2)
            with ci1:
                if _col_dist: st.markdown(f"**Distrito:** {_f.get(_col_dist,'—')}")
                if _col_prov: st.markdown(f"**Provincia:** {_f.get(_col_prov,'—')}")
            with ci2:
                if _col_dep:  st.markdown(f"**Departamento:** {_f.get(_col_dep,'—')}")
                if _col_ubi:  st.markdown(f"**UBIGEO:** `{_ubigeo_val}`")
        else:
            st.info("Sin datos de identificación.")

    # Solicitudes
    with st.expander(f"📄 Solicitudes de financiamiento ({_n_sol})", expanded=_n_sol > 0):
        if _n_sol == 0:
            st.info("Esta municipalidad no tiene solicitudes registradas en FONDES.")
        else:
            _col_interv     = buscar_col(_sols, ["Tipo de Intervención", "Tipo Intervención", "Tipo de Intervencion"])
            _col_ing_fondes = buscar_col(_sols, ["Fecha ST-PENDIENTE ASIGNAR VERIFICADOR"])
            _cols_t = {}
            if _col_nro:    _cols_t["N°"]                  = _sols[_col_nro]
            if _col_tipo:   _cols_t["Tipo"]                 = _sols[_col_tipo]
            if _col_interv: _cols_t["Tipo de Intervención"] = _sols[_col_interv]
            if _col_monto:  _cols_t["Monto"]                = _sols[_col_monto]
            if _col_ing_fondes:
                _cols_t["Ingreso FONDES"] = pd.to_datetime(
                    _sols[_col_ing_fondes], dayfirst=True, errors="coerce"
                ).dt.strftime("%d/%m/%Y")
            _etapas_vals = _sols.apply(lambda r: _calcular_etapa_fila(r.to_dict()), axis=1)
            _cols_t["Etapa"] = _etapas_vals.values
            _tbl_sol = pd.DataFrame(_cols_t).reset_index(drop=True)

            # Grupos semáforo (igual que las filas)
            _etapas_pre_fondes = {"PLIEGO-EN ELABORACIÓN", "PLIEGO-PENDIENTE ENVIAR A ST", "—"}
            _etapas_rojo       = {"PLIEGO-SOLICITUD DESAPROBADO", "PLIEGO-SOLICITUD RECHAZADO"}
            _etapas_negro      = {"ST-EXPEDIENTE CALIFICADO", "EN PRIORIZACIÓN DE ACTA", "DS Transferencia Presupuestales"}

            _n_amarillo = sum(1 for e in _etapas_vals if e in _etapas_pre_fondes)
            _n_rojo     = sum(1 for e in _etapas_vals if e in _etapas_rojo)
            _n_negro    = sum(1 for e in _etapas_vals if e in _etapas_negro)
            _n_verde    = _n_sol - _n_amarillo - _n_rojo - _n_negro

            # Barra con los mismos 4 colores del semáforo
            _fig = go.Figure()
            for _v, _l, _c, _tc in [
                (_n_negro,    "Calificadas+",        "#1a1a1a", "white"),
                (_n_verde,    "En trámite",           "#28a745", "white"),
                (_n_rojo,     "Desaprobadas",         "#ff4d4d", "white"),
                (_n_amarillo, "Sin ingresar a FONDES","#ffc107", "#222"),
            ]:
                if _v > 0:
                    _fig.add_trace(go.Bar(
                        x=[_v], y=[""], orientation="h", name=_l, marker_color=_c,
                        text=f"<b>{_v}</b>", textposition="inside",
                        insidetextanchor="middle",
                        textfont=dict(size=13, color=_tc),
                        hovertemplate=f"<b>{_l}</b>: {_v}<extra></extra>", width=0.5,
                    ))
            _fig.update_layout(
                barmode="stack", height=70, margin=dict(l=0,r=0,t=0,b=0),
                showlegend=True,
                legend=dict(orientation="h", y=-0.8, x=0.5, xanchor="center", font=dict(size=11)),
                xaxis=dict(visible=False), yaxis=dict(visible=False),
                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(_fig, width='stretch', config={"displayModeBar": False})

            def _color_fila_sol360(row):
                etapa = str(row.get("Etapa", ""))
                if etapa in _etapas_negro:
                    return ["background-color:#1a1a1a;color:#ffffff;font-weight:600"] * len(row)
                elif etapa in _etapas_rojo:
                    return ["background-color:#ff4d4d;color:#ffffff;font-weight:600"] * len(row)
                elif etapa in _etapas_pre_fondes:
                    return ["background-color:#ffc107;color:#222;font-weight:600"] * len(row)
                else:
                    return ["background-color:#28a745;color:#ffffff;font-weight:600"] * len(row)

            try:
                st.dataframe(
                    _tbl_sol.style.apply(_color_fila_sol360, axis=1),
                    width='stretch', hide_index=True,
                )
            except Exception:
                st.dataframe(_tbl_sol, width='stretch', hide_index=True)

    # DEE
    with st.expander(f"🚨 Declaratorias de Emergencia — {len(_dee_muni)} registro(s)", expanded=len(_dee_muni) > 0):
        if _dee_muni.empty:
            st.info("No se encontraron declaratorias para esta municipalidad.")
        else:
            _cols_d = [c for c in ["El Peruano DS_N°","TIPO DEE","A CONSECUENCIA DE","Fecha Inicio","Fecha Termino","Dias DEE"] if c in _dee_muni.columns]
            _dee_s  = _dee_muni[_cols_d].copy()
            # Deduplicar filas exactas
            _dee_s = _dee_s.drop_duplicates().reset_index(drop=True)
            # Formatear fechas sin hora
            for _fc_d in ["Fecha Inicio", "Fecha Termino"]:
                if _fc_d in _dee_s.columns:
                    _dee_s[_fc_d] = pd.to_datetime(_dee_s[_fc_d], dayfirst=True, errors="coerce").dt.strftime("%d/%m/%Y")
            if _col_fin_d and "Fecha Termino" in _dee_muni.columns:
                _fs = pd.to_datetime(_dee_muni[_col_fin_d], dayfirst=True, errors="coerce")
                # Asignar estado usando los datos no deduplicados, luego deduplicar
                _dee_muni_tmp = _dee_muni[_cols_d].copy()
                _dee_muni_tmp["Estado"] = _fs.apply(lambda f: "🟢 Vigente" if pd.notna(f) and f >= pd.Timestamp.now() else "🔴 Vencida").values
                _dee_muni_tmp = _dee_muni_tmp.drop_duplicates().reset_index(drop=True)
                for _fc_d2 in ["Fecha Inicio", "Fecha Termino"]:
                    if _fc_d2 in _dee_muni_tmp.columns:
                        _dee_muni_tmp[_fc_d2] = pd.to_datetime(_dee_muni_tmp[_fc_d2], dayfirst=True, errors="coerce").dt.strftime("%d/%m/%Y")
                _dee_s = _dee_muni_tmp
            st.dataframe(_dee_s, width='stretch', hide_index=True)

    # Asistencias
    with st.expander(f"🤝 Asistencias técnicas — {_n_asi} registro(s)", expanded=_n_asi > 0):
        if _n_asi == 0:
            st.info("No se encontraron asistencias para esta municipalidad.")
        else:
            ca, cb = st.columns(2)
            ca.metric("👥 Presenciales", _n_pres)
            cb.metric("💻 Virtuales",    _n_virt)
            _regs = []
            for _, _r in _pres_muni.iterrows():
                _regs.append({"Fecha": pd.to_datetime(_r.get("FECHA"), errors="coerce"), "Tipo": "👥 Presencial",
                               "Persona": str(_r.get("NOMBRE Y APELLIDOS","—")).strip(),
                               "Cargo": str(_r.get("CARGO","—")).strip(),
                               "Motivo": str(_r.get("MOTIVO DE LA VISITA","—")).strip(),
                               "Atendió": str(_r.get("ING. ACARGO","—")).strip()})
            for _, _r in _virt_muni.iterrows():
                _regs.append({"Fecha": pd.to_datetime(_r.get("FECHA"), errors="coerce"), "Tipo": "💻 Virtual",
                               "Persona": str(_r.get("NOMBRE2","—")).strip(),
                               "Cargo": str(_r.get("CARGO QUE OCUPA","—")).strip(),
                               "Motivo": str(_r.get("COMENTARIOS","—")).strip(),
                               "Atendió": "—"})
            _df_a = pd.DataFrame(_regs).sort_values("Fecha", ascending=False).reset_index(drop=True)
            _df_a["Fecha"] = _df_a["Fecha"].dt.strftime("%d/%m/%Y")
            st.dataframe(_df_a, width='stretch', hide_index=True, height=300)

    # ── Botón de impresión / PDF ──────────────────────────────────────────────
    st.divider()
    if st.button("🖨️ Generar reporte para imprimir", key=f"print_360_{muni_nombre[:20]}", use_container_width=False):
        _now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
        _fila_id = _sols.iloc[0] if _n_sol > 0 else {}

        # Construir HTML de DEE
        _dee_html = ""
        if not _dee_muni.empty:
            _cols_d_rpt = [c for c in ["El Peruano DS_N°","TIPO DEE","A CONSECUENCIA DE","Fecha Inicio","Fecha Termino","Dias DEE"] if c in _dee_muni.columns]
            _dee_tmp = _dee_muni[_cols_d_rpt].copy()
            # Calcular Estado ANTES de deduplicar
            if "Fecha Termino" in _dee_tmp.columns:
                _fs_rpt = pd.to_datetime(_dee_tmp["Fecha Termino"], dayfirst=True, errors="coerce")
                _dee_tmp["Estado"] = _fs_rpt.apply(lambda f: "🟢 Vigente" if pd.notna(f) and f >= pd.Timestamp.now() else "🔴 Vencida")
            _dee_dd = _dee_tmp.drop_duplicates().reset_index(drop=True)
            for _fc in ["Fecha Inicio","Fecha Termino"]:
                if _fc in _dee_dd.columns:
                    _dee_dd[_fc] = pd.to_datetime(_dee_dd[_fc], dayfirst=True, errors="coerce").dt.strftime("%d/%m/%Y")
            _ths_d = "".join(f"<th>{c}</th>" for c in _dee_dd.columns)
            _rows_d = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in r) + "</tr>" for r in _dee_dd.values)
            _dee_html = f"<table><thead><tr>{_ths_d}</tr></thead><tbody>{_rows_d}</tbody></table>"

        # Construir HTML de solicitudes
        _sol_html = ""
        if _n_sol > 0:
            _col_interv_rpt = buscar_col(_sols, ["Tipo de Intervención","Tipo Intervención"])
            _col_ing_rpt    = buscar_col(_sols, ["Fecha ST-PENDIENTE ASIGNAR VERIFICADOR"])
            _cols_rpt = {}
            if _col_nro:       _cols_rpt["N°"]           = _sols[_col_nro]
            if _col_tipo:      _cols_rpt["Tipo"]          = _sols[_col_tipo]
            if _col_interv_rpt:_cols_rpt["Intervención"]  = _sols[_col_interv_rpt]
            if _col_monto:     _cols_rpt["Monto"]         = _sols[_col_monto]
            if _col_ing_rpt:   _cols_rpt["Ingreso FONDES"]= pd.to_datetime(_sols[_col_ing_rpt], dayfirst=True, errors="coerce").dt.strftime("%d/%m/%Y")
            _cols_rpt["Etapa"] = _sols.apply(lambda r: _calcular_etapa_fila(r.to_dict()), axis=1).values
            _tbl_rpt = pd.DataFrame(_cols_rpt).reset_index(drop=True)
            _ths_s = "".join(f"<th>{c}</th>" for c in _tbl_rpt.columns)
            _rows_s = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in r) + "</tr>" for r in _tbl_rpt.values)
            _sol_html = f"<table><thead><tr>{_ths_s}</tr></thead><tbody>{_rows_s}</tbody></table>"

        # Construir HTML de asistencias
        _asi_html = ""
        if _regs if '_regs' in dir() else False:
            _df_rpt = pd.DataFrame(_regs).copy()
            _df_rpt["Fecha"] = pd.to_datetime(_df_rpt["Fecha"], errors="coerce").dt.strftime("%d/%m/%Y")
            _ths_a = "".join(f"<th>{c}</th>" for c in _df_rpt.columns)
            _rows_a = "".join("<tr>" + "".join(f"<td>{str(v)[:60]}</td>" for v in r) + "</tr>" for r in _df_rpt.values)
            _asi_html = f"<table><thead><tr>{_ths_a}</tr></thead><tbody>{_rows_a}</tbody></table>"

        _dist_rpt = str(_fila_id.get(_col_dist,"—")) if _col_dist else "—"
        _prov_rpt = str(_fila_id.get(_col_prov,"—")) if _col_prov else "—"
        _dep_rpt  = str(_fila_id.get(_col_dep, "—")) if _col_dep  else "—"
        _ubi_rpt  = _ubigeo_val or "—"

        _html_rpt = f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<title>Ficha 360° — {muni_nombre}</title>
<style>
  body{{font-family:Arial,sans-serif;font-size:11px;margin:20px;color:#222}}
  h1{{font-size:15px;color:#003366;margin-bottom:2px}}
  h2{{font-size:12px;color:#003366;border-bottom:1px solid #003366;margin-top:14px;padding-bottom:3px}}
  .header{{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px}}
  .semaforo{{padding:4px 10px;border-radius:4px;font-weight:bold;font-size:11px;
    background:{"#d4edda" if "🟢" in _s_icon else "#fff3cd" if "🟡" in _s_icon else "#f8d7da" if "🔴" in _s_icon else "#e2e3e5"}}}
  .grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:8px 0}}
  .metric{{border:1px solid #ddd;border-radius:4px;padding:6px 10px;text-align:center}}
  .metric .val{{font-size:18px;font-weight:bold;color:#003366}}
  .metric .lbl{{font-size:9px;color:#666}}
  .info-grid{{display:grid;grid-template-columns:repeat(2,1fr);gap:4px;margin:6px 0}}
  .info-item .lbl{{font-size:9px;color:#666;margin:0}}
  .info-item .val{{font-size:11px;font-weight:500;margin:0}}
  table{{width:100%;border-collapse:collapse;margin-top:6px;font-size:10px}}
  th{{background:#003366;color:white;padding:4px 6px;text-align:left}}
  td{{padding:3px 6px;border-bottom:1px solid #eee}}
  tr:nth-child(even){{background:#f8f9fa}}
  .footer{{margin-top:20px;font-size:9px;color:#888;text-align:center;border-top:1px solid #ddd;padding-top:6px}}
  @media print{{body{{margin:10px}} .no-print{{display:none}}}}
</style></head><body>
<div class="header">
  <div>
    <h1>🔭 Ficha Municipal 360°</h1>
    <div style="font-size:13px;font-weight:bold;color:#003366">{muni_nombre}</div>
    <div class="semaforo" style="margin-top:4px">{_s_icon} {_s_txt} — {_s_sub}</div>
  </div>
  <div style="text-align:right;font-size:9px;color:#666">
    Generado: {_now_str}<br>FONDES — INDECI
  </div>
</div>

<div class="grid">
  <div class="metric"><div class="val">{_n_sol}</div><div class="lbl">Solicitudes</div></div>
  <div class="metric"><div class="val">{_n_apr}</div><div class="lbl">DS-Aprobado</div></div>
  <div class="metric"><div class="val">{_n_dee_vig}</div><div class="lbl">DEE vigentes</div></div>
  <div class="metric"><div class="val">{_n_asi}</div><div class="lbl">Asistencias</div></div>
</div>

<h2>📍 Identificación</h2>
<div class="info-grid">
  <div class="info-item"><p class="lbl">Distrito</p><p class="val">{_dist_rpt}</p></div>
  <div class="info-item"><p class="lbl">Provincia</p><p class="val">{_prov_rpt}</p></div>
  <div class="info-item"><p class="lbl">Departamento</p><p class="val">{_dep_rpt}</p></div>
  <div class="info-item"><p class="lbl">UBIGEO</p><p class="val">{_ubi_rpt}</p></div>
</div>

<h2>📄 Solicitudes de financiamiento ({_n_sol})</h2>
{"<p style='color:#888;font-style:italic'>Sin solicitudes registradas.</p>" if _n_sol == 0 else _sol_html}

<h2>🚨 Declaratorias de Emergencia ({len(_dee_muni)})</h2>
{"<p style='color:#888;font-style:italic'>Sin declaratorias registradas.</p>" if _dee_muni.empty else _dee_html}

<h2>🤝 Asistencias técnicas ({_n_asi})</h2>
{"<p style='color:#888;font-style:italic'>Sin asistencias registradas.</p>" if _n_asi == 0 else _asi_html}

<div class="footer">Panel de Atención a Alcaldes · FONDES - INDECI · {_now_str}</div>

<script>window.onload = function(){{ window.print(); }}</script>
</body></html>"""

        # Botón de descarga
        st.download_button(
            label="⬇️ Descargar reporte (HTML/PDF)",
            data=_html_rpt.encode("utf-8"),
            file_name=f"Ficha360_{muni_nombre[:30].replace(' ','_')}_{datetime.now().strftime('%Y%m%d_%H%M')}.html",
            mime="text/html",
            key=f"dl_360_{muni_nombre[:20]}",
        )
        st.info("💡 El archivo HTML se abre en el navegador y puedes imprimirlo como PDF con **Ctrl+P → Guardar como PDF**.")




def _renderizar_reporte_departamento(sol_df, dee_df, asi_pres_df, asi_virt_df):
    """Renderiza reporte completo por departamento con drill-down a provincias."""
    _col_dep  = buscar_col(sol_df, ["DEPARTAMENTO"])
    _col_prov = buscar_col(sol_df, ["PROVINCIA"])
    _col_dist = buscar_col(sol_df, ["DISTRITO"])
    _col_apr  = buscar_col(sol_df, ["Aprobado/Rechazado"])
    _col_nro  = buscar_col(sol_df, ["Nro Solicitud"])
    _col_mon  = buscar_col(sol_df, ["Monto Financiamiento(Solicitado)"])
    _col_ubi  = buscar_col(sol_df, ["Código de pliego(UBIGEO)", "UBIGEO"])
    _col_tip  = buscar_col(sol_df, ["Tipo Solicitud", "Tipo de Solicitud"])
    _col_proc = buscar_col(sol_df, ["Proceso GRD"])
    _col_int  = buscar_col(sol_df, ["Tipo de Intervención"])
    _col_fun  = buscar_col(sol_df, ["Funcion", "Función"])
    _col_ent  = buscar_col(sol_df, ["Entidad"])

    if not _col_dep:
        st.error("No se encontró la columna DEPARTAMENTO.")
        return

    _rdf = sol_df.copy()
    if _col_mon:
        _rdf["_monto"] = _rdf[_col_mon].astype(str).str.replace(r"[S/.\s,]","",regex=True).str.strip()
        _rdf["_monto"] = pd.to_numeric(_rdf["_monto"], errors="coerce").fillna(0)
    else:
        _rdf["_monto"] = 0

    # Pre-calcular DS-Aprobado (tiene Fecha DS Transferencia Presupuestales)
    _col_ds_dep = buscar_col(sol_df, ["Fecha DS Transferencia Presupuestales"])
    if _col_ds_dep:
        _rdf["_ds_aprobado"] = pd.to_datetime(_rdf[_col_ds_dep], dayfirst=True, errors="coerce").notna().astype(int)
    else:
        _rdf["_ds_aprobado"] = 0

    def _agrupar(df, col_grupo):
        return df.groupby(col_grupo).agg(
            Total     =(_col_nro,"count"),
            Aprobadas =("_ds_aprobado","sum"),
            Rechazadas=(_col_apr, lambda x: int(x.astype(str).str.strip().str.fullmatch("Rechazado",na=False).sum())),
            Monto_S   =("_monto","sum"),
            Munis     =(_col_ubi,"nunique") if _col_ubi else (_col_nro,"count"),
        ).reset_index()

    # ── RESUMEN NACIONAL ──────────────────────────────────────────────────
    _res = _agrupar(_rdf, _col_dep)
    _res["En_Trámite"]       = _res["Total"] - _res["Aprobadas"] - _res["Rechazadas"]
    _res["Tasa_DS_%"]     = (_res["Aprobadas"]/_res["Total"]*100).round(1)
    _res["Monto_M"]          = (_res["Monto_S"]/1e6).round(2)
    _res = _res.sort_values("Total", ascending=False).reset_index(drop=True)

    _total_g = int(_res["Total"].sum())
    _apr_g   = int(_res["Aprobadas"].sum())
    _rec_g   = int(_res["Rechazadas"].sum())
    _tra_g   = _total_g - _apr_g - _rec_g
    _monto_g = _res["Monto_S"].sum()
    _n_deps  = len(_res)

    # Helper: convierte figura Plotly a HTML div embebible (sin kaleido)
    def _fig_to_html_div(fig, div_id, h=380):
        import plotly.io as pio
        # Exportar solo el div sin el script de carga (lo cargamos una vez con CDN)
        html = pio.to_html(fig, full_html=False, include_plotlyjs=False,
                           div_id=div_id, default_height=f"{h}px")
        return html

    # ── Columna de fecha de filtro: Fecha INDECI-PENDIENTE DE EVALUACIÓN ──────
    _col_fecha_filtro = buscar_col(sol_df, ["Fecha INDECI-PENDIENTE DE EVALUACIÓN"])

    if _col_fecha_filtro:
        _rdf["_fecha_indeci"] = pd.to_datetime(_rdf[_col_fecha_filtro], dayfirst=True, errors="coerce")
        _fecha_min = _rdf["_fecha_indeci"].dropna().min().date()
        _fecha_max = _rdf["_fecha_indeci"].dropna().max().date()
    else:
        _fecha_min = datetime(2020, 1, 1).date()
        _fecha_max = datetime.now().date()

    # ── Selectores: Departamento + Fecha (misma fila) ─────────────────────────
    _col_sel, _col_fi, _col_ff = st.columns([2, 1, 1])

    with _col_sel:
        _dep_sel = st.selectbox(
            "📍 Seleccionar departamento",
            ["— Vista Nacional —"] + _res[_col_dep].tolist(),
            key="rd_dep"
        )
    with _col_fi:
        _fi_sel = st.date_input(
            "📅 Fecha inicio",
            value=_fecha_min,
            min_value=_fecha_min,
            max_value=_fecha_max,
            key="rd_fi",
            format="DD/MM/YYYY",
        )
    with _col_ff:
        _ff_sel = st.date_input(
            "📅 Fecha fin",
            value=_fecha_max,
            min_value=_fecha_min,
            max_value=_fecha_max,
            key="rd_ff",
            format="DD/MM/YYYY",
        )

    # ── Aplicar filtro de fecha sobre _rdf ───────────────────────────────────
    if _col_fecha_filtro and "_fecha_indeci" in _rdf.columns:
        _mask_fecha = (
            _rdf["_fecha_indeci"].notna() &
            (_rdf["_fecha_indeci"].dt.date >= _fi_sel) &
            (_rdf["_fecha_indeci"].dt.date <= _ff_sel)
        )
        _rdf_filtrado = _rdf[_mask_fecha].copy()
        _n_filtradas = len(_rdf_filtrado)
        _n_total = len(_rdf)
        if _n_filtradas < _n_total:
            st.caption(
                f"🔍 Filtrando por **Fecha INDECI-Pendiente de Evaluación** "
                f"del **{_fi_sel.strftime('%d/%m/%Y')}** al **{_ff_sel.strftime('%d/%m/%Y')}** "
                f"— {_n_filtradas:,} de {_n_total:,} solicitudes"
            )
    else:
        _rdf_filtrado = _rdf.copy()
        if not _col_fecha_filtro:
            st.caption("⚠️ No se encontró la columna 'Fecha INDECI-PENDIENTE DE EVALUACIÓN' — mostrando todas las solicitudes.")

    # Recalcular resumen con datos filtrados
    _res = _agrupar(_rdf_filtrado, _col_dep)
    _res["En_Trámite"] = _res["Total"] - _res["Aprobadas"] - _res["Rechazadas"]
    _res["Tasa_DS_%"]  = (_res["Aprobadas"] / _res["Total"] * 100).round(1)
    _res["Monto_M"]    = (_res["Monto_S"] / 1e6).round(2)
    _res = _res.sort_values("Total", ascending=False).reset_index(drop=True)

    _total_g = int(_res["Total"].sum())
    _apr_g   = int(_res["Aprobadas"].sum())
    _rec_g   = int(_res["Rechazadas"].sum())
    _tra_g   = _total_g - _apr_g - _rec_g
    _monto_g = _res["Monto_S"].sum()
    _n_deps  = len(_res)

    # También reemplazar _rdf por _rdf_filtrado para el resto del análisis
    _rdf = _rdf_filtrado

    # ═══════════════════════════════════════════════════════════════════════
    # VISTA NACIONAL (ningún departamento seleccionado)
    # ═══════════════════════════════════════════════════════════════════════
    if _dep_sel == "— Vista Nacional —":
        # KPIs
        k1,k2,k3,k4,k5,k6 = st.columns(6)
        k1.metric("🗺️ Departamentos", _n_deps)
        k2.metric("📋 Total", f"{_total_g:,}")
        k3.metric("✅ DS-Aprobado", f"{_apr_g:,}", delta=f"{_apr_g/_total_g*100:.1f}%", delta_color="normal")
        k4.metric("❌ Rechazadas", f"{_rec_g:,}", delta=f"{_rec_g/_total_g*100:.1f}%", delta_color="inverse")
        k5.metric("🔄 En trámite", f"{_tra_g:,}")
        k6.metric("💰 Monto total", f"S/ {_monto_g/1e9:.2f}B")

        # Barra apilada HORIZONTAL — departamentos en eje Y (legible con muchas categorías)
        st.markdown("### 📊 Solicitudes por departamento")
        _res_sorted = _res.sort_values("Total", ascending=True)
        _fig1 = go.Figure()
        for _v, _l, _c in [("Aprobadas","✅ DS-Aprobado","#1D9E75"),
                            ("En_Trámite","🔄 En trámite","#378ADD"),
                            ("Rechazadas","❌ Rechazadas","#E24B4A")]:
            _fig1.add_trace(go.Bar(
                name=_l,
                y=_res_sorted[_col_dep],
                x=_res_sorted[_v],
                orientation="h",
                marker_color=_c,
                text=_res_sorted[_v],
                textposition="inside",
                insidetextanchor="middle",
                textfont=dict(size=9, color="white"),
            ))
        _alto_fig1 = max(480, 20 * len(_res_sorted))
        _fig1.update_layout(
            barmode="stack",
            height=_alto_fig1,
            margin=dict(l=200, r=30, t=60, b=10),
            legend=dict(orientation="h", y=1.08, x=0.5, xanchor="center",
                        yanchor="bottom", bgcolor="rgba(255,255,255,0.8)",
                        bordercolor="#ccc", borderwidth=1),
            xaxis_title="N° Solicitudes",
            yaxis=dict(tickfont=dict(size=10), automargin=True),
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(_fig1, use_container_width=True, config={"displayModeBar": False})

        # Tasa + Monto lado a lado
        _gc1, _gc2 = st.columns(2)
        with _gc1:
            st.markdown("### 🎯 Tasa de aprobación (%)")
            _rt = _res.sort_values("Tasa_DS_%", ascending=True)
            _ct = ["#1D9E75" if t>=30 else "#EF9F27" if t>=20 else "#E24B4A" for t in _rt["Tasa_DS_%"]]
            _fig2 = go.Figure(go.Bar(x=_rt["Tasa_DS_%"],y=_rt[_col_dep],orientation="h",marker_color=_ct,
                text=[f"{t:.1f}%" for t in _rt["Tasa_DS_%"]],textposition="outside",textfont=dict(size=9)))
            _fig2.update_layout(height=max(380,20*len(_rt)),margin=dict(l=200,r=60,t=10,b=10),
                xaxis=dict(range=[0,max(_rt["Tasa_DS_%"])*1.3],title="%"),yaxis=dict(tickfont=dict(size=9),automargin=True),
                plot_bgcolor="rgba(0,0,0,0)",paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(_fig2, config={"displayModeBar": False})
            st.caption("🟢 ≥30%  ·  🟡 ≥20%  ·  🔴 <20%")

        with _gc2:
            st.markdown("### 💰 Monto solicitado (Millones S/)")
            _rm = _res[_res["Monto_M"]>0].sort_values("Monto_M",ascending=True)
            _fig3 = go.Figure(go.Bar(x=_rm["Monto_M"],y=_rm[_col_dep],orientation="h",marker_color="#378ADD",
                text=[f"S/{m:,.0f}M" for m in _rm["Monto_M"]],textposition="outside",textfont=dict(size=8)))
            _fig3.update_layout(height=max(380,20*len(_rm)),margin=dict(l=200,r=80,t=10,b=10),
                xaxis=dict(title="Millones S/"),yaxis=dict(tickfont=dict(size=9),automargin=True),
                plot_bgcolor="rgba(0,0,0,0)",paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(_fig3, config={"displayModeBar": False})

        # Para impresión: copiar figuras de Streamlit con fondo blanco
        import copy as _cp2
        def _prep2(fig, h):
            f2 = _cp2.deepcopy(fig)
            f2.update_layout(paper_bgcolor="#ffffff", plot_bgcolor="#ffffff", height=h)
            return f2
        _figs_print = [
            ("Solicitudes por departamento", _prep2(_fig1, _alto_fig1),           1200, _alto_fig1),
            ("Tasa de aprobacion (%)",        _prep2(_fig2, max(380,20*len(_rt))), 700, max(380,20*len(_rt))),
            ("Monto solicitado (Millones S/)", _prep2(_fig3, max(380,20*len(_rm))), 700, max(380,20*len(_rm))),
        ]

        # Tabla resumen
        st.markdown("### 📋 Tabla resumen")
        _tbl = _res[[_col_dep,"Total","Aprobadas","Rechazadas","En_Trámite","Tasa_DS_%","Monto_M","Munis"]].copy()
        _tbl.columns = ["Departamento","Total","DS-Aprobado","Rechazadas","En Trámite","Tasa %","Monto (M)","Municipios"]
        st.dataframe(_tbl, width='stretch', hide_index=True, height=500)

    # ═══════════════════════════════════════════════════════════════════════
    # VISTA POR DEPARTAMENTO → drill-down a PROVINCIAS
    # ═══════════════════════════════════════════════════════════════════════
    else:
        _df_dep = _rdf[_rdf[_col_dep] == _dep_sel].copy()
        _n_dep  = len(_df_dep)
        _apr_d  = int(pd.to_datetime(_df_dep[_col_ds_dep], dayfirst=True, errors="coerce").notna().sum()) if _col_ds_dep else 0
        _rec_d  = int(_df_dep[_col_apr].astype(str).str.strip().str.fullmatch("Rechazado",na=False).sum()) if _col_apr else 0
        _tra_d  = _n_dep - _apr_d - _rec_d
        _monto_d= _df_dep["_monto"].sum()
        _n_prov = _df_dep[_col_prov].nunique() if _col_prov else 0
        _n_dist = _df_dep[_col_dist].nunique() if _col_dist else 0

        st.markdown(f"### 🏔️ {_dep_sel}")

        # KPIs departamento
        k1,k2,k3,k4,k5,k6 = st.columns(6)
        k1.metric("📍 Provincias", _n_prov)
        k2.metric("📋 Total", f"{_n_dep:,}")
        k3.metric("✅ DS-Aprobado", f"{_apr_d:,}", delta=f"{_apr_d/_n_dep*100:.1f}%" if _n_dep else "0%", delta_color="normal")
        k4.metric("❌ Rechazadas", f"{_rec_d:,}", delta=f"{_rec_d/_n_dep*100:.1f}%" if _n_dep else "0%", delta_color="inverse")
        k5.metric("🔄 En trámite", f"{_tra_d:,}")
        k6.metric("🏛️ Distritos", _n_dist)
        st.divider()

        # ── Resumen por PROVINCIA ──────────────────────────────────────────
        if _col_prov:
            _res_prov = _agrupar(_df_dep, _col_prov)
            _res_prov["En_Trámite"] = _res_prov["Total"] - _res_prov["Aprobadas"] - _res_prov["Rechazadas"]
            _res_prov["Tasa_DS_%"]     = (_res_prov["Aprobadas"]/_res_prov["Total"]*100).round(1)
            _res_prov["Monto_M"]    = (_res_prov["Monto_S"]/1e6).round(2)
            _res_prov = _res_prov.sort_values("Total", ascending=False).reset_index(drop=True)

            # Gráfico barras apiladas por provincia
            st.markdown("### 📊 Solicitudes por provincia")
            _fig_p = go.Figure()
            for _v, _l, _c in [("Aprobadas","✅ DS-Aprobado","#1D9E75"),("En_Trámite","🔄 En trámite","#378ADD"),("Rechazadas","❌ Rechazadas","#E24B4A")]:
                _fig_p.add_trace(go.Bar(name=_l, x=_res_prov[_col_prov], y=_res_prov[_v], marker_color=_c,
                    text=_res_prov[_v],textposition="inside",insidetextanchor="middle",textfont=dict(size=10,color="white")))
            _fig_p.update_layout(barmode="stack",height=380,margin=dict(l=0,r=0,t=10,b=80),
                legend=dict(orientation="h",y=1.05,x=0.5,xanchor="center"),
                xaxis=dict(tickangle=-30,tickfont=dict(size=10)),yaxis_title="N°",
                plot_bgcolor="rgba(0,0,0,0)",paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(_fig_p, config={"displayModeBar": False})

            # Tasa + Monto por provincia
            _gp1, _gp2 = st.columns(2)
            with _gp1:
                st.markdown("### 🎯 Tasa aprobación por provincia")
                _rpt = _res_prov.sort_values("Tasa_DS_%", ascending=True)
                _cpt = ["#1D9E75" if t>=30 else "#EF9F27" if t>=20 else "#E24B4A" for t in _rpt["Tasa_DS_%"]]
                _figpt = go.Figure(go.Bar(x=_rpt["Tasa_DS_%"],y=_rpt[_col_prov],orientation="h",marker_color=_cpt,
                    text=[f"{t:.1f}%" for t in _rpt["Tasa_DS_%"]],textposition="outside",textfont=dict(size=9)))
                _figpt.update_layout(height=max(300,22*len(_rpt)),margin=dict(l=0,r=50,t=10,b=10),
                    xaxis=dict(range=[0,max(_rpt["Tasa_DS_%"].max()*1.3,1)],title="%"),yaxis=dict(tickfont=dict(size=9)),
                    plot_bgcolor="rgba(0,0,0,0)",paper_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(_figpt, config={"displayModeBar": False})

            with _gp2:
                st.markdown("### 💰 Monto por provincia (M S/)")
                _rpm = _res_prov[_res_prov["Monto_M"]>0].sort_values("Monto_M",ascending=True)
                _figpm = go.Figure(go.Bar(x=_rpm["Monto_M"],y=_rpm[_col_prov],orientation="h",marker_color="#378ADD",
                    text=[f"S/{m:,.0f}M" for m in _rpm["Monto_M"]],textposition="outside",textfont=dict(size=8)))
                _figpm.update_layout(height=max(300,22*len(_rpm)),margin=dict(l=0,r=70,t=10,b=10),
                    xaxis=dict(title="Millones S/"),yaxis=dict(tickfont=dict(size=9)),
                    plot_bgcolor="rgba(0,0,0,0)",paper_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(_figpm, config={"displayModeBar": False})

            # Guardar para impresión
            _h_p = max(380, 22*len(_res_prov))
            _figs_print = [
                ("📊 Solicitudes por provincia",    _fig_p,  1100, 380),
                ("🎯 Tasa aprobación por provincia", _figpt,   550, max(300,22*len(_rpt))),
                ("💰 Monto por provincia (M S/)",   _figpm,   550, max(300,22*len(_rpm))),
            ]

            # Composición del departamento (tortas)
            st.markdown("### 📁 Composición del departamento")
            _d1, _d2, _d3 = st.columns(3)
            _pie_h = 320
            _pie_margin = dict(l=10, r=10, t=30, b=10)
            _pie_legend = dict(orientation="h", y=-0.15, x=0.5, xanchor="center", font=dict(size=9))

            if _col_proc:
                with _d1:
                    st.markdown("**Por Proceso GRD**")
                    _pc = _df_dep[_col_proc].value_counts().reset_index()
                    _pc.columns = ["Proceso","N"]
                    _pc["Proceso"] = _pc["Proceso"].str[:25]
                    _fp = px.pie(_pc,names="Proceso",values="N",color_discrete_sequence=px.colors.qualitative.Set2)
                    _fp.update_traces(textposition="inside", textinfo="percent+value")
                    _fp.update_layout(height=_pie_h, margin=_pie_margin, legend=_pie_legend, showlegend=True)
                    st.plotly_chart(_fp, config={"displayModeBar": False})
            if _col_int:
                with _d2:
                    st.markdown("**Por Tipo Intervención**")
                    _ic = _df_dep[_col_int].value_counts().head(6).reset_index()
                    _ic.columns = ["Tipo","N"]
                    _ic["Tipo"] = _ic["Tipo"].str[:25]
                    _fi = px.pie(_ic,names="Tipo",values="N",color_discrete_sequence=px.colors.qualitative.Pastel)
                    _fi.update_traces(textposition="inside", textinfo="percent+value")
                    _fi.update_layout(height=_pie_h, margin=_pie_margin, legend=_pie_legend, showlegend=True)
                    st.plotly_chart(_fi, config={"displayModeBar": False})
            if _col_fun:
                with _d3:
                    st.markdown("**Por Función**")
                    _fc = _df_dep[_col_fun].value_counts().head(6).reset_index()
                    _fc.columns = ["Función","N"]
                    _fc["Función"] = _fc["Función"].str[:25]
                    _ff = px.pie(_fc,names="Función",values="N",color_discrete_sequence=px.colors.qualitative.Bold)
                    _ff.update_traces(textposition="inside", textinfo="percent+value")
                    _ff.update_layout(height=_pie_h, margin=_pie_margin, legend=_pie_legend, showlegend=True)
                    st.plotly_chart(_ff, config={"displayModeBar": False})

            # Agregar tortas a lista de impresión
            if _col_proc: _figs_print.append(("📁 Por Proceso GRD",       _fp,  400, _pie_h))
            if _col_int:  _figs_print.append(("📁 Por Tipo Intervención",  _fi,  400, _pie_h))
            if _col_fun:  _figs_print.append(("📁 Por Función",            _ff,  400, _pie_h))

            # Tabla resumen provincias
            st.markdown("### 📋 Tabla resumen por provincia")
            _tbl_prov = _res_prov[[_col_prov,"Total","Aprobadas","Rechazadas","En_Trámite","Tasa_DS_%","Monto_M","Munis"]].copy()
            _tbl_prov.columns = ["Provincia","Total","DS-Aprobado","Rechazadas","En Trámite","Tasa Aprob. %","Monto (M)","Distritos"]
            st.dataframe(_tbl_prov, width='stretch', hide_index=True)

        # ── Todos los distritos del departamento con su provincia ──────────
        st.divider()
        st.markdown(f"### 🏛️ Todos los distritos de {_dep_sel}")
        if _col_ent and _col_dist and _col_prov:
            _dist_resumen = _df_dep.groupby([_col_prov, _col_dist, _col_ent]).agg(
                Total=(_col_nro,"count"),
                Aprobadas=("_ds_aprobado", "sum"),
                Rechazadas=(_col_apr, lambda x: int(x.astype(str).str.strip().str.fullmatch("Rechazado",na=False).sum())),
                Monto=("_monto","sum"),
            ).reset_index()
            _dist_resumen["En Trámite"] = _dist_resumen["Total"] - _dist_resumen["Aprobadas"] - _dist_resumen["Rechazadas"]
            _dist_resumen["Tasa %"]     = (_dist_resumen["Aprobadas"]/_dist_resumen["Total"]*100).round(1)
            _dist_resumen["Monto (M)"]  = (_dist_resumen["Monto"]/1e6).round(2)
            _dist_resumen[_col_ent] = _dist_resumen[_col_ent].str.replace("MUNICIPALIDAD ","").str.replace("DISTRITAL DE ","D. ").str.replace("PROVINCIAL DE ","P. ")
            _dist_resumen = _dist_resumen.sort_values([_col_prov,"Total"],ascending=[True,False]).reset_index(drop=True)
            _tbl_dist = _dist_resumen[[_col_prov,_col_dist,_col_ent,"Total","Aprobadas","Rechazadas","En Trámite","Tasa %","Monto (M)"]].copy()
            _tbl_dist.columns = ["Provincia","Distrito","Municipalidad","Total","DS-Aprobado","Rechazadas","En Trámite","Tasa Aprob. %","Monto (M)"]
            st.dataframe(_tbl_dist, width='stretch', hide_index=True, height=500)

            # Exportar
            csv_dep = _tbl_dist.to_csv(index=False).encode("utf-8-sig")
            st.download_button("⬇️ Descargar tabla (CSV)", data=csv_dep,
                file_name=f"Distritos_{_dep_sel}_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv", key="dl_dist_csv")

    # ── Botón imprimir ────────────────────────────────────────────────────
    st.divider()
    _now_rpt = datetime.now().strftime("%d/%m/%Y %H:%M")

    if _dep_sel == "— Vista Nacional —":
        _tbl_print = _res[[_col_dep,"Total","Aprobadas","Rechazadas","En_Trámite","Tasa_DS_%","Monto_M","Munis"]].copy()
        _tbl_print.columns = ["Departamento","Total","Aprobadas","Rechazadas","En Trámite","Tasa Aprob. %","Monto (M S/)","Municipios"]
        _titulo = "Reporte Nacional FONDES — Todos los Departamentos"
        _kpis_html = f"""
        <div class="grid6">
          <div class="kpi"><div class="val">{_n_deps}</div><div class="lbl">Departamentos</div></div>
          <div class="kpi"><div class="val">{_total_g:,}</div><div class="lbl">Total</div></div>
          <div class="kpi"><div class="val">{_apr_g:,}</div><div class="lbl">DS-Aprobado</div></div>
          <div class="kpi"><div class="val">{_rec_g:,}</div><div class="lbl">Rechazadas</div></div>
          <div class="kpi"><div class="val">{_tra_g:,}</div><div class="lbl">En trámite</div></div>
          <div class="kpi"><div class="val">S/ {_monto_g/1e9:.2f}B</div><div class="lbl">Monto total</div></div>
        </div>"""
        _sec_title = "Resumen por Departamento"
    else:
        if _col_prov:
            _tbl_print = _res_prov[[_col_prov,"Total","Aprobadas","Rechazadas","En_Trámite","Tasa_DS_%","Monto_M","Munis"]].copy()
            _tbl_print.columns = ["Provincia","Total","Aprobadas","Rechazadas","En Trámite","Tasa Aprob. %","Monto (M S/)","Distritos"]
        else:
            _tbl_print = pd.DataFrame()
        _titulo = f"Reporte FONDES — {_dep_sel}"
        _kpis_html = f"""
        <div class="grid6">
          <div class="kpi"><div class="val">{_n_prov}</div><div class="lbl">Provincias</div></div>
          <div class="kpi"><div class="val">{_n_dep:,}</div><div class="lbl">Total</div></div>
          <div class="kpi"><div class="val">{_apr_d:,}</div><div class="lbl">DS-Aprobado</div></div>
          <div class="kpi"><div class="val">{_rec_d:,}</div><div class="lbl">Rechazadas</div></div>
          <div class="kpi"><div class="val">{_tra_d:,}</div><div class="lbl">En trámite</div></div>
          <div class="kpi"><div class="val">{_n_dist}</div><div class="lbl">Distritos</div></div>
        </div>"""
        _sec_title = "Resumen por Provincia"

    _ths_p = "".join(f"<th>{c}</th>" for c in _tbl_print.columns)
    _rows_p = "".join(
        "<tr>" + "".join(f"<td>{v}</td>" for v in r.values) + "</tr>"
        for _, r in _tbl_print.iterrows()
    )

    # Tabla de distritos
    _dist_html = ""
    if _dep_sel != "— Vista Nacional —" and _col_ent and _col_dist and _col_prov:
        _ths_d2 = "".join(f"<th>{c}</th>" for c in _tbl_dist.columns)
        _rows_d2 = "".join(
            "<tr>" + "".join(f"<td>{v}</td>" for v in r.values) + "</tr>"
            for _, r in _tbl_dist.iterrows()
        )
        _dist_html = f"""
        <h2>🏛️ Todos los distritos de {_dep_sel}</h2>
        <table><thead><tr>{_ths_d2}</tr></thead><tbody>{_rows_d2}</tbody></table>"""

    # ── Botón Imprimir — convierte figuras a PNG con kaleido (falla graceful si no está) ──
    import base64 as _b64mod, io as _io

    def _fig_to_png_b64(fig, w, h):
        """Convierte figura Plotly a PNG base64. Requiere kaleido."""
        import copy as _cp
        f2 = _cp.deepcopy(fig)
        f2.update_layout(
            paper_bgcolor="#ffffff",
            plot_bgcolor="#ffffff",
            width=w, height=h,
            margin=dict(l=220, r=80, t=40, b=40),
        )
        import plotly.io as _pio
        img = _pio.to_image(f2, format="png", width=w, height=h, scale=1.5)
        return _b64mod.b64encode(img).decode()

    def _tabla_html(df_t):
        ths = "".join(f"<th>{c}</th>" for c in df_t.columns)
        rows = "".join(
            "<tr>" + "".join(f"<td>{v}</td>" for v in r.values) + "</tr>"
            for _, r in df_t.iterrows()
        )
        return f"<table><thead><tr>{ths}</tr></thead><tbody>{rows}</tbody></table>"

    try:
        # Intentar con kaleido
        _imgs_html = ""
        for _tg, _fg, _wg, _hg in _figs_print:
            _b64 = _fig_to_png_b64(_fg, 1400, _hg)
            _imgs_html += (
                f'<h2>{_tg}</h2>'
                f'<img src="data:image/png;base64,{_b64}" '
                f'style="width:100%;max-width:1400px;display:block;margin-bottom:16px">'
            )

        _now_rpt_p = _now_rpt
        _html_print = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<title>{_titulo}</title>
<style>
  @page {{size:A4 landscape;margin:1cm}}
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:Arial,sans-serif;font-size:10px;color:#222;background:#fff;padding:12px}}
  .toolbar{{display:flex;gap:10px;margin-bottom:12px;padding:8px;
            background:#f0f4f8;border-radius:6px}}
  .btn{{padding:8px 18px;border:none;border-radius:4px;font-weight:bold;
        cursor:pointer;font-size:12px}}
  .btn-print{{background:#003366;color:#fff}}
  .btn-close{{background:#c62828;color:#fff}}
  .hdr{{display:flex;justify-content:space-between;border-bottom:2px solid #003366;
        padding-bottom:8px;margin-bottom:10px}}
  .hdr h1{{font-size:13px;color:#003366}}
  .grid6{{display:grid;grid-template-columns:repeat(6,1fr);gap:6px;margin:8px 0 12px}}
  .kpi{{border:1px solid #ddd;border-radius:4px;padding:6px;text-align:center}}
  .kpi .val{{font-size:14px;font-weight:bold;color:#003366;display:block}}
  .kpi .lbl{{font-size:8px;color:#666;margin-top:2px;display:block}}
  h2{{font-size:11px;color:#003366;border-bottom:1px solid #ccc;
      margin:12px 0 6px;padding-bottom:3px}}
  img{{page-break-inside:avoid}}
  table{{width:100%;border-collapse:collapse;font-size:8px;margin-bottom:12px}}
  th{{background:#003366;color:white;padding:3px 5px;text-align:left}}
  td{{padding:2px 5px;border-bottom:1px solid #eee}}
  tr:nth-child(even){{background:#f8f9fa}}
  .footer{{margin-top:12px;font-size:8px;color:#888;text-align:center;
           border-top:1px solid #ddd;padding-top:6px}}
  @media print{{.toolbar{{display:none}}}}
</style></head><body>
<div class="toolbar">
  <button class="btn btn-print" onclick="window.print()">🖨️ Imprimir / PDF</button>
  <button class="btn btn-close" onclick="window.close()">✕ Cerrar</button>
</div>
<div class="hdr">
  <div>
    <h1>🗺️ {_titulo}</h1>
    <div style="font-size:9px;color:#555">FONDES - INDECI · Colaboración de Hector JHON T.</div>
  </div>
  <div style="font-size:9px;color:#555;text-align:right">Generado: {_now_rpt_p}</div>
</div>
{_kpis_html}
{_imgs_html}
<h2>📋 {_sec_title}</h2>
{_tabla_html(_tbl_print)}
{_dist_html}
<div class="footer">Panel de Atención a Alcaldes · Colaboración de Hector JHON T. · {_now_rpt_p}</div>
</body></html>"""

        _b64_final = _b64mod.b64encode(_html_print.encode("utf-8")).decode()
        st.components.v1.html(f"""
        <style>
          .bp{{background:#003366;color:white;border:none;border-radius:6px;
              padding:10px 24px;font-size:14px;cursor:pointer;font-family:Arial}}
          .bp:hover{{background:#00509e}}
        </style>
        <script>
        function abrir() {{
          var b = atob('{_b64_final}');
          var a = new Uint8Array(b.length);
          for(var i=0;i<b.length;i++) a[i]=b.charCodeAt(i);
          var url = URL.createObjectURL(new Blob([a],{{type:'text/html;charset=utf-8'}}));
          window.open(url,'_blank');
        }}
        </script>
        <button class="bp" onclick="abrir()">🖨️ Imprimir / Guardar como PDF</button>
        """, height=55)

    except Exception as _e_kaleido:
        # Kaleido no disponible → instrucciones de instalación
        st.warning(
            f"⚠️ Para usar el botón de impresión instala kaleido: "
            f"`pip install kaleido` y reinicia la app.\n\nError: {_e_kaleido}",
            icon="⚠️"
        )
