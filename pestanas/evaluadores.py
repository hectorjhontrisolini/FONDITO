"""
FONDES - INDECI | Panel de evaluadores
Vista de carga de trabajo y estado de evaluaciones.
"""

import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from utils import buscar_col
from config import _COLS_FLUJO


def _panel_evaluadores(sol_df, perfil, compact=False):
    """Panel de carga por evaluador. compact=True para widget en dashboard."""
    PLAZO_DIAS = 30  # días límite referencial para evaluación

    col_eval    = buscar_col(sol_df, ["Evaluador"])
    col_eval_st = buscar_col(sol_df, ["Evaluador ST-EN VERIFICACIÓN"])
    col_apr     = buscar_col(sol_df, ["Aprobado/Rechazado"])
    col_ds      = buscar_col(sol_df, ["Fecha DS Transferencia Presupuestales"])
    col_ind_en  = buscar_col(sol_df, ["Fecha INDECI-EN EVALUACIÓN"])
    col_cen_en  = buscar_col(sol_df, ["Fecha CENEPRED-EN EVALUACIÓN"])
    col_st_pend = buscar_col(sol_df, ["Fecha ST-PENDIENTE ASIGNAR VERIFICADOR"])
    col_nro     = buscar_col(sol_df, ["Nro Solicitud"])
    col_ent     = buscar_col(sol_df, ["Entidad"])
    col_tipo    = buscar_col(sol_df, ["Tipo Solicitud", "Tipo de Solicitud"])
    col_dep     = buscar_col(sol_df, ["DEPARTAMENTO"])
    col_prov    = buscar_col(sol_df, ["PROVINCIA"])
    col_proc    = buscar_col(sol_df, ["Proceso GRD"])

    hoy = pd.Timestamp.now()

    def _clean(s):
        return str(s).strip() if pd.notna(s) else ""

    # ── Solicitudes en evaluación INDECI/CENEPRED ─────────────────────────
    if col_ind_en or col_cen_en:
        mask_ind = pd.to_datetime(sol_df[col_ind_en], dayfirst=True, errors="coerce").notna() if col_ind_en else pd.Series(False, index=sol_df.index)
        mask_cen = pd.to_datetime(sol_df[col_cen_en], dayfirst=True, errors="coerce").notna() if col_cen_en else pd.Series(False, index=sol_df.index)
        mask_no_ds   = pd.to_datetime(sol_df[col_ds], dayfirst=True, errors="coerce").isna() if col_ds else pd.Series(True, index=sol_df.index)
        mask_no_rech = ~sol_df[col_apr].astype(str).str.strip().str.fullmatch("Rechazado", na=False) if col_apr else pd.Series(True, index=sol_df.index)
        en_eval = sol_df[(mask_ind | mask_cen) & mask_no_ds & mask_no_rech].copy()

        # Fecha de asignación = la más antigua entre INDECI/CENEPRED EN EVALUACIÓN
        if col_ind_en and col_cen_en:
            _fi = pd.to_datetime(en_eval[col_ind_en], dayfirst=True, errors="coerce")
            _fc = pd.to_datetime(en_eval[col_cen_en], dayfirst=True, errors="coerce")
            en_eval["_fecha_asig"] = _fi.combine_first(_fc)
        elif col_ind_en:
            en_eval["_fecha_asig"] = pd.to_datetime(en_eval[col_ind_en], dayfirst=True, errors="coerce")
        else:
            en_eval["_fecha_asig"] = pd.to_datetime(en_eval[col_cen_en], dayfirst=True, errors="coerce")

        en_eval["_dias"]  = (hoy - en_eval["_fecha_asig"]).dt.days.fillna(0).astype(int)
        en_eval["_org"]   = "CENEPRED"
        if col_ind_en:
            en_eval.loc[pd.to_datetime(en_eval[col_ind_en], dayfirst=True, errors="coerce").notna(), "_org"] = "INDECI"
        en_eval["_eval"]  = en_eval[col_eval].apply(_clean) if col_eval else "Sin asignar"
        en_eval["_eval"]  = en_eval["_eval"].replace("", "Sin asignar")

        n_total  = len(en_eval)
        n_sin    = int((en_eval["_eval"] == "Sin asignar").sum())
        n_venc   = int((en_eval["_dias"] > PLAZO_DIAS).sum())
        n_prox   = int(((en_eval["_dias"] >= PLAZO_DIAS - 5) & (en_eval["_dias"] <= PLAZO_DIAS)).sum())
        n_plazo  = n_total - n_venc - n_prox

        # ── Resumen KPIs ──────────────────────────────────────────────────
        if not compact:
            st.markdown("### 👤 Carga de trabajo — Evaluadores INDECI / CENEPRED")
        else:
            st.markdown("#### 👤 Evaluadores en evaluación activa")

        k1,k2,k3,k4 = st.columns(4)
        k1.metric("📋 Total asignadas",     f"{n_total:,}")
        k2.metric("✅ En plazo",            f"{n_plazo:,}", delta=f"≤{PLAZO_DIAS} días", delta_color="normal")
        k3.metric("⚠️ Próx. a vencer",      f"{n_prox:,}",  delta="≤5 días",   delta_color="off")
        k4.metric("🔴 Vencidas",           f"{n_venc:,}",  delta=f">{PLAZO_DIAS} días", delta_color="inverse")

        if n_sin > 0:
            st.warning(f"⚠️ {n_sin} solicitud(es) **sin asignar** evaluador.")

        # ── Tarjetas por evaluador ─────────────────────────────────────────
        eval_stats = en_eval.groupby("_eval").agg(
            Total    =("_dias","count"),
            Vencidos =("_dias", lambda x: (x > PLAZO_DIAS).sum()),
            Proximos =("_dias", lambda x: ((x >= PLAZO_DIAS-5) & (x <= PLAZO_DIAS)).sum()),
            Dias_prom=("_dias","mean"),
        ).reset_index().sort_values("Total", ascending=False)
        eval_stats = eval_stats[eval_stats["_eval"] != "Sin asignar"]

        max_total = eval_stats["Total"].max() if len(eval_stats) > 0 else 1

        if not compact:
            st.divider()
            st.markdown("#### 📊 Carga por evaluador")
            # Filtro de evaluador
            _evals_lista = ["Todos"] + eval_stats["_eval"].tolist()
            _eval_sel = st.selectbox("Filtrar evaluador", _evals_lista, key="eval_sel_tab")
        else:
            _eval_sel = "Todos"

        # Mostrar tarjetas
        n_cols = 3 if not compact else 4
        cols_tarj = st.columns(n_cols)
        for i, row in eval_stats.iterrows():
            nombre = row["_eval"]
            if _eval_sel != "Todos" and nombre != _eval_sel:
                continue
            col = cols_tarj[i % n_cols]
            pct  = int(row["Total"] / max_total * 100)
            # Color según carga
            if row["Vencidos"] > row["Total"] * 0.5:
                bar_color = "#E24B4A"
                estado = "🔴 Alta carga"
            elif row["Vencidos"] > 0:
                bar_color = "#EF9F27"
                estado = "🟡 Atención"
            else:
                bar_color = "#1D9E75"
                estado = "🟢 En plazo"

            # Nombre corto
            partes = nombre.split()
            nombre_corto = f"{partes[-2]} {partes[-1]}" if len(partes) >= 2 else nombre

            col.markdown(f"""
            <div style="border:1px solid #ddd;border-radius:10px;padding:12px;margin-bottom:10px;background:var(--color-background-secondary)">
              <div style="font-size:12px;font-weight:600;color:var(--color-text-primary);margin-bottom:2px">👤 {nombre_corto}</div>
              <div style="font-size:10px;color:var(--color-text-secondary);margin-bottom:8px">{estado}</div>
              <div style="background:#eee;border-radius:4px;height:6px;margin-bottom:8px">
                <div style="background:{bar_color};width:{pct}%;height:6px;border-radius:4px"></div>
              </div>
              <div style="display:flex;justify-content:space-between;font-size:11px">
                <span><b>{row['Total']}</b> total</span>
                <span style="color:#E24B4A"><b>{row['Vencidos']}</b> venc.</span>
                <span style="color:#EF9F27"><b>{row['Proximos']}</b> prox.</span>
                <span style="color:#555">{row['Dias_prom']:.0f}d prom.</span>
              </div>
            </div>""", unsafe_allow_html=True)

        # ── Tabla detallada (solo en pestaña completa) ────────────────────
        if not compact:
            st.divider()
            st.markdown("#### 📋 Solicitudes en evaluación")

            # Filtros
            f1, f2, f3 = st.columns(3)
            with f1:
                _evals_f = ["Todos"] + sorted(en_eval["_eval"].unique().tolist())
                _ef = st.selectbox("Evaluador", _evals_f, key="eval_tbl_eval")
            with f2:
                _orgs_f = ["Todos", "INDECI", "CENEPRED"]
                _of = st.selectbox("Organismo", _orgs_f, key="eval_tbl_org")
            with f3:
                _estado_f = st.selectbox("Estado", ["Todos","🔴 Vencidas","⚠️ Próx. a vencer","✅ En plazo"], key="eval_tbl_est")

            _df_tbl = en_eval.copy()
            if _ef != "Todos":
                _df_tbl = _df_tbl[_df_tbl["_eval"] == _ef]
            if _of != "Todos":
                _df_tbl = _df_tbl[_df_tbl["_org"] == _of]
            if _estado_f == "🔴 Vencidas":
                _df_tbl = _df_tbl[_df_tbl["_dias"] > PLAZO_DIAS]
            elif _estado_f == "⚠️ Próx. a vencer":
                _df_tbl = _df_tbl[(_df_tbl["_dias"] >= PLAZO_DIAS-5) & (_df_tbl["_dias"] <= PLAZO_DIAS)]
            elif _estado_f == "✅ En plazo":
                _df_tbl = _df_tbl[_df_tbl["_dias"] < PLAZO_DIAS-5]

            _df_tbl = _df_tbl.sort_values("_dias", ascending=False)

            # Construir tabla
            _t = {}
            if col_nro:  _t["N° Sol."]     = _df_tbl[col_nro]
            if col_ent:  _t["Municipalidad"] = _df_tbl[col_ent].astype(str).str.replace(r"(?i)^municipalidad\s*","",regex=True).str.strip()
            if col_dep:  _t["Departamento"]  = _df_tbl[col_dep]
            if col_tipo: _t["Tipo"]          = _df_tbl[col_tipo]
            _t["Organismo"]   = _df_tbl["_org"]
            _t["Evaluador"]   = _df_tbl["_eval"].apply(lambda n: " ".join(n.split()[-2:]) if len(n.split())>=2 else n)
            _t["Fecha asig."] = _df_tbl["_fecha_asig"].dt.strftime("%d/%m/%Y")
            _t["Días"]        = _df_tbl["_dias"]

            _tbl_ev = pd.DataFrame(_t).reset_index(drop=True)

            def _color_dias(row):
                d = row.get("Días", 0)
                try: d = int(d)
                except: return [""] * len(row)
                if d > PLAZO_DIAS:
                    return ["background-color:#ff4d4d;color:#fff"] * len(row)
                elif d >= PLAZO_DIAS - 5:
                    return ["background-color:#ffc107;color:#222"] * len(row)
                return [""] * len(row)

            st.caption(f"{len(_tbl_ev):,} solicitudes · 🔴 >{PLAZO_DIAS} días · 🟡 ≤5 días para vencer")
            try:
                st.dataframe(_tbl_ev.style.apply(_color_dias, axis=1),
                             width='stretch', hide_index=True, height=450)
            except Exception:
                st.dataframe(_tbl_ev, width='stretch', hide_index=True, height=450)

        # ── ST-FONDES evaluadores ─────────────────────────────────────────
        if not compact and col_st_pend and col_eval_st:
            mask_st = pd.to_datetime(sol_df[col_st_pend], dayfirst=True, errors="coerce").notna()
            mask_no_ds2   = pd.to_datetime(sol_df[col_ds], dayfirst=True, errors="coerce").isna() if col_ds else pd.Series(True, index=sol_df.index)
            mask_no_rech2 = ~sol_df[col_apr].astype(str).str.strip().str.fullmatch("Rechazado", na=False) if col_apr else pd.Series(True, index=sol_df.index)
            en_st = sol_df[mask_st & mask_no_ds2 & mask_no_rech2].copy()
            en_st["_eval_st"] = en_st[col_eval_st].apply(_clean).replace("", "Sin asignar")

            st.divider()
            st.markdown("#### 🏢 ST-FONDES — Carga por verificador")
            _st_stats = en_st.groupby("_eval_st").agg(
                Total=("_eval_st","count")
            ).reset_index().sort_values("Total", ascending=False)

            _sc1, _sc2, _sc3 = st.columns(3)
            for i, row in _st_stats.iterrows():
                col_st_t = [_sc1, _sc2, _sc3][i % 3]
                pct_st = int(row["Total"] / _st_stats["Total"].max() * 100) if _st_stats["Total"].max() > 0 else 0
                nombre_st = row["_eval_st"]
                partes_st = nombre_st.split()
                nombre_corto_st = f"{partes_st[-2]} {partes_st[-1]}" if len(partes_st) >= 2 else nombre_st
                col_st_t.markdown(f"""
                <div style="border:1px solid #ddd;border-radius:10px;padding:12px;margin-bottom:10px;background:var(--color-background-secondary)">
                  <div style="font-size:12px;font-weight:600;color:var(--color-text-primary);margin-bottom:6px">🏢 {nombre_corto_st}</div>
                  <div style="background:#eee;border-radius:4px;height:6px;margin-bottom:6px">
                    <div style="background:#378ADD;width:{pct_st}%;height:6px;border-radius:4px"></div>
                  </div>
                  <div style="font-size:12px"><b>{row['Total']}</b> solicitudes</div>
                </div>""", unsafe_allow_html=True)
