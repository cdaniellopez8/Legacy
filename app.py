import streamlit as st
import pandas as pd
import re
from io import BytesIO

# Configuración de la página
st.set_page_config(page_title="Port Pro Mockup - Column Selector", layout="wide")

# --- 1. BASE DE DATOS FIJA (100 CONTENEDORES INVENTADOS) ---
@st.cache_data
def get_fixed_db():
    data = []
    for i in range(1, 101):
        container_no = f"MSKU9000{str(i).zfill(3)}"
        data.append({
            "Container Number": container_no,
            "Reference": f"REF-LB-{1000 + i}",
            "Pick up date": "2024-05-10",
            "LFD": "2024-05-15",
            "Delivery date": "2024-05-18",
            "Port": "Long Beach, CA",
            "Consignee": "Pacific Logistics Ltd" if i % 2 == 0 else "California Global Trade",
            "City of destiny": "Los Angeles" if i % 3 == 0 else "San Bernardino",
            "Address": f"{100 + i} Industrial Ave, CA 90802"
        })
    return pd.DataFrame(data)

db_df = get_fixed_db()

# --- INTERFAZ DE USUARIO ---
st.title("📦 Descarga de información de contenedores")
st.markdown("""
Esta herramienta busca contenedores en la base de datos de Legacy en portpro para su posterior descarga en Excel.
Puedes introducir los números separados por **espacios, comas o saltos de línea**.
""")

# Sidebar con la lista de contenedores para que el usuario los conozca
with st.sidebar:
    st.header("📚 Contenedores de prueba")
    st.write("Copia cualquiera de estos para probar:")
    available_list = db_df["Container Number"].tolist()
    st.code("\n".join(available_list[:10]) + "\n...etc") # Muestra los primeros 10
    
    with st.expander("Ver los 100 números disponibles"):
        st.write(available_list)

# --- ENTRADA DE DATOS ---
input_text = st.text_area(
    "Introduce los números de contenedor:", 
    placeholder="Ejemplo: MSKU9000001, MSKU9000015 MSKU9000099",
    height=150
)

if input_text:
    search_list = re.split(r'[\s,]+', input_text.strip())
    search_list = [c.upper() for c in search_list if c]

    results = db_df[db_df["Container Number"].isin(search_list)]

    if not results.empty:
        st.subheader("1. Selecciona los Contenedores")
        
        # Selección de filas
        results_to_edit = results.copy()
        results_to_edit.insert(0, "Seleccionar", True)

        edited_df = st.data_editor(
            results_to_edit,
            column_config={
                "Seleccionar": st.column_config.CheckboxColumn("¿Incluir?", default=True)
            },
            disabled=[c for c in results_to_edit.columns if c != "Seleccionar"],
            hide_index=True,
            use_container_width=True
        )

        # Filtrar filas seleccionadas
        final_rows = edited_df[edited_df["Seleccionar"] == True].drop(columns=["Seleccionar"])

        if not final_rows.empty:
            st.divider()
            st.subheader("2. Configura tu Excel")
            
            # --- NUEVA FUNCIONALIDAD: SELECTOR DE COLUMNAS ---
            columnas_disponibles = final_rows.columns.tolist()
            columnas_seleccionadas = st.multiselect(
                "Selecciona las columnas que quieres en el reporte:",
                options=columnas_disponibles,
                default=columnas_disponibles # Por defecto todas
            )

            if columnas_seleccionadas:
                # --- GENERACIÓN DE EXCEL ---
                output = BytesIO()
                # Filtramos el dataframe por las columnas elegidas
                df_export = final_rows[columnas_seleccionadas]
                
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    df_export.to_excel(writer, index=False, sheet_name='PortPro_Report')
                
                st.download_button(
                    label=f"📥 Descargar Excel ({len(columnas_seleccionadas)} columnas)",
                    data=output.getvalue(),
                    file_name="reporte_personalizado.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary"
                )
            else:
                st.warning("Debes seleccionar al menos una columna para exportar.")
        else:
            st.warning("Selecciona al menos un contenedor de la tabla.")
    else:
        st.error("No se encontraron coincidencias.")