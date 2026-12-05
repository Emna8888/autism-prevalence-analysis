"""Page Automatisation : exécute tout le processus BI en un clic (propriétaire : Emna)."""
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from core.data_loader import load_dw_data
from core.db_connection import get_engine, test_connection
from core.etl import run_etl

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
REF_DIR = ROOT / "reference"

st.set_page_config(page_title="Automatisation", page_icon="🤖", layout="wide")
st.title("🤖 Automatisation – Exécuter tout le processus")
st.write("Un seul clic : test de la connexion, ETL, puis actualisation du tableau de bord.")


def find_sources():
    """Premier fichier Excel de data/ (autism_prevalence.xlsx en priorité) + fichier de correspondance."""
    excel = sorted((p for p in DATA_DIR.glob("*")
                    if p.suffix.lower() in (".xlsx", ".xls") and not p.name.startswith("~$")),
                   key=lambda p: p.name != "autism_prevalence.xlsx")
    lookup = sorted(REF_DIR.glob("*.csv"))
    sources = excel[:1] + lookup[:1]
    return sources


def run_pipeline(sources, progress, status):
    """Enchaîne les 3 étapes. S'arrête proprement à la première erreur."""
    t0 = time.time()
    steps, kpis = [], {}

    def add(name, ok, detail):
        steps.append({"Étape": name, "Statut": "✅ Réussi" if ok else "❌ Échec", "Détail": detail})

    def result(ok):
        return {"ok": ok, "steps": steps, "kpis": kpis, "duration_s": round(time.time() - t0, 1),
                "finished_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

    # ---- 1. connexion
    status.write("**1/3 – Test de la connexion**")
    progress.progress(0.05, text="Test de la connexion…")
    try:
        db_name = test_connection()
        add("1. Connexion PostgreSQL", True, f"Base « {db_name} »")
    except Exception as e:
        add("1. Connexion PostgreSQL", False, f"{e}. Vérifiez le fichier .env et que PostgreSQL est démarré.")
        return result(False)

    # ---- 2. ETL
    status.write("**2/3 – ETL**")

    def on_progress(fraction, message):
        progress.progress(min(0.1 + 0.7 * fraction, 0.8), text=message)

    try:
        report = run_etl(get_engine(), sources, progress_cb=on_progress)
    except Exception as e:
        report = {"status": "failed", "errors": [f"{type(e).__name__}: {e}"], "rows_per_table": {},
                  "duration_s": 0}
    if report["status"] != "success":
        add("2. ETL", False, " | ".join(report["errors"][:2]) or "Erreur inconnue")
        return result(False)
    n_fact = report["rows_per_table"].get("fact_prevalence", 0)
    detail = f"{n_fact} études chargées en {report['duration_s']} s"
    if report["errors"]:
        detail += f", {len(report['errors'])} ligne(s) ignorée(s)"
    add("2. ETL", True, detail)

    # ---- 3. tableau de bord
    status.write("**3/3 – Actualisation du tableau de bord**")
    progress.progress(0.85, text="Actualisation du tableau de bord…")
    try:
        st.cache_data.clear()
        df = load_dw_data()
        kpis = {"Études": len(df), "Pays": int(df["Country"].nunique()),
                "Prévalence moyenne / 1 000": round(float(df["ASD Prevalence Estimate per 1,000"].mean()), 2)}
        add("3. Tableau de bord", True, f"{len(df)} études relues depuis le Data Warehouse")
    except Exception as e:
        add("3. Tableau de bord", False, f"{type(e).__name__}: {e}")
        return result(False)

    progress.progress(1.0, text="Terminé")
    return result(True)


def show_result(res):
    st.caption(f"Terminé le {res['finished_at']}")
    if res["ok"]:
        st.success(f"Processus terminé avec succès en {res['duration_s']} s. "
                   "Ouvrez la page Dashboard pour voir les données à jour.")
        cols = st.columns(len(res["kpis"]))
        for col, (label, value) in zip(cols, res["kpis"].items()):
            col.metric(label, value)
    else:
        st.error("Le processus s'est arrêté : une étape a échoué (voir le détail ci-dessous).")
    st.dataframe(pd.DataFrame(res["steps"]), hide_index=True)


sources = find_sources()
if not sources or sources[0].suffix.lower() not in (".xlsx", ".xls"):
    st.warning("Aucun fichier Excel trouvé dans data/. Copiez-y le fichier des études (.xlsx).")
    sources = []
else:
    st.write("**Sources utilisées :** " + ", ".join(f"`{p.name}`" for p in sources))
st.warning("Le processus vide puis recharge toutes les tables du Data Warehouse.")

if st.button("▶️ Exécuter tout le processus", type="primary", disabled=not sources):
    with st.status("Exécution du processus…", expanded=True) as status:
        progress = st.progress(0.0, text="Démarrage…")
        res = run_pipeline(sources, progress, status)
        if res["ok"]:
            status.update(label="Processus terminé avec succès", state="complete")
        else:
            status.update(label="Processus interrompu : une étape a échoué", state="error")
    st.session_state["automation_result"] = res

if "automation_result" in st.session_state:
    st.subheader("Résultat de la dernière exécution")
    show_result(st.session_state["automation_result"])