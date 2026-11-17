
import numpy as np
import pandas as pd

from core.scoring import score_event


def build_alerts(
    df,
    name,
    ticker,
    events,
    config,
    tf_rank,
    secs,
    send_watch=False
):
    step = pd.Timedelta(seconds=secs[config.CHART_INTERVAL])

    rows = {}

    for e in events:
        if not send_watch and e["kind"].startswith("ترقب"):
            continue
        rows.setdefault(e["i"], []).append(e)

    out = []

    for i, evs in sorted(rows.items()):
        evs = sorted(
            evs,
            key=lambda e: (tf_rank.get(e["tf"], 9), e["kind"])
        )

        score = max(
            score_event(df, e, config.TF_PTS)
            for e in evs
        ) + min(2, len({e["tf"] for e in evs}) - 1)

        score = int(min(10, score))

        t = (df.index[i] + step).tz_convert("Asia/Riyadh")

        out.append({
            "السهم": name,
            "الرمز": ticker,
            "السعر": round(float(df["close"].values[i]), 2),
            "الوقت (السعودية)": t.strftime("%H:%M"),
            "التاريخ": t.strftime("%Y-%m-%d"),
            "_vr": float(df["_vr"].values[i]),
            "_maru": int(df["_mb"].values[i]) - int(df["_mr"].values[i]),
            "_score": score,
            "_t": t,
            "_i": i,
            "_dl": df.index[i].strftime("%Y-%m-%d"),
            "_events": [
                (e["kind"], e["tf"], e["level"])
                for e in evs
            ]
        })

    return pd.DataFrame(out)


def format_alert(r, config, names):
    lines = [
        f'{r["السهم"]} ({r["الرمز"]})',
        f'📅 التاريخ: {r["التاريخ"]}',
        f'🕒 الوقت: {r["الوقت (السعودية)"]} (توقيت السعودية)',
        f'💰 السعر: {r["السعر"]}   |   ⏱ إغلاق شمعة {names[config.CHART_INTERVAL]}',
        f'⭐ الجودة: {r["_score"]}/10'
    ]

    if not np.isnan(r["_vr"]) and r["_vr"] >= config.VOL_MULT:
        lines.append(
            f'📊 شمعة أحجام عالية (×{r["_vr"]:.1f} من المتوسط)'
        )

    if r["_maru"] != 0:
        lines.append(
            '🕯 شمعة ماربوزو ' +
            ('صاعدة' if r["_maru"] > 0 else 'هابطة')
        )

    lines.append('🔔 الحدث:')

    for kind, tf, lvl in r["_events"]:
        lines.append(
            f'• {kind} | الفاصل: {tf} | المستوى: {lvl:.2f}'
        )

    return "\n".join(lines)
