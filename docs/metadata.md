# Métadonnées — Autism Prevalence Analysis

## 1. Présentation du jeu de données

Le projet analyse des études scientifiques portant sur la prévalence des troubles du spectre de l’autisme (TSA).

**Source principale :** `Projet1.xlsx`

**Unité d’observation :** une étude publiée sur la prévalence des TSA.

**Période couverte par les années de publication :** 1966–2020, selon l’exploration initiale du fichier source.

Le nombre exact d’études chargées dans le Data Warehouse devra être confirmé après l’exécution complète de l’ETL.

## 2. Architecture des données

Le traitement prévu suit cette chaîne :

1. Extraction des données depuis le fichier Excel.
2. Nettoyage et standardisation des données.
3. Chargement des dimensions du Data Warehouse.
4. Chargement de la table de faits `fact_prevalence`.
5. Exploitation des données dans l’application Streamlit.

Le Data Warehouse utilise un modèle dimensionnel en étoile.

## 3. Table de faits : `fact_prevalence`

**Grain :** une ligne par étude de prévalence publiée.

| Attribut | Description |
|---|---|
| `prevalence_key` | Identifiant technique de la ligne de faits |
| `study_key` | Référence à l’étude scientifique |
| `geography_key` | Référence à la zone géographique |
| `method_key` | Référence à la méthode d’identification des cas |
| `criterion_key` | Référence au critère de définition des cas |
| `age_group_key` | Référence au groupe d’âge |
| `publication_year_key` | Référence à l’année de publication |
| `study_start_year_key` | Référence à l’année de début de l’étude |
| `study_end_year_key` | Référence à l’année de fin de l’étude |
| `sample_size` | Taille de l’échantillon |
| `number_of_cases` | Nombre de cas identifiés |
| `asd_prevalence_per_1000` | Prévalence estimée pour 1 000 personnes |
| `ci_lower`, `ci_upper` | Bornes inférieure et supérieure de l’intervalle de confiance |
| `male_female_ratio` | Ratio entre les sexes masculin et féminin |
| `iq_below_70_pct` | Pourcentage de personnes avec un QI inférieur à 70 |
| `adaptive_below_70_pct` | Pourcentage associé au score adaptatif inférieur à 70 |
| `non_verbal_pct` | Pourcentage de personnes non verbales |
| `diagnosis_mean_age_months` | Âge moyen au diagnostic, en mois |
| `diagnosis_median_age_months` | Âge médian au diagnostic, en mois |

Les mesures relatives au QI, au comportement adaptatif, au langage et à l’âge au diagnostic peuvent être manquantes selon les études.

## 4. Dimensions

| Dimension | Informations décrites |
|---|---|
| `dim_date` | Année et décennie |
| `dim_geography` | Pays, zone, région et continent |
| `dim_method` | Méthode d’identification des cas |
| `dim_criterion` | Critère de définition des cas |
| `dim_age_group` | Âges minimum et maximum, catégorie d’âge |
| `dim_study` | Auteur, titre, lien de publication et types d’autisme inclus |

La dimension `dim_date` est utilisée selon trois rôles : publication, début de l’étude et fin de l’étude.

## 5. Hiérarchies analytiques

- **Temps :** décennie → année.
- **Géographie :** continent → région → pays → zone.

Ces hiérarchies facilitent les analyses OLAP, les comparaisons géographiques et l’évolution temporelle de la prévalence.

## 6. Indicateurs et précautions d’interprétation

Les principaux indicateurs sont :

- nombre d’études ;
- prévalence moyenne estimée pour 1 000 personnes ;
- répartition des études par pays, méthode et année ;
- distribution des estimations de prévalence ;
- détection de valeurs atypiques à examiner.

La prévalence est une mesure non additive : il ne faut pas additionner les prévalences de plusieurs études. Pour calculer une prévalence globale à partir de données compatibles, on peut utiliser le rapport entre le nombre total de cas et la taille totale des échantillons, multiplié par 1 000. Cette méthode exige de vérifier que les populations et les périodes ne se chevauchent pas de manière problématique.

Une valeur atypique ne signifie pas nécessairement qu’une étude est erronée. Elle doit être examinée dans son contexte scientifique.

## 7. Source complémentaire

Une table de correspondance géographique peut être utilisée pour enrichir les pays avec leur région et leur continent. Son utilisation effective doit être confirmée dans le processus ETL.

## 8. Limites des données

- Des valeurs peuvent être absentes pour certaines variables.
- Les méthodes de diagnostic et les critères de sélection varient selon les études.
- Les estimations peuvent différer selon les populations, les périodes et les méthodes.
- Les résultats statistiques et les anomalies détectées doivent être interprétés comme des éléments d’analyse, et non comme des conclusions médicales.

## 9. État de validation

La structure logique du modèle dimensionnel est documentée dans `schema_notes.md`.

Le nombre final d’études chargées, la qualité des données après nettoyage et la correspondance entre les données sources et le Data Warehouse doivent être vérifiés après le chargement complet de l’ETL.