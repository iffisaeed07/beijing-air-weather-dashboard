"""Load and clean the original UCI CSV files and apply one shared filter."""
from pathlib import Path
import pandas as pd
import numpy as np

DATA_DIR = Path(__file__).resolve().parent / "data"
POLLUTANTS = ["PM2.5", "PM10", "SO2", "NO2", "CO", "O3"]
WEATHER = ["TEMP", "PRES", "DEWP", "RAIN", "WSPM"]
UNITS = {**dict.fromkeys(POLLUTANTS, "µg/m³"), "TEMP": "°C", "PRES": "hPa",
         "DEWP": "°C", "RAIN": "mm", "WSPM": "m/s"}
LABELS = {"TEMP": "Temperature", "PRES": "Pressure", "DEWP": "Dew point",
          "RAIN": "Rainfall", "WSPM": "Wind speed", "wd": "Wind direction",
          "station": "Monitoring station"}
REQUIRED = {"year", "month", "day", "hour", "station", "wd", "PM2.5"}


def measure_label(column):
    return f"{LABELS.get(column, column)} ({UNITS[column]})" if column in UNITS else column


def load_data(data_dir=DATA_DIR):
    """Keep input files unchanged; only transform an in-memory DataFrame."""
    files = sorted(Path(data_dir).glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV files in {data_dir}")
    frames = []
    for path in files:
        part = pd.read_csv(path, na_values=["NA", "N/A", ""], low_memory=False)
        part.columns = part.columns.str.strip()
        if not REQUIRED.issubset(part.columns):
            raise ValueError(f"{path.name}: missing required columns {sorted(REQUIRED - set(part.columns))}")
        frames.append(part)
    raw = pd.concat(frames, ignore_index=True, sort=False)
    result = raw.copy()
    original_missing = raw.isna().sum().to_dict()
    for column in ["year", "month", "day", "hour", *POLLUTANTS, *WEATHER]:
        if column in result:
            result[column] = pd.to_numeric(result[column], errors="coerce")
    for column in ["station", "wd"]:
        result[column] = result[column].astype("string").str.strip().replace("", pd.NA)
    result["wd"] = result["wd"].str.upper().fillna("Unknown")
    result["timestamp"] = pd.to_datetime(result[["year", "month", "day", "hour"]], errors="coerce")
    invalid_key = result["timestamp"].isna() | result["station"].isna()
    invalid_count = int(invalid_key.sum())
    result = result.loc[~invalid_key].copy()
    before = len(result)
    # A station can have one observation per timestamp. Keep earliest occurrence.
    result = result.drop_duplicates(subset=["station", "timestamp"], keep="first")
    duplicates = before - len(result)
    # Negative pollution, precipitation and wind speed are not physically meaningful.
    corrected = {}
    for column in [*POLLUTANTS, "RAIN", "WSPM"]:
        if column in result:
            bad = result[column] < 0
            corrected[column] = int(bad.sum())
            result.loc[bad, column] = np.nan
    # No invented measurements: keep NaNs for other charts; PM2.5 is our focal metric.
    missing_pm = int(result["PM2.5"].isna().sum())
    result = result.dropna(subset=["PM2.5"]).sort_values(["timestamp", "station"]).reset_index(drop=True)
    result["season"] = result["timestamp"].dt.month.map({
        12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring",
        6: "Summer", 7: "Summer", 8: "Summer", 9: "Autumn", 10: "Autumn", 11: "Autumn"})
    stats = {"files": len(files), "raw_rows": len(raw), "raw_columns": raw.shape[1],
             "invalid_keys_removed": invalid_count, "duplicate_keys_removed": duplicates,
             "missing_pm25_removed": missing_pm, "negative_readings_set_missing": corrected,
             "clean_rows": len(result), "missing_before": original_missing,
             "missing_after": result.isna().sum().to_dict()}
    return result, stats


def numeric_columns(df):
    """Extra numeric CSV columns become available without rewriting chart logic."""
    excluded = {"No", "year", "month", "day", "hour"}
    return [c for c in df.select_dtypes(include="number").columns
            if c not in excluded and df[c].notna().any()]


def apply_filters(df, start, end, station="All stations", winds=None, measure="PM2.5",
                  bounds=None, keyword=""):
    """All six UI controls produce the SAME filtered DataFrame for KPI and charts."""
    begin = pd.Timestamp(start).normalize()
    finish = pd.Timestamp(end).normalize() + pd.Timedelta(days=1)
    mask = df["timestamp"].ge(begin) & df["timestamp"].lt(finish)
    if station != "All stations":
        mask &= df["station"].eq(station)
    if winds is not None and len(winds):
        mask &= df["wd"].isin(winds)
    if bounds is not None:
        mask &= df[measure].between(bounds[0], bounds[1], inclusive="both")
    if keyword.strip():
        term = keyword.strip()
        # Literal search (not a regular expression), case-insensitive.
        text_columns = df.select_dtypes(include=["object", "string", "category"]).columns
        matches = pd.Series(False, index=df.index)
        for column in text_columns:
            matches |= df[column].astype("string").str.contains(term, case=False, regex=False, na=False)
        mask &= matches
    return df.loc[mask].copy()


def summary_metrics(df, measure):
    values = df[measure].dropna()
    return {"records": len(df), "mean": values.mean(), "high": values.max(), "low": values.min()}
