"""Streamlit app to display CWA agricultural temperature forecasts.

Run:
  streamlit run streamlit_app.py

The app fetches the same F-A0010-001 JSON and shows per-location forecasts.
"""
from __future__ import annotations

import streamlit as st
import pandas as pd
import altair as alt
import json

from cwa_parser import DEFAULT_URL, fetch_agri_forecasts, fetch_station_observations, parse_station_observations
from cwa_db import init_db, insert_station_observation, insert_forecast_record, get_recent_observations, DEFAULT_DB


st.set_page_config(page_title="CWA Temperature Forecast", layout="wide")

st.title("CWA — 溫度與預測")

# Small visual polish: add a CWA-like header bar and light theme tweaks
st.markdown(
        """
        <style>
        .cwa-header {background: linear-gradient(90deg,#003366,#0077cc); padding: 12px 18px; border-radius:8px; color: white;}
        .cwa-sub {color: #eef6ff; font-size:0.9rem}
        .stButton>button {background-color: #0077cc; color: white}
        </style>
        <div class="cwa-header">
            <div style="display:flex; align-items:center; gap:12px;">
                <div style="font-weight:700; font-size:1.15rem">中央氣象署 — 溫度與預報示範</div>
                <div class="cwa-sub">示範用資料 &middot; 非官方呈現</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
)

# Initialize DB (data.db in project)
init_db(DEFAULT_DB)

# Default stations API URL (will be used to prefill sidebar)
STATION_DEFAULT_URL = "https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/O-A0001-001?Authorization=CWA-089BD464-7FD8-4B0B-A7C2-D8F8DE7C3C8F&downloadType=WEB&format=JSON"

with st.sidebar:
    st.header("資料來源 / 設定")
    st.markdown("### 資料來源 / 設定")
    api_url = st.text_input("農業預報 API URL", value=DEFAULT_URL)
    # Provide separate URL field for stations (prefill with default)
    station_url = st.text_input("觀測站 API URL", value=STATION_DEFAULT_URL)
    uploaded = st.file_uploader("或上傳本機 JSON 檔 (可供解析)")
    insecure = st.checkbox("Disable SSL verification (測試用)", value=True)
    auto_update = st.checkbox("自動更新 (每次啟動時自動抓取，預設勾選)", value=True)
    refresh = st.button("手動更新 / Fetch")
    # Read uploaded file once and reuse bytes (UploadedFile.read() is a one-time stream)
    uploaded_bytes = None
    if uploaded is not None:
        try:
            uploaded_bytes = uploaded.read()
        except Exception:
            uploaded_bytes = None


@st.cache_data(ttl=180)
def load_forecasts(url: str, insecure: bool):
    try:
        return fetch_agri_forecasts(url=url, insecure=insecure)
    except Exception as e:
        st.error(f"抓取預報失敗：{e}")
        return []


@st.cache_data(ttl=180)
def load_stations_from_url(url: str, insecure: bool):
    try:
        return fetch_station_observations(url=url, insecure=insecure)
    except Exception as e:
        st.error(f"抓取觀測站資料失敗：{e}")
        return []


@st.cache_data(ttl=180)
def load_stations_from_json_bytes(b: bytes):
    try:
        obj = json.loads(b.decode("utf-8"))
        return parse_station_observations(obj)
    except Exception as e:
        st.error(f"解析上傳 JSON 失敗：{e}")
        return []


def fetch_and_persist_stations(url: str, insecure: bool, uploaded_bytes: bytes | None = None) -> dict:
    """Fetch station observations (or parse uploaded JSON), persist to DB, and return stats."""
    parsed = []
    if uploaded_bytes is not None:
        parsed = load_stations_from_json_bytes(uploaded_bytes)
    else:
        parsed = fetch_station_observations(url, insecure=insecure)

    inserted = 0
    for s in parsed:
        try:
            insert_station_observation(DEFAULT_DB, s)
            inserted += 1
        except Exception:
            pass
    return {"parsed": len(parsed), "inserted": inserted}


def fetch_and_persist_forecasts(url: str, insecure: bool) -> dict:
    parsed = []
    try:
        parsed = fetch_agri_forecasts(url=url, insecure=insecure)
    except Exception as e:
        return {"error": str(e)}

    inserted = 0
    for r in parsed:
        loc = r.get("locationName") or "-"
        if r.get("max_daily"):
            for i, (lbl, val) in enumerate(r.get("max_daily", [])):
                day_label = lbl or f"day{i+1}"
                try:
                    maxv = float(val) if val is not None else None
                except Exception:
                    maxv = None
                minv = None
                if r.get("min_daily") and i < len(r.get("min_daily")):
                    try:
                        minv = float(r.get("min_daily")[i][1])
                    except Exception:
                        minv = None
                insert_forecast_record(DEFAULT_DB, loc, day_label, maxv, minv, raw=r.get("raw"))
                inserted += 1
        elif r.get("min_daily"):
            for i, (lbl, val) in enumerate(r.get("min_daily", [])):
                day_label = lbl or f"day{i+1}"
                try:
                    minv = float(val) if val is not None else None
                except Exception:
                    minv = None
                insert_forecast_record(DEFAULT_DB, loc, day_label, None, minv, raw=r.get("raw"))
                inserted += 1
    return {"parsed": len(parsed), "inserted": inserted}


# --- Auto-update once per session ---
if "auto_update_done" not in st.session_state:
    st.session_state["auto_update_done"] = False

STATION_DEFAULT_URL = "https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/O-A0001-001?Authorization=CWA-089BD464-7FD8-4B0B-A7C2-D8F8DE7C3C8F&downloadType=WEB&format=JSON"

if auto_update and (not st.session_state["auto_update_done"]):
    st.session_state["auto_update_done"] = True
    # perform update for both forecasts and stations
    try:
        # stations
        url_st = station_url or STATION_DEFAULT_URL
        stats_s = fetch_and_persist_stations(url_st, insecure, uploaded_bytes)
        st.sidebar.info(f"自動更新(觀測站) 已完成：解析 {stats_s['parsed']} 筆，嘗試寫入 {stats_s['inserted']} 筆")
        # forecasts
        url_f = api_url or DEFAULT_URL
        stats_f = fetch_and_persist_forecasts(url_f, insecure)
        if "error" in stats_f:
            st.sidebar.error(f"自動更新(預報) 失敗：{stats_f['error']}")
        else:
            st.sidebar.info(f"自動更新(預報) 已完成：解析 {stats_f['parsed']} 筆，嘗試寫入 {stats_f['inserted']} 筆")
    except Exception as e:
        st.sidebar.error(f"自動更新時發生例外：{e}")


# Manual refresh handling: run both stations and forecasts
if refresh:
    try:
        # stations
        url_st = station_url or STATION_DEFAULT_URL
        stats_s = fetch_and_persist_stations(url_st, insecure, uploaded_bytes)
        st.sidebar.success(f"手動更新完成(觀測站)：解析 {stats_s['parsed']} 筆，嘗試寫入 {stats_s['inserted']} 筆")
        # forecasts
        url_f = api_url or DEFAULT_URL
        stats_f = fetch_and_persist_forecasts(url_f, insecure)
        if "error" in stats_f:
            st.sidebar.error(f"手動更新(預報) 失敗：{stats_f['error']}")
        else:
            st.sidebar.success(f"手動更新完成(預報)：解析 {stats_f['parsed']} 筆，嘗試寫入 {stats_f['inserted']} 筆")
    except Exception as e:
        st.sidebar.error(f"手動更新時發生例外：{e}")


# --- Forecasts section ---
st.subheader("農業預報 (Forecasts)")
records = load_forecasts(api_url, insecure)
if not records:
    st.warning("找不到任何預報位置，請確認 API URL 或上傳正確 JSON。")
else:
    # Persist forecasts to DB (insert per day label)
    for r in records:
        loc = r.get("locationName") or "-"
        # iterate over max_daily if present, otherwise over min_daily
        if r.get("max_daily"):
            for i, (lbl, val) in enumerate(r.get("max_daily", [])):
                # prefer dataDate-like labels if present
                day_label = lbl or f"day{i+1}"
                try:
                    maxv = float(val) if val is not None else None
                except Exception:
                    maxv = None
                # corresponding min
                minv = None
                if r.get("min_daily") and i < len(r.get("min_daily")):
                    try:
                        minv = float(r.get("min_daily")[i][1])
                    except Exception:
                        minv = None
                insert_forecast_record(DEFAULT_DB, loc, day_label, maxv, minv, raw=r.get("raw"))
        elif r.get("min_daily"):
            for i, (lbl, val) in enumerate(r.get("min_daily", [])):
                day_label = lbl or f"day{i+1}"
                try:
                    minv = float(val) if val is not None else None
                except Exception:
                    minv = None
                insert_forecast_record(DEFAULT_DB, loc, day_label, None, minv, raw=r.get("raw"))

    df_summary = pd.DataFrame([
        {"location": r.get("locationName") or "-", "lat": r.get("lat"), "lon": r.get("lon"), "max_count": len(r.get("max_daily", [])), "min_count": len(r.get("min_daily", []))}
        for r in records
    ])

    left, right = st.columns([1, 2])

    with left:
        st.subheader("預報位置")
        sel = st.selectbox("選擇位置", df_summary["location"].tolist())
        st.dataframe(df_summary.set_index("location").loc[[sel]])

    with right:
        st.subheader("預報預覽")
        sel_rec = next(r for r in records if (r.get("locationName") or "-") == sel)

        rows = []
        labels = []
        if sel_rec.get("max_daily"):
            labels = [lbl or f"day{i}" for i, (lbl, _) in enumerate(sel_rec.get("max_daily", []), start=1)]
        elif sel_rec.get("min_daily"):
            labels = [lbl or f"day{i}" for i, (lbl, _) in enumerate(sel_rec.get("min_daily", []), start=1)]

        for i, label in enumerate(labels):
            maxv = None
            minv = None
            if i < len(sel_rec.get("max_daily", [])):
                maxv = sel_rec["max_daily"][i][1]
            if i < len(sel_rec.get("min_daily", [])):
                minv = sel_rec["min_daily"][i][1]
            rows.append({"day": label, "max": maxv, "min": minv})

        df_fore = pd.DataFrame(rows)
        st.dataframe(df_fore)

        if not df_fore.empty:
            # Melt dataframe in pandas to avoid Altair validation issues with transforms
            df_melt = df_fore.reset_index().melt(
                id_vars=["index", "day"], value_vars=["max", "min"], var_name="series", value_name="temperature"
            )
            chart = alt.Chart(df_melt).mark_line(point=True).encode(
                x=alt.X("index:O", title="Day"),
                y=alt.Y("temperature:Q", title="Temperature (°C)"),
                color=alt.Color("series:N", title="Series"),
                tooltip=["index", "series", "temperature"],
            ).properties(height=360)

            st.altair_chart(chart, use_container_width=True)

    st.markdown("---")
    st.caption("Data from CWA F-A0010-001 (agricultural forecast). 用於示範預報顯示。")
    # small hint
    st.info("提示：可在側邊欄更換 API URL 或上傳 JSON 檔測試。若要上線請使用外部 DB 以避免資料流失。")

# --- Observations section ---
st.header("觀測站即時觀測")
stations = []
if uploaded_bytes is not None:
    stations = load_stations_from_json_bytes(uploaded_bytes)
elif station_url:
    stations = load_stations_from_url(station_url, insecure)
elif refresh and not station_url:
    st.info("請在側邊欄填入 Stations API URL 或上傳 JSON 檔以抓取觀測站資料。")

if not stations:
    st.warning("目前尚無觀測站資料。請提供 Stations API URL 或上傳 JSON 檔。")
else:
    # Persist station observations to DB, then read back recent rows for display
    for s in stations:
        try:
            insert_station_observation(DEFAULT_DB, s)
        except Exception:
            pass

    db_rows = get_recent_observations(DEFAULT_DB, limit=2000)
    df = pd.DataFrame(db_rows)
    # normalize column names for display
    if not df.empty:
        df = df.rename(columns={"stationName": "station", "obsTime": "time", "temperature": "temp", "lat": "lat", "lon": "lon"})

    st.subheader("地圖 (含溫度標記)")
    map_df = df.dropna(subset=["lat", "lon"])[["lat", "lon", "temp", "station"]]
    if not map_df.empty:
        # Streamlit's st.map expects latitude & longitude columns; pass lat/lon
        st.map(map_df[["lat", "lon"]])

    # Top 4 hot/cold cards with CWA-like accent color
    st.markdown("<div style='margin-top:8px;'></div>", unsafe_allow_html=True)

    st.subheader("觀測站清單")
    st.dataframe(df)

    # Simple cards: show top 4 hottest & coldest
    st.subheader("熱門指標")
    with st.container():
        cols = st.columns(4)
        top_hot = df.sort_values(by="temp", ascending=False).head(4).reset_index(drop=True)
        top_cold = df.sort_values(by="temp", ascending=True).head(4).reset_index(drop=True)
        for i, col in enumerate(cols):
            if i < len(top_hot):
                row = top_hot.loc[i]
                # color delta using small span (Streamlit metric doesn't support color directly)
                col.metric(label=f"熱點 {i+1}", value=f"{row['station']}", delta=f"{row['temp']} °C")

    st.markdown("---")
    st.caption("觀測站資料由使用者指定的 API 或上傳 JSON 提供；解析器會嘗試自動找出站名、時間與溫度欄位。")
