
import io
import re

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from core.candles import marubozu_flags


_AR_RUN = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]+")

_MIRROR = str.maketrans({
    "(": ")", ")": "(",
    "[": "]", "]": "[",
    "{": "}", "}": "{",
    "<": ">", ">": "<"
})

KIND_EN = {
    "اختراق قمة": "High Breakout",
    "كسر قاع": "Low Breakdown",
    "اختراق مقاومة": "Resistance Break",
    "كسر دعم": "Support Break",
    "اختراق كاذب": "False Breakout",
    "كسر كاذب": "False Breakdown",
    "إعادة اختبار": "Retest",
    "انعكاس دور": "Role Reversal",
    "رفض سعري صاعد": "Bullish Rejection",
    "رفض سعري هابط": "Bearish Rejection"
}

TF_EN = {
    "1س": "1H",
    "4س": "4H",
    "يومي": "Daily",
    "أسبوعي": "Weekly"
}


def _ar_manual(text):
    words = str(text).split(" ")
    words = [
        word[::-1] if _AR_RUN.search(word) else word
        for word in words[::-1]
    ]
    return " ".join(words).translate(_MIRROR)


def _shape(text):
    text = str(text)

    try:
        import arabic_reshaper
        from bidi.algorithm import get_display

        reshaped = arabic_reshaper.reshape(text)
        return get_display(reshaped, base_dir="R")

    except Exception:
        return _ar_manual(text)


def ar(text, mode="ar_manual"):
    if mode == "en":
        return str(text)
    return _shape(text)


def chart_label(kind, mode="ar_manual"):
    if mode == "en":
        return KIND_EN.get(kind, kind)
    return ar(kind, mode)


def chart_title(name, ticker, t_alert, mode="ar_manual"):
    try:
        t = pd.Timestamp(t_alert)

        if t.tzinfo is None:
            t = t.tz_localize("Asia/Riyadh")
        else:
            t = t.tz_convert("Asia/Riyadh")

        time_text = t.strftime("%Y-%m-%d %H:%M")
    except Exception:
        time_text = str(t_alert)

    if mode == "en":
        return f"{name} ({ticker}) | {time_text}"

    return ar(f"{name} ({ticker}) | {time_text}", mode)


def make_chart(df, i, events, name, ticker, t_alert, config):
    from matplotlib.patches import FancyBboxPatch

    if df is None or df.empty or i < 0 or i >= len(df):
        return None

    bars = max(50, int(config.CHART_BARS))
    start = max(0, i - bars + 1)
    view = df.iloc[start:i + 1].copy()

    required = ["open", "high", "low", "close"]
    if view.empty or any(col not in view.columns for col in required):
        return None

    o = view["open"].to_numpy(dtype=float)
    h = view["high"].to_numpy(dtype=float)
    l = view["low"].to_numpy(dtype=float)
    c = view["close"].to_numpy(dtype=float)

    valid = (
        np.isfinite(o) & np.isfinite(h)
        & np.isfinite(l) & np.isfinite(c)
    )
    if not valid.any():
        return None

    last = float(c[-1])
    previous = float(c[-2]) if len(c) > 1 else last
    change = ((last / previous) - 1) * 100 if previous else 0

    if "volume" in view.columns:
        volume = view["volume"].fillna(0).to_numpy(dtype=float)
        volume_avg = (
            view["volume"].rolling(20).mean().to_numpy(dtype=float)
        )
        high_volume = (
            np.isfinite(volume_avg)
            & (volume_avg > 0)
            & (volume >= volume_avg * config.VOL_MULT)
        )
    else:
        volume = np.zeros(len(view))
        volume_avg = np.zeros(len(view))
        high_volume = np.zeros(len(view), dtype=bool)

    mb, mr = marubozu_flags(
        o, h, l, c, config.MARU_BODY
    )

    mode = config.CHART_TEXT

    def rtl(value):
        return ar(str(value), "ar")

    def money(value):
        return f"{value:,.2f}"

    def panel(x, y, w, h, color="#102743"):
        patch = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.008,rounding_size=0.018",
            transform=fig.transFigure,
            facecolor=color,
            edgecolor="#D5A63C",
            linewidth=0.8,
            zorder=10
        )
        fig.add_artist(patch)

    fig = Figure(
        figsize=(16, 10),
        dpi=160,
        facecolor="#F5F7FA"
    )

    fig.text(
        0.045, 0.955, "RASED",
        fontsize=27, fontweight="bold",
        color="#FFFFFF",
        bbox=dict(
            boxstyle="round,pad=0.5",
            facecolor="#102743",
            edgecolor="#D5A63C",
            linewidth=1.5
        ),
        zorder=20
    )

    fig.text(
        0.35, 0.965,
        rtl(f"{name} | {ticker}"),
        fontsize=21, fontweight="bold",
        color="#102743",
        ha="center", va="center",
        zorder=20
    )

    fig.text(
        0.94, 0.965,
        f"{money(last)}",
        fontsize=22, fontweight="bold",
        color="#087D50" if change >= 0 else "#C62828",
        ha="right", va="center",
        zorder=20
    )

    fig.text(
        0.94, 0.925,
        f"{change:+.2f}%",
        fontsize=13, fontweight="bold",
        color="#087D50" if change >= 0 else "#C62828",
        ha="right", va="center",
        zorder=20
    )

    fig.text(
        0.50, 0.905,
        rtl("تحليل فني آلي | منصة راصد"),
        fontsize=10,
        color="#64748B",
        ha="center"
    )

    ax = fig.add_axes([0.055, 0.365, 0.87, 0.48])
    ax.set_facecolor("#FFFFFF")

    x = np.arange(len(view))
    width = 0.62

    for j in range(len(view)):
        if not valid[j]:
            continue

        bullish = c[j] >= o[j]
        color = "#159766" if bullish else "#E34B45"
        edge = color

        if high_volume[j]:
            color = "#173A63"
            edge = "#173A63"

        if mb[j]:
            color = "#087D50"
            edge = "#087D50"
        elif mr[j]:
            color = "#C62828"
            edge = "#C62828"

        ax.vlines(
            x[j], l[j], h[j],
            color="#263238",
            linewidth=0.9,
            zorder=2
        )

        body_low = min(o[j], c[j])
        body_height = max(
            abs(c[j] - o[j]),
            max(abs(c[j]) * 0.0001, 0.00001)
        )

        ax.add_patch(
            Rectangle(
                (x[j] - width / 2, body_low),
                width,
                body_height,
                facecolor=color,
                edgecolor=edge,
                linewidth=0.8,
                zorder=3
            )
        )

        if j == len(view) - 1:
            ax.add_patch(
                Rectangle(
                    (x[j] - width / 2 - 0.08, body_low),
                    width + 0.16,
                    body_height,
                    facecolor="none",
                    edgecolor="#D69E36",
                    linewidth=2,
                    zorder=5
                )
            )

    event_levels = []

    for event in events or []:
        try:
            if isinstance(event, dict):
                kind = str(event["kind"])
                tf = str(event.get("tf", ""))
                level = float(event["level"])
            else:
                kind, tf, level = event
                kind = str(kind)
                tf = str(tf)
                level = float(level)

            if not np.isfinite(level):
                continue

            if any(
                abs(level - item[2]) <= max(abs(level) * 0.0001, 0.00001)
                for item in event_levels
            ):
                continue

            event_levels.append((kind, tf, level))

        except (ValueError, TypeError, KeyError):
            continue

    event_levels = event_levels[:5]

    for kind, tf, level in event_levels:
        lower_kind = kind.lower()

        if any(word in kind for word in ("دعم", "قاع", "كسر")):
            color = "#087D50"
            level_name = "دعم"
        elif any(word in kind for word in ("مقاومة", "قمة", "اختراق")):
            color = "#D97706"
            level_name = "مقاومة"
        else:
            color = "#2563EB"
            level_name = "مستوى فني"

        ax.axhline(
            level,
            color=color,
            linestyle="--",
            linewidth=1.25,
            alpha=0.85,
            zorder=1
        )

        label = chart_label(kind, mode)
        tf_label = TF_EN.get(tf, tf) if mode == "en" else tf

        ax.annotate(
            f"{label} | {tf_label}",
            xy=(len(view) - 1, level),
            xytext=(10, 8),
            textcoords="offset points",
            fontsize=8,
            color=color,
            bbox=dict(
                boxstyle="round,pad=0.3",
                facecolor="white",
                edgecolor=color,
                alpha=0.95
            ),
            clip_on=False
        )

    ax.axhline(
        last,
        color="#D69E36",
        linestyle=":",
        linewidth=1.2,
        alpha=0.9
    )

    ax.set_xlim(-1, len(view) + 2)

    price_min = np.nanmin(l)
    price_max = np.nanmax(h)
    price_range = price_max - price_min

    if np.isfinite(price_range) and price_range > 0:
        margin = price_range * 0.09
        ax.set_ylim(price_min - margin, price_max + margin)

    ax.yaxis.tick_right()
    ax.grid(
        True,
        linestyle=":",
        linewidth=0.65,
        alpha=0.35,
        color="#94A3B8"
    )

    tick_count = min(8, len(view))
    positions = np.linspace(
        0, len(view) - 1, tick_count, dtype=int
    )

    labels = []
    for pos in positions:
        timestamp = pd.Timestamp(view.index[pos])
        if timestamp.tzinfo is None:
            timestamp = timestamp.tz_localize("UTC")
        timestamp = timestamp.tz_convert("Asia/Riyadh")
        labels.append(timestamp.strftime("%m/%d\n%H:%M"))

    ax.set_xticks(positions)
    ax.set_xticklabels(labels, fontsize=8)
    ax.tick_params(axis="y", labelsize=9)
    ax.set_title(
        rtl("حركة السعر والمستويات الفنية"),
        fontsize=13,
        fontweight="bold",
        color="#102743",
        pad=14
    )

    for spine in ax.spines.values():
        spine.set_color("#D8DEE8")

    # منطقة حجم التداول
    axv = fig.add_axes([0.055, 0.255, 0.87, 0.085])
    axv.set_facecolor("#FFFFFF")

    for j in range(len(view)):
        color = "#159766" if c[j] >= o[j] else "#E34B45"
        if high_volume[j]:
            color = "#173A63"

        axv.bar(
            j, volume[j],
            width=0.62,
            color=color,
            alpha=0.9
        )

    axv.set_xlim(-1, len(view) + 2)
    axv.set_xticks([])
    axv.set_yticks([])
    axv.grid(axis="y", alpha=0.2)

    for spine in axv.spines.values():
        spine.set_color("#D8DEE8")

    # حساب قوة الحجم الفعلية
    volume_ratio = None
    if len(volume_avg) and np.isfinite(volume_avg[-1]) and volume_avg[-1] > 0:
        volume_ratio = volume[-1] / volume_avg[-1]

    # الاتجاه العام بناءً على متوسط 20 شمعة
    sma20 = view["close"].rolling(20).mean().iloc[-1]
    if pd.notna(sma20):
        trend = "صاعد" if last > sma20 else "هابط" if last < sma20 else "محايد"
    else:
        trend = "بيانات غير كافية"

    # البطاقات السفلية
    card_y = 0.075
    card_h = 0.145

    cards = [
        (0.055, 0.205, "الملخص الفني"),
        (0.275, 0.205, "العوامل الفنية"),
        (0.495, 0.205, "قوة الحجم"),
        (0.715, 0.210, "الاتجاه العام")
    ]

    for cx, cw, heading in cards:
        panel(cx, card_y, cw, card_h)

        fig.text(
            cx + cw / 2,
            card_y + card_h - 0.035,
            rtl(heading),
            fontsize=12,
            fontweight="bold",
            color="#F4C95D",
            ha="center",
            zorder=15
        )

    # الملخص
    fig.text(
        0.055 + 0.205 / 2,
        card_y + 0.065,
        rtl(f"السعر الحالي: {money(last)}"),
        fontsize=10,
        color="white",
        ha="center",
        zorder=15
    )

    fig.text(
        0.055 + 0.205 / 2,
        card_y + 0.027,
        rtl(f"التغير: {change:+.2f}%"),
        fontsize=10,
        color="#36D399" if change >= 0 else "#FF7777",
        ha="center",
        zorder=15
    )

    # عدد العوامل الفنية
    fig.text(
        0.275 + 0.205 / 2,
        card_y + 0.070,
        rtl(f"{len(events or [])} عوامل مرصودة"),
        fontsize=13,
        fontweight="bold",
        color="white",
        ha="center",
        zorder=15
    )

    fig.text(
        0.275 + 0.205 / 2,
        card_y + 0.030,
        rtl("حسب الإشارات المكتشفة"),
        fontsize=9,
        color="#CBD5E1",
        ha="center",
        zorder=15
    )

    # قوة الحجم
    volume_text = (
        f"{volume_ratio:.2f}x"
        if volume_ratio is not None
        else "غير متاح"
    )

    fig.text(
        0.495 + 0.205 / 2,
        card_y + 0.070,
        volume_text,
        fontsize=19,
        fontweight="bold",
        color="#36D399" if volume_ratio and volume_ratio >= 1.5 else "white",
        ha="center",
        zorder=15
    )

    fig.text(
        0.495 + 0.205 / 2,
        card_y + 0.030,
        rtl("مقارنة بمتوسط 20 شمعة"),
        fontsize=9,
        color="#CBD5E1",
        ha="center",
        zorder=15
    )

    # الاتجاه العام
    fig.text(
        0.715 + 0.210 / 2,
        card_y + 0.065,
        rtl(trend),
        fontsize=17,
        fontweight="bold",
        color="#36D399" if trend == "صاعد" else "#FF7777" if trend == "هابط" else "white",
        ha="center",
        zorder=15
    )

    fig.text(
        0.715 + 0.210 / 2,
        card_y + 0.027,
        rtl("مقارنة بمتوسط 20 شمعة"),
        fontsize=9,
        color="#CBD5E1",
        ha="center",
        zorder=15
    )

    # التذييل
    fig.text(
        0.5, 0.035,
        "RASED  |  " + rtl("تحليل احترافي .. رؤية أوضح للسوق"),
        fontsize=11,
        fontweight="bold",
        color="#102743",
        ha="center",
        zorder=20
    )

    fig.text(
        0.95, 0.012,
        rtl("البيانات الفنية لا تمثل ضماناً للنتائج"),
        fontsize=7,
        color="#64748B",
        ha="right"
    )

    buffer = io.BytesIO()

    fig.savefig(
        buffer,
        format="png",
        dpi=160,
        facecolor="#F5F7FA",
        bbox_inches="tight"
    )

    buffer.seek(0)
    image = buffer.getvalue()
    return image
