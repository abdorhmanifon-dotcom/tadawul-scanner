
import numpy as np

from core.levels import atr_series


def ev(i, kind, tf, level):
    return {
        "i": int(i),
        "kind": kind,
        "tf": tf,
        "level": float(level)
    }


def htf_break_events(df, lv, name):
    c = df["close"]
    pc = df["close"].shift(1)

    bu = lv["aH"].notna() & (c > lv["aH"]) & (pc <= lv["aH"])
    bd = lv["aL"].notna() & (c < lv["aL"]) & (pc >= lv["aL"])

    out = [
        ev(i, "اختراق قمة", name, lv["aH"].values[i])
        for i in np.flatnonzero(bu.values)
    ]

    out += [
        ev(i, "كسر قاع", name, lv["aL"].values[i])
        for i in np.flatnonzero(bd.values)
    ]

    return out


def fake_events(
    df,
    lv,
    name,
    rsi_ok,
    watch_wick_only=False,
    max_confirm=10
):
    h = df["high"].values
    l = df["low"].values
    c = df["close"].values

    aH = lv["aH"].values
    aL = lv["aL"].values

    hp = np.r_[np.nan, h[:-1]]
    lp = np.r_[np.nan, l[:-1]]

    newH = ~np.isnan(aH) & (h > aH) & (hp <= aH)
    newL = ~np.isnan(aL) & (l < aL) & (lp >= aL)

    if watch_wick_only:
        newH &= c <= aH
        newL &= c >= aL

    out = []
    pendBull = None
    pendBear = None

    for i in range(len(df)):

        if pendBull is not None and i > pendBull[2]:
            if i - pendBull[2] > max_confirm:
                pendBull = None

            elif c[i] > pendBull[0]:
                if rsi_ok[i]:
                    out.append(
                        ev(
                            i,
                            "كسر وهمي صاعد مكتمل",
                            name,
                            pendBull[3]
                        )
                    )
                pendBull = None

            elif c[i] < pendBull[1]:
                pendBull = None

        if pendBear is not None and i > pendBear[2]:
            if i - pendBear[2] > max_confirm:
                pendBear = None

            elif c[i] < pendBear[1]:
                out.append(
                    ev(
                        i,
                        "كسر وهمي هابط مكتمل",
                        name,
                        pendBear[3]
                    )
                )
                pendBear = None

            elif c[i] > pendBear[0]:
                pendBear = None

        if newH[i]:
            pendBear = (h[i], l[i], i, aH[i])
            out.append(
                ev(i, "ترقب كسر وهمي هابط", name, aH[i])
            )

        if newL[i]:
            pendBull = (h[i], l[i], i, aL[i])
            out.append(
                ev(i, "ترقب كسر وهمي صاعد", name, aL[i])
            )

    return out


def role_events(
    df,
    lv,
    name,
    atr,
    rsi_ok,
    rr_tol_atr=0.3
):
    o, h, l, c = (
        df[x].values
        for x in ("open", "high", "low", "close")
    )

    pc = np.r_[np.nan, c[:-1]]

    fS = lv["fS"].values
    fR = lv["fR"].values

    tol = atr * rr_tol_atr

    bull = (
        ~np.isnan(fS)
        & (l <= fS + tol)
        & (c > o)
        & (c > fS)
        & (pc > fS)
        & rsi_ok
    )

    bear = (
        ~np.isnan(fR)
        & (h >= fR - tol)
        & (c < o)
        & (c < fR)
        & (pc < fR)
    )

    out = [
        ev(i, "تبادل أدوار صاعد (دعم)", name, fS[i])
        for i in np.flatnonzero(bull)
    ]

    out += [
        ev(i, "تبادل أدوار هابط (مقاومة)", name, fR[i])
        for i in np.flatnonzero(bear)
    ]

    return out


def rejection_events(
    df,
    levels,
    rsi_ok,
    atr_len=14,
    tol_atr=0.8
):
    o, h, l, c = (
        df[x]
        for x in ("open", "high", "low", "close")
    )

    body = (c - o).abs()

    upw = h - np.maximum(o, c)
    low_w = np.minimum(o, c) - l

    bull_base = (
        (low_w > body * 1.5)
        & (low_w > upw * 1.8)
        & (c > (h + l) / 2)
    )

    bear_base = (
        (upw > body * 1.5)
        & (upw > low_w * 1.8)
        & (c < (h + l) / 2)
    )

    tol = atr_series(df, atr_len) * tol_atr

    out = []

    for name, lv in levels:

        sAL = (
            lv["aL"].notna()
            & ((l - lv["aL"]).abs() <= tol)
            & (c > lv["aL"])
        )

        sFS = (
            lv["fS"].notna()
            & ((l - lv["fS"]).abs() <= tol)
            & (c > lv["fS"])
        )

        rAH = (
            lv["aH"].notna()
            & ((h - lv["aH"]).abs() <= tol)
            & (c < lv["aH"])
        )

        rFR = (
            lv["fR"].notna()
            & ((h - lv["fR"]).abs() <= tol)
            & (c < lv["fR"])
        )

        for i in np.flatnonzero(
            (bull_base & (sAL | sFS)).values
        ):
            if not rsi_ok[i]:
                continue

            if sFS.values[i]:
                out.append(
                    ev(
                        i,
                        "رفض صاعد عند دعم (قمة مخترقة)",
                        name,
                        lv["fS"].values[i]
                    )
                )
            else:
                out.append(
                    ev(
                        i,
                        "رفض صاعد عند قاع",
                        name,
                        lv["aL"].values[i]
                    )
                )

        for i in np.flatnonzero(
            (bear_base & (rAH | rFR)).values
        ):
            if rFR.values[i]:
                out.append(
                    ev(
                        i,
                        "رفض هابط عند مقاومة (قاع مكسور)",
                        name,
                        lv["fR"].values[i]
                    )
                )
            else:
                out.append(
                    ev(
                        i,
                        "رفض هابط عند قمة",
                        name,
                        lv["aH"].values[i]
                    )
                )

    return out


def tidy(
    events,
    cooldown_bars=3,
    level_cooldown_bars=8
):
    role_bull = {
        (e["i"], e["tf"])
        for e in events
        if e["kind"].startswith("تبادل أدوار صاعد")
    }

    role_bear = {
        (e["i"], e["tf"])
        for e in events
        if e["kind"].startswith("تبادل أدوار هابط")
    }

    out = []
    last = {}

    for e in sorted(events, key=lambda x: x["i"]):
        k = e["kind"]

        if (
            k == "رفض صاعد عند دعم (قمة مخترقة)"
            and (e["i"], e["tf"]) in role_bull
        ):
            continue

        if (
            k == "رفض هابط عند مقاومة (قاع مكسور)"
            and (e["i"], e["tf"]) in role_bear
        ):
            continue

        if k.startswith(("رفض", "تبادل")):
            key = (k, e["tf"])

            if (
                e["i"] - last.get(key, -999)
                <= cooldown_bars
            ):
                continue

            last[key] = e["i"]

        out.append(e)

    res = []
    last2 = {}

    for e in out:
        if e["kind"] in ("اختراق قمة", "كسر قاع"):
            grp = "break"

        elif "وهمي" in e["kind"]:
            grp = "fake"

        else:
            grp = "respect"

        key = (
            e["tf"],
            round(e["level"], 2),
            grp
        )

        if (
            e["i"] - last2.get(key, -999)
            <= level_cooldown_bars
        ):
            continue

        last2[key] = e["i"]
        res.append(e)

    return res
