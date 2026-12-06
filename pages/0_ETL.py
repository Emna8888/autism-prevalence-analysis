"""Page ETL : charge le Data Warehouse avec pygrametl (propriétaire : Emna)."""
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from core.db_connection import get_engine, test_connection
from core.etl import get_history, run_etl

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
REF_DIR = ROOT / "reference"

st.set_page_config(page_title="ETL", page_icon="⚙️", layout="wide")
st.title("ETL – Chargement du Data Warehouse")
st.write("Cette page lit les sources, nettoie les données puis charge les dimensions "
         "et la table de faits dans PostgreSQL.")


def show_report(report):
    """Affiche le résultat d'une exécution de l'ETL."""
    if report["status"] == "success":
        st.success(f"ETL terminé avec succès en {report['duration_s']} s.")
    else:
        st.error("L'ETL a échoué. Aucune donnée n'a été modifiée (annulation complète).")

    c1, c2, c3 = st.columns(3)
    c1.metric("Études chargées", report["rows_per_table"].get("fact_prevalence", 0))
    c2.metric("Durée (s)", report["duration_s"])
    c3.metric("Lignes ignorées / erreurs", len(report["errors"]))

    if report["rows_per_table"]:
        table = pd.DataFrame(
            {"Table": list(report["rows_per_table"].keys()),
             "Lignes chargées": list(report["rows_per_table"].values())})
        st.dataframe(table, hide_index=True)

    for err in report["errors"]:
        st.error(err)
    if report["warnings"]:
        with st.expander(f"Avertissements ({len(report['warnings'])})"):
            for w in report["warnings"]:
                st.write("• " + w)
    with st.expander("Journal d'exécution complet"):
        st.code("\n".join(report["log"]) or "(vide)")


# ---------------------------------------------------------------- 1. connexion
st.subheader("1. Connexion à PostgreSQL")
try:
    db_name = test_connection()
    st.success(f"Connexion réussie à la base « {db_name} ».")
    connected = True
except Exception as e:
    st.error(f"Connexion impossible : {e}. Vérifiez le fichier .env et que PostgreSQL est démarré.")
    connected = False

# ---------------------------------------------------------------- 2. sources
st.subheader("2. Sources de données")
excel_files = sorted(p for p in DATA_DIR.glob("*")
                     if p.suffix.lower() in (".xlsx", ".xls") and not p.name.startswith("~$"))
lookup_files = sorted(REF_DIR.glob("*.csv"))

sources = []
if excel_files:
    excel = st.selectbox("Fichier Excel des études (source principale)", excel_files,
                         format_func=lambda p: p.name)
    sources.append(excel)
else:
    st.warning("Aucun fichier Excel trouvé dans le dossier data/. "
               "Copiez-y le fichier des études (.xlsx).")

if lookup_files:
    use_lookup = st.checkbox("Ajouter le fichier pays → région / continent (2ᵉ source)", value=True)
    if use_lookup:
        lookup = st.selectbox("Fichier de correspondance", lookup_files, format_func=lambda p: p.name)
        sources.append(lookup)
else:
    st.info("Aucun fichier de correspondance dans reference/ : régions et continents seront « Unknown ».")

# ---------------------------------------------------------------- 3. exécution
st.subheader("3. Lancer l'ETL")
st.warning("Le chargement vide d'abord toutes les tables du Data Warehouse, puis les recharge.")
run = st.button(" Lancer l'ETL", type="primary", disabled=not (connected and excel_files))

if run:
    progress = st.progress(0.0, text="Démarrage…")
    log_box = st.empty()
    lines = []

    def on_progress(fraction, message):
        progress.progress(min(max(fraction, 0.0), 1.0), text=message)
        lines.append(f"[{fraction:>4.0%}] {message}")
        log_box.code("\n".join(lines[-12:]))

    try:
        report = run_etl(get_engine(), sources, progress_cb=on_progress)
    except Exception as e:
        report = {"status": "failed", "rows_per_table": {}, "errors": [f"{type(e).__name__}: {e}"],
                  "warnings": [], "log": lines, "duration_s": 0}
    report["finished_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if report["status"] == "success":
        st.cache_data.clear()          # le tableau de bord relira les nouvelles données
    st.session_state["etl_report"] = report

if "etl_report" in st.session_state:
    st.subheader("Résultat de la dernière exécution")
    st.caption(f"Terminée le {st.session_state['etl_report'].get('finished_at', '')}")
    show_report(st.session_state["etl_report"]) 

# ---------------------------------------------------------------- historique
st.subheader("Historique des exécutions")
history = get_history(get_engine()) if connected else pd.DataFrame()
if history.empty:
    st.info("Aucune exécution enregistrée pour le moment.")
else:
    st.dataframe(history.rename(columns={
        "started_at": "Date", "status": "Statut", "duration_s": "Durée (s)",
        "studies_loaded": "Études chargées", "skipped_rows": "Lignes ignorées",
        "warnings": "Avertissements", "sources": "Sources"}), hide_index=True)