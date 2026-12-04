from stockdex import Ticker
from datetime import datetime
import pandas as pd
from flask import Flask, jsonify
import math
import numpy as np
from flask_cors import CORS


# -----------------------------
# HELPERS
# -----------------------------

def convert_to_number(x):
    if isinstance(x, str):
        x = x.replace(",", "")

        if "B" in x:
            return float(x.replace("B", "")) * 1e9
        elif "M" in x:
            return float(x.replace("M", "")) * 1e6
        elif "T" in x:
            return float(x.replace("T", "")) * 1e12
        else:
            try:
                return float(x)
            except:
                return None
    return x


def clean_numeric(df, col):
    if df is None or col not in df.columns:
        return
    df[col] = pd.to_numeric(df[col].apply(convert_to_number), errors="coerce")


def safe_latest(df, col):
    try:
        if df is None or col not in df.columns:
            return None

        s = pd.to_numeric(df[col], errors="coerce").dropna()
        if s.empty:
            return None

        return float(s.iloc[-1])
    except:
        return None


def safe_float(x):
    try:
        if x is None:
            return None
        if isinstance(x, float) and math.isnan(x):
            return None
        if isinstance(x, (np.floating, np.integer)):
            return float(x)
        return float(x)
    except:
        return None


def safe_ratio(df_num, col_num, df_den, col_den):
    try:
        num = safe_latest(df_num, col_num)
        den = safe_latest(df_den, col_den)

        if num is None or den is None or den == 0:
            return None

        return num / den
    except:
        return None


def make_json_safe(obj):
    if isinstance(obj, dict):
        return {k: make_json_safe(v) for k, v in obj.items()}

    if isinstance(obj, list):
        return [make_json_safe(i) for i in obj]

    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)

    if isinstance(obj, (np.integer,)):
        return int(obj)

    if isinstance(obj, (np.floating, float)):
        if math.isnan(obj):
            return None
        return float(obj)

    if obj is None:
        return None

    return obj


# -----------------------------
# FLASK APP
# -----------------------------

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

@app.route("/features/<symbol>")
def get_features(symbol):
    symbol = symbol.upper()
    ticker = Ticker(symbol)

    # -----------------------------
    # PRICE DATA
    # -----------------------------
    price = pd.DataFrame(
        ticker.yahoo_api_price(range="1y", dataGranularity="1d")
    )

    price["close"] = pd.to_numeric(price["close"], errors="coerce")

    price["daily_return"] = price["close"].pct_change()

    volatility_30d = safe_float(price["daily_return"].rolling(30).std().iloc[-1])
    volatility_90d = safe_float(price["daily_return"].rolling(90).std().iloc[-1])

    price["ma50"] = price["close"].rolling(50).mean()
    price["ma200"] = price["close"].rolling(200).mean()

    trend_signal = None
    try:
        if not price[["ma50", "ma200"]].iloc[-1].isnull().any():
            trend_signal = bool(price["ma50"].iloc[-1] > price["ma200"].iloc[-1])
    except:
        trend_signal = None

    # -----------------------------
    # QUARTERLY INCOME
    # -----------------------------
    quarterly = pd.DataFrame(
        ticker.yahoo_api_income_statement(frequency="quarterly")
    )

    if not quarterly.empty:
        cols = [
            "quarterlyTotalRevenue",
            "quarterlyBasicEPS",
            "quarterlyGrossProfit",
            "quarterlyOperatingIncome",
            "quarterlyNetIncome",
            "quarterlyEBITDA",
            "quarterlySellingGeneralAndAdministration",
            "quarterlyResearchAndDevelopment",
        ]

        for c in cols:
            clean_numeric(quarterly, c)

        if "quarterlyTotalRevenue" in quarterly.columns:
            quarterly["revenue_growth_qoq"] = quarterly["quarterlyTotalRevenue"].pct_change()
            quarterly["revenue_growth_yoy"] = quarterly["quarterlyTotalRevenue"].pct_change(4)

        if "quarterlyBasicEPS" in quarterly.columns:
            quarterly["eps_growth_qoq"] = quarterly["quarterlyBasicEPS"].pct_change()
            quarterly["eps_growth_yoy"] = quarterly["quarterlyBasicEPS"].pct_change(4)

        if "quarterlyGrossProfit" in quarterly.columns:
            quarterly["gross_margin"] = quarterly["quarterlyGrossProfit"] / quarterly["quarterlyTotalRevenue"]

        if "quarterlyOperatingIncome" in quarterly.columns:
            quarterly["operating_margin"] = quarterly["quarterlyOperatingIncome"] / quarterly["quarterlyTotalRevenue"]

        if "quarterlyNetIncome" in quarterly.columns:
            quarterly["net_margin"] = quarterly["quarterlyNetIncome"] / quarterly["quarterlyTotalRevenue"]

        if "quarterlyEBITDA" in quarterly.columns:
            quarterly["ebitda_margin"] = quarterly["quarterlyEBITDA"] / quarterly["quarterlyTotalRevenue"]

        if "quarterlySellingGeneralAndAdministration" in quarterly.columns:
            quarterly["sga_ratio"] = quarterly["quarterlySellingGeneralAndAdministration"] / quarterly["quarterlyTotalRevenue"]

        if "quarterlyResearchAndDevelopment" in quarterly.columns:
            quarterly["rd_ratio"] = quarterly["quarterlyResearchAndDevelopment"] / quarterly["quarterlyTotalRevenue"]

    # -----------------------------
    # CASH FLOW / INCOME
    # -----------------------------
    cashflow = pd.DataFrame(
        ticker.yahoo_api_cash_flow(frequency="annual")
    )

    income = pd.DataFrame(
        ticker.yahoo_api_income_statement(frequency="annual")
    )

    clean_numeric(cashflow, "annualFreeCashFlow")
    clean_numeric(cashflow, "annualOperatingCashFlow")
    clean_numeric(income, "annualTotalRevenue")

    if "annualOperatingCashFlow" in cashflow.columns:
        cashflow["ocf_growth"] = cashflow["annualOperatingCashFlow"].pct_change()

    fcf_margin = safe_ratio(
        cashflow, "annualFreeCashFlow",
        income, "annualTotalRevenue"
    )

    # -----------------------------
    # SHAREHOLDER YIELD
    # -----------------------------
    shareholder_yield = None

    try:
        shareholder_yield = (
            safe_latest(cashflow, "annualRepurchaseOfCapitalStock")
            + safe_latest(cashflow, "annualCashDividendsPaid")
            - safe_latest(cashflow, "annualCommonStockIssuance")
        )
    except:
        shareholder_yield = None

    # -----------------------------
    # FINAL FEATURES
    # -----------------------------
    features = {
        "volatility_30d": volatility_30d,
        "volatility_90d": volatility_90d,
        "trend_signal": trend_signal,

        "revenue_growth_qoq": safe_latest(quarterly, "revenue_growth_qoq"),
        "revenue_growth_yoy": safe_latest(quarterly, "revenue_growth_yoy"),

        "eps_growth_qoq": safe_latest(quarterly, "eps_growth_qoq"),
        "eps_growth_yoy": safe_latest(quarterly, "eps_growth_yoy"),

        "gross_margin": safe_latest(quarterly, "gross_margin"),
        "operating_margin": safe_latest(quarterly, "operating_margin"),
        "net_margin": safe_latest(quarterly, "net_margin"),
        "ebitda_margin": safe_latest(quarterly, "ebitda_margin"),

        "fcf_margin": fcf_margin,
        "ocf_growth": safe_latest(cashflow, "ocf_growth"),

        "sga_ratio": safe_latest(quarterly, "sga_ratio"),
        "rd_ratio": safe_latest(quarterly, "rd_ratio"),

        "shareholder_yield_signal": shareholder_yield
    }

    return jsonify(make_json_safe(features))


if __name__ == "__main__":
    app.run(debug=True)