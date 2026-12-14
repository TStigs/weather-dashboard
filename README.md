# Weather Analytics Dashboard 🌤️📊

A read-only, interactive Streamlit web application for exploring decadal climate patterns, temperature anomalies, monthly precipitation norms, and extreme heat events (1980 – Present) across Canadian cities.

Historical daily weather data is sourced from the **Open-Meteo Historical Weather API (ERA5 reanalysis)** via an offline/scheduled ingestion pipeline, validated, stored as CSV files in `data/`, and analyzed with **Pandas**, **NumPy**, **Matplotlib**, and **Seaborn**.

---

## ✨ Features

- **Multi-City Coverage**: Victoria, Vancouver, Calgary, Toronto, Halifax, and Penticton.
- **Climatology Norms**: Compare daily mean temperature (with min–max range shading) and 7-day smoothed precipitation against configurable historical baseline ranges (default `1980–2019`).
- **Year-to-Date Awareness**: Automatically detects incomplete current years, labels partial months, and compares KPI cards against matching year-to-date baseline normals.
- **Rolling Anomalies**: Centered moving-average temperature and precipitation deviations (`7` to `90`-day windows) to highlight sustained warm/cold or wet/dry spells.
- **Monthly Precipitation Summaries**: Monthly totals compared to baseline averages with millimeter and percentage variance cards.
- **Extreme Heat Heatmaps**: Monthly matrix heatmaps and annual trend charts showing days where daily maximum temperature strictly exceeds (`>`) a user-selected threshold (default `25.0°C`).
- **Safe Offline Ingestion**: Incremental delta updates with a 5-day ERA5 archive lag, 7-day rolling overlap refresh, trailing-`NaN` trimming, validation checks, and atomic file replacement. The public dashboard never calls external APIs or exposes a manual reload button.

---

## 📁 Repository Structure

```text
weather-dashboard/
├── .github/
│   └── workflows/
│       └── update-data.yml  # Weekly scheduled ingestion & verification workflow
├── .streamlit/
│   └── config.toml          # Streamlit dark theme configuration
├── app.py                   # Read-only Streamlit dashboard UI
├── pytest.ini               # Pytest import path configuration
├── requirements.txt         # Core & Streamlit runtime dependencies
├── requirements-ingest.txt  # Slim dependencies for offline/CI ingestion
├── requirements-dev.txt     # Test dependencies
├── src/
│   ├── ingestion.py         # Open-Meteo Archive fetcher, atomic CSV writer & CLI
│   ├── statistics.py        # Climatology, anomalies, YTD summaries & hot-day calculations
│   └── validation.py        # Schema, trailing-NaN trimming, interpolation & bounds checks
├── data/                    # Validated per-city CSV datasets (1980 – present)
└── tests/
    ├── test_statistics.py   # Statistical calculation tests
    ├── test_validation.py   # Data hygiene & validation tests
    └── test_ingestion.py    # Mocked delta, overlap & failure-safety tests
```

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.10+ installed on your system.

### 2. Installation

```bash
git clone https://github.com/TStigs/weather-dashboard.git
cd weather-dashboard

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Launching the Dashboard

```bash
streamlit run app.py
```

The dashboard automatically caches loaded CSVs keyed by file modification time, so updated datasets in `data/` reload without restarting the server.

---

## 🔄 Updating Weather Data

Data ingestion runs offline rather than from the Streamlit UI. Always run `src.ingestion` as a module from the repository root:

```bash
# Incremental update for all cities (7-day rolling overlap, 5-day archive lag)
python -m src.ingestion

# Inspect local dataset freshness and integrity without hitting the API
python -m src.ingestion --check

# Update a single city (case-insensitive, flag is repeatable)
python -m src.ingestion --city Victoria --city Calgary

# Force a full rebuild from 1980-01-01 without local HTTP cache
python -m src.ingestion --force --no-cache
```

### Automated Weekly Updates (GitHub Actions)
[`.github/workflows/update-data.yml`](.github/workflows/update-data.yml) runs automatically every **Monday at 7:17 AM UTC-7 (14:17 UTC)**, with an idempotent fallback slot at **7:47 AM UTC-7 (14:47 UTC)** to guard against GitHub Actions schedule drops, and can be triggered manually from the **Actions** tab via **Run workflow**. It uses GitHub's built-in `GITHUB_TOKEN` (no extra secrets required), installs slim ingestion dependencies, skips local cache/log files, verifies CSV integrity and unit tests, and commits changes only under `data/*.csv`.

### Adding a New City
1. Add the city's `latitude`, `longitude`, and `timezone` entry to `CITIES` in `src/ingestion.py`.
2. Run `python -m src.ingestion --city "<CityName>"` to fetch and validate its archive from 1980 onward.

---

## 🧪 Running Tests

Install dev dependencies and run the core test suite:

```bash
pip install -r requirements-dev.txt
pytest tests/test_statistics.py tests/test_validation.py tests/test_ingestion.py
```

---

## 🛠️ Methodology & Limitations

- **Source**: [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) (ERA5 reanalysis, ~5-day publication lag).
- **Missing Values**: Unpublished trailing rows are trimmed prior to validation; short internal gaps (up to 3 consecutive days) are linearly interpolated without edge extrapolation.
- **Hot Days**: Defined strictly as `temperature_2m_max > threshold`.
- **Leap Days**: Grouped by calendar `day_of_year` (`1–366`).
- **Incomplete Years**: Summary KPI cards for partial years use matching year-to-date `day_of_year` baseline normals; partial months are marked with `*` on monthly charts.
