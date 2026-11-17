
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
    if df is None or df.empty or i < 0 or i >= len(df):
        return None

    bars = max(50, int(config.CHART_BARS))
    start = max(0, i - bars + 1)

    view = df.iloc[start:i + 1].copy()

    if view.empty:
        return None

    required = ["open", "high", "low", "close"]

    if any(col not in view.columns for col in required):
        return None

    o = view["open"].to_numpy(dtype=float)
    h = view["high"].to_numpy(dtype=float)
    l = view["low"].to_numpy(dtype=float)
    c = view["close"].to_numpy(dtype=float)

    if "volume" in view.columns:
        volume = view["volume"].to_numpy(dtype=float)
        volume_avg = (
            view["volume"]
            .rolling(20)
            .mean()
            .to_numpy(dtype=float)
        )
        high_volume = (
            np.isfinite(volume_avg)
            & (volume_avg > 0)
            & (volume >= volume_avg * config.VOL_MULT)
        )
    else:
        high_volume = np.zeros(len(view), dtype=bool)

    mb, mr = marubozu_flags(
        o, h, l, c,
        config.MARU_BODY
    )

    fig = Figure(
        figsize=(14, 7),
        dpi=160,
        facecolor="white"
    )

    ax = fig.add_subplot(111)
    ax.set_facecolor("white")

    x = np.arange(len(view))
    width = 0.62

    for j in range(len(view)):
        bullish = c[j] >= o[j]

        color = "white" if bullish else "black"
        edge = "black"

        if high_volume[j]:
            color = "#173A63"
            edge = "#173A63"

        if mb[j]:
            color = "#168447"
            edge = "#168447"
        elif mr[j]:
            color = "#C62828"
            edge = "#C62828"

        wick_color = "#222222"

        ax.vlines(
            x[j],
            l[j],
            h[j],
            color=wick_color,
            linewidth=0.85,
            zorder=2
        )

        body_low = min(o[j], c[j])
        body_height = abs(c[j] - o[j])

        if body_height == 0:
            body_height = max(abs(c[j]) * 0.0001, 0.00001)

        candle = Rectangle(
            (x[j] - width / 2, body_low),
            width,
            body_height,
            facecolor=color,
            edgecolor=edge,
            linewidth=0.85,
            zorder=3
        )

        ax.add_patch(candle)

        if j == len(view) - 1:
            highlight = Rectangle(
                (x[j] - width / 2 - 0.07, body_low),
                width + 0.14,
                body_height,
                facecolor="none",
                edgecolor="#D69E36",
                linewidth=1.5,
                zorder=4
            )
            ax.add_patch(highlight)

    event_levels = []

    for event in events or []:
        try:
            if isinstance(event, dict):
                kind = event["kind"]
                tf = event.get("tf", "")
                level = float(event["level"])
            else:
                kind, tf, level = event
                level = float(level)

            if not np.isfinite(level):
                continue

            if any(abs(level - item[2]) <= max(abs(level) * 0.0001, 0.00001)
                   for item in event_levels):
                continue

            event_levels.append((kind, tf, level))

        except (ValueError, TypeError, KeyError):
            continue

    event_levels = event_levels[:5]

    level_colors = [
        "#D97706",
        "#2563EB",
        "#9333EA",
        "#08916B",
        "#DC2626"
    ]

    for k, (kind, tf, level) in enumerate(event_levels):
        color = level_colors[k]

        ax.axhline(
            level,
            color=color,
            linestyle="--",
            linewidth=1.0,
            alpha=0.8,
            zorder=1
        )

        label = chart_label(kind, config.CHART_TEXT)
        tf_label = TF_EN.get(tf, tf) if config.CHART_TEXT == "en" else tf

        text_label = f"{label} | {tf_label}"

        ax.annotate(
            text_label,
            xy=(len(view) - 1, level),
            xytext=(8, 8 if k % 2 == 0 else -12),
            textcoords="offset points",
            color=color,
            fontsize=8,
            ha="left",
            va="center",
            bbox={
                "boxstyle": "round,pad=0.25",
                "facecolor": "white",
                "edgecolor": color,
                "alpha": 0.9
            },
            clip_on=False
        )

    ax.yaxis.tick_right()
    ax.yaxis.set_label_position("right")

    ax.grid(
        True,
        linestyle=":",
        linewidth=0.6,
        alpha=0.35
    )

    ax.set_xlim(-1, len(view) + 1.5)

    price_range = np.nanmax(h) - np.nanmin(l)

    if np.isfinite(price_range) and price_range > 0:
        margin = price_range * 0.06
        ax.set_ylim(np.nanmin(l) - margin, np.nanmax(h) + margin)

    tick_count = min(7, len(view))
    tick_positions = np.linspace(
        0,
        len(view) - 1,
        tick_count,
        dtype=int
    )

    tick_labels = []

    for pos in tick_positions:
        timestamp = pd.Timestamp(view.index[pos])

        if timestamp.tzinfo is None:
            timestamp = timestamp.tz_localize("UTC")

        timestamp = timestamp.tz_convert("Asia/Riyadh")

        tick_labels.append(timestamp.strftime("%m/%d\n%H:%M"))

    ax.set_xticks(tick_positions)
    ax.set_xticklabels(tick_labels, fontsize=8)

    title = chart_title(
        name,
        ticker,
        t_alert,
        config.CHART_TEXT
    )

    ax.set_title(
        title,
        fontsize=12,
        fontweight="bold",
        pad=15
    )

    ax.tick_params(axis="y", labelsize=8)
    ax.tick_params(axis="x", labelsize=8)

    for spine in ax.spines.values():
        spine.set_color("#DDDDDD")
        spine.set_linewidth(0.7)

    fig.subplots_adjust(
        left=0.06,
        right=0.88,
        top=0.90,
        bottom=0.12
    )

    buffer = io.BytesIO()

    fig.savefig(
        buffer,
        format="png",
        dpi=160,
        facecolor="white",
        bbox_inches="tight"
    )

    buffer.seek(0)
    image = buffer.getvalue()

    return image
