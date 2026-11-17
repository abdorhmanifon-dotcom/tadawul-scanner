
import numpy as np
import pandas as pd


def rma(s, n):
    return s.ewm(
        alpha=1 / n,
        adjust=False,
        min_periods=n
    ).mean()


def atr_series(df, n):
    pc = df["close"].shift(1)

    tr = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - pc).abs(),
            (df["low"] - pc).abs()
        ],
        axis=1
    ).max(axis=1)

    return rma(tr, n)


def swings(df, mult=3.0, atr_len=14, cap=60):
    h = df["high"].values
    l = df["low"].values
    c = df["close"].values

    atr = atr_series(df, atr_len).values

    hs, hx, ls, lx = [], [], [], []

    direction = 0
    ext = np.nan
    fSup = np.nan
    fRes = np.nan

    n = len(df)
    out = np.full((n, 4), np.nan)

    for i in range(n):
        if np.isnan(ext):
            ext = h[i]

        thr = atr[i] * mult

        bHi = bLo = np.nan

        for k in range(len(hs)):
            if not hx[k] and c[i] > hs[k]:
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
                hs.append(ext)
                hx.append(False)

                if len(hs) > cap:
                    hs.pop(0)
                    hx.pop(0)

                direction, ext = 1, l[i]

        else:
            if l[i] <= ext:
                ext = l[i]

            elif h[i] >= ext + thr:
                ls.append(ext)
                lx.append(False)

                if len(ls) > cap:
                    ls.pop(0)
                    lx.pop(0)

                direction, ext = -1, h[i]

        aH = min(
            (p for p, b in zip(hs, hx) if not b),
            default=np.nan
        )

        aL = max(
            (p for p, b in zip(ls, lx) if not b),
            default=np.nan
        )

        out[i] = (aH, aL, fSup, fRes)

    return pd.DataFrame(
        out,
        index=df.index,
        columns=["aH", "aL", "fS", "fR"]
    )
