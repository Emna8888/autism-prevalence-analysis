
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_anomalies(df):
    """
    Repère les estimations de prévalence statistiquement atypiques.
    Ne supprime aucune ligne et conserve les données originales.
    """
    prevalence_col = "ASD Prevalence Estimate per 1,000"

    result = df.copy()
    result[prevalence_col] = pd.to_numeric(
        result[prevalence_col], errors="coerce"
    )

    valid_mask = result[prevalence_col].notna()
    result["Anomaly"] = "Non évaluée"

    if valid_mask.sum() < 10:
        result.loc[valid_mask, "Anomaly"] = "Données insuffisantes"
        return result

    model = IsolationForest(
        contamination=0.05,
        random_state=42
    )

    values = result.loc[valid_mask, [prevalence_col]]
    predictions = model.fit_predict(values)

    result.loc[valid_mask, "Anomaly"] = [
        "Anomalie" if prediction == -1 else "Normale"
        for prediction in predictions
    ]

    return result

