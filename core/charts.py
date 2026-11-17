
import io
import numpy as np
import pandas as pd

from matplotlib.figure import Figure
from matplotlib.patches import Rectangle, FancyBboxPatch
from matplotlib.lines import Line2D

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

    # ==================================================
    # نافذة الرسم: 100 شمعة على الأقل
    # ==================================================

    bars = max(100, int(getattr(config, "CHART_BARS", 100)))

    # نبدأ من موضع الإشارة ونحاول إظهار التاريخ السابق
    start_i = max(0, i - bars + 1)
    end_i = i + 1

    # إذا لم تتوفر 100 شمعة قبل الإشارة،
    # نوسّع النافذة لإظهار 100 شمعة حول موضعها.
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

    if not np.isfinite(c).any():
        return None

    count = len(view)

    # موقع شمعة الإشارة داخل نافذة الرسم
    signal_x = i - start_i

    last = float(c[-1])
    prev = float(c[-2]) if count > 1 else last

    change = (last / prev - 1) * 100 if prev else 0

    mode = getattr(config, "CHART_TEXT", "ar")

    def tx(value):
        return ar(str(value), mode)

    def fmt(value):
        return f"{value:,.2f}"

    # ==================================================
    # الهوية البصرية
    # ==================================================

    navy = "#102943"
    navy2 = "#183B5B"
    gold = "#D5A642"

    green = "#15966A"
    red = "#D95752"
    blue = "#2866A0"
    purple = "#8054B5"

    muted = "#718096"
    bg = "#F1F4F8"
    white = "#FFFFFF"
    border = "#DCE3EC"

    # ==================================================
    # بيانات الحجم
    # ==================================================

    volume = (
        view["volume"].fillna(0).to_numpy(dtype=float)
        if "volume" in view.columns
        else np.zeros(count)
    )

    vavg = (
        view["volume"].rolling(20).mean().to_numpy(dtype=float)
        if "volume" in view.columns
        else np.full(count, np.nan)
    )

    vr = (
        volume[-1] / vavg[-1]
        if len(vavg) and np.isfinite(vavg[-1]) and vavg[-1] > 0
        else None
    )

    high_volume = (
        np.isfinite(vavg)
        & (vavg > 0)
        & (volume >= vavg * config.VOL_MULT)
    )

    mb, mr = marubozu_flags(
        o, h, l, c, config.MARU_BODY
    )

    # ==================================================
    # حساب الاتجاه
    # ==================================================

    sma20 = pd.Series(c).rolling(20).mean().iloc[-1]
    sma50 = pd.Series(c).rolling(50).mean().iloc[-1]

    if pd.notna(sma20) and last > sma20:
        trend = "صاعد"
        trend_color = green
    elif pd.notna(sma20) and last < sma20:
        trend = "هابط"
        trend_color = red
    else:
        trend = "غير محدد"
        trend_color = muted

    if pd.notna(sma50):
        trend_detail = (
            "السعر أعلى متوسط 50"
            if last > sma50
            else "السعر أسفل متوسط 50"
        )
    else:
        trend_detail = "لا تتوفر بيانات كافية"

    # ==================================================
    # تجهيز مستويات الأحداث
    # ==================================================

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

    # ==================================================
    # إنشاء اللوحة
    # ==================================================

    fig = Figure(
        figsize=(18, 11),
        dpi=170,
        facecolor=bg
    )

    def card(x, y, w, height, face=white, edge=border):
        p = FancyBboxPatch(
            (x, y),
            w,
            height,
            boxstyle="round,pad=0.006,rounding_size=0.012",
            transform=fig.transFigure,
            facecolor=face,
            edgecolor=edge,
            linewidth=0.9,
            zorder=2
        )
        fig.add_artist(p)

    def txt(
        x,
        y,
        value,
        size=10,
        color=navy,
        weight="normal",
        ha="center"
    ):
        fig.text(
            x,
            y,
            value,
            fontsize=size,
            color=color,
            fontweight=weight,
            ha=ha,
            va="center",
            zorder=10
        )

    # ==================================================
    # الرأس
    # ==================================================

    header = FancyBboxPatch(
        (0.025, 0.875),
        0.95,
        0.105,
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
        0.87,
        0.902,
        f"{change:+.2f}%",
        13,
        "#48D6A0" if change >= 0 else "#FF8A83",
        "bold"
    )

    # ==================================================
    # شريط المعلومات
    # ==================================================

    card(0.035, 0.818, 0.93, 0.043, white)

    try:
        timestamp = pd.Timestamp(t_alert)

        if timestamp.tzinfo is None:
            timestamp = timestamp.tz_localize("UTC")

        timestamp = timestamp.tz_convert("Asia/Riyadh")

        time_text = timestamp.strftime("%Y-%m-%d %H:%M")

    except Exception:
        time_text = str(t_alert)

    txt(
        0.50,
        0.839,
        tx(
            f"تحليل فني آلي  •  {time_text} بتوقيت الرياض"
        ),
        9,
        muted
    )

    # ==================================================
    # مساحة الشارت الرئيسية
    # ==================================================

    card(0.035, 0.355, 0.665, 0.445)

    ax = fig.add_axes([0.065, 0.405, 0.595, 0.345])
    ax.set_facecolor(white)

    x = np.arange(count)
    width = 0.66

    # المتوسطات المتحركة
    close_series = pd.Series(c)

    ma20 = close_series.rolling(20).mean()
    ma50 = close_series.rolling(50).mean()

    ax.plot(
        x,
        ma20,
        color=gold,
        linewidth=1.15,
        alpha=0.9,
        zorder=2
    )

    ax.plot(
        x,
        ma50,
        color=blue,
        linewidth=1.0,
        alpha=0.8,
        zorder=2
    )

    # الشموع
    for j in range(count):

        if not all(
            np.isfinite(v)
            for v in (o[j], h[j], l[j], c[j])
        ):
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
            j,
            l[j],
            h[j],
            color="#344256",
            linewidth=0.75,
            zorder=3
        )

        body = max(
            abs(c[j] - o[j]),
            abs(c[j]) * 0.0001
        )

        ax.add_patch(
            Rectangle(
                (j - width / 2, min(o[j], c[j])),
                width,
                body,
                facecolor=color,
                edgecolor=color,
                linewidth=0.6,
                zorder=4
            )
        )

        # إبراز آخر شمعة
        if j == count - 1:
            ax.add_patch(
                Rectangle(
                    (j - width / 2 - 0.10, min(o[j], c[j])),
                    width + 0.20,
                    body,
                    facecolor="none",
                    edgecolor=gold,
                    linewidth=1.8,
                    zorder=6
                )
            )

    # ==================================================
    # تمييز شمعة الإشارة
    # ==================================================

    if 0 <= signal_x < count:

        ax.axvline(
            signal_x,
            color=purple,
            linestyle=":",
            linewidth=1.5,
            alpha=0.9,
            zorder=1
        )

        ax.annotate(
            tx("شمعة الإشارة"),
            xy=(signal_x, h[signal_x]),
            xytext=(0, 15),
            textcoords="offset points",
            ha="center",
            fontsize=7,
            color=purple,
            fontweight="bold"
        )

    # ==================================================
    # مستويات الدعم والمقاومة والاختراق
    # ==================================================

    level_colors = [
        gold,
        blue,
        purple,
        green,
        red
    ]

    for k, (kind, tf, level) in enumerate(levels[:5]):

        color = level_colors[k % len(level_colors)]

        ax.axhline(
            level,
            color=color,
            linestyle="--",
            linewidth=1.15,
            alpha=0.85,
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
            xytext=(-8, 7 if k % 2 == 0 else -10),
            textcoords="offset points",
            ha="right",
            fontsize=7,
            color=color,
            bbox=dict(
                boxstyle="round,pad=0.25",
                facecolor=white,
                edgecolor=color,
                alpha=0.95
            )
        )

    # خط السعر الحالي
    ax.axhline(
        last,
        color=gold,
        linestyle=":",
        linewidth=1.2,
        alpha=0.95
    )

    price_min = np.nanmin(l)
    price_max = np.nanmax(h)
    price_range = price_max - price_min

    if price_range > 0:
        margin = price_range * 0.10
        ax.set_ylim(
            price_min - margin,
            price_max + margin
        )

    ax.set_xlim(-1, count)

    ax.yaxis.tick_right()

    ax.grid(
        True,
        linestyle=":",
        linewidth=0.6,
        alpha=0.3
    )

    # توزيع التواريخ على كامل الشارت
    positions = np.linspace(
        0,
        count - 1,
        min(9, count),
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
        axis="y",
        labelsize=8,
        colors=muted
    )

    ax.tick_params(
        axis="x",
        labelsize=8,
        colors=muted
    )

    ax.set_title(
        tx(f"حركة السعر — {count} شمعة"),
        fontsize=12,
        fontweight="bold",
        color=navy,
        pad=12
    )

    for spine in ax.spines.values():
        spine.set_color(border)

    # ==================================================
    # لوحة التحليل الجانبية
    # ==================================================

    card(0.72, 0.355, 0.245, 0.445, navy, gold)

    txt(0.842, 0.765, tx("لوحة التحليل"), 15, gold, "bold")

    txt(
        0.842,
        0.710,
        tx("الاتجاه العام"),
        10,
        "#C9D5E2"
    )

    txt(
        0.842,
        0.674,
        tx(trend),
        19,
        trend_color,
        "bold"
    )

    fig.add_artist(
        Line2D(
            [0.75, 0.935],
            [0.645, 0.645],
            transform=fig.transFigure,
            color="#49627B",
            linewidth=0.8
        )
    )

    txt(
        0.842,
        0.612,
        tx("قوة حجم التداول"),
        10,
        "#C9D5E2"
    )

    txt(
        0.842,
        0.575,
        f"{vr:.2f}x" if vr is not None else "--",
        23,
        "#48D6A0" if vr is not None and vr >= 1.5 else white,
        "bold"
    )

    fig.add_artist(
        Line2D(
            [0.75, 0.935],
            [0.545, 0.545],
            transform=fig.transFigure,
            color="#49627B",
            linewidth=0.8
        )
    )

    txt(
        0.842,
        0.512,
        tx("العوامل المرصودة"),
        10,
        "#C9D5E2"
    )

    txt(
        0.842,
        0.475,
        str(len(events or [])),
        24,
        gold,
        "bold"
    )

    txt(
        0.842,
        0.423,
        tx("آخر سعر مسجل"),
        10,
        "#C9D5E2"
    )

    txt(
        0.842,
        0.390,
        fmt(last),
        17,
        white,
        "bold"
    )

    # ==================================================
    # حجم التداول
    # ==================================================

    card(0.035, 0.235, 0.665, 0.100)

    axv = fig.add_axes([0.065, 0.255, 0.595, 0.055])
    axv.set_facecolor(white)

    for j in range(count):

        color = green if c[j] >= o[j] else red

        if high_volume[j]:
            color = "#234D7B"

        axv.bar(
            j,
            volume[j],
            color=color,
            width=0.66
        )

    axv.set_xlim(-1, count)
    axv.set_xticks([])
    axv.set_yticks([])

    axv.grid(
        axis="y",
        alpha=0.2
    )

    for spine in axv.spines.values():
        spine.set_visible(False)

    txt(
        0.36,
        0.320,
        tx("نشاط وحجم التداول"),
        10,
        navy,
        "bold"
    )

    # ==================================================
    # البطاقات السفلية
    # ==================================================

    card_y = 0.105
    card_h = 0.105
    card_w = 0.218

    card_xs = [
        0.035,
        0.275,
        0.515,
        0.755
    ]

    data_cards = [
        ("السعر الحالي", fmt(last), gold),
        (
            "التغير السعري",
            f"{change:+.2f}%",
            green if change >= 0 else red
        ),
        (
            "قوة الحجم",
            f"{vr:.2f}x" if vr is not None else "--",
            blue
        ),
        (
            "الإشارات الفنية",
            str(len(events or [])),
            purple
        )
    ]

    for x0, (heading, value, accent) in zip(
        card_xs,
        data_cards
    ):

        card(
            x0,
            card_y,
            card_w,
            card_h
        )

        fig.add_artist(
            FancyBboxPatch(
                (x0, card_y),
                0.006,
                card_h,
                boxstyle="round,pad=0",
                transform=fig.transFigure,
                facecolor=accent,
                edgecolor=accent,
                zorder=4
            )
        )

        txt(
            x0 + card_w / 2,
            0.177,
            tx(heading),
            10,
            muted,
            "bold"
        )

        txt(
            x0 + card_w / 2,
            0.133,
            value,
            18,
            navy,
            "bold"
        )

    # ==================================================
    # التذييل
    # ==================================================

    footer = FancyBboxPatch(
        (0.025, 0.025),
        0.95,
        0.055,
        boxstyle="round,pad=0.004,rounding_size=0.01",
        transform=fig.transFigure,
        facecolor=navy,
        edgecolor=gold,
        linewidth=0.8,
        zorder=3
    )

    fig.add_artist(footer)

    txt(
        0.50,
        0.052,
        "RASED  |  " + tx("رؤية أعمق للسوق"),
        11,
        gold,
        "bold"
    )

    txt(
        0.91,
        0.052,
        tx("تحليل آلي"),
        9,
        white
    )

    # ==================================================
    # إخراج الصورة
    # ==================================================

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
