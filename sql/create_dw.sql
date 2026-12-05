-- Data warehouse: autism prevalence analysis (star schema)
-- Re-runnable: drops and recreates everything.

DROP TABLE IF EXISTS fact_prevalence CASCADE;
DROP TABLE IF EXISTS dim_date CASCADE;
DROP TABLE IF EXISTS dim_geography CASCADE;
DROP TABLE IF EXISTS dim_method CASCADE;
DROP TABLE IF EXISTS dim_criterion CASCADE;
DROP TABLE IF EXISTS dim_age_group CASCADE;
DROP TABLE IF EXISTS dim_study CASCADE;

CREATE TABLE dim_date (
    date_key  INT PRIMARY KEY,          -- the year itself (year grain)
    year      INT NOT NULL UNIQUE,
    decade    INT NOT NULL
);

CREATE TABLE dim_geography (
    geography_key SERIAL PRIMARY KEY,
    country       VARCHAR(100) NOT NULL,
    area          VARCHAR(255),
    region        VARCHAR(100),
    continent     VARCHAR(50),
    UNIQUE (country, area)
);

CREATE TABLE dim_method (
    method_key                   SERIAL PRIMARY KEY,
    case_identification_method   VARCHAR(255) NOT NULL UNIQUE,
    method_group                 VARCHAR(50)
);

CREATE TABLE dim_criterion (
    criterion_key    SERIAL PRIMARY KEY,
    case_criterion   VARCHAR(255) NOT NULL UNIQUE,
    criterion_group  VARCHAR(50)
);

CREATE TABLE dim_age_group (
    age_group_key SERIAL PRIMARY KEY,
    age_min       NUMERIC(4,1),
    age_max       NUMERIC(4,1),
    age_band      VARCHAR(30),
    UNIQUE (age_min, age_max)
);

CREATE TABLE dim_study (
    study_key             SERIAL PRIMARY KEY,
    author                VARCHAR(255) NOT NULL,
    title                 TEXT NOT NULL,
    publication_link      TEXT,
    autism_types_included TEXT,
    UNIQUE (author, title)
);

CREATE TABLE fact_prevalence (
    prevalence_key             SERIAL PRIMARY KEY,
    study_key                  INT NOT NULL REFERENCES dim_study(study_key),
    geography_key              INT NOT NULL REFERENCES dim_geography(geography_key),
    method_key                 INT REFERENCES dim_method(method_key),
    criterion_key              INT REFERENCES dim_criterion(criterion_key),
    age_group_key              INT REFERENCES dim_age_group(age_group_key),
    publication_year_key       INT NOT NULL REFERENCES dim_date(date_key),
    study_start_year_key       INT REFERENCES dim_date(date_key),
    study_end_year_key         INT REFERENCES dim_date(date_key),
    sample_size                INT CHECK (sample_size >= 0),
    number_of_cases            INT CHECK (number_of_cases >= 0),
    asd_prevalence_per_1000    NUMERIC(8,3) CHECK (asd_prevalence_per_1000 >= 0),
    ci_lower                   NUMERIC(8,3),
    ci_upper                   NUMERIC(8,3),
    male_female_ratio          NUMERIC(6,2),
    iq_below_70_pct            NUMERIC(5,1),
    adaptive_below_70_pct      NUMERIC(5,1),
    non_verbal_pct             NUMERIC(5,1),
    diagnosis_mean_age_months  NUMERIC(6,1),
    diagnosis_median_age_months NUMERIC(6,1),
    CHECK (ci_lower IS NULL OR ci_upper IS NULL OR ci_lower <= ci_upper)
);

CREATE INDEX idx_fact_study     ON fact_prevalence(study_key);
CREATE INDEX idx_fact_geo       ON fact_prevalence(geography_key);
CREATE INDEX idx_fact_method    ON fact_prevalence(method_key);
CREATE INDEX idx_fact_criterion ON fact_prevalence(criterion_key);
CREATE INDEX idx_fact_age       ON fact_prevalence(age_group_key);
CREATE INDEX idx_fact_pubyear   ON fact_prevalence(publication_year_key);
