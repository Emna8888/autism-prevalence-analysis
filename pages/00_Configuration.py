"""Page Configuration : connexion à PostgreSQL sans modifier de code (propriétaire : Emna)."""
import os

import streamlit as st

import core.db_connection  # noqa: F401  (charge le fichier .env pour pré-remplir le formulaire)
from core.db_config import ENV_KEYS, apply_settings, explain_error, save_env, try_connect

st.set_page_config(page_title="Configuration", page_icon="🔧", layout="wide")
st.title("🔧 Configuration de la connexion PostgreSQL")
st.write("Renseignez les paramètres de la base du Data Warehouse. Aucun fichier à modifier.")

if os.getenv("DB_USER") and os.getenv("DB_NAME"):
    st.info(f"Configuration active : **{os.getenv('DB_USER')}@{os.getenv('DB_HOST', 'localhost')}:"
            f"{os.getenv('DB_PORT', '5432')}/{os.getenv('DB_NAME')}**")
else:
    st.warning("Aucune configuration active : remplissez le formulaire puis cliquez sur « Appliquer ».")

c1, c2 = st.columns(2)
host = c1.text_input("Hôte", os.getenv("DB_HOST", "localhost"))
port = c2.text_input("Port", os.getenv("DB_PORT", "5432"))
database = c1.text_input("Base de données", os.getenv("DB_NAME", "autism_dw"))
user = c2.text_input("Utilisateur", os.getenv("DB_USER", "postgres"))
password = st.text_input("Mot de passe", os.getenv("DB_PASSWORD", ""), type="password")
save_to_env = st.checkbox("Enregistrer aussi dans le fichier .env (le mot de passe y sera écrit en clair)")

b1, b2 = st.columns(2)
test = b1.button("🔌 Tester la connexion")
apply = b2.button("✅ Appliquer cette configuration", type="primary")

if test or apply:
    try:
        version, n_tables = try_connect(host.strip(), port.strip(), database.strip(), user.strip(), password)
    except Exception as e:
        st.error(f"❌ {explain_error(e, host, port)}")
    else:
        st.success(f"✅ Connexion réussie : {version}. La base « {database} » contient {n_tables} table(s).")
        if n_tables == 0:
            st.warning("La base est vide : exécutez sql/create_dw.sql dans pgAdmin, puis lancez l'ETL.")
        if apply:
            values = dict(zip(ENV_KEYS, [host.strip(), port.strip(), database.strip(), user.strip(), password]))
            apply_settings(values)
            st.cache_data.clear()
            st.cache_resource.clear()
            if save_to_env:
                try:
                    save_env(values)
                    st.info("Paramètres enregistrés dans le fichier .env.")
                except OSError as e:
                    st.warning(f"Configuration appliquée, mais le fichier .env n'a pas pu être écrit : {e}")
            st.success("Configuration appliquée : toutes les pages utilisent maintenant cette connexion.")