
from pathlib import Path
import sqlite3

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB = ROOT / "db" / "nifty100.db"


def _read_query(query, params=(), db_path=DEFAULT_DB):
    """Execute a read-only query and return a DataFrame."""
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(query, conn, params=params)


@st.cache_data(ttl=600)
def get_companies():
    return _read_query("""
        SELECT c.id AS company_id,
               c.company_name,
               c.about_company,
               c.company_logo,
               c.website,
               c.nse_profile,
               c.bse_profile,
               c.roe_percentage,
               c.roce_percentage,
               s.broad_sector,
               s.sub_sector
        FROM companies c
        LEFT JOIN sectors s ON s.company_id = c.id
        ORDER BY c.company_name
    """)


@st.cache_data(ttl=600)
def get_ratios(ticker, year=None):
    query = "SELECT * FROM financial_ratios WHERE company_id = ?"
    params = [ticker]

    if year is not None:
        query += " AND year LIKE ?"
        params.append(f"%{year}%")

    query += " ORDER BY year"
    return _read_query(query, tuple(params))


@st.cache_data(ttl=600)
def get_pl(ticker):
    return _read_query(
        "SELECT * FROM profitandloss WHERE company_id = ? ORDER BY year",
        (ticker,),
    )


@st.cache_data(ttl=600)
def get_bs(ticker):
    return _read_query(
        "SELECT * FROM balancesheet WHERE company_id = ? ORDER BY year",
        (ticker,),
    )


@st.cache_data(ttl=600)
def get_cf(ticker):
    return _read_query(
        "SELECT * FROM cashflow WHERE company_id = ? ORDER BY year",
        (ticker,),
    )


@st.cache_data(ttl=600)
def get_sectors():
    return _read_query("""
        SELECT s.*, c.company_name
        FROM sectors s
        LEFT JOIN companies c ON c.id = s.company_id
        ORDER BY s.broad_sector, c.company_name
    """)


@st.cache_data(ttl=600)
def get_peers(group_name):
    return _read_query("""
        SELECT pg.peer_group_name,
               pg.company_id,
               pg.is_benchmark,
               c.company_name
        FROM peer_groups pg
        LEFT JOIN companies c ON c.id = pg.company_id
        WHERE pg.peer_group_name = ?
        ORDER BY pg.is_benchmark DESC, c.company_name
    """, (group_name,))


@st.cache_data(ttl=600)
def get_valuation(ticker):
    return _read_query("""
        SELECT m.*, c.company_name, s.broad_sector
        FROM market_cap m
        LEFT JOIN companies c ON c.id = m.company_id
        LEFT JOIN sectors s ON s.company_id = m.company_id
        WHERE m.company_id = ?
        ORDER BY m.year
    """, (ticker,))


@st.cache_data(ttl=600)
def get_pros_cons(ticker):
    return _read_query(
        "SELECT pros, cons FROM prosandcons WHERE company_id = ?",
        (ticker,),
    )


@st.cache_data(ttl=600)
def get_reports(ticker):
    return _read_query("""
        SELECT year, annual_report
        FROM documents
        WHERE company_id = ?
        ORDER BY year DESC
    """, (ticker,))
