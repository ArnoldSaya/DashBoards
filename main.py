import streamlit as st
import importlib.util
import os

# ── Configuración de la página principal (SOLO AQUÍ) ──────────────────────
st.set_page_config(
    page_title="Dota 2 Analytics",
    layout="wide"
)

st.title("⚔ Dota 2 Visual Analytics Dashboard")

# Selector en la barra lateral
opcion = st.sidebar.selectbox(
    "Seleccionar dashboard",
    [
        "Tendencia y Radar",
        "Rumble Flow",
        "Clusters"
    ]
)

# Definir las rutas exactas según los nombres reales de tus archivos
# Asumiendo que están dentro de la carpeta "dashboards"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DASHBOARDS_DIR = os.path.join(BASE_DIR, "dashboards")

if opcion == "Tendencia y Radar":
    ruta_script = os.path.join(DASHBOARDS_DIR, "nuevo.py")
elif opcion == "Rumble Flow":
    ruta_script = os.path.join(DASHBOARDS_DIR, "nuevo2.py")
elif opcion == "Clusters":
    ruta_script = os.path.join(DASHBOARDS_DIR, "visualizacion_kmeans.py")

# Ejecutar el script seleccionado de forma segura y nativa
if os.path.exists(ruta_script):
    spec = importlib.util.spec_from_file_location("mod_dashboard", ruta_script)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
else:
    st.error(f"No se encontró el archivo en la ruta: {ruta_script}")