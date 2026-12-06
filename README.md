# Autism Prevalence Analysis

## 1. Présentation du projet

Ce projet universitaire, réalisé dans le cadre du module LE&BI en 3ème année LNBI à l'Institut Supérieur de Gestion de Tunis (ISG Tunis), vise à analyser les estimations de prévalence des troubles du spectre de l'autisme (TSA), à partir d'études scientifiques.

Le projet met en œuvre une architecture décisionnelle combinant un processus ETL, un Data Warehouse relationnel, une application interactive et des méthodes d'analyse de données.

**Équipe :** Amina et Emna.

## 2. Objectifs

- Intégrer les données provenant de fichiers Excel.
- Nettoyer et transformer les données scientifiques.
- Organiser les données dans un Data Warehouse PostgreSQL en schéma en étoile.
- Explorer les estimations de prévalence selon plusieurs dimensions.
- Visualiser les données avec des graphiques interactifs.
- Explorer les données à l'aide d'opérations OLAP.
- Étudier la détection d'observations atypiques.
- Exporter les données pour une analyse complémentaire.

## 3. Architecture du projet

Le pipeline décisionnel prévu est le suivant :

1. **Source :** fichier Excel contenant les études scientifiques.
2. **ETL :** extraction, nettoyage et transformation avec Python et pygrametl.
3. **Data Warehouse :** stockage dans PostgreSQL selon un modèle dimensionnel.
4. **Analyse :** tableaux de bord, opérations OLAP et détection d'anomalies.
5. **Restitution :** application interactive développée avec Streamlit.

## 4. Technologies utilisées

- Python
- pandas
- Streamlit
- PostgreSQL
- SQLAlchemy
- psycopg2
- pygrametl
- Plotly
- scikit-learn
- openpyxl
- python-dotenv
- Atoti pour l'exploration OLAP expérimentale

## 5. Fonctionnalités de l'application

### Dashboard
- Indicateurs clés sur les études et les pays.
- Filtrage par pays, période de publication et méthode d'identification.
- Courbe d'évolution de la prévalence moyenne.
- Histogramme de distribution des estimations.
- Comparaison des prévalences moyennes par pays.

### OLAP
Exploration des données avec des opérations de slice, dice et drill-down, ainsi que des analyses croisées.

### Anomalies
Exploration des estimations atypiques à l'aide d'une méthode de détection d'anomalies.

### Export
Export des données sélectionnées aux formats CSV et Excel.

### Sources
Présentation du fichier source, aperçu des données et informations sur les valeurs manquantes.

## 6. Structure du dépôt

```text
autism-prevalence-analysis/
├── app.py
├── core/
├── pages/
├── data/
├── docs/
├── report/
├── sql/
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## 7. Prérequis

- Windows
- Python 3.12
- PostgreSQL
- Git
- Un environnement virtuel Python

## 8. Installation

Cloner le dépôt :

```powershell
git clone https://github.com/Emna8888/autism-prevalence-analysis.git
cd autism-prevalence-analysis
```

Créer et activer un environnement virtuel :

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Installer les dépendances :

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 9. Configuration de PostgreSQL

1. Créer la base de données PostgreSQL `autism_dw`.
2. Configurer les paramètres de connexion dans un fichier `.env` local, en s'appuyant sur `.env.example`.
3. Vérifier que les noms des variables correspondent à ceux utilisés dans `core/db_connection.py`.
4. Exécuter les scripts SQL nécessaires, selon l'état de la base et les instructions de l'équipe.

**Sécurité :** ne jamais publier le fichier `.env`, les mots de passe ou les données sources privées dans Git.

## 10. Lancement de l'application

Depuis le répertoire du projet, avec l'environnement virtuel activé :

```powershell
streamlit run app.py
```

Streamlit affiche ensuite l'adresse locale à ouvrir dans le navigateur.

## 11. Sources des données et précautions d'interprétation

Les données proviennent d'études scientifiques portant sur la prévalence des troubles du spectre de l'autisme.

Les résultats doivent être interprétés en tenant compte des différences entre les populations étudiées, des méthodes d'identification, des critères diagnostiques, des périodes et des données manquantes.

Les estimations de prévalence ne sont pas directement additives. Pour les comparaisons, il faut utiliser une moyenne adaptée ou recalculer une estimation agrégée à partir du nombre de cas et de la taille de l'échantillon lorsque ces données sont disponibles et comparables.

Une observation atypique constitue un signal à examiner et ne prouve pas, à elle seule, qu'une étude contient une erreur.

## 12. État du projet

Le développement de l'application Streamlit et de ses pages principales est en cours. Le charg