"""
Generador de datos SINTÉTICOS para la demo pública de FONDES.
Ninguno de los nombres, teléfonos, municipalidades o solicitudes generados
aquí corresponde a personas, entidades o expedientes reales.

Ejecutar una sola vez: python generar_datos_demo.py
"""
import random
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd

random.seed(42)
BASE_DIR = Path(__file__).parent

# ── Geografía ficticia ───────────────────────────────────────────────────────
DEPARTAMENTOS = {
    "ANDINA NORTE":   ["ALTO VERDE", "PIEDRA BLANCA"],
    "ANDINA SUR":     ["LAGUNA AZUL", "CERRO GRANDE"],
    "COSTA CENTRAL":  ["BAHIA NUEVA", "PUERTO SOL"],
    "COSTA NORTE":    ["ARENA DORADA", "RIO CLARO"],
    "SELVA ALTA":     ["MONTE VERDE", "CASCADA REAL"],
    "VALLE INTERIOR": ["VALLE HERMOSO", "FLOR DE LOS ANDES"],
}
DISTRITO_SUFIJOS = [
    "SAN MIGUEL", "SANTA ROSA", "LOS ALAMOS", "EL PROGRESO", "NUEVA ESPERANZA",
    "BUENA VISTA", "SAN JOSE", "LAS PALMERAS", "SAN ANTONIO", "MIRAFLORES DEL SUR",
]

NOMBRES = ["Carlos", "Maria", "Jose", "Ana", "Luis", "Rosa", "Jorge", "Elena",
           "Pedro", "Carmen", "Miguel", "Sofia", "Ricardo", "Patricia", "Manuel"]
APELLIDOS = ["Quispe", "Mamani", "Flores", "Huaman", "Rojas", "Torres", "Vargas",
             "Chavez", "Rios", "Salazar", "Castro", "Medina", "Paredes", "Ochoa"]
CARGOS_FUNCIONARIO = ["ALCALDE", "ALCALDESA", "ASESOR LEGAL", "COORDINADOR GRD",
                       "ASISTENTE TECNICO", "SECRETARIO TECNICO DE DEFENSA CIVIL"]
PROCESOS = ["RESPUESTA", "REDUCCIÓN DEL RIESGO", "RECONSTRUCCIÓN", "REHABILITACIÓN"]
TIPOS_EVENTO = ["Lluvias intensas", "Sismo", "Huayco", "Sequía", "Vientos fuertes", "Inundación"]
TIPOS_PELIGRO = ["Hidrometeorológico", "Geológico", "Climático"]

_COLS_FLUJO = [
    "Fecha Ingreso Modulo FONDES(Creación)", "Fecha PLIEGO-EN ELABORACION",
    "Fecha PLIEGO-PENDIENTE ENVIAR A ST", "Fecha ST-PENDIENTE ASIGNAR VERIFICADOR",
    "Fecha ST-EN VERIFICACIÓN", "Fecha ST-VERIFICADO",
    "Fecha INDECI-PENDIENTE DE EVALUACIÓN", "Fecha INDECI-EN EVALUACIÓN",
    "Fecha INDECI-EVALUADO", "Fecha CENEPRED-PENDIENTE DE EVALUACIÓN",
    "Fecha CENEPRED-EN EVALUACIÓN", "Fecha CENEPRED-EVALUADO",
    "Fecha EN PRIORIZACIÓN DE ACTA", "Fecha DS Transferencia Presupuestales",
]

def fecha_random(inicio, dias_max=700):
    return inicio + timedelta(days=random.randint(0, dias_max))

def ubigeo_gen(i):
    return str(10000 + i).zfill(6)

# ── Construir universo de municipalidades ───────────────────────────────────
municipios = []
i = 0
for depto, provincias in DEPARTAMENTOS.items():
    for prov in provincias:
        n_dist = random.randint(3, 5)
        for _ in range(n_dist):
            i += 1
            dist = f"{random.choice(DISTRITO_SUFIJOS)} {i}"
            municipios.append({
                "UBIGEO": ubigeo_gen(i),
                "DEPARTAMENTO": depto,
                "PROVINCIA": prov,
                "DISTRITO": dist,
                "Codigo Unidad Ejecutora": str(300000 + i),
            })

print(f"Municipalidades generadas: {len(municipios)}")

# ── T_UBIGEO.xlsx ────────────────────────────────────────────────────────────
ubi_rows = [{
    "UBIGEO": m["UBIGEO"],
    "Codigo Unidad Ejecutora": m["Codigo Unidad Ejecutora"],
    "DEPARTAMENETO": m["DEPARTAMENTO"],
    "PROVINCIA": m["PROVINCIA"],
    "DISTRITO": m["DISTRITO"],
    "NOM_CAPITAL (LEGAL)": m["DISTRITO"].title(),
    "M": "D",
    "PLIEGO": f"PLIEGO {m['DISTRITO'].title()}",
    "COD_ REG_NAT": random.choice(["1", "2", "3"]),
    "REGION NATURAL": random.choice(["Costa", "Sierra", "Selva"]),
} for m in municipios]
pd.DataFrame(ubi_rows).to_excel(BASE_DIR / "T_UBIGEO.xlsx", sheet_name="Hoja1", index=False)

# ── T_ALCALDES.xlsx (funcionarios por municipalidad) ────────────────────────
alcaldes_rows = []
for m in municipios:
    n_func = random.randint(1, 3)
    roles = ["ALCALDE"] + random.sample(CARGOS_FUNCIONARIO[1:], k=n_func - 1) if n_func > 1 else ["ALCALDE"]
    for rol in roles:
        nom = random.choice(NOMBRES)
        ape = f"{random.choice(APELLIDOS)} {random.choice(APELLIDOS)}"
        alcaldes_rows.append({
            "NOMBRES": nom,
            "APELLIDOS": ape,
            "USUARIO": f"{nom.lower()}.{ape.split()[0].lower()}{random.randint(1,99)}",
            "DPTO/PROV/DISTRITO": f"{m['DEPARTAMENTO']}/{m['PROVINCIA']}/{m['DISTRITO']}",
            "UBIGEO": m["UBIGEO"],
            "CODIGO_SOLICITUD_USUARIO": f"U-{random.randint(1000,9999)}",
            "ENTIDAD": f"MUNICIPALIDAD DISTRITAL DE {m['DISTRITO']}",
            "MODULO": "FONDES",
            "PERFIL": "MUNICIPALIDAD",
            "FECHA_ASIGNACION": fecha_random(datetime(2024, 1, 1)).strftime("%d/%m/%Y"),
            "FUNCIONARIO": rol,
        })
pd.DataFrame(alcaldes_rows).to_excel(BASE_DIR / "T_ALCALDES.xlsx", sheet_name="Exportar Hoja de Trabajo", index=False)

# ── T_DEE.xlsx (declaratorias de emergencia) ────────────────────────────────
dee_rows = []
for m in municipios:
    if random.random() < 0.6:  # 60% de municipios con DEE vigente/histórico
        inicio = fecha_random(datetime(2024, 6, 1))
        dias = random.randint(30, 180)
        dee_rows.append({
            "ID": len(dee_rows) + 1,
            "UBIGEO": m["UBIGEO"],
            "El Peruano DS_N°": f"D.S. N° {random.randint(1,300):03d}-2026-PCM",
            "DEPARTAMENTO": m["DEPARTAMENTO"],
            "PROVINCIA": m["PROVINCIA"],
            "N° DE DISTRITO": "1",
            "DISTRITO": m["DISTRITO"],
            "TIPO DEE": random.choice(TIPOS_EVENTO),
            "A CONSECUENCIA DE": random.choice(TIPOS_EVENTO),
            "Dias DEE": dias,
            "FECHA PUBLICACION": inicio.strftime("%d/%m/%Y"),
            "MES": inicio.strftime("%B"),
            "Fecha Inicio": inicio.strftime("%d/%m/%Y"),
            "Fecha Termino": (inicio + timedelta(days=dias)).strftime("%d/%m/%Y"),
        })
pd.DataFrame(dee_rows).to_excel(BASE_DIR / "T_DEE.xlsx", sheet_name="DEE", index=False)

# ── T_SOLICITUDES.xlsx (el núcleo del sistema) ──────────────────────────────
ESTADOS_POSIBLES = [None] + _COLS_FLUJO  # None = sin avanzar (solo creación)
sol_rows = []
nro = 100
for m in municipios:
    n_sol = random.randint(1, 4)
    for _ in range(n_sol):
        nro += 1
        proceso = random.choice(PROCESOS)
        creacion = fecha_random(datetime(2024, 3, 1))
        fechas = {c: "" for c in _COLS_FLUJO}
        fechas["Fecha Ingreso Modulo FONDES(Creación)"] = creacion.strftime("%d/%m/%Y")

        # Avanza aleatoriamente por el flujo (probabilidad decreciente)
        avance = 0
        cursor = creacion
        for col in _COLS_FLUJO[1:]:
            if random.random() < 0.55:
                cursor = cursor + timedelta(days=random.randint(5, 40))
                fechas[col] = cursor.strftime("%d/%m/%Y")
                avance += 1
            else:
                break

        aprobado = ""
        if avance >= len(_COLS_FLUJO) - 2:
            aprobado = random.choice(["Aprobado", "Aprobado", "Rechazado"])
        elif "Fecha PLIEGO-SOLICITUD RECHAZADO" in fechas and fechas.get("Fecha PLIEGO-SOLICITUD RECHAZADO"):
            aprobado = "Rechazado"

        monto = random.randint(50_000, 4_500_000)
        dee_m = next((d for d in dee_rows if d["UBIGEO"] == m["UBIGEO"]), None)

        row = {
            "Nro Solicitud": nro,
            "Nro Expediente": f"EXP-{nro}-2026",
            "Codigo Unidad Ejecutora": m["Codigo Unidad Ejecutora"],
            "Entidad": f"MUNICIPALIDAD DISTRITAL DE {m['DISTRITO']}",
            "Unidad Ejecutora": f"MUNICIPALIDAD DISTRITAL DE {m['DISTRITO']}",
            "Tipo denominacion": "Intervención",
            "Denominación de la intervención": f"Rehabilitación de vía vecinal — {m['DISTRITO'].title()}",
            "Tipologia": "Infraestructura vial",
            "Nivel de Gobierno": "Gobierno Local",
            "Tipología de la Ley 30458": "N/A",
            "Proceso GRD": proceso,
            "Tipo de Intervención": random.choice(["Rehabilitación", "Reconstrucción", "Emergencia"]),
            "Codigo Cat Presupuestal": str(random.randint(1000, 9999)),
            "Producto": "Producto Demo",
            "Actividad": "Actividad Demo",
            "Funcion": random.choice(["Transporte", "Saneamiento", "Educación", "Salud"]),
            "Finalidad": "Finalidad Demo",
            "Servicio": "Servicio Demo",
            "CUI": str(random.randint(2000000, 2999999)),
            "Monto Financiamiento(Solicitado)": monto,
            "Poblacion Beneficiada": random.randint(200, 15000),
            "Código de pliego(UBIGEO)": m["UBIGEO"],
            "SIGRID Nombre Peligro": random.choice(TIPOS_EVENTO),
            "SIGRID Fecha Documento": creacion.strftime("%d/%m/%Y"),
            "SIGRID Descr Documento": "Documento técnico demo",
            "SIGRID Fuente": "SIGRID-DEMO",
            "Declaratoria Estado de Emergencia": dee_m["El Peruano DS_N°"] if dee_m else "",
            "Fecha Inicio DEE": dee_m["Fecha Inicio"] if dee_m else "",
            "Tipo Evento DEE": dee_m["TIPO DEE"] if dee_m else "",
            "Plazo DEE": dee_m["Dias DEE"] if dee_m else "",
            "Fecha Fin DEE": dee_m["Fecha Termino"] if dee_m else "",
            "Tipo de Peligro DEE": random.choice(TIPOS_PELIGRO) if dee_m else "",
            "DEPARTAMENTO": m["DEPARTAMENTO"],
            "PROVINCIA": m["PROVINCIA"],
            "DISTRITO": m["DISTRITO"],
            "Localidad": m["DISTRITO"].title(),
            **fechas,
            "Evaluador ST-EN VERIFICACIÓN": random.choice(["Evaluador Demo A", "Evaluador Demo B", ""]),
            "Aprobado/Rechazado": aprobado,
            "Plazo Límite de PLIEGO para SUBSANACION": "",
            "Evaluador": random.choice(["Evaluador Demo A", "Evaluador Demo B", ""]),
            "DS Transferencia Presupuestales": f"D.S. N° {random.randint(1,300):03d}-2026-EF" if aprobado == "Aprobado" else "",
            "Tipo Solicitud": random.choice(["Simplificada", "Regular"]),
            "Calificacion": random.choice(["Calificado", "No calificado", ""]),
            "Puntaje de Calificacion": random.randint(40, 100),
            "Fecha ST-SOLICITUD DESAPROBADO PARA NOTIFICAR (SIMPLIFICADA)": "",
        }
        sol_rows.append(row)

print(f"Solicitudes generadas: {len(sol_rows)}")
pd.DataFrame(sol_rows).to_excel(BASE_DIR / "T_SOLICITUDES.xlsx", sheet_name="Exportar Hoja de Trabajo", index=False)

# ── T_usuarios.xlsx ──────────────────────────────────────────────────────────
usuarios_rows = [
    {"usuario": "demo",   "password": "demo2026", "perfil": "ADMIN",           "nombre": "Administrador Demo",       "activo": True, "tabs": "|".join([
        "📋 Ficha Técnica","🏛️ Solicitudes de la Entidad","📚 Historial","🔍 Consulta DEE",
        "📊 Estadísticas","🤝 Asistencias","🔭 Ficha 360°","🗺️ Reporte por Departamento","👤 Evaluadores"])},
    {"usuario": "fondes", "password": "demo2026", "perfil": "FONDES",          "nombre": "Equipo FONDES (Demo)",     "activo": True, "tabs": "|".join([
        "📋 Ficha Técnica","🏛️ Solicitudes de la Entidad","📚 Historial","🔍 Consulta DEE",
        "📊 Estadísticas","🤝 Asistencias","🔭 Ficha 360°","🗺️ Reporte por Departamento","👤 Evaluadores"])},
    {"usuario": "rehab",  "password": "demo2026", "perfil": "REHABILITACIÓN",  "nombre": "Equipo Rehabilitación (Demo)", "activo": True, "tabs": "|".join([
        "📋 Ficha Técnica","🏛️ Solicitudes de la Entidad","📚 Historial","🔍 Consulta DEE",
        "📊 Estadísticas","🤝 Asistencias","🔭 Ficha 360°","🗺️ Reporte por Departamento","👤 Evaluadores"])},
]
pd.DataFrame(usuarios_rows).to_excel(BASE_DIR / "T_usuarios.xlsx", sheet_name="Sheet1", index=False)

# ── T_Bitacora_Atenciones.xlsx (algunas llamadas de ejemplo) ────────────────
bit_rows = []
for _ in range(12):
    m = random.choice(municipios)
    bit_rows.append({
        "Timestamp": fecha_random(datetime(2026, 5, 1), 60).strftime("%Y-%m-%d %H:%M:%S"),
        "Nro Solicitud": random.choice([str(random.randint(101, nro)), "S/N"]),
        "Alcalde": f"{random.choice(NOMBRES)} {random.choice(APELLIDOS)}",
        "Municipalidad": f"MUNICIPALIDAD DISTRITAL DE {m['DISTRITO']}",
        "Distrito": m["DISTRITO"],
        "Teléfono": f"9{random.randint(10000000,99999999)}",
        "Tipo de Consulta": random.choice(["Estado de Expediente", "Plazos", "Requisitos", "DEE"]),
        "¿Se dio respuesta?": random.choice(["Sí", "Sí", "No"]),
        "Notas": "Consulta de ejemplo generada para la demo pública.",
    })
pd.DataFrame(bit_rows).to_excel(BASE_DIR / "T_Bitacora_Atenciones.xlsx", sheet_name="Bitacora", index=False)

print("\nDatos sinteticos generados en:", BASE_DIR)
print("Archivos: T_UBIGEO.xlsx, T_ALCALDES.xlsx, T_DEE.xlsx, T_SOLICITUDES.xlsx, T_usuarios.xlsx, T_Bitacora_Atenciones.xlsx")
