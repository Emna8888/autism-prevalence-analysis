"""Extra dashboard elements: robust KPIs and prevalence-by-decade chart (owner: Emna).

Pure functions (no Streamlit): they receive the filtered DataFrame of the dashboard page.
"""
import pandas as pd
import plotly.express as px

PREV = "ASD Prevalence Estimate per 1,000"


def _num(df, col):
    return pd.to_numeric(df[col], errors="coerce") if col in df.columns else pd.Series(dtype=float)


def extra_kpis(df):
    """List of (label, text) for 3 extra indicators.

    Prevalence is not additive, so the overall rate is recomputed as
    total cases / total people examined * 1000 (only studies having both values).
    """
    prev = _num(df, PREV).dropna()
    median = f"{prev.median():.2f}" if not prev.empty else "N/A"

    both = pd.DataFrame({"cases": _num(df, "Number of Cases"), "sample": _num(df, "Sample Size")}).dropna()
    both = both[both["sample"] > 0]
    if both.empty:
        pooled, examined = "N/A", "N/A"
    else:
        pooled = f"{both['cases'].sum() / both['sample'].sum() * 1000:.2f}"
        examined = f"{int(both['sample'].sum()):,}".replace(",", " ")
    return [("Prévalence médiane / 1 000", median),
            ("Prévalence globale (cas ÷ personnes examinées)", pooled),
            ("Personnes examinées (somme)", examined)]


def chart_by_decade(df):
    """Box plot of the prevalence estimates by decade of publication (None if no data)."""
    d = pd.DataFrame({"year": _num(df, "Year Published"), "prev": _num(df, PREV)}).dropna()
    d = d[d["prev"] > 0]
    if d.empty:
        return None
    d["Décennie"] = (d["year"] // 10 * 10).astype(int).astype(str) + "s"
    d = d.sort_values("year")
    fig = px.box(d, x="Décennie", y="prev", points="all", log_y=True,
                 labels={"prev": "Prévalence estimée pour 1 000 (échelle logarithmique)"})
    fig.update_layout(xaxis_title="Décennie de publication", showlegend=False)
    return fig