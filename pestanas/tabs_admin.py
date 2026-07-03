"""
FONDES - INDECI | Pestañas de administración
Tab Admin: Gestión de usuarios
Tab 9: Panel de evaluadores
"""

import pandas as pd
import streamlit as st
from config import TABS_DISPONIBLES, PERFILES_DISPONIBLES, SUPER_ADMIN
from datos import _cargar_usuarios, _guardar_usuarios
from pestanas.evaluadores import _panel_evaluadores


def render_tab_admin(ctx):
    """Tab Admin: Gestión de usuarios."""
    _perfil = ctx["perfil"]

    st.markdown("## ⚙️ Gestión de Usuarios")
    _usuarios_data = _cargar_usuarios()

    sub_gest, sub_nuevo = st.tabs(["👥 Usuarios existentes", "➕ Crear usuario"])

    # ── Sub 1: Tabla de gestión ───────────────────────────────────────
    with sub_gest:
        st.markdown("### Usuarios registrados")
        st.caption("Activa/desactiva pestañas y usuarios. Los cambios se guardan automáticamente.")

        if not _usuarios_data:
            st.info("No hay usuarios registrados aún.")
        else:
            for _uname, _udata in _usuarios_data.items():
                with st.expander(
                    f"{'🟢' if _udata.get('activo',True) else '🔴'} **{_uname}** — {_udata.get('nombre','')} ({_udata.get('perfil','')})",
                    expanded=False
                ):
                    _col_u1, _col_u2, _col_u3 = st.columns([2, 1, 1])
                    with _col_u1:
                        _nuevo_nombre = st.text_input("Nombre", value=_udata.get("nombre",""), key=f"nombre_{_uname}")
                    with _col_u2:
                        _nuevo_perfil = st.selectbox("Perfil", PERFILES_DISPONIBLES,
                            index=PERFILES_DISPONIBLES.index(_udata.get("perfil","FONDES")) if _udata.get("perfil") in PERFILES_DISPONIBLES else 0,
                            key=f"perfil_{_uname}")
                    with _col_u3:
                        _activo = st.toggle("Activo", value=_udata.get("activo", True), key=f"activo_{_uname}")

                    st.markdown("**Pestañas habilitadas:**")
                    _tabs_actuales = _udata.get("tabs", TABS_DISPONIBLES.copy())
                    _tabs_sel = {}

                    # Cuadro de doble entrada: pestañas como checkboxes en 3 columnas
                    _tcols = st.columns(3)
                    for _ti, _tname in enumerate(TABS_DISPONIBLES):
                        _checked = _tname in _tabs_actuales
                        _tabs_sel[_tname] = _tcols[_ti % 3].checkbox(
                            _tname, value=_checked, key=f"tab_{_uname}_{_ti}"
                        )

                    _col_save, _col_pwd, _col_del = st.columns([1, 1, 1])
                    with _col_save:
                        if st.button("💾 Guardar cambios", key=f"save_{_uname}", type="primary"):
                            _usuarios_data[_uname]["nombre"]  = _nuevo_nombre
                            _usuarios_data[_uname]["perfil"]  = _nuevo_perfil
                            _usuarios_data[_uname]["activo"]  = _activo
                            _usuarios_data[_uname]["tabs"]    = [t for t,v in _tabs_sel.items() if v]
                            if _guardar_usuarios(_usuarios_data):
                                st.success(f"✅ Usuario **{_uname}** actualizado.")
                                st.rerun()

                    with _col_pwd:
                        with st.popover("🔑 Cambiar contraseña"):
                            _new_pwd = st.text_input("Nueva contraseña", type="password", key=f"pwd_{_uname}")
                            if st.button("Guardar contraseña", key=f"savepwd_{_uname}"):
                                if len(_new_pwd) >= 6:
                                    _usuarios_data[_uname]["password"] = _new_pwd
                                    _guardar_usuarios(_usuarios_data)
                                    st.success("✅ Contraseña actualizada.")
                                else:
                                    st.error("Mínimo 6 caracteres.")

                    with _col_del:
                        with st.popover("🗑️ Eliminar usuario"):
                            st.warning(f"¿Eliminar **{_uname}**? Esto es permanente.")
                            if st.button("Confirmar eliminación", key=f"del_{_uname}", type="primary"):
                                del _usuarios_data[_uname]
                                _guardar_usuarios(_usuarios_data)
                                st.success(f"Usuario **{_uname}** eliminado.")
                                st.rerun()

    # ── Sub 2: Crear usuario nuevo ────────────────────────────────────
    with sub_nuevo:
        st.markdown("### Crear nuevo usuario")
        with st.form("form_nuevo_usuario", clear_on_submit=True):
            _cn1, _cn2 = st.columns(2)
            with _cn1:
                _nu_user   = st.text_input("👤 Usuario (login)*", placeholder="ej: jperez").strip().lower()
                _nu_nombre = st.text_input("📛 Nombre completo*", placeholder="ej: Juan Pérez")
                _nu_perfil = st.selectbox("🏷️ Perfil*", PERFILES_DISPONIBLES)
            with _cn2:
                _nu_pwd    = st.text_input("🔒 Contraseña*", type="password")
                _nu_pwd2   = st.text_input("🔒 Confirmar contraseña*", type="password")
                _nu_activo = st.toggle("Activo desde el inicio", value=True)

            st.markdown("**Pestañas habilitadas para este usuario:**")
            _nu_tcols = st.columns(3)
            _nu_tabs  = {}
            for _ti, _tname in enumerate(TABS_DISPONIBLES):
                _nu_tabs[_tname] = _nu_tcols[_ti % 3].checkbox(_tname, value=True, key=f"nu_tab_{_ti}")

            _submitted_nu = st.form_submit_button("➕ Crear usuario", type="primary", use_container_width=True)

        if _submitted_nu:
            if not _nu_user:
                st.error("El usuario no puede estar vacío.")
            elif _nu_user in _usuarios_data or _nu_user == SUPER_ADMIN["usuario"]:
                st.error(f"El usuario **{_nu_user}** ya existe.")
            elif len(_nu_pwd) < 6:
                st.error("La contraseña debe tener al menos 6 caracteres.")
            elif _nu_pwd != _nu_pwd2:
                st.error("Las contraseñas no coinciden.")
            elif not _nu_nombre:
                st.error("El nombre completo es obligatorio.")
            else:
                _usuarios_data[_nu_user] = {
                    "password": _nu_pwd,
                    "perfil":   _nu_perfil,
                    "nombre":   _nu_nombre,
                    "activo":   _nu_activo,
                    "tabs":     [t for t, v in _nu_tabs.items() if v],
                }
                if _guardar_usuarios(_usuarios_data):
                    st.success(f"✅ Usuario **{_nu_user}** creado correctamente.")
                    st.rerun()
                else:
                    st.error("Error al guardar. Verifica permisos de escritura.")



def render_tab9(ctx):
    """Tab 9: Panel de evaluadores."""
    sol_df = ctx["sol_df"]
    _perfil = ctx["perfil"]

    st.markdown("## 👤 Panel de Evaluadores")
    st.caption(f"Carga de trabajo y estado de evaluaciones · Perfil: {_perfil}")
    try:
        _panel_evaluadores(sol_df, _perfil, compact=False)
    except Exception as _e_tab9:
        st.error(f"❌ Error: {_e_tab9}")
        import traceback
        st.code(traceback.format_exc())
