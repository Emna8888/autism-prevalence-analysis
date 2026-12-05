"""Page Prédiction : forêt aléatoire sur une mesure du Data Warehouse (propriétaire : Emna)."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.db_connection import get_engine
from core.ml_rf import MEASURES, train

st.set_page_config(page_title="Prédiction", page_icon="🔮", layout="wide")
st.title("🔮 Prédiction avec une forêt aléatoire")
st.write("Choisissez une mesure du Data Warehouse : le modèle essaie de la prédire à partir "
         "des caractéristiques de chaque étude (année, continent, région, méthode, critère, âge, taille de l'échantillon).")

measure = st.selectbox("Mesure à prédire", list(MEASURES), format_func=lambda m: MEASURES[m]["label"])

with st.expander("Comment le modèle est-il évalué ?"):
    st.write("Les études sont réparties en 5 groupes (validation croisée). Chaque étude est prédite par un modèle "
             "qui ne l'a **jamais vue** pendant son entraînement. Le résultat est comparé à une prédiction "
             "naïve : toujours répondre la valeur médiane. Le nombre de cas et l'intervalle de confiance ne sont "
             "pas utilisés comme variables, car ils sont calculés à partir de la prévalence elle-même.")

if st.button("🚀 Entraîner le modèle", type="primary"):
    with st.spinner("Entraînement en cours…"):
        try:
            st.session_state.setdefault("rf_results", {})[measure] = train(get_engine(), measure)
        except ValueError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Entraînement impossible : {e}. Vérifiez la connexion à PostgreSQL et que l'ETL a été lancé.")

res = st.session_state.get("rf_results", {}).get(measure)
if res is None:
    st.info("Cliquez sur « Entraîner le modèle » pour lancer la prédiction.")
    st.stop()

m = res["metrics"]
st.subheader(f"Résultats : {res['measure_label']}")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Études utilisées", res["n_studies"])
c2.metric("Erreur moyenne (MAE)", f"{m['mae']:.2f}",
          delta=f"{m['mae'] - m['baseline_mae']:+.2f} vs référence", delta_color="inverse")
c3.metric("RMSE", f"{m['rmse']:.2f}",
          delta=f"{m['rmse'] - m['baseline_rmse']:+.2f} vs référence", delta_color="inverse")
c4.metric("R²", f"{m['r2']:.2f}", delta=f"{m['r2'] - m['baseline_r2']:+.2f} vs référence")

# ------------------------------------------------------------ valeurs réelles / prédites
st.subheader("Valeurs réelles et valeurs prédites")
df = pd.DataFrame({"Étude": res["labels"], "Valeur réelle": res["y_true"],
                   "Valeur prédite": res["y_pred"], "Année": res["years"]})
use_log = MEASURES[measure]["log"]
plot_df = df[(df["Valeur réelle"] > 0) & (df["Valeur prédite"] > 0)] if use_log else df
fig = px.scatter(plot_df, x="Valeur réelle", y="Valeur prédite", color="Année",
                 hover_name="Étude", log_x=use_log, log_y=use_log)
lo = float(min(plot_df["Valeur réelle"].min(), plot_df["Valeur prédite"].min()))
hi = float(max(plot_df["Valeur réelle"].max(), plot_df["Valeur prédite"].max()))
fig.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", name="Prédiction parfaite",
                         line=dict(dash="dash", color="grey")))
st.plotly_chart(fig)
st.caption("Plus les points sont proches de la ligne pointillée, meilleure est la prédiction."
           + (" Les deux axes sont en échelle logarithmique." if use_log else ""))

# ------------------------------------------------------------ importance des variables
st.subheader("Variables les plus utiles au modèle")
fi = res["feature_importance"].sort_values("importance")
fig2 = px.bar(fi, x="importance", y="feature", orientation="h",
              labels={"importance": "Erreur supplémentaire si la variable est mélangée", "feature": ""})
st.plotly_chart(fig2)

# ------------------------------------------------------------ explication
st.subheader("Interprétation")
top = ", ".join(res["feature_importance"]["feature"].head(3).str.lower())
if m["r2"] >= 0.5:
    quality = "Le modèle prédit assez bien cette mesure."
elif m["r2"] >= 0.2:
    quality = "Le modèle prédit cette mesure de façon modérée."
else:
    quality = "Le modèle prédit mal cette mesure : les variables disponibles l'expliquent peu."
st.write(f"{quality} En moyenne, il se trompe de **{m['mae']:.2f}**, contre **{m['baseline_mae']:.2f}** "
         f"pour la prédiction naïve (la médiane). Les variables les plus utiles sont : {top}.")
if measure == "number_of_cases":
    st.info("La taille de l'échantillon domine ce résultat : plus on examine de personnes, plus on trouve de cas.")
st.caption(f"Avec seulement {res['n_studies']} études, ces résultats sont indicatifs. Les études diffèrent par leur "
           "méthode, leur population et leur période : le modèle montre des associations, pas des causes.")