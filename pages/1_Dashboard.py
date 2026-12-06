import streamlit as st
import pandas as pd
import plotly.express as px

from core.data_loader import load_dw_data
from core.dashboard_extra import chart_by_decade, extra_kpis

st.set_page_config(page_title="Dashboard", layout="wide")
st.title("📊 Autism Prevalence Dashboard")
st.caption("Analyse des estimations de prévalence du TSA dans les études scientifiques.")

# Charger les données depuis PostgreSQL
df = load_dw_data()

if df.empty:
    st.warning(
        "Aucune étude disponible dans le Data Warehouse. "
        "Vérifiez le chargement des données par l'ETL."
    )
    st.stop()

# Préparer les colonnes utilisées pour les analyses
required_columns = [
    "Country",
    "Year Published",
    "ASD Prevalence Estimate per 1,000",
    "Case Identification Method",
]

missing_columns = [col for col in required_columns if col not in df.columns]

if missing_columns:
    st.error(
        "Colonnes manquantes dans les données : "
        + ", ".join(missing_columns)
    )
    st.stop()

df = df.copy()

df["Year Published"] = pd.to_numeric(
    df["Year Published"], errors="coerce"
)

df["ASD Prevalence Estimate per 1,000"] = pd.to_numeric(
    df["ASD Prevalence Estimate per 1,000"], errors="coerce"
)

# --------------------------------------------------
# 1. FILTRES
# --------------------------------------------------
st.subheader("Filtres")

filter_col1, filter_col2, filter_col3 = st.columns(3)

with filter_col1:
    countries = sorted(
        df["Country"].dropna().astype(str).unique().tolist()
    )
    selected_countries = st.multiselect(
        "Pays",
        options=countries,
        default=[],
        help="Aucun pays sélectionné signifie tous les pays."
    )

with filter_col2:
    methods = sorted(
        df["Case Identification Method"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )
    selected_methods = st.multiselect(
        "Méthode d'identification",
        options=methods,
        default=[],
        help="Aucune méthode sélectionnée signifie toutes les méthodes."
    )

with filter_col3:
    valid_years = df["Year Published"].dropna()

    if not valid_years.empty:
        min_year = int(valid_years.min())
        max_year = int(valid_years.max())

        if min_year < max_year:
            selected_period = st.slider(
                "Période de publication",
                min_value=min_year,
                max_value=max_year,
                value=(min_year, max_year),
                step=1
            )
        else:
            selected_period = (min_year, max_year)
            st.info(f"Année disponible : {min_year}")
    else:
        selected_period = None
        st.info("Années de publication non disponibles.")

# Appliquer les filtres
filtered_df = df.copy()

if selected_countries:
    filtered_df = filtered_df[
        filtered_df["Country"].astype(str).isin(selected_countries)
    ]

if selected_methods:
    filtered_df = filtered_df[
        filtered_df["Case Identification Method"]
        .astype(str)
        .isin(selected_methods)
    ]

if selected_period is not None:
    filtered_df = filtered_df[
        filtered_df["Year Published"].between(
            selected_period[0],
            selected_period[1]
        )
    ]

# --------------------------------------------------
# 2. INDICATEURS
# --------------------------------------------------
st.subheader("Indicateurs clés")

col1, col2, col3 = st.columns(3)

col1.metric("Nombre d'études", len(filtered_df))
col2.metric("Nombre de pays", filtered_df["Country"].nunique())

prevalence_mean = filtered_df[
    "ASD Prevalence Estimate per 1,000"
].mean()

col3.metric(
    "Prévalence moyenne / 1 000",
    f"{prevalence_mean:.2f}" if pd.notna(prevalence_mean) else "N/A"
)
extra = extra_kpis(filtered_df)
for column, (label, value) in zip(st.columns(len(extra)), extra):
    column.metric(label, value)
if filtered_df.empty:
    st.warning(
        "Aucune étude ne correspond aux filtres sélectionnés. "
        "Modifiez les filtres pour afficher les graphiques."
    )
    st.stop()

# --------------------------------------------------
# 3. COURBE : ÉVOLUTION DE LA PRÉVALENCE
# --------------------------------------------------
st.subheader("1. Évolution de la prévalence moyenne par année")

year_df = filtered_df.dropna(
    subset=[
        "Year Published",
        "ASD Prevalence Estimate per 1,000"
    ]
).copy()

if not year_df.empty:
    # Une moyenne par année pour obtenir une courbe lisible
    trend_df = (
        year_df.groupby("Year Published", as_index=False)
        ["ASD Prevalence Estimate per 1,000"]
        .mean()
        .sort_values("Year Published")
    )

    fig_year = px.line(
        trend_df,
        x="Year Published",
        y="ASD Prevalence Estimate per 1,000",
        markers=True,
        labels={
            "Year Published": "Année de publication",
            "ASD Prevalence Estimate per 1,000":
                "Prévalence moyenne pour 1 000"
        }
    )

    fig_year.update_layout(
        xaxis_title="Année de publication",
        yaxis_title="Prévalence moyenne pour 1 000"
    )

    st.plotly_chart(fig_year, use_container_width=True)
else:
    st.info("Aucune année ou estimation de prévalence disponible.")

# --------------------------------------------------
# 4. HISTOGRAMME : DISTRIBUTION DES ESTIMATIONS
# --------------------------------------------------
st.subheader("2. Distribution des estimations de prévalence")

hist_df = filtered_df.dropna(
    subset=["ASD Prevalence Estimate per 1,000"]
).copy()

if not hist_df.empty:
    fig_hist = px.histogram(
        hist_df,
        x="ASD Prevalence Estimate per 1,000",
        nbins=15,
        labels={
            "ASD Prevalence Estimate per 1,000":
                "Prévalence estimée pour 1 000",
            "count": "Nombre d'études"
        }
    )

    fig_hist.update_layout(
        xaxis_title="Prévalence estimée pour 1 000",
        yaxis_title="Nombre d'études"
    )

    st.plotly_chart(fig_hist, use_container_width=True)
else:
    st.info("Aucune estimation disponible pour l'histogramme.")

# --------------------------------------------------
# 5. BARRES : COMPARAISON ENTRE PAYS
# --------------------------------------------------
st.subheader("3. Comparaison de la prévalence moyenne par pays")

country_df = (
    filtered_df.dropna(
        subset=["Country", "ASD Prevalence Estimate per 1,000"]
    )
    .groupby("Country", as_index=False)
    ["ASD Prevalence Estimate per 1,000"]
    .mean()
    .sort_values(
        "ASD Prevalence Estimate per 1,000",
        ascending=False
    )
    .head(15)
)

if not country_df.empty:
    fig_country = px.bar(
        country_df,
        x="Country",
        y="ASD Prevalence Estimate per 1,000",
        labels={
            "Country": "Pays",
            "ASD Prevalence Estimate per 1,000":
                "Prévalence moyenne pour 1 000"
        }
    )

    st.plotly_chart(fig_country, use_container_width=True)
else:
    st.info("Aucune donnée disponible pour comparer les pays.")

# --------------------------------------------------
# 6. NOMBRE D'ÉTUDES PAR MÉTHODE
# --------------------------------------------------
st.subheader("Nombre d'études par méthode d'identification")

method_df = (
    filtered_df["Case Identification Method"]
    .fillna("Non renseignée")
    .value_counts()
    .rename_axis("Méthode")
    .reset_index(name="Nombre d'études")
    .head(15)
)

if not method_df.empty:
    fig_method = px.bar(
        method_df.sort_values("Nombre d'études"),
        x="Nombre d'études",
        y="Méthode",
        orientation="h",
        labels={
            "Méthode": "Méthode d'identification",
            "Nombre d'études": "Nombre d'études"
        }
    )

    st.plotly_chart(fig_method, use_container_width=True)
# --------------------------------------------------
# 7. DISTRIBUTION PAR DÉCENNIE
# --------------------------------------------------
st.subheader("4. Distribution de la prévalence par décennie")

fig_decade = chart_by_decade(filtered_df)
if fig_decade is not None:
    st.plotly_chart(fig_decade, use_container_width=True)
    st.caption("Chaque point est une étude ; la boîte résume la médiane et la dispersion de la décennie.")
else:
    st.info("Aucune donnée disponible pour la distribution par décennie.")
    
st.caption(
    "Source : Data Warehouse PostgreSQL. "
    "Les estimations de prévalence sont des mesures non additives ; "
    "les comparaisons présentées utilisent leur moyenne."
)
