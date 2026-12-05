
import streamlit as st
import plotly.express as px
from core.data_loader import load_dw_data
st.set_page_config(page_title="Dashboard", layout="wide")
st.title("📊 Autism Prevalence Dashboard")

df = load_dw_data()

# Préparer les filtres
countries = sorted(df["Country"].dropna().unique().tolist())
selected_countries = st.multiselect(
    "Filtrer par pays",
    options=countries,
    default=[]
)

filtered_df = df.copy()

if selected_countries:
    filtered_df = filtered_df[
        filtered_df["Country"].isin(selected_countries)
    ]

# Indicateurs
col1, col2, col3 = st.columns(3)

col1.metric("Nombre d'études", len(filtered_df))
col2.metric("Nombre de pays", filtered_df["Country"].nunique())
col3.metric(
    "Prévalence moyenne / 1 000",
    f"{filtered_df['ASD Prevalence Estimate per 1,000'].mean():.2f}"
)

# Prévalence par année
st.subheader("Prévalence estimée par année")

year_df = filtered_df.dropna(
    subset=["Year Published", "ASD Prevalence Estimate per 1,000"]
).copy()

year_df["Year Published"] = year_df["Year Published"].astype(str)

if not year_df.empty:
    fig_year = px.scatter(
        year_df,
        x="Year Published",
        y="ASD Prevalence Estimate per 1,000",
        color="Country",
        hover_data=["Title"],
        labels={
            "Year Published": "Année de publication",
            "ASD Prevalence Estimate per 1,000": "Estimation pour 1 000"
        }
    )
    st.plotly_chart(fig_year, use_container_width=True)
else:
    st.info("Aucune donnée disponible pour ce graphique.")

# Comparaison entre pays
st.subheader("Comparaison des estimations par pays")

country_df = (
    filtered_df.groupby("Country", as_index=False)
    ["ASD Prevalence Estimate per 1,000"]
    .mean()
    .sort_values("ASD Prevalence Estimate per 1,000", ascending=False)
    .head(15)
)

if not country_df.empty:
    fig_country = px.bar(
        country_df,
        x="Country",
        y="ASD Prevalence Estimate per 1,000",
        labels={
            "Country": "Pays",
            "ASD Prevalence Estimate per 1,000": "Moyenne pour 1 000"
        }
    )
    st.plotly_chart(fig_country, use_container_width=True)

# Méthodes d'identification
st.subheader("Études selon la méthode d'identification")

method_df = (
    filtered_df["Case Identification Method"]
    .fillna("Non renseignée")
    .value_counts()
    .reset_index()
)
method_df.columns = ["Méthode", "Nombre d'études"]

fig_method = px.bar(
    method_df.head(15),
    x="Nombre d'études",
    y="Méthode",
    orientation="h",
    labels={"Méthode": "Méthode d'identification"}
)
st.plotly_chart(fig_method, use_container_width=True)
