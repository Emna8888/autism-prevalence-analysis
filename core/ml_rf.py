"""Random forest prediction of a fact-table measure (owner: Emna).

Contract: train(engine, measure, params=None) -> dict(
    model_name, measure, measure_label, labels, y_true, y_pred, metrics, feature_importance, n_studies)

Evaluation = 5-fold cross-validation: every study is predicted by a model that
never saw it (out-of-fold predictions), compared with a naive baseline
(median of the training folds). With only ~190 studies this is more honest than
a single train/test split.
"""
import sys
import warnings

warnings.filterwarnings("ignore")
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[1]

# Measures that can be predicted: label + log-transform for skewed, non-negative values.
MEASURES = {
    "asd_prevalence_per_1000": {"label": "Prévalence ASD pour 1 000", "log": True},
    "number_of_cases": {"label": "Nombre de cas", "log": True},
    "male_female_ratio": {"label": "Ratio garçons / filles", "log": False},
    "iq_below_70_pct": {"label": "% de cas avec QI < 70", "log": False},
}

NUMERIC = ["publication_year", "study_duration", "sample_size", "age_min", "age_max"]
CATEGORICAL = ["continent", "region", "method_group", "criterion_group"]
FEATURE_LABELS = {
    "publication_year": "Année de publication",
    "study_duration": "Durée de l'étude (années)",
    "sample_size": "Taille de l'échantillon",
    "age_min": "Âge minimum",
    "age_max": "Âge maximum",
    "continent": "Continent",
    "region": "Région",
    "method_group": "Méthode d'identification (groupe)",
    "criterion_group": "Critère diagnostique (groupe)",
}
# Not used as features on purpose: number_of_cases and the confidence interval
# (they are computed from the prevalence itself, which would leak the answer).

DEFAULT_PARAMS = {"n_estimators": 100, "max_depth": None, "min_samples_leaf": 2,
                  "n_splits": 5, "random_state": 42}
MIN_STUDIES = 30


def load_dataset(engine, measure):
    """Read one row per study from the warehouse, with the target in column 'target'."""
    if measure not in MEASURES:
        raise ValueError(f"Mesure non prise en charge : {measure}")
    query = text(f"""
        SELECT s.author, pub.year AS publication_year,
               st.year AS start_year, en.year AS end_year,
               g.continent, g.region, m.method_group, c.criterion_group,
               a.age_min, a.age_max, f.sample_size, f.{measure} AS target
        FROM fact_prevalence f
        LEFT JOIN dim_study s ON f.study_key = s.study_key
        LEFT JOIN dim_geography g ON f.geography_key = g.geography_key
        LEFT JOIN dim_method m ON f.method_key = m.method_key
        LEFT JOIN dim_criterion c ON f.criterion_key = c.criterion_key
        LEFT JOIN dim_age_group a ON f.age_group_key = a.age_group_key
        LEFT JOIN dim_date pub ON f.publication_year_key = pub.date_key
        LEFT JOIN dim_date st ON f.study_start_year_key = st.date_key
        LEFT JOIN dim_date en ON f.study_end_year_key = en.date_key
        ORDER BY pub.year, s.author
    """)
    with engine.connect() as conn:
        return pd.read_sql(query, conn)


def _prepare(df, measure):
    df = df.copy()
    for col in ["publication_year", "start_year", "end_year", "age_min", "age_max", "sample_size", "target"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["study_duration"] = df["end_year"] - df["start_year"]
    for col in CATEGORICAL:
        df[col] = df[col].fillna("Unknown").astype(str)
    df = df.dropna(subset=["target"]).reset_index(drop=True)
    if len(df) < MIN_STUDIES:
        raise ValueError(f"Pas assez d'études avec une valeur pour « {MEASURES[measure]['label']} » "
                         f"({len(df)} trouvées, minimum {MIN_STUDIES}).")
    return df


def _build_model(p, log_target):
    pre = ColumnTransformer([
        ("num", SimpleImputer(strategy="median", keep_empty_features=True), NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])
    rf = RandomForestRegressor(n_estimators=p["n_estimators"], max_depth=p["max_depth"],
                               min_samples_leaf=p["min_samples_leaf"],
                               random_state=p["random_state"], n_jobs=-1)
    pipe = Pipeline([("pre", pre), ("rf", rf)])
    if log_target:
        return TransformedTargetRegressor(regressor=pipe, func=np.log1p, inverse_func=np.expm1)
    return pipe


def evaluate(df, measure, params=None):
    """Cross-validated random forest on a prepared dataframe (no database needed)."""
    p = {**DEFAULT_PARAMS, **(params or {})}
    df = _prepare(df, measure)
    X, y = df[NUMERIC + CATEGORICAL], df["target"]
    log_target = MEASURES[measure]["log"]

    kf = KFold(n_splits=min(p["n_splits"], len(df)), shuffle=True, random_state=p["random_state"])
    pred, base, importances = np.zeros(len(df)), np.zeros(len(df)), []
    for train_idx, test_idx in kf.split(X):
        model = _build_model(p, log_target).fit(X.iloc[train_idx], y.iloc[train_idx])
        pred[test_idx] = model.predict(X.iloc[test_idx])
        dummy = DummyRegressor(strategy="median").fit(X.iloc[train_idx], y.iloc[train_idx])
        base[test_idx] = dummy.predict(X.iloc[test_idx])
        pi = permutation_importance(model, X.iloc[test_idx], y.iloc[test_idx],
                                    scoring="neg_mean_absolute_error", n_repeats=5,
                                    random_state=p["random_state"])
        importances.append(pi.importances_mean)

    rmse = lambda a, b: float(np.sqrt(mean_squared_error(a, b)))
    metrics = {
        "mae": float(mean_absolute_error(y, pred)), "rmse": rmse(y, pred), "r2": float(r2_score(y, pred)),
        "baseline_mae": float(mean_absolute_error(y, base)), "baseline_rmse": rmse(y, base),
        "baseline_r2": float(r2_score(y, base)),
    }
    fi = pd.DataFrame({"feature": [FEATURE_LABELS[c] for c in X.columns],
                       "importance": np.mean(importances, axis=0)})
    fi = fi.sort_values("importance", ascending=False).reset_index(drop=True)

    labels = [f"{a} ({int(yr)})" if pd.notna(yr) else str(a)
              for a, yr in zip(df["author"], df["publication_year"])]
    return {"model_name": "Forêt aléatoire (random forest)", "measure": measure,
            "measure_label": MEASURES[measure]["label"], "labels": labels,
            "years": df["publication_year"].tolist(), "y_true": y.tolist(), "y_pred": pred.tolist(),
            "metrics": metrics, "feature_importance": fi, "n_studies": len(df)}


def train(engine, measure="asd_prevalence_per_1000", params=None):
    """Contract function used by the Prediction page."""
    return evaluate(load_dataset(engine, measure), measure, params)


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    from core.db_connection import get_engine

    for meas in ["asd_prevalence_per_1000"]:
        try:
            r = train(get_engine(), meas)
        except ValueError as e:
            print(f"\n{meas}: {e}")
            continue
        m = r["metrics"]
        print(f"\n=== {r['measure_label']} ({r['n_studies']} études) ===")
        print(f"Forêt aléatoire : MAE={m['mae']:.2f}  RMSE={m['rmse']:.2f}  R2={m['r2']:.2f}")
        print(f"Référence (médiane) : MAE={m['baseline_mae']:.2f}  RMSE={m['baseline_rmse']:.2f}  R2={m['baseline_r2']:.2f}")
        print(r["feature_importance"].head(5).to_string(index=False))