# AutoVista — Automobile Sales & Price Analysis

AutoVista is a Flask + SQLite analytics dashboard for exploring a cleaned used-car listings dataset. It combines interactive, filter-aware browser charts with six Python-generated Matplotlib/Seaborn research visualisations and SQL-backed findings.

## Features

- Premium responsive interface using the charcoal / crimson / dusty-rose / blue-grey palette.
- Brand, fuel, transmission, vehicle-name and maximum-price filters.
- Summary metrics and vehicle listings update together when filters are applied.
- Interactive charts for brand pricing, fuel mix, transmission, model year and kilometre bands.
- Six Python-generated Matplotlib/Seaborn visualisations displayed in the project interface.
- Seven named SQL analysis queries, served from SQLite.
- Flask JSON endpoints with parameterised filters and a database health check.
- Database paths are resolved relative to the project, so the app can be launched from another working directory.

## Requirements

- Python 3.10 or newer
- pip

## Run locally (Windows PowerShell)

Open PowerShell in this `car_project` folder, then run:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000> in your browser. Stop the server with `Ctrl + C`.

If PowerShell blocks environment activation, you can skip activation and use:

```powershell
python -m pip install -r requirements.txt
python app.py
```

## Rebuild the cleaned dataset, SQLite database and charts

The raw source CSV is in `data/raw_cars.csv`. Run:

```powershell
python clean_data.py
```

This regenerates `data/cleaned_cars.csv`, `database/cars.db`, `data/cleaning_log.txt`, and the six PNG charts in `static/charts/`.

The source dataset's latest model year is 2020. The `car_age` feature intentionally uses 2020 as its documented dataset reference year so the analysis remains consistent with the original dataset rather than changing with the current calendar year.

## API endpoints

| Endpoint | Purpose |
|---|---|
| `/api/health` | Application and SQLite health check |
| `/api/options` | Available brand, fuel and transmission filter values |
| `/api/summary` | Filtered listing count, average price, average kilometres, average age and leading brand |
| `/api/cars` | Filtered vehicle records (up to 250) |
| `/api/charts` | Filter-aware chart aggregates |
| `/api/insights` | Named SQL analysis results |

Supported query parameters for filtered endpoints: `brand`, `fuel`, `transmission`, `q`, and `max_price` (price in lakh rupees).

## Project structure

```text
car_project/
├── app.py
├── clean_data.py
├── requirements.txt
├── Procfile
├── render.yaml
├── templates/
│   └── index.html
├── static/
│   └── charts/             # Matplotlib / Seaborn exports
├── data/
│   ├── raw_cars.csv
│   ├── cleaned_cars.csv
│   └── cleaning_log.txt
└── database/
    ├── cars.db
    └── queries.sql
```

## Deployment note

The included Render configuration uses Gunicorn. For deployment, push the complete project folder to a Git repository and create a Render Web Service from that repository. Keep the SQLite database and static assets in the repository for this academic demo. For a production multi-user application, move the database to a managed persistent database service.

## Academic note

The dataset is a used-car listing dataset. It supports used-car price and listing analysis; it should not be described as a time-series of actual completed automobile sales unless the dataset's source confirms that interpretation.


## Visual theme update
The interface uses a bold red-and-white automotive visual identity with a restrained electric-yellow accent:
- Signal red: `#F40009`
- White: `#FFFFFF`
- Electric yellow: `#F9D423`
- Supporting steel grey: `#859AA2`
- Ink: `#171313`

The hero and editorial vehicle gallery use real automotive photographs from Unsplash. Internet access is required for those remote images to load. The existing Flask, SQLite, data-cleaning, chart, and API structure is preserved.
