"""Page Sources : choix du dossier et du fichier source, aperçu des données (propriétaire : Emna)."""
import streamlit as st

from core import source_files as sf

st.set_page_config(page_title="Sources", page_icon="📂", layout="wide")
st.title("📂 Sources des données")
st.write("Choisissez le dossier et le fichier source à explorer. Ce sont les mêmes fichiers que ceux "
         "utilisés par l'ETL.")


@st.cache_data
def load(path, sheet, modified):
    """Lecture mise en cache ; `modified` relance la lecture si le fichier change."""
    return sf.read_source(path, sheet)


folders = sf.list_folders()
if not folders:
    st.error("Aucun dossier de sources (data/ ou reference/) trouvé dans le projet.")
    st.stop()

folder = st.selectbox("Dossier", folders)

with st.expander("➕ Ajouter un fichier source"):
    upload = st.file_uploader("Fichier Excel ou CSV", type=["xlsx", "xls", "csv"])
    if upload is not None and st.button(f"Enregistrer dans le dossier « {folder} »"):
        try:
            saved = sf.save_upload(folder, upload.name, upload.getvalue())
            st.success(f"Fichier « {saved.name} » enregistré.")
        except OSError as e:
            st.error(f"Impossible d'enregistrer le fichier : {e}")

files = sf.list_files(folder)
if not files:
    st.warning(f"Aucun fichier Excel ou CSV dans le dossier « {folder} ». Ajoutez-en un ci-dessus.")
    st.stop()

selected = st.selectbox("Fichier source", files, format_func=lambda p: p.name)

try:
    sheets = sf.sheet_names(selected)
    sheet = st.selectbox("Feuille", sheets) if len(sheets) > 1 else None
    df = load(str(selected), sheet, selected.stat().st_mtime)
except FileNotFoundError:
    st.error(f"Le fichier « {selected.name} » est introuvable.")
    st.stop()
except Exception as e:
    st.error(f"Impossible de lire « {selected.name} » : {e}")
    st.stop()

if df.empty:
    st.warning("Le fichier source ne contient aucune ligne.")
    st.stop()

c1, c2 = st.columns(2)
c1.metric("Nombre de lignes", df.shape[0])
c2.metric("Nombre de colonnes", df.shape[1])

st.subheader("Aperçu des 10 premières lignes")
st.dataframe(df.head(10))

st.subheader("Colonnes disponibles")
columns_df = df.dtypes.astype(str).rename("Type de données").reset_index()
columns_df.columns = ["Nom de la colonne", "Type de données"]
st.dataframe(columns_df, hide_index=True)

st.subheader("Qualité des données")
missing = df.isnull().sum().rename("Valeurs manquantes").reset_index()
missing.columns = ["Colonne", "Valeurs manquantes"]
missing = missing[missing["Valeurs manquantes"] > 0].sort_values("Valeurs manquantes", ascending=False)
if missing.empty:
    st.success("Aucune valeur manquante détectée.")
else:
    st.dataframe(missing, hide_index=True)