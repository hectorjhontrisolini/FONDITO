# FONDES — Panel de Atención a Alcaldes (Demo)

Aplicación web construida con **Streamlit** para gestionar y dar seguimiento a solicitudes de financiamiento ante desastres (proceso FONDES/GRD), con búsqueda de expedientes, ficha técnica por solicitud, ficha municipal 360°, reportes estadísticos, control de asistencias y panel de administración de usuarios.

> ⚠️ **Esta es una versión de demostración pública para portafolio.**
> Todos los datos (municipalidades, funcionarios, solicitudes, montos, fechas) son **100% sintéticos**, generados con [`generar_datos_demo.py`](generar_datos_demo.py). No representan personas, entidades ni expedientes reales. La versión original de este sistema opera con datos institucionales reales y no es de código abierto.

## Probar la demo

Usuario: `demo` &nbsp;·&nbsp; Contraseña: `demo2026` (perfil Administrador)

También disponibles: `fondes` / `demo2026` y `rehab` / `demo2026` (vistas filtradas por proceso).

## Funcionalidades

- 🔎 Búsqueda de solicitudes por número, municipalidad, distrito, provincia o departamento
- 📋 Ficha técnica detallada por expediente con línea de tiempo del flujo de aprobación
- 🔭 Ficha municipal 360° (histórico consolidado por municipalidad)
- 📊 Estadísticas territoriales, por tipología, montos y evaluadores (Plotly)
- 🗺️ Reporte comparativo por departamento
- 🤝 Registro y consulta de asistencias técnicas
- 📝 Bitácora de atención telefónica con notas internas y menciones
- 🖨️ Generación de reportes/fichas imprimibles en HTML
- ⚙️ Panel de administración de usuarios y permisos por pestaña

## Stack técnico

Python · Streamlit · Pandas · Plotly · OpenPyXL

## Ejecutar localmente

```bash
pip install -r requirements.txt
python generar_datos_demo.py   # genera los archivos .xlsx de ejemplo (ya incluidos)
streamlit run app.py
```

---
Desarrollado por Héctor H. Jhon Trisolini — [hectorjhon.com](https://hectorjhon.com)
