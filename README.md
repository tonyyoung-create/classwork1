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

2. Run the Streamlit app locally (development):

   streamlit run streamlit_app.py

3. In the sidebar:
   - Choose "觀測站 (Observations)" or "農業預報 (Forecasts)".
   - Provide the appropriate API URL or upload a JSON file.
   - Use the "手動更新 / Fetch" button to immediately fetch and persist to `data.db`.
   - Toggle "自動更新" to let the app fetch once on session start.

If you plan to deploy to Streamlit Cloud and need persistent storage, I recommend switching to a hosted Postgres database and providing its connection via environment variable; I can help implement that.

GitHub + Streamlit Cloud 部署指南 (PowerShell 範例)
-------------------------------------------------

以下步驟示範如何把此專案推到 GitHub，然後在 Streamlit Cloud 建立 app 並部署：

1) 在本機把檔案加入 git 並 commit

   # 在專案根目錄（Windows PowerShell）
   git init
   git add .
   git commit -m "Initial commit: CWA Streamlit app"

2) 在 GitHub 建立一個新的 repository（例如：cwa-streamlit）
   - 登入 GitHub → New repository → 選擇私人或公開 → Create repository

3) 將本地 repo 推上 GitHub（把 <REMOTE_URL> 換成你 GitHub repo 的 URL）

   git remote add origin <REMOTE_URL>
   git branch -M main
   git push -u origin main

4) 在 Streamlit Cloud 建立 app
   - 登入 https://streamlit.io/cloud
   - 點 "New app" → 連結你的 GitHub 帳號 → 選擇剛剛的 repository 與 branch（main）
   - 設定 "Main file path" 為 `streamlit_app.py`
   - 在 "Advanced settings" 或 "Secrets / Environment variables" (視 Streamlit Cloud 介面位置) 設定環境變數：
     - 若你要用外部 Postgres，新增 `DATABASE_URL` (例如：postgres://USER:PASS@HOST:PORT/DB)
     - 若仍使用 SQLite，注意：Streamlit Cloud 的檔案系統為 ephemeral，`data.db` 不保證永久保留；僅適合短期或測試用。

5) 部署與檢查
   - 按 Deploy，等待 build 完成（requirements.txt 會被用來安裝依賴）
   - 在 app 側邊欄填入 API URL 或上傳測試 JSON，按 "手動更新 / Fetch" 測試寫入功能

注意事項
 - 請不要把 `data.db` 推到 GitHub（專案已包含 `.gitignore` 忽略它）。
 - 若需要在 Streamlit Cloud 上保存歷史資料，請改用外部 DB（Postgres/Supabase）。
 - 若使用外部 DB，請將連線字串存在 Streamlit Cloud 的 Environment variables，並修改程式讀取 `DATABASE_URL`（我可以幫你改程式碼）。

需要我替你做的事（可選）
- 我可以替你：
  1) 產生一個 ready-to-push 的 Git 操作清單（把 <REMOTE_URL> 替換成你的 GitHub URL），並在本機跑一次測試 commit（我不能代表你執行 GitHub 認證/推送）。
  2) 幫你把 `streamlit_app.py` 改為支援 `DATABASE_URL`（Postgres），並提供 docker-compose 或 Heroku / Supabase 設定說明。
  3) 幫你美化 UI 或加上 map popups / marker colors 等。


Conversation log
----------------

Full conversation between you and the agent is included in `conversation_log.txt` in this project folder.

 
Streamlit app
----------------

1. Install dependencies:

   pip install -r requirements.txt

2. Start the Streamlit web app:

   streamlit run streamlit_app.py

3. Use the sidebar to refresh data or toggle SSL verification if your environment blocks certificate checks.

The Streamlit app shows a list of forecast locations, a table of max/min forecast values and a small plot per selected location.
