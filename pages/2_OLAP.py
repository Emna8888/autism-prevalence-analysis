
import streamlit as st
import pandas as pd
import plotly.express as px
from core.data_loader import load_dw_data
st.set_page_config(page_title="OLAP Analysis", layout="wide")
st.title("🔎 OLAP — Analyse multidimensionnelle")

df = load_dw_data()

YEAR = "Year Published"
COUNTRY = "Country"
METHOD = "Case Identification Method"
PREVALENCE = "ASD Prevalence Estimate per 1,000"

# Préparation des données
df[YEAR] = pd.to_numeric(df[YEAR], errors="coerce")
df[PREVALENCE] = pd.to_numeric(df[PREVALENCE], errors="coerce")

st.markdown("""
Explore les études selon plusieurs dimensions :
- **Slice** : sélectionner une année.
- **Dice** : combiner plusieurs filtres.
- **Drill-down** : détailler les résultats par pays ou méthode.
""")

st.sidebar.header("Filtres OLAP")

years = sorted(df[YEAR].dropna().astype(int).unique().tolist())
countries = sorted(df[COUNTRY].dropna().unique().tolist())
methods = sorted(df[METHOD].dropna().unique().tolist())

selected_years = st.sidebar.multiselect(
    "Années de publication",
    options=years,
    default=[]
)

selected_countries = st.sidebar.multiselect(
    "Pays",
    options=countries,
    default=[]
)

selected_methods = st.sidebar.multiselect(
    "Méthodes d'identification",
    options=methods,
    default=[]
)

filtered = df.copy()

if selected_years:
    filtered = filtered[filtered[YEAR].isin(selected_years)]

if selected_countries:
    filtered = filtered[filtered[COUNTRY].isin(selected_countries)]

if selected_methods:
    filtered = filtered[filtered[METHOD].isin(selected_methods)]

st.subheader("Résultats de l'exploration")

col1, col2, col3 = st.columns(3)

col1.metric("Études sélectionnées", len(filtered))
col2.metric("Pays représentés", filtered[COUNTRY].nunique())
col3.metric(
    "Prévalence moyenne estimée / 1 000",
    (
        f"{filtered[PREVALENCE].mean():.2f}"
        if filtered[PREVALENCE].notna().any()
        else "N/A"
    )
)

st.divider()

# Slice : analyse d'une année
st.subheader("1. Slice — Analyse d'une année")

if years:
    slice_year = st.selectbox("Choisir une année", years)

    slice_df = df[df[YEAR] == slice_year]

    st.write(f"Nombre d'études publiées en {slice_year} : {len(slice_df)}")

    st.dataframe(
        slice_df[[COUNTRY, YEAR, METHOD, PREVALENCE, "Title"]],
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("Aucune année disponible.")

st.divider()

# Dice : croiser les dimensions
st.subheader("2. Dice — Comparaison selon les filtres")

if not filtered.empty:
    dice_df = (
        filtered.groupby(COUNTRY, as_index=False)
        .agg(
            Nombre_etudes=(PREVALENCE, "count"),
            Prevalence_moyenne=(PREVALENCE, "mean")
        )
        .sort_values("Prevalence_moyenne", ascending=False)
    )

    fig_dice = px.bar(
        dice_df,
        x=COUNTRY,
        y="Prevalence_moyenne",
        hover_data=["Nombre_etudes"],
        title="Prévalence moyenne estimée par pays",
        labels={
            COUNTRY: "Pays",
            "Prevalence_moyenne": "Estimation moyenne / 1 000",
            "Nombre_etudes": "Nombre d'estimations disponibles"
        }
    )

    st.plotly_chart(fig_dice, use_container_width=True)
else:
    st.warning("Aucune étude ne correspond aux filtres sélectionnés.")

st.divider()

# Drill-down : détail par méthode
st.subheader("3. Drill-down — Détail par méthode")

if not filtered.empty:
    drill_df = (
        filtered.groupby([COUNTRY, METHOD], dropna=False)
        .agg(
            Nombre_etudes=(PREVALENCE, "count"),
            Prevalence_moyenne=(PREVALENCE, "mean")
        )
        .reset_index()
    )

    drill_df[METHOD] = drill_df[METHOD].fillna("Non renseignée")

    st.dataframe(
        drill_df.sort_values("Nombre_etudes", ascending=False),
        use_container_width=True,
        hide_index=True
    )

st.caption(
    "Les résultats décrivent les études sélectionnées. "
    "Ils ne constituent pas automatiquement une estimation mondiale."
)
