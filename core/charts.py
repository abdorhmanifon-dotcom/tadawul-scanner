
import io
import re

import numpy as np
import pandas as pd

from matplotlib.figure import Figure
from matplotlib.patches import Rectangle, FancyBboxPatch
from matplotlib.ticker import FuncFormatter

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


# ==================================================
# معالجة النصوص العربية واتجاه الكتابة
# ==================================================

def _shape(text):
    text = str(text)

    try:
        import arabic_reshaper
        from bidi.algorithm import get_display

        reshaper = arabic_reshaper.ArabicReshaper(
            configuration={
                "delete_harakat": False,
                "support_ligatures": True,
                "shift_harakat_position": True,
                "use_unshaped_instead_of_isolated": True
            }
        )

        reshaped = reshaper.reshape(text)

        return get_display(
            reshaped,
            base_dir="R"
        )

    except (ImportError, ValueError):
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

    return ar(
        f"{name} ({ticker}) | {time_text}",
        mode
    )


def _safe_float(value, default=0.0):
    try:
        result = float(value)
        return result if np.isfinite(result) else default
    except (ValueError, TypeError):
        return default


def _price(value):
    value = _safe_float(value)

    if abs(value) >= 1000:
        return f"{value:,.2f}"

    return f"{value:,.3f}"


def _time_label(value):
    try:
        t = pd.Timestamp(value)

        if t.tzinfo is None:
            t = t.tz_localize("UTC")

        t = t.tz_convert("Asia/Riyadh")

        return t.strftime("%m/%d")

    except Exception:
        return str(value)


# ==================================================
# إنشاء الرسم الاحترافي
# ==================================================

def make_chart(df, i, events, name, ticker, t_alert, config):

    if df is None or df.empty:
        return None

    if i < 0 or i >= len(df):
        return None

    required = ["open", "high", "low", "close"]

    if any(col not in df.columns for col in required):
        return None

    # --------------------------------------------------
    # الألوان والهوية البصرية
    # --------------------------------------------------

    C = {
        "navy": "#142B45",
        "navy_light": "#203E5F",
        "gold": "#C6A15B",
        "gold_light": "#E8D8B5",
        "white": "#FFFFFF",
        "black": "#17212B",
        "blue": "#245A88",
        "green": "#13845D",
        "red": "#C64B4B",
        "muted": "#778493",
        "grid": "#E8EDF2",
        "panel": "#F6F8FA",
        "border": "#DCE3EA",
        "soft_green": "#E8F4EF",
        "soft_red": "#F9EEEE"
    }

    mode = getattr(config, "CHART_TEXT", "ar")

    def tx(value):
        return ar(str(value), mode)

    # --------------------------------------------------
    # تحديد نافذة الشموع
    # --------------------------------------------------

    bars = max(
        100,
        int(getattr(config, "CHART_BARS", 120))
    )

    start_i = max(0, i - bars + 1)
    end_i = i + 1

    if end_i - start_i < min(100, len(df)):
        start_i = max(
            0,
            min(i - 99, len(df) - 100)
        )
        end_i = min(len(df), start_i + 100)

    view = df.iloc[start_i:end_i].copy()

    if view.empty:
        return None

    o = view["open"].to_numpy(dtype=float)
    h = view["high"].to_numpy(dtype=float)
    l = view["low"].to_numpy(dtype=float)
    c = view["close"].to_numpy(dtype=float)

    count = len(view)

    valid = (
        np.isfinite(o)
        & np.isfinite(h)
        & np.isfinite(l)
        & np.isfinite(c)
    )

    if not valid.any():
        return None

    signal_x = i - start_i

    # --------------------------------------------------
    # السعر والتغير
    # --------------------------------------------------

    last = _safe_float(c[signal_x], c[-1])

    previous = (
        _safe_float(c[signal_x - 1], last)
        if signal_x > 0
        else last
    )

    change = (
        (last / previous - 1) * 100
        if previous else 0
    )

    is_positive = change >= 0

    # --------------------------------------------------
    # حجم التداول
    # --------------------------------------------------

    if "volume" in view.columns:
        volume = (
            pd.to_numeric(view["volume"], errors="coerce")
            .fillna(0)
            .to_numpy(dtype=float)
        )
    else:
        volume = np.zeros(count)

    volume = np.maximum(volume, 0)

    volume_avg = (
        pd.Series(volume)
        .rolling(20, min_periods=5)
        .mean()
        .to_numpy(dtype=float)
    )

    volume_multiplier = _safe_float(
        getattr(config, "VOL_MULT", 1.5),
        1.5
    )

    high_volume = (
        np.isfinite(volume_avg)
        & (volume_avg > 0)
        & (volume >= volume_avg * volume_multiplier)
    )

    # --------------------------------------------------
    # الماروبوزو
    # --------------------------------------------------

    maru_body = _safe_float(
        getattr(config, "MARU_BODY", 0.90),
        0.90
    )

    mb, mr = marubozu_flags(
        o,
        h,
        l,
        c,
        maru_body
    )

    mb = np.asarray(mb, dtype=bool)
    mr = np.asarray(mr, dtype=bool)

    # --------------------------------------------------
    # تجميع المستويات الفنية
    # --------------------------------------------------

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
                abs(level - item["level"])
                <= max(abs(level) * 0.0001, 0.00001)
                for item in levels
            )

            if not duplicate:
                levels.append({
                    "kind": kind,
                    "tf": tf,
                    "level": level
                })

        except (ValueError, TypeError, KeyError):
            continue

    # --------------------------------------------------
    # تجهيز البيانات الزمنية
    # --------------------------------------------------

    x = np.arange(count)

    try:
        timestamp = pd.Timestamp(t_alert)

        if timestamp.tzinfo is None:
            timestamp = timestamp.tz_localize("UTC")

        timestamp = timestamp.tz_convert("Asia/Riyadh")

        alert_time_text = timestamp.strftime(
            "%Y-%m-%d  %H:%M"
        )

    except Exception:
        alert_time_text = str(t_alert)

    # ==================================================
    # إنشاء اللوحة
    # ==================================================

    fig = Figure(
        figsize=(16, 10),
        dpi=180,
        facecolor=C["white"]
    )

    # --------------------------------------------------
    # الترويسة
    # --------------------------------------------------

    fig.text(
        0.075,
        0.955,
        "RASED",
        fontsize=20,
        fontweight="bold",
        color=C["navy"],
        ha="left",
        va="center"
    )

    fig.text(
        0.075,
        0.923,
        "MARKET INTELLIGENCE",
        fontsize=7,
        fontweight="bold",
        color=C["gold"],
        ha="left",
        va="center"
    )

    fig.text(
        0.925,
        0.952,
        tx("منصة راصد للتحليل الفني"),
        fontsize=12,
        fontweight="bold",
        color=C["navy"],
        ha="right",
        va="center"
    )

    fig.text(
        0.925,
        0.921,
        tx(f"{name}  |  {ticker}"),
        fontsize=10,
        color=C["muted"],
        ha="right",
        va="center"
    )

    fig.add_artist(
        Rectangle(
            (0.075, 0.895),
            0.85,
            0.003,
            transform=fig.transFigure,
            facecolor=C["gold"],
            edgecolor="none"
        )
    )

    # --------------------------------------------------
    # بطاقة السعر
    # --------------------------------------------------

    card_y = 0.815
    card_h = 0.060

    fig.add_artist(
        FancyBboxPatch(
            (0.075, card_y),
            0.85,
            card_h,
            boxstyle="round,pad=0.008,rounding_size=0.012",
            transform=fig.transFigure,
            facecolor=C["panel"],
            edgecolor=C["border"],
            linewidth=0.8
        )
    )

    fig.text(
        0.095,
        card_y + 0.038,
        tx("السعر"),
        fontsize=8,
        color=C["muted"],
        ha="left"
    )

    fig.text(
        0.095,
        card_y + 0.014,
        _price(last),
        fontsize=15,
        fontweight="bold",
        color=C["navy"],
        ha="left"
    )

    change_color = (
        C["green"] if is_positive else C["red"]
    )

    fig.text(
        0.285,
        card_y + 0.038,
        tx("التغير"),
        fontsize=8,
        color=C["muted"],
        ha="left"
    )

    fig.text(
        0.285,
        card_y + 0.014,
        f"{change:+.2f}%",
        fontsize=13,
        fontweight="bold",
        color=change_color,
        ha="left"
    )

    fig.text(
        0.485,
        card_y + 0.038,
        tx("عدد الشموع"),
        fontsize=8,
        color=C["muted"],
        ha="left"
    )

    fig.text(
        0.485,
        card_y + 0.014,
        str(count),
        fontsize=12,
        fontweight="bold",
        color=C["navy"],
        ha="left"
    )

    fig.text(
        0.925,
        card_y + 0.038,
        tx("وقت الإشارة"),
        fontsize=8,
        color=C["muted"],
        ha="right"
    )

    fig.text(
        0.925,
        card_y + 0.014,
        alert_time_text,
        fontsize=10,
        fontweight="bold",
        color=C["navy"],
        ha="right"
    )

    # ==================================================
    # منطقة الشموع
    # ==================================================

    ax = fig.add_axes(
        [0.075, 0.285, 0.85, 0.49]
    )

    ax.set_facecolor(C["white"])

    candle_width = 0.64

    # --------------------------------------------------
    # المستويات الفنية
    # --------------------------------------------------

    level_colors = [
        C["gold"],
        C["blue"],
        "#8058A5",
        C["green"],
        C["red"]
    ]

    for k, item in enumerate(levels[:5]):

        level = item["level"]
        color = level_colors[k % len(level_colors)]

        ax.axhline(
            level,
            color=color,
            linestyle=(0, (5, 3)),
            linewidth=1.15,
            alpha=0.85,
            zorder=1
        )

        kind = chart_label(
            item["kind"],
            mode
        )

        tf = (
            TF_EN.get(item["tf"], item["tf"])
            if mode == "en"
            else item["tf"]
        )

        label = f"{kind}  |  {tf}"

        ax.annotate(
            tx(label),
            xy=(count - 1, level),
            xytext=(-8, 8 if k % 2 == 0 else -12),
            textcoords="offset points",
            ha="right",
            va="center",
            fontsize=7.5,
            fontweight="bold",
            color=color,
            bbox={
                "boxstyle": "round,pad=0.35",
                "facecolor": C["white"],
                "edgecolor": color,
                "linewidth": 0.7,
                "alpha": 0.96
            },
            zorder=7
        )

    # --------------------------------------------------
    # رسم الشموع
    # --------------------------------------------------

    for j in range(count):

        if not valid[j]:
            continue

        bullish = c[j] >= o[j]

        face = (
            C["white"]
            if bullish
            else C["black"]
        )

        edge = C["black"]

        if high_volume[j]:
            face = C["blue"]
            edge = C["blue"]

        if mb[j]:
            face = C["green"]
            edge = C["green"]

        elif mr[j]:
            face = C["red"]
            edge = C["red"]

        ax.vlines(
            j,
            l[j],
            h[j],
            color=C["black"],
            linewidth=0.95,
            zorder=3
        )

        body_low = min(o[j], c[j])
        body_height = abs(c[j] - o[j])

        min_body = max(
            abs(c[j]) * 0.00012,
            0.00001
        )

        body_height = max(
            body_height,
            min_body
        )

        ax.add_patch(
            Rectangle(
                (
                    j - candle_width / 2,
                    body_low
                ),
                candle_width,
                body_height,
                facecolor=face,
                edgecolor=edge,
                linewidth=0.85,
                zorder=4
            )
        )

        if j == signal_x:

            pad = max(
                (h[j] - l[j]) * 0.13,
                min_body * 1.5
            )

            ax.add_patch(
                Rectangle(
                    (
                        j - candle_width / 2 - 0.12,
                        min(o[j], c[j]) - pad
                    ),
                    candle_width + 0.24,
                    body_height + pad * 2,
                    facecolor="none",
                    edgecolor=C["gold"],
                    linewidth=2.0,
                    zorder=8
                )
            )

            ax.scatter(
                [j],
                [h[j] + pad * 1.8],
                marker="D",
                s=28,
                color=C["gold"],
                zorder=9
            )

    # --------------------------------------------------
    # خط السعر الحالي
    # --------------------------------------------------

    ax.axhline(
        last,
        color=C["gold"],
        linestyle=(0, (2, 3)),
        linewidth=1.3,
        alpha=0.95,
        zorder=5
    )

    # --------------------------------------------------
    # نطاق السعر
    # --------------------------------------------------

    valid_lows = l[np.isfinite(l)]
    valid_highs = h[np.isfinite(h)]

    if len(valid_lows) and len(valid_highs):

        price_min = float(np.min(valid_lows))
        price_max = float(np.max(valid_highs))

        price_range = price_max - price_min

        if price_range > 0:
            margin = price_range * 0.09

            ax.set_ylim(
                price_min - margin,
                price_max + margin
            )

    ax.set_xlim(-1, count)

    # --------------------------------------------------
    # محور الأسعار
    # --------------------------------------------------

    ax.yaxis.tick_right()

    ax.yaxis.set_major_formatter(
        FuncFormatter(
            lambda value, position: _price(value)
        )
    )

    ax.tick_params(
        axis="y",
        labelsize=8,
        colors=C["navy"],
        length=0,
        pad=9
    )

    ax.tick_params(
        axis="x",
        labelsize=8,
        colors=C["muted"],
        length=0,
        pad=8
    )

    # --------------------------------------------------
    # شبكة الرسم
    # --------------------------------------------------

    ax.grid(
        axis="y",
        color=C["grid"],
        linestyle="-",
        linewidth=0.65,
        alpha=0.95
    )

    ax.grid(
        axis="x",
        color=C["grid"],
        linestyle=":",
        linewidth=0.35,
        alpha=0.45
    )

    # --------------------------------------------------
    # المحور الزمني
    # --------------------------------------------------

    positions = np.linspace(
        0,
        count - 1,
        min(9, count),
        dtype=int
    )

    positions = np.unique(positions)

    labels = [
        _time_label(view.index[pos])
        for pos in positions
    ]

    ax.set_xticks(positions)
    ax.set_xticklabels(labels)

    for spine in ax.spines.values():
        spine.set_color(C["border"])
        spine.set_linewidth(0.75)

    ax.spines["left"].set_visible(False)
    ax.spines["top"].set_visible(False)

    # --------------------------------------------------
    # عنوان منطقة الرسم
    # --------------------------------------------------

    ax.text(
        0.01,
        1.025,
        tx("حركة السعر"),
        transform=ax.transAxes,
        fontsize=9,
        fontweight="bold",
        color=C["navy"],
        ha="left",
        va="bottom"
    )

    # ==================================================
    # منطقة حجم التداول
    # ==================================================

    axv = fig.add_axes(
        [0.075, 0.115, 0.85, 0.115]
    )

    axv.set_facecolor(C["white"])

    for j in range(count):

        if not np.isfinite(volume[j]):
            continue

        bullish = c[j] >= o[j]

        color = (
            C["green"]
            if bullish
            else C["red"]
        )

        if high_volume[j]:
            color = C["blue"]

        if mb[j]:
            color = C["green"]

        elif mr[j]:
            color = C["red"]

        axv.bar(
            j,
            volume[j],
            width=candle_width,
            color=color,
            edgecolor=color,
            linewidth=0.35,
            alpha=0.85,
            zorder=3
        )

    finite_avg = volume_avg[
        np.isfinite(volume_avg)
    ]

    if len(finite_avg):
        axv.plot(
            x,
            volume_avg,
            color=C["gold"],
            linewidth=1.0,
            alpha=0.9,
            zorder=4
        )

    axv.set_xlim(-1, count)

    axv.set_xticks([])
    axv.set_yticks([])

    axv.grid(
        axis="y",
        color=C["grid"],
        linestyle=":",
        linewidth=0.55
    )

    for spine in axv.spines.values():
        spine.set_visible(False)

    axv.text(
        0.01,
        1.10,
        tx("حجم التداول"),
        transform=axv.transAxes,
        fontsize=8,
        fontweight="bold",
        color=C["navy"],
        ha="left",
        va="bottom"
    )

    # ==================================================
    # مفتاح الألوان
    # ==================================================

    legend_items = [
        (C["white"], C["black"], "صعود"),
        (C["black"], C["black"], "هبوط"),
        (C["blue"], C["blue"], "حجم مرتفع"),
        (C["green"], C["green"], "ماروبوزو صاعد"),
        (C["red"], C["red"], "ماروبوزو هابط")
    ]

    legend_x = [0.12, 0.29, 0.45, 0.65, 0.84]

    for xpos, (face, edge, label) in zip(
        legend_x,
        legend_items
    ):

        fig.add_artist(
            Rectangle(
                (xpos, 0.067),
                0.012,
                0.012,
                transform=fig.transFigure,
                facecolor=face,
                edgecolor=edge,
                linewidth=0.8
            )
        )

        fig.text(
            xpos + 0.018,
            0.073,
            tx(label),
            fontsize=7,
            color=C["muted"],
            ha="left",
            va="center"
        )

    # ==================================================
    # التذييل
    # ==================================================

    fig.add_artist(
        Rectangle(
            (0.075, 0.045),
            0.85,
            0.0015,
            transform=fig.transFigure,
            facecolor=C["border"],
            edgecolor="none"
        )
    )

    fig.text(
        0.075,
        0.025,
        "RASED",
        fontsize=8,
        fontweight="bold",
        color=C["navy"],
        ha="left"
    )

    fig.text(
        0.925,
        0.025,
        tx("بيانات السوق الفعلية | تحليل فني"),
        fontsize=7,
        color=C["muted"],
        ha="right"
    )

    # ==================================================
    # إخراج الصورة
    # ==================================================

    buffer = io.BytesIO()

    fig.savefig(
        buffer,
        format="png",
        dpi=180,
        facecolor=C["white"],
        bbox_inches="tight",
        pad_inches=0.16
    )

    buffer.seek(0)

    result = buffer.getvalue()

    buffer.close()

    return result
