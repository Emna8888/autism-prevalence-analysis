"""ETL: loads the autism prevalence data warehouse using pygrametl.

Sources
  - Excel file with the prevalence studies (main source)
  - CSV lookup country -> region / continent (second source)

Public function (contract): run_etl(engine, source_paths, progress_cb=None) -> dict
"""
import logging
import os
import re
import time
from pathlib import Path

import pandas as pd
import pygrametl
from pygrametl.tables import CachedDimension, FactTable

ROOT = Path(__file__).resolve().parents[1]
log = logging.getLogger("etl")

NUM = re.compile(r"\d+(?:\.\d+)?")
COUNTRY_FIXES = {"United Kindgom": "United Kingdom"}

FACT_KEYS = ["study_key", "geography_key", "method_key", "criterion_key", "age_group_key",
             "publication_year_key", "study_start_year_key", "study_end_year_key"]
FACT_MEASURES = ["sample_size", "number_of_cases", "asd_prevalence_per_1000", "ci_lower", "ci_upper",
                 "male_female_ratio", "iq_below_70_pct", "adaptive_below_70_pct", "non_verbal_pct",
                 "diagnosis_mean_age_months", "diagnosis_median_age_months"]
ALL_TABLES = ["dim_date", "dim_geography", "dim_method", "dim_criterion",
              "dim_age_group", "dim_study", "fact_prevalence"]


# ---------------------------------------------------------------- cleaning helpers
def clean_none(v):
    """Return None for NaN / empty values."""
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    return v


def fix_text(v):
    """Strip spaces and repair broken accents (e.g. 'Ã…arhus' -> 'Århus')."""
    v = clean_none(v)
    if v is None:
        return None
    s = str(v).strip()
    try:
        s = s.encode("cp1252").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    return s or None


def to_num(v):
    """Number from a cell; for text cells, the first number found."""
    v = clean_none(v)
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = NUM.search(str(v))
    return float(m.group()) if m else None


def parse_age(v):
    """'8 to 10' -> (8.0, 10.0); '7' -> (7.0, 7.0); '1.5 to 5 .5' -> (1.5, 5.5)."""
    v = clean_none(v)
    if v is None:
        return None, None
    s = re.sub(r"(\d)\s+\.(\d)", r"\1.\2", str(v))
    nums = [float(x) for x in NUM.findall(s)]
    if not nums:
        return None, None
    return nums[0], nums[-1]


def age_band(lo, hi):
    if lo is None:
        return None
    if hi <= 5:
        return "Preschool (0-5)"
    if lo >= 12:
        return "Adolescent (12+)"
    if lo >= 6 and hi <= 11:
        return "School age (6-11)"
    return "Broad range"


def parse_years(v):
    """'1962-1967' -> (1962, 1967); '1964' -> (1964, 1964)."""
    v = clean_none(v)
    if v is None:
        return None, None
    s = str(v)
    m = re.search(r"(\d{4})\s*-\s*(\d{4})", s)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"\d{4}", s)
    if m:
        return int(m.group()), int(m.group())
    return None, None


def parse_ci(v):
    """'0.32 - 0.62' -> (0.32, 0.62)."""
    v = clean_none(v)
    if v is None:
        return None, None
    nums = [float(x) for x in NUM.findall(str(v))]
    if len(nums) >= 2:
        return nums[0], nums[1]
    return None, None


def method_group(text):
    """Group by the FIRST source listed (primary identification source)."""
    first = text.split(";")[0].strip().lower()
    if first.startswith("health records"):
        return "Health records"
    if "registry" in first:
        return "Registry"
    if first.startswith("survey"):
        return "Survey"
    if first.startswith("education records"):
        return "Education records"
    if first.startswith("service provider"):
        return "Service provider records"
    return "Other"


def criterion_group(text):
    """Priority: DSM > ICD > Kanner/Rutter > clinical interpretation > other."""
    t = text.lower()
    if "dsm" in t or "dms" in t:       # 'dms' = typo present in the data
        return "DSM"
    if "icd" in t:
        return "ICD"
    if "kanner" in t or "rutter" in t:
        return "Kanner/Rutter"
    if "clinical" in t or "clinician" in t:
        return "Clinical interpretation"
    return "Other"


def to_int(x):
    return None if x is None else int(round(x))


# ---------------------------------------------------------------- transformation
def transform_row(r, region_of, continent_of, warnings):
    author, title = fix_text(r["Author"]), fix_text(r["Title"])
    country = fix_text(r["Country"])
    if not author or not title or not country:
        raise ValueError("missing author, title or country")
    country = COUNTRY_FIXES.get(country, country)
    if country not in region_of:
        warnings.append(f"Country '{country}' not in lookup file (region set to 'Unknown')")

    method = fix_text(r["Case Identification Method"]) or "Not specified"
    criterion = fix_text(r["Case Criterion"]) or "Not specified"
    age_lo, age_hi = parse_age(r["Age Range"])
    start, end = parse_years(r["Study Years"])
    ci_lo, ci_hi = parse_ci(r["Confidence Interval (CI)"])
    if ci_lo is not None and ci_lo > ci_hi:
        warnings.append(f"{author}: CI lower > upper, CI ignored")
        ci_lo = ci_hi = None

    prevalence = to_num(r["ASD Prevalence Estimate per 1,000"])
    if prevalence is not None and prevalence < 0:
        prevalence = None

    return {
        "author": author, "title": title,
        "publication_link": fix_text(r["Link to Publication"]),
        "autism_types_included": fix_text(r["Autism Types Included"]) or "Not specified",
        "country": country,
        "area": fix_text(r["Area(s)"]) or "Not specified",
        "region": region_of.get(country, "Unknown"),
        "continent": continent_of.get(country, "Unknown"),
        "case_identification_method": method, "method_group": method_group(method),
        "case_criterion": criterion, "criterion_group": criterion_group(criterion),
        "age_min": age_lo, "age_max": age_hi, "age_band": age_band(age_lo, age_hi),
        "publication_year_key": to_int(to_num(r["Year Published"])),
        "study_start_year_key": start, "study_end_year_key": end,
        "sample_size": to_int(to_num(r["Sample Size"])),
        "number_of_cases": to_int(to_num(r["Number of Cases"])),
        "asd_prevalence_per_1000": prevalence,
        "ci_lower": ci_lo, "ci_upper": ci_hi,
        "male_female_ratio": to_num(r["Male:Female Sex Ratio"]),
        "iq_below_70_pct": to_num(r["IQ Score <70 (%)"]),
        "adaptive_below_70_pct": to_num(r["Adaptive Score <70 (%)"]),
        "non_verbal_pct": to_num(r["Non-Verbal or Minimally Verbal (%)"]),
        "diagnosis_mean_age_months": to_num(r["Diagnosis Mean Age (months)"]),
        "diagnosis_median_age_months": to_num(r["Diagnosis Median Age (months)"]),
    }


# ---------------------------------------------------------------- main ETL
def _run_etl_core(engine, source_paths, progress_cb=None):
    """Load the data warehouse. Returns dict(status, rows_per_table, errors, warnings, log, duration_s)."""
    t0 = time.time()
    logs, errors, warnings = [], [], []
    rows_per_table = {}
    raw = None

    def step(fraction, message):
        logs.append(message)
        log.info(message)
        if progress_cb:
            progress_cb(fraction, message)

    try:
        paths = [str(p) for p in source_paths]
        for p in paths:
            if not os.path.exists(p):
                raise FileNotFoundError(f"Source file not found: {p}")
        studies_path = next((p for p in paths if p.lower().endswith((".xlsx", ".xls"))), None)
        lookup_path = next((p for p in paths if p.lower().endswith(".csv")), None)
        if studies_path is None:
            raise FileNotFoundError("No Excel file with the studies was selected")

        # ---- extract
        step(0.05, f"Reading studies: {Path(studies_path).name}")
        df = pd.read_excel(studies_path)
        step(0.08, f"{len(df)} rows, {len(df.columns)} columns read")
        region_of, continent_of = {}, {}
        if lookup_path:
            step(0.10, f"Reading lookup: {Path(lookup_path).name}")
            lk = pd.read_csv(lookup_path)
            region_of = dict(zip(lk["country"], lk["region"]))
            continent_of = dict(zip(lk["country"], lk["continent"]))
        else:
            warnings.append("No country lookup file: regions set to 'Unknown'")

        # ---- transform
        step(0.15, "Cleaning and transforming rows")
        rows = []
        for i, r in df.iterrows():
            try:
                rows.append(transform_row(r, region_of, continent_of, warnings))
            except Exception as e:                       # skip the bad row, keep going
                errors.append(f"Excel row {i + 2} skipped: {e}")
        step(0.25, f"{len(rows)} rows ready, {len(errors)} skipped")

        # ---- load
        raw = engine.raw_connection()
        pg = raw.driver_connection
        conn = pygrametl.ConnectionWrapper(connection=pg)

        cur = pg.cursor()
        cur.execute("TRUNCATE " + ", ".join(ALL_TABLES) + " RESTART IDENTITY CASCADE")
        cur.close()
        step(0.28, "Warehouse tables emptied")

        dim_date = CachedDimension(name="dim_date", key="date_key", attributes=["year", "decade"],
                                   lookupatts=["year"], targetconnection=conn)
        dim_geo = CachedDimension(name="dim_geography", key="geography_key",
                                  attributes=["country", "area", "region", "continent"],
                                  lookupatts=["country", "area"], targetconnection=conn)
        dim_method = CachedDimension(name="dim_method", key="method_key",
                                     attributes=["case_identification_method", "method_group"],
                                     lookupatts=["case_identification_method"], targetconnection=conn)
        dim_crit = CachedDimension(name="dim_criterion", key="criterion_key",
                                   attributes=["case_criterion", "criterion_group"],
                                   lookupatts=["case_criterion"], targetconnection=conn)
        dim_age = CachedDimension(name="dim_age_group", key="age_group_key",
                                  attributes=["age_min", "age_max", "age_band"],
                                  lookupatts=["age_min", "age_max"], targetconnection=conn)
        dim_study = CachedDimension(name="dim_study", key="study_key",
                                    attributes=["author", "title", "publication_link", "autism_types_included"],
                                    lookupatts=["author", "title"], targetconnection=conn)
        fact = FactTable(name="fact_prevalence", keyrefs=FACT_KEYS, measures=FACT_MEASURES,
                         targetconnection=conn)

        step(0.30, "Loading dim_date")
        years = set()
        for r in rows:
            for k in ("publication_year_key", "study_start_year_key", "study_end_year_key"):
                if r[k] is not None:
                    years.add(r[k])
        for y in sorted(years):
            dim_date.insert({"date_key": y, "year": y, "decade": y // 10 * 10})

        step(0.40, "Loading dimensions and fact table")
        for n, r in enumerate(rows, start=1):
            r["study_key"] = dim_study.ensure(r)
            r["geography_key"] = dim_geo.ensure(r)
            r["method_key"] = dim_method.ensure(r)
            r["criterion_key"] = dim_crit.ensure(r)
            r["age_group_key"] = dim_age.ensure(r) if r["age_min"] is not None else None
            fact.insert(r)
            if n % 25 == 0 or n == len(rows):
                step(0.40 + 0.50 * n / len(rows), f"{n}/{len(rows)} studies loaded")

        conn.commit()

        cur = pg.cursor()
        for t in ALL_TABLES:
            cur.execute(f"SELECT COUNT(*) FROM {t}")
            rows_per_table[t] = cur.fetchone()[0]
        cur.close()
        step(1.0, "ETL finished: " + ", ".join(f"{t}={n}" for t, n in rows_per_table.items()))
        status = "success"

    except Exception as e:
        status = "failed"
        errors.append(f"{type(e).__name__}: {e}")
        log.error(errors[-1])
        try:
            if raw is not None:
                raw.driver_connection.rollback()
        except Exception:
            pass
    finally:
        if raw is not None:
            raw.close()

    return {"status": status, "rows_per_table": rows_per_table, "errors": errors,
            "warnings": sorted(set(warnings)), "log": logs, "duration_s": round(time.time() - t0, 2)}


from datetime import datetime

from sqlalchemy import text

LOG_DDL = """
CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id         SERIAL PRIMARY KEY,
    started_at     TIMESTAMP NOT NULL,
    status         VARCHAR(20) NOT NULL,
    duration_s     NUMERIC(8,2),
    studies_loaded INT,
    skipped_rows   INT,
    warnings       INT,
    sources        TEXT
)"""


def _log_run(engine, started_at, report, source_paths):
    """Save one line in etl_run_log. Never raises: logging must not break the ETL."""
    try:
        with engine.begin() as conn:
            conn.execute(text(LOG_DDL))
            conn.execute(text(
                "INSERT INTO etl_run_log (started_at, status, duration_s, studies_loaded, "
                "skipped_rows, warnings, sources) VALUES (:s, :st, :d, :n, :e, :w, :src)"),
                {"s": started_at, "st": report["status"], "d": report["duration_s"],
                 "n": report["rows_per_table"].get("fact_prevalence", 0),
                 "e": len(report["errors"]), "w": len(report["warnings"]),
                 "src": ", ".join(Path(str(p)).name for p in source_paths)})
    except Exception as e:
        log.warning("Could not write ETL history: %s", e)


def get_history(engine, limit=20):
    """Last ETL runs as a DataFrame (empty if there is no run yet)."""
    try:
        with engine.connect() as conn:
            return pd.read_sql(
                text("SELECT started_at, status, duration_s, studies_loaded, skipped_rows, warnings, sources "
                     "FROM etl_run_log ORDER BY run_id DESC LIMIT :n"), conn, params={"n": limit})
    except Exception:
        return pd.DataFrame()


def run_etl(engine, source_paths, progress_cb=None):
    """Contract function: run the ETL and record the run in the history table."""
    started_at = datetime.now()
    report = _run_etl_core(engine, source_paths, progress_cb)
    _log_run(engine, started_at, report, source_paths)
    return report
if __name__ == "__main__":
    from dotenv import load_dotenv
    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL

    logging.basicConfig(level=logging.WARNING)
    load_dotenv(ROOT / ".env")
    url = URL.create("postgresql+psycopg2", username=os.getenv("DB_USER"),
                     password=os.getenv("DB_PASSWORD"), host=os.getenv("DB_HOST", "localhost"),
                     port=int(os.getenv("DB_PORT", "5432")), database=os.getenv("DB_NAME"))
    result = run_etl(create_engine(url),
                     [ROOT / "data" / "autism_prevalence.xlsx", ROOT / "reference" / "country_region.csv"],
                     progress_cb=lambda f, m: print(f"[{f:>4.0%}] {m}"))
    print("\nStatus:", result["status"], "| duration:", result["duration_s"], "s")
    print("Rows:", result["rows_per_table"])
    for w in result["warnings"]:
        print("WARNING:", w)
    for e in result["errors"]:
        print("ERROR:", e)