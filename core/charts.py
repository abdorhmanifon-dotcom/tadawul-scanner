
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
    from matplotlib.lines import Line2D

    if df is None or df.empty or i < 0 or i >= len(df):
        return None

    bars = max(50, int(config.CHART_BARS))
    view = df.iloc[max(0, i - bars + 1):i + 1].copy()

    if view.empty:
        return None

    required = ["open", "high", "low", "close"]
    if any(col not in view.columns for col in required):
        return None

    o = view["open"].to_numpy(dtype=float)
    h = view["high"].to_numpy(dtype=float)
    l = view["low"].to_numpy(dtype=float)
    c = view["close"].to_numpy(dtype=float)

    if not np.isfinite(c).any():
        return None

    last = float(c[-1])
    prev = float(c[-2]) if len(c) > 1 else last
    change = (last / prev - 1) * 100 if prev else 0

    mode = config.CHART_TEXT

    def tx(value):
        return ar(str(value), mode)

    def fmt(value):
        return f"{value:,.2f}"

    navy = "#102943"
    navy2 = "#183B5B"
    gold = "#D5A642"
    green = "#15966A"
    red = "#D95752"
    blue = "#2866A0"
    muted = "#718096"
    bg = "#F1F4F8"
    white = "#FFFFFF"
    border = "#DCE3EC"

    volume = (
        view["volume"].fillna(0).to_numpy(dtype=float)
        if "volume" in view.columns
        else np.zeros(len(view))
    )

    vavg = (
        view["volume"].rolling(20).mean().to_numpy(dtype=float)
        if "volume" in view.columns
        else np.full(len(view), np.nan)
    )

    vr = (
        volume[-1] / vavg[-1]
        if len(vavg) and np.isfinite(vavg[-1]) and vavg[-1] > 0
        else None
    )

    high_volume = (
        np.isfinite(vavg) & (vavg > 0)
        & (volume >= vavg * config.VOL_MULT)
    )

    mb, mr = marubozu_flags(o, h, l, c, config.MARU_BODY)

    fig = Figure(figsize=(16, 10), dpi=170, facecolor=bg)

    def card(x, y, w, height, face=white, edge=border):
        p = FancyBboxPatch(
            (x, y), w, height,
            boxstyle="round,pad=0.006,rounding_size=0.012",
            transform=fig.transFigure,
            facecolor=face,
            edgecolor=edge,
            linewidth=0.9,
            zorder=2
        )
        fig.add_artist(p)

    def txt(x, y, value, size=10, color=navy,
            weight="normal", ha="center"):
        fig.text(
            x, y, value,
            fontsize=size,
            color=color,
            fontweight=weight,
            ha=ha,
            va="center",
            zorder=10
        )

    # الرأس الرئيسي
    header = FancyBboxPatch(
        (0.025, 0.875), 0.95, 0.105,
        boxstyle="round,pad=0.006,rounding_size=0.014",
        transform=fig.transFigure,
        facecolor=navy,
        edgecolor=gold,
        linewidth=1.5,
        zorder=3
    )
    fig.add_artist(header)

    txt(0.075, 0.932, "RASED", 27, gold, "bold")
    txt(0.075, 0.900, "MARKET INTELLIGENCE", 7, white, "bold")

    txt(0.48, 0.943, tx(name), 19, white, "bold")
    txt(0.48, 0.906, ticker, 11, "#C9D5E2", "bold")

    txt(0.87, 0.940, fmt(last), 24, white, "bold")
    txt(
        0.87, 0.902,
        f"{change:+.2f}%",
        13,
        "#48D6A0" if change >= 0 else "#FF8A83",
        "bold"
    )

    # شريط معلومات
    card(0.035, 0.818, 0.93, 0.043, white)

    timestamp = pd.Timestamp(t_alert)
    if timestamp.tzinfo is None:
        timestamp = timestamp.tz_localize("UTC")
    timestamp = timestamp.tz_convert("Asia/Riyadh")

    txt(
        0.50, 0.839,
        tx(f"تحليل فني آلي  •  {timestamp.strftime('%Y-%m-%d %H:%M')} بتوقيت الرياض"),
        9, muted
    )

    # منطقة الشارت الرئيسية
    card(0.035, 0.355, 0.665, 0.445)

    ax = fig.add_axes([0.065, 0.405, 0.595, 0.345])
    ax.set_facecolor(white)

    x = np.arange(len(view))
    width = 0.62

    for j in range(len(view)):
        if not all(np.isfinite(v) for v in (o[j], h[j], l[j], c[j])):
            continue

        bullish = c[j] >= o[j]
        color = green if bullish else red

        if high_volume[j]:
            color = "#234D7B"
        if mb[j]:
            color = "#087D50"
        elif mr[j]:
            color = "#C13D3D"

        ax.vlines(
            j, l[j], h[j],
            color="#344256",
            linewidth=0.9,
            zorder=2
        )

        body = max(abs(c[j] - o[j]), abs(c[j]) * 0.0001)

        ax.add_patch(
            Rectangle(
                (j - width / 2, min(o[j], c[j])),
                width, body,
                facecolor=color,
                edgecolor=color,
                linewidth=0.8,
                zorder=3
            )
        )

        if j == len(view) - 1:
            ax.add_patch(
                Rectangle(
                    (j - width / 2 - 0.10, min(o[j], c[j])),
                    width + 0.20, body,
                    facecolor="none",
                    edgecolor=gold,
                    linewidth=2,
                    zorder=5
                )
            )

    # المستويات الفنية
    levels = []
    for event in events or []:
        try:
            if isinstance(event, dict):
                kind = str(event["kind"])
                tf = str(event.get("tf", ""))
                level = float(event["level"])
            else:
                kind, tf, level = event
                kind, tf = str(kind), str(tf)
                level = float(level)

            if not np.isfinite(level):
                continue

            if any(
                abs(level - item[2]) <= max(abs(level) * 0.0001, 0.00001)
                for item in levels
            ):
                continue

            levels.append((kind, tf, level))
        except (ValueError, TypeError, KeyError):
            continue

    level_colors = [gold, blue, "#8054B5", green, red]

    for k, (kind, tf, level) in enumerate(levels[:5]):
        color = level_colors[k]

        ax.axhline(
            level,
            color=color,
            linestyle="--",
            linewidth=1.25,
            alpha=0.85
        )

        label = chart_label(kind, mode)
        tf_label = TF_EN.get(tf, tf) if mode == "en" else tf

        ax.annotate(
            f"{label} | {tf_label}",
            xy=(len(view) - 1, level),
            xytext=(-8, 9 if k % 2 == 0 else -12),
            textcoords="offset points",
            ha="right",
            fontsize=8,
            color=color,
            bbox=dict(
                boxstyle="round,pad=0.25",
                facecolor=white,
                edgecolor=color,
                alpha=0.95
            )
        )

    ax.axhline(last, color=gold, linestyle=":", linewidth=1.1)

    price_min = np.nanmin(l)
    price_max = np.nanmax(h)
    price_range = price_max - price_min

    if price_range > 0:
        margin = price_range * 0.12
        ax.set_ylim(price_min - margin, price_max + margin)

    ax.set_xlim(-1, len(view) + 1)
    ax.yaxis.tick_right()
    ax.grid(True, linestyle=":", linewidth=0.6, alpha=0.35)

    positions = np.linspace(
        0, len(view) - 1, min(7, len(view)), dtype=int
    )

    labels = []
    for pos in positions:
        t = pd.Timestamp(view.index[pos])
        if t.tzinfo is None:
            t = t.tz_localize("UTC")
        labels.append(t.tz_convert("Asia/Riyadh").strftime("%m/%d\n%H:%M"))

    ax.set_xticks(positions)
    ax.set_xticklabels(labels, fontsize=8)
    ax.tick_params(axis="y", labelsize=8)

    ax.set_title(
        tx("الرسم البياني وحركة السعر"),
        fontsize=12,
        fontweight="bold",
        color=navy,
        pad=12
    )

    for spine in ax.spines.values():
        spine.set_color(border)

    # لوحة المعلومات الجانبية
    card(0.72, 0.355, 0.245, 0.445, navy, gold)

    txt(0.842, 0.765, tx("لوحة التحليل"), 15, gold, "bold")

    # حالة الاتجاه
    sma = view["close"].rolling(20).mean().iloc[-1]
    trend = (
        "صاعد" if pd.notna(sma) and last > sma
        else "هابط" if pd.notna(sma) and last < sma
        else "غير محدد"
    )

    txt(0.842, 0.710, tx("الاتجاه العام"), 10, "#C9D5E2")
    txt(
        0.842, 0.674, tx(trend), 19,
        "#48D6A0" if trend == "صاعد"
        else "#FF8A83" if trend == "هابط"
        else white,
        "bold"
    )

    fig.add_artist(Line2D(
        [0.75, 0.935], [0.645, 0.645],
        transform=fig.transFigure,
        color="#49627B", linewidth=0.8
    ))

    txt(0.842, 0.612, tx("قوة حجم التداول"), 10, "#C9D5E2")
    txt(
        0.842, 0.575,
        f"{vr:.2f}x" if vr is not None else "--",
        23,
        "#48D6A0" if vr is not None and vr >= 1.5 else white,
        "bold"
    )

    fig.add_artist(Line2D(
        [0.75, 0.935], [0.545, 0.545],
        transform=fig.transFigure,
        color="#49627B", linewidth=0.8
    ))

    txt(0.842, 0.512, tx("العوامل المرصودة"), 10, "#C9D5E2")
    txt(0.842, 0.475, str(len(events or [])), 24, gold, "bold")

    txt(0.842, 0.423, tx("آخر سعر مسجل"), 10, "#C9D5E2")
    txt(0.842, 0.390, fmt(last), 17, white, "bold")

    # حجم التداول
    card(0.035, 0.235, 0.665, 0.100)

    axv = fig.add_axes([0.065, 0.255, 0.595, 0.055])
    axv.set_facecolor(white)

    for j in range(len(view)):
        color = green if c[j] >= o[j] else red
        if high_volume[j]:
            color = "#234D7B"
        axv.bar(j, volume[j], color=color, width=0.62)

    axv.set_xlim(-1, len(view) + 1)
    axv.set_xticks([])
    axv.set_yticks([])
    axv.grid(axis="y", alpha=0.2)

    for spine in axv.spines.values():
        spine.set_visible(False)

    txt(0.36, 0.320, tx("نشاط وحجم التداول"), 10, navy, "bold")

    # بطاقات المؤشرات السفلية
    card_y = 0.105
    card_h = 0.105
    card_w = 0.218
    card_xs = [0.035, 0.275, 0.515, 0.755]

    data_cards = [
        ("السعر الحالي", fmt(last), gold),
        ("التغير السعري", f"{change:+.2f}%", green if change >= 0 else red),
        ("قوة الحجم", f"{vr:.2f}x" if vr is not None else "--", blue),
        ("الإشارات الفنية", str(len(events or [])), "#8054B5")
    ]

    for x0, (heading, value, accent) in zip(card_xs, data_cards):
        card(x0, card_y, card_w, card_h)
        fig.add_artist(FancyBboxPatch(
            (x0, card_y), 0.006, card_h,
            boxstyle="round,pad=0",
            transform=fig.transFigure,
            facecolor=accent,
            edgecolor=accent,
            zorder=4
        ))
        txt(x0 + card_w / 2, 0.177, tx(heading), 10, muted, "bold")
        txt(x0 + card_w / 2, 0.133, value, 18, navy, "bold")

    # التذييل
    footer = FancyBboxPatch(
        (0.025, 0.025), 0.95, 0.055,
        boxstyle="round,pad=0.004,rounding_size=0.01",
        transform=fig.transFigure,
        facecolor=navy,
        edgecolor=gold,
        linewidth=0.8,
        zorder=3
    )
    fig.add_artist(footer)

    txt(0.50, 0.052, "RASED  |  " + tx("رؤية أعمق للسوق"), 11, gold, "bold")
    txt(0.91, 0.052, tx("تحليل آلي"), 9, white)

    buffer = io.BytesIO()
    fig.savefig(
        buffer,
        format="png",
        dpi=170,
        facecolor=bg,
        bbox_inches="tight",
        pad_inches=0.12
    )
    buffer.seek(0)
    result = buffer.getvalue()
    buffer.close()

    return result


