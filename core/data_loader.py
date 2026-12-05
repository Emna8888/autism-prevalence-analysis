
from pathlib import Path
import pandas as pd
import streamlit as st
from sqlalchemy import text
from core.db_connection import get_engine

# Racine du projet
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "Projet1.xlsx"


@st.cache_data
def load_data():
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Fichier Excel introuvable : {DATA_PATH}"
        )

    return pd.read_excel(DATA_PATH, sheet_name="Projet1")



@st.cache_data(ttl=60)
def load_dw_data():
    query = text("""
        SELECT
            s.author AS "Author",
            s.title AS "Title",
            pub.year AS "Year Published",
            g.country AS "Country",
            g.area AS "Area(s)",
            a.age_band AS "Age Range",
            start_date.year AS "Study Start Year",
            end_date.year AS "Study End Year",
            m.case_identification_method AS "Case Identification Method",
            c.case_criterion AS "Case Criterion",
            f.sample_size AS "Sample Size",
            f.number_of_cases AS "Number of Cases",
            f.asd_prevalence_per_1000
                AS "ASD Prevalence Estimate per 1,000",
            f.ci_lower AS "CI Lower",
            f.ci_upper AS "CI Upper",
            f.male_female_ratio AS "Male:Female Sex Ratio",
            f.iq_below_70_pct AS "IQ Score <70 (%)",
            f.adaptive_below_70_pct AS "Adaptive Score <70 (%)",
            f.non_verbal_pct AS "Non-Verbal or Minimally Verbal (%)",
            f.diagnosis_mean_age_months AS "Diagnosis Mean Age (months)",
            f.diagnosis_median_age_months AS "Diagnosis Median Age (months)"
        FROM fact_prevalence f
        LEFT JOIN dim_study s
            ON f.study_key = s.study_key
        LEFT JOIN dim_geography g
            ON f.geography_key = g.geography_key
        LEFT JOIN dim_method m
            ON f.method_key = m.method_key
        LEFT JOIN dim_criterion c
            ON f.criterion_key = c.criterion_key
        LEFT JOIN dim_age_group a
            ON f.age_group_key = a.age_group_key
        LEFT JOIN dim_date pub
            ON f.publication_year_key = pub.date_key
        LEFT JOIN dim_date start_date
            ON f.study_start_year_key = start_date.date_key
        LEFT JOIN dim_date end_date
            ON f.study_end_year_key = end_date.date_key
        ORDER BY pub.year, g.country
    """)

    engine = get_engine()

    with engine.connect() as connection:
        return pd.read_sql(query, connection)
