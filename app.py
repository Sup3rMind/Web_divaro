import datetime
import json
import os
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET

import numpy as np
import pyotp
import streamlit as st
import streamlit.components.v1 as components
from SmartApi import SmartConnect
from SmartApi.smartWebSocketV2 import SmartWebSocketV2

# ==========================================
# 1. PAGE CONFIG & HUD DARK THEME
# ==========================================
st.set_page_config(
    page_title="V19 NG Calibrated Engine",
    page_icon="📈",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        .stApp { background-color: #020202; color: #FFFFFF; }
        .hud-header {
            background-color: #00FFFF; color: #000000; padding: 6px 12px;
            font-family: 'Arial Black', sans-serif; font-size: 13px;
            letter-spacing: 0.5px; border-radius: 2px; margin-bottom: 10px;
            display: flex; justify-content: space-between; align-items: center;
        }
        .price-hub {
            background-color: #000000; border: 1px solid #00FFFF;
            border-radius: 6px; padding: 12px; text-align: center; margin-bottom: 10px;
        }
        .ltp-val {
            font-family: Arial, sans-serif; font-size: 42px; font-weight: 800;
            color: #00FFFF; line-height: 1.1;
        }
        .vwap-val {
            font-family: Consolas, monospace; font-size: 15px; font-weight: bold;
            color: #FFD700; margin-top: 4px;
        }
        .warn-box {
            background-color: #111111; padding: 6px; border-radius: 4px;
            text-align: center; font-family: Arial, sans-serif; font-size: 12px;
            font-weight: bold; margin: 8px 0;
        }
        .chk-grid {
            display: grid; grid-template-columns: 1fr 1fr; gap: 6px;
            background-color: #080808; padding: 10px; border-radius: 6px;
            font-family: Consolas, monospace; font-size: 12px; margin-bottom: 10px;
        }
        .sig-hub {
            background-color: #000000; border-width: 2px; border-style: solid;
            border-radius: 6px; padding: 18px 10px; text-align: center;
            font-family: Arial, sans-serif; font-size: 18px; font-weight: 800;
            margin-top: 6px;
        }
        .matrix-row {
            display: flex; justify-content: space-between; align-items: center;
            background-color: #070707; border: 1px solid #222222;
            padding: 6px 12px; margin-bottom: 4px; border-radius: 4px;
            font-family: Consolas, monospace; font-size: 13px;
        }
        .news-card {
            background-color: #101015; border: 1px solid #444499;
            border-radius: 6px; padding: 10px; margin-bottom: 10px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# 2. CONSTANTS & HELPERS (IST TIMEZONE)
# ==========================================
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
EXCHANGE = "MCX"
NG_LOT_SIZE = 1250


def now_ist() -> datetime.datetime:
    return datetime.datetime.now(IST)


def get_secret(key: str, default: str = "") -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.environ.get(key, default).strip()


# ==========================================
# 3. THREAD-SAFE V19 NG TRADING ENGINE
# ==========================================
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

        # --- NG SPECIFIC CALIBRATION ---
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
            "demand", "shortage", "cold", "winter", "rally", "boost", "deficit"
        ]
        bear_words = [
            "down", "fall", "drop", "plunge", "lower", "loss",
            "surplus", "inventory", "warm", "slump", "weak"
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
                self.write_log("Token not ready yet. Please wait a few seconds.")
                return
            if not all([api_key, client_code, password, totp_secret]):
                self.write_log("Missing Angel One credentials! Check Secrets or Sidebar.")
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

            # --- LIGHTNING FAST REAL ORDER FLOW (30% Old + 70% New) ---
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

            # --- V19 FIX: THE CALIBRATED EARLY WARNING ---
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
                sws = SmartWebSocketV2(
                    self.jwt_token, api_key, client_code, self.feed_token
                )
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
                    sws.subscribe(
                        "v19_ng",
                        3,
                        [{"exchangeType": 5, "tokens": [self.ng_dynamic_token]}],
                    )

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


@st.cache_resource
def get_engine() -> NGEngineV19:
    return NGEngineV19()


engine = get_engine()

# ==========================================
# 4. SIDEBAR CREDENTIALS & VOICE SETTINGS
# ==========================================
with st.sidebar:
    st.subheader("Angel One Settings")
    st.caption("Streamlit Cloud Secrets se auto-load hota hai, ya neeche manually daalein:")
    in_api_key = st.text_input("API Key", value=get_secret("API_KEY"), type="password")
    in_client_code = st.text_input("Client Code", value=get_secret("CLIENT_CODE"))
    in_password = st.text_input("MPIN / Password", value=get_secret("PASSWORD"), type="password")
    in_totp = st.text_input("TOTP Secret", value=get_secret("TOTP_SECRET"), type="password")
    voice_enabled = st.toggle("Browser Voice Alerts", value=True)

if "last_played_seq" not in st.session_state:
    st.session_state["last_played_seq"] = engine.get_snapshot()["signal_seq"]

# ==========================================
# 5. LIVE AUTO-REFRESHING DASHBOARD (1 SEC)
# ==========================================
@st.fragment(run_every=1.0)
def render_live_hud():
    snap = engine.get_snapshot()

    # Header Bar
    st.markdown(
        f"""
        <div class="hud-header">
            <span>V19 MCX NG CALIBRATED HUD</span>
            <span>{snap['ng_symbol']}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Control Button
    col_btn1, col_btn2 = st.columns([3, 1])
    with col_btn1:
        status_txt = (
            "🟢 LIVE STREAMING"
            if snap["system_live"]
            else ("🟡 CONNECTING..." if snap["is_connecting"] else "⚪ STANDBY")
        )
        st.caption(f"Status: **{status_txt}** | Lot Size: **{NG_LOT_SIZE}**")
    with col_btn2:
        if not snap["system_live"]:
            btn_label = "CONNECTING" if snap["is_connecting"] else "START LIVE"
            if st.button(
                btn_label,
                disabled=(snap["is_connecting"] or not snap["ng_token"]),
                use_container_width=True,
                type="primary",
            ):
                engine.activate_system(in_api_key, in_client_code, in_password, in_totp)
                st.rerun()
        else:
            if st.button("STOP", use_container_width=True):
                engine.stop_system()
                st.rerun()

    # 3 Main Tabs (Exact match to Desktop HUD)
    tab_live, tab_matrix, tab_logs = st.tabs(["LIVE HUD", "MATRIX", "LOGS & NEWS"])

    # --- TAB 1: LIVE HUD ---
    with tab_live:
        ltp_str = f"{snap['ltp']:.1f}" if snap["ltp"] > 0 else "--"
        vwap_str = f"{snap['vwap']:.1f}" if snap["vwap"] > 0 else "--"

        st.markdown(
            f"""
            <div class="price-hub">
                <div class="ltp-val">{ltp_str}</div>
                <div class="vwap-val">VWAP: {vwap_str}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Flow / PCR Indicator
        flow_col = "#FFFFFF"
        if snap["pcr_val"] >= 1.2:
            flow_col = "#39FF14"
        elif snap["pcr_val"] <= 0.8:
            flow_col = "#FF3131"

        c_flow1, c_flow2 = st.columns([1.2, 2.8])
        with c_flow1:
            st.markdown(
                f"<div style='font-family:Consolas,monospace; font-size:17px; font-weight:bold; color:{flow_col};'>FLOW: {snap['pcr_val']:.2f}</div>",
                unsafe_allow_html=True,
            )
        with c_flow2:
            st.progress(snap["pcr_bar_val"])

        # Early Warning Banner
        if snap["early_warning_active"]:
            st.markdown(
                f"<div class='warn-box' style='color:#FFD700; border:1px solid #FFD700;'>{snap['warning_dir']}</div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                "<div class='warn-box' style='color:#555555;'>NO EARLY WARNING</div>",
                unsafe_allow_html=True,
            )

        # 5-Point Checklist Grid
        vwap_html = (
            "<span style='color:#39FF14;'>[+] VWAP OK</span>"
            if snap["cond_vwap_ok"]
            else "<span style='color:#555555;'>[ ] VWAP FLAT</span>"
        )
        mom_html = (
            "<span style='color:#39FF14;'>[+] 3M MOMENTUM</span>"
            if snap["cond_mom"]
            else "<span style='color:#555555;'>[ ] 3M MOMENTUM</span>"
        )
        zone_html = (
            f"<span style='color:#39FF14;'>[+] ZONE ({snap['active_zone']})</span>"
            if snap["cond_zone"]
            else "<span style='color:#555555;'>[ ] ZONE SEARCH</span>"
        )
        pre_html = (
            "<span style='color:#00FFFF;'>[+] 0.5 ATR PRE</span>"
            if snap["cond_pre_atr"]
            else "<span style='color:#555555;'>[ ] 0.5 ATR PRE</span>"
        )
        atr_html = (
            "<span style='color:#39FF14;'>[+] 1.5 ATR CONF</span>"
            if snap["cond_atr"]
            else "<span style='color:#555555;'>[ ] 1.5 ATR CONF</span>"
        )

        st.markdown(
            f"""
            <div class="chk-grid">
                <div>{vwap_html}</div>
                <div>{mom_html}</div>
                <div>{zone_html}</div>
                <div>{pre_html}</div>
                <div style="grid-column: span 2;">{atr_html}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Signal Hub
        st.markdown(
            f"""
            <div class="sig-hub" style="border-color:{snap['raw_col']}; color:{snap['raw_col']};">
                {snap['raw_sig']}
            </div>
            """,
            unsafe_allow_html=True,
        )

    # --- TAB 2: MATRIX ---
    with tab_matrix:
        if not snap["all_levels"]:
            st.info("START LIVE dabane ke baad Auto-Matrix Pivot levels load honge.")
        else:
            for lvl, val in snap["all_levels"].items():
                if snap["ltp"] > 0:
                    diff = abs(snap["ltp"] - val)
                    val_str = f"{val:.1f} | {diff:.1f}"
                    row_col = "#00FFFF" if diff < snap["zone_buffer"] else "#777777"
                else:
                    val_str = f"{val:.1f} | --"
                    row_col = "#777777"

                st.markdown(
                    f"""
                    <div class="matrix-row">
                        <span style="font-weight:bold; color:#FFFFFF;">{lvl}</span>
                        <span style="color:{row_col};">{val_str}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # --- TAB 3: LOGS & NEWS ---
    with tab_logs:
        st.markdown(
            f"""
            <div class="news-card">
                <div style="display:flex; justify-content:space-between; font-size:11px; margin-bottom:6px;">
                    <span style="font-family:Consolas,monospace; color:#00FFFF; font-weight:bold;">TIME: {snap['news_time']}</span>
                    <span style="font-weight:bold; color:{snap['news_color']};">IMPACT: {snap['news_impact']}</span>
                </div>
                <div style="font-size:13px; color:#FFFFFF;">{snap['news_title']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        log_content = "\n".join(snap["logs"]) if snap["logs"] else "No logs yet."
        st.text_area("Engine Logs", value=log_content, height=240, disabled=True, label_visibility="collapsed")

    # Browser Voice Alert on New Signal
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


render_live_hud()