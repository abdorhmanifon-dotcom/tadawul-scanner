# ==============================
# RASED - Saudi Market Config
# ==============================

MARKET_NAME = "SA"
MARKET_LABEL = "السوق السعودي"

TIMEZONE = "Asia/Riyadh"

SESSION_START = "10:00"
SESSION_END = "15:00"

TRADING_DAYS = [6, 0, 1, 2, 3]  # الأحد إلى الخميس

CHAT_ID_ENV = "CHAT_ID_SA"

STATE_FILE = "sent_state_sa.json"

# ==============================
# Scanner Settings
# ==============================

LIVE = True
LIVE_HOURS = 8

CHECK_EVERY_SEC = 120
LIVE_MAX_AGE_MIN = 75

MIN_SCORE = 7
LEVEL_COOLDOWN_BARS = 8

USE_VOLUME = True

TF_PTS = {
    "1س": 2,
    "4س": 3,
    "يومي": 4,
    "أسبوعي": 5,
}

# ==============================
# Analysis Settings
# ==============================

CHART_INTERVAL = "30m"

ZZ_MULT = 3.0
ATR_LEN = 14

TOL_ATR = 0.8
RR_TOL_ATR = 0.3

RR_HTF_BARS = 20
MAX_CONFIRM = 10
COOLDOWN_BARS = 3

WATCH_WICK_ONLY = False

# ==============================
# Chart Settings
# ==============================

SEND_CHARTS = True
CHART_BARS = 500
CHART_TEXT = "ar_manual"

VOL_MULT = 2
MARU_BODY = 0.85
