"""OLAP cube on the data warehouse, built with atoti (owner: Emna).

The cube has one fact per study (flattened from the star schema).
Operations: roll-up / drill-down (move along a hierarchy), slice (fix one member),
dice (restrict to several members) and pivot (a level in the columns).
Contract: build_cube(engine) -> (session, cube); query(...) -> DataFrame.
"""
import sys
from pathlib import Path

import atoti as tt
import numpy as np
import pandas as pd
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[1]

# hierarchy -> levels from the top (least detail) to the bottom (most detail)
HIERARCHIES = {
    "Geography": ["continent", "region", "country", "area"],
    "Period": ["decade", "year"],
    "Method": ["method_group", "method"],
    "Criterion": ["criterion_group", "criterion"],
    "AgeGroup": ["age_band"],
}
HIERARCHY_LABELS = {"Geography": "Géographie", "Period": "Période", "Method": "Méthode d'identification",
                    "Criterion": "Critère diagnostique", "AgeGroup": "Tranche d'âge"}
LEVEL_LABELS = {"continent": "Continent", "region": "Région", "country": "Pays", "area": "Zone",
                "decade": "Décennie", "year": "Année",
                "method_group": "Méthode (groupe)", "method": "Méthode (détail)",
                "criterion_group": "Critère (groupe)", "criterion": "Critère (détail)",
                "age_band": "Tranche d'âge"}
MEASURE_LABELS = {"contributors.COUNT": "Nombre d'études",
                  "Mean prevalence": "Prévalence moyenne / 1 000",
                  "Overall prevalence": "Prévalence globale / 1 000",
                  "Cases": "Nombre de cas",
                  "Examined": "Personnes examinées"}

TEXT_LEVELS = ["continent", "region", "country", "area", "method_group", "method",
               "criterion_group", "criterion", "age_band"]


# ------------------------------------------------------------------ data
def _prepare_flat(df):
    """Clean the flattened warehouse data before loading it in the cube."""
    if df.empty:
        raise ValueError("Le Data Warehouse est vide : lancez d'abord l'ETL.")
    df = df.copy()
    for col in TEXT_LEVELS:
        df[col] = df[col].fillna("Non renseigné").astype(str)
    year_num = pd.to_numeric(df["year"], errors="coerce")
    df["decade"] = year_num.map(lambda v: "Non renseigné" if pd.isna(v) else f"{int(v) // 10 * 10}s")
    df["year"] = year_num.map(lambda v: "Non renseigné" if pd.isna(v) else str(int(v)))
    for col in ["sample_size", "cases", "prevalence"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
    # overall prevalence = cases / people examined, only on studies having both values
    both = df["cases"].notna() & df["sample_size"].notna() & (df["sample_size"] > 0)
    df["cases_for_rate"] = np.where(both, df["cases"], 0.0)
    df["sample_for_rate"] = np.where(both, df["sample_size"], 0.0)
    return df


def load_flat(engine):
    query = text("""
        SELECT f.prevalence_key, g.continent, g.region, g.country, g.area,
               pub.year AS year, m.method_group, m.case_identification_method AS method,
               c.criterion_group, c.case_criterion AS criterion, a.age_band,
               f.sample_size, f.number_of_cases AS cases, f.asd_prevalence_per_1000 AS prevalence
        FROM fact_prevalence f
        LEFT JOIN dim_geography g ON f.geography_key = g.geography_key
        LEFT JOIN dim_method m ON f.method_key = m.method_key
        LEFT JOIN dim_criterion c ON f.criterion_key = c.criterion_key
        LEFT JOIN dim_age_group a ON f.age_group_key = a.age_group_key
        LEFT JOIN dim_date pub ON f.publication_year_key = pub.date_key
    """)
    with engine.connect() as conn:
        return _prepare_flat(pd.read_sql(query, conn))


# ------------------------------------------------------------------ cube
def build_cube(engine):
    """Create an atoti session and the cube. Returns (session, cube). Close the session when done."""
    df = load_flat(engine)
    session = tt.Session.start()
    try:
        table = session.read_pandas(df, keys={"prevalence_key"}, table_name="Prevalence")
        cube = session.create_cube(table, "Autism", mode="manual")
        h, m = cube.hierarchies, cube.measures
        for name, levels in HIERARCHIES.items():
            h[name] = [table[level] for level in levels]
        m["Cases"] = tt.agg.sum(table["cases"])
        m["Examined"] = tt.agg.sum(table["sample_size"])
        m["Mean prevalence"] = tt.agg.mean(table["prevalence"])
        m["Overall prevalence"] = (tt.agg.sum(table["cases_for_rate"])
                                   / tt.agg.sum(table["sample_for_rate"]) * 1000)
    except Exception:
        session.close()
        raise
    return session, cube


def close(session):
    try:
        session.close()
    except Exception:
        pass


# ------------------------------------------------------------------ OLAP operations
def level_names(hierarchy, depth):
    """Levels shown for a hierarchy at a given depth (1 = top level only)."""
    return HIERARCHIES[hierarchy][:depth]


def roll_up(hierarchy, depth):
    """Roll-up: one level less of detail (never above the top level)."""
    return max(1, depth - 1)


def drill_down(hierarchy, depth):
    """Drill-down: one level more of detail (never below the last level)."""
    return min(len(HIERARCHIES[hierarchy]), depth + 1)


def members(cube, level):
    """Sorted members of a level (for the slice / dice selectors)."""
    df = cube.query(cube.measures["contributors.COUNT"], levels=[cube.levels[level]]).reset_index()
    return sorted(df[level].dropna().unique().tolist())


def query(cube, measures, rows, columns=None, slice_=None, dice=None):
    """Pivot table.

    measures: cube measure names; rows / columns: level names;
    slice_: {level: one member}; dice: {level: [members]}.
    """
    l, m = cube.levels, cube.measures
    columns = list(columns or [])
    cond = None
    for level, value in (slice_ or {}).items():
        c = l[level] == value
        cond = c if cond is None else (cond & c)
    for level, values in (dice or {}).items():
        if values:
            c = l[level].isin(*values)
            cond = c if cond is None else (cond & c)

    df = cube.query(*[m[x] for x in measures], levels=[l[x] for x in list(rows) + columns], filter=cond)
    df = df.rename(columns=MEASURE_LABELS)
    if columns:
        df = df.unstack(columns)
        df.columns = [" | ".join(str(p) for p in (c if isinstance(c, tuple) else (c,)))
                      for c in df.columns.to_flat_index()]
    df.index = df.index.set_names([LEVEL_LABELS.get(n, n) for n in df.index.names])
    return df


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    from core.db_connection import get_engine

    session, cube = build_cube(get_engine())
    try:
        meas = ["contributors.COUNT", "Mean prevalence", "Overall prevalence"]
        print("\n1) Roll-up : par continent")
        print(query(cube, meas, level_names("Geography", 1)))
        print("\n2) Drill-down : Europe, par région puis pays")
        print(query(cube, meas, level_names("Geography", 3), slice_={"continent": "Europe"}).head(8))
        print("\n3) Dice : Asie et Europe, décennies 2000s et 2010s, décennies en colonnes")
        print(query(cube, ["Mean prevalence"], level_names("Geography", 1), columns=["decade"],
                    dice={"continent": ["Asia", "Europe"], "decade": ["2000s", "2010s"]}))
        print("\n4) Membres du niveau 'continent' :", members(cube, "continent"))
    finally:
        close(session)