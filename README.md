# Autism Prevalence Analysis

A Business Intelligence project focused on analyzing autism prevalence through scientific studies. The project integrates data from multiple sources, transforms it into a dimensional data warehouse, and provides interactive tools for exploration, analysis, visualization, and prediction.

## Project Objectives

- Collect and integrate autism prevalence data from scientific studies.
- Clean and transform data using an ETL process.
- Store structured data in a PostgreSQL data warehouse.
- Analyze data through dashboards and OLAP operations.
- Detect unusual prevalence estimates.
- Predict prevalence values using machine learning.
- Export processed data for further analysis.

## Architecture

The project follows a Business Intelligence architecture:

1. **Data Sources:** Excel files containing scientific study data and optional CSV files containing geographical information.
2. **ETL Process:** Data extraction, transformation, cleaning, and loading using PygramETL.
3. **Data Warehouse:** PostgreSQL database organized according to a Star Schema.
4. **Analysis & Visualization:** Interactive Streamlit application providing dashboards, OLAP analysis, anomaly detection, and prediction.

### Star Schema

The data warehouse is based on a Star Schema composed of one fact table and six dimension tables.

![Star Schema](docs/schema.png)

## Main Features

| Feature | Description |
|---|---|
| Configuration | Configure PostgreSQL connection settings, test the connection, and apply the configuration. |
| Sources | Select source folders and files, preview datasets, and inspect columns and data types. |
| ETL | Execute the ETL pipeline, load data into PostgreSQL, and monitor execution results. |
| Dashboard | Explore key indicators and visualizations related to autism prevalence. |
| OLAP | Perform multidimensional analysis and explore data across different dimensions. |
| Anomalies | Detect and visualize unusual prevalence estimates. |
| Export | Filter data by country and export results in CSV or Excel format. |
| Prediction | Train machine learning models, evaluate performance using cross-validation, and compare predictions with actual values. |
| Automation | Manage automated execution of data processing tasks. |

## Technologies Used

- **Python** – Main programming language.
- **Streamlit** – Interactive web application.
- **PostgreSQL** – Relational database and data warehouse.
- **PygramETL** – ETL processing.
- **Atoti** – OLAP and multidimensional analysis.
- **Scikit-learn** – Machine learning and prediction.
- **Pandas** – Data manipulation and processing.
- **Plotly** – Interactive visualizations.

## Project Structure

```text
autism-prevalence-analysis/
│
├── app.py
├── requirements.txt
├── .env.example
│
├── data/
│   ├── raw/
│   └── processed/
│
├── docs/
│   ├── schema.png
│   └── metadata.md
│
├── sql/
│   └── create_dw.sql
│
├── core/
│
├── pages/
│
└── README.md
