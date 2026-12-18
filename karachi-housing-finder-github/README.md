# Karachi Housing Finder

A small data-cleaning and housing-comparison project for Karachi property listings. It standardizes neighborhood names, removes duplicate and invalid-price records, stores clean data in SQLite, ranks homes against a buyer's preferences, and presents market summaries in Streamlit.

## Features

- Repeatable ETL pipeline; the original files in `data/raw/` are preserved.
- Duplicate listing removal, neighborhood normalization, invalid-price filtering, and IQR outlier filtering.
- Preserves records with missing `year_built` values.
- SQLite queries using `INNER JOIN`, parameterized `HAVING`, and `LEFT JOIN` to identify neighborhoods with no listings.
- Min-max scaled Euclidean closest-home matcher.
- Streamlit dashboard with neighborhood and bedroom median-price bars and a size-versus-price scatter plot.
- Derived `price_per_sqft_pkr` field (stretch goal).

## Project layout

```text
.
├── app.py
├── housing_service.py
├── requirements.txt
├── submission_assignment2.txt
├── data/
│   ├── raw/                 # Original instructor data; do not edit
│   └── cleaned/             # Generated SQLite database and quality report
└── tests/
    └── test_housing.py
```

## Setup

Python 3.10+ is recommended.

```bash
python -m venv .venv
```

Activate the environment:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run tests

From this project directory:

```bash
pytest -v tests/test_housing.py
```

## Run the dashboard

```bash
streamlit run app.py
```

The app runs the ETL automatically when the cleaned database does not exist. To rebuild the database and quality report, open **Raw vs Clean ETL Audit** and select **Re-Run Repeatable ETL Pipeline**.

## Data-quality expectations

With the supplied raw data, the ETL report should show:

- 23 raw listing rows
- 1 duplicate removed
- 1 non-positive price removed
- 1 IQR price outlier removed
- 4 missing `year_built` values retained
- 20 clean listings

The zero-listing neighborhood query should return **Bahria Town**.

## GitHub upload

Create an empty repository on GitHub, then from this directory run:

```bash
git init
git add .
git commit -m "Complete Karachi Housing Finder assignment"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Replace the remote URL with your own repository URL. Before submitting, edit `submission_assignment2.txt` with your name, student ID, and repository link. Do not upload `.venv/`, `__pycache__/`, or private Streamlit secrets.
