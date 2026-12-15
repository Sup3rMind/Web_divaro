import csv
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
# 1. PAGE CONFIG & COMPACT DUAL-HUD CSS
# =========================================================
st.set_page_config(
    page_title="V19 NG + SuperNova v3 Dual HUD",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        .stApp { background-color: #020202; color: #FFFFFF; }
        .block-container {
            padding-top: 0.7rem !important;
            padding-bottom: 0.7rem !important;
            padding-left: 0.9rem !important;
            padding-right: 0.9rem !important;
            max-width: 100% !important;
        }
        /* --- LEFT: V19 COMPACT STYLES --- */
        .v19-header {
            background-color: #00FFFF; color: #000000; padding: 4px 10px;
            font-family: 'Arial Black', sans-serif; font-size: 11px;
            letter-spacing: 0.4px; border-radius: 3px; margin-bottom: 6px;
            display: flex; justify-content: space-between; align-items: center;
        }
        .v19-price-hub {
            background-color: #000000; border: 1px solid #00FFFF;
            border-radius: 5px; padding: 6px 8px; text-align: center; margin-bottom: 6px;
        }
        .v19-ltp {
            font-family: Arial, sans-serif; font-size: 28px; font-weight: 800;
            color: #00FFFF; line-height: 1.05;
        }
        .v19-vwap {
            font-family: Consolas, monospace; font-size: 12px; font-weight: bold;
            color: #FFD700; margin-top: 2px;
        }
        .v19-warn {
            background-color: #111111; padding: 4px; border-radius: 4px;
            text-align: center; font-family: Arial, sans-serif; font-size: 10px;
            font-weight: bold; margin: 5px 0;
        }
        .v19-chk-grid {
            display: grid; grid-template-columns: 1fr 1fr; gap: 4px;
            background-color: #080808; padding: 6px 8px; border-radius: 5px;
            font-family: Consolas, monospace; font-size: 10px; margin-bottom: 6px;
            border: 1px solid #1c1c1c;
        }
        .v19-sig-hub {
            background-color: #000000; border-width: 1.5px; border-style: solid;
            border-radius: 5px; padding: 10px 6px; text-align: center;
            font-family: Arial, sans-serif; font-size: 14px; font-weight: 800;
            margin-top: 4px;
        }
        .v19-matrix-row {
            display: flex; justify-content: space-between; align-items: center;
            background-color: #070707; border: 1px solid #222222;
            padding: 3px 8px; margin-bottom: 3px; border-radius: 3px;
            font-family: Consolas, monospace; font-size: 11px;
        }
        .v19-news-card {
            background-color: #101015; border: 1px solid #444499;
            border-radius: 5px; padding: 7px; margin-bottom: 6px;
        }
        /* --- RIGHT: SUPERNOVA V3 COMPACT STYLES --- */
        .sn-header {
            background-color: #101820; border: 1px solid #00FFFF; color: #00FFFF;
            padding: 4px 10px; font-family: Consolas, monospace; font-size: 11px;
            font-weight: bold; border-radius: 3px; margin-bottom: 6px;
            display: flex; justify-content: space-between; align-items: center;
        }
        .sn-hud-grid {
            display: grid; grid-template-columns: repeat(5, 1fr); gap: 4px;
            background-color: #050508; border: 1px solid #00FFFF;
            border-radius: 5px; padding: 5px 4px; margin-bottom: 6px;
            text-align: center; font-family: Consolas, monospace;
        }
        .sn-blk-title { font-size: 9px; color: #777777; font-weight: bold; }
        .sn-blk-val { font-size: 13px; font-weight: 800; line-height: 1.2; margin: 1px 0; }
        .sn-blk-sub { font-size: 9px; font-weight: bold; line-height: 1.1; }
        .sn-panel {
            background-color: #0A0A0C; border: 1px solid #333333;
            border-radius: 5px; padding: 7px; font-family: Consolas, monospace;
            font-size: 11px; color: #FFFFFF;
        }
        .sn-bottom-bar {
            background-color: #111111; border: 1px solid #222222;
            border-radius: 4px; padding: 4px 8px; margin-top: 6px;
            display: flex; justify-content: space-between; align-items: center;
            gap: 8px; font-family: Consolas, monospace; font-size: 10px;
            flex-wrap: wrap;
        }
        .sn-depth-tbl {
            width: 100%; border-collapse: collapse; font-size: 10px; text-align: center;
        }
        .sn-depth-tbl th { color: #888888; border-bottom: 1px solid #222; padding: 2px; }
        .sn-depth-tbl td { padding: 1px 2px; }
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


def now_ist() -> datetime.datetime:
    return datetime.datetime.now(IST)


def get_secret(key: str, default: str = "") -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.environ.get(key, default).strip()


def log_sn_error(context_name: str):
    try:
        with open("SuperNova_Crash_Log.txt", "a") as f:
            f.write(f"[{now_ist()}] CRASH IN: {context_name}\n")
            traceback.print_exc(file=f)
            f.write("=" * 60 + "\n")
    except Exception:
        pass


# =========================================================
# 3. ENGINE 1: V19 MCX NG CALIBRATED ENGINE (LEFT PANEL)
# =========================================================
class NGEngineV19:
    def __init__(self):
        self.lock = threading.RLock()

        self.smartApi = None
        self.sws = None
        self.jwt_token = None
        self.feed_token = None
        self.ng_dynamic_token = None
        self.ng_symbol = "LOADING..."

        self.current_ltp = 0.0
        self.vwap = 0.0

        # --- NG SPECIFIC CALIBRATION (EXACT) ---
        self.atr_buffer = 0.8
        self.zone_buffer = 1.5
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

        self.raw_sig = "FETCHING DATA..."
        self.raw_col = "#555555"
        self.cond_vwap_ok = False
        self.cond_mom = False
        self.cond_zone = False
        self.cond_pre_atr = False
        self.cond_atr = False

        self.all_levels = {}
        self.system_live = False
        self.is_connecting = False
        self.logs = []

        self.signal_seq = 0
        self.last_spoken_text = ""

        self.news_title = "Fetching latest NG updates..."
        self.news_impact = "WAIT"
        self.news_color = "#888888"
        self.news_time = "--:--:--"

        self.write_log("V19 NG Web Engine Initializing...")
        threading.Thread(target=self.fetch_and_init_bg, daemon=True).start()
        threading.Thread(target=self.live_news_scheduler, daemon=True).start()

    def write_log(self, message: str):
        t = now_ist().strftime("%H:%M:%S")
        with self.lock:
            self.logs.insert(0, f"[{t}] {message}")
            if len(self.logs) > 100:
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
                            impact, color = "[+] BULLISH INVENTORY", "#00FFFF"
                        else:
                            impact, color = "[-] BEARISH INVENTORY", "#00FFFF"
                    else:
                        if b_score > br_score:
                            impact, color = "[+] BULLISH", "#39FF14"
                        elif br_score > b_score:
                            impact, color = "[-] BEARISH", "#FF3131"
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

    def fetch_and_init_bg(self):
        try:
            self.write_log("Fetching MCX NG Contracts...")
            url = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as response:
                scrip_data = json.loads(response.read().decode("utf-8"))

            ng_contracts = [
                item for item in scrip_data
                if item.get("exch_seg") == "MCX"
                and item.get("name") == "NATURALGAS"
                and item.get("instrumenttype") == "FUTCOM"
            ]

            today_start = now_ist().replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)

            def parse_date(date_str: str) -> datetime.datetime:
                try:
                    return datetime.datetime.strptime(date_str, "%d%b%Y")
                except Exception:
                    return today_start + datetime.timedelta(days=365)

            active_contracts = [
                c for c in ng_contracts if parse_date(c.get("expiry", "")) >= today_start
            ]
            target_list = active_contracts if active_contracts else ng_contracts
            target_list.sort(key=lambda x: parse_date(x.get("expiry", "")))

            if target_list:
                with self.lock:
                    self.ng_dynamic_token = str(target_list[0]["token"])
                    self.ng_symbol = str(target_list[0].get("symbol", "NATURALGAS"))
                self.write_log(f"Active NG Token Set: {self.ng_dynamic_token} ({self.ng_symbol})")
            else:
                self.write_log("Token Fetch Error: No MCX NATURALGAS contract found.")
        except Exception as e:
            self.write_log(f"Token Fetch Error: {e}")

    def activate_system(self, api_key: str, client_code: str, password: str, totp_secret: str):
        with self.lock:
            if self.is_connecting or self.system_live:
                return
            if not self.ng_dynamic_token:
                self.write_log("Token not ready yet. Wait.")
                return
            missing = [
                name for name, val in [
                    ("API_KEY", api_key),
                    ("CLIENT_CODE", client_code),
                    ("PASSWORD", password),
                    ("TOTP_SECRET", totp_secret),
                ]
                if not val
            ]
            if missing:
                self.write_log(f"Missing credentials: {', '.join(missing)}")
                return
            self.is_connecting = True

        threading.Thread(
            target=self.system_init_thread,
            args=(api_key, client_code, password, totp_secret),
            daemon=True,
        ).start()

    def stop_system(self):
        with self.lock:
            self.system_live = False
            self.is_connecting = False
            self.raw_sig = "SYSTEM STOPPED"
            self.raw_col = "#888888"
            sws_ref = self.sws
            self.sws = None
        if sws_ref is not None:
            try:
                sws_ref.close_connection()
            except Exception:
                pass
        self.write_log("V19 NG Engine Stopped.")

    def system_init_thread(self, api_key: str, client_code: str, password: str, totp_secret: str):
        try:
            self.write_log("Authenticating Angel One SmartAPI...")
            self.smartApi = SmartConnect(api_key=api_key)
            clean_secret = totp_secret.replace(" ", "").strip().upper()
            totp = pyotp.TOTP(clean_secret).now()
            data = self.smartApi.generateSession(client_code, password, totp)

            if not data or data.get("status") is False:
                err_msg = data.get("message", "Login Failed") if isinstance(data, dict) else "Login Failed"
                self.write_log(f"Login Failed: {err_msg}")
                with self.lock:
                    self.is_connecting = False
                return

            self.jwt_token = data["data"]["jwtToken"]
            self.feed_token = self.smartApi.getfeedToken()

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
                hist_data = self.smartApi.getCandleData(historic_param)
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
                    self.write_log(f"Matrix Ready: H:{y_high} L:{y_low} C:{y_close}")
                else:
                    raise ValueError("No Historic Data")
            except Exception:
                self.write_log("Matrix API Error, using defaults.")
                with self.lock:
                    self.all_levels = {"PIV": 250.0, "R1": 255.0, "S1": 245.0}

            with self.lock:
                self.system_live = True
                self.is_connecting = False
                self.raw_sig = "TRACKING TREND"
                self.raw_col = "#555555"

            threading.Thread(
                target=self.start_ws,
                args=(api_key, client_code),
                daemon=True,
            ).start()
            self.write_log("V19 NG Engine Live.")

        except Exception as e:
            self.write_log(f"Init Error: {e}")
            with self.lock:
                self.is_connecting = False
                self.system_live = False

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

            raw_sig, raw_col = "TRACKING TREND", "#555555"
            if cond_zone and cond_atr and cond_mom:
                if signal_dir == "BUY" and cond_vwap_buy:
                    raw_sig, raw_col = f"BUY CONFIRMED ({self.active_zone})", "#39FF14"
                elif signal_dir == "SELL" and cond_vwap_sell:
                    raw_sig, raw_col = f"SELL CONFIRMED ({self.active_zone})", "#FF3131"
            elif cond_zone and cond_pre_atr and self.early_warning_active:
                if signal_dir == "BUY":
                    raw_sig, raw_col = f"PRE-BUY EDGE ({self.active_zone})", "#00FFFF"
                elif signal_dir == "SELL":
                    raw_sig, raw_col = f"PRE-SELL EDGE ({self.active_zone})", "#FFA500"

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

    def start_ws(self, api_key: str, client_code: str):
        while self.system_live:
            try:
                sws = SmartWebSocketV2(self.jwt_token, api_key, client_code, self.feed_token)
                with self.lock:
                    self.sws = sws

                def on_data(wsapp, msg):
                    if isinstance(msg, dict) and "last_traded_price" in msg:
                        ltp = float(msg["last_traded_price"]) / 100.0
                        tbq = float(msg.get("total_buy_quantity", 0) or 0)
                        tsq = float(msg.get("total_sell_quantity", 0) or 0)
                        avg_price = float(msg.get("average_traded_price", 0) or 0) / 100.0
                        self.update_v19_logic(ltp, avg_price, tbq, tsq)

                def on_open(wsapp):
                    sws.subscribe("v19_ng", 3, [{"exchangeType": 5, "tokens": [self.ng_dynamic_token]}])

                def on_error(wsapp, error):
                    if self.system_live:
                        self.write_log(f"WS Reconnecting: {error}")

                def on_close(wsapp):
                    pass

                sws.on_open = on_open
                sws.on_data = on_data
                sws.on_error = on_error
                sws.on_close = on_close
                sws.connect()
            except Exception:
                if self.system_live:
                    time.sleep(2)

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
# 4. ENGINE 2: SUPERNOVA V3 ENGINE (RIGHT PANEL — EXACT)
# =========================================================
class SuperNovaV3Engine:
    def __init__(self):
        self.ui_lock = threading.RLock()
        self.smartApi = None
        self.jwt_token = None
        self.feed_token = None
        self.DYNAMIC_TOKEN = None
        self.expiry_date = None
        self.running = True

        self.api_key = get_secret("API_KEY")
        self.client_code = get_secret("CLIENT_CODE")
        self.password = get_secret("PASSWORD")
        self.totp_secret = get_secret("TOTP_SECRET")
        self.eia_api_key = get_secret("EIA_API_KEY")

        self.sws = None
        self.ws_thread = None
        self.init_lock = threading.Lock()

        # --- TIER 1 UPGRADES (EXACT) ---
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
        self.usdinr = None
        self.usdinr_ts = 0.0
        self.news_buckets = {}
        self.journal_seq = 0
        self.pending_signals = []
        self.journal_lock = threading.RLock()
        self.tick_event = threading.Event()

        # --- PIVOT / SIGNAL v2 state (EXACT) ---
        self.contracts_list = []
        self.symbol_by_token = {}
        self.trade_symbol = None
        self.selected_label = ""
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

        self.tick_lock = threading.Lock()
        self.live_market_state = {}
        self.accumulated_vol = 0

        self.current_ltp = 0.0
        self.vwap = 0.0
        self.tick_history = []
        self.real_data_received = False

        self.virtual_pos = 0
        self.entry_price = 0.0
        self.live_pnl = 0.0

        self.sl_price = 0.0
        self.peak_price = 0.0
        self.tsl_active = False

        self.atr_buffer = 0.8
        self.zone_buffer = 1.5

        self.pcr_val = 1.0
        self.cvd_history = []

        self.futures_trend = "WAITING"
        self.oi_interpretation = "NEUTRAL"
        self.last_oi = 0

        self.delta_flip_status = "TRACKING"
        self.delta_flip_time = 0.0

        self.live_ticks = 0
        self.signal_start_time = time.time()
        self.last_active_signal = "HOLD"
        self.trap_detected = False
        self.macro_score = 0.0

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

        self.system_live = False
        self.is_connecting = False

        # UI State Snapshot Fields
        self.ui_sys_msg = "INIT..."
        self.ui_sys_col = "#555555"
        self.ui_global_txt = "GL: INIT..."
        self.ui_global_col = "#555555"
        self.ui_news_txt = "Fetch News..."
        self.ui_news_col = "#FFFFFF"
        self.ui_macro_html = "<div style='text-align:center;color:#555;padding:12px;'>Fetching Macro Feeds & Official EIA Data...</div>"
        self.ui_data = None

        threading.Thread(target=self.data_logger_worker, daemon=True).start()
        threading.Thread(target=self.fetch_contracts_bg, daemon=True).start()
        threading.Thread(target=self.macro_and_news_scheduler, daemon=True).start()
        threading.Thread(target=self.fetch_sector_trend_thread, daemon=True).start()
        threading.Thread(target=self.tick_processor_worker, daemon=True).start()
        threading.Thread(target=self.watchdog_worker, daemon=True).start()
        threading.Thread(target=self.signal_journal_worker, daemon=True).start()

    def set_eia_key(self, key: str):
        if key and key != self.eia_api_key:
            self.eia_api_key = key

    def _emit_sys(self, text: str, color: str):
        with self.ui_lock:
            self.ui_sys_msg = text
            self.ui_sys_col = color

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
                        self._emit_sys("DATA STALE ⚠️", "#FF3131")
                    if now - self.last_reconnect_ts > 30:
                        self.last_reconnect_ts = now
                        threading.Thread(target=self._bg_reconnect, daemon=True).start()
                elif self.data_stale and self.last_tick_ts and (now - self.last_tick_ts) <= 10:
                    self.data_stale = False
                    self._emit_sys("TRACK TREND", "#555555")
            except Exception:
                log_sn_error("Watchdog Worker")

    def start_trading_manual(self, token: str, label: str, api_key: str, client_code: str, password: str, totp_secret: str):
        if not token:
            return
        missing = [
            name for name, val in [
                ("API_KEY", api_key),
                ("CLIENT_CODE", client_code),
                ("PASSWORD", password),
                ("TOTP_SECRET", totp_secret),
            ]
            if not val
        ]
        if missing:
            self._emit_sys(f"MISSING {missing[0]}", "#FF3131")
            return

        with self.ui_lock:
            self.api_key = api_key
            self.client_code = client_code
            self.password = password
            self.totp_secret = totp_secret
            self.DYNAMIC_TOKEN = token
            self.selected_label = label
            self.trade_symbol = self.symbol_by_token.get(token)
            self.is_connecting = True
        self._emit_sys("CONNECTING...", "#FFA500")
        threading.Thread(target=self.system_init_thread, daemon=True).start()

    def stop_system(self):
        self.system_live = False
        self.is_connecting = False
        try:
            if self.sws:
                self.sws.close_connection()
        except Exception:
            log_sn_error("Stop WebSocket")
        self.sws = None
        self._emit_sys("STOPPED", "#888888")

    def reconnect_system(self):
        if not self.DYNAMIC_TOKEN:
            return
        self._emit_sys("HARD RESET...", "#FF3131")
        threading.Thread(target=self._bg_reconnect, daemon=True).start()

    def _bg_reconnect(self):
        try:
            self.system_live = False
            try:
                if self.sws:
                    self.sws.close_connection()
            except Exception:
                log_sn_error("Reconnect Close WS")
            self.sws = None
            with self.tick_lock:
                self.live_market_state.clear()
                self.accumulated_vol = 0
                self.real_data_received = False
                self.tick_history.clear()
                self.candles.clear()
                self.cvd_history.clear()
                self.last_client_ltp = 0.0
                self.cvd_tick_sign = 0
                self.data_stale = False
            time.sleep(0.5)
            threading.Thread(target=self.system_init_thread, daemon=True).start()
        except Exception:
            log_sn_error("Background Reconnect Thread")

    def data_logger_worker(self):
        filename = ""

        def open_for_today():
            nonlocal filename
            date_str = now_ist().strftime("%Y%m%d")
            new_name = f"SuperNova_Futures_Log_{date_str}.csv"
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
                try:
                    url = "https://api.open-meteo.com/v1/forecast?latitude=29.76&longitude=-95.36&daily=temperature_2m_mean&temperature_unit=fahrenheit&timezone=America%2FChicago"
                    res = requests.get(url, timeout=5)
                    if res.status_code == 200:
                        temps = res.json()["daily"]["temperature_2m_mean"]
                        t1_3 = sum(temps[0:3]) / 3
                        t4_7 = sum(temps[3:7]) / 4
                        base_temp = 65.0

                        def eval_temp(t):
                            dev = t - base_temp
                            if dev <= -3.0:
                                return f"BULLISH 🚀 [Cold: {t:.1f}°F]", "#39FF14"
                            elif dev >= 3.0:
                                return f"BEARISH 📉 [Warm: {t:.1f}°F]", "#FF3131"
                            else:
                                return f"NEUTRAL [Avg: {t:.1f}°F]", "#FFFFFF"

                        w1_impact, w1_col = eval_temp(t1_3)
                        w4_impact, w4_col = eval_temp(t4_7)
                    else:
                        w1_impact, w1_col = "NEUTRAL [NOAA: Offline]", "#FFFFFF"
                        w4_impact, w4_col = "NEUTRAL [NOAA: Offline]", "#FFFFFF"
                except Exception:
                    w1_impact, w1_col = "NEUTRAL [NOAA: Error]", "#FFFFFF"
                    w4_impact, w4_col = "NEUTRAL [NOAA: Error]", "#FFFFFF"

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
                                        f"<table width='100%' style='font-size:10px;border:none;line-height:1.3;'>"
                                        f"<tr><td style='color:#AAA;'>LATEST ({date_str})</td><td style='color:#39FF14;'>: <b>{diff_actual:+.1f} Bcf</b></td></tr>"
                                        f"<tr><td style='color:#AAA;'>TOTAL STOR</td><td style='color:#FFD700;'>: <b>{latest_val:,.0f} Bcf</b></td></tr>"
                                        f"</table>"
                                    )
                        else:
                            eia_html = f"<span style='color:#FF3131;'>EIA API Error: {response.status_code}</span>"
                    if not eia_html:
                        eia_html = "<span style='color:#666;'>EIA_API_KEY Secrets me add karein.</span>"
                except Exception:
                    log_sn_error("EIA Fetcher")
                    eia_html = "<span style='color:#FF3131;'>Failed to fetch live EIA API.</span>"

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
                top_tag, top_tag_col, top_title_raw = "[INFO]", "#FFD700", "NO HIGH-IMPACT MACRO TRIGGERS"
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
                        prefix, tag_txt, t_col = "<span style='color:#39FF14;font-weight:bold;'>[BULL]</span>", "[BULL]", "#39FF14"
                    elif score < 0:
                        prefix, tag_txt, t_col = "<span style='color:#FF3131;font-weight:bold;'>[BEAR]</span>", "[BEAR]", "#FF3131"
                    else:
                        prefix, tag_txt, t_col = "<span style='color:#FFD700;font-weight:bold;'>[INFO]</span>", "[INFO]", "#FFD700"

                    safe_t = html_lib.escape(t)
                    disp_t = safe_t[:44] + "..." if len(safe_t) > 44 else safe_t
                    news_list_html += f"» {prefix} <span style='color:#DDD;'>{disp_t}</span><br>"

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
                        f"<span style='color:#777'>{b}:</span><b style='color:#00FFFF'>{v}</b>"
                        for b, v in self.news_buckets.items() if v
                    )
                    or "<span style='color:#555'>no sector hit</span>"
                )

                if not news_list_html:
                    news_list_html = "» <span style='color:#555;'>No high-impact macro triggers found right now.</span>"

                macro_html = (
                    f"<table width='100%' style='border:none;font-size:10px;'>"
                    f"<tr>"
                    f"<td width='50%' valign='top' style='border-right:1px solid #333;padding-right:6px;'>"
                    f"  <span style='color:#00FFFF;font-weight:bold;'>☁️ 1-3D WEATHER:</span> "
                    f"  <span style='color:{w1_col};font-weight:bold;'>{w1_impact}</span><br>"
                    f"  <span style='color:#00FFFF;font-weight:bold;'>☁️ 4-7D OUTLOOK:</span> "
                    f"  <span style='color:{w4_col};font-weight:bold;'>{w4_impact}</span><br>"
                    f"  <span style='color:#555;font-size:9px;'>SECTOR HITS » </span>{buckets_html}<br><br>"
                    f"  <span style='color:#FFD700;font-weight:bold;'>🛢️ EIA OFFICIAL API DATA</span><br>"
                    f"  {eia_html}"
                    f"</td>"
                    f"<td width='50%' valign='top' style='padding-left:6px;'>"
                    f"  <span style='color:#00FFFF;font-weight:bold;'>📰 GLOBAL ENERGY LIVE FEEDS</span><br>"
                    f"  <div style='line-height:1.4;margin-top:4px;'>{news_list_html}</div>"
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

            now_date = now_ist().date()
            c_list = []

            for c in ng_contracts:
                expiry_str = c.get("expiry", "N/A")
                token = str(c.get("token", ""))
                try:
                    clean_exp = expiry_str.replace("-", "")
                    exp_date = (
                        datetime.datetime.strptime(clean_exp, "%d%b%y").date()
                        if len(clean_exp) == 7
                        else datetime.datetime.strptime(clean_exp, "%d%b%Y").date()
                    )
                    if exp_date < now_date:
                        continue
                    c_list.append((expiry_str, token, exp_date, c.get("symbol", "")))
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
                self._emit_sys("SELECT MONTH", "#00FFFF")
        except Exception:
            log_sn_error("Fetch Contracts Background")

    def system_init_thread(self):
        if not self.init_lock.acquire(blocking=False):
            return
        try:
            self.smartApi = SmartConnect(api_key=self.api_key)
            totp = pyotp.TOTP(self.totp_secret.replace(" ", "").strip().upper()).now()
            data = self.smartApi.generateSession(self.client_code, self.password, totp)
            if not data or data.get("status") is False:
                self._emit_sys("AUTH FAILED", "#FF3131")
                self.is_connecting = False
                return

            self.jwt_token = data["data"]["jwtToken"]
            self.feed_token = self.smartApi.getfeedToken()

            try:
                _parts = self.selected_label.strip().split()
                symbol = self.trade_symbol or (f"NATURALGAS{_parts[-1]}" if len(_parts) >= 2 else "")
                if not symbol:
                    raise ValueError("contract symbol not available yet")

                url = "https://apiconnect.angelone.in/rest/secure/angelbroking/order/v1/getLtpData"
                headers = {
                    "Authorization": f"Bearer {self.jwt_token}",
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

                def _apply_pivots(Y_HIGH, Y_LOW, Y_CLOSE, src):
                    pp = (Y_HIGH + Y_LOW + Y_CLOSE) / 3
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
                try:
                    hist_url = "https://apiconnect.angelone.in/rest/secure/angelbroking/historical/v1/getCandleData"
                    to_dt = now_ist()
                    from_dt = to_dt - datetime.timedelta(days=10)
                    h_payload = {
                        "exchange": "MCX",
                        "symboltoken": self.DYNAMIC_TOKEN,
                        "interval": "ONE_DAY",
                        "fromdate": from_dt.strftime("%Y-%m-%d %H:%M"),
                        "todate": to_dt.strftime("%Y-%m-%d %H:%M"),
                    }
                    h_res = requests.post(hist_url, headers=headers, json=h_payload, timeout=8)
                    if h_res.status_code == 200:
                        rows = h_res.json().get("data") or []
                        today_str = now_ist().strftime("%Y-%m-%d")
                        done = [r for r in rows if isinstance(r, list) and len(r) >= 5 and str(r[0])[:10] != today_str]
                        if done:
                            Y_HIGH, Y_LOW, Y_CLOSE = float(done[-1][2]), float(done[-1][3]), float(done[-1][4])
                            if Y_HIGH > 0 and Y_LOW > 0:
                                _apply_pivots(Y_HIGH, Y_LOW, Y_CLOSE, "prev session candle")
                                got = True
                        else:
                            self.pivot_error = "candle API: no completed day"
                    else:
                        self.pivot_error = f"candle API HTTP {h_res.status_code}"
                except Exception as e:
                    self.pivot_error = f"candle API failed: {type(e).__name__}"
                    log_sn_error("Pivot Candle Fetch")

                res = None
                if not got:
                    res = requests.post(url, headers=headers, json=payload, timeout=5)
                if not got and res is not None and res.status_code == 200:
                    r_data = res.json()
                    if r_data.get("status") and r_data.get("data"):
                        Y_HIGH = float(r_data["data"]["high"])
                        Y_LOW = float(r_data["data"]["low"])
                        Y_CLOSE = float(r_data["data"]["close"])
                        if Y_HIGH > 0 and Y_LOW > 0:
                            _apply_pivots(Y_HIGH, Y_LOW, Y_CLOSE, "today LTP fallback")
                            self.pivot_error = "intraday fallback used"

                if not self.pivots_ready:
                    self.pivot_error = self.pivot_error or "no OHLC received"
                    self._emit_sys("PIVOTS: NO DATA", "#FF3131")
                    if not self.pivot_retry_running:
                        threading.Thread(target=self.pivot_retry_worker, daemon=True).start()
            except Exception as e:
                log_sn_error("LTP Direct Backup Fetch")
                self.pivot_error = f"pivot fetch failed: {type(e).__name__}"
                self._emit_sys("PIVOTS: NO DATA", "#FF3131")

            self.system_live = True
            self.is_connecting = False
            if self.ws_thread is None or not self.ws_thread.is_alive():
                self.ws_thread = threading.Thread(target=self.start_ws, daemon=True)
                self.ws_thread.start()
            self._emit_sys("TRACK TREND", "#555555")
        except Exception:
            log_sn_error("System Init Thread")
            self.is_connecting = False
        finally:
            self.init_lock.release()

    def pivot_retry_worker(self):
        if self.pivot_retry_running:
            return
        self.pivot_retry_running = True
        try:
            for _ in range(10):
                if not self.running or not self.system_live or self.pivots_ready:
                    return
                time.sleep(60)
                if self.pivots_ready:
                    return
                self.system_init_thread()
                if self.pivots_ready:
                    self._emit_sys("TRACK TREND", "#555555")
                    return
        finally:
            self.pivot_retry_running = False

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
                            c = "#39FF14"
                        elif diff <= -0.010:
                            c = "#FF3131"
                        else:
                            c = "#FFD700"
                        with self.ui_lock:
                            self.ui_global_txt = f"GL: ${valid_closes[-1]:.3f}"
                            self.ui_global_col = c
                        self.update_basis(valid_closes[-1])
                        last_ok = time.time()
                    elif last_ok and time.time() - last_ok > 30:
                        with self.ui_lock:
                            self.ui_global_txt = "GL: NO DATA"
                            self.ui_global_col = "#FF3131"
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
        raw_sig, raw_col = "TRACKING TREND", "#555555"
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
                    raw_sig, raw_col = f"BUY ({self.active_zone})", "#39FF14"
                elif c_vwap_s and self.pcr_val <= 1.0 and is_falling and not self.trap_detected:
                    raw_sig, raw_col = f"SELL ({self.active_zone})", "#FF3131"
            elif c_atr and c_vwap_b and self.pcr_val > 1.2 and self.vwap_zscore > 0.8 and is_rising:
                raw_sig, raw_col = "MOMENTUM BUY", "#39FF14"
            elif c_atr and c_vwap_s and self.pcr_val < 0.8 and self.vwap_zscore < -0.8 and is_falling:
                raw_sig, raw_col = "MOMENTUM SELL", "#FF3131"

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
                    raw_sig, raw_col = f"WAIT · {self.signal_reason}", "#FFD700"

            if raw_sig != "TRACKING TREND" and raw_sig != self.last_logged_sig:
                self.last_logged_sig = raw_sig
                if actionable:
                    self.last_signal_ts = curr_time
                    self.log_signal(f"{raw_sig} [{self.confidence}%]", ltp)
                if "BUY" in raw_sig and self.virtual_pos <= 0:
                    if self.virtual_pos == -1:
                        self.live_pnl += (self.entry_price - ltp) * LOT_SIZE
                    self.virtual_pos, self.entry_price, self.peak_price, self.sl_price, self.tsl_active = (
                        1, ltp, ltp, ltp - 2.5, False
                    )
                elif "SELL" in raw_sig and self.virtual_pos >= 0:
                    if self.virtual_pos == 1:
                        self.live_pnl += (ltp - self.entry_price) * LOT_SIZE
                    self.virtual_pos, self.entry_price, self.peak_price, self.sl_price, self.tsl_active = (
                        -1, ltp, ltp, ltp + 2.5, False
                    )

            if self.virtual_pos == 1:
                self.live_pnl = (ltp - self.entry_price) * LOT_SIZE
                if ltp > self.peak_price:
                    self.peak_price = ltp
                    if self.peak_price >= self.entry_price + 2.0:
                        self.tsl_active, self.sl_price = True, max(self.sl_price, self.peak_price - 1.5)
                if ltp <= self.sl_price:
                    self.virtual_pos, self.live_pnl = 0, 0.0
            elif self.virtual_pos == -1:
                self.live_pnl = (self.entry_price - ltp) * LOT_SIZE
                if ltp < self.peak_price:
                    self.peak_price = ltp
                    if self.peak_price <= self.entry_price - 2.0:
                        self.tsl_active, self.sl_price = True, min(self.sl_price, self.peak_price + 1.5)
                if ltp >= self.sl_price:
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
                trend_t, t_col = "[TRAP AVOIDED]", "#FF003C"
            elif bull_prob > 60 and self.pcr_val >= 1.0:
                trend_t, t_col = "[BULLISH BIAS]", "#39FF14"
            elif bear_prob > 60 and self.pcr_val <= 1.0:
                trend_t, t_col = "[BEARISH BIAS]", "#FF3131"
            else:
                trend_t, t_col = "[RANGE BOUND]", "#FFFFFF"

            with self.ui_lock:
                self.ui_data = {
                    "is_initializing": False,
                    "ltp": ltp, "vwap": self.vwap, "zscore": self.vwap_zscore, "pcr": self.pcr_val,
                    "oi_interp": self.oi_interpretation, "pnl": self.live_pnl, "pos": self.virtual_pos,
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

    def start_ws(self):
        while self.system_live:
            try:
                if not self.sws:
                    self.sws = SmartWebSocketV2(self.jwt_token, self.api_key, self.client_code, self.feed_token)

                def on_data(wsapp, msg):
                    if not self.system_live:
                        return
                    try:
                        if "last_traded_price" in msg:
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

                def on_open(wsapp):
                    if not self.system_live:
                        return
                    try:
                        self.sws.subscribe("supernova_ng", 3, [{"exchangeType": 5, "tokens": [self.DYNAMIC_TOKEN]}])
                    except Exception:
                        log_sn_error("WebSocket On_Open")

                def on_close(wsapp):
                    self.sws = None

                def on_error(wsapp, err):
                    log_sn_error(f"WebSocket On_Error: {err}")

                self.sws.on_open = on_open
                self.sws.on_data = on_data
                self.sws.on_close = on_close
                self.sws.on_error = on_error
                self.sws.connect()
                self.sws = None
            except Exception:
                log_sn_error("Start WebSocket")
                self.sws = None
                if self.system_live:
                    time.sleep(2)
                else:
                    break

    def get_snapshot(self) -> dict:
        with self.ui_lock:
            return {
                "system_live": self.system_live,
                "is_connecting": self.is_connecting,
                "contracts": list(self.contracts_list),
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
# 5. SINGLETON ENGINES & SIDEBAR SETTINGS
# =========================================================
@st.cache_resource
def get_v19_engine() -> NGEngineV19:
    return NGEngineV19()


@st.cache_resource
def get_supernova_engine() -> SuperNovaV3Engine:
    return SuperNovaV3Engine()


v19_engine = get_v19_engine()
sn_engine = get_supernova_engine()

with st.sidebar:
    st.subheader("Angel One & EIA Settings")
    st.caption("Streamlit Secrets se auto-load hota hai, ya neeche manually daalein:")
    in_api_key = st.text_input("API Key", value=get_secret("API_KEY"), type="password")
    in_client_code = st.text_input("Client Code", value=get_secret("CLIENT_CODE"))
    in_password = st.text_input("MPIN / Password", value=get_secret("PASSWORD"), type="password")
    in_totp = st.text_input("TOTP Secret", value=get_secret("TOTP_SECRET"), type="password")
    in_eia_key = st.text_input("EIA API Key", value=get_secret("EIA_API_KEY"), type="password")
    voice_enabled = st.toggle("V19 Browser Voice Alerts", value=True)

eff_api_key = in_api_key.strip() or get_secret("API_KEY")
eff_client_code = in_client_code.strip() or get_secret("CLIENT_CODE")
eff_password = in_password.strip() or get_secret("PASSWORD")
eff_totp = in_totp.strip() or get_secret("TOTP_SECRET")
eff_eia_key = in_eia_key.strip() or get_secret("EIA_API_KEY")
sn_engine.set_eia_key(eff_eia_key)

if "last_played_seq" not in st.session_state:
    st.session_state["last_played_seq"] = v19_engine.get_snapshot()["signal_seq"]


# =========================================================
# 6. DUAL SIDE-BY-SIDE COMPACT LIVE HUD (1 SEC REFRESH)
# =========================================================
@st.fragment(run_every=1.0)
def render_dual_hud():
    col_left, col_right = st.columns([1.0, 1.38], gap="small")

    # -----------------------------------------------------
    # LEFT PANEL: V19 MCX NG CALIBRATED HUD
    # -----------------------------------------------------
    with col_left:
        snap = v19_engine.get_snapshot()

        st.markdown(
            f"""
            <div class="v19-header">
                <span>V19 MCX NG HUD</span>
                <span>{snap['ng_symbol']}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2 = st.columns([2.5, 1.2])
        with c1:
            status_txt = (
                "🟢 LIVE"
                if snap["system_live"]
                else ("🟡 CONN..." if snap["is_connecting"] else "⚪ STANDBY")
            )
            st.caption(f"**{status_txt}** | Lot: **{NG_LOT_SIZE}**")
        with c2:
            if not snap["system_live"]:
                if st.button(
                    "CONN..." if snap["is_connecting"] else "START LIVE",
                    key="v19_start",
                    disabled=(snap["is_connecting"] or not snap["ng_token"]),
                    use_container_width=True,
                    type="primary",
                ):
                    v19_engine.activate_system(eff_api_key, eff_client_code, eff_password, eff_totp)
                    st.rerun()
            else:
                if st.button("STOP", key="v19_stop", use_container_width=True):
                    v19_engine.stop_system()
                    st.rerun()

        t_live, t_matrix, t_logs = st.tabs(["LIVE HUD", "MATRIX", "LOGS & NEWS"])

        with t_live:
            ltp_str = f"{snap['ltp']:.1f}" if snap["ltp"] > 0 else "--"
            vwap_str = f"{snap['vwap']:.1f}" if snap["vwap"] > 0 else "--"
            st.markdown(
                f"""
                <div class="v19-price-hub">
                    <div class="v19-ltp">{ltp_str}</div>
                    <div class="v19-vwap">VWAP: {vwap_str}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            flow_col = "#39FF14" if snap["pcr_val"] >= 1.2 else ("#FF3131" if snap["pcr_val"] <= 0.8 else "#FFFFFF")
            cf1, cf2 = st.columns([1.3, 2.7])
            with cf1:
                st.markdown(
                    f"<div style='font-family:Consolas,monospace;font-size:13px;font-weight:bold;color:{flow_col};'>FLOW: {snap['pcr_val']:.2f}</div>",
                    unsafe_allow_html=True,
                )
            with cf2:
                st.progress(snap["pcr_bar_val"])

            if snap["early_warning_active"]:
                st.markdown(
                    f"<div class='v19-warn' style='color:#FFD700;border:1px solid #FFD700;'>{snap['warning_dir']}</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown("<div class='v19-warn' style='color:#555555;'>NO EARLY WARNING</div>", unsafe_allow_html=True)

            vwap_h = "<span style='color:#39FF14;'>[+] VWAP OK</span>" if snap["cond_vwap_ok"] else "<span style='color:#555;'>[ ] VWAP FLAT</span>"
            mom_h = "<span style='color:#39FF14;'>[+] 3M MOM</span>" if snap["cond_mom"] else "<span style='color:#555;'>[ ] 3M MOM</span>"
            zone_h = f"<span style='color:#39FF14;'>[+] ZONE ({snap['active_zone']})</span>" if snap["cond_zone"] else "<span style='color:#555;'>[ ] ZONE SEARCH</span>"
            pre_h = "<span style='color:#00FFFF;'>[+] 0.5 ATR PRE</span>" if snap["cond_pre_atr"] else "<span style='color:#555;'>[ ] 0.5 ATR PRE</span>"
            atr_h = "<span style='color:#39FF14;'>[+] 1.5 ATR CONF</span>" if snap["cond_atr"] else "<span style='color:#555;'>[ ] 1.5 ATR CONF</span>"

            st.markdown(
                f"""
                <div class="v19-chk-grid">
                    <div>{vwap_h}</div>
                    <div>{mom_h}</div>
                    <div>{zone_h}</div>
                    <div>{pre_h}</div>
                    <div style="grid-column: span 2;">{atr_h}</div>
                </div>
                <div class="v19-sig-hub" style="border-color:{snap['raw_col']};color:{snap['raw_col']};">
                    {snap['raw_sig']}
                </div>
                """,
                unsafe_allow_html=True,
            )

        with t_matrix:
            if not snap["all_levels"]:
                st.info("START LIVE dabane ke baad Matrix levels load honge.")
            else:
                rows_html = []
                for lvl, val in snap["all_levels"].items():
                    if snap["ltp"] > 0:
                        diff = abs(snap["ltp"] - val)
                        val_str = f"{val:.1f} | {diff:.1f}"
                        row_col = "#00FFFF" if diff < snap["zone_buffer"] else "#777777"
                    else:
                        val_str = f"{val:.1f} | --"
                        row_col = "#777777"
                    rows_html.append(
                        f"<div class='v19-matrix-row'><span style='font-weight:bold;color:#FFF;'>{lvl}</span><span style='color:{row_col};'>{val_str}</span></div>"
                    )
                st.markdown("".join(rows_html), unsafe_allow_html=True)

        with t_logs:
            st.markdown(
                f"""
                <div class="v19-news-card">
                    <div style="display:flex;justify-content:space-between;font-size:10px;margin-bottom:4px;">
                        <span style="font-family:Consolas,monospace;color:#00FFFF;font-weight:bold;">TIME: {snap['news_time']}</span>
                        <span style="font-weight:bold;color:{snap['news_color']};">IMPACT: {snap['news_impact']}</span>
                    </div>
                    <div style="font-size:11px;color:#FFFFFF;">{html_lib.escape(snap['news_title'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            log_content = "\n".join(snap["logs"]) if snap["logs"] else "No logs yet."
            st.text_area("V19 Logs", value=log_content, height=185, disabled=True, label_visibility="collapsed", key="v19_log_box")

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

    # -----------------------------------------------------
    # RIGHT PANEL: SUPERNOVA V3 TERMINAL
    # -----------------------------------------------------
    with col_right:
        sn = sn_engine.get_snapshot()
        d = sn["ui_data"]

        sn_status = "🟢 LIVE" if sn["system_live"] else ("🟡 CONN..." if sn["is_connecting"] else "⚪ READY")
        st.markdown(
            f"""
            <div class="sn-header">
                <span>SUPERNOVA NG ENGINE ({APP_VERSION})</span>
                <span>{sn_status}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Contract Setup Bar
        sc1, sc2, sc3 = st.columns([2.4, 1.1, 0.7])
        contract_map = {f"NATURALGAS {exp}": tok for exp, tok, _ in sn["contracts"]}
        contract_labels = list(contract_map.keys()) if contract_map else ["Fetching Contracts..."]

        with sc1:
            sel_label = st.selectbox(
                "Contract",
                options=contract_labels,
                key="sn_contract",
                disabled=sn["system_live"],
                label_visibility="collapsed",
            )
        with sc2:
            if not sn["system_live"]:
                if st.button(
                    "START",
                    key="sn_start",
                    disabled=(not contract_map or sn["is_connecting"]),
                    use_container_width=True,
                    type="primary",
                ):
                    sn_engine.start_trading_manual(
                        contract_map[sel_label], sel_label, eff_api_key, eff_client_code, eff_password, eff_totp
                    )
                    st.rerun()
            else:
                if st.button("STOP", key="sn_stop", use_container_width=True):
                    sn_engine.stop_system()
                    st.rerun()
        with sc3:
            if st.button("⟳", key="sn_recon", disabled=not sn["system_live"], use_container_width=True, help="Hard Reconnect"):
                sn_engine.reconnect_system()
                st.rerun()

        # 5-Block Top HUD Values
        p_val, p_sub, p_sub_col = "0.00", "PnL: 0", "#FFFFFF"
        v_val, v_sub, v_sub_col = "0.00", "Z: +0.0σ", "#FFD700"
        o_val, o_col, o_sub, o_sub_col = "1.00", "#FFFFFF", "TRACKING", "#00FFFF"
        g_val, g_col, g_sub = "WAITING", "#FFFFFF", "NEUTRAL"
        s_val, s_col, s_sub = sn["sys_msg"], sn["sys_col"], "---"
        insight, insight_col = "⚖️ Market Choppy, wait for clear trend.", "#FFFFFF"

        if d:
            if d.get("is_initializing"):
                p_val = f"{d['ltp']:.1f}"
                g_val, g_col = "WARMUP...", "#FFD700"
            else:
                p_val = f"{d['ltp']:.1f}"
                p_sub = f"PnL: {d['pnl']:,.0f}"
                p_sub_col = "#FFFFFF" if d["pnl"] == 0 else ("#39FF14" if d["pnl"] > 0 else "#FF3131")

                v_val = f"{d['vwap']:.1f}"
                v_sub = f"Z: {d['zscore']:+.1f}σ"
                v_sub_col = "#39FF14" if d["zscore"] >= 1.0 else ("#FF3131" if d["zscore"] <= -1.0 else "#FFD700")

                o_val = f"{d['pcr']:.2f}"
                o_col = "#FFFFFF" if 0.8 < d["pcr"] < 1.2 else ("#39FF14" if d["pcr"] >= 1.2 else "#FF3131")
                o_sub = d["delta_flip"]
                o_sub_col = "#FFA500" if "EARLY" in d["delta_flip"] else "#00FFFF"

                s_val, s_col = d["raw_sig"], d["raw_col"]
                s_sub = (
                    f"EN:{d['entry']:.1f} SL:{d['sl']:.1f}"
                    if d["pos"] != 0
                    else f"CONF {d.get('conf', 0)}% · {str(d.get('reason', ''))[:14]}"
                )

                if d["futures_trend"] == "LONG BIAS":
                    g_val, g_col, g_sub = "[GO LONG 🚀]", "#39FF14", d["oi_interp"]
                    insight, insight_col = (
                        ("⚠️ Alert: Momentum Diverging. Prepare to trail SL.", "#FFA500")
                        if "EARLY" in d["delta_flip"]
                        else ("✅ Strong Buyers in control. Hold Dips.", "#39FF14")
                    )
                elif d["futures_trend"] == "SHORT BIAS":
                    g_val, g_col, g_sub = "[GO SHORT 🚨]", "#FF3131", d["oi_interp"]
                    insight, insight_col = (
                        ("⚠️ Alert: Momentum Diverging. Prepare to trail SL.", "#FFA500")
                        if "EARLY" in d["delta_flip"]
                        else ("🚨 Heavy Sellers pushing down. Sell Rises.", "#FF3131")
                    )
                else:
                    g_val, g_col, g_sub = "[HOLD/WAIT]", "#FFFFFF", d["oi_interp"]
                    if "EARLY" in d["delta_flip"]:
                        insight, insight_col = "⚡ Smart Flow Reversing! Get ready.", "#FFA500"
                    elif d["squeeze"]:
                        insight, insight_col = "⚠️ Squeeze Alert! Big move preparing.", "#FFA500"

                if d["trap"]:
                    insight, insight_col = "⚠️ FAKE ORDER BOOK! TRAP AVOIDED.", "#FF003C"

        st.markdown(
            f"""
            <div class="sn-hud-grid">
                <div>
                    <div class="sn-blk-title">LTP</div>
                    <div class="sn-blk-val" style="color:#00FFFF;">{p_val}</div>
                    <div class="sn-blk-sub" style="color:{p_sub_col};">{p_sub}</div>
                </div>
                <div>
                    <div class="sn-blk-title">VWAP/Z</div>
                    <div class="sn-blk-val" style="color:#FFD700;">{v_val}</div>
                    <div class="sn-blk-sub" style="color:{v_sub_col};">{v_sub}</div>
                </div>
                <div>
                    <div class="sn-blk-title">FLOW</div>
                    <div class="sn-blk-val" style="color:{o_col};">{o_val}</div>
                    <div class="sn-blk-sub" style="color:{o_sub_col};">{o_sub}</div>
                </div>
                <div>
                    <div class="sn-blk-title">TREND</div>
                    <div class="sn-blk-val" style="color:{g_col};">{g_val}</div>
                    <div class="sn-blk-sub" style="color:#888888;">{g_sub}</div>
                </div>
                <div>
                    <div class="sn-blk-title">RADAR</div>
                    <div class="sn-blk-val" style="color:{s_col};">{html_lib.escape(str(s_val))}</div>
                    <div class="sn-blk-sub" style="color:#777777;">{html_lib.escape(str(s_sub))}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Tabs: Live Terminal + Macro & News
        st_live, st_macro = st.tabs(["🔥 LIVE TERMINAL", "🌍 MACRO & NEWS"])

        with st_live:
            if d and not d.get("is_initializing"):
                base = d["base_strike"]
                depth_rows = ""
                for i in range(5):
                    b_q = d["bids"][i]["quantity"] if i < len(d["bids"]) else 0
                    b_p = d["bids"][i]["price"] / 100.0 if i < len(d["bids"]) else 0.0
                    s_p = d["asks"][i]["price"] / 100.0 if i < len(d["asks"]) else 0.0
                    s_q = d["asks"][i]["quantity"] if i < len(d["asks"]) else 0
                    depth_rows += (
                        f"<tr><td style='color:#39FF14'>{b_q}</td><td style='color:#39FF14'>{b_p:.1f}</td>"
                        f"<td style='color:#FF3131'>{s_p:.1f}</td><td style='color:#FF3131'>{s_q}</td></tr>"
                    )
                basis_txt = "--" if d["basis"] is None else f"{d['basis']:+.1f}%"
                va_txt = f"{d['vah']:.1f}/{d['val']:.1f}" if d["vah"] > 0 else "--"
                conf_val = d.get("conf", 0)
                conf_col = "#39FF14" if conf_val >= 60 else ("#FFD700" if conf_val >= 45 else "#FF3131")

                st.markdown(
                    f"""
                    <div class="sn-panel">
                        <table width="100%" style="border:none;">
                            <tr>
                                <td width="48%" valign="top" style="line-height:1.45;">
                                    <span style="color:{d['t_col']};font-size:12px;font-weight:bold;">{d['trend_t']}</span><br>
                                    <span style="color:#AAA;">» Res: {base+5} | Sup: {base-5}</span><br>
                                    <span style="color:{'#FF3131' if d.get('stale') else '#39FF14'};font-size:10px;">FEED: {'STALE' if d.get('stale') else 'LIVE'}</span>
                                    <span style="color:#555;"> | </span><span style="color:#AAA;font-size:10px;">VA: {va_txt}</span>
                                    <span style="color:#555;"> | </span><span style="color:#AAA;font-size:10px;">BASIS: {basis_txt}</span><br>
                                    <span style="color:#777;font-size:10px;">CONF:</span>
                                    <b style="color:{conf_col};font-size:10px;"> {conf_val}%</b>
                                    <span style="color:#555;"> | </span><span style="color:#AAA;font-size:10px;">ATR: {d.get('atr', 0.0):.2f}</span><br>
                                    <span style="color:#777;font-size:10px;">{html_lib.escape(str(d.get('reason', '')))[:36]}</span><br><br>
                                    <span style="color:{insight_col};font-size:11px;"><b>{insight}</b></span>
                                </td>
                                <td width="52%" valign="top" style="border-left:1px solid #333;padding-left:8px;">
                                    <div style="text-align:center;color:#FFD700;font-size:10px;font-weight:bold;margin-bottom:3px;">LIVE MARKET DEPTH</div>
                                    <table class="sn-depth-tbl">
                                        <tr><th>B.QTY</th><th>BID</th><th>ASK</th><th>S.QTY</th></tr>
                                        {depth_rows}
                                    </table>
                                </td>
                            </tr>
                        </table>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    "<div class='sn-panel' style='text-align:center;color:#666;padding:24px;'>Contract select karke <b>START</b> dabayein (Live Market Depth &amp; Radar yahin aayega).</div>",
                    unsafe_allow_html=True,
                )

        with st_macro:
            st.markdown(f"<div class='sn-panel'>{sn['macro_html']}</div>", unsafe_allow_html=True)

        # Bottom Ticker (Pivots + Global + News)
        lvls = sn["all_levels"]
        piv = lvls.get("PIV", 0.0)
        ltp_cur = d["ltp"] if (d and "ltp" in d) else 0.0
        if piv <= 0:
            piv_txt = f"PIVOTS: NO DATA » {sn['pivot_error'] or 'waiting'}"[:55]
        elif ltp_cur > 0 and ltp_cur < lvls.get("S1", 0) and lvls.get("S2", 0) > 0:
            piv_txt = f"PIVOTS » S1:{lvls['S1']:.1f} | S2:{lvls['S2']:.1f} | S3:{lvls['S3']:.1f}"
        elif ltp_cur > 0 and ltp_cur > lvls.get("R1", 0) and lvls.get("R2", 0) > 0:
            piv_txt = f"PIVOTS » R3:{lvls['R3']:.1f} | R2:{lvls['R2']:.1f} | R1:{lvls['R1']:.1f}"
        else:
            piv_txt = f"PIVOTS » R1:{lvls['R1']:.1f} | PIV:{piv:.1f} | S1:{lvls['S1']:.1f}"

        st.markdown(
            f"""
            <div class="sn-bottom-bar">
                <span style="color:#AAA;">{html_lib.escape(piv_txt)}</span>
                <span style="color:{sn['global_col']};font-weight:bold;">{html_lib.escape(sn['global_txt'])}</span>
                <span style="color:{sn['news_col']};">{html_lib.escape(sn['news_txt'])}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )


render_dual_hud()
