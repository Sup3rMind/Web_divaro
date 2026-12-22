import base64
import csv
import io
import datetime
import html as html_lib
import json
import math
import os
import re
import ssl
import threading
import time
import traceback
import urllib.request
import xml.etree.ElementTree as ET

import numpy as np
import pyotp
import requests
import streamlit as st
import streamlit.components.v1 as components
from SmartApi import SmartConnect
from SmartApi.smartWebSocketV2 import SmartWebSocketV2

# =========================================================
# 1. PAGE CONFIG & VISIONOS SINGLE-FRAME LIQUID GLASS CSS
# =========================================================
st.set_page_config(
    page_title="NG Dual Cockpit v3.0 · Institutional Terminal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&family=JetBrains+Mono:wght@500;600;700&display=swap');

        :root {
            --bg-canvas: #000000;
            --bg-surface: #0D131A;
            --bg-elevated: #121A24;
            --border-subtle: #1E293B;
            --border-strong: #2A384C;
            --bull: #22C55E;
            --bull-bg: rgba(34, 197, 94, 0.12);
            --bull-bdr: rgba(34, 197, 94, 0.40);
            --bear: #EF4444;
            --bear-bg: rgba(239, 68, 68, 0.12);
            --bear-bdr: rgba(239, 68, 68, 0.42);
            --amber: #F59E0B;
            --amber-bg: rgba(245, 158, 11, 0.12);
            --amber-bdr: rgba(245, 158, 11, 0.40);
            --text-primary: #F1F5F9;
            --text-secondary: #CBD5E1;
            --text-muted: #94A3B8;
        }

        html, body, #root, .stApp, .main,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stMainBlockContainer"],
        [data-testid="stBottom"],
        [data-testid="stToolbar"] {
            font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif !important;
            color: var(--text-primary) !important;
            background: #000000 !important;
            background-color: #000000 !important;
            background-image: none !important;
        }

        header[data-testid="stHeader"] {
            background: #000000 !important;
            border-bottom: 1px solid #1E293B !important;
        }

        .block-container {
            padding-top: 4.1rem !important;
            padding-bottom: 2.6rem !important;
            padding-left: 1.0rem !important;
            padding-right: 1.0rem !important;
            max-width: 1100px !important;
            margin: 0 auto !important;
        }

        div[data-testid="stVerticalBlock"] {
            gap: 0.55rem !important;
        }

        /* --- SIDEBAR --- */
        section[data-testid="stSidebar"] {
            background: #070B10 !important;
            border-right: 1px solid #1E293B !important;
        }
        section[data-testid="stSidebar"] * { color: #F1F5F9 !important; }
        section[data-testid="stSidebar"] input {
            background: #0D131A !important;
            color: #F1F5F9 !important;
            -webkit-text-fill-color: #F1F5F9 !important;
            border: 1px solid #2A384C !important;
            border-radius: 8px !important;
        }

        /* --- INSTITUTIONAL HEADER BRANDING --- */
        .it-brand-wrap {
            display: flex;
            flex-direction: column;
            justify-content: center;
            height: 40px;
        }
        .it-brand-row {
            display: flex;
            align-items: center;
            gap: 9px;
        }
        .it-brand-title {
            font-size: 18px;
            font-weight: 800;
            letter-spacing: 0.3px;
            color: #F1F5F9;
            line-height: 1.1;
            white-space: nowrap;
        }
        .it-brand-sub {
            font-size: 11px;
            font-weight: 600;
            color: #94A3B8;
            letter-spacing: 0.6px;
            margin-top: 2px;
        }
        .it-live-badge {
            font-size: 10.5px;
            font-weight: 700;
            padding: 2px 8px;
            border-radius: 6px;
            letter-spacing: 0.5px;
            white-space: nowrap;
        }

        /* --- SINGLE START / STOP BUTTON & DOWNLOAD BUTTONS --- */
        div[data-testid="stButton"] button,
        div[data-testid="stDownloadButton"] button {
            border-radius: 8px !important;
            font-family: "Inter", sans-serif !important;
            font-weight: 700 !important;
            font-size: 13.5px !important;
            letter-spacing: 0.35px !important;
            height: 40px !important;
            min-height: 40px !important;
            padding: 0 16px !important;
            transition: background-color 0.15s ease, border-color 0.15s ease !important;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            white-space: nowrap !important;
            box-shadow: none !important;
        }
        /* Primary = START ENGINE (Solid Emerald Bull) */
        div[data-testid="stButton"] button[kind="primary"] {
            background: #22C55E !important;
            background-color: #22C55E !important;
            border: 1px solid #16A34A !important;
            color: #051B0D !important;
            -webkit-text-fill-color: #051B0D !important;
        }
        div[data-testid="stButton"] button[kind="primary"]:hover {
            background: #16A34A !important;
            border-color: #22C55E !important;
        }
        /* Secondary = STOP (Solid Crimson Bear) */
        div[data-testid="stButton"] button[kind="secondary"] {
            background: #EF4444 !important;
            background-color: #EF4444 !important;
            border: 1px solid #DC2626 !important;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
        }
        div[data-testid="stButton"] button[kind="secondary"]:hover {
            background: #DC2626 !important;
            border-color: #F87171 !important;
        }
        div[data-testid="stDownloadButton"] button {
            background: #0D131A !important;
            border: 1px solid #2A384C !important;
            color: #F1F5F9 !important;
            -webkit-text-fill-color: #F1F5F9 !important;
        }
        div[data-testid="stDownloadButton"] button:hover {
            background: #16202C !important;
            border-color: #22C55E !important;
        }
        div[data-testid="stButton"] button:disabled {
            background: #121A24 !important;
            color: #64748B !important;
            -webkit-text-fill-color: #64748B !important;
            border: 1px solid #1E293B !important;
            opacity: 1 !important;
        }

        /* --- SELECTBOX (DARK MATTE CHARCOAL FOR STREAMLIT 1.68+, ACTIVE & DISABLED) --- */
        [data-testid="stSelectbox"] [data-baseweb="select"] > div,
        [data-testid="stSelectbox"] [data-baseweb="base-input"],
        [data-testid="stSelectbox"] [role="combobox"] {
            background-color: #0D131A !important;
            background: #0D131A !important;
            border: 1px solid #2A384C !important;
            border-radius: 8px !important;
            min-height: 40px !important;
            color: #F1F5F9 !important;
            opacity: 1 !important;
        }
        [data-testid="stSelectbox"] [data-baseweb="select"] div,
        [data-testid="stSelectbox"] [data-baseweb="select"] span,
        [data-testid="stSelectbox"] [data-baseweb="select"] input {
            background-color: transparent !important;
            color: #F1F5F9 !important;
            -webkit-text-fill-color: #F1F5F9 !important;
            font-family: "JetBrains Mono", monospace !important;
            font-weight: 600 !important;
            font-size: 13.5px !important;
        }
        [data-testid="stSelectbox"] [data-baseweb="select"] > div {
            background-color: #0D131A !important;
        }
        [data-testid="stSelectbox"] svg {
            fill: #94A3B8 !important;
            color: #94A3B8 !important;
        }
        div[data-baseweb="popover"],
        div[data-baseweb="popover"] ul[role="listbox"] {
            background-color: #0D131A !important;
            border: 1px solid #2A384C !important;
            border-radius: 8px !important;
        }
        div[data-baseweb="popover"] li[role="option"] {
            background-color: #0D131A !important;
            color: #F1F5F9 !important;
            font-family: "JetBrains Mono", monospace !important;
            font-size: 13px !important;
        }
        div[data-baseweb="popover"] li[role="option"]:hover,
        div[data-baseweb="popover"] li[aria-selected="true"] {
            background-color: #16202C !important;
            color: #22C55E !important;
        }

        /* --- MINIMAL INSTITUTIONAL UNDERLINE TABS --- */
        div[data-testid="stTabs"] [role="tablist"],
        div[data-testid="stTabs"] [data-baseweb="tab-list"] {
            background: transparent !important;
            border: none !important;
            border-bottom: 1px solid #1E293B !important;
            border-radius: 0 !important;
            padding: 0 !important;
            gap: 22px !important;
            margin-top: 4px !important;
            margin-bottom: 10px !important;
            box-shadow: none !important;
        }
        div[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
            background-color: #22C55E !important;
            height: 2px !important;
        }
        div[data-testid="stTabs"] button[role="tab"],
        div[data-testid="stTabs"] button[data-baseweb="tab"] {
            flex: 0 0 auto !important;
            border-radius: 0 !important;
            padding: 8px 4px !important;
            height: 36px !important;
            font-size: 13px !important;
            font-weight: 700 !important;
            letter-spacing: 0.6px !important;
            color: #94A3B8 !important;
            opacity: 1 !important;
            background: transparent !important;
            border: none !important;
            border-bottom: 2px solid transparent !important;
        }
        div[data-testid="stTabs"] button[role="tab"] p,
        div[data-testid="stTabs"] button[role="tab"] *,
        div[data-testid="stTabs"] button[data-baseweb="tab"] p,
        div[data-testid="stTabs"] button[data-baseweb="tab"] * {
            color: #94A3B8 !important;
            -webkit-text-fill-color: #94A3B8 !important;
            font-weight: 700 !important;
            font-size: 13px !important;
            opacity: 1 !important;
        }
        div[data-testid="stTabs"] button[role="tab"][aria-selected="true"],
        div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {
            background: transparent !important;
            color: #22C55E !important;
            border-bottom: 2px solid #22C55E !important;
            box-shadow: none !important;
        }
        div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] p,
        div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] *,
        div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] p,
        div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] * {
            color: #22C55E !important;
            -webkit-text-fill-color: #22C55E !important;
        }

        /* --- UNIFIED MAIN CARD --- */
        .it-card {
            background: var(--bg-surface);
            border: 1px solid var(--border-subtle);
            border-radius: 12px;
            padding: 14px 16px;
        }
        .it-conf-banner {
            border-radius: 8px;
            padding: 10px 14px;
            margin-bottom: 14px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 12px;
            font-size: 14px;
            font-weight: 800;
            letter-spacing: 0.4px;
            border-width: 1px;
            border-style: solid;
        }

        /* --- 5-COLUMN KEY METRICS ROW --- */
        .it-metrics-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 10px;
            padding-bottom: 14px;
            border-bottom: 1px solid #1E293B;
            margin-bottom: 14px;
        }
        .it-metric-cell {
            padding-right: 10px;
            border-right: 1px solid #1E293B;
            min-width: 0;
            font-variant-numeric: tabular-nums;
        }
        .it-metric-cell:last-child {
            border-right: none;
            padding-right: 0;
        }
        .it-m-lbl {
            font-size: 11px;
            font-weight: 700;
            color: #94A3B8;
            letter-spacing: 0.6px;
            margin-bottom: 4px;
        }
        .it-m-val {
            font-family: "JetBrains Mono", monospace;
            font-size: 20px;
            font-weight: 700;
            line-height: 1.15;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .it-m-sub {
            font-family: "JetBrains Mono", monospace;
            font-size: 11.5px;
            font-weight: 600;
            margin-top: 3px;
            color: #94A3B8;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        /* --- PAIRED DUAL FLOW & MOMENTUM SECTION --- */
        .it-section-title {
            font-size: 11.5px;
            font-weight: 700;
            color: #94A3B8;
            letter-spacing: 0.7px;
            margin-bottom: 10px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .it-flow-group {
            display: flex;
            flex-direction: column;
            gap: 10px;
            margin-bottom: 12px;
        }
        .it-flow-row-hdr {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-family: "JetBrains Mono", Consolas, monospace;
            font-size: 15.5px;
            font-weight: 800;
            letter-spacing: 0.35px;
            margin-bottom: 6px;
            font-variant-numeric: tabular-nums;
        }
        .it-flow-track {
            height: 7px;
            border-radius: 3px;
            background: #FF3131;
            overflow: hidden;
            display: flex;
            box-shadow: none;
        }
        .it-flow-fill {
            height: 100%;
            background: #39FF14;
            transition: width 0.2s linear;
            border-right: 2px solid #000000;
        }

        /* --- CHECKLIST PILLS + EARLY WARNING --- */
        .it-pills-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 8px;
            padding-bottom: 14px;
            border-bottom: 1px solid #1E293B;
            margin-bottom: 14px;
        }
        .it-pill-wrap {
            display: flex;
            flex-wrap: wrap;
            gap: 7px;
        }
        .it-chk-pill {
            font-family: "JetBrains Mono", monospace;
            font-size: 11.5px;
            font-weight: 700;
            padding: 4px 10px;
            border-radius: 999px;
            border: 1px solid #2A384C;
        }
        .it-warn-chip {
            font-family: "JetBrains Mono", monospace;
            font-size: 11.5px;
            font-weight: 700;
            padding: 4px 10px;
            border-radius: 6px;
        }

        /* --- DUAL ENGINE SIGNAL STRIP --- */
        .it-signal-strip {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 14px;
            background: #090D13;
            border: 1px solid #1E293B;
            border-radius: 10px;
            padding: 11px 14px;
        }
        .it-sig-col {
            min-width: 0;
        }
        .it-sig-col-right {
            border-left: 1px solid #1E293B;
            padding-left: 14px;
        }
        .it-sig-main {
            font-size: 16px;
            font-weight: 800;
            line-height: 1.25;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .it-sig-sub {
            font-family: "JetBrains Mono", monospace;
            font-size: 12.5px;
            font-weight: 600;
            margin-top: 4px;
            color: #94A3B8;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        /* --- TAB CONTENT PANELS --- */
        .it-depth-layout {
            display: grid;
            grid-template-columns: 1.35fr 1fr;
            gap: 12px;
            align-items: stretch;
        }
        .it-panel-hdr {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 12.5px;
            font-weight: 700;
            letter-spacing: 0.55px;
            color: #F1F5F9;
            margin-bottom: 10px;
            padding-bottom: 7px;
            border-bottom: 1px solid #1E293B;
        }
        .it-depth-tbl {
            width: 100%;
            border-collapse: collapse;
            font-family: "JetBrains Mono", monospace;
            font-size: 13.5px;
            font-variant-numeric: tabular-nums;
        }
        .it-depth-tbl th {
            color: #94A3B8;
            font-size: 11.5px;
            font-weight: 700;
            padding: 4px 6px 7px 6px;
            border-bottom: 1px solid #1E293B;
        }
        .it-depth-tbl td {
            padding: 5px 7px;
            font-weight: 700;
            border-bottom: 1px solid #121A24;
        }
        .it-depth-foot {
            margin-top: 10px;
            padding-top: 8px;
            border-top: 1px solid #1E293B;
            display: flex;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 8px;
            font-family: "JetBrains Mono", monospace;
            font-size: 12.5px;
            font-weight: 700;
        }
        .it-matrix-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(152px, 1fr));
            gap: 7px;
        }
        .it-matrix-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #090D13;
            border: 1px solid #1E293B;
            border-radius: 8px;
            padding: 6px 10px;
            font-family: "JetBrains Mono", monospace;
            font-size: 13px;
            font-weight: 600;
            font-variant-numeric: tabular-nums;
        }
        .it-log-box {
            background: #070B10;
            border: 1px solid #1E293B;
            border-radius: 10px;
            padding: 10px 12px;
            height: 200px;
            overflow-y: auto;
            font-family: "JetBrains Mono", Consolas, monospace;
            font-size: 12.5px;
            line-height: 1.55;
            color: #E2E8F0;
            white-space: pre-wrap;
            word-break: break-word;
        }
        .it-footer-bar {
            background: #0A0F15;
            border: 1px solid #1E293B;
            border-radius: 10px;
            padding: 9px 14px;
            margin-top: 4px;
            font-family: "JetBrains Mono", monospace;
            font-size: 12px;
            font-weight: 600;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
        }

        /* --- ACCURACY METER & TRADE LEDGER TAB --- */
        .it-acc-top {
            display: grid;
            grid-template-columns: 1.25fr 1.75fr;
            gap: 12px;
            margin-bottom: 10px;
        }
        .it-meter-val {
            font-family: "JetBrains Mono", monospace;
            font-size: 32px;
            font-weight: 800;
            line-height: 1.1;
            margin: 4px 0 10px 0;
        }
        .it-meter-track {
            height: 12px;
            border-radius: 999px;
            background: #1A2330;
            overflow: hidden;
            margin-bottom: 10px;
        }
        .it-meter-fill {
            height: 100%;
            border-radius: 999px;
            transition: width 0.3s ease;
        }
        .it-meter-stats {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 8px;
            padding-top: 8px;
            border-top: 1px solid #1E293B;
            font-family: "JetBrains Mono", monospace;
        }
        .it-period-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 10px;
        }
        .it-period-box {
            background: #090D13;
            border: 1px solid #1E293B;
            border-radius: 10px;
            padding: 12px 13px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            font-variant-numeric: tabular-nums;
        }
        .it-period-lbl {
            font-size: 11px;
            font-weight: 700;
            color: #94A3B8;
            letter-spacing: 0.6px;
        }
        .it-period-pnl {
            font-family: "JetBrains Mono", monospace;
            font-size: 20px;
            font-weight: 800;
            margin: 6px 0 4px 0;
            line-height: 1.15;
        }
        .it-period-acc {
            font-family: "JetBrains Mono", monospace;
            font-size: 13px;
            font-weight: 700;
            margin-bottom: 6px;
        }
        .it-period-sub {
            font-family: "JetBrains Mono", monospace;
            font-size: 11px;
            color: #94A3B8;
        }
        .it-trade-tbl-wrap {
            overflow-x: auto;
        }
        .it-trade-tbl {
            width: 100%;
            border-collapse: collapse;
            font-family: "JetBrains Mono", monospace;
            font-size: 12.5px;
            font-variant-numeric: tabular-nums;
        }
        .it-trade-tbl th {
            color: #94A3B8;
            font-size: 11px;
            font-weight: 700;
            text-align: left;
            padding: 6px 8px;
            border-bottom: 1px solid #1E293B;
            white-space: nowrap;
        }
        .it-trade-tbl td {
            padding: 6px 8px;
            border-bottom: 1px solid #121A24;
            font-weight: 600;
            white-space: nowrap;
        }
        .it-sync-pill {
            font-family: "JetBrains Mono", monospace;
            font-size: 10.5px;
            font-weight: 700;
            padding: 2px 8px;
            border-radius: 6px;
        }

        @media (max-width: 760px) {
            .it-acc-top { grid-template-columns: 1fr; }
            .it-period-grid { grid-template-columns: 1fr; }
            .block-container { padding-top: 3.9rem !important; padding-bottom: 5.2rem !important; }
            .it-metrics-grid { grid-template-columns: repeat(2, 1fr); gap: 10px; }
            .it-metric-cell { border-right: none; padding-right: 0; border-bottom: 1px solid #1E293B; padding-bottom: 8px; }
            .it-m-val { font-size: 18px; }
            .it-signal-strip { grid-template-columns: 1fr; gap: 10px; }
            .it-sig-col-right { border-left: none; padding-left: 0; border-top: 1px solid #1E293B; padding-top: 10px; }
            .it-depth-layout { grid-template-columns: 1fr; }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# =========================================================
# 2. SHARED HELPERS & CONSTANTS (UNTOUCHED PARAMETERS)
# =========================================================
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
EXCHANGE = "MCX"
NG_LOT_SIZE = 1250
LOT_SIZE = 1250

# SuperNova v3 parameters — exact original values
APP_VERSION = "v3"
CONF_MIN = 60
SIGNAL_COOLDOWN_SEC = 180
ATR_MIN = 0.02

HUB_BUILD_VER = "v7_4_sharp_flow_sync"


def now_ist() -> datetime.datetime:
    return datetime.datetime.now(IST)


def get_secret(key: str, default: str = "") -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.environ.get(key, default).strip()


def get_password_secret() -> str:
    """Supports both PASSWORD (V19) and PWD (SuperNova v3) in Secrets/env."""
    return get_secret("PASSWORD") or get_secret("PWD")


def get_noaa_secret() -> str:
    """Supports NOAA_API_KEY, NOAA_TOKEN, NOAA_KEY, NOAA, WEATHER_API_KEY, or WEATHER_KEY in Secrets/env."""
    raw = (
        get_secret("NOAA_API_KEY")
        or get_secret("NOAA_TOKEN")
        or get_secret("NOAA_KEY")
        or get_secret("NOAA")
        or get_secret("WEATHER_API_KEY")
        or get_secret("WEATHER_KEY")
    )
    return raw.strip().strip('"').strip("'")


def get_eia_secret() -> str:
    """Supports EIA_API_KEY, EIA_KEY, EIA_TOKEN, or EIA in Streamlit Secrets/env."""
    raw = (
        get_secret("EIA_API_KEY")
        or get_secret("EIA_KEY")
        or get_secret("EIA_TOKEN")
        or get_secret("EIA")
    )
    return raw.strip().strip('"').strip("'")


LEDGER_FILE = "NG_Trade_Ledger.csv"
LEDGER_FIELDS = [
    "trade_id", "date", "entry_time", "exit_time", "symbol", "engine",
    "side", "signal", "entry_price", "exit_price", "points", "pnl",
    "exit_reason", "result",
]


class TradeLedgerStore:
    """Persistent Virtual Trade Ledger with Local CSV + Optional GitHub / Google Sheets Cloud Sync."""

    def __init__(self, filepath: str = LEDGER_FILE):
        self.filepath = filepath
        self.lock = threading.RLock()
        self.trades = []
        self.seen_ids = set()
        self.sync_mode = "LOCAL CSV"
        self.sync_status = "Local only (Download backup or add GITHUB_TOKEN / GSHEET_WEBHOOK_URL)"
        self.github_token = get_secret("GITHUB_TOKEN")
        self.github_repo = get_secret("GITHUB_REPO")
        self.github_branch = get_secret("GITHUB_BRANCH", "main") or "main"
        self.gsheet_url = get_secret("GSHEET_WEBHOOK_URL") or get_secret("GOOGLE_SHEET_WEBHOOK")
        self._load_local()
        if self.github_token and self.github_repo:
            self.sync_mode = "GITHUB SYNC"
            self.sync_status = f"GitHub Auto-Sync ({self.github_repo})"
            threading.Thread(target=self._pull_from_github, daemon=True).start()
        elif self.gsheet_url:
            self.sync_mode = "GSHEET SYNC"
            self.sync_status = "Google Sheets Auto-Sync Active"
            threading.Thread(target=self._pull_from_gsheet, daemon=True).start()

    @staticmethod
    def _normalize_row(r: dict) -> dict:
        try:
            entry_p = float(r.get("entry_price", 0) or 0)
            exit_p = float(r.get("exit_price", 0) or 0)
            pts = float(r.get("points", 0) or 0)
            pnl = float(r.get("pnl", 0) or 0)
            res = str(r.get("result", "")).strip().upper()
            if not res:
                res = "WIN" if pnl > 0 else ("LOSS" if pnl < 0 else "FLAT")
            tid = str(r.get("trade_id", "")).strip()
            if not tid:
                tid = f"{r.get('date', '')}-{r.get('exit_time', '')}-{r.get('side', '')}-{entry_p:.2f}-{exit_p:.2f}"
            return {
                "trade_id": tid,
                "date": str(r.get("date", "")).strip()[:10],
                "entry_time": str(r.get("entry_time", "")).strip()[:8],
                "exit_time": str(r.get("exit_time", "")).strip()[:8],
                "symbol": str(r.get("symbol", "")).strip(),
                "engine": str(r.get("engine", "SN v3")).strip(),
                "side": str(r.get("side", "")).strip().upper(),
                "signal": str(r.get("signal", "")).strip(),
                "entry_price": round(entry_p, 2),
                "exit_price": round(exit_p, 2),
                "points": round(pts, 2),
                "pnl": round(pnl, 2),
                "exit_reason": str(r.get("exit_reason", "")).strip(),
                "result": res,
            }
        except Exception:
            return None

    def _merge_rows(self, rows: list) -> int:
        added = 0
        with self.lock:
            for raw in rows:
                norm = self._normalize_row(raw)
                if not norm or not norm["date"] or norm["trade_id"] in self.seen_ids:
                    continue
                self.seen_ids.add(norm["trade_id"])
                self.trades.append(norm)
                added += 1
            if added:
                self.trades.sort(key=lambda x: (x["date"], x["exit_time"], x["trade_id"]))
        return added

    def _load_local(self):
        if not os.path.exists(self.filepath):
            return
        try:
            with open(self.filepath, "r", encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            self._merge_rows(rows)
        except Exception:
            log_sn_error("TradeLedger Load Local")

    def _save_local(self):
        try:
            with self.lock:
                snapshot = list(self.trades)
            tmp_path = self.filepath + ".tmp"
            with open(tmp_path, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=LEDGER_FIELDS)
                w.writeheader()
                w.writerows(snapshot)
            os.replace(tmp_path, self.filepath)
        except Exception:
            log_sn_error("TradeLedger Save Local")

    def to_csv_bytes(self) -> bytes:
        with self.lock:
            snapshot = list(self.trades)
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=LEDGER_FIELDS)
        w.writeheader()
        w.writerows(snapshot)
        return buf.getvalue().encode("utf-8")

    def import_csv_bytes(self, raw_bytes: bytes) -> int:
        try:
            text = raw_bytes.decode("utf-8-sig", errors="ignore")
            rows = list(csv.DictReader(io.StringIO(text)))
            added = self._merge_rows(rows)
            if added:
                self._save_local()
                if self.github_token and self.github_repo:
                    threading.Thread(target=self._push_to_github, daemon=True).start()
            return added
        except Exception:
            log_sn_error("TradeLedger Import CSV")
            return 0

    def record_trade(
        self,
        symbol: str,
        side: str,
        signal: str,
        entry_time: str,
        entry_price: float,
        exit_price: float,
        exit_reason: str,
        engine: str = "SN v3",
    ):
        if entry_price <= 0 or exit_price <= 0:
            return
        now_dt = now_ist()
        pts = (exit_price - entry_price) if side == "BUY" else (entry_price - exit_price)
        pnl = pts * LOT_SIZE
        res = "WIN" if pnl > 0 else ("LOSS" if pnl < 0 else "FLAT")
        trade_row = {
            "trade_id": f"{now_dt.strftime('%Y%m%d%H%M%S')}-{len(self.trades) + 1}",
            "date": now_dt.strftime("%Y-%m-%d"),
            "entry_time": entry_time or now_dt.strftime("%H:%M:%S"),
            "exit_time": now_dt.strftime("%H:%M:%S"),
            "symbol": symbol or "NATURALGAS",
            "engine": engine,
            "side": side,
            "signal": signal or side,
            "entry_price": round(float(entry_price), 2),
            "exit_price": round(float(exit_price), 2),
            "points": round(float(pts), 2),
            "pnl": round(float(pnl), 2),
            "exit_reason": exit_reason,
            "result": res,
        }
        added = self._merge_rows([trade_row])
        if added:
            self._save_local()
            if self.github_token and self.github_repo:
                threading.Thread(target=self._push_to_github, daemon=True).start()
            elif self.gsheet_url:
                threading.Thread(target=self._push_to_gsheet, args=(trade_row,), daemon=True).start()

    def _pull_from_github(self):
        try:
            url = f"https://api.github.com/repos/{self.github_repo}/contents/{self.filepath}"
            headers = {
                "Authorization": f"token {self.github_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "NGDualCockpit/1.0",
            }
            r = requests.get(url, headers=headers, params={"ref": self.github_branch}, timeout=10)
            if r.status_code == 200:
                content_b64 = r.json().get("content", "")
                if content_b64:
                    raw = base64.b64decode(content_b64)
                    added = self._merge_rows(list(csv.DictReader(io.StringIO(raw.decode("utf-8", errors="ignore")))))
                    if added:
                        self._save_local()
                with self.lock:
                    self.sync_status = f"GitHub Synced ({len(self.trades)} trades)"
            elif r.status_code == 404:
                with self.lock:
                    self.sync_status = f"GitHub Ready ({self.github_repo})"
            else:
                with self.lock:
                    self.sync_status = f"GitHub Pull HTTP {r.status_code}"
        except Exception:
            log_sn_error("TradeLedger GitHub Pull")

    def _push_to_github(self):
        try:
            url = f"https://api.github.com/repos/{self.github_repo}/contents/{self.filepath}"
            headers = {
                "Authorization": f"token {self.github_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "NGDualCockpit/1.0",
            }
            sha = None
            r_get = requests.get(url, headers=headers, params={"ref": self.github_branch}, timeout=10)
            if r_get.status_code == 200:
                sha = r_get.json().get("sha")
            csv_b64 = base64.b64encode(self.to_csv_bytes()).decode("ascii")
            payload = {
                "message": f"Auto-save NG trade ledger ({now_ist().strftime('%Y-%m-%d %H:%M IST')})",
                "content": csv_b64,
                "branch": self.github_branch,
            }
            if sha:
                payload["sha"] = sha
            r_put = requests.put(url, headers=headers, json=payload, timeout=12)
            with self.lock:
                if r_put.status_code in (200, 201):
                    self.sync_status = f"GitHub Synced · {now_ist().strftime('%H:%M IST')}"
                else:
                    self.sync_status = f"GitHub Push HTTP {r_put.status_code}"
        except Exception:
            log_sn_error("TradeLedger GitHub Push")

    def _pull_from_gsheet(self):
        try:
            r = requests.get(self.gsheet_url, timeout=10)
            if r.status_code == 200:
                data = r.json()
                rows = data if isinstance(data, list) else (data.get("trades") or [])
                added = self._merge_rows(rows)
                if added:
                    self._save_local()
                with self.lock:
                    self.sync_status = f"Google Sheet Synced ({len(self.trades)} trades)"
        except Exception:
            log_sn_error("TradeLedger GSheet Pull")

    def _push_to_gsheet(self, trade_row: dict):
        try:
            r = requests.post(self.gsheet_url, json=trade_row, timeout=10)
            with self.lock:
                if r.status_code in (200, 201):
                    self.sync_status = f"Google Sheet Synced · {now_ist().strftime('%H:%M IST')}"
                else:
                    self.sync_status = f"GSheet Push HTTP {r.status_code}"
        except Exception:
            log_sn_error("TradeLedger GSheet Push")

    @staticmethod
    def _calc_stats(subset: list) -> dict:
        total = len(subset)
        wins = sum(1 for t in subset if t["pnl"] > 0)
        losses = sum(1 for t in subset if t["pnl"] < 0)
        decided = wins + losses
        acc = (wins / decided * 100.0) if decided > 0 else 0.0
        net_pnl = sum(t["pnl"] for t in subset)
        gross_win = sum(t["pnl"] for t in subset if t["pnl"] > 0)
        gross_loss = abs(sum(t["pnl"] for t in subset if t["pnl"] < 0))
        pf = (gross_win / gross_loss) if gross_loss > 0 else (gross_win if gross_win > 0 else 0.0)
        return {
            "total": total,
            "wins": wins,
            "losses": losses,
            "accuracy": round(acc, 1),
            "pnl": round(net_pnl, 2),
            "profit_factor": round(pf, 2),
        }

    def get_analytics(self) -> dict:
        today = now_ist().date()
        week_start = today - datetime.timedelta(days=today.weekday())  # Monday of current week
        month_prefix = today.strftime("%Y-%m")
        today_str = today.strftime("%Y-%m-%d")

        with self.lock:
            all_trades = list(self.trades)
            sync_mode = self.sync_mode
            sync_status = self.sync_status

        daily_list = []
        weekly_list = []
        monthly_list = []
        for t in all_trades:
            d_str = t.get("date", "")
            if d_str == today_str:
                daily_list.append(t)
            if d_str.startswith(month_prefix):
                monthly_list.append(t)
            try:
                td = datetime.datetime.strptime(d_str, "%Y-%m-%d").date()
                if week_start <= td <= today:
                    weekly_list.append(t)
            except Exception:
                pass

        return {
            "overall": self._calc_stats(all_trades),
            "daily": self._calc_stats(daily_list),
            "weekly": self._calc_stats(weekly_list),
            "monthly": self._calc_stats(monthly_list),
            "recent": list(reversed(all_trades[-25:])),
            "sync_mode": sync_mode,
            "sync_status": sync_status,
        }


def log_sn_error(context_name: str):
    try:
        with open("SuperNova_Crash_Log.txt", "a") as f:
            f.write(f"[{now_ist()}] CRASH IN: {context_name}\n")
            traceback.print_exc(file=f)
            f.write("=" * 60 + "\n")
    except Exception:
        pass


def fetch_intraday_3m_candles(smart_api, token: str, max_candles: int = 10) -> list:
    """Backfills today's completed 3-minute candles so ATR/3M MOM/Z-Score are accurate immediately."""
    try:
        ist_now = now_ist()
        from_dt = ist_now.replace(hour=9, minute=0, second=0, microsecond=0)
        if ist_now < from_dt:
            return []
        params = {
            "exchange": EXCHANGE,
            "symboltoken": str(token),
            "interval": "THREE_MINUTE",
            "fromdate": from_dt.strftime("%Y-%m-%d %H:%M"),
            "todate": ist_now.strftime("%Y-%m-%d %H:%M"),
        }
        res = smart_api.getCandleData(params)
        if res and res.get("status") and res.get("data"):
            rows = res["data"]
            candles = []
            for r in rows[-max_candles:]:
                if isinstance(r, list) and len(r) >= 5:
                    candles.append({
                        "O": float(r[1]),
                        "H": float(r[2]),
                        "L": float(r[3]),
                        "C": float(r[4]),
                    })
            return candles
    except Exception:
        pass
    return []


# =========================================================
# 3. ENGINE 1: V19 MCX NG CALIBRATED ENGINE (EXACT LOGIC)
# =========================================================
class NGEngineV19:
    def __init__(self):
        self.lock = threading.RLock()

        self.ng_dynamic_token = None
        self.ng_symbol = "SELECT CONTRACT"

        # --- NG SPECIFIC CALIBRATION (EXACT) ---
        self.atr_buffer = 0.8
        self.zone_buffer = 1.5

        self.system_live = False
        self.is_connecting = False
        self.logs = []
        self.signal_seq = 0
        self.last_spoken_text = ""

        self.news_title = "Fetching latest NG updates..."
        self.news_impact = "WAIT"
        self.news_color = "#CBD5E1"
        self.news_time = "--:--:--"

        self._reset_market_state()
        self.write_log("V19 NG Web Engine Ready.")
        threading.Thread(target=self.live_news_scheduler, daemon=True).start()

    def _reset_market_state(self):
        with self.lock:
            self.current_ltp = 0.0
            self.vwap = 0.0
            self.pcr_val = 1.0
            self.pcr_bar_val = 0.5
            self.candles = []
            self.curr_candle = {"O": 0.0, "H": 0.0, "L": 0.0, "C": 0.0}
            self.candle_start_time = 0.0
            self.active_zone = None
            self.zone_high = 0.0
            self.zone_low = 999999.0
            self.early_warning_active = False
            self.warning_dir = "NONE"
            self.last_logged_sig = ""
            self.raw_sig = "STANDBY"
            self.raw_col = "#CBD5E1"
            self.cond_vwap_ok = False
            self.cond_mom = False
            self.cond_zone = False
            self.cond_pre_atr = False
            self.cond_atr = False
            self.all_levels = {}

    def write_log(self, message: str):
        t = now_ist().strftime("%H:%M:%S")
        with self.lock:
            self.logs.insert(0, f"[{t}] {message}")
            if len(self.logs) > 120:
                self.logs.pop()

    def live_news_scheduler(self):
        bull_words = [
            "up", "rise", "jump", "surge", "gain", "higher",
            "demand", "shortage", "cold", "winter", "rally", "boost", "deficit",
        ]
        bear_words = [
            "down", "fall", "drop", "plunge", "lower", "loss",
            "surplus", "inventory", "warm", "slump", "weak",
        ]

        while True:
            try:
                url = "https://feeds.finance.yahoo.com/rss/2.0/headline?s=NG=F&region=US&lang=en-US"
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=10) as response:
                    xml_data = response.read()

                root = ET.fromstring(xml_data)
                item = root.find(".//item")
                if item is not None and item.find("title") is not None:
                    title = item.find("title").text or ""
                    title_lower = title.lower()

                    b_score = sum(1 for w in bull_words if w in title_lower)
                    br_score = sum(1 for w in bear_words if w in title_lower)

                    if "eia" in title_lower or "storage" in title_lower:
                        if b_score > br_score:
                            impact, color = "[+] BULLISH INVENTORY", "#38BDF8"
                        else:
                            impact, color = "[-] BEARISH INVENTORY", "#38BDF8"
                    else:
                        if b_score > br_score:
                            impact, color = "[+] BULLISH", "#22C55E"
                        elif br_score > b_score:
                            impact, color = "[-] BEARISH", "#EF4444"
                        else:
                            impact, color = "[=] NEUTRAL", "#FFFFFF"

                    fetch_t = now_ist().strftime("%H:%M:%S")
                    with self.lock:
                        self.news_title = title
                        self.news_impact = impact
                        self.news_color = color
                        self.news_time = fetch_t
            except Exception:
                pass
            time.sleep(120)

    def init_with_session(self, smart_api, token: str, symbol: str, backfill_candles: list = None, should_abort=None):
        if callable(should_abort) and should_abort():
            return

        self._reset_market_state()
        with self.lock:
            self.ng_dynamic_token = str(token).strip()
            self.ng_symbol = str(symbol or "NATURALGAS").strip()
            if backfill_candles:
                self.candles = list(backfill_candles[-10:])

        self.write_log(f"Active NG Token Set: {self.ng_dynamic_token} ({self.ng_symbol})")
        if backfill_candles:
            self.write_log(f"Backfilled {len(backfill_candles)} intraday 3m candles.")
        self.write_log("Calculating Auto-Matrix Levels...")

        ist_now = now_ist()
        last_day = ist_now - datetime.timedelta(days=1)
        if last_day.weekday() == 6:
            last_day = last_day - datetime.timedelta(days=2)
        elif last_day.weekday() == 5:
            last_day = last_day - datetime.timedelta(days=1)

        lookback_start = last_day - datetime.timedelta(days=3)
        from_date = lookback_start.strftime("%Y-%m-%d 00:00")
        to_date = last_day.strftime("%Y-%m-%d 23:59")

        historic_param = {
            "exchange": EXCHANGE,
            "symboltoken": self.ng_dynamic_token,
            "interval": "ONE_DAY",
            "fromdate": from_date,
            "todate": to_date,
        }

        try:
            hist_data = smart_api.getCandleData(historic_param)
            if callable(should_abort) and should_abort():
                return
            if hist_data and hist_data.get("status") and hist_data.get("data"):
                last_candle = hist_data["data"][-1]
                y_high, y_low, y_close = float(last_candle[2]), float(last_candle[3]), float(last_candle[4])

                pp = (y_high + y_low + y_close) / 3.0
                range_val = y_high - y_low
                levels = {
                    "R4": round(pp + (range_val * 3), 1),
                    "R3": round(y_high + 2 * (pp - y_low), 1),
                    "R2": round(pp + range_val, 1),
                    "R1": round((2 * pp) - y_low, 1),
                    "PIV": round(pp, 1),
                    "S1": round((2 * pp) - y_high, 1),
                    "S2": round(pp - range_val, 1),
                    "S3": round(y_low - 2 * (y_high - pp), 1),
                    "S4": round(pp - (range_val * 3), 1),
                    "PDH": y_high,
                    "PDC": y_close,
                    "PDL": y_low,
                }
                with self.lock:
                    self.all_levels = levels
                self.write_log(f"Matrix Ready ({self.ng_symbol}): H:{y_high} L:{y_low} C:{y_close}")
            else:
                raise ValueError("No Historic Data")
        except Exception:
            if callable(should_abort) and should_abort():
                return
            self.write_log("Matrix API Error, using defaults.")
            with self.lock:
                self.all_levels = {"PIV": 250.0, "R1": 255.0, "S1": 245.0}

        if callable(should_abort) and should_abort():
            return

        with self.lock:
            self.system_live = True
            self.is_connecting = False
            self.raw_sig = "TRACKING TREND"
            self.raw_col = "#CBD5E1"
        self.write_log(f"V19 NG Engine Live ({self.ng_symbol} | Token {self.ng_dynamic_token}).")

    def mark_stopped(self):
        with self.lock:
            was_active = self.system_live or self.is_connecting
            self.system_live = False
            self.is_connecting = False
            self.raw_sig = "SYSTEM STOPPED"
            self.raw_col = "#CBD5E1"
        if was_active:
            self.write_log("V19 NG Engine Stopped.")

    def on_ws_tick(self, msg: dict):
        if not self.system_live or not isinstance(msg, dict) or "last_traded_price" not in msg:
            return
        msg_tok = str(msg.get("token", "")).replace('"', "").strip()
        if msg_tok and self.ng_dynamic_token and msg_tok != self.ng_dynamic_token:
            return
        ltp_raw = msg.get("last_traded_price", 0)
        if not ltp_raw or ltp_raw <= 0:
            return
        ltp = float(ltp_raw) / 100.0
        tbq = float(msg.get("total_buy_quantity", 0) or 0)
        tsq = float(msg.get("total_sell_quantity", 0) or 0)
        avg_price = float(msg.get("average_traded_price", 0) or 0) / 100.0
        self.update_v19_logic(ltp, avg_price, tbq, tsq)

    def build_candle(self, ltp: float):
        curr_time = time.time()
        if self.candle_start_time == 0.0:
            self.candle_start_time = curr_time
            self.curr_candle = {"O": ltp, "H": ltp, "L": ltp, "C": ltp}

        if curr_time - self.candle_start_time >= 180:
            self.candles.append(self.curr_candle)
            if len(self.candles) > 10:
                self.candles.pop(0)
            self.curr_candle = {"O": ltp, "H": ltp, "L": ltp, "C": ltp}
            self.candle_start_time = curr_time
        else:
            self.curr_candle["H"] = max(self.curr_candle["H"], ltp)
            self.curr_candle["L"] = min(self.curr_candle["L"], ltp)
            self.curr_candle["C"] = ltp

    def update_v19_logic(self, ltp: float, exchange_vwap: float, tbq: float, tsq: float):
        with self.lock:
            self.current_ltp = ltp

            if exchange_vwap > 0:
                self.vwap = exchange_vwap
            else:
                if self.vwap == 0.0:
                    self.vwap = ltp
                else:
                    self.vwap = round((self.vwap * 0.995) + (ltp * 0.005), 2)

            total_pending = tbq + tsq
            if total_pending > 0:
                buy_pressure = tbq / total_pending
                raw_pcr = 0.2 + (buy_pressure * 1.6)
            else:
                raw_pcr = 1.0

            self.pcr_val = round((self.pcr_val * 0.30) + (raw_pcr * 0.70), 2)
            self.pcr_val = max(0.2, min(1.8, self.pcr_val))
            self.pcr_bar_val = max(0.0, min(1.0, (self.pcr_val - 0.2) / 1.6))

            self.build_candle(ltp)

            avg_body = (
                float(np.mean([abs(c["C"] - c["O"]) for c in self.candles]))
                if len(self.candles) > 0
                else 0.5
            )
            curr_body = abs(self.curr_candle["C"] - self.curr_candle["O"])
            prev_body = (
                abs(self.candles[-1]["C"] - self.candles[-1]["O"])
                if len(self.candles) > 0
                else avg_body
            )

            if len(self.all_levels) > 0:
                closest_lvl = min(self.all_levels, key=lambda k: abs(self.all_levels[k] - ltp))
                lvl_val = self.all_levels[closest_lvl]
            else:
                closest_lvl = "NONE"
                lvl_val = 0.0

            vwap_stretch = abs(ltp - self.vwap) > (self.atr_buffer * 3.0)
            near_level = abs(ltp - lvl_val) <= self.zone_buffer
            mom_loss = (prev_body < (avg_body * 0.4)) and near_level
            pcr_div = (self.pcr_val >= 1.2 and ltp < self.vwap) or (
                self.pcr_val <= 0.8 and ltp > self.vwap
            )

            if vwap_stretch or mom_loss or pcr_div:
                self.early_warning_active = True
                self.warning_dir = "[UP-REVERSAL]" if ltp < self.vwap else "[DOWN-REVERSAL]"
            else:
                self.early_warning_active = False
                self.warning_dir = "NONE"

            cond_vwap_buy = ltp > self.vwap
            cond_vwap_sell = ltp < self.vwap

            if abs(ltp - lvl_val) <= self.zone_buffer:
                if self.active_zone != closest_lvl:
                    self.active_zone = closest_lvl
                    self.zone_high, self.zone_low = ltp, ltp
                else:
                    self.zone_high = max(self.zone_high, ltp)
                    self.zone_low = min(self.zone_low, ltp)

            if self.active_zone:
                if (ltp > self.vwap and self.zone_high < self.vwap) or (
                    ltp < self.vwap and self.zone_low > self.vwap
                ):
                    self.active_zone = None

            cond_zone = self.active_zone is not None
            cond_mom = (prev_body >= (avg_body * 0.6)) or (curr_body >= (avg_body * 0.6))

            cond_atr = False
            cond_pre_atr = False
            signal_dir = "NONE"

            if self.active_zone:
                if ltp >= self.zone_low + (self.atr_buffer * 0.5):
                    cond_pre_atr = True
                    signal_dir = "BUY"
                elif ltp <= self.zone_high - (self.atr_buffer * 0.5):
                    cond_pre_atr = True
                    signal_dir = "SELL"

                if ltp >= self.zone_low + (self.atr_buffer * 1.5):
                    cond_atr = True
                    signal_dir = "BUY"
                elif ltp <= self.zone_high - (self.atr_buffer * 1.5):
                    cond_atr = True
                    signal_dir = "SELL"

            raw_sig, raw_col = "TRACKING TREND", "#CBD5E1"
            if cond_zone and cond_atr and cond_mom:
                if signal_dir == "BUY" and cond_vwap_buy:
                    raw_sig, raw_col = f"BUY CONFIRMED ({self.active_zone})", "#22C55E"
                elif signal_dir == "SELL" and cond_vwap_sell:
                    raw_sig, raw_col = f"SELL CONFIRMED ({self.active_zone})", "#EF4444"
            elif cond_zone and cond_pre_atr and self.early_warning_active:
                if signal_dir == "BUY":
                    raw_sig, raw_col = f"PRE-BUY EDGE ({self.active_zone})", "#38BDF8"
                elif signal_dir == "SELL":
                    raw_sig, raw_col = f"PRE-SELL EDGE ({self.active_zone})", "#F59E0B"

            self.cond_vwap_ok = cond_vwap_buy or cond_vwap_sell
            self.cond_mom = cond_mom
            self.cond_zone = cond_zone
            self.cond_pre_atr = cond_pre_atr
            self.cond_atr = cond_atr
            self.raw_sig = raw_sig
            self.raw_col = raw_col

            if raw_sig != "TRACKING TREND" and raw_sig != self.last_logged_sig:
                self.last_logged_sig = raw_sig
                self.signal_seq += 1
                self.last_spoken_text = raw_sig.split("(")[0].strip()
                self.write_log(raw_sig)

    def get_snapshot(self) -> dict:
        with self.lock:
            return {
                "system_live": self.system_live,
                "is_connecting": self.is_connecting,
                "ng_token": self.ng_dynamic_token,
                "ng_symbol": self.ng_symbol,
                "ltp": self.current_ltp,
                "vwap": self.vwap,
                "pcr_val": self.pcr_val,
                "pcr_bar_val": self.pcr_bar_val,
                "early_warning_active": self.early_warning_active,
                "warning_dir": self.warning_dir,
                "cond_vwap_ok": self.cond_vwap_ok,
                "cond_mom": self.cond_mom,
                "cond_zone": self.cond_zone,
                "active_zone": self.active_zone,
                "cond_pre_atr": self.cond_pre_atr,
                "cond_atr": self.cond_atr,
                "raw_sig": self.raw_sig,
                "raw_col": self.raw_col,
                "all_levels": dict(self.all_levels),
                "zone_buffer": self.zone_buffer,
                "logs": list(self.logs),
                "news_title": self.news_title,
                "news_impact": self.news_impact,
                "news_color": self.news_color,
                "news_time": self.news_time,
                "signal_seq": self.signal_seq,
                "last_spoken_text": self.last_spoken_text,
            }


# =========================================================
# 4. ENGINE 2: SUPERNOVA V3 ENGINE (EXACT LOGIC + PIVOT FIX)
# =========================================================
class SuperNovaV3Engine:
    def __init__(self, ledger: TradeLedgerStore = None):
        self.ui_lock = threading.RLock()
        self.tick_lock = threading.Lock()
        self.journal_lock = threading.RLock()
        self.tick_event = threading.Event()

        self.smart_api = None
        self.jwt_token = None
        self.api_key = get_secret("API_KEY")
        self.DYNAMIC_TOKEN = None
        self.running = True
        self.ledger = ledger if ledger is not None else TradeLedgerStore()
        self.eia_api_key = get_eia_secret()
        self.noaa_api_key = get_noaa_secret()
        self.noaa_obs_cache = ("", "#CBD5E1")
        self.noaa_obs_ts = 0.0
        self.on_reconnect_request = None

        # Exact original buffers
        self.atr_buffer = 0.8
        self.zone_buffer = 1.5

        self.contracts_list = []
        self.symbol_by_token = {}
        self.trade_symbol = None
        self.selected_label = ""
        self.news_buckets = {}
        self.macro_score = 0.0
        self.usdinr = None
        self.usdinr_ts = 0.0
        self.journal_seq = 0
        self.pending_signals = []

        self.system_live = False
        self.is_connecting = False

        self.ui_sys_msg = "READY"
        self.ui_sys_col = "#CBD5E1"
        self.ui_global_txt = "GL: INIT..."
        self.ui_global_col = "#CBD5E1"
        self.ui_news_txt = "Fetch News..."
        self.ui_news_col = "#FFFFFF"
        self.ui_macro_html = "<div style='text-align:center;color:#CBD5E1;padding:14px;'>Fetching Macro Feeds & Official EIA Data...</div>"

        self._reset_market_state()

        threading.Thread(target=self.data_logger_worker, daemon=True).start()
        threading.Thread(target=self.fetch_contracts_bg, daemon=True).start()
        threading.Thread(target=self.macro_and_news_scheduler, daemon=True).start()
        threading.Thread(target=self.fetch_sector_trend_thread, daemon=True).start()
        threading.Thread(target=self.tick_processor_worker, daemon=True).start()
        threading.Thread(target=self.watchdog_worker, daemon=True).start()
        threading.Thread(target=self.signal_journal_worker, daemon=True).start()

    def _reset_market_state(self):
        with self.tick_lock:
            self.live_market_state = {}
            self.accumulated_vol = 0

        with self.ui_lock:
            self.last_tick_ts = 0.0
            self.data_stale = False
            self.last_reconnect_ts = 0.0
            self.last_client_ltp = 0.0
            self.cvd_tick_sign = 0
            self.oi_baseline_ts = 0.0
            self.va_high = 0.0
            self.va_low = 0.0
            self.va_last_calc = 0.0
            self.basis_pct = None
            self.pivots_ready = False
            self.pivot_error = ""
            self.pivot_retry_running = False
            self.atr = 0.0
            self.confidence = 50
            self.signal_reason = ""
            self.last_signal_ts = 0.0
            self.vwap_zscore = 0.0
            self.vwap_stdev = 0.0
            self.squeeze_active = False
            self.all_levels = {"R3": 0.0, "R2": 0.0, "R1": 0.0, "PIV": 0.0, "S1": 0.0, "S2": 0.0, "S3": 0.0}
            self.current_ltp = 0.0
            self.vwap = 0.0
            self.tick_history = []
            self.real_data_received = False
            self.virtual_pos = 0
            self.entry_price = 0.0
            self.entry_time_str = ""
            self.entry_signal_lbl = ""
            self.live_pnl = 0.0
            self.sl_price = 0.0
            self.peak_price = 0.0
            self.tsl_active = False
            self.pcr_val = 1.0
            self.cvd_history = []
            self.futures_trend = "WAITING"
            self.oi_interpretation = "NEUTRAL"
            self.last_oi = 0
            self.session_start_oi = 0
            self.oi_change_pct = 0.0
            self.delta_flip_status = "TRACKING"
            self.delta_flip_time = 0.0
            self.live_ticks = 0
            self.signal_start_time = time.time()
            self.last_active_signal = "HOLD"
            self.trap_detected = False
            self.best_bids = []
            self.best_asks = []
            self.volume_profile = {}
            self.max_poc_vol = 0
            self.poc_price = 0.0
            self.ob_buy_qty = 0
            self.ob_sell_qty = 0
            self.candles = []
            self.curr_candle = {"O": 0, "H": 0, "L": 0, "C": 0}
            self.candle_start_time = 0
            self.active_zone = None
            self.zone_high, self.zone_low = 0.0, 999999.0
            self.last_logged_sig = ""
            self.ui_data = None

    def set_eia_key(self, key: str):
        if key and key != self.eia_api_key:
            self.eia_api_key = key

    def set_noaa_key(self, key: str):
        if key and key != self.noaa_api_key:
            self.noaa_api_key = key
            self.noaa_obs_ts = 0.0

    def _emit_sys(self, text: str, color: str):
        with self.ui_lock:
            self.ui_sys_msg = text
            self.ui_sys_col = color

    def init_with_session(
        self, smart_api, api_key: str, jwt_token: str, token: str, symbol: str, label: str,
        backfill_candles: list = None, should_abort=None,
    ):
        if callable(should_abort) and should_abort():
            return

        self._reset_market_state()

        with self.ui_lock:
            self.smart_api = smart_api
            self.api_key = api_key
            self.jwt_token = jwt_token
            self.DYNAMIC_TOKEN = str(token).strip()
            self.selected_label = label
            self.trade_symbol = (symbol or self.symbol_by_token.get(self.DYNAMIC_TOKEN) or "").strip()
            if backfill_candles:
                self.candles = list(backfill_candles[-10:])

        self.fetch_pivots(should_abort=should_abort)
        if callable(should_abort) and should_abort():
            return

        with self.ui_lock:
            self.system_live = True
            self.is_connecting = False
        self._emit_sys("TRACK TREND", "#CBD5E1")

    def mark_stopped(self):
        with self.ui_lock:
            self.system_live = False
            self.is_connecting = False
        self._emit_sys("STOPPED", "#CBD5E1")

    def on_ws_tick(self, msg: dict):
        if not self.system_live:
            return
        try:
            if isinstance(msg, dict) and "last_traded_price" in msg:
                msg_tok = str(msg.get("token", "")).replace('"', "").strip()
                if msg_tok and self.DYNAMIC_TOKEN and msg_tok != self.DYNAMIC_TOKEN:
                    return
                ltp_raw = msg.get("last_traded_price", 0)
                if not ltp_raw or ltp_raw <= 0:
                    return
                with self.tick_lock:
                    self.live_market_state.update(msg)
                    self.accumulated_vol += msg.get("last_traded_quantity", 1) or 1
                self.last_tick_ts = time.time()
                self.tick_event.set()
        except Exception:
            log_sn_error("WebSocket On_Data")

    def fetch_pivots(self, should_abort=None):
        """Fixed duplicate Bearer token bug: uses official SmartConnect SDK first, then clean-Bearer REST fallback."""
        if callable(should_abort) and should_abort():
            return
        try:
            symbol = self.trade_symbol or self.symbol_by_token.get(self.DYNAMIC_TOKEN, "")
            if not symbol:
                raise ValueError("contract symbol not available yet")

            def _apply_pivots(Y_HIGH, Y_LOW, Y_CLOSE):
                pp = (Y_HIGH + Y_LOW + Y_CLOSE) / 3.0
                range_val = Y_HIGH - Y_LOW if (Y_HIGH - Y_LOW) > 0 else Y_CLOSE * 0.01
                self.all_levels = {
                    "R3": round(Y_HIGH + 2 * (pp - Y_LOW), 1),
                    "R2": round(pp + range_val, 1),
                    "R1": round((2 * pp) - Y_LOW, 1),
                    "PIV": round(pp, 1),
                    "S1": round((2 * pp) - Y_HIGH, 1),
                    "S2": round(pp - range_val, 1),
                    "S3": round(Y_LOW - 2 * (Y_HIGH - pp), 1),
                }
                self.pivots_ready = True
                self.pivot_error = ""

            got = False
            to_dt = now_ist()
            from_dt = to_dt - datetime.timedelta(days=10)
            today_str = to_dt.strftime("%Y-%m-%d")

            h_payload = {
                "exchange": "MCX",
                "symboltoken": self.DYNAMIC_TOKEN,
                "interval": "ONE_DAY",
                "fromdate": from_dt.strftime("%Y-%m-%d 00:00"),
                "todate": to_dt.strftime("%Y-%m-%d %H:%M"),
            }

            # 1) Primary: Official SmartConnect SDK (no duplicate Bearer header possible)
            if self.smart_api is not None:
                try:
                    hist_data = self.smart_api.getCandleData(h_payload)
                    if callable(should_abort) and should_abort():
                        return
                    if hist_data and hist_data.get("status") and hist_data.get("data"):
                        rows = hist_data["data"]
                        done = [r for r in rows if isinstance(r, list) and len(r) >= 5 and str(r[0])[:10] != today_str]
                        pick = done[-1] if done else rows[-1]
                        Y_HIGH, Y_LOW, Y_CLOSE = float(pick[2]), float(pick[3]), float(pick[4])
                        if Y_HIGH > 0 and Y_LOW > 0:
                            _apply_pivots(Y_HIGH, Y_LOW, Y_CLOSE)
                            got = True
                except Exception as e:
                    self.pivot_error = f"SDK candle failed: {type(e).__name__}"
                    log_sn_error("Pivot SDK Candle Fetch")

            if callable(should_abort) and should_abort():
                return

            # 2) Fallback: REST getLtpData with clean Bearer prefix
            if not got and self.jwt_token:
                clean_jwt = str(self.jwt_token).replace("Bearer ", "").replace("bearer ", "").strip()
                headers = {
                    "Authorization": f"Bearer {clean_jwt}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "X-PrivateKey": self.api_key,
                    "X-ClientLocalIP": "127.0.0.1",
                    "X-ClientPublicIP": "127.0.0.1",
                    "X-MACAddress": "00:00:00:00:00:00",
                    "X-UserType": "USER",
                    "X-SourceID": "WEB",
                }
                payload = {"exchange": "MCX", "tradingsymbol": symbol, "symboltoken": self.DYNAMIC_TOKEN}
                res = requests.post(
                    "https://apiconnect.angelone.in/rest/secure/angelbroking/order/v1/getLtpData",
                    headers=headers, json=payload, timeout=6,
                )
                if callable(should_abort) and should_abort():
                    return
                if res.status_code == 200:
                    r_data = res.json()
                    if r_data.get("status") and r_data.get("data"):
                        Y_HIGH = float(r_data["data"].get("high", 0) or 0)
                        Y_LOW = float(r_data["data"].get("low", 0) or 0)
                        Y_CLOSE = float(r_data["data"].get("close", 0) or 0)
                        if Y_HIGH > 0 and Y_LOW > 0:
                            _apply_pivots(Y_HIGH, Y_LOW, Y_CLOSE)
                            self.pivot_error = "intraday fallback used"

            if not self.pivots_ready:
                self.pivot_error = self.pivot_error or "no OHLC received"
                self._emit_sys("PIVOTS: NO DATA", "#EF4444")
                if not self.pivot_retry_running:
                    threading.Thread(target=self.pivot_retry_worker, daemon=True).start()
        except Exception as e:
            log_sn_error("Pivot Fetch")
            self.pivot_error = f"pivot fetch failed: {type(e).__name__}"
            self._emit_sys("PIVOTS: NO DATA", "#EF4444")

    def pivot_retry_worker(self):
        if self.pivot_retry_running:
            return
        self.pivot_retry_running = True
        try:
            for _ in range(10):
                if not self.running or not self.system_live or self.pivots_ready:
                    return
                time.sleep(60)
                if self.pivots_ready or not self.system_live:
                    return
                self.fetch_pivots(should_abort=lambda: not self.system_live)
                if self.pivots_ready and self.system_live:
                    self._emit_sys("TRACK TREND", "#CBD5E1")
                    return
        finally:
            self.pivot_retry_running = False

    def refresh_value_area(self):
        try:
            if not self.volume_profile:
                return
            total = sum(self.volume_profile.values())
            if total <= 0:
                return
            target = total * 0.70
            running, picked = 0.0, []
            for price, vol in sorted(self.volume_profile.items(), key=lambda kv: kv[1], reverse=True):
                picked.append(price)
                running += vol
                if running >= target:
                    break
            self.va_high, self.va_low = max(picked), min(picked)
        except Exception:
            log_sn_error("Refresh Value Area")

    def journal_path(self):
        return f"NG_Signal_Journal_{now_ist().strftime('%Y%m%d')}.csv"

    def futures_log_path(self):
        return f"SuperNova_Futures_Log_{now_ist().strftime('%Y%m%d')}.csv"

    def journal_write(self, row):
        try:
            with self.journal_lock:
                new_file = not os.path.exists(self.journal_path())
                with open(self.journal_path(), "a", newline="") as f:
                    w = csv.writer(f)
                    if new_file:
                        w.writerow([
                            "Record", "ID", "Time", "Horizon_min", "Signal", "LTP", "VWAP", "Z",
                            "Flow", "OI_Interp", "Macro", "Trap", "POC", "VAH", "VAL", "Basis_pct",
                            "Result_Price", "Delta_pts", "Direction_OK",
                        ])
                    w.writerow(row)
        except Exception:
            log_sn_error("Signal Journal Write")

    def log_signal(self, sig, ltp):
        try:
            if "BUY" not in sig and "SELL" not in sig:
                return
            self.journal_seq += 1
            sid = self.journal_seq
            self.journal_write([
                "SIGNAL", sid, now_ist().strftime("%Y-%m-%d %H:%M:%S"), "",
                sig, f"{ltp:.2f}", f"{self.vwap:.2f}", f"{self.vwap_zscore:+.2f}",
                f"{self.pcr_val:.2f}", self.oi_interpretation, f"{self.macro_score:+.1f}",
                int(self.trap_detected), f"{self.poc_price:.2f}", f"{self.va_high:.2f}",
                f"{self.va_low:.2f}", "" if self.basis_pct is None else f"{self.basis_pct:+.2f}",
                "", "", "",
            ])
            with self.journal_lock:
                self.pending_signals.append({"id": sid, "ts": time.time(), "sig": sig, "ltp": ltp, "done": set()})
        except Exception:
            log_sn_error("Log Signal")

    def signal_journal_worker(self):
        horizons = [5, 10, 15]
        while self.running:
            try:
                time.sleep(20)
                now = time.time()
                with self.journal_lock:
                    pending = list(self.pending_signals)
                for sig in pending:
                    with self.journal_lock:
                        if sig not in self.pending_signals:
                            continue
                        elapsed_min = (now - sig["ts"]) / 60.0
                        for h in horizons:
                            if h in sig["done"] or elapsed_min < h:
                                continue
                            price = self.current_ltp
                            delta = price - sig["ltp"]
                            ok = (delta > 0) if ("BUY" in sig["sig"]) else (delta < 0)
                            self.journal_write([
                                "RESULT", sig["id"], now_ist().strftime("%Y-%m-%d %H:%M:%S"),
                                h, sig["sig"], f"{sig['ltp']:.2f}", "", "", "", "", "", "", "", "", "", "",
                                f"{price:.2f}", f"{delta:+.2f}", int(ok),
                            ])
                            sig["done"].add(h)
                        if len(sig["done"]) == len(horizons) and sig in self.pending_signals:
                            self.pending_signals.remove(sig)
            except Exception:
                log_sn_error("Signal Journal Worker")

    def watchdog_worker(self):
        while self.running:
            try:
                time.sleep(2)
                if not self.system_live:
                    continue
                now = time.time()
                if self.last_tick_ts and (now - self.last_tick_ts) > 10:
                    if not self.data_stale:
                        self.data_stale = True
                        self._emit_sys("DATA STALE ⚠️", "#EF4444")
                    if now - self.last_reconnect_ts > 30:
                        self.last_reconnect_ts = now
                        if callable(self.on_reconnect_request):
                            self.on_reconnect_request()
                elif self.data_stale and self.last_tick_ts and (now - self.last_tick_ts) <= 10:
                    self.data_stale = False
                    self._emit_sys("TRACK TREND", "#CBD5E1")
            except Exception:
                log_sn_error("Watchdog Worker")

    def data_logger_worker(self):
        filename = ""

        def open_for_today():
            nonlocal filename
            new_name = self.futures_log_path()
            if new_name != filename:
                filename = new_name
                if not os.path.exists(filename):
                    with open(filename, "w", newline="") as f:
                        csv.writer(f).writerow([
                            "Time", "LTP", "VWAP", "Z-Score", "PCR_Flow",
                            "Futures_OI", "Action", "POC_Price", "Top_Buy", "Top_Sell",
                        ])
            return filename

        try:
            open_for_today()
        except Exception:
            log_sn_error("Data Logger Init")

        while self.running:
            try:
                time.sleep(60)
                if self.system_live and self.real_data_received and self.current_ltp > 0:
                    with open(open_for_today(), "a", newline="") as f:
                        csv.writer(f).writerow([
                            now_ist().strftime("%H:%M:%S"),
                            self.current_ltp, self.vwap, round(self.vwap_zscore, 2), self.pcr_val,
                            self.oi_interpretation, self.last_active_signal, self.poc_price,
                            self.ob_buy_qty, self.ob_sell_qty,
                        ])
            except Exception:
                log_sn_error("Data Logger Writing")

    def scan_order_blocks(self, best_buy, best_sell):
        try:
            max_b_q, max_s_q = 0, 0
            for b in best_buy:
                if b.get("quantity", 0) > max_b_q:
                    max_b_q = b.get("quantity", 0)
            for s in best_sell:
                if s.get("quantity", 0) > max_s_q:
                    max_s_q = s.get("quantity", 0)
            self.ob_buy_qty = max_b_q
            self.ob_sell_qty = max_s_q
        except Exception:
            log_sn_error("Scan Order Blocks")

    def update_poc(self, ltp, traded_qty):
        try:
            rounded_ltp = round(ltp / 0.5) * 0.5
            self.volume_profile[rounded_ltp] = self.volume_profile.get(rounded_ltp, 0) + traded_qty
            if self.volume_profile[rounded_ltp] > self.max_poc_vol:
                self.max_poc_vol = self.volume_profile[rounded_ltp]
                self.poc_price = rounded_ltp
        except Exception:
            log_sn_error("Update POC")

    @staticmethod
    def _count_terms(words, text):
        return sum(1 for w in words if re.search(r"\b" + re.escape(w) + r"(s|es|d|ed|ing)?\b", text))

    def macro_and_news_scheduler(self):
        while self.running:
            try:
                # Multi-Hub US Population-Weighted NG Weather (Chicago 40%, New York 35%, Houston 25%)
                # Season-Aware HDD/CDD vs 30-Year Monthly Normals + Official NOAA CDO Observed Verification
                noaa_obs_txt, noaa_obs_col = "Key not set (Secrets: NOAA_API_KEY)", "#94A3B8"
                try:
                    hub_weights = [0.40, 0.35, 0.25]  # Chicago (Midwest), New York (Northeast), Houston (South)
                    hub_normals = [
                        [25.2, 29.0, 39.0, 49.7, 60.6, 70.6, 75.4, 73.8, 66.3, 54.0, 41.3, 29.9],  # Chicago
                        [33.7, 35.9, 42.8, 53.7, 63.2, 72.0, 77.5, 76.1, 69.2, 57.9, 48.0, 39.1],  # New York
                        [53.8, 57.7, 63.9, 70.0, 77.4, 82.7, 84.5, 84.8, 80.1, 71.7, 62.1, 55.2],  # Houston
                    ]
                    m_idx = now_ist().month - 1
                    weighted_normal = sum(w * n[m_idx] for w, n in zip(hub_weights, hub_normals))
                    is_winter = now_ist().month in (11, 12, 1, 2, 3)
                    is_summer = now_ist().month in (5, 6, 7, 8, 9)

                    def eval_ng_weather(avg_t):
                        anom = avg_t - weighted_normal
                        hdd = max(0.0, 65.0 - avg_t)
                        cdd = max(0.0, avg_t - 65.0)
                        if is_winter:
                            tag = f"{avg_t:.1f}°F | {anom:+.1f}°F vs Norm | HDD {hdd:.1f}"
                            if anom <= -2.5:
                                return f"BULLISH 🚀 [{tag}]", "#22C55E"
                            elif anom >= 2.5:
                                return f"BEARISH 📉 [{tag}]", "#EF4444"
                            return f"NEUTRAL [{tag}]", "#FFFFFF"
                        elif is_summer:
                            tag = f"{avg_t:.1f}°F | {anom:+.1f}°F vs Norm | CDD {cdd:.1f}"
                            if anom >= 2.5:
                                return f"BULLISH 🚀 [{tag}]", "#22C55E"
                            elif anom <= -2.5:
                                return f"BEARISH 📉 [{tag}]", "#EF4444"
                            return f"NEUTRAL [{tag}]", "#FFFFFF"
                        else:
                            tag = f"{avg_t:.1f}°F | {anom:+.1f}°F vs Norm"
                            if abs(anom) >= 4.0:
                                return f"BULLISH 🚀 [{tag}]", "#22C55E"
                            return f"NEUTRAL [{tag}]", "#FFFFFF"

                    # 1) 1-7D & 8-14D Multi-Hub Forecast (Single batch call for Chicago, NY, Houston)
                    om_url = (
                        "https://api.open-meteo.com/v1/forecast"
                        "?latitude=41.88,40.71,29.76&longitude=-87.63,-74.01,-95.36"
                        "&daily=temperature_2m_mean&temperature_unit=fahrenheit"
                        "&forecast_days=15&timezone=America%2FChicago"
                    )
                    res = requests.get(om_url, timeout=8)
                    if res.status_code == 200:
                        payload = res.json()
                        hub_list = payload if isinstance(payload, list) else [payload]
                        if len(hub_list) >= 3:
                            daily_weighted = []
                            min_days = min(len((h.get("daily") or {}).get("temperature_2m_mean") or []) for h in hub_list[:3])
                            for idx in range(min_days):
                                vals = [float(hub_list[k]["daily"]["temperature_2m_mean"][idx]) for k in range(3)]
                                daily_weighted.append(sum(w * v for w, v in zip(hub_weights, vals)))
                            if len(daily_weighted) >= 14:
                                t1_7 = sum(daily_weighted[0:7]) / 7.0
                                t8_14 = sum(daily_weighted[7:14]) / 7.0
                                w1_impact, w1_col = eval_ng_weather(t1_7)
                                w4_impact, w4_col = eval_ng_weather(t8_14)
                            elif len(daily_weighted) >= 7:
                                t1_7 = sum(daily_weighted[0:7]) / 7.0
                                w1_impact, w1_col = eval_ng_weather(t1_7)
                                w4_impact, w4_col = "NEUTRAL [8-14D: Pending]", "#FFFFFF"
                            else:
                                w1_impact, w1_col = "NEUTRAL [Forecast Short]", "#FFFFFF"
                                w4_impact, w4_col = "NEUTRAL [Forecast Short]", "#FFFFFF"
                        else:
                            w1_impact, w1_col = "NEUTRAL [Hub Data Incomplete]", "#FFFFFF"
                            w4_impact, w4_col = "NEUTRAL [Hub Data Incomplete]", "#FFFFFF"
                    else:
                        w1_impact, w1_col = f"NEUTRAL [Forecast HTTP {res.status_code}]", "#FFFFFF"
                        w4_impact, w4_col = f"NEUTRAL [Forecast HTTP {res.status_code}]", "#FFFFFF"

                    # 2) Official NOAA Observed Check (NCEI CDO v2 Direct + Official NOAA NWS Airport Fallback)
                    if time.time() - self.noaa_obs_ts < 1800 and self.noaa_obs_cache[0]:
                        noaa_obs_txt, noaa_obs_col = self.noaa_obs_cache
                    else:
                        cdo_ok = False
                        cdo_err_note = ""
                        if self.noaa_api_key:
                            try:
                                us_now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-6))).date()
                                start_d = us_now - datetime.timedelta(days=5)
                                noaa_url = "https://www.ncei.noaa.gov/cdo-web/api/v2/data"
                                noaa_params = [
                                    ("datasetid", "GHCND"),
                                    ("stationid", "GHCND:USW00094846"),  # Chicago O'Hare
                                    ("stationid", "GHCND:USW00094728"),  # NY Central Park
                                    ("stationid", "GHCND:USW00012960"),  # Houston IAH
                                    ("datatypeid", "TAVG"),
                                    ("datatypeid", "TMAX"),
                                    ("datatypeid", "TMIN"),
                                    ("units", "standard"),
                                    ("startdate", start_d.strftime("%Y-%m-%d")),
                                    ("enddate", us_now.strftime("%Y-%m-%d")),
                                    ("limit", "100"),
                                ]
                                clean_noaa_tok = self.noaa_api_key.strip().strip('"').strip("'")
                                n_res = requests.get(
                                    noaa_url,
                                    headers={"token": clean_noaa_tok, "User-Agent": "NGDualCockpit/1.0"},
                                    params=noaa_params,
                                    timeout=8,
                                )
                                if n_res.status_code == 200:
                                    n_rows = n_res.json().get("results") or []
                                    by_st = {}
                                    for r in n_rows:
                                        st_id = r.get("station", "")
                                        dt_t = r.get("datatype", "")
                                        val = r.get("value")
                                        if st_id and val is not None:
                                            by_st.setdefault(st_id, {}).setdefault(dt_t, []).append(float(val))
                                    st_order = [
                                        ("GHCND:USW00094846", 0.40),
                                        ("GHCND:USW00094728", 0.35),
                                        ("GHCND:USW00012960", 0.25),
                                    ]
                                    w_sum, wt_sum = 0.0, 0.0
                                    for sid, wt in st_order:
                                        dmap = by_st.get(sid, {})
                                        st_t = None
                                        if dmap.get("TAVG"):
                                            st_t = dmap["TAVG"][-1]
                                        elif dmap.get("TMAX") and dmap.get("TMIN"):
                                            st_t = (dmap["TMAX"][-1] + dmap["TMIN"][-1]) / 2.0
                                        if st_t is not None:
                                            w_sum += st_t * wt
                                            wt_sum += wt
                                    if wt_sum > 0:
                                        obs_t = w_sum / wt_sum
                                        obs_anom = obs_t - weighted_normal
                                        obs_col = (
                                            "#22C55E" if ((is_winter and obs_anom <= -2.5) or (is_summer and obs_anom >= 2.5))
                                            else ("#EF4444" if ((is_winter and obs_anom >= 2.5) or (is_summer and obs_anom <= -2.5)) else "#38BDF8")
                                        )
                                        noaa_obs_txt = f"CDO LIVE · {obs_t:.1f}°F ({obs_anom:+.1f}°F vs Norm)"
                                        noaa_obs_col = obs_col
                                        cdo_ok = True
                                else:
                                    cdo_err_note = f"CDO HTTP {n_res.status_code}"
                            except Exception:
                                cdo_err_note = "CDO Timeout"

                        # Official NOAA NWS Live Airport Stations Fallback (KORD Chicago, KNYC NY, KIAH Houston)
                        if not cdo_ok:
                            try:
                                nws_stations = [("KORD", 0.40), ("KNYC", 0.35), ("KIAH", 0.25)]
                                nws_sum, nws_wt = 0.0, 0.0
                                nws_headers = {
                                    "User-Agent": "(NGDualCockpit, support@webdivaro.app)",
                                    "Accept": "application/geo+json",
                                }
                                for st_code, wt in nws_stations:
                                    try:
                                        r_nws = requests.get(
                                            f"https://api.weather.gov/stations/{st_code}/observations/latest",
                                            headers=nws_headers,
                                            timeout=6,
                                        )
                                        if r_nws.status_code == 200:
                                            t_c = ((r_nws.json().get("properties") or {}).get("temperature") or {}).get("value")
                                            if t_c is not None:
                                                t_f = (float(t_c) * 9.0 / 5.0) + 32.0
                                                nws_sum += t_f * wt
                                                nws_wt += wt
                                    except Exception:
                                        pass
                                if nws_wt > 0:
                                    obs_t = nws_sum / nws_wt
                                    obs_anom = obs_t - weighted_normal
                                    obs_col = (
                                        "#22C55E" if ((is_winter and obs_anom <= -2.5) or (is_summer and obs_anom >= 2.5))
                                        else ("#EF4444" if ((is_winter and obs_anom >= 2.5) or (is_summer and obs_anom <= -2.5)) else "#38BDF8")
                                    )
                                    noaa_obs_txt = f"NWS LIVE · {obs_t:.1f}°F ({obs_anom:+.1f}°F vs Norm)"
                                    noaa_obs_col = obs_col
                                    cdo_ok = True
                                elif cdo_err_note:
                                    noaa_obs_txt, noaa_obs_col = f"{cdo_err_note} (NWS Busy)", "#F59E0B"
                            except Exception:
                                if cdo_err_note:
                                    noaa_obs_txt, noaa_obs_col = f"{cdo_err_note}", "#F59E0B"

                        if cdo_ok:
                            self.noaa_obs_cache = (noaa_obs_txt, noaa_obs_col)
                            self.noaa_obs_ts = time.time()
                except Exception:
                    w1_impact, w1_col = "NEUTRAL [Weather Error]", "#FFFFFF"
                    w4_impact, w4_col = "NEUTRAL [Weather Error]", "#FFFFFF"

                eia_html = ""
                try:
                    if self.eia_api_key:
                        url = "https://api.eia.gov/v2/natural-gas/stor/wkly/data/"
                        params = {
                            "api_key": self.eia_api_key,
                            "frequency": "weekly",
                            "data[0]": "value",
                            "facets[series][]": "NW2_EPG0_SWO_R48_BCF",
                            "sort[0][column]": "period",
                            "sort[0][direction]": "desc",
                            "length": "2",
                        }
                        response = requests.get(url, params=params, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
                        if response.status_code == 200:
                            eia_data = response.json()
                            if "response" in eia_data and "data" in eia_data["response"]:
                                records = eia_data["response"]["data"]
                                if len(records) >= 2:
                                    latest_val = float(records[0]["value"])
                                    prev_val = float(records[1]["value"])
                                    diff_actual = latest_val - prev_val
                                    date_str = records[0]["period"]
                                    eia_html = (
                                        f"<table width='100%' style='font-size:10.5px;border:none;line-height:1.45;'>"
                                        f"<tr><td style='color:#CBD5E1;'>LATEST ({date_str})</td><td style='color:#22C55E;'>: <b>{diff_actual:+.1f} Bcf</b></td></tr>"
                                        f"<tr><td style='color:#CBD5E1;'>TOTAL STOR</td><td style='color:#F59E0B;'>: <b>{latest_val:,.0f} Bcf</b></td></tr>"
                                        f"</table>"
                                    )
                        else:
                            eia_html = f"<span style='color:#EF4444;'>EIA API Error: {response.status_code}</span>"
                    if not eia_html:
                        eia_html = "<span style='color:#CBD5E1;'>EIA_API_KEY Secrets me add karein.</span>"
                except Exception:
                    log_sn_error("EIA Fetcher")
                    eia_html = "<span style='color:#EF4444;'>Failed to fetch live EIA API.</span>"

                hardcore_keywords = [
                    "bcf", "storage", "inventory", "draw", "build", "hurricane",
                    "outage", "eia", "strike", "freeze", "freeport", "lng",
                ]
                sources = [
                    "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=2000&id=10000846",
                    "https://oilprice.com/rss/main",
                    "https://finance.yahoo.com/news/rssindex",
                ]
                all_titles = []
                news_list_html = ""

                for url in sources:
                    try:
                        ctx = ssl.create_default_context()
                        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                        with urllib.request.urlopen(req, context=ctx, timeout=5) as response:
                            root = ET.fromstring(response.read())
                        for item in root.findall(".//item")[:15]:
                            title_node = item.find("title")
                            title = title_node.text if title_node is not None else None
                            if title:
                                title_lower = title.lower()
                                if any(hw in title_lower for hw in hardcore_keywords) and (
                                    "gas" in title_lower or "energy" in title_lower or "oil" in title_lower
                                ):
                                    clean_t = title.strip()
                                    if not any(clean_t[:35].lower() in ext.lower() for ext in all_titles):
                                        all_titles.append(clean_t)
                    except Exception:
                        log_sn_error(f"News Feed {url}")

                bull_phrases = [
                    "production cut", "inventory draw", "unlikely to fall", "not drop",
                    "demand surge", "colder weather", "tight supply", "shortage", "record high",
                ]
                bear_phrases = [
                    "production surge", "inventory build", "unlikely to rise", "not jump",
                    "demand drop", "warmer weather", "oversupply", "mild weather", "slumps",
                ]
                bull_words = ["up", "rise", "gain", "higher", "demand", "cold", "bullish", "surge", "jump", "rally"]
                bear_words = ["down", "fall", "drop", "lower", "loss", "inventory", "warm", "bearish", "plunge", "slump"]

                count = 0
                top_tag, top_tag_col, top_title_raw = "[INFO]", "#F59E0B", "NO HIGH-IMPACT MACRO TRIGGERS"
                total_macro_score = 0.0

                for t in all_titles:
                    if count >= 3:
                        break
                    score = 0
                    tl = t.lower()
                    matched = False

                    for bp in bull_phrases:
                        if bp in tl:
                            score += 2.5
                            matched = True
                    for bp in bear_phrases:
                        if bp in tl:
                            score -= 2.5
                            matched = True

                    if not matched:
                        score += self._count_terms(bull_words, tl)
                        score -= self._count_terms(bear_words, tl)

                    total_macro_score += score

                    if score > 0:
                        prefix, tag_txt, t_col = "<span style='color:#22C55E;font-weight:bold;'>[BULL]</span>", "[BULL]", "#22C55E"
                    elif score < 0:
                        prefix, tag_txt, t_col = "<span style='color:#EF4444;font-weight:bold;'>[BEAR]</span>", "[BEAR]", "#EF4444"
                    else:
                        prefix, tag_txt, t_col = "<span style='color:#F59E0B;font-weight:bold;'>[INFO]</span>", "[INFO]", "#F59E0B"

                    safe_t = html_lib.escape(t)
                    disp_t = safe_t[:54] + "..." if len(safe_t) > 54 else safe_t
                    news_list_html += f"» {prefix} <span style='color:#FFFFFF;'>{disp_t}</span><br>"

                    if count == 0:
                        ticker_disp = t[:55] + "..." if len(t) > 55 else t
                        top_tag, top_tag_col, top_title_raw = tag_txt, t_col, ticker_disp
                    count += 1

                self.macro_score = total_macro_score

                bucket_map = {
                    "SUPPLY": ["production", "output", "rig count", "supply", "opec", "export", "freeport", "lng"],
                    "DEMAND": ["demand", "power burn", "industrial", "consumption", "feedgas"],
                    "WEATHER": ["weather", "cold", "warm", "freeze", "heat", "hurricane", "storm", "degree day"],
                    "STORAGE": ["storage", "inventory", "eia", "bcf", "draw", "build"],
                    "GEO": ["sanction", "war", "strike", "pipeline", "attack", "conflict", "tariff"],
                }
                self.news_buckets = {k: 0 for k in bucket_map}
                for _t in all_titles:
                    _tl = _t.lower()
                    for _b, _kws in bucket_map.items():
                        if any(_k in _tl for _k in _kws):
                            self.news_buckets[_b] += 1
                buckets_html = (
                    " ".join(
                        f"<span style='color:#CBD5E1'>{b}:</span><b style='color:#38BDF8'>{v}</b>"
                        for b, v in self.news_buckets.items() if v
                    )
                    or "<span style='color:#94A3B8'>no sector hit</span>"
                )

                if not news_list_html:
                    news_list_html = "» <span style='color:#CBD5E1;'>No high-impact macro triggers found right now.</span>"

                macro_html = (
                    f"<table width='100%' style='border:none;font-size:11px;'>"
                    f"<tr>"
                    f"<td width='50%' valign='top' style='border-right:1px solid rgba(255,255,255,0.14);padding-right:10px;line-height:1.55;'>"
                    f"  <span style='color:#38BDF8;font-weight:700;'>☁️ 1-7D US NG:</span> "
                    f"  <span style='color:{w1_col};font-weight:700;'>{w1_impact}</span><br>"
                    f"  <span style='color:#38BDF8;font-weight:700;'>☁️ 8-14D MOVER:</span> "
                    f"  <span style='color:{w4_col};font-weight:700;'>{w4_impact}</span><br>"
                    f"  <span style='color:#38BDF8;font-weight:700;'>🛰️ NOAA LIVE OBS:</span> "
                    f"  <span style='color:{noaa_obs_col};font-weight:700;'>{noaa_obs_txt}</span><br>"
                    f"  <span style='color:#CBD5E1;font-size:10px;'>SECTOR HITS » </span>{buckets_html}<br><br>"
                    f"  <span style='color:#F59E0B;font-weight:700;'>🛢️ EIA OFFICIAL API DATA</span><br>"
                    f"  {eia_html}"
                    f"</td>"
                    f"<td width='50%' valign='top' style='padding-left:10px;'>"
                    f"  <span style='color:#38BDF8;font-weight:700;'>📰 GLOBAL ENERGY LIVE FEEDS</span><br>"
                    f"  <div style='line-height:1.55;margin-top:4px;'>{news_list_html}</div>"
                    f"</td>"
                    f"</tr></table>"
                )

                with self.ui_lock:
                    self.ui_news_txt = f"📰 {top_tag} {top_title_raw}"
                    self.ui_news_col = top_tag_col
                    self.ui_macro_html = macro_html
            except Exception:
                log_sn_error("Macro & News Scheduler")
            time.sleep(60)

    def fetch_contracts_bg(self):
        try:
            url = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
            ctx = ssl.create_default_context()
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, context=ctx, timeout=15) as response:
                scrip_data = json.loads(response.read().decode("utf-8"))

            ng_contracts = [
                item for item in scrip_data
                if item.get("exch_seg") == "MCX"
                and item.get("name") == "NATURALGAS"
                and item.get("instrumenttype") == "FUTCOM"
            ]

            std_contracts = [
                c for c in ng_contracts
                if int(float(c.get("lotsize", 0) or 0)) == NG_LOT_SIZE
            ]
            if std_contracts:
                ng_contracts = std_contracts

            now_date = now_ist().date()
            c_list = []
            seen_tokens = set()

            for c in ng_contracts:
                expiry_str = str(c.get("expiry", "N/A")).strip()
                token = str(c.get("token", "")).strip()
                sym = str(c.get("symbol", "")).strip()
                if not token or token in seen_tokens:
                    continue
                try:
                    clean_exp = expiry_str.replace("-", "")
                    exp_date = (
                        datetime.datetime.strptime(clean_exp, "%d%b%y").date()
                        if len(clean_exp) == 7
                        else datetime.datetime.strptime(clean_exp, "%d%b%Y").date()
                    )
                    if exp_date < now_date:
                        continue
                    seen_tokens.add(token)
                    c_list.append((expiry_str, token, exp_date, sym))
                except Exception:
                    log_sn_error("Contract Row Parse")

            c_list.sort(key=lambda x: x[2])
            final_list = [(x[0], x[1], x[3]) for x in c_list]

            with self.ui_lock:
                self.contracts_list = final_list
                for exp, tok, sym in final_list:
                    if sym:
                        self.symbol_by_token[tok] = sym
            if final_list:
                self._emit_sys("READY", "#38BDF8")
        except Exception:
            log_sn_error("Fetch Contracts Background")

    @staticmethod
    def fx_usdinr():
        try:
            url = "https://query2.finance.yahoo.com/v8/finance/chart/USDINR=X?interval=1m&range=1d"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6) as r:
                closes = [
                    x for x in json.loads(r.read().decode("utf-8"))["chart"]["result"][0]["indicators"]["quote"][0]["close"]
                    if x is not None
                ]
            if closes:
                return float(closes[-1])
        except Exception:
            log_sn_error("USDINR Yahoo")
        try:
            url = "https://api.frankfurter.app/latest?from=USD&to=INR"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6) as r:
                return float(json.loads(r.read().decode("utf-8"))["rates"]["INR"])
        except Exception:
            log_sn_error("USDINR Frankfurter")
        return None

    def update_basis(self, comex_price):
        try:
            if not comex_price or self.current_ltp <= 0:
                return
            if self.usdinr is None or time.time() - self.usdinr_ts > 300:
                rate = self.fx_usdinr() or self.usdinr
                if rate:
                    self.usdinr, self.usdinr_ts = rate, time.time()
            if self.usdinr:
                implied = comex_price * self.usdinr
                if implied > 0:
                    self.basis_pct = (self.current_ltp - implied) / implied * 100.0
        except Exception:
            log_sn_error("Update Basis")

    def fetch_sector_trend_thread(self):
        ctx = ssl.create_default_context()
        last_ok = 0.0
        while self.running:
            try:
                if self.system_live:
                    url = "https://query2.finance.yahoo.com/v8/finance/chart/NG=F?interval=1m&range=1d"
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, context=ctx, timeout=6) as response:
                        closes = json.loads(response.read().decode("utf-8"))["chart"]["result"][0]["indicators"]["quote"][0]["close"]
                    valid_closes = [c for c in closes if c is not None]
                    if len(valid_closes) >= 5:
                        diff = valid_closes[-1] - valid_closes[-5]
                        if diff >= 0.010:
                            c = "#22C55E"
                        elif diff <= -0.010:
                            c = "#EF4444"
                        else:
                            c = "#F59E0B"
                        with self.ui_lock:
                            self.ui_global_txt = f"${valid_closes[-1]:.3f}"
                            self.ui_global_col = c
                        self.update_basis(valid_closes[-1])
                        last_ok = time.time()
                    elif last_ok and time.time() - last_ok > 30:
                        with self.ui_lock:
                            self.ui_global_txt = "NO DATA"
                            self.ui_global_col = "#EF4444"
            except Exception:
                log_sn_error("Sector Trend Fetch")
            time.sleep(3)

    def tick_processor_worker(self):
        while self.running:
            self.tick_event.wait(0.4)
            self.tick_event.clear()
            msg_to_process = None
            vol_to_add = 0

            try:
                with self.tick_lock:
                    if self.live_market_state and self.accumulated_vol > 0:
                        msg_to_process = self.live_market_state.copy()
                        vol_to_add = self.accumulated_vol
                        self.accumulated_vol = 0

                if msg_to_process and self.system_live:
                    ltp = msg_to_process.get("last_traded_price", 0) / 100.0
                    if ltp > 0:
                        self.best_bids = msg_to_process.get("best_5_buy_data", self.best_bids)
                        self.best_asks = msg_to_process.get("best_5_sell_data", self.best_asks)
                        tbq = msg_to_process.get("total_buy_quantity", 0)
                        tsq = msg_to_process.get("total_sell_quantity", 0)
                        oi = msg_to_process.get("open_interest", msg_to_process.get("oi", self.last_oi))
                        avg_price = msg_to_process.get("average_traded_price", 0) / 100.0

                        if self.best_bids or self.best_asks:
                            self.scan_order_blocks(self.best_bids, self.best_asks)

                        self.update_poc(ltp, vol_to_add)

                        if len(self.tick_history) < 5 or oi == 0:
                            self.current_ltp = ltp
                            self.tick_history.append(ltp)
                            if oi > 0:
                                self.last_oi = oi

                            if len(self.tick_history) >= 5 and oi > 0:
                                self.real_data_received = True
                                self.pcr_val = 1.0
                            elif len(self.tick_history) >= 30 and oi == 0:
                                self.real_data_received = True
                                self.oi_interpretation = "NO OI DATA"
                                self.pcr_val = 1.0
                            else:
                                with self.ui_lock:
                                    self.ui_data = {"is_initializing": True, "ltp": ltp}
                                continue

                        self.update_v19_logic(ltp, avg_price, tbq, tsq, oi, vol_to_add)
            except Exception:
                log_sn_error("Tick Processor Worker")

    def build_candle(self, ltp):
        try:
            curr_time = time.time()
            if self.candle_start_time == 0:
                self.candle_start_time = curr_time
                self.curr_candle = {"O": ltp, "H": ltp, "L": ltp, "C": ltp}
            if curr_time - self.candle_start_time >= 180:
                self.candles.append(self.curr_candle)
                if len(self.candles) > 10:
                    self.candles.pop(0)
                self.curr_candle = {"O": ltp, "H": ltp, "L": ltp, "C": ltp}
                self.candle_start_time = curr_time
            else:
                self.curr_candle["H"] = max(self.curr_candle["H"], ltp)
                self.curr_candle["L"] = min(self.curr_candle["L"], ltp)
                self.curr_candle["C"] = ltp
        except Exception:
            log_sn_error("Build Candle")

    def update_v19_logic(self, ltp, exchange_vwap, tbq, tsq, live_oi, traded_vol):
        raw_sig, raw_col = "TRACKING TREND", "#CBD5E1"
        try:
            self.current_ltp = ltp
            self.tick_history.append(ltp)
            self.live_ticks += 1
            if len(self.tick_history) > 15:
                self.tick_history.pop(0)

            if exchange_vwap > 0:
                self.vwap = exchange_vwap
            elif self.vwap == 0:
                self.vwap = ltp

            if len(self.candles) > 1:
                self.vwap_stdev = max(float(np.std([c["C"] for c in self.candles] + [ltp])), 0.5)
                self.vwap_zscore = (ltp - self.vwap) / self.vwap_stdev if self.vwap_stdev > 0 else 0
            else:
                self.vwap_stdev = 0.0
                self.vwap_zscore = 0.0

            micro_avg = sum(self.tick_history) / max(1, len(self.tick_history))
            price_trend = ltp - micro_avg
            is_rising = ltp >= micro_avg
            is_falling = ltp <= micro_avg

            true_flow = self.pcr_val
            curr_time = time.time()

            if live_oi > 0:
                if self.session_start_oi == 0:
                    self.session_start_oi = live_oi
                if self.session_start_oi > 0:
                    self.oi_change_pct = ((live_oi - self.session_start_oi) / float(self.session_start_oi)) * 100.0
                if self.last_oi == 0:
                    self.last_oi = live_oi
                    self.oi_baseline_ts = curr_time
                if curr_time - self.oi_baseline_ts > 120:
                    self.last_oi = live_oi
                    self.oi_baseline_ts = curr_time
                oi_change = live_oi - self.last_oi

                if abs(price_trend) >= 0.1 and abs(oi_change) >= 2:
                    if price_trend > 0 and oi_change > 0:
                        true_flow = 1.4
                        self.oi_interpretation = "LONG BUILD 🚀"
                    elif price_trend > 0 and oi_change < 0:
                        true_flow = 1.2
                        self.oi_interpretation = "SH COVER 📈"
                    elif price_trend < 0 and oi_change > 0:
                        true_flow = 0.6
                        self.oi_interpretation = "SH BUILD 🚨"
                    elif price_trend < 0 and oi_change < 0:
                        true_flow = 0.8
                        self.oi_interpretation = "LONG UNW 📉"
                    self.last_oi = live_oi
                    self.oi_baseline_ts = curr_time

            if self.last_client_ltp > 0:
                if ltp > self.last_client_ltp:
                    self.cvd_tick_sign = 1
                elif ltp < self.last_client_ltp:
                    self.cvd_tick_sign = -1
            self.last_client_ltp = ltp
            current_cvd = traded_vol * self.cvd_tick_sign
            self.cvd_history.append(current_cvd)
            if len(self.cvd_history) > 10:
                self.cvd_history.pop(0)

            self.pcr_val = (
                true_flow
                if self.pcr_val == 1.0
                else max(0.2, min(1.8, round((self.pcr_val * 0.90) + (true_flow * 0.10), 2)))
            )

            c_vwap_b, c_vwap_s = ltp > self.vwap, ltp < self.vwap
            curr_time = time.time()

            if curr_time - self.va_last_calc > 60:
                self.va_last_calc = curr_time
                self.refresh_value_area()

            if curr_time - self.delta_flip_time > 60:
                cvd_sum = sum(self.cvd_history)
                near_poc = abs(ltp - self.poc_price) <= self.zone_buffer if self.poc_price > 0 else False

                if near_poc or abs(ltp - self.vwap) <= self.zone_buffer:
                    if c_vwap_s and cvd_sum >= (LOT_SIZE * 3):
                        self.delta_flip_status = "⚠️ EARLY BULL"
                        self.delta_flip_time = curr_time
                    elif c_vwap_b and cvd_sum <= -(LOT_SIZE * 3):
                        self.delta_flip_status = "⚠️ EARLY BEAR"
                        self.delta_flip_time = curr_time

                if curr_time - self.delta_flip_time > 60:
                    if self.pcr_val >= 1.05:
                        self.delta_flip_status = "BULLISH 📈"
                    elif self.pcr_val <= 0.95:
                        self.delta_flip_status = "BEARISH 📉"
                    else:
                        self.delta_flip_status = "NEUTRAL ⚖️"

            self.trap_detected = False
            if tbq > 0 and tsq > 0:
                if (tbq > tsq * 1.5 and self.pcr_val < 1.0) or (tbq > tsq * 1.5 and self.macro_score < 0):
                    self.trap_detected = True
                if (tsq > tbq * 1.5 and self.pcr_val > 1.0) or (tsq > tbq * 1.5 and self.macro_score > 0):
                    self.trap_detected = True

            self.build_candle(ltp)

            avg_body = np.mean([abs(c["C"] - c["O"]) for c in self.candles]) if len(self.candles) > 0 else 0.5
            prev_body = abs(self.candles[-1]["C"] - self.candles[-1]["O"]) if len(self.candles) > 0 else avg_body
            self.squeeze_active = (2 * self.vwap_stdev) < (avg_body * 1.5)

            closest_lvl = min(self.all_levels, key=lambda k: abs(self.all_levels[k] - ltp)) if self.all_levels else "NONE"
            lvl_val = self.all_levels.get(closest_lvl, 0.0)

            if abs(ltp - lvl_val) <= self.zone_buffer:
                if self.active_zone != closest_lvl:
                    self.active_zone, self.zone_high, self.zone_low = closest_lvl, ltp, ltp
                else:
                    self.zone_high, self.zone_low = max(self.zone_high, ltp), min(self.zone_low, ltp)
            if self.active_zone and (
                (ltp > self.vwap and self.zone_high < self.vwap) or (ltp < self.vwap and self.zone_low > self.vwap)
            ):
                self.active_zone = None

            c_zone = self.active_zone is not None
            c_mom = prev_body >= (avg_body * 0.6) or abs(self.curr_candle["C"] - self.curr_candle["O"]) >= (avg_body * 0.6)

            if self.candles:
                self.atr = float(np.mean([c["H"] - c["L"] for c in self.candles[-14:]]))
            elif len(self.tick_history) >= 5:
                self.atr = float(max(self.tick_history) - min(self.tick_history))
            else:
                self.atr = 0.0
            c_atr = self.atr >= ATR_MIN

            if c_zone and c_atr and c_mom:
                if c_vwap_b and self.pcr_val >= 1.0 and is_rising and not self.trap_detected:
                    raw_sig, raw_col = f"BUY ({self.active_zone})", "#22C55E"
                elif c_vwap_s and self.pcr_val <= 1.0 and is_falling and not self.trap_detected:
                    raw_sig, raw_col = f"SELL ({self.active_zone})", "#EF4444"
            elif c_atr and c_vwap_b and self.pcr_val > 1.2 and self.vwap_zscore > 0.8 and is_rising:
                raw_sig, raw_col = "MOMENTUM BUY", "#22C55E"
            elif c_atr and c_vwap_s and self.pcr_val < 0.8 and self.vwap_zscore < -0.8 and is_falling:
                raw_sig, raw_col = "MOMENTUM SELL", "#EF4444"

            side = 1 if ltp > self.vwap else -1
            conf = 50.0
            conf += max(-15.0, min(15.0, self.vwap_zscore * side * 8))
            conf += max(-12.0, min(12.0, (self.pcr_val - 1.0) * side * 40))
            cvd_recent = sum(self.cvd_history[-5:])
            if cvd_recent * side > 0:
                conf += 10
            elif cvd_recent * side < 0:
                conf -= 10
            if self.oi_interpretation == "LONG BUILD 🚀" and side > 0:
                conf += 8
            elif "SH COVER" in self.oi_interpretation and side > 0:
                conf += 5
            elif self.oi_interpretation == "SH BUILD 🚨" and side < 0:
                conf += 8
            elif "LONG UNW" in self.oi_interpretation and side < 0:
                conf += 5
            if self.macro_score * side > 0:
                conf += 5
            elif self.macro_score * side < 0:
                conf -= 5
            if self.atr < ATR_MIN:
                conf -= 12
            self.confidence = int(max(0, min(100, conf)))

            self.signal_reason = "flat"
            actionable = True
            if raw_sig != "TRACKING TREND":
                if self.trap_detected:
                    actionable, self.signal_reason = False, "trap filter"
                elif self.confidence < CONF_MIN:
                    actionable, self.signal_reason = False, f"low conf {self.confidence}<{CONF_MIN}"
                elif curr_time - self.last_signal_ts < SIGNAL_COOLDOWN_SEC:
                    actionable, self.signal_reason = False, "cooldown"
                else:
                    self.signal_reason = f"conf {self.confidence}% | CVD{'+/−' if cvd_recent != 0 else '0'} | {self.oi_interpretation}"
                if not actionable:
                    raw_sig, raw_col = f"WAIT · {self.signal_reason}", "#F59E0B"

            if raw_sig != "TRACKING TREND" and raw_sig != self.last_logged_sig:
                self.last_logged_sig = raw_sig
                if actionable:
                    self.last_signal_ts = curr_time
                    self.log_signal(f"{raw_sig} [{self.confidence}%]", ltp)
                if "BUY" in raw_sig and self.virtual_pos <= 0:
                    if self.virtual_pos == -1:
                        self.live_pnl += (self.entry_price - ltp) * LOT_SIZE
                        self.ledger.record_trade(
                            self.trade_symbol or "NATURALGAS", "SELL", self.entry_signal_lbl,
                            self.entry_time_str, self.entry_price, ltp, "SIGNAL REVERSE", "SN v3",
                        )
                    self.virtual_pos, self.entry_price, self.peak_price, self.sl_price, self.tsl_active = (
                        1, ltp, ltp, ltp - 2.5, False
                    )
                    self.entry_time_str = now_ist().strftime("%H:%M:%S")
                    self.entry_signal_lbl = raw_sig
                elif "SELL" in raw_sig and self.virtual_pos >= 0:
                    if self.virtual_pos == 1:
                        self.live_pnl += (ltp - self.entry_price) * LOT_SIZE
                        self.ledger.record_trade(
                            self.trade_symbol or "NATURALGAS", "BUY", self.entry_signal_lbl,
                            self.entry_time_str, self.entry_price, ltp, "SIGNAL REVERSE", "SN v3",
                        )
                    self.virtual_pos, self.entry_price, self.peak_price, self.sl_price, self.tsl_active = (
                        -1, ltp, ltp, ltp + 2.5, False
                    )
                    self.entry_time_str = now_ist().strftime("%H:%M:%S")
                    self.entry_signal_lbl = raw_sig

            if self.virtual_pos == 1:
                self.live_pnl = (ltp - self.entry_price) * LOT_SIZE
                if ltp > self.peak_price:
                    self.peak_price = ltp
                    if self.peak_price >= self.entry_price + 2.0:
                        self.tsl_active, self.sl_price = True, max(self.sl_price, self.peak_price - 1.5)
                if ltp <= self.sl_price:
                    self.ledger.record_trade(
                        self.trade_symbol or "NATURALGAS", "BUY", self.entry_signal_lbl,
                        self.entry_time_str, self.entry_price, ltp,
                        "TSL HIT" if self.tsl_active else "SL HIT", "SN v3",
                    )
                    self.virtual_pos, self.live_pnl = 0, 0.0
            elif self.virtual_pos == -1:
                self.live_pnl = (self.entry_price - ltp) * LOT_SIZE
                if ltp < self.peak_price:
                    self.peak_price = ltp
                    if self.peak_price <= self.entry_price - 2.0:
                        self.tsl_active, self.sl_price = True, min(self.sl_price, self.peak_price + 1.5)
                if ltp >= self.sl_price:
                    self.ledger.record_trade(
                        self.trade_symbol or "NATURALGAS", "SELL", self.entry_signal_lbl,
                        self.entry_time_str, self.entry_price, ltp,
                        "TSL HIT" if self.tsl_active else "SL HIT", "SN v3",
                    )
                    self.virtual_pos, self.live_pnl = 0, 0.0

            bull_prob = int(max(15, min(85, 50 + (self.vwap_zscore * 15) + ((self.pcr_val - 1.0) * 100))))
            bear_prob = 100 - bull_prob

            if self.futures_trend == "WAITING":
                if bull_prob > 65 and c_vwap_b and self.pcr_val >= 1.0:
                    self.futures_trend = "LONG BIAS"
                elif bear_prob > 65 and c_vwap_s and self.pcr_val <= 1.0:
                    self.futures_trend = "SHORT BIAS"
            elif self.futures_trend == "LONG BIAS":
                if bull_prob < 52 or c_vwap_s or self.pcr_val < 1.0:
                    self.futures_trend = "WAITING"
            elif self.futures_trend == "SHORT BIAS":
                if bear_prob < 52 or c_vwap_b or self.pcr_val > 1.0:
                    self.futures_trend = "WAITING"

            if self.futures_trend != self.last_active_signal:
                self.signal_start_time = curr_time
                self.last_active_signal = self.futures_trend

            elapsed_sec = int(curr_time - self.signal_start_time)
            m, s = divmod(elapsed_sec, 60)
            dur_str = f"{m}m {s}s"

            if self.trap_detected:
                trend_t, t_col = "[TRAP AVOIDED]", "#FF4D79"
            elif bull_prob > 60 and self.pcr_val >= 1.0:
                trend_t, t_col = "[BULLISH BIAS]", "#22C55E"
            elif bear_prob > 60 and self.pcr_val <= 1.0:
                trend_t, t_col = "[BEARISH BIAS]", "#EF4444"
            else:
                trend_t, t_col = "[RANGE BOUND]", "#FFFFFF"

            with self.ui_lock:
                self.ui_data = {
                    "is_initializing": False,
                    "ltp": ltp, "vwap": self.vwap, "zscore": self.vwap_zscore, "pcr": self.pcr_val,
                    "oi_interp": self.oi_interpretation, "live_oi": live_oi, "oi_change_pct": self.oi_change_pct, "pnl": self.live_pnl, "pos": self.virtual_pos,
                    "entry": self.entry_price, "sl": self.sl_price, "tsl": self.tsl_active,
                    "raw_sig": raw_sig, "raw_col": raw_col, "trap": self.trap_detected,
                    "delta_flip": self.delta_flip_status, "futures_trend": self.futures_trend,
                    "squeeze": self.squeeze_active, "trend_t": trend_t, "t_col": t_col,
                    "base_strike": math.floor(ltp / 5) * 5, "bull_prob": bull_prob, "bear_prob": bear_prob,
                    "poc_price": self.poc_price, "ticks": self.live_ticks, "duration": dur_str,
                    "vah": self.va_high, "val": self.va_low, "basis": self.basis_pct,
                    "conf": self.confidence, "atr": self.atr, "reason": self.signal_reason,
                    "stale": self.data_stale, "cvd": self.cvd_tick_sign,
                    "bids": list(self.best_bids), "asks": list(self.best_asks),
                }
        except Exception:
            log_sn_error("V19 Logic Update")

    def get_snapshot(self) -> dict:
        with self.ui_lock:
            return {
                "system_live": self.system_live,
                "is_connecting": self.is_connecting,
                "contracts": list(self.contracts_list),
                "trade_symbol": self.trade_symbol or "",
                "sys_msg": self.ui_sys_msg,
                "sys_col": self.ui_sys_col,
                "global_txt": self.ui_global_txt,
                "global_col": self.ui_global_col,
                "news_txt": self.ui_news_txt,
                "news_col": self.ui_news_col,
                "macro_html": self.ui_macro_html,
                "all_levels": dict(self.all_levels),
                "pivot_error": self.pivot_error,
                "ui_data": dict(self.ui_data) if isinstance(self.ui_data, dict) else None,
            }


# =========================================================
# 5. SINGLE SHARED ANGEL ONE HUB (STRICT TOKEN + STOP GUARD)
# =========================================================
class SharedAngelHub:
    def __init__(self, v19: NGEngineV19, sn: SuperNovaV3Engine):
        self.v19 = v19
        self.sn = sn
        self.sn.on_reconnect_request = self.reconnect

        self.lock = threading.RLock()
        self.session_gen = 0
        self.running = False
        self.is_connecting = False
        self.want_v19 = False
        self.want_sn = False

        self.smart_api = None
        self.jwt_token = None
        self.feed_token = None
        self.sws = None
        self.stop_event = threading.Event()
        self.cached_3m_candles = []

        self.api_key = ""
        self.client_code = ""
        self.password = ""
        self.totp_secret = ""
        self.token = ""
        self.symbol = ""
        self.label = ""
        self.last_ws_log_ts = 0.0
        self.last_ws_tick_ts = 0.0

    @staticmethod
    def _close_ws_async(sws_ref):
        if sws_ref is None:
            return

        def _do_close():
            try:
                sws_ref.close_connection()
            except Exception:
                pass

        threading.Thread(target=_do_close, daemon=True).start()

    def start_engine(
        self,
        which: str,
        token: str,
        symbol: str,
        label: str,
        api_key: str,
        client_code: str,
        password: str,
        totp_secret: str,
    ):
        clean_token = str(token).strip()
        clean_symbol = str(symbol or label).strip()

        with self.lock:
            missing = [
                name for name, val in [
                    ("API_KEY", api_key),
                    ("CLIENT_CODE", client_code),
                    ("PASSWORD/PWD", password),
                    ("TOTP_SECRET", totp_secret),
                ]
                if not val
            ]
            if missing:
                msg = f"Missing credentials: {', '.join(missing)}"
                self.v19.write_log(msg)
                if which in ("sn", "both"):
                    self.sn._emit_sys(f"MISSING {missing[0]}", "#EF4444")
                return

            if which == "both":
                if (self.v19.system_live or self.v19.is_connecting) and (
                    self.sn.system_live or self.sn.is_connecting
                ):
                    return
                self.want_v19 = True
                self.want_sn = True
                self.v19.is_connecting = True
                self.sn.is_connecting = True
                self.sn._emit_sys("CONNECTING...", "#F59E0B")
            elif which == "v19":
                if self.v19.system_live or self.v19.is_connecting:
                    return
                self.want_v19 = True
                self.v19.is_connecting = True
            elif which == "sn":
                if self.sn.system_live or self.sn.is_connecting:
                    return
                self.want_sn = True
                self.sn.is_connecting = True
                self.sn._emit_sys("CONNECTING...", "#F59E0B")

            if self.running and self.smart_api and self.jwt_token and self.token == clean_token:
                gen = self.session_gen
                threading.Thread(target=self._attach_engine, args=(which, gen), daemon=True).start()
                return

            if self.is_connecting and self.token == clean_token:
                return

            self.session_gen += 1
            gen = self.session_gen
            self.token = clean_token
            self.symbol = clean_symbol
            self.label = str(label)
            self.api_key = api_key
            self.client_code = client_code
            self.password = password
            self.totp_secret = totp_secret
            self.is_connecting = True
            self.stop_event.clear()

        threading.Thread(target=self._init_and_run, args=(gen,), daemon=True).start()

    def _attach_engine(self, which: str, gen: int):
        abort = lambda: gen != self.session_gen
        try:
            if abort():
                return
            if which in ("v19", "both") and self.want_v19:
                self.v19.init_with_session(
                    self.smart_api, self.token, self.symbol,
                    backfill_candles=self.cached_3m_candles, should_abort=abort,
                )
            if which in ("sn", "both") and self.want_sn and not abort():
                self.sn.init_with_session(
                    self.smart_api, self.api_key, self.jwt_token, self.token, self.symbol, self.label,
                    backfill_candles=self.cached_3m_candles, should_abort=abort,
                )
        except Exception as e:
            self.v19.write_log(f"Attach Error ({which}): {e}")
            with self.lock:
                if which in ("v19", "both"):
                    self.want_v19 = False
                    self.v19.is_connecting = False
                if which in ("sn", "both"):
                    self.want_sn = False
                    self.sn.is_connecting = False

    def stop_all(self):
        with self.lock:
            self.session_gen += 1
            self.running = False
            self.is_connecting = False
            self.want_v19 = False
            self.want_sn = False
            self.token = ""
            self.symbol = ""
            self.cached_3m_candles = []
            self.stop_event.set()
            sws_ref = self.sws
            self.sws = None
            self.smart_api = None
            self.jwt_token = None
            self.feed_token = None

        self.v19.mark_stopped()
        self.sn.mark_stopped()
        self._close_ws_async(sws_ref)

    def reconnect(self):
        with self.lock:
            if not self.token or self.is_connecting or (not self.want_v19 and not self.want_sn):
                return
            self.session_gen += 1
            gen = self.session_gen
            self.running = False
            self.stop_event.set()
            sws_ref = self.sws
            self.sws = None
            self.is_connecting = True
            if self.want_v19:
                self.v19.is_connecting = True
            if self.want_sn:
                self.sn.is_connecting = True
                self.sn._emit_sys("HARD RESET...", "#EF4444")

        self.v19.write_log(f"Resetting Shared Angel One Feed ({self.symbol})...")
        self._close_ws_async(sws_ref)
        threading.Thread(target=self._bg_reconnect, args=(gen,), daemon=True).start()

    def _bg_reconnect(self, gen: int):
        time.sleep(1.0)
        with self.lock:
            if gen != self.session_gen:
                return
            self.stop_event.clear()
        self._init_and_run(gen)

    def _init_and_run(self, gen: int):
        abort = lambda: gen != self.session_gen
        try:
            if abort():
                return
            self.v19.write_log(f"Authenticating Single Session for {self.symbol} (Token {self.token})...")
            smart_api = SmartConnect(api_key=self.api_key)
            clean_secret = self.totp_secret.replace(" ", "").strip().upper()
            totp = pyotp.TOTP(clean_secret).now()
            data = smart_api.generateSession(self.client_code, self.password, totp)

            if abort():
                return

            if not data or data.get("status") is False:
                err_msg = data.get("message", "Login Failed") if isinstance(data, dict) else "Login Failed"
                self.v19.write_log(f"Login Failed: {err_msg}")
                if self.want_sn:
                    self.sn._emit_sys("AUTH FAILED", "#EF4444")
                with self.lock:
                    if not abort():
                        self.is_connecting = False
                        self.want_v19 = False
                        self.want_sn = False
                        self.v19.is_connecting = False
                        self.sn.is_connecting = False
                return

            backfill = fetch_intraday_3m_candles(smart_api, self.token, max_candles=10)
            if abort():
                return

            with self.lock:
                if abort():
                    return
                self.smart_api = smart_api
                self.jwt_token = data["data"]["jwtToken"]
                self.feed_token = smart_api.getfeedToken()
                self.cached_3m_candles = backfill
                init_v19 = self.want_v19
                init_sn = self.want_sn

            if init_v19 and not abort():
                self.v19.init_with_session(
                    self.smart_api, self.token, self.symbol,
                    backfill_candles=backfill, should_abort=abort,
                )
            if init_sn and not abort():
                self.sn.init_with_session(
                    self.smart_api, self.api_key, self.jwt_token, self.token, self.symbol, self.label,
                    backfill_candles=backfill, should_abort=abort,
                )

            if abort():
                return

            with self.lock:
                late_v19 = self.want_v19 and not self.v19.system_live
                late_sn = self.want_sn and not self.sn.system_live
            if late_v19 and not abort():
                self.v19.init_with_session(
                    self.smart_api, self.token, self.symbol,
                    backfill_candles=backfill, should_abort=abort,
                )
            if late_sn and not abort():
                self.sn.init_with_session(
                    self.smart_api, self.api_key, self.jwt_token, self.token, self.symbol, self.label,
                    backfill_candles=backfill, should_abort=abort,
                )

            with self.lock:
                if abort():
                    return
                self.running = self.want_v19 or self.want_sn
                self.is_connecting = False

            if self.running and not abort():
                self.last_ws_tick_ts = 0.0
                threading.Thread(target=self._ws_loop, args=(gen,), daemon=True).start()
                threading.Thread(target=self._rest_fallback_loop, args=(gen,), daemon=True).start()
        except Exception as e:
            if not abort():
                self.v19.write_log(f"Shared Init Error: {e}")
                if self.want_sn:
                    self.sn._emit_sys("INIT ERROR", "#EF4444")
                with self.lock:
                    self.is_connecting = False
                    self.running = False
                    self.want_v19 = False
                    self.want_sn = False
                    self.v19.is_connecting = False
                    self.sn.is_connecting = False

    def _ws_loop(self, gen: int):
        active_token = str(self.token).strip()
        active_symbol = str(self.symbol).strip()
        while self.running and not self.stop_event.is_set() and gen == self.session_gen:
            try:
                sws = SmartWebSocketV2(self.jwt_token, self.api_key, self.client_code, self.feed_token)
                with self.lock:
                    if gen != self.session_gen:
                        return
                    self.sws = sws

                def on_open(wsapp):
                    if not self.running or gen != self.session_gen:
                        return
                    try:
                        sws.subscribe("dual_ng_hub", 3, [{"exchangeType": 5, "tokens": [active_token]}])
                        self.v19.write_log(f"Shared WS Subscribed: {active_symbol} (Token {active_token}).")
                    except Exception as e:
                        self.v19.write_log(f"WS Subscribe Error: {e}")

                def on_data(wsapp, msg):
                    if not self.running or gen != self.session_gen:
                        return
                    if isinstance(msg, dict):
                        raw_tok = msg.get("token", "")
                        if isinstance(raw_tok, (bytes, bytearray)):
                            msg_tok = raw_tok.decode("utf-8", errors="ignore").replace('"', "").replace("\x00", "").strip()
                        else:
                            msg_tok = str(raw_tok).replace('"', "").strip()
                        if msg_tok and msg_tok != active_token:
                            return
                        msg = dict(msg)
                        msg["token"] = active_token
                    self.last_ws_tick_ts = time.time()
                    self.v19.on_ws_tick(msg)
                    self.sn.on_ws_tick(msg)

                def on_error(wsapp, err):
                    if not self.running or gen != self.session_gen:
                        return
                    now = time.time()
                    if now - self.last_ws_log_ts >= 5.0:
                        self.last_ws_log_ts = now
                        self.v19.write_log(f"WS Status: {err} (Retrying in 5s)")

                def on_close(wsapp):
                    with self.lock:
                        if self.sws is sws:
                            self.sws = None

                sws.on_open = on_open
                sws.on_data = on_data
                sws.on_error = on_error
                sws.on_close = on_close
                sws.connect()
            except Exception as e:
                if self.running and gen == self.session_gen:
                    now = time.time()
                    if now - self.last_ws_log_ts >= 5.0:
                        self.last_ws_log_ts = now
                        self.v19.write_log(f"WS Reconnecting in 5s: {e}")
            finally:
                with self.lock:
                    if self.sws is not None and gen == self.session_gen:
                        self.sws = None

            if self.running and gen == self.session_gen:
                self.stop_event.wait(5.0)

    def _rest_fallback_loop(self, gen: int):
        """Auto-fallback via Angel One REST Full Market Quote if WebSocket is idle >3s."""
        active_token = str(self.token).strip()
        logged_fallback = False
        while self.running and not self.stop_event.is_set() and gen == self.session_gen:
            try:
                now = time.time()
                # Only poll REST if WebSocket hasn't delivered a tick in the last 3.5 seconds
                if self.last_ws_tick_ts == 0.0 or (now - self.last_ws_tick_ts) > 3.5:
                    if self.jwt_token and self.api_key:
                        clean_jwt = str(self.jwt_token).replace("Bearer ", "").replace("bearer ", "").strip()
                        headers = {
                            "Authorization": f"Bearer {clean_jwt}",
                            "Content-Type": "application/json",
                            "Accept": "application/json",
                            "X-PrivateKey": self.api_key,
                            "X-ClientLocalIP": "127.0.0.1",
                            "X-ClientPublicIP": "127.0.0.1",
                            "X-MACAddress": "00:00:00:00:00:00",
                            "X-UserType": "USER",
                            "X-SourceID": "WEB",
                        }
                        payload = {"mode": "FULL", "exchangeTokens": {"MCX": [active_token]}}
                        res = requests.post(
                            "https://apiconnect.angelone.in/rest/secure/angelbroking/market/v1/quote/",
                            headers=headers, json=payload, timeout=5,
                        )
                        if res.status_code == 200 and gen == self.session_gen and self.running:
                            j = res.json()
                            fetched = (j.get("data") or {}).get("fetched") or []
                            if fetched:
                                q = fetched[0]
                                ltp_val = float(q.get("ltp", 0) or 0)
                                if ltp_val > 0:
                                    depth = q.get("depth") or {}
                                    buys = [
                                        {"price": int(round(float(b.get("price", 0) or 0) * 100)), "quantity": int(b.get("quantity", 0) or 0)}
                                        for b in (depth.get("buy") or [])[:5]
                                    ]
                                    sells = [
                                        {"price": int(round(float(s.get("price", 0) or 0) * 100)), "quantity": int(s.get("quantity", 0) or 0)}
                                        for s in (depth.get("sell") or [])[:5]
                                    ]
                                    syn_msg = {
                                        "token": active_token,
                                        "last_traded_price": int(round(ltp_val * 100)),
                                        "average_traded_price": int(round(float(q.get("avgPrice", 0) or 0) * 100)),
                                        "total_buy_quantity": int(q.get("totBuyQuan", 0) or 0),
                                        "total_sell_quantity": int(q.get("totSellQuan", 0) or 0),
                                        "open_interest": int(q.get("opnInterest", 0) or 0),
                                        "last_traded_quantity": int(q.get("lastTradeQty", 1) or 1),
                                        "best_5_buy_data": buys,
                                        "best_5_sell_data": sells,
                                    }
                                    if not logged_fallback:
                                        logged_fallback = True
                                        self.v19.write_log("REST Live Quote Fallback Active (WS silent).")
                                    self.v19.on_ws_tick(syn_msg)
                                    self.sn.on_ws_tick(syn_msg)
                else:
                    logged_fallback = False
            except Exception:
                pass
            self.stop_event.wait(1.5)


# =========================================================
# 6. SINGLETON INITIALIZATION (VERSIONED CACHE)
# =========================================================
@st.cache_resource
def get_system(build_ver: str = HUB_BUILD_VER):
    ledger = TradeLedgerStore(LEDGER_FILE)
    v19 = NGEngineV19()
    sn = SuperNovaV3Engine(ledger=ledger)
    hub = SharedAngelHub(v19, sn)
    return v19, sn, hub, ledger


v19_engine, sn_engine, angel_hub, trade_ledger = get_system(HUB_BUILD_VER)

with st.sidebar:
    st.subheader("Angel One & EIA Settings")
    st.caption("Secrets me PASSWORD ya PWD dono supported hain:")
    in_api_key = st.text_input("API Key", value=get_secret("API_KEY"), type="password")
    in_client_code = st.text_input("Client Code", value=get_secret("CLIENT_CODE"))
    in_password = st.text_input("MPIN / Password (PASSWORD or PWD)", value=get_password_secret(), type="password")
    in_totp = st.text_input("TOTP Secret", value=get_secret("TOTP_SECRET"), type="password")
    in_eia_key = st.text_input("EIA API Key", value=get_eia_secret(), type="password")
    in_noaa_key = st.text_input("NOAA API Token", value=get_noaa_secret(), type="password")
    voice_enabled = st.toggle("V19 Browser Voice Alerts", value=True)

eff_api_key = in_api_key.strip() or get_secret("API_KEY")
eff_client_code = in_client_code.strip() or get_secret("CLIENT_CODE")
eff_password = in_password.strip() or get_password_secret()
eff_totp = in_totp.strip() or get_secret("TOTP_SECRET")
eff_eia_key = in_eia_key.strip() or get_eia_secret()
eff_noaa_key = in_noaa_key.strip() or get_noaa_secret()
sn_engine.set_eia_key(eff_eia_key)
sn_engine.set_noaa_key(eff_noaa_key)

if "last_played_seq" not in st.session_state:
    st.session_state["last_played_seq"] = v19_engine.get_snapshot()["signal_seq"]


# =========================================================
# 7. INSTITUTIONAL HEADER & SINGLE START/STOP CONTROL BAR
# =========================================================
snap_now = v19_engine.get_snapshot()
sn_now = sn_engine.get_snapshot()

any_live = snap_now["system_live"] or sn_now["system_live"]
any_conn = snap_now["is_connecting"] or sn_now["is_connecting"]
has_contracts = len(sn_now["contracts"]) > 0

st.session_state["ctrl_state"] = (
    snap_now["system_live"],
    snap_now["is_connecting"],
    sn_now["system_live"],
    sn_now["is_connecting"],
    has_contracts,
)

contract_map = {}
for exp, tok, sym in sn_now["contracts"]:
    disp_sym = sym if sym else f"NATURALGAS {exp}"
    lbl = f"{disp_sym} · {exp}"
    contract_map[lbl] = (tok, sym or disp_sym)

contract_labels = list(contract_map.keys()) if contract_map else ["Fetching MCX Contracts..."]

if any_live:
    hdr_badge = "<span class='it-live-badge' style='color:#22C55E;background:rgba(34,197,94,0.14);border:1px solid rgba(34,197,94,0.45);'>● LIVE</span>"
elif any_conn:
    hdr_badge = "<span class='it-live-badge' style='color:#F59E0B;background:rgba(245,158,11,0.14);border:1px solid rgba(245,158,11,0.45);'>● CONNECTING</span>"
else:
    hdr_badge = "<span class='it-live-badge' style='color:#94A3B8;background:#121A24;border:1px solid #2A384C;'>● STANDBY</span>"

c_brand, c_sel, c_toggle = st.columns([2.3, 2.2, 1.15], gap="small")

with c_brand:
    st.markdown(
        f"""
        <div class="it-brand-wrap">
            <div class="it-brand-row">
                <span class="it-brand-title">NG DUAL COCKPIT v3.0</span>
                {hdr_badge}
            </div>
            <div class="it-brand-sub">MCX NATURAL GAS · DUAL-ENGINE TERMINAL · LOT {NG_LOT_SIZE}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c_sel:
    sel_label = st.selectbox(
        "MCX Contract",
        options=contract_labels,
        key="master_contract",
        disabled=any_live or any_conn,
        label_visibility="collapsed",
    )


def _cb_toggle_engine():
    if any_live or any_conn:
        angel_hub.stop_all()
    else:
        lbl = st.session_state.get("master_contract", sel_label)
        if lbl in contract_map:
            tok, sym = contract_map[lbl]
            angel_hub.start_engine(
                "both", tok, sym, lbl, eff_api_key, eff_client_code, eff_password, eff_totp
            )


with c_toggle:
    if any_live or any_conn:
        st.button(
            "■ STOP",
            key="btn_master_toggle",
            use_container_width=True,
            type="secondary",
            on_click=_cb_toggle_engine,
        )
    else:
        st.button(
            "▶ START ENGINE",
            key="btn_master_toggle",
            disabled=(not has_contracts),
            use_container_width=True,
            type="primary",
            on_click=_cb_toggle_engine,
        )


# =========================================================
# 8. UNIFIED INSTITUTIONAL LIVE COCKPIT (1s AUTO-REFRESH)
# =========================================================
def compute_confluence(v19_snap: dict, sn_snap: dict, d: dict):
    """Purely visual confluence banner synced to crisp Bull Green / Bear Red / Neutral theme."""
    v19_sig = str(v19_snap.get("raw_sig", ""))
    sn_sig = str(d.get("raw_sig", "")) if (d and not d.get("is_initializing")) else ""
    sn_trend = str(d.get("futures_trend", "")) if (d and not d.get("is_initializing")) else ""
    conf_val = int(d.get("conf", 0)) if (d and not d.get("is_initializing")) else 0
    conf_suffix = f" (CONFIDENCE: {conf_val}%)" if conf_val > 0 else ""

    v19_dir = "BUY" if "BUY" in v19_sig else ("SELL" if "SELL" in v19_sig else "NONE")
    if "WAIT" not in sn_sig and "BUY" in sn_sig:
        sn_dir = "BUY"
    elif "WAIT" not in sn_sig and "SELL" in sn_sig:
        sn_dir = "SELL"
    elif sn_trend == "LONG BIAS":
        sn_dir = "BUY"
    elif sn_trend == "SHORT BIAS":
        sn_dir = "SELL"
    else:
        sn_dir = "NONE"

    if v19_dir == "BUY" and sn_dir == "BUY":
        return f"★ STRONG BUY CONFLUENCE · BOTH ENGINES ALIGNED{conf_suffix}", "#22C55E", "rgba(34, 197, 94, 0.12)", "rgba(34, 197, 94, 0.48)"
    if v19_dir == "SELL" and sn_dir == "SELL":
        return f"★ STRONG SELL CONFLUENCE · BOTH ENGINES ALIGNED{conf_suffix}", "#EF4444", "rgba(239, 68, 68, 0.12)", "rgba(239, 68, 68, 0.48)"
    if (v19_dir == "BUY" and sn_dir == "SELL") or (v19_dir == "SELL" and sn_dir == "BUY"):
        return f"▲ MIXED SIGNALS · ENGINES CONFLICT{conf_suffix}", "#F59E0B", "rgba(245, 158, 11, 0.12)", "rgba(245, 158, 11, 0.45)"
    if v19_dir == "BUY":
        return f"▲ V19 BUY ACTIVE · SN v3 WAITING{conf_suffix}", "#22C55E", "rgba(34, 197, 94, 0.10)", "rgba(34, 197, 94, 0.36)"
    if v19_dir == "SELL":
        return f"▼ V19 SELL ACTIVE · SN v3 WAITING{conf_suffix}", "#EF4444", "rgba(239, 68, 68, 0.10)", "rgba(239, 68, 68, 0.36)"
    if sn_dir == "BUY":
        return f"▲ SN v3 LONG ACTIVE · V19 WAITING{conf_suffix}", "#22C55E", "rgba(34, 197, 94, 0.10)", "rgba(34, 197, 94, 0.36)"
    if sn_dir == "SELL":
        return f"▼ SN v3 SHORT ACTIVE · V19 WAITING{conf_suffix}", "#EF4444", "rgba(239, 68, 68, 0.10)", "rgba(239, 68, 68, 0.36)"
    return f"● TRACKING TREND · WAIT FOR CLEAR SETUP{conf_suffix}", "#CBD5E1", "#090D13", "#1E293B"


@st.fragment(run_every=1.0)
def render_single_frame_cockpit():
    snap = v19_engine.get_snapshot()
    sn = sn_engine.get_snapshot()
    d = sn["ui_data"]

    live_ctrl_state = (
        snap["system_live"],
        snap["is_connecting"],
        sn["system_live"],
        sn["is_connecting"],
        len(sn["contracts"]) > 0,
    )
    if live_ctrl_state != st.session_state.get("ctrl_state"):
        st.session_state["ctrl_state"] = live_ctrl_state
        st.rerun()

    # Core Market Metrics
    ltp_val = d["ltp"] if (d and d.get("ltp", 0) > 0) else snap["ltp"]
    vwap_val = d["vwap"] if (d and not d.get("is_initializing") and d.get("vwap", 0) > 0) else snap["vwap"]
    z_sub = f"{d['zscore']:+.1f}σ vs VWAP" if (d and not d.get("is_initializing")) else "Intraday Avg"
    ltp_txt = f"{ltp_val:.1f}" if ltp_val > 0 else "--"
    vwap_txt = f"{vwap_val:.1f}" if vwap_val > 0 else "--"

    if ltp_val > 0 and vwap_val > 0:
        ltp_col = "#22C55E" if ltp_val >= vwap_val else "#EF4444"
        ltp_sub = f"{ltp_val - vwap_val:+.1f} pts vs VWAP"
    else:
        ltp_col = "#F1F5F9"
        ltp_sub = "Waiting ticks"

    gl_txt = sn["global_txt"].replace("GL: ", "")
    basis_val = d.get("basis") if (d and not d.get("is_initializing")) else None
    basis_txt = "--" if basis_val is None else f"{basis_val:+.1f}%"
    basis_col = "#22C55E" if (basis_val is not None and basis_val >= 0) else ("#EF4444" if basis_val is not None else "#CBD5E1")

    # V19 Flow Data (Sharp Dual-Color Split Bar + Full Font Color Sync: Bull=#39FF14, Bear=#FF3131, Neutral=#FFFFFF)
    v19_pcr = float(snap["pcr_val"])
    v19_bull_pct = max(0, min(100, int(round(snap["pcr_bar_val"] * 100))))
    v19_bear_pct = 100 - v19_bull_pct
    if v19_pcr >= 1.2:
        v19_flow_col = "#39FF14"
        v19_flow_state = "BULLISH"
    elif v19_pcr <= 0.8:
        v19_flow_col = "#FF3131"
        v19_flow_state = "BEARISH"
    else:
        v19_flow_col = "#FFFFFF"
        v19_flow_state = "NEUTRAL"
    v19_flow_txt = f"{v19_pcr:.2f} · {v19_flow_state} ({v19_bull_pct}% / {v19_bear_pct}%)"

    def _pill(ok: bool, label: str) -> str:
        if ok:
            return (
                f"<span class='it-chk-pill' style='color:#22C55E;border-color:rgba(34,197,94,0.45);"
                f"background:rgba(34,197,94,0.12);'>✓ {label}</span>"
            )
        return f"<span class='it-chk-pill' style='color:#94A3B8;background:#090D13;'>{label}</span>"

    v19_pills_html = (
        _pill(snap["cond_vwap_ok"], "VWAP")
        + _pill(snap["cond_mom"], "3M MOM")
        + _pill(snap["cond_zone"], f"ZONE {snap['active_zone']}" if snap["active_zone"] else "ZONE")
        + _pill(snap["cond_pre_atr"], "0.5A")
        + _pill(snap["cond_atr"], "1.5A")
    )
    if snap["early_warning_active"]:
        v19_warn_html = (
            f"<span class='it-warn-chip' style='color:#F59E0B;background:rgba(245,158,11,0.12);"
            f"border:1px solid rgba(245,158,11,0.42);'>▲ {html_lib.escape(str(snap['warning_dir']))}</span>"
        )
    else:
        v19_warn_html = (
            "<span class='it-warn-chip' style='color:#94A3B8;background:#090D13;"
            "border:1px solid #1E293B;'>NO EARLY WARNING</span>"
        )

    # SuperNova v3 Data (Bull/Bear Synced)
    sn_trend_txt, sn_trend_col = "STANDBY", "#CBD5E1"
    sn_radar_txt, sn_radar_col = sn["sys_msg"], sn["sys_col"]
    sn_conf_val = 0
    sn_oi_txt, sn_oi_col = "NEUTRAL (--%)", "#94A3B8"
    sn_flow_txt, sn_flow_col = "1.00 · NEUTRAL (50% / 50%)", "#FFFFFF"
    sn_flow_bull_pct = 50
    sn_pnl_txt, sn_pnl_col, sn_sl_sub = "₹0", "#F1F5F9", "No active pos"
    sn_insight, sn_insight_col = "Market choppy — wait for clear trend alignment.", "#CBD5E1"

    if d:
        if d.get("is_initializing"):
            sn_trend_txt, sn_trend_col = "WARMUP...", "#F59E0B"
        else:
            sn_radar_txt, sn_radar_col = d["raw_sig"], d["raw_col"]
            sn_conf_val = int(d.get("conf", 0))

            # OI Flow %
            oi_lbl = str(d.get("oi_interp", "NEUTRAL")).replace("🚀", "").replace("📈", "").replace("🚨", "").replace("📉", "").strip()
            live_oi_val = d.get("live_oi", 0) or 0
            oi_pct = float(d.get("oi_change_pct", 0.0) or 0.0)
            sn_oi_txt = f"{oi_lbl} ({oi_pct:+.2f}%)" if live_oi_val > 0 else f"{oi_lbl} (--%)"
            if "LONG BUILD" in oi_lbl or "SH COVER" in oi_lbl:
                sn_oi_col = "#22C55E"
            elif "SH BUILD" in oi_lbl or "LONG UNW" in oi_lbl:
                sn_oi_col = "#EF4444"
            else:
                sn_oi_col = "#CBD5E1"

            # Flow Bias (Exact SuperNova pcr_val sync: >=1.05 Bullish Green, <=0.95 Bearish Red, else Neutral White)
            sn_pcr = float(d.get("pcr", 1.0) or 1.0)
            sn_flow_bull_pct = max(0, min(100, int(round(((sn_pcr - 0.2) / 1.6) * 100.0))))
            sn_flow_bear_pct = 100 - sn_flow_bull_pct
            if sn_pcr >= 1.05:
                sn_flow_col = "#39FF14"
                sn_flow_state = "BULLISH"
            elif sn_pcr <= 0.95:
                sn_flow_col = "#FF3131"
                sn_flow_state = "BEARISH"
            else:
                sn_flow_col = "#FFFFFF"
                sn_flow_state = "NEUTRAL"
            sn_flow_txt = f"{sn_pcr:.2f} · {sn_flow_state} ({sn_flow_bull_pct}% / {sn_flow_bear_pct}%)"

            # Virtual PnL + SL
            sn_pnl_txt = f"{d['pnl']:+,.0f}" if d["pnl"] != 0 else "₹0"
            if d["pnl"] > 0:
                sn_pnl_txt = f"+₹{d['pnl']:,.0f}"
                sn_pnl_col = "#22C55E"
            elif d["pnl"] < 0:
                sn_pnl_txt = f"-₹{abs(d['pnl']):,.0f}"
                sn_pnl_col = "#EF4444"
            else:
                sn_pnl_txt = "₹0"
                sn_pnl_col = "#F1F5F9"
            sn_sl_sub = f"SL: {d['sl']:.1f} · {'TSL ON' if d.get('tsl') else 'ACTIVE'}" if d["pos"] != 0 else f"Conf: {sn_conf_val}%"

            if d["futures_trend"] == "LONG BIAS":
                sn_trend_txt, sn_trend_col = "GO LONG ↑", "#22C55E"
                sn_insight, sn_insight_col = (
                    ("Momentum diverging — prepare to trail SL.", "#F59E0B")
                    if "EARLY" in d["delta_flip"]
                    else ("Strong buyers in control — hold dips.", "#22C55E")
                )
            elif d["futures_trend"] == "SHORT BIAS":
                sn_trend_txt, sn_trend_col = "GO SHORT ↓", "#EF4444"
                sn_insight, sn_insight_col = (
                    ("Momentum diverging — prepare to trail SL.", "#F59E0B")
                    if "EARLY" in d["delta_flip"]
                    else ("Heavy sellers pushing down — sell rises.", "#EF4444")
                )
            else:
                sn_trend_txt, sn_trend_col = "HOLD / WAIT", "#F1F5F9"
                if "EARLY" in d["delta_flip"]:
                    sn_insight, sn_insight_col = "Smart flow reversing — stay alert.", "#F59E0B"
                elif d["squeeze"]:
                    sn_insight, sn_insight_col = "Volatility squeeze active — big move preparing.", "#F59E0B"

            if d["trap"]:
                sn_insight, sn_insight_col = "Fake order book detected — trap avoided.", "#EF4444"
    elif sn["system_live"]:
        sn_trend_txt, sn_trend_col = "WAITING TICKS", "#94A3B8"

    # Master Confluence Banner
    conf_txt, conf_col, conf_bg, conf_bdr = compute_confluence(snap, sn, d)

    # =========================================================
    # UNIFIED HERO CARD (ALL CRITICAL INFO IN ONE CLEAN BOX)
    # =========================================================
    st.markdown(
        f"""<div class="it-card">
<div class="it-conf-banner" style="color:{conf_col};background:{conf_bg};border-color:{conf_bdr};">
<span>{html_lib.escape(conf_txt)}</span>
<span style="font-size:11px;font-family:'JetBrains Mono',monospace;opacity:0.9;flex-shrink:0;white-space:nowrap;">2-ENGINE SYNC</span>
</div>
<div class="it-metrics-grid">
<div class="it-metric-cell">
<div class="it-m-lbl">LTP</div>
<div class="it-m-val" style="color:{ltp_col};">{ltp_txt}</div>
<div class="it-m-sub" style="color:{ltp_col};">{html_lib.escape(ltp_sub)}</div>
</div>
<div class="it-metric-cell">
<div class="it-m-lbl">VWAP</div>
<div class="it-m-val" style="color:#F1F5F9;">{vwap_txt}</div>
<div class="it-m-sub">{html_lib.escape(z_sub)}</div>
</div>
<div class="it-metric-cell">
<div class="it-m-lbl">BASIS</div>
<div class="it-m-val" style="color:{basis_col};">{basis_txt}</div>
<div class="it-m-sub">MCX vs Implied</div>
</div>
<div class="it-metric-cell">
<div class="it-m-lbl">COMEX NG</div>
<div class="it-m-val" style="color:{sn['global_col']};">{html_lib.escape(gl_txt)}</div>
<div class="it-m-sub">Global Benchmark</div>
</div>
<div class="it-metric-cell">
<div class="it-m-lbl">VIRTUAL PnL</div>
<div class="it-m-val" style="color:{sn_pnl_col};">{html_lib.escape(sn_pnl_txt)}</div>
<div class="it-m-sub">{html_lib.escape(sn_sl_sub)}</div>
</div>
</div>
<div class="it-section-title">
<span>DUAL FLOW &amp; MARKET MOMENTUM</span>
<span style="font-family:'JetBrains Mono',monospace;color:#CBD5E1;">ATR 0.8 · ZONE ±1.5</span>
</div>
<div class="it-flow-group">
<div>
<div class="it-flow-row-hdr" style="color:{v19_flow_col};">
<span>V19 FLOW</span>
<span>{html_lib.escape(v19_flow_txt)}</span>
</div>
<div class="it-flow-track">
<div class="it-flow-fill" style="width:{v19_bull_pct}%;"></div>
</div>
</div>
<div>
<div class="it-flow-row-hdr" style="color:{sn_flow_col};">
<span>FLOW BIAS</span>
<span>{html_lib.escape(sn_flow_txt)}</span>
</div>
<div class="it-flow-track">
<div class="it-flow-fill" style="width:{sn_flow_bull_pct}%;"></div>
</div>
</div>
</div>
<div class="it-pills-bar">
<div class="it-pill-wrap">{v19_pills_html}</div>
{v19_warn_html}
</div>
<div class="it-signal-strip">
<div class="it-sig-col">
<div class="it-sig-main" style="color:{snap['raw_col']};">
<span style="color:#94A3B8;font-size:13px;font-weight:700;">V19:</span> {html_lib.escape(str(snap['raw_sig']))}
</div>
<div class="it-sig-sub">OI FLOW: <span style="color:{sn_oi_col};font-weight:700;">{html_lib.escape(sn_oi_txt)}</span></div>
</div>
<div class="it-sig-col it-sig-col-right">
<div class="it-sig-main" style="color:{sn_trend_col};">
<span style="color:#94A3B8;font-size:13px;font-weight:700;">SN v3:</span> {html_lib.escape(sn_trend_txt)}
</div>
<div class="it-sig-sub">RADAR: <span style="color:{sn_radar_col};font-weight:700;">{html_lib.escape(str(sn_radar_txt))}</span></div>
</div>
</div>
</div>""",
        unsafe_allow_html=True,
    )

    # =========================================================
    # MINIMAL UNDERLINE TABS (ALL SECONDARY DETAILS ORGANIZED)
    # =========================================================
    tab_depth, tab_pivots, tab_acc, tab_macro, tab_logs = st.tabs(["DEPTH", "PIVOTS", "ACCURACY", "WEATHER & MACRO", "LOGS"])

    with tab_depth:
        if d and not d.get("is_initializing"):
            def _to_lots(qty):
                q = int(qty or 0)
                return q // NG_LOT_SIZE if (q >= NG_LOT_SIZE and q % NG_LOT_SIZE == 0) else q

            bids = d.get("bids") or []
            asks = d.get("asks") or []
            tot_b = sum(_to_lots(b.get("quantity", 0)) for b in bids[:5])
            tot_a = sum(_to_lots(a.get("quantity", 0)) for a in asks[:5])
            max_q = max([_to_lots(b.get("quantity", 0)) for b in bids[:5]] + [_to_lots(a.get("quantity", 0)) for a in asks[:5]] + [1])
            b_pct = int(round((tot_b / max(1, tot_b + tot_a)) * 100))
            a_pct = 100 - b_pct
            best_b = (bids[0]["price"] / 100.0) if bids else 0.0
            best_a = (asks[0]["price"] / 100.0) if asks else 0.0
            spread = max(0.0, best_a - best_b) if (best_a > 0 and best_b > 0) else 0.0

            depth_rows = ""
            for i in range(5):
                bq = _to_lots(bids[i]["quantity"]) if i < len(bids) else 0
                bp = bids[i]["price"] / 100.0 if i < len(bids) else 0.0
                ap = asks[i]["price"] / 100.0 if i < len(asks) else 0.0
                aq = _to_lots(asks[i]["quantity"]) if i < len(asks) else 0
                bw = int(round((bq / max_q) * 100))
                aw = int(round((aq / max_q) * 100))
                depth_rows += (
                    f"<tr>"
                    f"<td style='color:#F1F5F9;text-align:left;'>{bq:,}</td>"
                    f"<td style='color:#22C55E;text-align:right;background:linear-gradient(to left, rgba(34,197,94,0.28) {bw}%, transparent {bw}%);'>{bp:.1f}</td>"
                    f"<td style='color:#EF4444;text-align:left;background:linear-gradient(to right, rgba(239,68,68,0.28) {aw}%, transparent {aw}%);'>{ap:.1f}</td>"
                    f"<td style='color:#F1F5F9;text-align:right;'>{aq:,}</td>"
                    f"</tr>"
                )

            base = d["base_strike"]
            va_txt = f"{d['vah']:.1f} / {d['val']:.1f}" if d["vah"] > 0 else "--"
            st.markdown(
                f"""
                <div class="it-depth-layout">
                    <div class="it-card">
                        <div class="it-panel-hdr">
                            <span>5-LEVEL MARKET DEPTH (MCX)</span>
                            <span style="font-family:'JetBrains Mono',monospace;color:#CBD5E1;">SPREAD: {spread:.1f}</span>
                        </div>
                        <table class="it-depth-tbl">
                            <tr>
                                <th style="text-align:left;">B.QTY</th>
                                <th style="text-align:right;color:#22C55E;">BID</th>
                                <th style="text-align:left;color:#EF4444;">ASK</th>
                                <th style="text-align:right;">S.QTY</th>
                            </tr>
                            {depth_rows}
                        </table>
                        <div class="it-depth-foot">
                            <span style="color:#22C55E;">TOTAL BID: {tot_b:,} ({b_pct}%)</span>
                            <span style="color:#EF4444;">TOTAL ASK: {tot_a:,} ({a_pct}%)</span>
                        </div>
                    </div>
                    <div class="it-card" style="display:flex;flex-direction:column;justify-content:space-between;">
                        <div>
                            <div class="it-panel-hdr">
                                <span style="color:{d['t_col']};">{d['trend_t']}</span>
                                <span style="font-family:'JetBrains Mono',monospace;color:#CBD5E1;">ATR {d.get('atr', 0.0):.2f}</span>
                            </div>
                            <div style="font-family:'JetBrains Mono',monospace;font-size:13px;line-height:1.85;color:#CBD5E1;">
                                Resistance / Support: <b style="color:#F1F5F9;">{base+5} / {base-5}</b><br>
                                Value Area (H/L): <b style="color:#F1F5F9;">{va_txt}</b><br>
                                Point of Control: <b style="color:#F1F5F9;">{d.get('poc_price', 0.0):.1f}</b><br>
                                Delta Status: <b style="color:#F1F5F9;">{html_lib.escape(str(d.get('delta_flip', '')))}</b>
                            </div>
                        </div>
                        <div style="margin-top:12px;padding-top:10px;border-top:1px solid #1E293B;">
                            <div style="color:{sn_insight_col};font-size:13.5px;font-weight:700;">{html_lib.escape(sn_insight)}</div>
                            <div style="color:#94A3B8;font-family:'JetBrains Mono',monospace;font-size:11.5px;margin-top:4px;">{html_lib.escape(str(d.get('reason', 'flat')))}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            wait_msg = (
                "Engine connected — waiting for live MCX market ticks (9:00 AM – 11:30 PM IST)..."
                if sn["system_live"]
                else "Upar contract select karke <b>▶ START ENGINE</b> dabayein (Live 5-Level Order Book aur Insight yahin dikhega)."
            )
            st.markdown(
                f"<div class='it-card' style='text-align:center;color:#94A3B8;padding:24px;font-size:13.5px;'>{wait_msg}</div>",
                unsafe_allow_html=True,
            )

    with tab_pivots:
        v19_lvls = snap["all_levels"]
        sn_lvls = sn["all_levels"]
        if not v19_lvls and sn_lvls.get("PIV", 0.0) <= 0:
            st.markdown(
                "<div class='it-card' style='text-align:center;color:#94A3B8;padding:22px;font-size:13.5px;'>Upar <b>▶ START ENGINE</b> dabane ke baad V19 Auto-Matrix aur Daily Pivot levels load honge.</div>",
                unsafe_allow_html=True,
            )
        else:
            if v19_lvls:
                items_html = []
                for lvl, val in v19_lvls.items():
                    if ltp_val > 0:
                        diff = abs(ltp_val - val)
                        near = diff < snap["zone_buffer"]
                        col = "#22C55E" if near else "#F1F5F9"
                        bdr = "border-color:#22C55E;background:rgba(34,197,94,0.10);" if near else ""
                        val_s = f"{val:.1f} ({diff:.1f})"
                    else:
                        col, bdr, val_s = "#F1F5F9", "", f"{val:.1f}"
                    items_html.append(
                        f"<div class='it-matrix-item' style='{bdr}'><span style='color:#94A3B8;font-weight:700;'>{lvl}</span><span style='color:{col};'>{val_s}</span></div>"
                    )
                st.markdown(
                    f"""
                    <div class="it-card" style="margin-bottom:8px;">
                        <div class="it-panel-hdr">
                            <span>V19 AUTO-MATRIX LEVELS</span>
                            <span style="font-family:'JetBrains Mono',monospace;color:#22C55E;">ZONE ±{snap['zone_buffer']}</span>
                        </div>
                        <div class="it-matrix-grid">{''.join(items_html)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            if sn_lvls.get("PIV", 0.0) > 0:
                sn_items = []
                for lvl in ["R3", "R2", "R1", "PIV", "S1", "S2", "S3"]:
                    val = sn_lvls.get(lvl, 0.0)
                    col = "#EF4444" if lvl.startswith("R") else ("#22C55E" if lvl.startswith("S") else "#F59E0B")
                    sn_items.append(
                        f"<div class='it-matrix-item'><span style='color:{col};font-weight:700;'>{lvl}</span><span style='color:#F1F5F9;'>{val:.1f}</span></div>"
                    )
                st.markdown(
                    f"""
                    <div class="it-card">
                        <div class="it-panel-hdr">
                            <span>SUPERNOVA v3 DAILY PIVOTS</span>
                            <span style="font-family:'JetBrains Mono',monospace;color:#22C55E;">ACTIVE</span>
                        </div>
                        <div class="it-matrix-grid">{''.join(sn_items)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with tab_acc:
        ana = trade_ledger.get_analytics()
        ov = ana["overall"]
        dy = ana["daily"]
        wk = ana["weekly"]
        mo = ana["monthly"]

        def _fmt_pnl(val: float):
            if val > 0:
                return f"+₹{val:,.0f}", "#22C55E"
            if val < 0:
                return f"-₹{abs(val):,.0f}", "#EF4444"
            return "₹0", "#F1F5F9"

        def _acc_col(pct: float, total: int):
            if total == 0:
                return "#94A3B8"
            if pct >= 55.0:
                return "#22C55E"
            if pct >= 45.0:
                return "#F59E0B"
            return "#EF4444"

        ov_acc_col = _acc_col(ov["accuracy"], ov["total"])
        ov_pnl_txt, ov_pnl_col = _fmt_pnl(ov["pnl"])
        dy_pnl_txt, dy_pnl_col = _fmt_pnl(dy["pnl"])
        wk_pnl_txt, wk_pnl_col = _fmt_pnl(wk["pnl"])
        mo_pnl_txt, mo_pnl_col = _fmt_pnl(mo["pnl"])
        dy_acc_col = _acc_col(dy["accuracy"], dy["total"])
        wk_acc_col = _acc_col(wk["accuracy"], wk["total"])
        mo_acc_col = _acc_col(mo["accuracy"], mo["total"])
        sync_col = "#22C55E" if ana["sync_mode"] != "LOCAL CSV" else "#F59E0B"
        sync_bg = "rgba(34,197,94,0.12)" if ana["sync_mode"] != "LOCAL CSV" else "rgba(245,158,11,0.12)"
        sync_bdr = "rgba(34,197,94,0.40)" if ana["sync_mode"] != "LOCAL CSV" else "rgba(245,158,11,0.40)"

        st.markdown(
            f"""<div class="it-acc-top">
<div class="it-card">
<div class="it-panel-hdr">
<span>ACCURACY METER</span>
<span class="it-sync-pill" style="color:{sync_col};background:{sync_bg};border:1px solid {sync_bdr};">● {html_lib.escape(ana['sync_mode'])}</span>
</div>
<div class="it-meter-val" style="color:{ov_acc_col};">{ov['accuracy']:.1f}%</div>
<div class="it-meter-track">
<div class="it-meter-fill" style="width:{min(100.0, max(0.0, ov['accuracy'])):.1f}%;background:{ov_acc_col};"></div>
</div>
<div class="it-meter-stats">
<div><div style="font-size:10px;color:#94A3B8;">NET PnL</div><div style="font-size:13.5px;font-weight:700;color:{ov_pnl_col};">{ov_pnl_txt}</div></div>
<div><div style="font-size:10px;color:#94A3B8;">WIN / LOSS</div><div style="font-size:13.5px;font-weight:700;color:#F1F5F9;"><span style="color:#22C55E;">{ov['wins']}W</span> / <span style="color:#EF4444;">{ov['losses']}L</span></div></div>
<div><div style="font-size:10px;color:#94A3B8;">PROFIT FACTOR</div><div style="font-size:13.5px;font-weight:700;color:#F1F5F9;">{ov['profit_factor']:.2f}</div></div>
</div>
</div>
<div class="it-card">
<div class="it-panel-hdr">
<span>DAILY · WEEKLY · MONTHLY PERFORMANCE</span>
<span style="font-family:'JetBrains Mono',monospace;font-size:11px;color:#94A3B8;">{html_lib.escape(ana['sync_status'])}</span>
</div>
<div class="it-period-grid">
<div class="it-period-box">
<div class="it-period-lbl">DAILY (TODAY)</div>
<div class="it-period-pnl" style="color:{dy_pnl_col};">{dy_pnl_txt}</div>
<div class="it-period-acc" style="color:{dy_acc_col};">ACC: {dy['accuracy']:.1f}%</div>
<div class="it-period-sub">{dy['wins']}W · {dy['losses']}L · {dy['total']} Trades</div>
</div>
<div class="it-period-box">
<div class="it-period-lbl">WEEKLY (MON–SUN)</div>
<div class="it-period-pnl" style="color:{wk_pnl_col};">{wk_pnl_txt}</div>
<div class="it-period-acc" style="color:{wk_acc_col};">ACC: {wk['accuracy']:.1f}%</div>
<div class="it-period-sub">{wk['wins']}W · {wk['losses']}L · {wk['total']} Trades</div>
</div>
<div class="it-period-box">
<div class="it-period-lbl">MONTHLY (MTD)</div>
<div class="it-period-pnl" style="color:{mo_pnl_col};">{mo_pnl_txt}</div>
<div class="it-period-acc" style="color:{mo_acc_col};">ACC: {mo['accuracy']:.1f}%</div>
<div class="it-period-sub">{mo['wins']}W · {mo['losses']}L · {mo['total']} Trades</div>
</div>
</div>
</div>
</div>""",
            unsafe_allow_html=True,
        )

        recent_trades = ana["recent"]
        if recent_trades:
            t_rows = []
            for t in recent_trades:
                s_col = "#22C55E" if t["side"] == "BUY" else "#EF4444"
                p_txt, p_col = _fmt_pnl(t["pnl"])
                pts_txt = f"{t['points']:+.2f}"
                t_rows.append(
                    f"<tr>"
                    f"<td style='color:#94A3B8;'>{html_lib.escape(t['date'])} {html_lib.escape(t['exit_time'])}</td>"
                    f"<td style='color:{s_col};font-weight:700;'>{html_lib.escape(t['side'])}</td>"
                    f"<td style='color:#CBD5E1;'>{html_lib.escape(t['signal'][:22])}</td>"
                    f"<td style='color:#F1F5F9;'>{t['entry_price']:.1f}</td>"
                    f"<td style='color:#F1F5F9;'>{t['exit_price']:.1f}</td>"
                    f"<td style='color:{p_col};'>{pts_txt}</td>"
                    f"<td style='color:{p_col};font-weight:700;'>{p_txt}</td>"
                    f"<td style='color:#94A3B8;'>{html_lib.escape(t['exit_reason'])}</td>"
                    f"</tr>"
                )
            st.markdown(
                f"""<div class="it-card" style="margin-bottom:8px;">
<div class="it-panel-hdr">
<span>SAVED TRADE LEDGER (LAST 25 CLOSED TRADES)</span>
<span style="font-family:'JetBrains Mono',monospace;color:#CBD5E1;">TOTAL: {ov['total']}</span>
</div>
<div class="it-trade-tbl-wrap">
<table class="it-trade-tbl">
<tr><th>DATE / EXIT</th><th>SIDE</th><th>SIGNAL</th><th>ENTRY</th><th>EXIT</th><th>PTS</th><th>PnL</th><th>REASON</th></tr>
{''.join(t_rows)}
</table>
</div>
</div>""",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                "<div class='it-card' style='text-align:center;color:#94A3B8;padding:18px;font-size:13px;margin-bottom:8px;'>Abhi tak koi closed virtual trade record nahi hua hai. Jaise hi trade SL/TSL ya Signal Reverse par close hoga, yahan automatically save ho jayega.</div>",
                unsafe_allow_html=True,
            )

        ac1, ac2 = st.columns([1.2, 1.8], gap="small")
        with ac1:
            st.download_button(
                "⬇ Download Trade Ledger CSV",
                data=trade_ledger.to_csv_bytes(),
                file_name=LEDGER_FILE,
                mime="text/csv",
                use_container_width=True,
                key="dl_trade_ledger_csv",
            )
        with ac2:
            with st.expander("Restore / Merge Backup CSV"):
                up_csv = st.file_uploader(
                    "Upload NG_Trade_Ledger.csv",
                    type=["csv"],
                    key="upload_ledger_csv",
                    label_visibility="collapsed",
                )
                if up_csv is not None:
                    added_cnt = trade_ledger.import_csv_bytes(up_csv.getvalue())
                    if added_cnt > 0:
                        st.success(f"{added_cnt} historical trades restored & merged.")
                    else:
                        st.info("No new trades to merge (already up to date).")

    with tab_macro:
        st.markdown(
            f"""
            <div class="it-card" style="margin-bottom:8px;">
                <div class="it-panel-hdr">
                    <span>YAHOO NG LIVE HEADLINE ({snap['news_time']})</span>
                    <span style="color:{snap['news_color']};">{snap['news_impact']}</span>
                </div>
                <div style="font-size:13.5px;color:#F1F5F9;font-weight:600;">{html_lib.escape(snap['news_title'])}</div>
            </div>
            <div class="it-card">{sn['macro_html']}</div>
            """,
            unsafe_allow_html=True,
        )

    with tab_logs:
        log_lines = "\n".join(html_lib.escape(line) for line in snap["logs"]) if snap["logs"] else "No logs yet."
        st.markdown(f"<div class='it-log-box'>{log_lines}</div>", unsafe_allow_html=True)

        dl1, dl2 = st.columns(2, gap="small")
        j_path = (
            sn_engine.journal_path()
            if hasattr(sn_engine, "journal_path")
            else f"NG_Signal_Journal_{now_ist().strftime('%Y%m%d')}.csv"
        )
        f_path = (
            sn_engine.futures_log_path()
            if hasattr(sn_engine, "futures_log_path")
            else f"SuperNova_Futures_Log_{now_ist().strftime('%Y%m%d')}.csv"
        )
        with dl1:
            if os.path.exists(j_path):
                with open(j_path, "rb") as jf:
                    st.download_button(
                        "⬇ Signal Journal CSV",
                        data=jf.read(),
                        file_name=os.path.basename(j_path),
                        mime="text/csv",
                        use_container_width=True,
                        key="dl_journal_csv",
                    )
            else:
                st.caption("Signal Journal CSV: No signals logged today yet.")
        with dl2:
            if os.path.exists(f_path):
                with open(f_path, "rb") as ff:
                    st.download_button(
                        "⬇ Futures Log CSV",
                        data=ff.read(),
                        file_name=os.path.basename(f_path),
                        mime="text/csv",
                        use_container_width=True,
                        key="dl_futures_csv",
                    )
            else:
                st.caption("Futures Log CSV: No ticks logged today yet.")

    # SLIM INSTITUTIONAL FOOTER BAR
    lvls = sn["all_levels"]
    piv = lvls.get("PIV", 0.0)
    if piv <= 0:
        piv_txt = f"PIVOTS: {sn['pivot_error'] or 'STANDBY'}"[:50]
    elif ltp_val > 0 and ltp_val < lvls.get("S1", 0) and lvls.get("S2", 0) > 0:
        piv_txt = f"PIVOTS » S1:{lvls['S1']:.1f} · S2:{lvls['S2']:.1f} · S3:{lvls['S3']:.1f}"
    elif ltp_val > 0 and ltp_val > lvls.get("R1", 0) and lvls.get("R2", 0) > 0:
        piv_txt = f"PIVOTS » R3:{lvls['R3']:.1f} · R2:{lvls['R2']:.1f} · R1:{lvls['R1']:.1f}"
    else:
        piv_txt = f"PIVOTS » R1:{lvls['R1']:.1f} · PIV:{piv:.1f} · S1:{lvls['S1']:.1f}"

    if any_live and not (d and d.get("stale")):
        feed_html = "<span style='color:#22C55E;'>● FEED: MCX LIVE · 1s</span>"
    elif d and d.get("stale"):
        feed_html = "<span style='color:#EF4444;'>● FEED: STALE</span>"
    else:
        feed_html = "<span style='color:#94A3B8;'>● FEED: STANDBY</span>"

    voice_txt = "ACTIVE" if voice_enabled else "MUTED"
    voice_col = "#22C55E" if voice_enabled else "#94A3B8"

    st.markdown(
        f"""
        <div class="it-footer-bar">
            <span>{feed_html}</span>
            <span style="color:#CBD5E1;">{html_lib.escape(piv_txt)}</span>
            <span style="color:#94A3B8;">VOICE ALERTS: <b style="color:{voice_col};">{voice_txt}</b></span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if voice_enabled and snap["signal_seq"] > st.session_state["last_played_seq"]:
        st.session_state["last_played_seq"] = snap["signal_seq"]
        spoken_payload = json.dumps(snap["last_spoken_text"])
        components.html(
            f"""
            <script>
                if ('speechSynthesis' in window) {{
                    window.speechSynthesis.cancel();
                    const msg = new SpeechSynthesisUtterance({spoken_payload});
                    msg.rate = 1.05;
                    window.speechSynthesis.speak(msg);
                }}
            </script>
            """,
            height=0,
        )


render_single_frame_cockpit()
