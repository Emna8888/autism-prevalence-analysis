
import streamlit as st
import plotly.express as px

from core.data_loader import load_dw_data
from core.anomaly_detection import detect_anomalies

st.set_page_config(page_title="Anomaly Detection", layout="wide")
st.title("🚨 Détection des estimations atypiques")

df = load_dw_data()
result = detect_anomalies(df)

anomalies = result[result["Anomaly"] == "Anomalie"]

col1, col2 = st.columns(2)
col1.metric("Études analysées", int(result["Anomaly"].isin(
    ["Normale", "Anomalie"]
).sum()))
col2.metric("Estimations atypiques", len(anomalies))

st.info(
    "Une anomalie statistique est une valeur à examiner. "
    "Elle ne prouve pas que l'étude contient une erreur."
)

st.subheader("Distribution des estimations")

valid = result[result["Anomaly"].isin(["Normale", "Anomalie"])]

if not valid.empty:
    fig = px.scatter(
        valid,
        x="Year Published",
        y="ASD Prevalence Estimate per 1,000",
        color="Anomaly",
        hover_data=["Country", "Title"],
        title="Estimations atypiques par année"
    )
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Études signalées")

if anomalies.empty:
    st.success("Aucune anomalie détectée avec les paramètres actuels.")
else:
    st.dataframe(
        anomalies[
            [
                "Country",
                "Year Published",
                "Title",
                "ASD Prevalence Estimate per 1,000",
                "Anomaly"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

st.caption(
    "Méthode : Isolation Forest, contamination fixée à 5 %. "
    "Les données sources ne sont pas modifiées."
)
