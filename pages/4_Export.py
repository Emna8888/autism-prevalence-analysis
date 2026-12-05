
import streamlit as st
import pandas as pd
from io import BytesIO

from core.data_loader import load_dw_data

st.set_page_config(page_title="Export des données", layout="wide")
st.title("📥 Export des données")
st.write("Filtre les études puis télécharge les résultats.")

df = load_dw_data()

# Filtres
countries = sorted(df["Country"].dropna().unique().tolist())

selected_countries = st.multiselect(
    "Choisir les pays",
    options=countries,
    default=[]
)

if selected_countries:
    export_df = df[df["Country"].isin(selected_countries)].copy()
else:
    export_df = df.copy()

st.subheader("Aperçu des données à exporter")
st.write(f"Nombre de lignes : {len(export_df)}")
st.dataframe(export_df.head(20), use_container_width=True)

# Export CSV
csv_data = export_df.to_csv(index=False).encode("utf-8-sig")

st.download_button(
    label="⬇️ Télécharger en CSV",
    data=csv_data,
    file_name="autism_prevalence_data.csv",
    mime="text/csv"
)

# Export Excel
excel_buffer = BytesIO()

with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
    export_df.to_excel(
        writer,
        index=False,
        sheet_name="Autism Data"
    )

st.download_button(
    label="⬇️ Télécharger en Excel",
    data=excel_buffer.getvalue(),
    file_name="autism_prevalence_data.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

st.success("Les fichiers sont générés à partir des données filtrées.")
