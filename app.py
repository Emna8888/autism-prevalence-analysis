
import streamlit as st
from core.data_loader import load_dw_data
st.set_page_config(
    page_title="Autism Prevalence Analysis",
    page_icon="🧩",
    layout="wide"
)

st.title("Autism Prevalence Analysis")
st.write("Data Warehouse & Business Intelligence")

try:
    df= load_dw_data()
    st.success("Dataset Excel chargé avec succès.")

    # Indicateurs principaux
    col1, col2, col3 = st.columns(3)

    col1.metric("Nombre d'études", f"{len(df):,}")
    col2.metric("Nombre de pays", df["Country"].nunique())
    col3.metric(
        "Prévalence moyenne / 1 000",
        f"{df['ASD Prevalence Estimate per 1,000'].mean():.2f}"
    )

    st.subheader("Aperçu des données")
    st.dataframe(df.head(10), use_container_width=True)

    st.subheader("Qualité des données")
    missing = df.isna().sum()
    missing = missing[missing > 0].sort_values(ascending=False)

    if missing.empty:
        st.success("Aucune valeur manquante.")
    else:
        st.write("Colonnes contenant des valeurs manquantes :")
        st.dataframe(
            missing.rename("Valeurs manquantes").to_frame(),
            use_container_width=True
        )

except Exception as e:
    st.error(f"Impossible de charger les données : {e}")

st.caption("Projet BI — Autism Prevalence Analysis")
