"""Helpers to fetch and parse CWA agricultural forecast JSON into structured records.

The parser is defensive: it looks for expected keys but tolerates small schema differences.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple

import requests

DEFAULT_URL = (
    "https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/F-A0010-001"
    "?Authorization=CWA-089BD464-7FD8-4B0B-A7C2-D8F8DE7C3C8F&downloadType=WEB&format=JSON"
)


def fetch_json(url: str = DEFAULT_URL, insecure: bool = True, timeout: int = 15) -> Any:
    try:
        resp = requests.get(url, timeout=timeout, verify=not insecure)
        resp.raise_for_status()
    except requests.exceptions.RequestException as e:
        # Surface network/SSL/HTTP errors with a clear message
        raise RuntimeError(f"HTTP request failed: {e}") from e

    # Try to decode JSON, and provide a helpful error if the response is not JSON
    try:
        return resp.json()
    except ValueError:
        preview = (resp.text or "")[:1000]
        raise RuntimeError(
            f"Response is not valid JSON (status={resp.status_code}). Content preview: {preview!r}"
        )


def _get_in(d: Dict, *keys):
    cur = d
    for k in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
        if cur is None:
            return None
    return cur


def parse_agri_forecasts(data: Any) -> List[Dict]:
    """Parse agricultural weather forecasts from the JSON into a list of locations.

    Each location dict contains:
      - locationName
      - lat, lon (if available)
      - max_daily: list of (label_or_date, temperature)
      - min_daily: list of (label_or_date, temperature)
    """
    results: List[Dict] = []

    # Try to find agrWeatherForecasts -> weatherForecasts -> location
    locations = None
    try_paths = [
        ("resources", "resource", "data", "agrWeatherForecasts", "weatherForecasts", "location"),
        ("data", "agrWeatherForecasts", "weatherForecasts", "location"),
    ]
    for path in try_paths:
        cur = data
        for p in path:
            if isinstance(cur, dict) and p in cur:
                cur = cur[p]
            else:
                cur = None
                break
        if cur:
            locations = cur
            break

    if not locations:
        # Fallback: search for any dict that contains 'weatherForecasts' key
        def search_for_key(obj, key):
            if isinstance(obj, dict):
                if key in obj:
                    return obj[key]
                for v in obj.values():
                    r = search_for_key(v, key)
                    if r:
                        return r
            elif isinstance(obj, list):
                for item in obj:
                    r = search_for_key(item, key)
                    if r:
                        return r
            return None

        wf = search_for_key(data, "weatherForecasts")
        if wf and isinstance(wf, dict) and "location" in wf:
            locations = wf["location"]

    if not locations or not isinstance(locations, list):
        return results

    for loc in locations:
        name = loc.get("locationName") or loc.get("location") or loc.get("name")
        lat = loc.get("lat") or loc.get("latitude")
        lon = loc.get("lon") or loc.get("longitude")

        # Find weatherElements list and extract MaxT and MinT (daily arrays)
        max_daily: List[Tuple[Optional[str], Optional[float]]] = []
        min_daily: List[Tuple[Optional[str], Optional[float]]] = []

        elements = loc.get("weatherElements") or loc.get("weatherElement") or []
        if isinstance(elements, dict):
            # sometimes weatherElements is a dict keyed by element short name
            # convert to a list of element dicts with an 'elementName' field so
            # downstream logic can detect MaxT/MinT, Wx, etc.
            conv = []
            for k, v in elements.items():
                if isinstance(v, dict):
                    item = {"elementName": k}
                    # merge the inner dict fields (like 'daily') into item
                    item.update(v)
                    conv.append(item)
                else:
                    conv.append({"elementName": k, "value": v})
            elements = conv

        for elem in elements:
            ename = elem.get("elementName") or elem.get("element") or elem.get("name") or ""
            if ename.lower() in ("maxt", "maxtemp", "maxtemperatures", "maxtemperature", "max_t") or "max" in ename.lower() and "t" in ename.lower():
                daily = elem.get("daily") or elem.get("time") or []
                for d in daily:
                    # d may be {"temperature": X, ...} or {"time": ..., "temperature": X}
                    temp = d.get("temperature") if isinstance(d, dict) else None
                    # prefer common date keys used in F-A0010-001 like 'dataDate'
                    label = None
                    if isinstance(d, dict):
                        label = d.get("dataDate") or d.get("startTime") or d.get("time") or d.get("date")
                    if temp is None:
                        # Some schemas use 'value' or plain number
                        temp = d.get("value") if isinstance(d, dict) else None
                    try:
                        tempf = float(temp) if temp is not None else None
                    except Exception:
                        tempf = None
                    max_daily.append((label, tempf))
            if ename.lower() in ("mint", "mintemp", "mintemperature", "min_t") or "min" in ename.lower() and "t" in ename.lower():
                daily = elem.get("daily") or elem.get("time") or []
                for d in daily:
                    temp = d.get("temperature") if isinstance(d, dict) else None
                    # prefer dataDate for min temps as well
                    label = None
                    if isinstance(d, dict):
                        label = d.get("dataDate") or d.get("startTime") or d.get("time") or d.get("date")
                    if temp is None:
                        temp = d.get("value") if isinstance(d, dict) else None
                    try:
                        tempf = float(temp) if temp is not None else None
                    except Exception:
                        tempf = None
                    min_daily.append((label, tempf))

        results.append({
            "locationName": name,
            "lat": lat,
            "lon": lon,
            "max_daily": max_daily,
            "min_daily": min_daily,
            "raw": loc,
        })

    return results


def fetch_agri_forecasts(url: str = DEFAULT_URL, insecure: bool = True) -> List[Dict]:
    data = fetch_json(url, insecure=insecure)
    return parse_agri_forecasts(data)


# -------------------------
# Station observations parsing
# -------------------------
def parse_station_observations(data: Any) -> List[Dict]:
    """Attempt to parse station observation JSON into a list of records.

    The parser is flexible: it searches the JSON for structures that look like
    station observation lists. Each returned record will contain:
      - stationName (or id)
      - obsTime (if present)
      - temperature (float when parseable)
      - lat, lon (if present)
      - raw (original item)

    If the input schema is different, prefer using the --file option or passing
    the correct API URL from the Streamlit sidebar.
    """
    results: List[Dict] = []

    def search_for_list(obj):
        # Return first list that seems to contain station entries
        if isinstance(obj, list):
            # Heuristic: list contains dicts with keys like 'station', 'stationName', 'temp', 'temperature'
            for item in obj:
                if isinstance(item, dict):
                    keys = " ".join(item.keys()).lower()
                    if any(k in keys for k in ("station", "stationname", "station_id", "temp", "temperature", "obs_time", "lat", "lon")):
                        return obj
            # otherwise still return list (fallback)
            return obj
        if isinstance(obj, dict):
            for v in obj.values():
                found = search_for_list(v)
                if found:
                    return found
        return None

    lst = search_for_list(data)
    if not lst:
        return results

    for item in lst:
        if not isinstance(item, dict):
            continue
        keys = {k.lower(): k for k in item.keys()}

        # Station name
        station = None
        for cand in ("stationname", "station", "station_id", "name"):
            if cand in keys:
                station = item[keys[cand]]
                break

        # Observation time
        obs_time = None
        # many schemas use ObsTime: {DateTime: '...'}
        if "obstime" in keys:
            ot = item[keys["obstime"]]
            if isinstance(ot, dict):
                # try DateTime or datetime
                obs_time = ot.get("DateTime") or ot.get("datetime") or ot.get("DateTimeUTC")
            else:
                obs_time = ot
        else:
            for cand in ("obs_time", "observation_time", "time", "obs_time_utc"):
                if cand in keys:
                    obs_time = item[keys[cand]]
                    break

        # Temperature
        temp = None
        # common location: WeatherElement -> AirTemperature or WeatherElement.Now -> AirTemperature
        if "weatherelement" in keys:
            we = item[keys["weatherelement"]]
            if isinstance(we, dict):
                # direct AirTemperature
                at = we.get("AirTemperature") or we.get("airtemperature")
                if at is None:
                    now = we.get("Now") or we.get("now")
                    if isinstance(now, dict):
                        at = now.get("AirTemperature") or now.get("airtemperature") or now.get("Temperature")
                try:
                    temp = float(at) if at is not None else None
                except Exception:
                    temp = None
        else:
            for cand in ("temperature", "temp", "ta", "t"):
                if cand in keys:
                    try:
                        temp = float(item[keys[cand]])
                    except Exception:
                        temp = None
                    break

        # Coordinates
        lat = None
        lon = None
        # common structure: GeoInfo -> Coordinates (list) -> StationLatitude / StationLongitude
        if "geoinfo" in keys:
            gi = item[keys["geoinfo"]]
            if isinstance(gi, dict):
                coords = gi.get("Coordinates") or gi.get("coordinates")
                if isinstance(coords, list) and coords:
                    first = coords[0]
                    try:
                        lat = float(first.get("StationLatitude") or first.get("stationlatitude") or first.get("StationLatitude"))
                    except Exception:
                        lat = None
                    try:
                        lon = float(first.get("StationLongitude") or first.get("stationlongitude") or first.get("StationLongitude"))
                    except Exception:
                        lon = None
        else:
            for cand in ("lat", "latitude"):
                if cand in keys:
                    try:
                        lat = float(item[keys[cand]])
                    except Exception:
                        lat = None
                    break
            for cand in ("lon", "lng", "longitude"):
                if cand in keys:
                    try:
                        lon = float(item[keys[cand]])
                    except Exception:
                        lon = None
                    break

        results.append({
            "stationName": station,
            "obsTime": obs_time,
            "temperature": temp,
            "lat": lat,
            "lon": lon,
            "raw": item,
        })

    return results


def fetch_station_observations(url: str, insecure: bool = True, timeout: int = 15) -> List[Dict]:
    """Fetch JSON from URL and parse as station observations.

    If the remote JSON uses a different schema, the parser will try to
    heuristically discover station items. You can also pass a local JSON via
    file upload in the Streamlit app.
    """
    data = fetch_json(url, insecure=insecure, timeout=timeout)
    return parse_station_observations(data)
