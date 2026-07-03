"""
FONDES - INDECI | Configuración centralizada (VERSIÓN DEMO)
Todas las constantes, rutas, definición de pestañas y mapas de estado.

Esta es una versión de DEMOSTRACIÓN con datos 100% sintéticos.
No contiene información real de personas, municipalidades ni del Estado.
"""

import os
from pathlib import Path

# ── Rutas base ────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent

if "OneDrive" in str(BASE_DIR):
    LOCAL_WRITE_DIR = Path(os.path.expanduser("~")) / ".fondes_demo_local"
    LOCAL_WRITE_DIR.mkdir(parents=True, exist_ok=True)
else:
    LOCAL_WRITE_DIR = BASE_DIR

_candidatos_usr = ["T_usuarios.xlsx", "usuarios.xlsx"]
ARCHIVO_USUARIOS = next(
    (BASE_DIR / f for f in _candidatos_usr if (BASE_DIR / f).exists()),
    BASE_DIR / "T_usuarios.xlsx"
)

_candidatos_bit = ["T_Bitacora_Atenciones.xlsx", "Bitacora_Atenciones.xlsx"]
ARCHIVO_BITACORA = next(
    (LOCAL_WRITE_DIR / f for f in _candidatos_bit if (LOCAL_WRITE_DIR / f).exists()),
    LOCAL_WRITE_DIR / "T_Bitacora_Atenciones.xlsx"
)
ARCHIVO_TIPOS    = LOCAL_WRITE_DIR / "tipos_consulta.json"
ARCHIVO_NOTAS    = LOCAL_WRITE_DIR / "Notas_Solicitudes.json"

# ── Equipo (nombres ficticios) ──────────────────────────────────────────────
OPERADORES = [
    "Operador Demo 1", "Operador Demo 2", "Operador Demo 3", "Operador Demo 4",
]

TIPOS_DEFAULT = ["Estado de Expediente", "Plazos", "Requisitos", "DEE", "Otros"]

# ── Infografías (deshabilitadas en la demo) ─────────────────────────────────
INFOGRAFIAS = {}

# ── Flujo de estados (orden descendente: más avanzado → menos avanzado) ───────
_COLS_FLUJO = [
    ("DS Transferencia Presupuestales",        "Fecha DS Transferencia Presupuestales"),
    ("EN PRIORIZACIÓN DE ACTA",                "Fecha EN PRIORIZACIÓN DE ACTA"),
    ("ST-EXPEDIENTE CALIFICADO",               "Fecha ST-EXPEDIENTE CALIFICADO"),
    ("ST-SOLICITUD PARA EVALUAR SUBSANACIÓN",  "Fecha ST-SOLICITUD PARA EVALUAR SUBSANACIÓN"),
    ("PLIEGO-SOLICITUD EN SUBSANACIÓN",        "Fecha PLIEGO-SOLICITUD EN SUBSANACIÓN"),
    ("PLIEGO-SOLICITUD DESAPROBADO",           "Fecha PLIEGO-SOLICITUD DESAPROBADO"),
    ("ST-SOLICITUD OBS PARA NOTIFICAR",        "Fecha ST-SOLICITUD OBS PARA NOTIFICAR"),
    ("CENEPRED-OBSERVADO",                     "Fecha CENEPRED-OBSERVADO"),
    ("INDECI-OBSERVADO",                       "Fecha INDECI-OBSERVADO"),
    ("CENEPRED-EVALUADO",                      "Fecha CENEPRED-EVALUADO"),
    ("INDECI-EVALUADO",                        "Fecha INDECI-EVALUADO"),
    ("CENEPRED-EN EVALUACIÓN",                 "Fecha CENEPRED-EN EVALUACIÓN"),
    ("INDECI-EN EVALUACIÓN",                   "Fecha INDECI-EN EVALUACIÓN"),
    ("CENEPRED-PENDIENTE DE EVALUACIÓN",       "Fecha CENEPRED-PENDIENTE DE EVALUACIÓN"),
    ("INDECI-PENDIENTE DE EVALUACIÓN",         "Fecha INDECI-PENDIENTE DE EVALUACIÓN"),
    ("PLIEGO-SOLICITUD RECHAZADO",             "Fecha PLIEGO-SOLICITUD RECHAZADO"),
    ("ST-VERIFICADO",                          "Fecha ST-VERIFICADO"),
    ("ST-EN VERIFICACIÓN",                     "Fecha ST-EN VERIFICACIÓN"),
    ("ST-PENDIENTE ASIGNAR VERIFICADOR",       "Fecha ST-PENDIENTE ASIGNAR VERIFICADOR"),
    ("PLIEGO-PENDIENTE ENVIAR A ST",           "Fecha PLIEGO-PENDIENTE ENVIAR A ST"),
    ("PLIEGO-EN ELABORACIÓN",                  "Fecha PLIEGO-EN ELABORACION"),
    ("INGRESO AL MÓDULO FONDES",               "Fecha Ingreso Modulo FONDES(Creación)"),
]

# ── Encabezados y mapas del Reporte General ───────────────────────────────────
_IMP_COL_H = "Estado situacional actual (aprobadas/en evaluación/desestimadas o rechazadas)"
_IMP_COL_I = "De ser el caso, indicar motivo de desestimación u observación o rechazo"

_IMP_MAPA_ESTADO = {
    "DS Transferencia Presupuestales":        ("Aprobada (transferencia DS)",          False),
    "EN PRIORIZACIÓN DE ACTA":                ("Aprobada (en priorización de acta)",   False),
    "ST-EXPEDIENTE CALIFICADO":               ("Aprobada (expediente calificado)",     False),
    "ST-SOLICITUD PARA EVALUAR SUBSANACIÓN":  ("En evaluación (subsanación)",          False),
    "PLIEGO-SOLICITUD EN SUBSANACIÓN":        ("En subsanación",                       True),
    "PLIEGO-SOLICITUD DESAPROBADO":           ("Desestimada / Desaprobada",            True),
    "ST-SOLICITUD OBS PARA NOTIFICAR":        ("Observada",                            True),
    "CENEPRED-OBSERVADO":                     ("Observada (CENEPRED)",                 True),
    "INDECI-OBSERVADO":                       ("Observada (INDECI)",                   True),
    "CENEPRED-EVALUADO":                      ("En evaluación (evaluado CENEPRED)",    False),
    "INDECI-EVALUADO":                        ("En evaluación (evaluado INDECI)",      False),
    "CENEPRED-EN EVALUACIÓN":                 ("En evaluación (CENEPRED)",             False),
    "INDECI-EN EVALUACIÓN":                   ("En evaluación (INDECI)",               False),
    "CENEPRED-PENDIENTE DE EVALUACIÓN":       ("En evaluación (pendiente CENEPRED)",   False),
    "INDECI-PENDIENTE DE EVALUACIÓN":         ("En evaluación (pendiente INDECI)",     False),
    "PLIEGO-SOLICITUD RECHAZADO":             ("Rechazada",                            True),
    "ST-VERIFICADO":                          ("En evaluación (verificado)",           False),
    "ST-EN VERIFICACIÓN":                     ("En verificación",                      False),
    "ST-PENDIENTE ASIGNAR VERIFICADOR":       ("En verificación (pendiente asignar)",  False),
    "PLIEGO-PENDIENTE ENVIAR A ST":           ("En trámite (pendiente enviar a ST)",   False),
    "PLIEGO-EN ELABORACIÓN":                  ("En elaboración",                       False),
    "INGRESO AL MÓDULO FONDES":               ("Ingresada al módulo FONDES",           False),
    "—":                                      ("Sin información de avance",            False),
}

# ── Constantes del Reporte DIREH ──────────────────────────────────────────────
_COL_DERIV = "Fecha INDECI-PENDIENTE DE EVALUACIÓN"
_COL_EVALU = "Fecha INDECI-EVALUADO"
_COL_OBSER = "Fecha INDECI-OBSERVADO"

_DIREH_ETIQUETA = {
    "Fecha INDECI-EVALUADO":  "INDECI-EVALUADO",
    "Fecha INDECI-OBSERVADO": "INDECI-OBSERVADO",
}

# ── Pestañas y perfiles ───────────────────────────────────────────────────────
TABS_DISPONIBLES = [
    "📋 Ficha Técnica",
    "🏛️ Solicitudes de la Entidad",
    "📚 Historial",
    "🔍 Consulta DEE",
    "📊 Estadísticas",
    "🤝 Asistencias",
    "🔭 Ficha 360°",
    "🗺️ Reporte por Departamento",
    "👤 Evaluadores",
]

PERFILES_DISPONIBLES = ["FONDES", "REHABILITACIÓN", "ADMIN"]

# Credenciales DE DEMOSTRACIÓN — visibles a propósito en la pantalla de login.
# No representan ni dan acceso a ningún sistema real.
SUPER_ADMIN = {"usuario": "demo", "password": "demo2026", "perfil": "ADMIN"}
USUARIOS_DEFAULT = {
    "fondes": {"password": "demo2026", "perfil": "FONDES",
               "nombre": "Equipo FONDES (Demo)", "activo": True,
               "tabs": "|".join(TABS_DISPONIBLES)},
    "rehab":  {"password": "demo2026", "perfil": "REHABILITACIÓN",
               "nombre": "Equipo Rehabilitación (Demo)", "activo": True,
               "tabs": "|".join(TABS_DISPONIBLES)},
}

PROCESOS_FONDES = ["RESPUESTA", "REDUCCIÓN DEL RIESGO", "RECONSTRUCCIÓN"]
PROCESOS_REHAB  = ["REHABILITACIÓN"]

# ── Estilos CSS globales ──────────────────────────────────────────────────────
CSS_GLOBAL = """
<style>
.block-container { padding-top: 0.5rem !important; }
#MainMenu, footer { visibility: hidden; }
[data-testid="stHeader"] { background: transparent; }
div[data-testid="stAppViewBlockContainer"] { padding-top: 0.3rem !important; }
.main-title  { color:#003366; font-weight:700; font-size:1.8rem; }
.ficha-label { color:#555; font-size:0.85rem; margin-bottom:0; }
.ficha-value { color:#111; font-size:1.05rem; font-weight:600; margin-top:0; }
</style>
"""
