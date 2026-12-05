# Star schema – Autism prevalence analysis

**Grain:** one row per published prevalence study (193 rows).

## Fact table: fact_prevalence
| Column | Type |
|---|---|
| prevalence_key | SERIAL PK |
| study_key, geography_key, method_key, criterion_key, age_group_key | INT FK |
| publication_year_key, study_start_year_key, study_end_year_key | INT FK -> dim_date (role-playing) |
| sample_size, number_of_cases | INT |
| asd_prevalence_per_1000, ci_lower, ci_upper | NUMERIC |
| male_female_ratio | NUMERIC |
| iq_below_70_pct, adaptive_below_70_pct, non_verbal_pct | NUMERIC |
| diagnosis_mean_age_months, diagnosis_median_age_months | NUMERIC |

Note: prevalence is not additive (average it, or recompute cases / sample_size * 1000).

## Dimensions
| Table | Columns |
|---|---|
| dim_date (year grain) | date_key PK, year, decade |
| dim_geography | geography_key PK, country, area, region, continent |
| dim_method | method_key PK, case_identification_method, method_group |
| dim_criterion | criterion_key PK, case_criterion, criterion_group |
| dim_age_group | age_group_key PK, age_min, age_max, age_band |
| dim_study | study_key PK, author, title, publication_link, autism_types_included |

## Hierarchies
- Time: decade -> year
- Geography: continent -> region -> country -> area
- Method: method_group -> case_identification_method
- Criterion: criterion_group -> case_criterion

## Second source (multi-source bonus)
Small country -> region/continent lookup file (feeds dim_geography).
