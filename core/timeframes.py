
import numpy as np
import pandas as pd


AGG = {
    "open": "first",
    "high": "max",
    "low": "min",
    "close": "last"
}


def to_tz(df, tz):
    idx = pd.DatetimeIndex(df.index)
    idx = idx.tz_localize(tz) if idx.tz is None else idx.tz_convert(tz)

    df = df.copy()
    df.index = idx
    df.index.name = "time"

    return df


def resample_session(df, minutes, start_min):
    idx = df.index
    naive = idx.tz_localize(None)

    mins = naive.hour * 60 + naive.minute - start_min
    bucket = np.floor_divide(np.asarray(mins), minutes)

    start = (
        naive.normalize()
        + pd.to_timedelta(start_min + bucket * minutes, unit="m")
    )

    g = df.groupby(np.asarray(start)).agg(AGG)
    g.index = pd.DatetimeIndex(g.index).tz_localize(idx.tz)
    g.index.name = "time"

    return g


def weekly_from_daily(d, anchor):
    w = (
        d.resample(anchor, closed="right", label="right")
        .agg(AGG)
        .dropna()
    )

    w.index = w.index - pd.Timedelta(days=4)

    return w
