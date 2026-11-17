
import pandas as pd

import config_sa
from core.engine import run_symbol
from core.alerts import build_alerts
from core.charts import make_chart
from core.timeframes import SECS, TF_RANK

ticker = "2083.SR"
name = "مرافق"

print("تحميل بيانات مرافق...")

df, events = run_symbol(ticker, name, config_sa)

if df is None or df.empty:
    raise RuntimeError("لم نتمكن من تحميل بيانات السهم")

alerts = build_alerts(
    df,
    name,
    ticker,
    events,
    config_sa,
    TF_RANK,
    SECS
)

if not alerts.empty:
    row = alerts.iloc[0]
    i = int(row["_i"])
    chart_events = row["_events"]
    t_alert = row["_t"]
    print("تم العثور على إشارة فنية")
else:
    i = len(df) - 1
    chart_events = []
    t_alert = df.index[i] + pd.Timedelta(
        seconds=SECS[config_sa.CHART_INTERVAL]
    )
    print("لا توجد إشارة حالية، سيتم رسم الشارت الأخير")

print("إنشاء صورة راصد...")

image = make_chart(
    df,
    i,
    chart_events,
    name,
    ticker,
    t_alert,
    config_sa
)

if not image:
    raise RuntimeError("فشل إنشاء صورة الشارت")

with open("rased_murafiq_test.png", "wb") as file:
    file.write(image)

print("RASED CHART CREATED SUCCESSFULLY")
