# Dictionnaire de métadonnées — Data Warehouse `autism_dw`

Sujet : prévalence du trouble du spectre de l'autisme (TSA/ASD) dans la littérature scientifique.
Source : fichier `Projet1.xlsx` (études de prévalence), chargé par l'ETL dans PostgreSQL.

**Grain** : une ligne de `fact_prevalence` = une étude de prévalence publiée.
**Schéma** : étoile (une table de faits, six dimensions).
**Légende** : PK = clé primaire, FK = clé étrangère. Les types texte sont à confirmer avec `sql/create_dw.sql`.
Les exemples proviennent du fichier source (étude de Lotter, 1966, Angleterre).

---

## 1. Table de faits : `fact_prevalence`

| Colonne | Type | Clé | Description | Exemple |
|---|---|---|---|---|
| prevalence_key | SERIAL | PK | Identifiant technique unique de la ligne de faits | 1 |
| study_key | INT | FK → dim_study | Étude concernée | 1 |
| geography_key | INT | FK → dim_geography | Lieu de l'étude | 1 |
| method_key | INT | FK → dim_method | Méthode d'identification des cas | 1 |
| criterion_key | INT | FK → dim_criterion | Critère diagnostique utilisé | 1 |
| age_group_key | INT | FK → dim_age_group | Tranche d'âge étudiée | 1 |
| publication_year_key | INT | FK → dim_date | Année de publication (rôle 1 de dim_date) | 1966 |
| study_start_year_key | INT | FK → dim_date | Année de début de l'étude (rôle 2) | 1964 |
| study_end_year_key | INT | FK → dim_date | Année de fin de l'étude (rôle 3) | 1964 |
| sample_size | INT | | Taille de l'échantillon (personnes examinées) | 78000 |
| number_of_cases | INT | | Nombre de cas de TSA identifiés | 35 |
| asd_prevalence_per_1000 | NUMERIC | | Prévalence estimée pour 1 000 personnes | 0.45 |
| ci_lower | NUMERIC | | Borne inférieure de l'intervalle de confiance | 0.32 |
| ci_upper | NUMERIC | | Borne supérieure de l'intervalle de confiance | 0.62 |
| male_female_ratio | NUMERIC | | Rapport garçons / filles | 2.6 |
| iq_below_70_pct | NUMERIC | | % de cas avec un QI inférieur à 70 | 84 |
| adaptive_below_70_pct | NUMERIC | | % de cas avec un score adaptatif inférieur à 70 | — |
| non_verbal_pct | NUMERIC | | % de cas non verbaux ou minimalement verbaux | — |
| diagnosis_mean_age_months | NUMERIC | | Âge moyen au diagnostic (en mois) | — |
| diagnosis_median_age_months | NUMERIC | | Âge médian au diagnostic (en mois) | — |

**Mesures** : sample_size, number_of_cases, asd_prevalence_per_1000, ci_lower, ci_upper, male_female_ratio, iq_below_70_pct, adaptive_below_70_pct, non_verbal_pct, diagnosis_mean_age_months, diagnosis_median_age_months.

**Valeurs manquantes** : beaucoup de mesures sont vides dans la source (par exemple adaptive_below_70_pct est absent dans 191 études sur 192). Elles sont conservées à NULL et jamais remplacées par des valeurs inventées.

---

## 2. Dimensions

### `dim_date` (grain : année)

| Colonne | Type | Clé | Description | Exemple |
|---|---|---|---|---|
| date_key | INT | PK | Identifiant de l'année | 1966 |
| year | INT | | Année | 1966 |
| decade | INT | | Décennie de l'année | 1960 |

Table à rôles multiples : elle sert trois fois (publication, début d'étude, fin d'étude).
Hiérarchie : décennie → année.

### `dim_geography`

| Colonne | Type | Clé | Description | Exemple |
|---|---|---|---|---|
| geography_key | INT | PK | Identifiant du lieu | 1 |
| country | TEXT | | Pays | England |
| area | TEXT | | Zone ou région étudiée dans le pays | County of Middlesex |
| region | TEXT | | Région du monde (fichier de correspondance, deuxième source) | Europe du Nord |
| continent | TEXT | | Continent (fichier de correspondance, deuxième source) | Europe |

Hiérarchie : continent → région → pays → zone.

### `dim_method`

| Colonne | Type | Clé | Description | Exemple |
|---|---|---|---|---|
| method_key | INT | PK | Identifiant de la méthode | 1 |
| case_identification_method | TEXT | | Méthode utilisée pour identifier les cas | survey (mail); health records |

### `dim_criterion`

| Colonne | Type | Clé | Description | Exemple |
|---|---|---|---|---|
| criterion_key | INT | PK | Identifiant du critère | 1 |
| case_criterion | TEXT | | Critère ou classification diagnostique | Kanner |

### `dim_age_group`

| Colonne | Type | Clé | Description | Exemple |
|---|---|---|---|---|
| age_group_key | INT | PK | Identifiant de la tranche d'âge | 1 |
| age_min | INT | | Âge minimum (en années) | 8 |
| age_max | INT | | Âge maximum (en années) | 10 |
| age_band | TEXT | | Libellé de la tranche d'âge | 8 to 10 |

### `dim_study`

| Colonne | Type | Clé | Description | Exemple |
|---|---|---|---|---|
| study_key | INT | PK | Identifiant de l'étude | 1 |
| author | TEXT | | Auteur(s) de la publication | Lotter |
| title | TEXT | | Titre de la publication | Epidemiology of Autistic Conditions in Young Children |
| publication_link | TEXT | | Lien vers la publication | https://link.springer.com/article/10.1007/BF00584048 |
| autism_types_included | TEXT | | Types d'autisme inclus dans l'étude | autistic conditions |

---

## 3. Relations

| Table de faits | Clé étrangère | Dimension | Clé primaire |
|---|---|---|---|
| fact_prevalence | study_key | dim_study | study_key |
| fact_prevalence | geography_key | dim_geography | geography_key |
| fact_prevalence | method_key | dim_method | method_key |
| fact_prevalence | criterion_key | dim_criterion | criterion_key |
| fact_prevalence | age_group_key | dim_age_group | age_group_key |
| fact_prevalence | publication_year_key | dim_date | date_key |
| fact_prevalence | study_start_year_key | dim_date | date_key |
| fact_prevalence | study_end_year_key | dim_date | date_key |

## 4. Hiérarchies (pour le drill-down OLAP)

- **Temps** : décennie → année.
- **Géographie** : continent → région → pays → zone.

## 5. Règles d'analyse

- **La prévalence n'est pas additive.** On calcule sa moyenne, ou on recalcule `number_of_cases / sample_size * 1000`. On ne l'additionne jamais.
- Les études utilisent des méthodes, des critères et des populations différents. Les comparaisons entre pays ou entre années sont descriptives et ne prouvent pas une évolution réelle de la prévalence.
- Les valeurs incohérentes de la source (par exemple une prévalence en dehors de son intervalle de confiance) sont signalées, pas corrigées automatiquement.
