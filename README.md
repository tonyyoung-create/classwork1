# CWA Temperature Extractor

This small script downloads the CWA open-data JSON (F-A0010-001) and extracts temperature-related values.

Usage

1. Install dependencies:

   pip install -r requirements.txt


2. Run the script (the default URL is the one you provided):

   python scrape_temperature.py

3. Useful options:

- Parse a local JSON file instead of downloading:

  python scrape_temperature.py --file sample.json

- Disable SSL verification if your environment blocks or fails certificate checks (not recommended for production):

  python scrape_temperature.py --insecure

4. To save results to a CSV:

   python scrape_temperature.py --output temps.csv

Notes

- The script is intentionally flexible: it searches JSON keys for tokens such as "temp", "temperature", "溫度", or "氣溫".
- If you need a strict extractor for a particular JSON schema, run the script, inspect sample output paths, and then we can adapt it to extract exact fields.

Database and deployment notes
-----------------------------

Local persistence

- This project writes parsed observations and forecasts to an SQLite database file named `data.db` in the project root. The DB schema is lightweight and intended for demos:
  - `stations_obs` — stationName, obsTime, temperature, lat, lon, raw (JSON), created_at
  - `forecasts` — locationName, day_label, max, min, raw (JSON), created_at
- The app inserts with `INSERT OR IGNORE` using unique keys (stationName+obsTime and locationName+day_label) to avoid exact duplicates.

Auto / manual update behavior

- The Streamlit app provides both automatic and manual update flows:
  - Auto update: a sidebar checkbox (預設勾選) that triggers one automatic fetch at session start and persists results to `data.db`.
  - Manual update: a sidebar button "手動更新 / Fetch" that immediately fetches from the user-provided API URL (or from a default) and writes parsed records to `data.db`.
- Observations: the app has a dedicated Observations tab. You may provide an O-A0001-001 API URL or upload a JSON file. The parser will try to automatically extract station name, obsTime, temperature, lat/lon and persist them.

Streamlit Cloud / production considerations

- Important: Streamlit Cloud uses an ephemeral filesystem. Files written (including `data.db`) are not guaranteed to persist across deploys, restarts, or new instances. If you need durable storage, do NOT rely on the in-app `data.db` as long-term storage.

Recommended production options

1. Use an external DB (recommended):
   - Postgres (Heroku, Supabase, Railway, AWS RDS). Configure a DATABASE_URL environment variable and switch the app to use Postgres (I can help convert to SQLAlchemy). This provides durability and concurrent access.
2. Keep SQLite but backup: write to `data.db` as a cache and periodically export to S3 or a GitHub release for persistence.
3. Use Supabase: offers hosted Postgres + REST API and is straightforward to integrate from Streamlit Cloud.

How to run (recap)

1. Create a virtual environment and install dependencies:

   pip install -r requirements.txt
# CWA Temperature Extractor

This project fetches CWA open-data (F-A0010-001 and O-A0001-001), parses forecast and station observation temperature values, and provides a Streamlit UI to view and persist them to a local `data.db` (SQLite).

Features
 - Parse agricultural forecasts (F-A0010-001) and extract per-location daily MaxT/MinT.
 - Parse station observations (O-A0001-001) and extract stationName, obsTime, temperature, latitude and longitude.
 - Streamlit UI: forecasts preview + per-location plots, observations map and table.
 - Local persistence to `data.db` with unique constraints to avoid duplicates.

How to run
---------

1. Create a venv and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Run the Streamlit app locally:

```powershell
streamlit run .\streamlit_app.py
```

3. Sidebar usage
 - The sidebar contains two API URL inputs (預設已填入 Forecasts 和 Stations URLs), an "Disable SSL verification (測試用)" checkbox, an "自動更新" checkbox, and a "手動更新 / Fetch" button. Both Forecasts and Observations are shown on the same page.

Troubleshooting
---------------

- JSON parse error: "Expecting value: line 1 column 1 (char 0)"
  - Cause: commonly happens if an uploaded file stream is consumed twice, or if the remote API returned an empty or non-JSON body (HTML error page).
  - Fixes:
    - Re-upload the JSON file (the app now reads the uploaded file once and reuses bytes).
    - Run `test_fetch.py` to see the HTTP result and a preview of the response content.

- SSL / network issues
  - If you see SSL warnings, enable the "Disable SSL verification (測試用)" checkbox for testing only. For production, install proper CA certificates / avoid disabling SSL.

- API authorization / 403
  - Verify your Authorization token. If the API returns HTML or 403, the token may be invalid or your IP is blocked.

Quick tests
-----------

- Inspect forecast JSON structure:

```powershell
python .\inspect_forecast.py
```

- Parse forecasts and show counts:

```powershell
python .\test_parse_forecast.py
```

- Insert forecasts into local `data.db` for debugging:

```powershell
python .\insert_forecasts_now.py
python .\count_forecasts_verbose.py
```

Notes on persistence
--------------------

- The app writes to `data.db` in the project root. This is convenient for local testing but not suitable for production on Streamlit Cloud (ephemeral filesystem). For durability use a hosted Postgres (Supabase/Heroku/RDS) and set `DATABASE_URL`.

Need help?
-----------

- I can:
  - Add Postgres support and switch persistence to an external DB.
  - Improve UI styling to match CWA look-and-feel (colors, fonts, layout).
  - Add more robust tests and CI for deployments.
