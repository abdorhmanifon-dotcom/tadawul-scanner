import os
import io
import numpy as np
import pandas as pd

# ===================== الإعدادات =====================
SYMBOLS = {
    # ========== السوق السعودي (غير مالي + غير إسمنت) ==========
    "2222.SR": "أرامكو السعودية",
    "1211.SR": "معادن",
    "7010.SR": "الاتصالات السعودية",
    "2010.SR": "سابك",
    "2082.SR": "أكوا باور",
    "4013.SR": "سليمان الحبيب",
    "5110.SR": "الكهرباء السعودية",
    "2020.SR": "سابك للمغذيات الزراعية",
    "7020.SR": "موبايلي",
    "2280.SR": "المراعي",
    "4030.SR": "البحري",
    "2380.SR": "بترو رابغ",
    "7203.SR": "علم",
    "7202.SR": "سلوشنز",
    "4190.SR": "جرير",
    "4300.SR": "دار الأركان",
    "2382.SR": "أديس",
    "2381.SR": "الحفر العربية",
    "2030.SR": "المصافي",
    "4001.SR": "العثيم",
    "2050.SR": "صافولا",
    "1212.SR": "أسترا الصناعية",
    "4002.SR": "المواساة",
    "4004.SR": "دله الصحية",
    "4007.SR": "الحمادي",
    "4009.SR": "السعودي الألماني",
    "1830.SR": "لجام",
    "4142.SR": "كابلات الرياض",
    "1303.SR": "الصناعات الكهربائية",
    "2290.SR": "ينساب",
    "2310.SR": "سبكيم",
    "2330.SR": "المتقدمة",
    "2350.SR": "كيان السعودية",
    "2060.SR": "التصنيع",
    "1201.SR": "تكوين",
    "1202.SR": "مبكو",
    "1210.SR": "بي سي آي",
    "1301.SR": "أسلاك",
    "1304.SR": "اليمامة للحديد",
    "1320.SR": "أنابيب السعودية",
    "1321.SR": "أنابيب الشرق",
    "1322.SR": "أماك",
    "2001.SR": "كيمانول",
    "2090.SR": "جبسكو",
    "2150.SR": "زجاج",
    "2170.SR": "اللجين",
    "2180.SR": "فيبكو",
    "2200.SR": "أنابيب",
    "2220.SR": "معدنية",
    "2223.SR": "لوبريف",
    "2300.SR": "صناعة الورق",
    "2040.SR": "الخزف السعودي",
    "2110.SR": "الكابلات السعودية",
    "2320.SR": "البابطين",
    "2370.SR": "مسك",
    "2270.SR": "سدافكو",
    "4003.SR": "إكسترا",
    "1810.SR": "سيرا",
    "2070.SR": "الدوائية",
    "4015.SR": "جمجوم فارما",
    "4200.SR": "الدريس",
    "4031.SR": "الخدمات الأرضية",
    "4040.SR": "سابتكو",
    "2080.SR": "الغاز",
    "2083.SR": "مرافق",
    "1213.SR": "نسيج",
    "1214.SR": "شاكر",
    "1302.SR": "بوان",
    "2160.SR": "أميانتيت",
    "4011.SR": "لازوردي",
    "4161.SR": "بن داود",
    "4164.SR": "النهدي",
    "6002.SR": "هرفي",
    "6012.SR": "ريدان",
    "6050.SR": "الأسماك",
    "7030.SR": "زين",
    "2100.SR": "وفرة",
    "2130.SR": "صدق",
    "4230.SR": "البحر الأحمر",
    "4061.SR": "أنعام",
    "4240.SR": "سينومي ريتيل",
    "1323.SR": "يو سي آي سي",
    "1831.SR": "مهارة",
    "4008.SR": "ساكو",
    "4191.SR": "أبو معطي",
    "6010.SR": "نادك",
    "2283.SR": "المطاحن الأولى",
    "2284.SR": "المطاحن الحديثة",
    "4016.SR": "أفالون فارما",
    "4017.SR": "فقيه الطبية",
    "1832.SR": "صدر",
    "1833.SR": "الموارد",
    "1834.SR": "سماسكو",
    "6001.SR": "حلواني إخوان",
    "4162.SR": "المنجم للأغذية",
    "4163.SR": "الدواء",
    "4165.SR": "الماجد للعود",
    "7200.SR": "المعمر لأنظمة المعلومات",
    "7204.SR": "برزنتيشن",
    "7211.SR": "عزم",
    "4263.SR": "سال",
    "2081.SR": "الخريف",
    "4145.SR": "أو جي سي",
    "2340.SR": "ارتيكس",
    "2360.SR": "الفخارية",

    # ========== السوق الأمريكي ==========
    # Mega Cap
    "AAPL": "أبل",
    "NVDA": "إنفيديا",
    "MSFT": "مايكروسوفت",
    "GOOGL": "ألفابت",
    "AMZN": "أمازون",
    "AVGO": "برودكوم",
    "META": "ميتا",
    "TSLA": "تسلا",
    "LLY": "إيلي ليلي",
    "WMT": "وولمارت",
    "MU": "ميكرون",
    "AMD": "إيه إم دي",
    "XOM": "إكسون موبيل",
    "JNJ": "جونسون آند جونسون",
    "COST": "كوستكو",
    "CVX": "شيفرون",
    "KO": "كوكا كولا",
    "PLTR": "بالانتير",
    "PG": "بروكتر آند غامبل",
    "ORCL": "أوراكل",
    "CSCO": "سيسكو",
    "UNH": "يونايتد هيلث",
    "MRK": "ميرك",
    "HD": "هوم ديبو",
    "CAT": "كاتربيلر",

    # Large Cap
    "NFLX": "نتفليكس",
    "CRM": "سيلزفورس",
    "ADBE": "أدوبي",
    "PEP": "بيبسيكو",
    "TMO": "ثيرمو فيشر",
    "ACN": "أكسنتشر",
    "LIN": "ليندي",
    "DHR": "داناهر",
    "ABT": "أبوت",
    "TXN": "تكساس إنسترومنتس",
    "QCOM": "كوالكوم",
    "INTU": "إنتيويت",
    "AMGN": "أمجين",
    "ISRG": "إنتيوتيف سرجيكال",
    "BKNG": "بوكينج",
    "GE": "جنرال إلكتريك",
    "UBER": "أوبر",
    "NOW": "سيرفس ناو",
    "PANW": "بالو ألتو",
    "AMAT": "أبلايد ماتيريالز",
    "LRCX": "لام ريسيرش",
    "SBUX": "ستاربكس",
    "MDT": "ميدترونيك",
    "SYK": "سترايكير",
    "BMY": "بريستول مايرز",

    # Mid Cap
    "CRWD": "كراودسترايك",
    "SNOW": "سنوفليك",
    "SMCI": "سوبر مايكرو",
    "MDB": "مونجو دي بي",
    "DDOG": "داتادوغ",
    "NET": "كلاودفلير",
    "ZS": "زي سكيلر",
    "TEAM": "أتلاسيان",
    "FTNT": "فورتينت",
    "WDAY": "ووركداي",
    "ANET": "أريستا نتوركس",
    "ON": "أون سيميكونداكتور",
    "MPWR": "مونوليثيك باور",
    "ALGN": "ألاين تكنولوجي",
    "DXCM": "ديكسكوم",
    "IDXX": "آيدكس",
    "VRSK": "فيريسك",
    "CTAS": "سينتاس",
    "FAST": "فاستينال",
    "ODFL": "أولد دومينيون",
    "ROST": "روس ستورز",
    "DLTR": "دولار تري",
    "TSCO": "تراكتور سابلاي",
    "POOL": "بول كورب",
    "ULTA": "ألتا بيوتي",

    # Small Cap
    "RKLB": "روكيت لاب",
    "ASTS": "أست سبيس موبايل",
    "IONQ": "أيون كيو",
    "JOBY": "جوبي أفييشن",
    "BKSY": "بلاك سكاي",
    "MSTR": "ستراتيجي",
    "UPST": "أبستارت",
    "AFRM": "أفيرم",
    "SOFI": "سوفي",
    "HOOD": "روبن هود",
    "COIN": "كوين بيس",
    "RBLX": "روبلوكس",
    "U": "يونيتي",
    "PATH": "يو آي باث",
    "AI": "سي ثري آي",
    "APP": "أب لوفين",
    "CELH": "سيلسيوس",
    "DUOL": "دولينجو",
    "TOST": "توست",
    "BILL": "بيل هولدنغز",
    "GTLB": "جيت لاب",
    "S": "سينتينيل ون",
    "ESTC": "إيلاستيك",
    "PCOR": "بروكور",
}

# ===== تيليجرام (من Secrets في GitHub، وإلا القيم الاحتياطية) =====
BOT_TOKEN = os.environ.get("BOT_TOKEN") or "9092598432:AAGARSJz4ye5PgDQVwwClyDa3jhS56Mp5_g"
CHAT_ID = os.environ.get("CHAT_ID") or "7120527121"

# ===== الإعادة التاريخية (غير مستخدمة في التشغيل المجدول) =====
REPLAY_RANGES = None
MAX_REPLAY = 300       # أقصى عدد تنبيهات تُرسل في الإعادة (للوضع القديم فقط)
SEND_CHARTS = True     # إرفاق شارت مع كل تنبيه
CHART_BARS = 500       # عدد الشموع في الشارت
CHART_TEXT = "ar_manual"     # لغة كتابة الشارت: "ar_manual" عربي | "en" إنجليزي
VOL_MULT = 2               # شمعة الأحجام: حجم الشمعة ≥ هذا المضاعف × متوسط 20 شمعة (تظهر بالأزرق الداكن)
MARU_BODY = 0.85             # الماربوزو: نسبة الجسم من مدى الشمعة (أخضر كامل للصاعد، أحمر كامل للهابط)

# ===== المتابعة الحية (للوضع القديم فقط) =====
LIVE = True
LIVE_HOURS = 8
CHECK_EVERY_SEC = 120
LIVE_MAX_AGE_MIN = 75
SEND_WATCH = False     # True = إضافة إشارات "ترقب" (لمس المستوى بالذيل قبل اكتمال النموذج)

# ===== جودة التنبيهات (لتقليل العدد) =====
MIN_SCORE = 7              # أقل درجة جودة (من 10) لإرسال التنبيه. ارفعها لتقليل العدد وخفضها لزيادته
LEVEL_COOLDOWN_BARS = 8    # لا نكرر تنبيه على نفس المستوى والفاصل قبل هذا العدد من الشموع (8 شموع × 30د = 4 ساعات)
USE_VOLUME = True          # احتساب حجم التداول في درجة الجودة
TF_PTS = {"1س": 2, "4س": 3, "يومي": 4, "أسبوعي": 5}   # وزن الفريم في الدرجة

# ===== المنطق =====
CHART_INTERVAL = "30m"           # فريم التأكيد (إغلاق الشمعة فوق/تحت المستوى): 15m / 30m / 1h. القمم والقيعان دائمًا من الفريمات الأعلى
ZZ_MULT, ATR_LEN = 3.0, 14       # حساسية ZigZag وفترة ATR
TOL_ATR = 0.8                    # مدى القرب من المستوى (× ATR) لشموع الرفض
RR_TOL_ATR = 0.3                 # مدى لمس المستوى في تبادل الأدوار (× ATR)
RR_HTF_BARS = 20                 # صلاحية المستوى المخترق لتبادل الأدوار (عدد شموع من فريمه)
MAX_CONFIRM = 10                 # أقصى شموع لاكتمال الكسر الوهمي بعد شمعة الكسر
COOLDOWN_BARS = 3                # لا نكرر نفس الرفض/تبادل الأدوار على نفس الفريم قبل هذا العدد من الشموع
WATCH_WICK_ONLY = False          # الترقب فقط عند الكسر بالذيل

PERIODS = {"5m": "60d", "15m": "60d", "30m": "60d", "1h": "730d"}
SECS = {"5m": 300, "15m": 900, "30m": 1800, "1h": 3600}
NAMES = {"5m": "5د", "15m": "15د", "30m": "30د", "1h": "1س"}
HTF = [("1h", "1س", 3600), ("4h", "4س", 14400),
       ("D", "يومي", 86400), ("W", "أسبوعي", 604800)]       # مصادر القمم والقيعان
TF_RANK = {lab: k for k, (_, lab, _) in enumerate(HTF)}


# ===================== البيانات =====================
def load(ticker, interval, period):
    import yfinance as yf
    periods = [period] + (["500d", "365d", "180d"] if interval == "1h" else [])
    df = None
    for p in periods:
        df = yf.download(ticker, interval=interval, period=p,
                         auto_adjust=False, progress=False)
        if df is not None and not df.empty:
            break
    if df is None or df.empty:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.rename(columns=str.lower)
    cols = [c for c in ("open", "high", "low", "close", "volume") if c in df.columns]
    return df[cols].dropna(subset=["open", "high", "low", "close"])


def to_tz(df, tz):
    idx = pd.DatetimeIndex(df.index)
    idx = idx.tz_localize(tz) if idx.tz is None else idx.tz_convert(tz)
    df = df.copy()
    df.index = idx
    df.index.name = "time"
    return df


def market(ticker):
    """(المنطقة الزمنية، دقيقة بداية الجلسة)"""
    return ("Asia/Riyadh", 10 * 60) if ticker.endswith(".SR") else ("America/New_York", 9 * 60 + 30)


AGG = {"open": "first", "high": "max", "low": "min", "close": "last"}


def resample_session(df, minutes, start_min):
    """تجميع شموع حسب بداية الجلسة (يتجنب مشاكل تغيير التوقيت الصيفي)."""
    idx = df.index
    naive = idx.tz_localize(None)
    mins = naive.hour * 60 + naive.minute - start_min
    bucket = np.floor_divide(np.asarray(mins), minutes)
    start = naive.normalize() + pd.to_timedelta(start_min + bucket * minutes, unit="m")
    g = df.groupby(np.asarray(start)).agg(AGG)
    g.index = pd.DatetimeIndex(g.index).tz_localize(idx.tz)
    g.index.name = "time"
    return g


def weekly_from_daily(d, anchor):
    w = d.resample(anchor, closed="right", label="right").agg(AGG).dropna()
    w.index = w.index - pd.Timedelta(days=4)
    return w


# ===================== المؤشرات =====================
def rma(s, n):
    return s.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def atr_series(df, n):
    pc = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(),
                    (df["low"] - pc).abs()], axis=1).max(axis=1)
    return rma(tr, n)


# ===================== القمم والقيعان (بالذيول) =====================
def swings(df, mult=ZZ_MULT, atr_len=ATR_LEN, cap=60):
    """ZigZag بالذيول. يرجع: أقرب قمة/قاع غير مكسور (aH,aL) وآخر قمة مخترقة/قاع مكسور (fS,fR)."""
    h, l, c = df["high"].values, df["low"].values, df["close"].values
    atr = atr_series(df, atr_len).values
    hs, hx, ls, lx = [], [], [], []
    direction, ext, fSup, fRes = 0, np.nan, np.nan, np.nan
    n = len(df)
    out = np.full((n, 4), np.nan)
    for i in range(n):
        if np.isnan(ext):
            ext = h[i]
        thr = atr[i] * mult
        bHi = bLo = np.nan
        for k in range(len(hs)):
            if not hx[k] and c[i] > hs[k]:        # الاختراق بالإغلاق
                hx[k] = True
                bHi = hs[k] if np.isnan(bHi) else max(bHi, hs[k])
        for k in range(len(ls)):
            if not lx[k] and c[i] < ls[k]:
                lx[k] = True
                bLo = ls[k] if np.isnan(bLo) else min(bLo, ls[k])
        if not np.isnan(bHi):
            fSup = bHi
        if not np.isnan(bLo):
            fRes = bLo
        if direction <= 0:
            if h[i] >= ext:
                ext = h[i]
            elif l[i] <= ext - thr:
                hs.append(ext); hx.append(False)
                if len(hs) > cap:
                    hs.pop(0); hx.pop(0)
                direction, ext = 1, l[i]
        else:
            if l[i] <= ext:
                ext = l[i]
            elif h[i] >= ext + thr:
                ls.append(ext); lx.append(False)
                if len(ls) > cap:
                    ls.pop(0); lx.pop(0)
                direction, ext = -1, h[i]
        aH = min((p for p, b in zip(hs, hx) if not b), default=np.nan)
        aL = max((p for p, b in zip(ls, lx) if not b), default=np.nan)
        out[i] = (aH, aL, fSup, fRes)
    return pd.DataFrame(out, index=df.index, columns=["aH", "aL", "fS", "fR"])


# ===================== الأحداث =====================
def ev(i, kind, tf, level):
    return {"i": int(i), "kind": kind, "tf": tf, "level": float(level)}


def htf_break_events(df, lv, name):
    c, pc = df["close"], df["close"].shift(1)
    bu = lv["aH"].notna() & (c > lv["aH"]) & (pc <= lv["aH"])
    bd = lv["aL"].notna() & (c < lv["aL"]) & (pc >= lv["aL"])
    out = [ev(i, "اختراق قمة", name, lv["aH"].values[i]) for i in np.flatnonzero(bu.values)]
    out += [ev(i, "كسر قاع", name, lv["aL"].values[i]) for i in np.flatnonzero(bd.values)]
    return out


def fake_events(df, lv, name, rsi_ok):
    """ترقب (لمس المستوى بالذيل أو الإغلاق) ثم اكتمال النموذج بإغلاق خلف شمعة الكسر."""
    h, l, c = df["high"].values, df["low"].values, df["close"].values
    aH, aL = lv["aH"].values, lv["aL"].values
    hp = np.r_[np.nan, h[:-1]]
    lp = np.r_[np.nan, l[:-1]]
    newH = ~np.isnan(aH) & (h > aH) & (hp <= aH)
    newL = ~np.isnan(aL) & (l < aL) & (lp >= aL)
    if WATCH_WICK_ONLY:
        newH &= (c <= aH)
        newL &= (c >= aL)
    out, pendBull, pendBear = [], None, None   # (high, low, bar, level)
    for i in range(len(df)):
        if pendBull is not None and i > pendBull[2]:
            if i - pendBull[2] > MAX_CONFIRM:
                pendBull = None
            elif c[i] > pendBull[0]:
                if rsi_ok[i]:
                    out.append(ev(i, "كسر وهمي صاعد مكتمل", name, pendBull[3]))
                pendBull = None
            elif c[i] < pendBull[1]:
                pendBull = None
        if pendBear is not None and i > pendBear[2]:
            if i - pendBear[2] > MAX_CONFIRM:
                pendBear = None
            elif c[i] < pendBear[1]:
                out.append(ev(i, "كسر وهمي هابط مكتمل", name, pendBear[3]))
                pendBear = None
            elif c[i] > pendBear[0]:
                pendBear = None
        if newH[i]:
            pendBear = (h[i], l[i], i, aH[i])
            out.append(ev(i, "ترقب كسر وهمي هابط", name, aH[i]))
        if newL[i]:
            pendBull = (h[i], l[i], i, aL[i])
            out.append(ev(i, "ترقب كسر وهمي صاعد", name, aL[i]))
    return out


def role_events(df, lv, name, atr, rsi_ok):
    """تبادل الأدوار: إعادة اختبار قمة مخترقة (صارت دعم) أو قاع مكسور (صار مقاومة)."""
    o, h, l, c = (df[x].values for x in ("open", "high", "low", "close"))
    pc = np.r_[np.nan, c[:-1]]
    fS, fR = lv["fS"].values, lv["fR"].values
    tol = atr * RR_TOL_ATR
    bull = ~np.isnan(fS) & (l <= fS + tol) & (c > o) & (c > fS) & (pc > fS) & rsi_ok
    bear = ~np.isnan(fR) & (h >= fR - tol) & (c < o) & (c < fR) & (pc < fR)
    out = [ev(i, "تبادل أدوار صاعد (دعم)", name, fS[i]) for i in np.flatnonzero(bull)]
    out += [ev(i, "تبادل أدوار هابط (مقاومة)", name, fR[i]) for i in np.flatnonzero(bear)]
    return out


def rejection_events(df, levels, rsi_ok):
    o, h, l, c = (df[x] for x in ("open", "high", "low", "close"))
    body = (c - o).abs()
    upw = h - np.maximum(o, c)
    low_w = np.minimum(o, c) - l
    bull_base = (low_w > body * 1.5) & (low_w > upw * 1.8) & (c > (h + l) / 2)
    bear_base = (upw > body * 1.5) & (upw > low_w * 1.8) & (c < (h + l) / 2)
    tol = atr_series(df, ATR_LEN) * TOL_ATR
    out = []
    for name, lv in levels:
        sAL = lv["aL"].notna() & ((l - lv["aL"]).abs() <= tol) & (c > lv["aL"])
        sFS = lv["fS"].notna() & ((l - lv["fS"]).abs() <= tol) & (c > lv["fS"])
        rAH = lv["aH"].notna() & ((h - lv["aH"]).abs() <= tol) & (c < lv["aH"])
        rFR = lv["fR"].notna() & ((h - lv["fR"]).abs() <= tol) & (c < lv["fR"])
        for i in np.flatnonzero((bull_base & (sAL | sFS)).values):
            if not rsi_ok[i]:
                continue
            if sFS.values[i]:
                out.append(ev(i, "رفض صاعد عند دعم (قمة مخترقة)", name, lv["fS"].values[i]))
            else:
                out.append(ev(i, "رفض صاعد عند قاع", name, lv["aL"].values[i]))
        for i in np.flatnonzero((bear_base & (rAH | rFR)).values):
            if rFR.values[i]:
                out.append(ev(i, "رفض هابط عند مقاومة (قاع مكسور)", name, lv["fR"].values[i]))
            else:
                out.append(ev(i, "رفض هابط عند قمة", name, lv["aH"].values[i]))
    return out


def tidy(events):
    """إزالة التكرار: رفض عند مستوى معكوس إذا وُجد تبادل أدوار بنفس الشمعة والفريم + فترة تهدئة."""
    role_bull = {(e["i"], e["tf"]) for e in events if e["kind"].startswith("تبادل أدوار صاعد")}
    role_bear = {(e["i"], e["tf"]) for e in events if e["kind"].startswith("تبادل أدوار هابط")}
    out, last = [], {}
    for e in sorted(events, key=lambda x: x["i"]):
        k = e["kind"]
        if k == "رفض صاعد عند دعم (قمة مخترقة)" and (e["i"], e["tf"]) in role_bull:
            continue
        if k == "رفض هابط عند مقاومة (قاع مكسور)" and (e["i"], e["tf"]) in role_bear:
            continue
        if k.startswith(("رفض", "تبادل")):
            key = (k, e["tf"])
            if e["i"] - last.get(key, -999) <= COOLDOWN_BARS:
                continue
            last[key] = e["i"]
        out.append(e)
    # لا نكرر تنبيه على نفس المستوى والفاصل والنوع خلال فترة التهدئة
    res, last2 = [], {}
    for e in out:
        grp = ("break" if e["kind"] in ("اختراق قمة", "كسر قاع")
               else "fake" if "وهمي" in e["kind"] else "respect")
        key = (e["tf"], round(e["level"], 2), grp)
        if e["i"] - last2.get(key, -999) <= LEVEL_COOLDOWN_BARS:
            continue
        last2[key] = e["i"]
        res.append(e)
    return res


# ===================== التشغيل على سهم =====================
def marubozu_flags(o, h, l, c):
    """ماربوزو: جسم كبير وذيول صغيرة جدًا."""
    body = np.abs(c - o)
    rng = h - l
    upper = h - np.maximum(o, c)
    lower = np.minimum(o, c) - l
    base = (body > rng * MARU_BODY) & (upper < body * 0.2) & (lower < body * 0.2)
    return base & (c > o), base & (c < o)


def build_levels(df, ticker, loader, tz, sess_start):
    chart_sec = SECS[CHART_INTERVAL]
    src_h, daily, levels = None, None, []
    for rule, label, secs in HTF:
        if secs < chart_sec:
            continue
        if rule in ("1h", "4h"):
            if src_h is None:
                hh = loader(ticker, "1h", "730d")
                src_h = to_tz(hh, tz) if hh is not None else (df if chart_sec <= 3600 else None)
            if src_h is None:
                continue
            hdf = resample_session(src_h, 60 if rule == "1h" else 240, sess_start)
        else:
            if daily is None:
                d = loader(ticker, "1d", "5y")
                daily = to_tz(d, tz) if d is not None else None
            if daily is None:
                continue
            hdf = daily if rule == "D" else weekly_from_daily(
                daily, "W-THU" if ticker.endswith(".SR") else "W-FRI")
        lv = swings(hdf).shift(1)                          # آخر شمعة مغلقة فقط (بدون إعادة رسم)
        lv = lv.reindex(df.index, method="ffill")
        # صلاحية المستويات المعكوسة (قمة مخترقة/قاع مكسور) بعد الكسر
        window = pd.Timedelta(seconds=secs * RR_HTF_BARS)
        for col in ("fS", "fR"):
            s = lv[col]
            chg = s.notna() & (s != s.shift(1))
            t_chg = pd.Series(df.index, index=df.index).where(chg).ffill()
            age = pd.Series(df.index, index=df.index) - t_chg
            lv[col] = s.where(age <= window)
        levels.append((label, secs, lv))
    return levels


def run_symbol(ticker, name, loader=load):
    tz, sess_start = market(ticker)
    raw = loader(ticker, CHART_INTERVAL, PERIODS[CHART_INTERVAL])
    if raw is None or len(raw) < 100:
        print(f"⚠️ لا توجد بيانات كافية لـ {ticker}")
        return None, None
    df = to_tz(raw, tz)
    step = pd.Timedelta(seconds=SECS[CHART_INTERVAL])
    df = df[df.index + step <= pd.Timestamp.now(tz="UTC")].copy()      # بدون الشمعة المفتوحة
    rsi_ok = np.ones(len(df), dtype=bool)      # بدون فلتر RSI
    atr_s = atr_series(df, ATR_LEN)
    atr = atr_s.values
    # أعمدة قياس جودة الشمعة (للدرجة)
    rng_ = (df["high"] - df["low"]).replace(0, np.nan)
    df["_up"] = df["close"] >= df["low"] + 0.7 * rng_
    df["_dn"] = df["close"] <= df["low"] + 0.3 * rng_
    df["_body"] = (df["close"] - df["open"]).abs() / rng_
    if USE_VOLUME and "volume" in df.columns:
        df["_vr"] = df["volume"] / df["volume"].rolling(20).mean().replace(0, np.nan)
    else:
        df["_vr"] = np.nan
    df["_atr"] = atr_s
    mb, mr = marubozu_flags(df["open"].values, df["high"].values, df["low"].values, df["close"].values)
    df["_mb"], df["_mr"] = mb, mr

    levels = build_levels(df, ticker, loader, tz, sess_start)
    events = []
    for label, secs, lv in levels:
        events += htf_break_events(df, lv, label)
        events += fake_events(df, lv, label, rsi_ok)
        events += role_events(df, lv, label, atr, rsi_ok)
    events += rejection_events(df, [(lab, lv) for lab, _, lv in levels], rsi_ok)
    return df, tidy(events)


# ===================== التنبيهات =====================
def score_event(df, e):
    i, kind = e["i"], e["kind"]
    bullish = ("صاعد" in kind) or kind.startswith("اختراق")
    pts = TF_PTS.get(e["tf"], 1)                                   # وزن الفريم
    pts += 1 if (df["_up"].values[i] if bullish else df["_dn"].values[i]) else 0   # إغلاق قوي بقرب القمة/القاع
    b = df["_body"].values[i]
    pts += 1 if (not np.isnan(b) and b >= 0.5) else 0              # جسم الشمعة كبير
    vr = df["_vr"].values[i]
    if not np.isnan(vr):
        pts += 2 if vr >= 2.5 else 1 if vr >= 1.5 else 0           # حجم تداول مرتفع
    if kind in ("اختراق قمة", "كسر قاع"):
        a = df["_atr"].values[i]
        if not np.isnan(a) and abs(df["close"].values[i] - e["level"]) >= 0.25 * a:
            pts += 1                                               # اختراق حاسم وليس بالكاد
    if "مكتمل" in kind:
        pts += 1                                                   # نموذج مكتمل
    return pts


def build_alerts(df, name, ticker, events):
    step = pd.Timedelta(seconds=SECS[CHART_INTERVAL])
    rows = {}
    for e in events:
        if not SEND_WATCH and e["kind"].startswith("ترقب"):
            continue
        rows.setdefault(e["i"], []).append(e)
    out = []
    for i, evs in sorted(rows.items()):
        evs = sorted(evs, key=lambda e: (TF_RANK.get(e["tf"], 9), e["kind"]))
        score = max(score_event(df, e) for e in evs) + min(2, len({e["tf"] for e in evs}) - 1)   # + تعدد الفريمات
        score = int(min(10, score))
        t = (df.index[i] + step).tz_convert("Asia/Riyadh")      # وقت إغلاق الشمعة بتوقيت السعودية
        out.append({"السهم": name, "الرمز": ticker,
                    "السعر": round(float(df["close"].values[i]), 2),
                    "الوقت (السعودية)": t.strftime("%H:%M"),
                    "التاريخ": t.strftime("%Y-%m-%d"),
                    "_vr": float(df["_vr"].values[i]), "_maru": int(df["_mb"].values[i]) - int(df["_mr"].values[i]),
                    "_score": score, "_t": t, "_i": i, "_dl": df.index[i].strftime("%Y-%m-%d"),
                    "_events": [(e["kind"], e["tf"], e["level"]) for e in evs]})
    return pd.DataFrame(out)


def format_alert(r):
    lines = [f'{r["السهم"]} ({r["الرمز"]})',
             f'📅 التاريخ: {r["التاريخ"]}',
             f'🕒 الوقت: {r["الوقت (السعودية)"]} (توقيت السعودية)',
             f'💰 السعر: {r["السعر"]}   |   ⏱ إغلاق شمعة {NAMES[CHART_INTERVAL]}',
             f'⭐ الجودة: {r["_score"]}/10']
    if not np.isnan(r["_vr"]) and r["_vr"] >= VOL_MULT:
        lines.append(f'📊 شمعة أحجام عالية (×{r["_vr"]:.1f} من المتوسط)')
    if r["_maru"] != 0:
        lines.append('🕯 شمعة ماربوزو ' + ('صاعدة' if r["_maru"] > 0 else 'هابطة'))
    lines.append('🔔 الحدث:')
    for kind, tf, lvl in r["_events"]:
        lines.append(f'• {kind} | الفاصل: {tf} | المستوى: {lvl:.2f}')
    return "\n".join(lines)


# ===================== الشارت =====================
import re

_AR_RUN = re.compile(r"([\u0600-\u06FF\u0750-\u077F]+)")
_MIRROR = str.maketrans("()[]{}", ")(][}{")

KIND_EN = {
    "اختراق قمة": "High Break", "كسر قاع": "Low Break",
    "ترقب كسر وهمي صاعد": "Bull Fakeout Watch", "ترقب كسر وهمي هابط": "Bear Fakeout Watch",
    "كسر وهمي صاعد مكتمل": "Bull Fakeout Confirmed", "كسر وهمي هابط مكتمل": "Bear Fakeout Confirmed",
    "تبادل أدوار صاعد (دعم)": "Role Reversal (Support)", "تبادل أدوار هابط (مقاومة)": "Role Reversal (Resistance)",
    "رفض صاعد عند دعم (قمة مخترقة)": "Bull Rejection @ Flipped Support",
    "رفض صاعد عند قاع": "Bull Rejection @ Low",
    "رفض هابط عند مقاومة (قاع مكسور)": "Bear Rejection @ Flipped Resistance",
    "رفض هابط عند قمة": "Bear Rejection @ High",
}
TF_EN = {"1س": "1H", "4س": "4H", "يومي": "Daily", "أسبوعي": "Weekly"}

_reshaper = None
_reshaper_failed = False


def _shape(x):
    """تشبيك حروف العربي. إذا المكتبة غير مثبتة يثبتها تلقائيًا."""
    global _reshaper, _reshaper_failed
    if _reshaper is None and not _reshaper_failed:
        try:
            try:
                import arabic_reshaper
            except ImportError:
                import subprocess, sys
                subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "arabic-reshaper"])
                import arabic_reshaper
            _reshaper = arabic_reshaper
        except Exception as ex:
            _reshaper_failed = True
            print("⚠️ تعذر تحميل arabic-reshaper، الحروف ستظهر متقطعة:", ex)
    return _reshaper.reshape(x) if _reshaper is not None else x


def _ar_manual(s):
    """ترتيب بصري يدوي للعربي (من اليمين لليسار) لمحركات رسم لا تدعم العربي."""
    words = []
    for w in s.split(" "):
        if _AR_RUN.search(w):
            vis = []
            for p in _AR_RUN.split(w):
                if not p:
                    continue
                vis.append(_shape(p)[::-1] if _AR_RUN.fullmatch(p) else p.translate(_MIRROR))
            words.append("".join(vis[::-1]))
        else:
            words.append(w)
    return " ".join(words[::-1])


def ar(s):
    return s if CHART_TEXT == "ar_native" else _ar_manual(s)


def chart_label(kind, tf, lvl):
    if CHART_TEXT == "en":
        return f"{KIND_EN.get(kind, kind)} | {TF_EN.get(tf, tf)} | {lvl:.2f}"
    return ar(f"{kind} | {tf} | {lvl:.2f}")


def chart_title(name, ticker, t_alert):
    ts = t_alert.strftime("%Y-%m-%d %H:%M")
    if CHART_TEXT == "en":
        return f"{ticker} | {CHART_INTERVAL} candle | {ts} (KSA time)"
    return ar(f"{name} ({ticker}) | شمعة {NAMES[CHART_INTERVAL]} | {ts} (توقيت السعودية)")


def make_chart(df, i, events, name, ticker, t_alert):
    from matplotlib.figure import Figure
    lo = max(0, i - CHART_BARS + 1)
    w = df.iloc[lo:i + 1]
    n = len(w)
    x = np.arange(n)
    o, h, l, c = (w[k].values for k in ("open", "high", "low", "close"))
    mb, mr = marubozu_flags(o, h, l, c)
    vr = w["_vr"].values if "_vr" in w.columns else np.full(n, np.nan)
    hv = np.nan_to_num(vr, nan=0.0) >= VOL_MULT
    face, edge = [], []
    for k_ in range(n):
        if mb[k_]:
            face.append("#16a34a"); edge.append("#16a34a")        # ماربوزو صاعد: أخضر كامل
        elif mr[k_]:
            face.append("#dc2626"); edge.append("#dc2626")        # ماربوزو هابط: أحمر كامل
        elif hv[k_]:
            face.append("#00008B"); edge.append("#00008B")        # شمعة أحجام: أزرق داكن
        elif c[k_] >= o[k_]:
            face.append("#ffffff"); edge.append("#000000")        # شمعة صاعدة: أبيض
        else:
            face.append("#000000"); edge.append("#000000")        # شمعة هابطة: أسود

    fig = Figure(figsize=(10, 6.2), dpi=110)
    ax = fig.add_subplot(111)
    ax.vlines(x, l, h, colors=edge, linewidth=1.1, zorder=2)
    ax.bar(x, np.maximum(np.abs(c - o), (h.max() - l.min()) * 0.002), bottom=np.minimum(o, c),
           width=0.65, color=face, edgecolor=edge, linewidth=0.9, zorder=3)
    ax.axvspan(n - 1.5, n - 0.5, color="#ffd54f", alpha=0.35, zorder=1)

    seen, k = set(), 0
    levels_used = []
    for kind, tf, lvl in events:
        key = (round(lvl, 4), tf)
        if key in seen or k >= 5:
            continue
        seen.add(key)
        bullish = ("صاعد" in kind) or kind.startswith("اختراق")
        color = "#0b6e3a" if bullish else "#b3261e"
        ax.axhline(lvl, color=color, linestyle="--", linewidth=1.6, zorder=4)
        side_right = (k % 2 == 0)
        ax.annotate(chart_label(kind, tf, lvl), xy=(n - 1 if side_right else 0, lvl),
                    xytext=(-4 if side_right else 4, 4), textcoords="offset points",
                    ha="right" if side_right else "left", va="bottom", fontsize=10, color=color,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=color, alpha=0.9), zorder=6)
        levels_used.append(lvl)
        k += 1

    ymin = min([l.min()] + levels_used)
    ymax = max([h.max()] + levels_used)
    pad = (ymax - ymin) * 0.08 or ymax * 0.01
    ax.set_ylim(ymin - pad, ymax + pad)
    ax.set_xlim(-1, n + 1)

    idx_r = w.index.tz_convert("Asia/Riyadh")
    ticks = list(range(0, n, max(1, n // 7)))
    ax.set_xticks(ticks)
    ax.set_xticklabels([idx_r[j].strftime("%m/%d\n%H:%M") for j in ticks], fontsize=9)
    ax.yaxis.tick_right()
    ax.grid(True, color="#e6e6e6", linewidth=0.7, zorder=0)
    ax.set_title(chart_title(name, ticker, t_alert), fontsize=12)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    return buf.getvalue()


# ===================== تيليجرام =====================
def _tg(method, data, files=None):
    import requests, time
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    for _ in range(3):
        try:
            r = requests.post(url, data=data, files=files, timeout=40)
        except Exception as ex:
            print("⚠️ خطأ اتصال بتيليجرام:", ex)
            time.sleep(3)
            continue
        if r.ok:
            return True
        if r.status_code == 429:
            time.sleep(r.json().get("parameters", {}).get("retry_after", 5) + 1)
            continue
        print("⚠️ تيليجرام رفض الطلب:", r.status_code, r.text[:200])
        return False
    return False


def send_telegram(text):
    return _tg("sendMessage", {"chat_id": CHAT_ID, "text": text[:4000]})


def send_photo(png, caption):
    return _tg("sendPhoto", {"chat_id": CHAT_ID, "caption": caption[:1000]},
               files={"photo": ("chart.png", png, "image/png")})


def send_alert(r, dfs):
    text = format_alert(r)
    if SEND_CHARTS:
        try:
            png = make_chart(dfs[r["الرمز"]], r["_i"], r["_events"], r["السهم"], r["الرمز"], r["_t"])
            if len(text) <= 1000:
                if send_photo(png, text):
                    return True
            elif send_photo(png, f'{r["السهم"]} ({r["الرمز"]}) | {r["التاريخ"]} {r["الوقت (السعودية)"]}'):
                return send_telegram(text)
        except Exception as ex:
            print("⚠️ تعذر رسم الشارت:", ex)
    return send_telegram(text)


# ===================== تحميل مع كاش للبيانات الأطول =====================
_cache = {}


def cached_load(ticker, interval, period):
    import time
    if interval in ("1d", "1h") and period in ("5y", "730d"):
        hit = _cache.get((ticker, interval))
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        d = load(ticker, interval, period)
        _cache[(ticker, interval)] = (time.time(), d)
        return d
    return load(ticker, interval, period)


def scan_all():
    frames, dfs = [], {}
    for tkr, nm in SYMBOLS.items():
        try:
            df, events = run_symbol(tkr, nm, loader=cached_load)
            if df is None:
                continue
            a = build_alerts(df, nm, tkr, events)
            dfs[tkr] = df
            if not a.empty:
                frames.append(a)
        except Exception as ex:
            print(f"⚠️ خطأ في {tkr}: {ex}")
    if not frames:
        return pd.DataFrame(), dfs
    return pd.concat(frames, ignore_index=True).sort_values("_t").reset_index(drop=True), dfs


def in_replay(r):
    if not REPLAY_RANGES:
        return False
    lo, hi = REPLAY_RANGES["SA" if r["الرمز"].endswith(".SR") else "US"]
    return lo <= r["_dl"] <= hi


def summary_text(sel):
    kinds = pd.Series([k for evs in sel["_events"] for k, _, _ in evs]).value_counts()
    stocks = sel["السهم"].value_counts()
    return ("📊 ملخص الإعادة\nحسب النوع:\n" + "\n".join(f"• {k}: {v}" for k, v in kinds.items())
            + "\n\nحسب السهم:\n" + "\n".join(f"• {k}: {v}" for k, v in stocks.items()))


def main():
    """الوضع القديم (حلقة طويلة). غير مستخدم عندما RUN_ONCE = True."""
    import time
    ok = send_telegram(f"✅ بدأ اختبار المؤشر على {len(SYMBOLS)} أسهم | إشارات على شمعة {NAMES[CHART_INTERVAL]} | "
                       f"قمم وقيعان: 1س/4س/يومي/أسبوعي | التأكيد بإغلاق شمعة {NAMES[CHART_INTERVAL]} | "
                       f"الحساسية {ZZ_MULT} | أقل جودة {MIN_SCORE}/10")
    if not ok:
        print("❌ فشل الإرسال لتيليجرام. تأكد من التوكن ورقم المحادثة، وأنك ضغطت Start في البوت.")
        return
    alerts, dfs = scan_all()
    sent = set()
    if alerts.empty:
        print("لا توجد تنبيهات في البيانات الحالية.")
    else:
        print("توزيع درجات الجودة (كل التنبيهات قبل الفلترة):")
        print(alerts["_score"].value_counts().sort_index().to_string())
        print(f"المقبول (الدرجة ≥ {MIN_SCORE}): {(alerts['_score'] >= MIN_SCORE).sum()} من {len(alerts)}")
        if REPLAY_RANGES:
            good = alerts[alerts["_score"] >= MIN_SCORE]
            sel = good[good.apply(in_replay, axis=1)].tail(MAX_REPLAY) if len(good) else good
            print(f"إعادة {len(sel)} تنبيه...")
            send_telegram(f"🧪 إعادة التنبيهات: السعودي {REPLAY_RANGES['SA'][0]} → {REPLAY_RANGES['SA'][1]} | "
                          f"الأمريكي {REPLAY_RANGES['US'][0]} → {REPLAY_RANGES['US'][1]} ({len(sel)} تنبيه)")
            for _, r in sel.iterrows():
                send_alert(r, dfs)
                time.sleep(1.5)
            if len(sel):
                txt = summary_text(sel)
                print(txt)
                send_telegram(txt)
        sent.update(alerts["الرمز"] + "|" + alerts["_t"].astype(str))

    if not LIVE:
        print("انتهت الإعادة.")
        return
    print(f"🔴 المتابعة الحية تعمل لمدة {LIVE_HOURS} ساعات. أوقفها بزر ■ في كولاب.")
    end = time.time() + LIVE_HOURS * 3600
    try:
        while time.time() < end:
            time.sleep(CHECK_EVERY_SEC)
            alerts, dfs = scan_all()
            if alerts.empty:
                continue
            now = pd.Timestamp.now(tz="UTC")
            for _, r in alerts.iterrows():
                k = f'{r["الرمز"]}|{r["_t"]}'
                if k in sent:
                    continue
                sent.add(k)
                if r["_score"] < MIN_SCORE:
                    continue
                if (now - r["_t"]).total_seconds() / 60 <= LIVE_MAX_AGE_MIN:
                    send_alert(r, dfs)
                    print("📨", r["السهم"], [e[:2] for e in r["_events"]], r["الوقت (السعودية)"])
                    time.sleep(1.5)
    except KeyboardInterrupt:
        print("تم الإيقاف.")


# ===================== وضع الفحص الواحد (للتشغيل المجدول كل 30 دقيقة) =====================
import json

RUN_ONCE = True                  # True = فحص واحد ثم خروج (للتشغيل المجدول). False = الحلقة الطويلة القديمة
STATE_FILE = "sent_state.json"   # يحفظ التنبيهات المرسلة عشان ما تتكرر بين التشغيلات
ONCE_MAX_AGE_MIN = 90            # لا نرسل إلا تنبيهات أحدث من هذا العمر (بالدقايق)
HEARTBEAT = True                 # رسالة "الفاحص شغّال" عند بداية جلسة كل سوق


def _in_session(ticker, now_utc):
    """هل سوق هذا السهم مفتوح الآن (مع 45 دقيقة بعد الإغلاق لالتقاط آخر شمعة)؟"""
    tz, start_min = market(ticker)
    t = now_utc.tz_convert(tz)
    sa = ticker.endswith(".SR")
    day_ok = (t.weekday() in (6, 0, 1, 2, 3)) if sa else (t.weekday() <= 4)   # السعودي: أحد-خميس | الأمريكي: اثنين-جمعة
    end_min = (15 * 60 if sa else 16 * 60) + 45
    mins = t.hour * 60 + t.minute
    return day_ok and start_min <= mins <= end_min


def _load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            st = json.load(f)
        return set(st.get("sent", [])), dict(st.get("hb", {}))
    except Exception:
        return set(), {}


def _save_state(sent, hb):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"sent": sorted(sent)[-6000:], "hb": hb}, f, ensure_ascii=False)


def run_once():
    import time
    global SYMBOLS
    now = pd.Timestamp.now(tz="UTC")
    full = SYMBOLS
    active = {k: v for k, v in full.items() if _in_session(k, now)}
    print(f"الأسهم في الجلسة الآن: {len(active)} من {len(full)}")
    if not active:
        print("لا يوجد سوق مفتوح الآن. انتهى.")
        return
    sent, hb = _load_state()

    if HEARTBEAT:
        for mk, label, tz in (("SA", "السعودي", "Asia/Riyadh"), ("US", "الأمريكي", "America/New_York")):
            n_mk = sum(1 for k in active if k.endswith(".SR") == (mk == "SA"))
            today = now.tz_convert(tz).strftime("%Y-%m-%d")
            if n_mk and hb.get(mk) != today:
                send_telegram(f"🟢 الفاحص شغّال: بدأت جلسة السوق {label} ({n_mk} سهم) | {today}")
                hb[mk] = today

    SYMBOLS = active
    try:
        alerts, dfs = scan_all()
    except Exception as ex:
        send_telegram(f"⚠️ خطأ في الفحص: {ex}")
        raise
    finally:
        SYMBOLS = full

    n_sent = 0
    if not alerts.empty:
        for _, r in alerts.iterrows():
            k = f'{r["الرمز"]}|{r["_t"]}'
            if k in sent:
                continue
            sent.add(k)
            age = (now - r["_t"]).total_seconds() / 60
            if r["_score"] >= MIN_SCORE and age <= ONCE_MAX_AGE_MIN:
                send_alert(r, dfs)
                n_sent += 1
                print("📨", r["السهم"], [e[:2] for e in r["_events"]], r["الوقت (السعودية)"])
                time.sleep(1.5)
    _save_state(sent, hb)
    print(f"تم الفحص. تنبيهات مرسلة: {n_sent}")


if RUN_ONCE:
    run_once()
else:
    main()
