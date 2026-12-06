import streamlit as st
from core.data_loader import load_data

st.set_page_config(page_title="Sources", layout="wide")
st.title("📂 Sources des données")
st.write(
    "Cette page présente le fichier Excel utilisé comme source "
    "du projet d'analyse de la prévalence du TSA."
)

try:
    df = load_data()

    if df.empty:
        st.warning("Le fichier source ne contient aucune ligne.")
        st.stop()

    # Indicateurs généraux
    col1, col2 = st.columns(2)

    col1.metric("Nombre de lignes", df.shape[0])
    col2.metric("Nombre de colonnes", df.shape[1])

    # Aperçu des données
    st.subheader("Aperçu des 10 premières lignes")
    st.dataframe(df.head(10), use_container_width=True)

    # Dictionnaire rapide des colonnes
    st.subheader("Colonnes disponibles")

    columns_df = df.dtypes.astype(str).rename("Type de données").reset_index()
    columns_df.columns = ["Nom de la colonne", "Type de données"]

    st.dataframe(columns_df, use_container_width=True)

    # Valeurs manquantes
    st.subheader("Qualité des données")

    missing_df = (
        df.isnull()
        .sum()
        .rename("Valeurs manquantes")
        .reset_index()
    )
    missing_df.columns = ["Colonne", "Valeurs manquantes"]
    missing_df = missing_df[
        missing_df["Valeurs manquantes"] > 0
    ].sort_values("Valeurs manquantes", ascending=False)

    if missing_df.empty:
        st.success("Aucune valeur manquante détectée.")
    else:
        st.dataframe(missing_df, use_container_width=True)

except FileNotFoundError:
    st.error(
        "Fichier Excel introuvable. Vérifiez le chemin utilisé "
        "dans core/data_loader.py."
    )
except Exception as e:
    st.error(f"Impossible de charger les données sources : {e}")
