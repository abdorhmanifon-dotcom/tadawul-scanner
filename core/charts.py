
import io

import numpy as np
import pandas as pd

from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from core.candles import marubozu_flags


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


def _shape(text):
    text = str(text)

    try:
        import arabic_reshaper
        from bidi.algorithm import get_display

        reshaped = arabic_reshaper.reshape(text)
        return get_display(reshaped)

    except ImportError:
        return text


def ar(text, mode="ar"):
    if mode == "en":
        return str(text)

    return _shape(text)


def chart_label(kind, mode="ar"):
    if mode == "en":
        return KIND_EN.get(kind, kind)

    return ar(kind, mode)


def chart_title(name, ticker, t_alert, mode="ar"):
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

    if df is None or df.empty:
        return None

    if i < 0 or i >= len(df):
        return None

    required = ["open", "high", "low", "close"]

    if any(col not in df.columns for col in required):
        return None

    # ================================================
    # عدد الشموع: 100 شمعة على الأقل
    # ================================================

    bars = max(100, int(getattr(config, "CHART_BARS", 100)))

    start_i = max(0, i - bars + 1)
    end_i = i + 1

    # إذا لم تتوفر 100 شمعة قبل الإشارة،
    # نعرض شموعاً بعدها عند توفرها لإكمال النافذة.
    if end_i - start_i < 100 and len(df) >= 100:
        start_i = max(0, min(i - 99, len(df) - 100))
        end_i = min(len(df), start_i + 100)

    view = df.iloc[start_i:end_i].copy()

    if view.empty:
        return None

    o = view["open"].to_numpy(dtype=float)
    h = view["high"].to_numpy(dtype=float)
    l = view["low"].to_numpy(dtype=float)
    c = view["close"].to_numpy(dtype=float)

    count = len(view)

    if not np.isfinite(c).any():
        return None

    signal_x = i - start_i

    # ================================================
    # الألوان الأصلية
    # ================================================

    bg = "#FFFFFF"
    black = "#111111"
    blue = "#174A78"
    green = "#087D50"
    red = "#C13D3D"
    gold = "#D5A642"
    grid_color = "#E5E5E5"
    muted = "#777777"

    mode = getattr(config, "CHART_TEXT", "ar")

    def tx(value):
        return ar(str(value), mode)

    def fmt(value):
        return f"{value:,.2f}"

    # ================================================
    # السعر والتغير
    # ================================================

    last = float(c[-1])

    prev = float(c[-2]) if count > 1 else last

    change = (
        (last / prev - 1) * 100
        if prev else 0
    )

    # ================================================
    # حجم التداول
    # ================================================

    if "volume" in view.columns:
        volume = (
            view["volume"]
            .fillna(0)
            .to_numpy(dtype=float)
        )
    else:
        volume = np.zeros(count)

    vavg = (
        pd.Series(volume)
        .rolling(20)
        .mean()
        .to_numpy(dtype=float)
    )

    high_volume = (
        np.isfinite(vavg)
        & (vavg > 0)
        & (volume >= vavg * config.VOL_MULT)
    )

    # ================================================
    # شموع الماروبوزو
    # ================================================

    mb, mr = marubozu_flags(
        o,
        h,
        l,
        c,
        config.MARU_BODY
    )

    # ================================================
    # تجهيز الأحداث والمستويات
    # ================================================

    levels = []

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

            duplicate = any(
                abs(level - item[2])
                <= max(abs(level) * 0.0001, 0.00001)
                for item in levels
            )

            if not duplicate:
                levels.append((kind, tf, level))

        except (ValueError, TypeError, KeyError):
            continue

    # ================================================
    # إنشاء الرسم
    # ================================================

    fig = Figure(
        figsize=(15, 9),
        dpi=170,
        facecolor=bg
    )

    # مساحة السعر
    ax = fig.add_axes([0.075, 0.29, 0.84, 0.59])

    ax.set_facecolor(bg)

    x = np.arange(count)
    candle_width = 0.62

    # ================================================
    # المتوسطات؟ لا نضيف مؤشرات غير موجودة في التصميم
    # ================================================

    # ================================================
    # رسم الشموع
    # ================================================

    for j in range(count):

        if not all(
            np.isfinite(v)
            for v in (o[j], h[j], l[j], c[j])
        ):
            continue

        bullish = c[j] >= o[j]

        # الشمعة الصاعدة بيضاء والهابطة سوداء
        face = "#FFFFFF" if bullish else black
        edge = black

        # الحجم العالي باللون الأزرق
        if high_volume[j]:
            face = blue
            edge = blue

        # الماروبوزو بالأخضر والأحمر
        if mb[j]:
            face = green
            edge = green
        elif mr[j]:
            face = red
            edge = red

        # الظل
        ax.vlines(
            j,
            l[j],
            h[j],
            color=black,
            linewidth=0.85,
            zorder=2
        )

        body = max(
            abs(c[j] - o[j]),
            abs(c[j]) * 0.0001
        )

        ax.add_patch(
            Rectangle(
                (j - candle_width / 2, min(o[j], c[j])),
                candle_width,
                body,
                facecolor=face,
                edgecolor=edge,
                linewidth=0.85,
                zorder=3
            )
        )

        # إطار ذهبي لشمعة الإشارة
        if j == signal_x:
            ax.add_patch(
                Rectangle(
                    (
                        j - candle_width / 2 - 0.10,
                        min(o[j], c[j])
                    ),
                    candle_width + 0.20,
                    body,
                    facecolor="none",
                    edgecolor=gold,
                    linewidth=1.8,
                    zorder=5
                )
            )

    # ================================================
    # مستويات الاختراق والكسر
    # ================================================

    level_colors = [
        "#D5A642",
        "#174A78",
        "#8054B5",
        "#15966A",
        "#D95752"
    ]

    for k, (kind, tf, level) in enumerate(levels[:5]):

        color = level_colors[k % len(level_colors)]

        ax.axhline(
            level,
            color=color,
            linestyle="--",
            linewidth=1.15,
            alpha=0.9,
            zorder=1
        )

        label = chart_label(kind, mode)

        tf_label = (
            TF_EN.get(tf, tf)
            if mode == "en"
            else tf
        )

        ax.annotate(
            f"{label} | {tf_label}",
            xy=(count - 1, level),
            xytext=(-7, 8 if k % 2 == 0 else -11),
            textcoords="offset points",
            ha="right",
            fontsize=8,
            color=color,
            bbox=dict(
                boxstyle="round,pad=0.25",
                facecolor="white",
                edgecolor=color,
                alpha=0.95
            ),
            zorder=6
        )

    # ================================================
    # خط السعر الأخير
    # ================================================

    ax.axhline(
        last,
        color=gold,
        linestyle=":",
        linewidth=1.1,
        alpha=0.9
    )

    # ================================================
    # حدود السعر
    # ================================================

    valid_low = l[np.isfinite(l)]
    valid_high = h[np.isfinite(h)]

    if len(valid_low) and len(valid_high):

        price_min = np.min(valid_low)
        price_max = np.max(valid_high)

        price_range = price_max - price_min

        if price_range > 0:
            margin = price_range * 0.10

            ax.set_ylim(
                price_min - margin,
                price_max + margin
            )

    ax.set_xlim(-1, count)

    # الأسعار على اليمين
    ax.yaxis.tick_right()
    ax.yaxis.set_label_position("right")

    ax.grid(
        True,
        linestyle=":",
        linewidth=0.65,
        color=grid_color,
        alpha=0.9
    )

    # ================================================
    # المحور الزمني
    # ================================================

    positions = np.linspace(
        0,
        count - 1,
        min(10, count),
        dtype=int
    )

    labels = []

    for pos in positions:
        try:
            t = pd.Timestamp(view.index[pos])

            if t.tzinfo is None:
                t = t.tz_localize("UTC")

            t = t.tz_convert("Asia/Riyadh")

            labels.append(t.strftime("%m/%d"))

        except Exception:
            labels.append(str(pos))

    ax.set_xticks(positions)
    ax.set_xticklabels(labels, fontsize=8)

    ax.tick_params(
        axis="both",
        labelsize=8,
        colors=muted
    )

    for spine in ax.spines.values():
        spine.set_color("#CCCCCC")
        spine.set_linewidth(0.7)

    # ================================================
    # عنوان الشارت
    # ================================================

    try:
        timestamp = pd.Timestamp(t_alert)

        if timestamp.tzinfo is None:
            timestamp = timestamp.tz_localize("UTC")

        timestamp = timestamp.tz_convert("Asia/Riyadh")

        time_text = timestamp.strftime("%Y-%m-%d %H:%M")

    except Exception:
        time_text = str(t_alert)

    title = (
        f"{name} ({ticker})  |  {fmt(last)}  |  "
        f"{change:+.2f}%  |  {time_text}"
    )

    ax.set_title(
        tx(title),
        fontsize=13,
        fontweight="bold",
        color=black,
        pad=16
    )

    # ================================================
    # حجم التداول أسفل الشارت
    # ================================================

    axv = fig.add_axes([0.075, 0.105, 0.84, 0.12])

    axv.set_facecolor(bg)

    for j in range(count):

        if not np.isfinite(volume[j]):
            continue

        bullish = c[j] >= o[j]

        color = "#FFFFFF" if bullish else black
        edge = black

        if high_volume[j]:
            color = blue
            edge = blue

        if mb[j]:
            color = green
            edge = green
        elif mr[j]:
            color = red
            edge = red

        axv.bar(
            j,
            volume[j],
            color=color,
            edgecolor=edge,
            linewidth=0.45,
            width=candle_width
        )

    axv.set_xlim(-1, count)
    axv.set_xticks([])
    axv.set_yticks([])

    axv.grid(
        axis="y",
        linestyle=":",
        linewidth=0.5,
        alpha=0.4
    )

    for spine in axv.spines.values():
        spine.set_visible(False)

    # ================================================
    # معلومات أسفل الرسم
    # ================================================

    fig.text(
        0.50,
        0.055,
        tx(
            f"عدد الشموع: {count}  |  "
            f"السعر: {fmt(last)}  |  "
            f"التغير: {change:+.2f}%"
        ),
        ha="center",
        va="center",
        fontsize=9,
        color=muted
    )

    # ================================================
    # إخراج الصورة
    # ================================================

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
