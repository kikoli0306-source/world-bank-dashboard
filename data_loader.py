# data_loader.py
import requests
import pandas as pd
import streamlit as st

BASE_URL = "https://api.worldbank.org/v2"

# 指标名 -> World Bank 指标代码。每一个都能在 data.worldbank.org 查到。
INDICATORS = {
    "GDP per capita (USD)":            "NY.GDP.PCAP.CD",
    "Life expectancy (years)":         "SP.DYN.LE00.IN",
    "Education spending (% GDP)":      "SE.XPD.TOTL.GD.ZS",
    "Health spending (% GDP)":         "SH.XPD.CHEX.GD.ZS",
    "CO2 emissions per capita (tons)": "EN.ATM.CO2E.PC",
    "Population":                      "SP.POP.TOTL",
}


@st.cache_data(show_spinner=False)
def fetch_countries() -> pd.DataFrame:
    """Return real countries only (excludes aggregates like 'World', 'High income')."""
    r = requests.get(
        f"{BASE_URL}/country",
        params={"format": "json", "per_page": 400},
        timeout=30,
    )
    r.raise_for_status()
    payload = r.json()
    rows = []
    for item in payload[1]:
        # region.id == "NA" means this row is an aggregate, not a country
        if item["region"]["id"] == "NA":
            continue
        rows.append({
            "country_code": item["id"],
            "country":      item["name"],
            "region":       item["region"]["value"],
            "income_level": item["incomeLevel"]["value"],
        })
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def fetch_indicator(code: str, start_year: int = 2000, end_year: int = 2022) -> pd.DataFrame:
    r = requests.get(
        f"{BASE_URL}/country/all/indicator/{code}",
        params={"format": "json", "date": f"{start_year}:{end_year}", "per_page": 20000},
        timeout=60,
    )
    r.raise_for_status()
    payload = r.json()
    if len(payload) < 2 or payload[1] is None:
        return pd.DataFrame(columns=["country_code", "year", "value"])
    rows = [{
        "country_code": item.get("countryiso3code") or item["country"]["id"],
        "year":         int(item["date"]),
        "value":        item["value"],
    } for item in payload[1]]
    return pd.DataFrame(rows)


@st.cache_data(show_spinner="Downloading World Bank indicators (first load only)…")
def load_all_indicators(start_year: int = 2000, end_year: int = 2022) -> pd.DataFrame:
    """Wide table: one row per (country, year), one column per indicator."""
    countries = fetch_countries()
    years = pd.DataFrame({"year": range(start_year, end_year + 1)})
    merged = countries.merge(years, how="cross")
    for pretty, code in INDICATORS.items():
        df = fetch_indicator(code, start_year, end_year).rename(columns={"value": pretty})
        merged = merged.merge(df, on=["country_code", "year"], how="left")
    return merged